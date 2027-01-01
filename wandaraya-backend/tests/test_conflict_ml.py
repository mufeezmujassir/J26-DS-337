"""Offline CPU pytest suite for Step 9b: ML confirmation layer for conflict detection."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pytest

from app.group_decision.conflict.rules import detect_conflicts
from app.group_decision.conflict.diagnose_rules import build_records_from_messages, create_or_load_splits
from app.group_decision.conflict.ml import confirm_conflicts, detect_conflicts_hybrid
from app.group_decision.conflict.ml_data import label_candidate
from app.group_decision.conflict.ml_features import (
    build_features,
    build_gold_emotion_signals,
    get_ordered_feature_names,
)
from app.group_decision.conflict.ml_train import run_training_pipeline, select_threshold


def test_label_candidate_all_types_and_none() -> None:
    for ctype in ("Destination", "Activity", "Budget", "Schedule"):
        cand = {"type": ctype, "members": ["Alice", "Bob"]}
        # Match type and disagreeing member -> (1, 1)
        assert label_candidate(cand, ctype, ["Bob"]) == (1, 1)
        # Match type, wrong member -> (0, 1)
        assert label_candidate(cand, ctype, ["Charlie"]) == (0, 1)
        # Wrong type -> (0, 0)
        other = "Budget" if ctype != "Budget" else "Schedule"
        assert label_candidate(cand, other, ["Bob"]) == (0, 0)
        # None conversation -> always (0, 0)
        assert label_candidate(cand, "None", []) == (0, 0)


def test_splits_disjoint_and_stratified(tmp_path: Path) -> None:
    convs = []
    idx = 0
    for ctype in ("Destination", "Activity", "Budget", "Schedule", "None"):
        for _ in range(20):
            convs.append({"conversation_id": f"c_{idx:03d}", "conflict_type": ctype})
            idx += 1

    splits = create_or_load_splits(convs, splits_path=tmp_path / "splits.json", seed=42)
    s_tr, s_va, s_te = set(splits["train"]), set(splits["val"]), set(splits["test"])
    assert not (s_tr & s_va)
    assert not (s_tr & s_te)
    assert not (s_va & s_te)
    assert len(s_tr) + len(s_va) + len(s_te) == 100
    assert len(s_tr) == 70 and len(s_va) == 15 and len(s_te) == 15

    ct_by_id = {c["conversation_id"]: c["conflict_type"] for c in convs}
    for sp_name in ("train", "val", "test"):
        present_types = {ct_by_id[cid] for cid in splits[sp_name]}
        assert present_types == {"Destination", "Activity", "Budget", "Schedule", "None"}


def test_feature_builder_deterministic_groups_and_ignores_intended() -> None:
    messages = [
        {
            "msg_id": "m1",
            "member": "Alice",
            "text": "Let's go to Yala!",
            "emotions": ["excitement"],
            "preferences": [{"category": "Destination", "stance": "positive", "value": {"name": "Yala"}}],
        },
        {
            "msg_id": "m2",
            "member": "Bob",
            "text": "No, Yala is way too far.",
            "emotions": ["annoyance"],
            "preferences": [{"category": "Destination", "stance": "negative", "value": {"name": "yala"}}],
        },
        {
            "msg_id": "m3",
            "member": "Charlie",
            "text": "I'm okay with anything.",
            "emotions": ["neutral"],
            "preferences": [],
        },
    ]
    records, _ = build_records_from_messages(messages)
    cands = detect_conflicts(records)
    assert len(cands) == 1
    cand = cands[0]
    emo_signals = build_gold_emotion_signals(messages, fixed_intensity=0.5)

    cfg_with_intended = {
        "_emotion_mode": "gold",
        "_all_candidates": cands,
        "intended": {"disagrees": ["Bob"], "conflict_type": "Destination", "minority_member": "Bob"},
        "consensus_outcome": {"result": "majority_wins"},
    }
    cfg_without_intended = {
        "_emotion_mode": "gold",
        "_all_candidates": cands,
    }

    f1 = build_features(cand, records, messages, emo_signals, cfg_with_intended)
    f2 = build_features(cand, records, messages, emo_signals, cfg_without_intended)
    assert f1 == f2

    # Rule group
    assert f1["rule_id_DEST_HARD"] == 1.0
    assert f1["rule_id_DEST_SOFT"] == 0.0
    assert f1["severity_hard"] == 1.0
    assert f1["type_Destination"] == 1.0
    assert f1["number_of_members_involved"] == 2.0
    assert f1["number_of_supporters"] == 1.0
    assert f1["number_of_opponents"] == 1.0

    # Context group
    assert f1["group_size"] == 3.0
    assert abs(f1["share_of_members_involved"] - (2.0 / 3.0)) < 1e-5
    assert f1["num_candidates_in_conversation"] == 1.0
    assert f1["num_candidates_same_type"] == 1.0
    assert f1["num_messages_mentioning_disputed_item"] == 2.0
    assert f1["first_disagreement_rel_pos"] == 0.5  # index 1 of [0, 1, 2]

    # Emotion group
    assert f1["emo_neg_max_intensity"] == 0.5
    assert f1["emo_count_annoyance"] == 1.0
    assert f1["emo_count_positive"] == 1.0
    assert f1["emo_count_anger"] == 0.0
    assert f1["emo_conv_mean_neg_intensity"] > 0.0

    # emotion_mode == "none" omits emotion features
    f_none = build_features(cand, records, messages, emo_signals, {"_emotion_mode": "none", "_all_candidates": cands})
    assert list(f_none.keys()) == get_ordered_feature_names("none")


def test_threshold_selection_reaches_precision_target_and_fallback() -> None:
    y_true = np.array([0, 0, 0, 1, 1, 1])
    probs = np.array([0.1, 0.2, 0.4, 0.5, 0.7, 0.9])
    t, reason = select_threshold(y_true, probs, precision_target=0.90)
    assert reason.startswith("precision_target")
    preds = (probs >= t).astype(int)
    prec = (preds & y_true).sum() / max(preds.sum(), 1)
    assert prec >= 0.90

    # Impossible precision target -> max_f0.5_fallback
    y_bad = np.array([1, 0, 0, 0])
    p_bad = np.array([0.2, 0.6, 0.7, 0.8])
    _, fb_reason = select_threshold(y_bad, p_bad, precision_target=0.99)
    assert fb_reason == "max_f0.5_fallback"


def test_hybrid_enabled_false_and_missing_model_fallback(tmp_path: Path) -> None:
    records = [
        {"member": "Alice", "category": "Destination", "stance": "positive", "value": {"name": "ella"}},
        {"member": "Bob", "category": "Destination", "stance": "negative", "value": {"name": "ella"}},
    ]
    rule_out = detect_conflicts(records)

    # enabled=false returns EXACT rule output (no extra keys)
    cfg_disabled = {"conflict": {"ml": {"enabled": False, "model_path": str(tmp_path / "missing.joblib")}}}
    hybrid_disabled = detect_conflicts_hybrid(records, config=cfg_disabled)
    assert hybrid_disabled == rule_out

    # enabled=true with missing model returns fallback with confirmed=True, confidence=None
    cfg_missing = {"conflict": {"ml": {"enabled": True, "model_path": str(tmp_path / "missing.joblib")}}}
    hybrid_missing = detect_conflicts_hybrid(records, config=cfg_missing)
    assert len(hybrid_missing) == len(rule_out)
    for item in hybrid_missing:
        assert item["confirmed"] is True
        assert item["confidence"] is None
        assert isinstance(item["explanation"], list)


def test_end_to_end_tiny_training_keys_and_seed_reproducibility(tmp_path: Path) -> None:
    """Train on tiny synthetic JSONL fixture twice with same seed and verify identical results."""
    convs = []
    cid = 0
    for split_group in range(10):
        # Destination conflict
        convs.append({
            "conversation_id": f"c_{cid:03d}",
            "conflict_type": "Destination",
            "intended": {"disagrees": ["Bob"]},
            "messages": [
                {"msg_id": f"m_{cid}_1", "member": "Alice", "text": "Let's go to ella", "emotions": ["joy"], "preferences": [{"category": "Destination", "stance": "positive", "value": {"name": "ella"}}]},
                {"msg_id": f"m_{cid}_2", "member": "Bob", "text": "No hate ella!", "emotions": ["annoyance"], "preferences": [{"category": "Destination", "stance": "negative", "value": {"name": "ella"}}]},
                {"msg_id": f"m_{cid}_3", "member": "Cara", "text": "Kandy maybe", "emotions": ["neutral"], "preferences": [{"category": "Destination", "stance": "positive", "value": {"name": "kandy"}}]},
            ],
        })
        cid += 1
        # None conversation with two destinations (false positive DEST_SOFT candidate)
        convs.append({
            "conversation_id": f"c_{cid:03d}",
            "conflict_type": "None",
            "intended": {"disagrees": []},
            "messages": [
                {"msg_id": f"m_{cid}_1", "member": "Alice", "text": "Galle sounds nice", "emotions": ["approval"], "preferences": [{"category": "Destination", "stance": "positive", "value": {"name": "galle"}}]},
                {"msg_id": f"m_{cid}_2", "member": "Bob", "text": "Colombo is cool too", "emotions": ["joy"], "preferences": [{"category": "Destination", "stance": "positive", "value": {"name": "colombo"}}]},
                {"msg_id": f"m_{cid}_3", "member": "Cara", "text": "Both work for me", "emotions": ["optimism"], "preferences": []},
            ],
        })
        cid += 1

    data_path = tmp_path / "gen.jsonl"
    data_path.write_text("\n".join(json.dumps(c) for c in convs), encoding="utf-8")

    import yaml

    def _run_once(tag: str) -> tuple[dict, Path]:
        run_dir = tmp_path / tag
        cfg = {
            "seed": 42,
            "conflict": {
                "ml": {
                    "enabled": True,
                    "data_path": str(data_path),
                    "splits_path": str(run_dir / "splits.json"),
                    "emotion_signals_cache": str(run_dir / "emo.json"),
                    "model_dir": str(run_dir / "model"),
                    "model_path": str(run_dir / "model" / "model.joblib"),
                    "model_type": "logistic_regression",
                    "threshold_strategy": "global",
                    "threshold": 0.5,
                    "precision_target": 0.90,
                    "emotion_mode": "gold",
                    "cv_folds": 2,
                    "bootstrap_draws": 50,
                    "diagnostic_json": str(run_dir / "diag.json"),
                    "results_json": str(run_dir / "results.json"),
                    "figures_dir": str(run_dir / "figs"),
                }
            },
        }
        cfg_path = run_dir / "config.yaml"
        run_dir.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
        res = run_training_pipeline(config_path=cfg_path)
        return res, cfg_path

    res1, cfg1 = _run_once("run1")
    res2, _ = _run_once("run2")

    assert res1["label_results"] == res2["label_results"]
    assert res1["strict_label_results"] == res2["strict_label_results"]

    # Confirm runtime hybrid inference output keys & value ranges
    loaded_cfg = yaml.safe_load(cfg1.read_text(encoding="utf-8"))
    msgs = convs[0]["messages"]
    recs, _ = build_records_from_messages(msgs)
    out = detect_conflicts_hybrid(recs, messages=msgs, config=loaded_cfg)
    assert len(out) >= 1
    for item in out:
        assert isinstance(item["confirmed"], bool)
        assert isinstance(item["confidence"], float) and 0.0 <= item["confidence"] <= 1.0
        assert isinstance(item["explanation"], list) and len(item["explanation"]) <= 3
        assert all(isinstance(s, str) for s in item["explanation"])
