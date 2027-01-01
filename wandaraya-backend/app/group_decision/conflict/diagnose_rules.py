"""Rule-based conflict detector diagnostic on custom conversations (Step 9b).

Runs the UNMODIFIED `app.group_decision.conflict.rules.detect_conflicts` on every
conversation in `data/group_decision_custom/generated.jsonl`, creates or loads
conversation-level stratified splits (`data/custom/conflict_splits.json`), and saves
detailed diagnostics + text-only suggested rule improvements to
`reports/conflict_rules_on_custom.json`.

Usage (from wandaraya-backend/):
    python -m src.conflict.diagnose_rules
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
from sklearn.model_selection import StratifiedShuffleSplit

BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.group_decision.conflict.normalize import load_conflict_config, normalize_name
from app.group_decision.conflict.rules import detect_conflicts
from app.group_decision.conflict.schemas import PreferenceRecord
from scripts.emotion_baseline import load_config

CONFLICT_TYPES_ORDER: list[str] = ["Destination", "Activity", "Budget", "Schedule", "None"]
CONFLICT_ONLY_TYPES: list[str] = ["Destination", "Activity", "Budget", "Schedule"]

# Documented rule priority for collapsing multiple rule-fired candidates into a
# single conversation-level prediction for the rules-only baseline.
# Hard severity always precedes soft severity; ties break by this order:
RULE_PRIORITY_ORDER: list[str] = [
    "DEST_HARD",
    "ACTIVITY_HARD",
    "BUDGET_DISCREPANCY",
    "SCHEDULE_DATE_OVERLAP",
    "DEST_SOFT",
    "SCHEDULE_TIME_OF_DAY",
]
_RULE_RANK = {rid: idx for idx, rid in enumerate(RULE_PRIORITY_ORDER)}


def load_conversations(data_path: str | Path) -> list[dict[str, Any]]:
    """Load JSONL conversations from disk."""
    path = Path(data_path)
    if not path.is_file():
        raise FileNotFoundError(f"Conversation dataset not found: {path.resolve()}")
    rows: list[dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def build_records_from_messages(
    messages: Sequence[Mapping[str, Any]],
    coerce_night_to_evening: bool = True,
) -> tuple[list[PreferenceRecord], dict[str, int]]:
    """Build validated PreferenceRecord list from conversation messages.

    Note: `ScheduleValue.time_of_day` in the unmodified schema allows only
    'morning' | 'afternoon' | 'evening' | None, while generated.jsonl contains
    'night' in 126 schedule records. When `coerce_night_to_evening=True`, 'night'
    is mapped to 'evening' solely for validation and counted in `quirks`.
    """
    records: list[PreferenceRecord] = []
    quirks: dict[str, int] = {"schedule_night_coerced_to_evening": 0, "skipped_invalid_records": 0}

    for msg in messages:
        member = msg.get("member")
        msg_id = msg.get("msg_id")
        for raw_pref in msg.get("preferences") or []:
            if not isinstance(raw_pref, Mapping):
                continue
            category = raw_pref.get("category")
            stance = raw_pref.get("stance")
            raw_val = dict(raw_pref.get("value") or {}) if isinstance(raw_pref.get("value"), Mapping) else raw_pref.get("value")

            if (
                coerce_night_to_evening
                and category == "Schedule"
                and isinstance(raw_val, dict)
                and isinstance(raw_val.get("time_of_day"), str)
                and raw_val["time_of_day"].strip().lower() == "night"
            ):
                raw_val = {**raw_val, "time_of_day": "evening"}
                quirks["schedule_night_coerced_to_evening"] += 1

            payload: dict[str, Any] = {
                "member": member,
                "category": category,
                "stance": stance,
                "value": raw_val,
                "message_id": msg_id,
            }
            try:
                records.append(PreferenceRecord.model_validate(payload))
            except Exception:
                quirks["skipped_invalid_records"] += 1

    return records, quirks


def create_or_load_splits(
    conversations: Sequence[Mapping[str, Any]],
    splits_path: str | Path = "data/custom/conflict_splits.json",
    seed: int = 42,
    train_frac: float = 0.70,
    val_frac: float = 0.15,
    test_frac: float = 0.15,
    force_recreate: bool = False,
) -> dict[str, list[str]]:
    """Create or load deterministic 70/15/15 conversation-level stratified splits."""
    path = Path(splits_path)
    if path.is_file() and not force_recreate:
        with open(path, "r", encoding="utf-8") as f:
            existing = json.load(f)
        if all(k in existing for k in ("train", "val", "test")):
            return {k: list(existing[k]) for k in ("train", "val", "test")}

    if abs((train_frac + val_frac + test_frac) - 1.0) > 1e-6:
        raise ValueError("Split fractions must sum to 1.0.")

    conv_ids = [str(c["conversation_id"]) for c in conversations]
    labels = [str(c.get("conflict_type", "None")) for c in conversations]
    if len(set(conv_ids)) != len(conv_ids):
        raise ValueError("Duplicate conversation_id values found; cannot build clean split.")

    y = np.asarray(labels)
    idx_all = np.arange(len(conv_ids))

    # First split off train (70%) vs temp (30%)
    sss1 = StratifiedShuffleSplit(n_splits=1, test_size=(val_frac + test_frac), random_state=seed)
    train_idx, temp_idx = next(sss1.split(idx_all, y))

    # Split temp equally into val (15%) and test (15%)
    rel_test = test_frac / (val_frac + test_frac)
    sss2 = StratifiedShuffleSplit(n_splits=1, test_size=rel_test, random_state=seed + 1)
    val_rel, test_rel = next(sss2.split(temp_idx, y[temp_idx]))
    val_idx = temp_idx[val_rel]
    test_idx = temp_idx[test_rel]

    splits = {
        "train": sorted(conv_ids[i] for i in train_idx),
        "val": sorted(conv_ids[i] for i in val_idx),
        "test": sorted(conv_ids[i] for i in test_idx),
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "seed": seed,
                "strategy": "stratified_by_conflict_type_conversation_level_70_15_15",
                "counts": {k: len(v) for k, v in splits.items()},
                **splits,
            },
            f,
            indent=2,
        )
    return splits


def pick_rules_only_prediction(candidates: Sequence[Mapping[str, Any]]) -> str:
    """Predict a single conversation conflict type using documented rule priority."""
    if not candidates:
        return "None"

    def _priority_key(c: Mapping[str, Any]) -> tuple[int, int, str]:
        sev_rank = 0 if str(c.get("severity", "soft")).lower() == "hard" else 1
        rule_rank = _RULE_RANK.get(str(c.get("rule_id", "")), len(RULE_PRIORITY_ORDER))
        return (sev_rank, rule_rank, str(c.get("type", "None")))

    best = min(candidates, key=_priority_key)
    return str(best.get("type", "None"))


def compute_confusion_matrix_dict(
    y_true: Sequence[str],
    y_pred: Sequence[str],
    labels: Sequence[str] = CONFLICT_TYPES_ORDER,
) -> dict[str, dict[str, int]]:
    """Build nested confusion matrix dict: matrix[gold][pred] = count."""
    matrix = {g: {p: 0 for p in labels} for g in labels}
    for g, p in zip(y_true, y_pred):
        g_key = g if g in matrix else "None"
        p_key = p if p in matrix[g_key] else "None"
        matrix[g_key][p_key] += 1
    return matrix


def compute_per_type_prf(
    y_true: Sequence[str],
    y_pred: Sequence[str],
    labels: Sequence[str] = CONFLICT_TYPES_ORDER,
) -> dict[str, dict[str, float | int]]:
    """Compute conversation-level precision/recall/F1 per conflict type."""
    out: dict[str, dict[str, float | int]] = {}
    for lbl in labels:
        tp = sum(1 for g, p in zip(y_true, y_pred) if g == lbl and p == lbl)
        fp = sum(1 for g, p in zip(y_true, y_pred) if g != lbl and p == lbl)
        fn = sum(1 for g, p in zip(y_true, y_pred) if g == lbl and p != lbl)
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        out[lbl] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "support": tp + fn,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        }
    return out


def _detect_data_quirks_for_conversation(
    conv: Mapping[str, Any],
    records: Sequence[PreferenceRecord],
    candidates: Sequence[Mapping[str, Any]],
    conflict_cfg: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    """Identify the 4 requested data quirks and how unmodified rules behaved."""
    cid = str(conv["conversation_id"])
    gold = str(conv.get("conflict_type", "None"))
    fired_rules = [str(c["rule_id"]) for c in candidates]
    hits: dict[str, list[dict[str, Any]]] = {
        "budget_touching_ranges": [],
        "budget_negative_stance": [],
        "schedule_identical_dates_mixed_stances": [],
        "member_contradictory_records": [],
    }

    # 1. Budget ranges touching at one point (max1 == min2 or max2 == min1)
    budgets = [r for r in records if r.category == "Budget"]
    found_touch = False
    for i in range(len(budgets)):
        for j in range(i + 1, len(budgets)):
            b1, b2 = budgets[i], budgets[j]
            if b1.member == b2.member:
                continue
            if b1.value.scope != b2.value.scope or b1.value.currency != b2.value.currency:
                continue
            if (
                (b1.value.max is not None and b2.value.min is not None and b1.value.max == b2.value.min)
                or (b2.value.max is not None and b1.value.min is not None and b2.value.max == b1.value.min)
            ):
                found_touch = True
                break
        if found_touch:
            break
    if found_touch:
        hits["budget_touching_ranges"].append({
            "conversation_id": cid,
            "gold": gold,
            "budget_rule_fired": "BUDGET_DISCREPANCY" in fired_rules,
        })

    # 2. Negative stance on a budget range
    neg_budgets = [r for r in budgets if r.stance == "negative"]
    if neg_budgets:
        hits["budget_negative_stance"].append({
            "conversation_id": cid,
            "gold": gold,
            "neg_count": len(neg_budgets),
            "budget_rule_fired": "BUDGET_DISCREPANCY" in fired_rules,
        })

    # 3. Schedule records with identical dates and mixed stances
    scheds = [r for r in records if r.category == "Schedule"]
    by_dates: dict[tuple[str | None, str | None], set[str]] = defaultdict(set)
    for s in scheds:
        by_dates[(s.value.start_date, s.value.end_date)].add(s.stance)
    if any(len(sts) > 1 for sts in by_dates.values()):
        hits["schedule_identical_dates_mixed_stances"].append({
            "conversation_id": cid,
            "gold": gold,
            "sched_date_overlap_fired": "SCHEDULE_DATE_OVERLAP" in fired_rules,
            "sched_tod_fired": "SCHEDULE_TIME_OF_DAY" in fired_rules,
        })

    # 4. Member with contradictory records (same member + category + normalized item, different stance)
    seen: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    for r in records:
        if r.category in ("Destination", "Activity"):
            item_key = normalize_name(r.value.name, category=r.category, config=conflict_cfg)
        elif r.category == "Budget":
            item_key = str(r.value.scope)
        elif r.category == "Schedule":
            item_key = "default"
        else:
            item_key = json.dumps(r.value if isinstance(r.value, dict) else r.value.model_dump(), sort_keys=True)
        seen[(r.member, r.category, item_key)].add(r.stance)

    contra_cats = sorted({cat for (_, cat, _), sts in seen.items() if len(sts) > 1})
    if contra_cats:
        hits["member_contradictory_records"].append({
            "conversation_id": cid,
            "gold": gold,
            "categories": contra_cats,
            "fired_rules": sorted(set(fired_rules)),
        })

    return hits


def run_diagnostic(
    config_path: str | Path = "configs/config.yaml",
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run rule-based conflict diagnostic across all generated conversations."""
    cfg = load_config(config_path)
    seed = int(cfg.get("seed", 42))
    ml_cfg = cfg.get("conflict", {}).get("ml", {})
    data_path = Path(ml_cfg.get("data_path", "data/group_decision_custom/generated.jsonl"))
    splits_path = Path(ml_cfg.get("splits_path", "data/custom/conflict_splits.json"))
    out_path = Path(output_path or ml_cfg.get("diagnostic_json", "reports/conflict_rules_on_custom.json"))

    conversations = load_conversations(data_path)
    splits = create_or_load_splits(conversations, splits_path=splits_path, seed=seed)
    conflict_cfg = load_conflict_config()

    gold_types: list[str] = []
    pred_types: list[str] = []
    candidates_per_conv: list[int] = []
    total_quirks = Counter()

    fp_examples_by_rule: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    fp_counts_by_rule: dict[str, Counter[str]] = defaultdict(Counter)
    fn_examples_by_type: dict[str, list[str]] = defaultdict(list)
    fn_counts_by_type: Counter[str] = Counter()

    # Track binary "any candidate of gold type fired" recall (rule ceiling)
    type_rule_ceiling: dict[str, dict[str, int]] = {
        t: {"gold_count": 0, "any_rule_candidate_fired": 0} for t in CONFLICT_ONLY_TYPES
    }

    quirk_records: dict[str, list[dict[str, Any]]] = {
        "budget_touching_ranges": [],
        "budget_negative_stance": [],
        "schedule_identical_dates_mixed_stances": [],
        "member_contradictory_records": [],
    }

    for conv in conversations:
        cid = str(conv["conversation_id"])
        gold = str(conv.get("conflict_type", "None"))
        records, rec_quirks = build_records_from_messages(conv.get("messages", []), coerce_night_to_evening=True)
        total_quirks.update(rec_quirks)

        candidates = detect_conflicts(records, config=conflict_cfg)
        candidates_per_conv.append(len(candidates))

        pred = pick_rules_only_prediction(candidates)
        gold_types.append(gold)
        pred_types.append(pred)

        fired_types = {str(c["type"]) for c in candidates}
        if gold in type_rule_ceiling:
            type_rule_ceiling[gold]["gold_count"] += 1
            if gold in fired_types:
                type_rule_ceiling[gold]["any_rule_candidate_fired"] += 1
            else:
                fn_counts_by_type[gold] += 1
                if len(fn_examples_by_type[gold]) < 3:
                    fn_examples_by_type[gold].append(cid)

        # False positive patterns per rule_id (rule fired a type that != gold)
        for c in candidates:
            rid = str(c["rule_id"])
            ctype = str(c["type"])
            if ctype != gold:
                pattern = f"gold={gold}->rule_fired={ctype}"
                fp_counts_by_rule[rid][pattern] += 1
                if len(fp_examples_by_rule[rid][pattern]) < 3:
                    if cid not in fp_examples_by_rule[rid][pattern]:
                        fp_examples_by_rule[rid][pattern].append(cid)

        # Quirk tracking
        q_hits = _detect_data_quirks_for_conversation(conv, records, candidates, conflict_cfg)
        for qk, qlist in q_hits.items():
            quirk_records[qk].extend(qlist)

    fp_patterns_summary: dict[str, list[dict[str, Any]]] = {}
    for rid in RULE_PRIORITY_ORDER:
        items = []
        for pat, cnt in fp_counts_by_rule.get(rid, Counter()).most_common(5):
            items.append({
                "pattern": pat,
                "count": int(cnt),
                "example_conversation_ids": fp_examples_by_rule[rid][pat],
            })
        fp_patterns_summary[rid] = items

    ceiling_summary = {
        t: {
            "gold_count": v["gold_count"],
            "any_rule_candidate_fired": v["any_rule_candidate_fired"],
            "recall_ceiling": round(v["any_rule_candidate_fired"] / v["gold_count"], 4) if v["gold_count"] else 0.0,
        }
        for t, v in type_rule_ceiling.items()
    }

    # Summarize quirk behaviors
    quirk_summary = {
        "schema_coercions": dict(total_quirks),
        "budget_touching_ranges": {
            "conversations": len(quirk_records["budget_touching_ranges"]),
            "budget_rule_fired": sum(1 for x in quirk_records["budget_touching_ranges"] if x["budget_rule_fired"]),
            "gold_budget_count": sum(1 for x in quirk_records["budget_touching_ranges"] if x["gold"] == "Budget"),
            "examples": quirk_records["budget_touching_ranges"][:3],
        },
        "budget_negative_stance": {
            "conversations": len(quirk_records["budget_negative_stance"]),
            "budget_rule_fired": sum(1 for x in quirk_records["budget_negative_stance"] if x["budget_rule_fired"]),
            "gold_budget_count": sum(1 for x in quirk_records["budget_negative_stance"] if x["gold"] == "Budget"),
            "examples": quirk_records["budget_negative_stance"][:3],
        },
        "schedule_identical_dates_mixed_stances": {
            "conversations": len(quirk_records["schedule_identical_dates_mixed_stances"]),
            "date_overlap_fired": sum(1 for x in quirk_records["schedule_identical_dates_mixed_stances"] if x["sched_date_overlap_fired"]),
            "time_of_day_fired": sum(1 for x in quirk_records["schedule_identical_dates_mixed_stances"] if x["sched_tod_fired"]),
            "gold_schedule_count": sum(1 for x in quirk_records["schedule_identical_dates_mixed_stances"] if x["gold"] == "Schedule"),
            "examples": quirk_records["schedule_identical_dates_mixed_stances"][:3],
        },
        "member_contradictory_records": {
            "conversations": len(quirk_records["member_contradictory_records"]),
            "gold_none_count": sum(1 for x in quirk_records["member_contradictory_records"] if x["gold"] == "None"),
            "examples": quirk_records["member_contradictory_records"][:3],
        },
    }

    suggested_rule_changes = [
        "Budget rule ignores stance='negative' on budget ranges; consider treating explicit negative stance on a range differently or inverting/excluding it from positive-range overlap checks.",
        "Budget ranges touching at a single boundary point (e.g. [10000, 20000] vs [20000, 30000]) yield overlap_ratio=0.0 and gap=0.0, triggering soft BUDGET_DISCREPANCY; consider a boundary-touch tolerance.",
        "Schedule deduplication collapses every member to a single key ('Schedule', 'default'), dropping earlier alternative dates; consider deduplicating per (member, start_date, end_date) and checking stance disagreements on identical dates.",
        "ScheduleValue.time_of_day schema rejects 'night' (126 occurrences in generated.jsonl); consider adding 'night' to ScheduleValue.time_of_day Literal.",
        "DEST_SOFT fires whenever two members pick different destinations without a shared positive vote even when the conversation's primary conflict is elsewhere (e.g., Activity/Budget/Schedule) or None; consider requiring stronger corroboration or relying on the ML confirmation layer.",
    ]

    report = {
        "data_path": str(data_path),
        "splits_path": str(splits_path),
        "split_counts": {k: len(v) for k, v in splits.items()},
        "num_conversations": len(conversations),
        "rule_priority_order": {
            "severity_first": ["hard", "soft"],
            "rule_id_order": RULE_PRIORITY_ORDER,
            "note": (
                "For conversation-level rules-only single-label prediction, the first "
                "candidate sorted by (severity=='hard' first, rule_id_order) is chosen; "
                "if no candidate fires, prediction is 'None'."
            ),
        },
        "candidates_per_conversation": {
            "total_candidates": int(sum(candidates_per_conv)),
            "mean": round(float(np.mean(candidates_per_conv)), 3),
            "median": round(float(np.median(candidates_per_conv)), 3),
            "min": int(min(candidates_per_conv)) if candidates_per_conv else 0,
            "max": int(max(candidates_per_conv)) if candidates_per_conv else 0,
            "distribution": {str(k): int(v) for k, v in sorted(Counter(candidates_per_conv).items())},
        },
        "conversation_level_metrics": compute_per_type_prf(gold_types, pred_types, CONFLICT_TYPES_ORDER),
        "confusion_matrix": compute_confusion_matrix_dict(gold_types, pred_types, CONFLICT_TYPES_ORDER),
        "rule_recall_ceiling_by_type": ceiling_summary,
        "false_positive_patterns_by_rule_id": fp_patterns_summary,
        "false_negative_conversations_by_gold_type": {
            t: {"count": int(fn_counts_by_type[t]), "example_conversation_ids": fn_examples_by_type[t]}
            for t in CONFLICT_ONLY_TYPES
        },
        "data_quirks": quirk_summary,
        "suggested_rule_changes_text_only": suggested_rule_changes,
        "note": (
            "Rules were NOT modified. Gold labels are single conversation-level conflict types "
            "from a synthetic generator, so secondary legitimate conflicts appear as false positives."
        ),
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"[*] Saved rule diagnostic report to: {out_path.resolve()}")
    print(
        f"[*] Conversations: {len(conversations)}, Total rule candidates: {sum(candidates_per_conv)}, "
        f"Mean/conv: {report['candidates_per_conversation']['mean']}"
    )
    print(f"[*] Schema coercions: {dict(total_quirks)}")
    print(f"[*] Conversation-level rule metrics: " + ", ".join(
        f"{t}=F1:{report['conversation_level_metrics'][t]['f1']:.3f} (ceil:{ceiling_summary[t]['recall_ceiling']:.3f})"
        for t in CONFLICT_ONLY_TYPES
    ))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run unmodified conflict rules diagnostic on custom conversations.")
    parser.add_argument("--config", type=str, default="configs/config.yaml")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()
    run_diagnostic(config_path=args.config, output_path=args.output)


if __name__ == "__main__":
    main()
