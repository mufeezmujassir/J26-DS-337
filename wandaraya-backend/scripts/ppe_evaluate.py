"""Manual evaluation script for the PPE module.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

try:  # pragma: no cover - platform-dependent stdout configuration
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # pragma: no cover
    pass

from app.onboarding.preference_elicitation import (  # noqa: E402
    config as ppe_config_module,
)
from app.onboarding.preference_elicitation.llm_client import (  # noqa: E402
    FakeLLMClient,
    GeminiLLMClient,
    LLMConfigurationError,
    LLMSDKUnavailable,
)
from app.onboarding.preference_elicitation.llm_extractor import (  # noqa: E402
    LLM_OUTPUT_FIELDS,
    _is_instruction_like_snippet,
    extract_llm_fields,
    find_evidence,
    parse_llm_output,
)
from app.onboarding.preference_elicitation.models import ChatMessage  # noqa: E402
from app.onboarding.preference_elicitation.rule_extractor import (  # noqa: E402
    extract_rules,
)
from app.onboarding.preference_elicitation.session_flow import (  # noqa: E402
    SessionFlow,
    _conservative_conflict_value,
)
from app.onboarding.preference_elicitation.state_store import (  # noqa: E402
    InMemoryStateStore,
)
from app.onboarding.vibe_destination_mapping.ppe_adapter import PPEAdapter  # noqa: E402

MODULE_DIR = Path(ppe_config_module.__file__).resolve().parent
FIXTURES_PATH = (
    BACKEND_ROOT / "tests" / "preference_elicitation" / "fixtures" / "evaluation_fixtures.json"
)
CACHE_PATH = MODULE_DIR / ".ppe_live_cache.json"
REFERENCE_DATE = date(2026, 12, 19)  # fixed so offline results are deterministic
BANNER = "DEVELOPMENT ONLY - NOT EVIDENCE"

_POLICIES = ("answer_required", "skip_all")


def _as_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def _print_table(title: str, headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> None:
    rendered = [[_as_text(cell) for cell in row] for row in rows]
    widths = [len(str(header)) for header in headers]
    for row in rendered:
        for idx, cell in enumerate(row):
            if idx < len(widths):
                widths[idx] = max(widths[idx], len(cell))
    print()
    print(title)
    print(" | ".join(str(header).ljust(widths[idx]) for idx, header in enumerate(headers)))
    print("-+-".join("-" * width for width in widths))
    for row in rendered:
        print(" | ".join(cell.ljust(widths[idx]) for idx, cell in enumerate(row)))


def _rate(count: int, denominator: int) -> str:
    if denominator <= 0:
        return "n/a"
    return f"{count / denominator:.1%}"


def _key(value: Any) -> Any:
    if isinstance(value, bool):
        return ("bool", value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return ("num", float(value))
    if isinstance(value, dict):
        return ("json", json.dumps(value, sort_keys=True, ensure_ascii=False, default=str))
    return ("str", str(value))


def _to_set(value: Any) -> set:
    if value is None:
        return set()
    if isinstance(value, (list, tuple, set)):
        return {_key(item) for item in value}
    return {_key(value)}


def _extracted_by_field(fields: Iterable[Any]) -> Dict[str, set]:
    out: Dict[str, set] = defaultdict(set)
    for field in fields:
        values = _to_set(field.value)
        if values:
            out[field.field_name] |= values
    return dict(out)


_SCALAR_RULE_FIELDS = {
    "budget_per_person_per_day",
    "budget_currency",
    "budget_tier",
    "start_date",
    "end_date",
    "duration_days",
    "group_size",
    "has_children",
    "has_elderly",
    "departure_point",
}


def _rule_extracted_by_field(fields: Iterable[Any]) -> Dict[str, set]:
    """Collect rule-extracted values, resolving scalar fields to one value.

    List/tag fields keep the union of member values. Scalar fields (e.g. budget)
    use the same conservative conflict resolution as session_flow so conflicting
    member values are not all counted as predicted values.
    """
    out: Dict[str, set] = defaultdict(set)
    scalar_values: Dict[str, List[Any]] = defaultdict(list)
    for field in fields:
        if field.value is None:
            continue
        if field.field_name in _SCALAR_RULE_FIELDS:
            scalar_values[field.field_name].append(field.value)
        else:
            out[field.field_name] |= _to_set(field.value)
    for name, values in scalar_values.items():
        chosen = _conservative_conflict_value(name, values)
        chosen_set = _to_set(chosen)
        if chosen_set:
            out[name] |= chosen_set
    return dict(out)


def _load_fixtures() -> Dict[str, Any]:
    if not FIXTURES_PATH.is_file():
        raise FileNotFoundError(f"fixture file is missing: {FIXTURES_PATH}")
    payload = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("chats"), list):
        raise ValueError("evaluation_fixtures.json must contain a 'chats' list")
    return payload


def _messages(chat: Mapping[str, Any]) -> List[ChatMessage]:
    return [ChatMessage.model_validate(item) for item in chat.get("messages", [])]


def _rule_metrics(chats: Sequence[Mapping[str, Any]], config: Dict[str, Any]) -> None:
    counts: Dict[str, List[int]] = defaultdict(lambda: [0, 0, 0])  # tp, fp, fn
    for chat in chats:
        messages = _messages(chat)
        result = extract_rules(messages, config, reference_date=REFERENCE_DATE)
        expected = {
            name: _to_set(value)
            for name, value in (chat.get("expected_fields") or {}).items()
        }
        extracted = _rule_extracted_by_field(result.fields)
        for name in sorted(set(expected) | set(extracted)):
            exp = expected.get(name, set())
            got = extracted.get(name, set())
            counts[name][0] += len(exp & got)
            counts[name][1] += len(got - exp)
            counts[name][2] += len(exp - got)

    rows: List[List[str]] = []
    for name in sorted(counts):
        tp, fp, fn = counts[name]
        if tp + fp + fn == 0:
            continue
        precision = f"{tp / (tp + fp):.3f}" if tp + fp else "n/a"
        recall = f"{tp / (tp + fn):.3f}" if tp + fn else "n/a"
        rows.append([name, str(tp), str(fp), str(fn), precision, recall])
    _print_table(
        "Rule extractor precision/recall (micro-averaged over fixture values)",
        ["Field", "TP", "FP", "FN", "Precision", "Recall"],
        rows,
    )


def _candidate_items(raw: str) -> Tuple[Any, List[Tuple[str, Any, str]]]:
    parsed = parse_llm_output(raw)
    if parsed is None:
        return None, []
    items: List[Tuple[str, Any, str]] = []
    if parsed.trip_type is not None:
        items.append(("trip_type", parsed.trip_type.value, parsed.trip_type.evidence))
    if parsed.vibe is not None:
        items.append(("vibe", parsed.vibe.value, parsed.vibe.evidence))
    for phrase in parsed.vibe_phrases:
        items.append(("vibe_phrases", phrase.value, phrase.evidence))
    for tag in parsed.avoid_tags:
        items.append(("avoid_tags", tag.value, tag.evidence))
    return parsed, items


def _classify_items(
    items: Sequence[Tuple[str, Any, str]],
    messages: Sequence[ChatMessage],
    config: Dict[str, Any],
) -> Counter:
    reasons: Counter = Counter()
    for _field_name, _value, evidence in items:
        if _is_instruction_like_snippet(evidence):
            reasons["instruction_like_evidence"] += 1
        elif find_evidence(evidence, messages, config) is None:
            reasons["evidence_not_found"] += 1
        else:
            reasons["accepted"] += 1
    return reasons


def _scripted_llm_metrics(
    chats: Sequence[Mapping[str, Any]],
    config: Dict[str, Any],
    fixtures: Mapping[str, Any],
) -> None:
    scripted_outputs: Mapping[str, Any] = fixtures.get("fake_llm_outputs") or {}
    scripted = [chat for chat in chats if chat.get("chat_id") in scripted_outputs]
    stats: Counter = Counter()
    for chat in scripted:
        raw_payload = scripted_outputs[chat["chat_id"]]
        raw = raw_payload if isinstance(raw_payload, str) else json.dumps(raw_payload, ensure_ascii=False)
        messages = _messages(chat)
        client = FakeLLMClient(raw)
        extract_llm_fields(messages, config, client)
        stats["calls"] += client.call_count
        parsed, items = _candidate_items(raw)
        if parsed is None:
            stats["parse_failed"] += 1
            continue
        stats["candidate_items"] += len(items)
        stats.update(_classify_items(items, messages, config))

    print(f"\nScripted LLM calls: {stats['calls']} (FakeLLMClient only; no live service)")
    _print_table(
        "Scripted LLM guard drops by reason (FakeLLMClient only)",
        ["Reason", "Count", "Denominator", "Rate"],
        [
            ["parse_failed", stats["parse_failed"], len(scripted), _rate(stats["parse_failed"], len(scripted))],
            [
                "instruction_like_evidence",
                stats["instruction_like_evidence"],
                stats["candidate_items"],
                _rate(stats["instruction_like_evidence"], stats["candidate_items"]),
            ],
            [
                "evidence_not_found",
                stats["evidence_not_found"],
                stats["candidate_items"],
                _rate(stats["evidence_not_found"], stats["candidate_items"]),
            ],
            [
                "accepted",
                stats["accepted"],
                stats["candidate_items"],
                _rate(stats["accepted"], stats["candidate_items"]),
            ],
        ],
    )


def _answer_text(
    field_name: str,
    template_id: str,
    expected: Mapping[str, Any],
    policy: str,
) -> str:
    if policy == "skip_all":
        return "skip"
    if template_id.endswith((".confirm", ".conflict")):
        return "yes"
    if field_name == "trip_type":
        return "family"
    if field_name == "vibe":
        return "relaxed"
    if field_name not in expected:
        return "skip"
    value = expected[field_name]
    if field_name in {"has_children", "has_elderly"}:
        return "yes" if bool(value) else "no"
    if isinstance(value, list):
        # One short scripted reply cannot reliably express a list-valued field.
        return "skip"
    if field_name == "duration_days":
        return f"{int(value)} days"
    if field_name == "group_size":
        return f"{int(value)} people"
    if field_name == "budget_per_person_per_day":
        return f"{value} USD per person per day"
    if isinstance(value, str):
        return value
    return "skip"


def _simulate_one(
    chat: Mapping[str, Any],
    config: Dict[str, Any],
    fake_outputs: Mapping[str, Any],
    policy: str,
) -> Dict[str, Any]:
    session_id = f"eval-{chat['chat_id']}-{policy}"
    messages = _messages(chat)
    store = InMemoryStateStore()
    client = FakeLLMClient(fake_outputs.get(chat["chat_id"], ""))
    flow = SessionFlow(config=config, store=store, llm_client=client)
    flow.add_messages(session_id, messages, reference_date=REFERENCE_DATE)
    step = flow.on_trigger(session_id, reference_date=REFERENCE_DATE)

    confirm_used = False
    safety = 0
    while not step.complete and step.question is not None and safety < 20:
        safety += 1
        question = step.question
        if question.template_id.endswith((".confirm", ".conflict")):
            confirm_used = True
        answer = _answer_text(
            question.field_name,
            question.template_id,
            chat.get("expected_fields") or {},
            policy,
        )
        reply = ChatMessage(
            message_id=f"{session_id}-a{safety}",
            member_id="u1",
            original_text=answer,
            normalised_text=answer,
            language="en",
        )
        step = flow.answer(session_id, reply, reference_date=REFERENCE_DATE)

    session = store.load(session_id) or step.session
    profile = step.result.profile if step.result is not None else None
    adapter_ok = None
    if profile is not None:
        try:
            PPEAdapter().adapt(profile)
            adapter_ok = True
        except Exception:
            adapter_ok = False
    return {
        "questions": int(session.question_count),
        "limit_hit": session.completion_reason == "question_limit_reached",
        "confirm_used": confirm_used,
        "profile_none": profile is None,
        "adapter_ok": adapter_ok,
        "complete": bool(session.complete),
        "adaptive": flow.adaptive_counters.snapshot(),
    }


def _simulation_metrics(
    chats: Sequence[Mapping[str, Any]],
    config: Dict[str, Any],
    fixtures: Mapping[str, Any],
) -> None:
    fake_outputs: Mapping[str, Any] = fixtures.get("fake_llm_outputs") or {}

    session_rows: List[List[str]] = []
    adapter_rows: List[List[str]] = []
    adaptive_keys = (
        "calls",
        "fallback_timeout",
        "fallback_error",
        "fallback_validation",
        "duration_total_seconds",
        "duration_mean_seconds",
        "duration_max_seconds",
    )
    adaptive_totals: Dict[str, float] = {key: 0.0 for key in adaptive_keys}
    all_finished = 0
    all_passed = 0

    for policy in _POLICIES:
        results = [_simulate_one(chat, config, fake_outputs, policy) for chat in chats]
        for item in results:
            snapshot = item.get("adaptive") or {}
            for key in adaptive_keys:
                if key == "duration_mean_seconds":
                    continue
                value = float(snapshot.get(key, 0.0))
                if key == "duration_max_seconds":
                    adaptive_totals[key] = max(adaptive_totals[key], value)
                else:
                    adaptive_totals[key] += value
        total = len(results)
        avg_questions = sum(item["questions"] for item in results) / total if total else 0.0
        session_rows.append(
            [
                policy,
                str(total),
                f"{avg_questions:.2f}",
                _rate(sum(bool(item["limit_hit"]) for item in results), total),
                _rate(sum(bool(item["confirm_used"]) for item in results), total),
                _rate(sum(bool(item["profile_none"]) for item in results), total),
            ]
        )
        finished = [item for item in results if not item["profile_none"]]
        passed = sum(1 for item in finished if item["adapter_ok"] is True)
        all_finished += len(finished)
        all_passed += passed
        if finished:
            verdict = "yes" if passed == len(finished) else "no"
        else:
            verdict = "n/a (none)"
        adapter_rows.append(
            [policy, str(len(finished)), str(passed), str(len(finished) - passed), verdict]
        )

    _print_table(
        "Scripted-answer session simulation",
        [
            "Policy",
            "Sessions",
            "Avg questions",
            "Limit hit",
            "Confirm used",
            "profile=None",
        ],
        session_rows,
    )
    overall_verdict = "yes" if all_finished and all_passed == all_finished else (
        "n/a (none)" if not all_finished else "no"
    )
    adapter_rows.append(
        ["overall", str(all_finished), str(all_passed), str(all_finished - all_passed), overall_verdict]
    )
    _print_table(
        "Mapper PPEAdapter acceptance for finished profiles",
        ["Policy", "Finished profiles", "Adapter pass", "Adapter fail", "Every profile passes?"],
        adapter_rows,
    )

    adaptive_calls = adaptive_totals["calls"]
    adaptive_totals["duration_mean_seconds"] = (
        adaptive_totals["duration_total_seconds"] / adaptive_calls if adaptive_calls else 0.0
    )
    _print_table(
        "Adaptive phrasing counters (phrasing attempts only; no message text)",
        ["Counter", "Value"],
        [
            ["adaptive calls", str(int(adaptive_calls))],
            ["fallback: timeout", str(int(adaptive_totals["fallback_timeout"]))],
            ["fallback: error", str(int(adaptive_totals["fallback_error"]))],
            ["fallback: validation", str(int(adaptive_totals["fallback_validation"]))],
            ["total duration (s)", f"{adaptive_totals['duration_total_seconds']:.6f}"],
            ["mean duration (s)", f"{adaptive_totals['duration_mean_seconds']:.6f}"],
            ["max duration (s)", f"{adaptive_totals['duration_max_seconds']:.6f}"],
        ],
    )


def _load_cache() -> Dict[str, str]:
    if not CACHE_PATH.exists():
        return {}
    try:
        payload = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(payload, dict):
        return {}
    return {str(key): str(value) for key, value in payload.items()}


def _save_cache(cache: Mapping[str, str]) -> None:
    CACHE_PATH.write_text(
        json.dumps(dict(cache), ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


class CachingLiveClient:
    """Wrap the real client with a local per-chat response cache."""

    def __init__(self, config: Dict[str, Any], cache: Dict[str, str]) -> None:
        self._live = GeminiLLMClient(config)
        self._cache = cache
        self.chat_id = ""
        self.api_calls = 0
        self.cache_hits = 0
        self.cache_writes = 0
        self.latency_seconds = 0.0
        self.last_raw = ""

    def complete(self, prompt: str) -> str:
        if self.chat_id in self._cache:
            self.cache_hits += 1
            raw = self._cache[self.chat_id]
        else:
            started = time.perf_counter()
            raw = self._live.complete(prompt)
            self.latency_seconds += time.perf_counter() - started
            self.api_calls += 1
            self._cache[self.chat_id] = raw
            self.cache_writes += 1
        self.last_raw = raw
        return raw


def _live_prereqs(config: Dict[str, Any]) -> bool:
    if importlib.util.find_spec("google.generativeai") is None:
        print("LIVE MODE STOPPED: Gemini SDK is not installed (google.generativeai).")
        print("Install google-generativeai before using --live; offline mode remains available.")
        return False
    env_name = str((config.get("llm") or {}).get("api_key_env_name", "GEMINI_API_KEY"))
    if not os.environ.get(env_name):
        # Print the variable NAME only, never the value.
        print(f"LIVE MODE STOPPED: {env_name} is not set.")
        return False
    return True


def _live_evaluate(
    chats: Sequence[Mapping[str, Any]],
    config: Dict[str, Any],
    fixtures: Mapping[str, Any],
) -> int:
    if not _live_prereqs(config):
        return 2

    print("LIVE MODE: real Gemini extractor; cache is local and gitignored.")
    print(f"cache_file={CACHE_PATH}")
    cache = _load_cache()
    client = CachingLiveClient(config, cache)
    parse_failures = 0
    candidate_total = 0
    dropped_total = 0
    reasons: Counter = Counter()
    accuracy_counts: Dict[str, List[int]] = {
        name: [0, 0, 0, 0] for name in LLM_OUTPUT_FIELDS  # exact, support, tp+fp, tp
    }
    results: List[Tuple[Mapping[str, Any], Any, List[Tuple[str, Any, str]]]] = []

    try:
        for chat in chats:
            client.chat_id = str(chat["chat_id"])
            messages = _messages(chat)
            llm_result = extract_llm_fields(messages, config, client)
            parsed, items = _candidate_items(client.last_raw)
            if parsed is None:
                parse_failures += 1
            else:
                candidate_total += len(items)
                reasons.update(_classify_items(items, messages, config))
            dropped_total += len(llm_result.dropped)
            results.append((chat, llm_result, items))

            print()
            print(f"chat_id={chat['chat_id']} language_mix={chat.get('language_mix', 'unknown')}")
            print(f"  expected_fields: {_as_text(chat.get('expected_fields') or {})}")
            if llm_result.fields:
                print("  extracted_fields:")
                for field in llm_result.fields:
                    print(
                        f"    field={field.field_name} value={_as_text(field.value)} "
                        f"evidence_snippet={_as_text(field.evidence_snippet)} "
                        f"evidence_source={field.evidence_source}"
                    )
            else:
                print("  extracted_fields: none")
            print(f"  guard_dropped: {_as_text(llm_result.dropped) if llm_result.dropped else 'none'}")
            print(f"  parse_failed: {llm_result.parse_failed}")
    except (LLMConfigurationError, LLMSDKUnavailable) as exc:
        _save_cache(cache)
        print(f"LIVE MODE STOPPED: {exc}")
        return 2
    except Exception as exc:  # pragma: no cover - safeguard for manual mode
        _save_cache(cache)
        print(f"LIVE MODE STOPPED: {type(exc).__name__}")
        return 2

    _save_cache(cache)

    print()
    print("LIVE MODE: per-chat fixture display ends here; counters contain no message text.")
    for chat, llm_result, _items in results:
        expected = {
            name: _to_set(value)
            for name, value in (chat.get("expected_fields") or {}).items()
            if name in LLM_OUTPUT_FIELDS
        }
        extracted = _extracted_by_field(llm_result.fields)
        for name in LLM_OUTPUT_FIELDS:
            exp = expected.get(name, set())
            got = extracted.get(name, set())
            counts = accuracy_counts[name]
            if exp or got:
                counts[1] += 1
                if exp == got:
                    counts[0] += 1
            counts[2] += len(got)
            counts[3] += len(exp & got)

    accuracy_rows: List[List[str]] = []
    for name in LLM_OUTPUT_FIELDS:
        exact, support, predicted, true_positive = accuracy_counts[name]
        precision = f"{true_positive / predicted:.3f}" if predicted else "n/a"
        recall = (
            f"{true_positive / sum(len(_to_set((chat.get('expected_fields') or {}).get(name))) for chat, _r, _i in results):.3f}"
            if any(name in (chat.get("expected_fields") or {}) for chat, _r, _i in results)
            else "n/a"
        )
        accuracy_rows.append(
            [
                name,
                str(support),
                f"{exact}/{support}",
                _rate(exact, support),
                precision,
                recall,
            ]
        )
    _print_table(
        "Live per-field accuracy (LLM output fields only)",
        ["Field", "Support", "Exact", "Accuracy", "Precision", "Recall"],
        accuracy_rows,
    )

    _print_table(
        "Live guard drop rate",
        ["Reason", "Count", "Denominator", "Rate"],
        [
            ["parse_failed", parse_failures, len(chats), _rate(parse_failures, len(chats))],
            [
                "instruction_like_evidence",
                reasons["instruction_like_evidence"],
                candidate_total,
                _rate(reasons["instruction_like_evidence"], candidate_total),
            ],
            [
                "evidence_not_found",
                reasons["evidence_not_found"],
                candidate_total,
                _rate(reasons["evidence_not_found"], candidate_total),
            ],
            [
                "all dropped fields",
                dropped_total,
                candidate_total,
                _rate(dropped_total, candidate_total),
            ],
        ],
    )

    mean_latency = (
        f"{client.latency_seconds / client.api_calls:.3f}" if client.api_calls else "n/a"
    )
    _print_table(
        "Live call latency counters",
        ["Counter", "Value"],
        [
            ["cache hits", client.cache_hits],
            ["cache writes", client.cache_writes],
            ["live API calls", client.api_calls],
            ["total API latency (s)", f"{client.latency_seconds:.3f}"],
            ["mean API latency (s)", mean_latency],
            ["parse failures", parse_failures],
        ],
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manual PPE evaluation (development only)")
    parser.add_argument(
        "--live",
        action="store_true",
        default=False,
        help="opt-in live Gemini evaluation; OFF by default and never used by tests",
    )
    args = parser.parse_args(argv)

    try:
        fixtures = _load_fixtures()
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    config = ppe_config_module.load_config()
    chats: List[Mapping[str, Any]] = list(fixtures.get("chats") or [])

    print(BANNER)
    print(
        f"fixture_version={fixtures.get('fixture_version', 'unknown')} "
        f"chats={len(chats)} reference_date={REFERENCE_DATE.isoformat()}"
    )

    if args.live:
        return _live_evaluate(chats, config, fixtures)

    _rule_metrics(chats, config)
    _scripted_llm_metrics(chats, config, fixtures)
    _simulation_metrics(chats, config, fixtures)
    print()
    print("Offline mode complete. --live is OFF by default and was not used.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
