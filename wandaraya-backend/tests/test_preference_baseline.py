"""Pytest suite for Step 5b: TF-IDF Preference Category Classification Baseline."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import yaml

from scripts.emotion_baseline import evaluate_model as emotion_evaluate_model
from app.group_decision.preference.baseline import (
    DEFAULT_PREFERENCE_CATEGORIES,
    compute_metrics,
    compute_no_preference_metrics,
    load_config,
    load_preference_split,
    run_preference_baseline,
)

CONFIG_PATH = Path("configs/config.yaml")

REQUIRED_METRIC_KEYS = (
    "subset_accuracy",
    "micro_precision",
    "micro_recall",
    "micro_f1",
    "macro_precision",
    "macro_recall",
    "macro_f1",
    "weighted_precision",
    "weighted_recall",
    "weighted_f1",
    "per_class",
)


def test_reuses_emotion_baseline_metrics_function() -> None:
    """Confirm compute_metrics is imported directly from scripts.emotion_baseline."""
    assert compute_metrics is emotion_evaluate_model


def test_config_preference_baseline_section() -> None:
    assert CONFIG_PATH.is_file()
    cfg = load_config(CONFIG_PATH)
    assert "seed" in cfg
    assert "preference_baseline" in cfg
    pb = cfg["preference_baseline"]
    assert pb["categories"] == DEFAULT_PREFERENCE_CATEGORIES
    assert pb["vectorizer"]["ngram_range"] == [1, 2]
    assert pb["vectorizer"]["max_features"] == 30000
    assert pb["vectorizer"]["sublinear_tf"] is True
    assert pb["classifier"]["max_iter"] == 1000
    assert pb["classifier"]["class_weight"] == "balanced"
    assert pb["paths"]["results_json"] == "reports/baseline_preference_results.json"
    assert pb["paths"]["f1_figure"] == "reports/figures/baseline_preference_f1.png"


def test_load_preference_split_preferences_list_and_all_zero(tmp_path: Path) -> None:
    sample = [
        {
            "id": "m1",
            "text": "Let's eat rice and curry in Galle.",
            "preferences": [{"category": "Food"}, {"category": "Destination"}],
            "conflict_type": "food_conflict",
        },
        {
            "id": "m2",
            "text": "Sounds good to me!",
            "preferences": [],
            "conflict_type": "none",
        },
    ]
    fpath = tmp_path / "sample.json"
    fpath.write_text(json.dumps(sample), encoding="utf-8")

    texts, y, conflict_types, ids = load_preference_split(fpath)
    assert len(texts) == 2
    assert ids == ["m1", "m2"]
    assert y.shape == (2, 8)
    assert y[0, DEFAULT_PREFERENCE_CATEGORIES.index("Food")] == 1
    assert y[0, DEFAULT_PREFERENCE_CATEGORIES.index("Destination")] == 1
    assert y[0].sum() == 2
    assert y[1].sum() == 0
    assert conflict_types == ["food_conflict", "none"]


def test_no_preference_metrics() -> None:
    y_true = np.array([
        [0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0],
        [1, 0, 0, 0, 0, 0, 0, 0],
    ])
    y_pred = np.array([
        [0, 0, 0, 0, 0, 0, 0, 0],
        [0, 1, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0],
    ])
    res = compute_no_preference_metrics(y_true, y_pred)
    assert res["total"] == 2
    assert res["correct"] == 1
    assert res["accuracy"] == 0.5
    assert res["predicted_no_preference_total"] == 2


def test_run_preference_baseline_tiny_fixture_json_keys(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    def _row(rid: str, text: str, active: list[str], conflict_type: str) -> dict:
        row = {
            "id": rid,
            "text": text,
            "labels": [1 if c in active else 0 for c in DEFAULT_PREFERENCE_CATEGORIES],
            "conflict_type": conflict_type,
        }
        for c in DEFAULT_PREFERENCE_CATEGORIES:
            row[c] = 1 if c in active else 0
        return row

    train_rows = [
        _row("t1", "go to galle beach", ["Destination"], "destination"),
        _row("t2", "visit kandy temple", ["Destination"], "destination"),
        _row("t3", "go surfing and hiking", ["Activity"], "activity"),
        _row("t4", "book a budget cheap hostel", ["Budget", "Accommodation"], "budget"),
        _row("t5", "keep costs low cheap trip", ["Budget"], "budget"),
        _row("t6", "eat seafood street food", ["Food"], "food"),
        _row("t7", "stay at boutique hotel resort", ["Accommodation"], "accommodation"),
        _row("t8", "leave friday morning schedule", ["Schedule"], "schedule"),
        _row("t9", "take the train or bus", ["Transport"], "transport"),
        _row("t10", "slow relaxed luxury travel style", ["Travel Style"], "style"),
        _row("t11", "okay sounds good thanks", [], "none"),
        _row("t12", "i will check later", [], "none"),
    ]
    val_rows = [
        _row("v1", "cheap budget meal in galle", ["Budget", "Food", "Destination"], "budget"),
        _row("v2", "take train friday morning", ["Transport", "Schedule"], "schedule"),
        _row("v3", "okay cool", [], "none"),
    ]
    test_rows = [
        _row("e1", "visit galle beach hostel", ["Destination", "Accommodation"], "destination"),
        _row("e2", "eat local food and go hiking", ["Food", "Activity"], "activity"),
        _row("e3", "sure sounds great", [], "none"),
    ]

    (data_dir / "train.json").write_text(json.dumps(train_rows), encoding="utf-8")
    (data_dir / "val.json").write_text(json.dumps(val_rows), encoding="utf-8")
    (data_dir / "test.json").write_text(json.dumps(test_rows), encoding="utf-8")

    results_json = tmp_path / "reports" / "baseline_preference_results.json"
    f1_figure = tmp_path / "reports" / "figures" / "baseline_preference_f1.png"

    cfg = {
        "seed": 123,
        "preference_baseline": {
            "categories": DEFAULT_PREFERENCE_CATEGORIES,
            "dataset": {
                "data_dir": str(data_dir),
                "train_file": "train.json",
                "val_file": "val.json",
                "test_file": "test.json",
            },
            "vectorizer": {
                "ngram_range": [1, 2],
                "max_features": 1000,
                "sublinear_tf": True,
            },
            "classifier": {
                "solver": "lbfgs",
                "max_iter": 1000,
                "class_weight": "balanced",
                "n_jobs": 1,
            },
            "threshold_tuning": {
                "min_threshold": 0.1,
                "max_threshold": 0.9,
                "step": 0.1,
            },
            "paths": {
                "results_json": str(results_json),
                "f1_figure": str(f1_figure),
            },
        },
    }
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    run_preference_baseline(config_path=cfg_path)

    assert results_json.is_file()
    assert f1_figure.is_file()

    payload = json.loads(results_json.read_text(encoding="utf-8"))
    for key in (
        "seed",
        "threshold",
        "validation_macro_f1",
        "categories",
        "split_sizes",
        "config",
        "test_metrics",
        "no_preference_metrics",
        "conflict_type_status",
        "by_conflict_type",
    ):
        assert key in payload, f"Missing top-level key: {key}"

    assert payload["seed"] == 123
    assert 0.0 < payload["threshold"] < 1.0
    assert payload["split_sizes"] == {"train": 12, "validation": 3, "test": 3}

    tm = payload["test_metrics"]
    for key in REQUIRED_METRIC_KEYS:
        assert key in tm, f"Missing test_metrics key: {key}"
    assert "no_preference" in tm
    assert set(tm["per_class"].keys()) == set(DEFAULT_PREFERENCE_CATEGORIES)
    for cat_metrics in tm["per_class"].values():
        for field in ("precision", "recall", "f1", "support"):
            assert field in cat_metrics

    assert payload["conflict_type_status"] == "ok"
    assert set(payload["by_conflict_type"].keys()) == {"activity", "destination", "none"}
    for ct_metrics in payload["by_conflict_type"].values():
        for key in REQUIRED_METRIC_KEYS:
            assert key in ct_metrics
        assert "support_messages" in ct_metrics
        assert "no_preference" in ct_metrics
