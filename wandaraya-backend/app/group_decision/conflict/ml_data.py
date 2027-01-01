"""Candidate dataset builder for Step 9b conflict ML confirmation layer.

Builds one row per rule-fired candidate from the unmodified `detect_conflicts`.

WEAK-LABEL CAVEAT:
Each conversation carries only a single gold `conflict_type` assigned by the
synthetic generator (None, Destination, Activity, Budget, or Schedule).
Therefore, if a conversation contains a genuine secondary conflict whose type
differs from the conversation's gold `conflict_type`, that candidate is labelled
negative (label=0, strict_label=0). Treat labels as weak conversation-level targets.
"""

from __future__ import annotations

import random
from typing import Any, Mapping, Sequence

from app.group_decision.conflict.normalize import load_conflict_config
from app.group_decision.conflict.rules import detect_conflicts
from app.group_decision.conflict.diagnose_rules import build_records_from_messages


def label_candidate(
    candidate: Mapping[str, Any],
    gold_conflict_type: str,
    disagrees: Sequence[str],
) -> tuple[int, int]:
    """Compute (label, strict_label) for a single rule-fired candidate.

    - `label`: 1 if candidate['type'] == gold_conflict_type (and gold != 'None')
      AND candidate['members'] overlaps with `intended.disagrees`; else 0.
    - `strict_label`: 1 if candidate['type'] == gold_conflict_type (and gold != 'None'),
      ignoring the member check; else 0.
    """
    gold = str(gold_conflict_type or "None")
    if gold == "None":
        return 0, 0

    ctype = str(candidate.get("type", ""))
    if ctype != gold:
        return 0, 0

    strict_label = 1
    cand_members = {str(m).strip().lower() for m in candidate.get("members", [])}
    disagree_members = {str(m).strip().lower() for m in disagrees}
    member_match = bool(cand_members & disagree_members)
    return (1 if member_match else 0), strict_label


def build_candidate_rows(
    conversations: Sequence[Mapping[str, Any]],
    conflict_config: dict[str, Any] | None = None,
    seed: int = 42,
    sample_plausible_negatives: int = 20,
    verbose: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build one dict per rule-fired candidate across conversations.

    Returns:
        rows: List of candidate rows containing `candidate`, `records`, `messages`,
            `all_candidates`, `conversation_id`, `gold_conflict_type`, `disagrees`,
            `label`, `strict_label`, and `plausible_other_conflict`.
        summary: Counts + up to `sample_plausible_negatives` random plausible negative
            candidates for manual inspection.
    """
    cfg = conflict_config or load_conflict_config()
    rows: list[dict[str, Any]] = []
    plausible_negatives: list[dict[str, Any]] = []
    total_quirks = {"schedule_night_coerced_to_evening": 0, "skipped_invalid_records": 0}

    for conv in conversations:
        cid = str(conv["conversation_id"])
        gold = str(conv.get("conflict_type", "None"))
        intended = conv.get("intended") or {}
        disagrees = list(intended.get("disagrees") or [])
        messages = list(conv.get("messages") or [])

        records, quirks = build_records_from_messages(messages, coerce_night_to_evening=True)
        for k, v in quirks.items():
            total_quirks[k] = total_quirks.get(k, 0) + v

        candidates = detect_conflicts(records, config=cfg)
        for cand in candidates:
            lbl, strict_lbl = label_candidate(cand, gold, disagrees)
            # Weak-label audit: rule fired a legitimate conflict type != gold in a non-None conversation
            plausible_other = int(lbl == 0 and gold != "None" and str(cand.get("type", "")) != gold)
            row = {
                "conversation_id": cid,
                "candidate": cand,
                "all_candidates": candidates,
                "records": records,
                "messages": messages,
                "gold_conflict_type": gold,
                "disagrees": disagrees,
                "label": lbl,
                "strict_label": strict_lbl,
                "plausible_other_conflict": plausible_other,
            }
            rows.append(row)
            if plausible_other:
                plausible_negatives.append({
                    "conversation_id": cid,
                    "gold_conflict_type": gold,
                    "rule_id": cand.get("rule_id"),
                    "candidate_type": cand.get("type"),
                    "severity": cand.get("severity"),
                    "members": cand.get("members"),
                    "explanation": cand.get("explanation"),
                })

    rng = random.Random(seed)
    sampled = list(plausible_negatives)
    rng.shuffle(sampled)
    sampled = sampled[:sample_plausible_negatives]

    if verbose and sampled:
        print(
            f"\n[*] Weak-label check: {len(plausible_negatives)} candidates labelled 0 "
            f"have type != gold_conflict_type (genuine secondary conflicts are labelled negative)."
        )
        print(f"    Showing {len(sampled)} random examples for manual review:")
        for i, ex in enumerate(sampled, 1):
            print(
                f"    {i:2d}. [{ex['conversation_id']}] gold={ex['gold_conflict_type']:<11} "
                f"cand={ex['rule_id']} ({ex['severity']}) members={ex['members']}"
            )

    summary = {
        "weak_label_note": (
            "Gold is a single conflict_type per conversation, so a genuine second conflict "
            "whose type differs from gold is labelled negative (weak label)."
        ),
        "total_candidates": len(rows),
        "positives_label": sum(r["label"] for r in rows),
        "negatives_label": sum(1 - r["label"] for r in rows),
        "positives_strict_label": sum(r["strict_label"] for r in rows),
        "negatives_strict_label": sum(1 - r["strict_label"] for r in rows),
        "plausible_other_conflict_count": len(plausible_negatives),
        "plausible_other_conflict_samples_20": sampled,
        "schema_coercions": total_quirks,
    }
    return rows, summary
