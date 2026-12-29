from __future__ import annotations

import io
import json
import logging
import sys
import time
import types
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any, Dict, List

import pytest

from app.onboarding.preference_elicitation.config import PPEConfigError, load_config
from app.onboarding.preference_elicitation.llm_client import (
    FakeLLMClient,
    GeminiLLMClient,
    LLMDeadlineExceededError,
)
from app.onboarding.preference_elicitation.llm_extractor import (
    LLMExtractionResult,
    compute_messages_hash,
    extract_llm_fields,
)
from app.onboarding.preference_elicitation.models import ChatMessage
from app.onboarding.preference_elicitation.session_flow import SessionFlow
from app.onboarding.preference_elicitation.state_store import InMemoryStateStore

BACKEND_ROOT = Path(__file__).resolve().parents[2]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from scripts import ppe_demo  # noqa: E402


CFG = load_config()
REF_DATE = date(2026, 12, 18)


def _cfg(**llm_overrides: Any) -> Dict[str, Any]:
    cfg = deepcopy(CFG)
    cfg["extraction"]["llm_enabled"] = True
    cfg["questions"]["adaptive_phrasing"] = False
    cfg["session"]["extraction_mode"] = "on_trigger"
    cfg["session"]["purge_messages_on_complete"] = False
    for key, value in llm_overrides.items():
        cfg["llm"][key] = value
    return cfg


def _msg(message_id: str, text: str, *, member_id: str = "u1", normalised_text: str = "") -> ChatMessage:
    return ChatMessage(
        message_id=message_id,
        member_id=member_id,
        original_text=text,
        normalised_text=normalised_text,
        language="en",
    )


def _vibe_payload(value: str = "relaxed", evidence: str = "relaxed beach") -> Dict[str, Any]:
    return {"vibe": {"value": value, "evidence": evidence}}


def _make_flow(cfg: Dict[str, Any], client: Any) -> SessionFlow:
    return SessionFlow(config=cfg, store=InMemoryStateStore(), llm_client=client)


def _run_llm_step(flow: SessionFlow, session_id: str) -> Any:
    """Invoke the flow's LLM stage on current stored session state (as on_trigger does)."""
    session = flow._get_or_create(session_id)
    flow._run_llm(session, REF_DATE)
    flow._save(session)
    return session


# -----------------------------------------------------------------------------
# Hash helper
# -----------------------------------------------------------------------------


def test_messages_hash_covers_ids_and_texts_and_stores_no_text() -> None:
    base = [_msg("m1", "relaxed beach", normalised_text="relaxed beach")]
    same = [_msg("m1", "relaxed beach", normalised_text="relaxed beach")]
    diff_id = [_msg("m2", "relaxed beach", normalised_text="relaxed beach")]
    diff_orig = [_msg("m1", "active beach", normalised_text="relaxed beach")]
    diff_norm = [_msg("m1", "relaxed beach", normalised_text="relaxed shore")]

    h = compute_messages_hash(base)
    assert isinstance(h, str) and len(h) == 64
    int(h, 16)  # hex digest only
    assert h == compute_messages_hash(same)
    assert "relaxed" not in h and "m1" not in h
    assert compute_messages_hash(diff_id) != h
    assert compute_messages_hash(diff_orig) != h
    assert compute_messages_hash(diff_norm) != h


# -----------------------------------------------------------------------------
# 1. Skip unchanged / re-run on changed chat
# -----------------------------------------------------------------------------


def test_unchanged_chat_trigger_makes_no_second_call_and_reuses_result() -> None:
    cfg = _cfg()
    fake = FakeLLMClient(_vibe_payload("relaxed", "relaxed beach"))
    flow = _make_flow(cfg, fake)
    flow.add_messages(
        "s1",
        [_msg("m1", "we want a relaxed beach vibe for our days away")],
        reference_date=REF_DATE,
    )

    step1 = flow.on_trigger("s1", reference_date=REF_DATE)
    assert step1.complete is False  # trip_type still missing -> session stays open
    assert fake.call_count == 1
    assert flow.llm_calls == 1
    assert flow.llm_skipped_unchanged == 0
    assert flow.store.load("s1").field_states["vibe"].value == "relaxed"

    # Cache entry holds exactly (hash, LLMExtractionResult); hash has no text.
    assert list(flow._llm_last_runs.keys()) == ["s1"]
    cached_hash, cached_result = flow._llm_last_runs["s1"]
    assert isinstance(cached_hash, str) and cached_hash == compute_messages_hash(step1.session.messages)
    assert isinstance(cached_result, LLMExtractionResult)
    assert "relaxed beach" not in cached_hash

    step2 = flow.on_trigger("s1", reference_date=REF_DATE)
    assert fake.call_count == 1  # no second LLM call on repeated on_trigger either
    assert flow.llm_calls == 1
    assert flow.llm_skipped_unchanged == 1
    assert step2.session.field_states["vibe"].value == "relaxed"

    session3 = _run_llm_step(flow, "s1")
    assert fake.call_count == 1
    assert flow.llm_skipped_unchanged == 2
    assert session3.field_states["vibe"].value == "relaxed"


def test_changed_chat_trigger_makes_a_new_llm_call() -> None:
    cfg = _cfg()
    fake = FakeLLMClient(
        [
            _vibe_payload("relaxed", "relaxed beach"),
            {
                "vibe": {"value": "relaxed", "evidence": "relaxed beach"},
                "vibe_phrases": [{"value": "sunset yoga", "evidence": "sunset yoga"}],
            },
        ]
    )
    flow = _make_flow(cfg, fake)
    flow.add_messages(
        "s1",
        [_msg("m1", "we want a relaxed beach vibe")],
        reference_date=REF_DATE,
    )
    flow.on_trigger("s1", reference_date=REF_DATE)
    assert fake.call_count == 1

    # Unchanged trigger first: skipped, still one call.
    _run_llm_step(flow, "s1")
    assert fake.call_count == 1
    assert flow.llm_skipped_unchanged == 1

    # Add a new message -> changed chat -> new LLM call.
    flow.add_messages(
        "s1",
        [_msg("m2", "and sunset yoga sounds lovely too", member_id="u2")],
        reference_date=REF_DATE,
    )
    session = _run_llm_step(flow, "s1")
    assert fake.call_count == 2
    assert flow.llm_calls == 2
    assert flow.llm_skipped_unchanged == 1
    phrases = session.field_states.get("vibe_phrases")
    assert phrases is not None and "sunset yoga" in phrases.value


# -----------------------------------------------------------------------------
# 2. Input cap (llm.max_input_chars)
# -----------------------------------------------------------------------------


def test_config_defaults_for_input_cap_and_deadline() -> None:
    assert CFG["llm"]["max_input_chars"] == 6000
    assert CFG["llm"]["total_deadline_seconds"] == 8


def test_long_chat_trimmed_to_newest_fitting_messages_and_counts_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    texts = [f"uniquetok{i} " + ("x" * 40) for i in range(10)]
    per_msg_chars = len(texts[0])
    budget = per_msg_chars * 3 + 5  # fits newest 3 only
    cfg = _cfg(max_input_chars=budget)

    msgs = [_msg(f"m{i}", text) for i, text in enumerate(texts)]
    fake = FakeLLMClient("{}")

    with caplog.at_level(logging.INFO):
        result = extract_llm_fields(msgs, cfg, fake)

    prompt = fake.last_prompt
    assert "uniquetok9" in prompt
    assert "uniquetok8" in prompt
    assert "uniquetok7" in prompt
    for i in range(7):
        assert f"uniquetok{i}" not in prompt
        assert f"message_id=m{i}" not in prompt

    assert result.input_chars == per_msg_chars * 3
    assert result.input_chars <= budget
    assert "message_count=3" in caplog.text
    assert f"input_chars={result.input_chars}" in caplog.text
    assert "message_ids=" not in caplog.text
    for i, text in enumerate(texts):
        assert text not in caplog.text


def test_flow_llm_input_chars_counter_respects_cap() -> None:
    body = "y" * 120
    msgs = [_msg(f"m{i}", f"{body}{i}") for i in range(8)]  # 121 chars each
    cfg = _cfg(max_input_chars=121 * 4)
    fake = FakeLLMClient("{}")
    flow = _make_flow(cfg, fake)

    flow.add_messages("s1", msgs, reference_date=REF_DATE)
    flow.on_trigger("s1", reference_date=REF_DATE)

    assert flow.llm_input_chars == 121 * 4
    assert flow.llm_input_chars <= cfg["llm"]["max_input_chars"]
    assert "message_id=m7" in fake.last_prompt
    assert "message_id=m3" not in fake.last_prompt


def test_evidence_from_dropped_oldest_messages_is_rejected() -> None:
    oldest_text = "family trip for everyone"  # len 24
    newest_text = "relaxed beach sounds nice"  # len 24
    cfg = _cfg(max_input_chars=len(newest_text))
    msgs = [_msg("m_old", oldest_text), _msg("m_new", newest_text)]
    fake = FakeLLMClient(
        {
            "trip_type": {"value": "family", "evidence": "family trip"},
            "vibe": {"value": "relaxed", "evidence": "relaxed beach"},
        }
    )

    result = extract_llm_fields(msgs, cfg, fake)
    names = [f.field_name for f in result.fields]
    assert "vibe" in names
    assert "trip_type" not in names  # evidence only in dropped oldest message


# -----------------------------------------------------------------------------
# 3. Total deadline (llm.total_deadline_seconds)
# -----------------------------------------------------------------------------


class _SlowFakeClient:
    def __init__(self, delay_s: float, payload: Dict[str, Any]) -> None:
        self.delay_s = delay_s
        self.payload = payload
        self.calls = 0
        self.completed = 0

    def complete(self, prompt: str) -> str:
        self.calls += 1
        time.sleep(self.delay_s)
        self.completed += 1
        return json.dumps(self.payload)


def test_deadline_stops_slow_fake_client_and_flow_continues_rules_only(
    caplog: pytest.LogCaptureFixture,
) -> None:
    canary = "canaryslowtext7741"
    cfg = _cfg(total_deadline_seconds=0.25)
    slow = _SlowFakeClient(
        1.5,
        {"trip_type": {"value": "family", "evidence": "family"}},
    )
    flow = _make_flow(cfg, slow)
    flow.add_messages(
        "s1",
        [_msg("m1", f"5 days for 4 people {canary} family trip")],
        reference_date=REF_DATE,
    )

    t0 = time.perf_counter()
    with caplog.at_level(logging.INFO):
        step = flow.on_trigger("s1", reference_date=REF_DATE)
    elapsed = time.perf_counter() - t0

    assert elapsed < 1.0  # stopped at ~0.25s deadline, never waited the full 1.5s
    assert slow.calls == 1
    assert slow.completed == 0  # slow call still running in abandoned daemon thread

    # Deadline counter incremented; not counted as an extraction error failure.
    assert flow.llm_deadline_exceeded == 1
    assert flow.llm_calls == 1
    assert flow.llm_failure_count == 0

    # Rules-only extraction still applied and flow progresses.
    assert step.session.field_states["duration_days"].value == 5
    assert step.session.field_states["group_size"].value == 4
    assert step.session.field_states.get("trip_type") is None or (
        step.session.field_states["trip_type"].extractor != "llm"
    )
    assert step.question is not None or step.complete

    # Continuing the session works and never re-calls the slow client for same chat.
    step2 = flow.on_trigger("s1", reference_date=REF_DATE)
    assert slow.calls == 1
    assert flow.llm_skipped_unchanged == 1
    assert flow.llm_deadline_exceeded == 1
    assert step2.session is not None

    assert canary not in caplog.text


class _FakeStatusError(Exception):
    def __init__(self, status_code: int, message: str = "sdk error") -> None:
        super().__init__(message)
        self.status_code = status_code


def _install_fake_genai(monkeypatch: pytest.MonkeyPatch, behavior: Any) -> Any:
    google_pkg = types.ModuleType("google")
    genai_mod = types.ModuleType("google.genai")

    class FakeModels:
        def __init__(self) -> None:
            self.calls: List[Dict[str, Any]] = []

        def generate_content(self, **kwargs: Any) -> Any:
            self.calls.append(kwargs)
            return behavior(kwargs)

    class FakeClient:
        instances: List[Any] = []

        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs
            self.models = FakeModels()
            FakeClient.instances.append(self)

    genai_mod.Client = FakeClient
    google_pkg.genai = genai_mod
    monkeypatch.setitem(sys.modules, "google", google_pkg)
    monkeypatch.setitem(sys.modules, "google.genai", genai_mod)
    return FakeClient


def _gemini_cfg(total_deadline: float, max_retries: int) -> Dict[str, Any]:
    cfg = deepcopy(CFG)
    cfg["llm"]["api_key_env_name"] = "FAKE_SDK_KEY"
    cfg["llm"]["model"] = "main-model"
    cfg["llm"]["fallback_model"] = "fallback-model"
    cfg["llm"]["timeout_seconds"] = 20
    cfg["llm"]["max_retries"] = max_retries
    cfg["llm"]["total_deadline_seconds"] = total_deadline
    return cfg


def test_gemini_total_deadline_stops_main_retries_before_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_SDK_KEY", "fake-key")
    calls: List[str] = []

    def behavior(kwargs: Dict[str, Any]) -> Any:
        calls.append(kwargs["model"])
        time.sleep(0.12)
        raise _FakeStatusError(503, "busy")

    _install_fake_genai(monkeypatch, behavior)
    client = GeminiLLMClient(_gemini_cfg(total_deadline=0.2, max_retries=10))

    t0 = time.perf_counter()
    with pytest.raises(LLMDeadlineExceededError):
        client.complete("hello")
    elapsed = time.perf_counter() - t0

    assert elapsed < 1.0
    assert calls == ["main-model"]  # retry 2 and fallback never ran: shared budget exhausted
    assert client.llm_calls == 1


def test_gemini_total_deadline_covers_fallback_model_too(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_SDK_KEY", "fake-key")
    calls: List[str] = []

    def behavior(kwargs: Dict[str, Any]) -> Any:
        model = kwargs["model"]
        calls.append(model)
        if model == "main-model":
            raise _FakeStatusError(503, "busy")
        time.sleep(1.2)  # slow fallback exceeds remaining total budget
        return types.SimpleNamespace(text='{"ok": true}')

    _install_fake_genai(monkeypatch, behavior)
    cfg = _gemini_cfg(total_deadline=0.3, max_retries=0)
    client = GeminiLLMClient(cfg)

    t0 = time.perf_counter()
    result = extract_llm_fields(
        [_msg("m1", "relaxed beach trip")], cfg, client
    )
    elapsed = time.perf_counter() - t0

    assert elapsed < 1.0
    assert calls == ["main-model", "fallback-model"]
    assert result.deadline_exceeded is True
    assert result.fields == []
    assert client.llm_fallback_used == 0


# -----------------------------------------------------------------------------
# 4. Counters: exact values, numbers only, no text in counters or logs
# -----------------------------------------------------------------------------


def _assert_numbers_only(node: Any) -> None:
    if isinstance(node, dict):
        for value in node.values():
            _assert_numbers_only(value)
    elif isinstance(node, (list, tuple)):
        for item in node:
            _assert_numbers_only(item)
    else:
        assert isinstance(node, (int, float)) and not isinstance(node, bool)


def test_counters_exact_values_and_no_message_text_in_counters_or_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    canary1 = "canarypineapple7711"
    canary2 = "canarymango9922"
    cfg = _cfg()
    fake = FakeLLMClient(
        [
            _vibe_payload("relaxed", "relaxed beach"),
            _vibe_payload("relaxed", "relaxed beach"),
        ]
    )
    flow = _make_flow(cfg, fake)
    text1 = f"relaxed beach {canary1}"
    text2 = f"more calm vibes {canary2}"

    with caplog.at_level(logging.DEBUG):
        flow.add_messages("s1", [_msg("msgid1", text1)], reference_date=REF_DATE)
        _run_llm_step(flow, "s1")
        first_latency = flow.llm_latency_ms_last
        _run_llm_step(flow, "s1")  # unchanged -> skip; latency unchanged
        assert flow.llm_latency_ms_last == first_latency
        flow.add_messages("s1", [_msg("msgid2", text2)], reference_date=REF_DATE)
        _run_llm_step(flow, "s1")  # changed -> new call

    expected_input_chars = len(text1) + len(text2)  # normalised_text is "" here

    assert flow.llm_calls == 2
    assert fake.call_count == 2
    assert flow.llm_skipped_unchanged == 1
    assert flow.llm_input_chars == expected_input_chars
    assert flow.llm_deadline_exceeded == 0
    assert flow.llm_latency_ms > 0
    assert flow.llm_latency_ms == flow.llm_latency_ms_last
    assert flow.llm_latency_ms_total == pytest.approx(first_latency + flow.llm_latency_ms_last, rel=1e-9)

    counters = flow.llm_counters()
    assert counters["llm_calls"] == 2
    assert counters["llm_skipped_unchanged"] == 1
    assert counters["llm_input_chars"] == expected_input_chars
    assert counters["llm_deadline_exceeded"] == 0
    assert counters["llm_latency_ms"]["last"] == round(flow.llm_latency_ms_last, 3)
    assert counters["llm_latency_ms"]["total"] == round(flow.llm_latency_ms_total, 3)
    assert counters["llm_latency_ms_last"] == counters["llm_latency_ms"]["last"]
    assert counters["llm_latency_ms_total"] == counters["llm_latency_ms"]["total"]
    _assert_numbers_only(counters)

    serialized = json.dumps(counters) + repr(counters)
    for forbidden in (canary1, canary2, "msgid1", "msgid2", "relaxed beach"):
        assert forbidden not in serialized
        assert forbidden not in caplog.text


# -----------------------------------------------------------------------------
# Config validation
# -----------------------------------------------------------------------------


@pytest.mark.parametrize("bad_value", [0, -1, True, 1.5, "6000"])
def test_config_rejects_invalid_max_input_chars(tmp_path: Path, bad_value: Any) -> None:
    cfg = load_config()
    cfg["llm"]["max_input_chars"] = bad_value
    p = tmp_path / "bad.yaml"
    p.write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(PPEConfigError, match="max_input_chars"):
        load_config(p)


@pytest.mark.parametrize("bad_value", [0, -2, True, "8", None])
def test_config_rejects_invalid_total_deadline_seconds(tmp_path: Path, bad_value: Any) -> None:
    cfg = load_config()
    cfg["llm"]["total_deadline_seconds"] = bad_value
    p = tmp_path / "bad.yaml"
    p.write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(PPEConfigError, match="total_deadline_seconds"):
        load_config(p)


def test_config_accepts_valid_new_llm_limits(tmp_path: Path) -> None:
    cfg = load_config()
    cfg["llm"]["max_input_chars"] = 1500
    cfg["llm"]["total_deadline_seconds"] = 2.5
    p = tmp_path / "ok.yaml"
    p.write_text(json.dumps(cfg), encoding="utf-8")
    loaded = load_config(p)
    assert loaded["llm"]["max_input_chars"] == 1500
    assert loaded["llm"]["total_deadline_seconds"] == 2.5


# -----------------------------------------------------------------------------
# Demo final printout
# -----------------------------------------------------------------------------


def test_demo_final_printout_exposes_numbers_only_llm_counters() -> None:
    buf = io.StringIO()
    fake = FakeLLMClient(_vibe_payload("relaxed", "relaxed beach"))

    def input_fn(prompt: str) -> str:
        if "member" in prompt.lower() and "answer" not in prompt.lower():
            return "u1"
        return "yes"

    ppe_demo.run_demo(
        messages=[
            ppe_demo.make_message("m1", "u1", "friends trip relaxed beach 5 days for 4 people"),
        ],
        llm="gemini",
        llm_client=fake,
        out=buf,
        input_fn=input_fn,
    )

    text = buf.getvalue()
    marker = "=== PPE Result (PPEBuildResult) ==="
    tail = text.split(marker, 1)[1]
    data, _ = json.JSONDecoder().raw_decode(tail[tail.index("{"):])

    assert "llm" in data
    llm_counters = data["llm"]
    for key in (
        "llm_calls",
        "llm_skipped_unchanged",
        "llm_input_chars",
        "llm_latency_ms_last",
        "llm_latency_ms_total",
        "llm_deadline_exceeded",
    ):
        assert key in llm_counters
        assert isinstance(llm_counters[key], (int, float))
        assert not isinstance(llm_counters[key], bool)
    assert isinstance(llm_counters["llm_latency_ms"]["last"], (int, float))
    assert isinstance(llm_counters["llm_latency_ms"]["total"], (int, float))
    assert llm_counters["llm_calls"] == 1
    assert fake.call_count == 1
