"""TF-IDF + OneVsRest Logistic Regression baseline for preference category classification.

Part of WANDARAYA Component 3 (Step 5b).
Multi-label classification over 8 travel preference categories:
Destination, Activity, Budget, Food, Accommodation, Schedule, Transport, Travel Style.
Messages with no preference receive an all-zero label vector and are included in all splits.

Reuses `evaluate_model` (same metrics computation as the emotion baseline), `set_seed`,
`load_config`, `tune_global_threshold`, and `save_results_json` from `scripts.emotion_baseline`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier

# Ensure wandaraya-backend root is on sys.path for direct script execution
BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

# Reuse emotion baseline utilities (do not duplicate compute_metrics / evaluate_model)
from scripts.emotion_baseline import (
    evaluate_model as compute_metrics,
    load_config,
    save_results_json,
    set_seed,
    tune_global_threshold,
)

DEFAULT_PREFERENCE_CATEGORIES: list[str] = [
    "Destination",
    "Activity",
    "Budget",
    "Food",
    "Accommodation",
    "Schedule",
    "Transport",
    "Travel Style",
]


def _extract_label_vector(record: Mapping[str, Any], categories: Sequence[str]) -> list[int]:
    """Extract an 8-dim binary label vector from a message record.

    Supports:
    - `labels`: pre-encoded binary list aligned with `categories`
    - individual binary category keys matching `categories`
    - `preferences`: list of dicts containing a `category` key
    Messages with no preference return an all-zero vector.
    """
    num_classes = len(categories)
    cat_to_idx = {c: i for i, c in enumerate(categories)}
    cat_lower_to_idx = {c.lower(): i for i, c in enumerate(categories)}

    if "preferences" in record and isinstance(record["preferences"], list):
        vec = [0] * num_classes
        for pref in record["preferences"]:
            if isinstance(pref, Mapping):
                cat = pref.get("category")
            else:
                cat = pref
            if cat is None:
                continue
            cat_str = str(cat).strip()
            if cat_str in cat_to_idx:
                vec[cat_to_idx[cat_str]] = 1
            elif cat_str.lower() in cat_lower_to_idx:
                vec[cat_lower_to_idx[cat_str.lower()]] = 1
            else:
                raise ValueError(f"Unknown preference category {cat_str!r} in record {record.get('id')!r}")
        return vec

    if "labels" in record and isinstance(record["labels"], list):
        raw_labels = record["labels"]
        if len(raw_labels) != num_classes:
            raise ValueError(
                f"Record {record.get('id')!r} has {len(raw_labels)} labels; expected {num_classes}."
            )
        return [1 if int(v) != 0 else 0 for v in raw_labels]

    if any(c in record for c in categories):
        return [1 if int(record.get(c, 0)) != 0 else 0 for c in categories]

    return [0] * num_classes


def load_preference_split(
    json_path: str | Path,
    categories: Sequence[str] = DEFAULT_PREFERENCE_CATEGORIES,
) -> tuple[list[str], np.ndarray, list[str | None], list[str]]:
    """Load a single pre-split JSON file without re-splitting or dropping no-preference messages.

    Returns:
        texts: List of message texts (length N).
        y: Binary indicator matrix of shape (N, len(categories)), dtype int32.
        conflict_types: List of conversation conflict type strings (or None if absent).
        ids: List of record IDs.
    """
    path = Path(json_path)
    if not path.is_file():
        raise FileNotFoundError(f"Preference split file not found: {path.resolve()}")

    with open(path, "r", encoding="utf-8") as f:
        records = json.load(f)

    if not isinstance(records, list):
        raise ValueError(f"Expected a JSON list of messages in {path}, got {type(records).__name__}.")

    texts: list[str] = []
    label_rows: list[list[int]] = []
    conflict_types: list[str | None] = []
    ids: list[str] = []

    for idx, rec in enumerate(records):
        if not isinstance(rec, Mapping):
            raise ValueError(f"Expected object at index {idx} in {path}.")
        texts.append(str(rec.get("text", "")))
        label_rows.append(_extract_label_vector(rec, categories))
        ct = rec.get("conflict_type")
        conflict_types.append(str(ct).strip() if ct is not None and str(ct).strip() else None)
        ids.append(str(rec.get("id", idx)))

    y = (
        np.asarray(label_rows, dtype=np.int32)
        if label_rows
        else np.zeros((0, len(categories)), dtype=np.int32)
    )
    return texts, y, conflict_types, ids


def load_preference_splits(
    data_dir: str | Path = "data/group_decision_custom",
    train_file: str = "train.json",
    val_file: str = "val.json",
    test_file: str = "test.json",
    categories: Sequence[str] = DEFAULT_PREFERENCE_CATEGORIES,
) -> tuple[
    dict[str, list[str]],
    dict[str, np.ndarray],
    dict[str, list[str | None]],
    list[str],
]:
    """Load official train/val/test preference splits from disk."""
    base = Path(data_dir)
    split_files = {"train": train_file, "validation": val_file, "test": test_file}

    texts_by_split: dict[str, list[str]] = {}
    labels_by_split: dict[str, np.ndarray] = {}
    conflict_types_by_split: dict[str, list[str | None]] = {}

    for split_key, fname in split_files.items():
        texts, y, conflict_types, _ = load_preference_split(base / fname, categories=categories)
        texts_by_split[split_key] = texts
        labels_by_split[split_key] = y
        conflict_types_by_split[split_key] = conflict_types
        no_pref_count = int((y.sum(axis=1) == 0).sum()) if len(y) else 0
        print(
            f"    Loaded {split_key} split ({fname}): {len(texts):,} messages "
            f"({no_pref_count:,} no-preference)"
        )

    return texts_by_split, labels_by_split, conflict_types_by_split, list(categories)


def train_vectorizer_and_classifier(
    train_texts: list[str],
    y_train: np.ndarray,
    val_texts: list[str],
    test_texts: list[str],
    vectorizer_cfg: Mapping[str, Any],
    classifier_cfg: Mapping[str, Any],
    seed: int = 42,
) -> tuple[TfidfVectorizer, OneVsRestClassifier, Any, Any, Any]:
    """Fit TF-IDF on train split only and train OneVsRest Logistic Regression."""
    ngram_range = tuple(vectorizer_cfg.get("ngram_range", [1, 2]))
    max_features = int(vectorizer_cfg.get("max_features", 30000))
    sublinear_tf = bool(vectorizer_cfg.get("sublinear_tf", True))

    print(
        f"[*] Fitting TfidfVectorizer (ngram_range={ngram_range}, "
        f"max_features={max_features}, sublinear_tf={sublinear_tf}) on train split only..."
    )
    vectorizer = TfidfVectorizer(
        ngram_range=ngram_range,
        max_features=max_features,
        sublinear_tf=sublinear_tf,
    )
    X_train_vec = vectorizer.fit_transform(train_texts)
    X_val_vec = vectorizer.transform(val_texts)
    X_test_vec = vectorizer.transform(test_texts)
    print(f"    TF-IDF vocabulary size: {len(vectorizer.vocabulary_):,} features")

    solver = str(classifier_cfg.get("solver", "lbfgs"))
    max_iter = int(classifier_cfg.get("max_iter", 1000))
    class_weight = classifier_cfg.get("class_weight", "balanced")
    n_jobs = int(classifier_cfg.get("n_jobs", 1))

    print(
        f"[*] Training OneVsRestClassifier(LogisticRegression("
        f"solver='{solver}', max_iter={max_iter}, class_weight='{class_weight}'))..."
    )
    base_lr = LogisticRegression(
        solver=solver,
        max_iter=max_iter,
        class_weight=class_weight,
        random_state=seed,
    )
    clf = OneVsRestClassifier(base_lr, n_jobs=n_jobs)
    clf.fit(X_train_vec, y_train)
    print(f"    Fitted {len(clf.estimators_)} binary estimators.")
    return vectorizer, clf, X_train_vec, X_val_vec, X_test_vec


def compute_no_preference_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
) -> dict[str, Any]:
    """Compute share of 'no preference' (all-zero true vector) messages predicted correctly."""
    true_no_pref = y_true.sum(axis=1) == 0
    pred_no_pref = y_pred.sum(axis=1) == 0
    total = int(true_no_pref.sum())
    correct = int((true_no_pref & pred_no_pref).sum())
    accuracy = round(correct / total, 4) if total > 0 else None
    return {
        "total": total,
        "correct": correct,
        "accuracy": accuracy,
        "predicted_no_preference_total": int(pred_no_pref.sum()),
    }


def evaluate_by_conflict_type(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    conflict_types: Sequence[str | None],
    categories: list[str],
) -> tuple[dict[str, dict[str, Any]], str]:
    """Compute evaluation metrics grouped by conversation conflict type when available."""
    present = [ct for ct in conflict_types if ct is not None]
    if not present:
        return (
            {},
            "conflict_type metadata is not present in the provided split files; "
            "per-conflict-type breakdown could not be computed.",
        )

    grouped_results: dict[str, dict[str, Any]] = {}
    unique_types = sorted({ct if ct is not None else "unknown" for ct in conflict_types})
    ct_array = [ct if ct is not None else "unknown" for ct in conflict_types]

    for ct_name in unique_types:
        idxs = [i for i, v in enumerate(ct_array) if v == ct_name]
        yt = y_true[idxs]
        yp = y_pred[idxs]
        metrics = compute_metrics(yt, yp, categories)
        metrics["support_messages"] = len(idxs)
        metrics["no_preference"] = compute_no_preference_metrics(yt, yp)
        grouped_results[ct_name] = metrics

    return grouped_results, "ok"


def plot_preference_per_class_f1(
    per_class_metrics: Mapping[str, Mapping[str, float | int]],
    macro_f1: float,
    output_path: str | Path,
) -> None:
    """Plot and save a styled horizontal bar chart of per-class test F1 scores."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    classes = list(per_class_metrics.keys())
    f1_scores = [float(per_class_metrics[c]["f1"]) for c in classes]

    sorted_pairs = sorted(zip(classes, f1_scores), key=lambda x: x[1], reverse=False)
    sorted_classes = [p[0] for p in sorted_pairs]
    sorted_scores = [p[1] for p in sorted_pairs]

    fig, ax = plt.subplots(figsize=(9, 6), dpi=300)
    bars = ax.barh(sorted_classes, sorted_scores, color="#1f77b4", edgecolor="#0e4b75", height=0.65)

    for bar in bars:
        width = bar.get_width()
        ax.text(
            width + 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"{width:.3f}",
            va="center",
            ha="left",
            fontsize=9,
            color="#222222",
        )

    ax.axvline(
        macro_f1,
        color="#d62728",
        linestyle="--",
        linewidth=1.8,
        label=f"Macro-F1 ({macro_f1:.3f})",
    )
    ax.set_title("Preference Category TF-IDF Baseline: Per-Class F1 (Test Split)", fontsize=13, pad=14)
    ax.set_xlabel("F1 Score", fontsize=11, labelpad=8)
    ax.set_ylabel("Preference Category", fontsize=11, labelpad=8)
    ax.set_xlim(0.0, max(max(sorted_scores, default=0.0) + 0.12, 1.0))
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    ax.legend(loc="lower right", frameon=True)
    plt.tight_layout()

    fig.savefig(out, dpi=300)
    plt.close(fig)
    print(f"[*] Per-class F1 bar chart saved to: {out.resolve()}")


def run_preference_baseline(
    config_path: str | Path = "configs/config.yaml",
) -> dict[str, Any]:
    """Execute the end-to-end Step 5b TF-IDF preference category classification baseline."""
    config = load_config(config_path)
    seed = int(config.get("seed", 42))
    set_seed(seed)

    pref_cfg = config.get("preference_baseline", {})
    categories = list(pref_cfg.get("categories", DEFAULT_PREFERENCE_CATEGORIES))
    dataset_cfg = pref_cfg.get("dataset", {})
    vectorizer_cfg = pref_cfg.get("vectorizer", {})
    classifier_cfg = pref_cfg.get("classifier", {})
    tuning_cfg = pref_cfg.get("threshold_tuning", {})
    paths_cfg = pref_cfg.get("paths", {})

    # 1. Load pre-split data (no re-splitting, keep all messages including no-preference)
    print("[*] Loading preference category splits...")
    texts_by_split, labels_by_split, conflict_types_by_split, categories = load_preference_splits(
        data_dir=dataset_cfg.get("data_dir", "data/group_decision_custom"),
        train_file=dataset_cfg.get("train_file", "train.json"),
        val_file=dataset_cfg.get("val_file", "val.json"),
        test_file=dataset_cfg.get("test_file", "test.json"),
        categories=categories,
    )

    # 2. Fit TF-IDF on train only & train OneVsRest Logistic Regression
    vectorizer, clf, X_train_vec, X_val_vec, X_test_vec = train_vectorizer_and_classifier(
        train_texts=texts_by_split["train"],
        y_train=labels_by_split["train"],
        val_texts=texts_by_split["validation"],
        test_texts=texts_by_split["test"],
        vectorizer_cfg=vectorizer_cfg,
        classifier_cfg=classifier_cfg,
        seed=seed,
    )

    # 3. Tune single global threshold on validation split (maximize macro-F1)
    min_t = float(tuning_cfg.get("min_threshold", 0.05))
    max_t = float(tuning_cfg.get("max_threshold", 0.95))
    step_t = float(tuning_cfg.get("step", 0.02))
    best_threshold, val_macro_f1, _ = tune_global_threshold(
        model=clf,
        X_val_vec=X_val_vec,
        y_val=labels_by_split["validation"],
        min_threshold=min_t,
        max_threshold=max_t,
        step=step_t,
    )

    # 4. Evaluate once on test split using emotion baseline's evaluate_model (compute_metrics)
    print(f"[*] Evaluating on test split with global threshold {best_threshold:.4f}...")
    test_probs = clf.predict_proba(X_test_vec)
    y_test_pred = (test_probs >= best_threshold).astype(np.int32)
    y_test_true = labels_by_split["test"]

    test_metrics = compute_metrics(
        y_true=y_test_true,
        y_pred=y_test_pred,
        label_names=categories,
    )
    no_pref_metrics = compute_no_preference_metrics(y_test_true, y_test_pred)
    test_metrics["no_preference"] = no_pref_metrics

    by_conflict_type, conflict_type_status = evaluate_by_conflict_type(
        y_true=y_test_true,
        y_pred=y_test_pred,
        conflict_types=conflict_types_by_split["test"],
        categories=categories,
    )

    results_payload: dict[str, Any] = {
        "seed": seed,
        "threshold": best_threshold,
        "validation_macro_f1": round(val_macro_f1, 4),
        "categories": categories,
        "split_sizes": {
            "train": len(texts_by_split["train"]),
            "validation": len(texts_by_split["validation"]),
            "test": len(texts_by_split["test"]),
        },
        "config": {
            "dataset": dataset_cfg,
            "vectorizer": vectorizer_cfg,
            "classifier": classifier_cfg,
            "threshold_tuning": tuning_cfg,
        },
        "test_metrics": test_metrics,
        "no_preference_metrics": no_pref_metrics,
        "conflict_type_status": conflict_type_status,
        "by_conflict_type": by_conflict_type,
    }

    # 5. Save outputs
    json_path = paths_cfg.get("results_json", "reports/baseline_preference_results.json")
    figure_path = paths_cfg.get("f1_figure", "reports/figures/baseline_preference_f1.png")
    save_results_json(results_payload, json_path)
    plot_preference_per_class_f1(test_metrics["per_class"], test_metrics["macro_f1"], figure_path)

    return results_payload
