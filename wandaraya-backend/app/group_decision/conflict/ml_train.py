"""Training, threshold tuning, ablation, and evaluation for Step 9b conflict ML layer.

Models:
  (a) Rules-only baseline (accept every rule-fired candidate)
  (b) Logistic Regression (StandardScaler, class_weight="balanced", C tuned via GroupKFold)
  (c) HistGradientBoostingClassifier (small depth, class_weight="balanced", tuned via GroupKFold)

All hyperparameter tuning uses 5-fold GroupKFold on TRAIN ONLY (grouped by conversation_id).
Decision thresholds are selected on VALIDATION ONLY (lowest threshold reaching precision_target,
else maximizing F0.5). TEST is evaluated exactly once per model and threshold strategy.

Usage (from wandaraya-backend/):
    python -m src.conflict.ml_train
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, fbeta_score, precision_recall_curve, precision_score, recall_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.group_decision.conflict.normalize import load_conflict_config
from scripts.emotion_baseline import load_config, set_seed
from app.group_decision.conflict.diagnose_rules import (
    CONFLICT_ONLY_TYPES,
    CONFLICT_TYPES_ORDER,
    RULE_PRIORITY_ORDER,
    compute_confusion_matrix_dict,
    create_or_load_splits,
    load_conversations,
    pick_rules_only_prediction,
)
from app.group_decision.conflict.ml_data import build_candidate_rows
from app.group_decision.conflict.ml_features import build_features, get_ordered_feature_names, resolve_emotion_signals


def select_threshold(
    y_true: np.ndarray,
    probs: np.ndarray,
    precision_target: float = 0.90,
    min_t: float = 0.05,
    max_t: float = 0.95,
    step: float = 0.01,
) -> tuple[float, str]:
    """Select the lowest threshold achieving precision >= precision_target, else maximize F0.5."""
    thresholds = np.arange(min_t, max_t + step / 2.0, step)
    best_target_t: float | None = None
    best_f05 = -1.0
    best_f05_t = 0.5

    for t in thresholds:
        t_val = round(float(t), 4)
        preds = (probs >= t_val).astype(int)
        if preds.sum() == 0:
            continue
        prec = float(precision_score(y_true, preds, zero_division=0))
        f05 = float(fbeta_score(y_true, preds, beta=0.5, zero_division=0))
        if prec >= precision_target and best_target_t is None:
            best_target_t = t_val
        if f05 > best_f05:
            best_f05 = f05
            best_f05_t = t_val

    if best_target_t is not None:
        return best_target_t, f"precision_target>={precision_target}"
    return best_f05_t, "max_f0.5_fallback"


def select_per_type_thresholds(
    y_true: np.ndarray,
    probs: np.ndarray,
    types: Sequence[str],
    precision_target: float = 0.90,
) -> tuple[dict[str, float], dict[str, str]]:
    """Select one threshold per conflict type on validation, falling back to global threshold."""
    global_t, global_reason = select_threshold(y_true, probs, precision_target=precision_target)
    per_type: dict[str, float] = {}
    reasons: dict[str, str] = {}
    types_arr = np.asarray(types)
    for ctype in CONFLICT_ONLY_TYPES:
        mask = types_arr == ctype
        if mask.sum() == 0 or y_true[mask].sum() == 0:
            per_type[ctype] = global_t
            reasons[ctype] = f"fallback_global({global_reason})"
        else:
            t, reason = select_threshold(y_true[mask], probs[mask], precision_target=precision_target)
            per_type[ctype] = t
            reasons[ctype] = reason
    return per_type, reasons


def apply_thresholds(
    probs: np.ndarray,
    types: Sequence[str],
    strategy: str,
    global_thr: float,
    per_type_thr: Mapping[str, float],
) -> np.ndarray:
    if strategy == "per_type":
        return np.asarray(
            [1 if p >= float(per_type_thr.get(t, global_thr)) else 0 for p, t in zip(probs, types)],
            dtype=int,
        )
    return (probs >= float(global_thr)).astype(int)


def _candidate_prf(y_true: np.ndarray, y_pred: np.ndarray, types: Sequence[str]) -> dict[str, Any]:
    types_arr = np.asarray(types)
    per_type: dict[str, dict[str, float | int]] = {}
    for ctype in CONFLICT_ONLY_TYPES:
        mask = types_arr == ctype
        yt = y_true[mask]
        yp = y_pred[mask]
        per_type[ctype] = {
            "support": int(yt.sum()),
            "candidates": int(mask.sum()),
            "tp": int(((yt == 1) & (yp == 1)).sum()),
            "fp": int(((yt == 0) & (yp == 1)).sum()),
            "fn": int(((yt == 1) & (yp == 0)).sum()),
            "precision": round(float(precision_score(yt, yp, zero_division=0)), 4),
            "recall": round(float(recall_score(yt, yp, zero_division=0)), 4),
            "f1": round(float(f1_score(yt, yp, zero_division=0)), 4),
        }
    macro_p = float(np.mean([per_type[t]["precision"] for t in CONFLICT_ONLY_TYPES]))
    macro_r = float(np.mean([per_type[t]["recall"] for t in CONFLICT_ONLY_TYPES]))
    macro_f1 = float(np.mean([per_type[t]["f1"] for t in CONFLICT_ONLY_TYPES]))
    overall_p = float(precision_score(y_true, y_pred, zero_division=0))
    overall_r = float(recall_score(y_true, y_pred, zero_division=0))
    overall_f1 = float(f1_score(y_true, y_pred, zero_division=0))
    return {
        "overall": {
            "tp": int(((y_true == 1) & (y_pred == 1)).sum()),
            "fp": int(((y_true == 0) & (y_pred == 1)).sum()),
            "fn": int(((y_true == 1) & (y_pred == 0)).sum()),
            "precision": round(overall_p, 4),
            "recall": round(overall_r, 4),
            "f1": round(overall_f1, 4),
        },
        "macro": {
            "precision": round(macro_p, 4),
            "recall": round(macro_r, 4),
            "f1": round(macro_f1, 4),
        },
        "per_type": per_type,
    }


def _build_feature_matrix(
    rows: Sequence[Mapping[str, Any]],
    emotion_signals: Mapping[str, Mapping[str, Any]],
    emotion_mode: str,
    cfg: Mapping[str, Any],
    conflict_cfg: dict[str, Any],
    feature_names: Sequence[str],
) -> np.ndarray:
    if not rows:
        return np.zeros((0, len(feature_names)), dtype=np.float64)
    mat = np.zeros((len(rows), len(feature_names)), dtype=np.float64)
    for i, r in enumerate(rows):
        feat_cfg = {
            **cfg,
            "_emotion_mode": emotion_mode,
            "_conflict_cfg": conflict_cfg,
            "_all_candidates": r["all_candidates"],
        }
        fdict = build_features(r["candidate"], r["records"], r["messages"], emotion_signals, feat_cfg)
        for j, fname in enumerate(feature_names):
            mat[i, j] = float(fdict[fname])
    return mat


def _conversation_level_eval(
    convs: Sequence[Mapping[str, Any]],
    cand_rows: Sequence[Mapping[str, Any]],
    probs: np.ndarray,
    preds: np.ndarray,
    rules_only: bool = False,
) -> dict[str, Any]:
    """Compute conversation-level confusion matrix and involved-member accuracy."""
    by_conv: dict[str, list[tuple[Mapping[str, Any], float, int]]] = {}
    for row, p, pr in zip(cand_rows, probs, preds):
        by_conv.setdefault(row["conversation_id"], []).append((row["candidate"], float(p), int(pr)))

    gold_list: list[str] = []
    pred_list: list[str] = []
    member_checks_total = 0
    member_checks_correct = 0

    for conv in convs:
        cid = str(conv["conversation_id"])
        gold = str(conv.get("conflict_type", "None"))
        disagrees = {str(m).strip().lower() for m in ((conv.get("intended") or {}).get("disagrees") or [])}
        items = by_conv.get(cid, [])

        if rules_only:
            cands = [x[0] for x in items]
            pred_type = pick_rules_only_prediction(cands)
            # For member accuracy check first priority candidate if gold != None
            chosen_cands = [c for c in cands if str(c.get("type")) == gold]
        else:
            confirmed = [(c, p) for c, p, pr in items if pr == 1]
            if confirmed:
                best_cand, _ = max(confirmed, key=lambda x: x[1])
                pred_type = str(best_cand.get("type", "None"))
                chosen_cands = [best_cand]
            else:
                pred_type = "None"
                chosen_cands = []

        gold_list.append(gold)
        pred_list.append(pred_type)

        if disagrees and chosen_cands:
            member_checks_total += 1
            involved = {str(m).strip().lower() for c in chosen_cands for m in (c.get("members") or [])}
            if involved & disagrees:
                member_checks_correct += 1

    # Recall ceiling on conflict conversations (any rule candidate matches gold type)
    gold_conflicts = [str(c.get("conflict_type", "None")) for c in convs if str(c.get("conflict_type", "None")) != "None"]
    rule_hits = sum(
        1 for c in convs
        if str(c.get("conflict_type", "None")) != "None"
        and any(str(x[0].get("type")) == str(c.get("conflict_type")) for x in by_conv.get(str(c["conversation_id"]), []))
    )
    ceiling = round(rule_hits / len(gold_conflicts), 4) if gold_conflicts else 0.0

    # Overall accuracy across 5 classes
    conv_acc = round(sum(1 for g, p in zip(gold_list, pred_list) if g == p) / len(gold_list), 4) if gold_list else 0.0

    return {
        "confusion_matrix": compute_confusion_matrix_dict(gold_list, pred_list, CONFLICT_TYPES_ORDER),
        "conversation_accuracy": conv_acc,
        "rules_recall_ceiling": ceiling,
        "involved_member_accuracy": {
            "correct": member_checks_correct,
            "total": member_checks_total,
            "accuracy": round(member_checks_correct / member_checks_total, 4) if member_checks_total else None,
        },
    }


def _bootstrap_ci_diff(
    cand_rows: Sequence[Mapping[str, Any]],
    y_true: np.ndarray,
    y_pred_model: np.ndarray,
    y_pred_rules: np.ndarray,
    n_draws: int = 1000,
    seed: int = 42,
) -> dict[str, dict[str, float]]:
    """Bootstrap 95% CIs resampling conversations with replacement."""
    conv_to_idxs: dict[str, list[int]] = {}
    for i, r in enumerate(cand_rows):
        conv_to_idxs.setdefault(r["conversation_id"], []).append(i)
    conv_keys = sorted(conv_to_idxs.keys())
    if not conv_keys:
        return {}

    rng = np.random.default_rng(seed)
    m_precs, m_recs, r_precs, r_recs, d_precs, d_recs = [], [], [], [], [], []
    n_convs = len(conv_keys)

    for _ in range(n_draws):
        sampled = rng.integers(0, n_convs, size=n_convs)
        idxs: list[int] = []
        for si in sampled:
            idxs.extend(conv_to_idxs[conv_keys[si]])
        idx_arr = np.asarray(idxs, dtype=int)
        yt = y_true[idx_arr]
        ym = y_pred_model[idx_arr]
        yr = y_pred_rules[idx_arr]

        mp = float(precision_score(yt, ym, zero_division=0))
        mr = float(recall_score(yt, ym, zero_division=0))
        rp = float(precision_score(yt, yr, zero_division=0))
        rr = float(recall_score(yt, yr, zero_division=0))
        m_precs.append(mp)
        m_recs.append(mr)
        r_precs.append(rp)
        r_recs.append(rr)
        d_precs.append(mp - rp)
        d_recs.append(mr - rr)

    def _ci(vals: list[float]) -> dict[str, float]:
        arr = np.asarray(vals)
        return {
            "mean": round(float(np.mean(arr)), 4),
            "ci95_low": round(float(np.percentile(arr, 2.5)), 4),
            "ci95_high": round(float(np.percentile(arr, 97.5)), 4),
        }

    return {
        "model_precision": _ci(m_precs),
        "model_recall": _ci(m_recs),
        "rules_precision": _ci(r_precs),
        "rules_recall": _ci(r_recs),
        "delta_precision_model_minus_rules": _ci(d_precs),
        "delta_recall_model_minus_rules": _ci(d_recs),
    }


def _tune_and_fit_models(
    X_train: np.ndarray,
    y_train: np.ndarray,
    groups_train: np.ndarray,
    cv_folds: int,
    seed: int,
) -> tuple[Pipeline, dict[str, Any], HistGradientBoostingClassifier, dict[str, Any]]:
    """Tune LR and HistGradientBoostingClassifier via GroupKFold on train only."""
    n_unique_groups = len(set(groups_train.tolist()))
    n_splits = max(2, min(cv_folds, n_unique_groups))
    gkf = GroupKFold(n_splits=n_splits)

    # (b) Logistic Regression: tune C
    best_c = 1.0
    best_lr_f1 = -1.0
    lr_cv_scores: dict[str, float] = {}
    for c_val in (0.01, 0.1, 1.0, 10.0):
        fold_f1s: list[float] = []
        for tr_idx, va_idx in gkf.split(X_train, y_train, groups_train):
            if len(np.unique(y_train[tr_idx])) < 2:
                continue
            pipe = Pipeline([
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(C=c_val, class_weight="balanced", max_iter=1000, random_state=seed)),
            ])
            pipe.fit(X_train[tr_idx], y_train[tr_idx])
            preds = pipe.predict(X_train[va_idx])
            fold_f1s.append(float(f1_score(y_train[va_idx], preds, zero_division=0)))
        mean_f1 = float(np.mean(fold_f1s)) if fold_f1s else 0.0
        lr_cv_scores[str(c_val)] = round(mean_f1, 4)
        if mean_f1 > best_lr_f1:
            best_lr_f1 = mean_f1
            best_c = c_val

    lr_model = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(C=best_c, class_weight="balanced", max_iter=1000, random_state=seed)),
    ])
    lr_model.fit(X_train, y_train)
    lr_info = {"best_C": best_c, "cv_macro_f1_or_binary_f1": round(best_lr_f1, 4), "grid_scores": lr_cv_scores}

    # (c) HistGradientBoostingClassifier: tune small max_depth & learning_rate
    best_gb_params = {"max_depth": 3, "learning_rate": 0.05}
    best_gb_f1 = -1.0
    gb_cv_scores: dict[str, float] = {}
    for max_depth in (2, 3, 4):
        for lr_rate in (0.05, 0.1):
            fold_f1s = []
            for tr_idx, va_idx in gkf.split(X_train, y_train, groups_train):
                if len(np.unique(y_train[tr_idx])) < 2:
                    continue
                clf = HistGradientBoostingClassifier(
                    max_depth=max_depth,
                    learning_rate=lr_rate,
                    max_iter=150,
                    class_weight="balanced",
                    random_state=seed,
                )
                clf.fit(X_train[tr_idx], y_train[tr_idx])
                preds = clf.predict(X_train[va_idx])
                fold_f1s.append(float(f1_score(y_train[va_idx], preds, zero_division=0)))
            mean_f1 = float(np.mean(fold_f1s)) if fold_f1s else 0.0
            key = f"depth={max_depth},lr={lr_rate}"
            gb_cv_scores[key] = round(mean_f1, 4)
            if mean_f1 > best_gb_f1:
                best_gb_f1 = mean_f1
                best_gb_params = {"max_depth": max_depth, "learning_rate": lr_rate}

    gb_model = HistGradientBoostingClassifier(
        max_depth=best_gb_params["max_depth"],
        learning_rate=best_gb_params["learning_rate"],
        max_iter=150,
        class_weight="balanced",
        random_state=seed,
    )
    gb_model.fit(X_train, y_train)
    gb_info = {"best_params": best_gb_params, "cv_binary_f1": round(best_gb_f1, 4), "grid_scores": gb_cv_scores}
    return lr_model, lr_info, gb_model, gb_info


def _evaluate_suite_for_label(
    label_key: str,
    train_rows: Sequence[Mapping[str, Any]],
    val_rows: Sequence[Mapping[str, Any]],
    test_rows: Sequence[Mapping[str, Any]],
    test_convs: Sequence[Mapping[str, Any]],
    X_train: np.ndarray,
    X_val: np.ndarray,
    X_test: np.ndarray,
    feature_names: list[str],
    precision_target: float,
    cv_folds: int,
    bootstrap_draws: int,
    seed: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Train/tune LR & GB for one label definition and evaluate once on test."""
    y_train = np.asarray([int(r[label_key]) for r in train_rows], dtype=int)
    y_val = np.asarray([int(r[label_key]) for r in val_rows], dtype=int)
    y_test = np.asarray([int(r[label_key]) for r in test_rows], dtype=int)
    groups_train = np.asarray([r["conversation_id"] for r in train_rows])
    val_types = [str(r["candidate"]["type"]) for r in val_rows]
    test_types = [str(r["candidate"]["type"]) for r in test_rows]

    lr_model, lr_info, gb_model, gb_info = _tune_and_fit_models(X_train, y_train, groups_train, cv_folds, seed)

    # (a) Rules-only baseline (accept every candidate)
    rules_test_pred = np.ones(len(y_test), dtype=int)
    rules_cand = _candidate_prf(y_test, rules_test_pred, test_types)
    rules_conv = _conversation_level_eval(test_convs, test_rows, rules_test_pred.astype(float), rules_test_pred, rules_only=True)

    model_results: dict[str, Any] = {
        "rules_only": {
            "candidate_metrics": rules_cand,
            "conversation_metrics": rules_conv,
        }
    }
    artifacts: dict[str, Any] = {
        "lr_model": lr_model,
        "gb_model": gb_model,
        "pr_curves": {},
        "best_model_name": None,
        "best_strategy": None,
        "best_global_threshold": 0.5,
        "best_per_type_thresholds": {},
    }

    best_val_f05 = -1.0
    for m_name, model, m_info in [
        ("logistic_regression", lr_model, lr_info),
        ("gradient_boosting", gb_model, gb_info),
    ]:
        val_probs = model.predict_proba(X_val)[:, 1]
        test_probs = model.predict_proba(X_test)[:, 1]

        g_thr, g_reason = select_threshold(y_val, val_probs, precision_target=precision_target)
        pt_thr, pt_reasons = select_per_type_thresholds(y_val, val_probs, val_types, precision_target=precision_target)

        prec_curve, rec_curve, _ = precision_recall_curve(y_test, test_probs)
        artifacts["pr_curves"][m_name] = {
            "precision": [round(float(x), 4) for x in prec_curve],
            "recall": [round(float(x), 4) for x in rec_curve],
        }

        strat_out: dict[str, Any] = {}
        for strat in ("global", "per_type"):
            val_preds = apply_thresholds(val_probs, val_types, strat, g_thr, pt_thr)
            val_f05 = float(fbeta_score(y_val, val_preds, beta=0.5, zero_division=0))
            test_preds = apply_thresholds(test_probs, test_types, strat, g_thr, pt_thr)

            cand_metrics = _candidate_prf(y_test, test_preds, test_types)
            conv_metrics = _conversation_level_eval(test_convs, test_rows, test_probs, test_preds, rules_only=False)

            rules_fp = rules_cand["overall"]["fp"]
            ml_fp = cand_metrics["overall"]["fp"]
            true_pos_total = int(y_test.sum())
            rejected_true = int(((y_test == 1) & (test_preds == 0)).sum())
            recall_lost_share = round(rejected_true / true_pos_total, 4) if true_pos_total > 0 else 0.0

            strat_out[strat] = {
                "threshold_global": g_thr if strat == "global" else None,
                "threshold_per_type": pt_thr if strat == "per_type" else None,
                "threshold_reason": g_reason if strat == "global" else pt_reasons,
                "val_f0.5": round(val_f05, 4),
                "candidate_metrics": cand_metrics,
                "conversation_metrics": conv_metrics,
                "false_positives_before": rules_fp,
                "false_positives_after": ml_fp,
                "false_positives_removed": rules_fp - ml_fp,
                "recall_lost_count": rejected_true,
                "recall_lost_share": recall_lost_share,
                "bootstrap_95_ci_vs_rules": _bootstrap_ci_diff(
                    test_rows, y_test, test_preds, rules_test_pred, n_draws=bootstrap_draws, seed=seed
                ),
            }

            if val_f05 > best_val_f05:
                best_val_f05 = val_f05
                artifacts["best_model_name"] = m_name
                artifacts["best_strategy"] = strat
                artifacts["best_global_threshold"] = g_thr
                artifacts["best_per_type_thresholds"] = pt_thr

        model_results[m_name] = {
            "tuning": m_info,
            "strategies": strat_out,
        }

    # Feature importance: LR coefficients + GB permutation importance on validation split
    lr_coefs = lr_model.named_steps["clf"].coef_[0]
    lr_imp = sorted(
        [{"feature": f, "coef": round(float(c), 4)} for f, c in zip(feature_names, lr_coefs)],
        key=lambda x: abs(x["coef"]),
        reverse=True,
    )
    perm = permutation_importance(gb_model, X_val, y_val, scoring="f1", n_repeats=10, random_state=seed)
    gb_imp = sorted(
        [
            {"feature": f, "importance_mean": round(float(m), 4), "importance_std": round(float(s), 4)}
            for f, m, s in zip(feature_names, perm.importances_mean, perm.importances_std)
        ],
        key=lambda x: abs(x["importance_mean"]),
        reverse=True,
    )

    suite_output = {
        "best_model_by_val_f0.5": {
            "model": artifacts["best_model_name"],
            "strategy": artifacts["best_strategy"],
            "val_f0.5": round(best_val_f05, 4),
        },
        "models": model_results,
        "feature_importance": {
            "logistic_regression_coefficients": lr_imp,
            "gradient_boosting_permutation_val_f1": gb_imp,
        },
    }
    return suite_output, artifacts


def _generate_figures(
    results: Mapping[str, Any],
    pr_curves: Mapping[str, Any],
    figures_dir: Path,
) -> list[Path]:
    figures_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    primary = results["label_results"]
    best_model = primary["best_model_by_val_f0.5"]["model"]
    best_strat = primary["best_model_by_val_f0.5"]["strategy"]
    rules_cm = primary["models"]["rules_only"]["conversation_metrics"]["confusion_matrix"]
    ml_cm = primary["models"][best_model]["strategies"][best_strat]["conversation_metrics"]["confusion_matrix"]

    # 1. Confusion matrices (rules vs rules + ML)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), dpi=200)
    for ax, cm_dict, title in [
        (axes[0], rules_cm, "Rules Only (Priority Order)"),
        (axes[1], ml_cm, f"Rules + ML ({best_model}, {best_strat})"),
    ]:
        mat = np.asarray([[cm_dict[g][p] for p in CONFLICT_TYPES_ORDER] for g in CONFLICT_TYPES_ORDER])
        im = ax.imshow(mat, cmap="Blues")
        ax.set_xticks(range(len(CONFLICT_TYPES_ORDER)))
        ax.set_yticks(range(len(CONFLICT_TYPES_ORDER)))
        ax.set_xticklabels(CONFLICT_TYPES_ORDER, rotation=25, ha="right")
        ax.set_yticklabels(CONFLICT_TYPES_ORDER)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Gold")
        ax.set_title(title)
        thresh = mat.max() / 2.0 if mat.max() else 0.5
        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                ax.text(j, i, str(mat[i, j]), ha="center", va="center", color="white" if mat[i, j] > thresh else "black")
    plt.tight_layout()
    p = figures_dir / "conflict_ml_confusion_matrices.png"
    fig.savefig(p, dpi=200)
    plt.close(fig)
    saved.append(p)

    # 2. Precision-Recall curves
    fig, ax = plt.subplots(figsize=(7.5, 5.5), dpi=200)
    for m_name, curve in pr_curves.items():
        ax.plot(curve["recall"], curve["precision"], label=m_name, linewidth=2)
    rules_ov = primary["models"]["rules_only"]["candidate_metrics"]["overall"]
    ax.scatter([rules_ov["recall"]], [rules_ov["precision"]], s=80, color="red", zorder=5, label="rules_only")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("Conflict Confirmation Precision-Recall Curves (Test)")
    ax.set_xlim(0.0, 1.02)
    ax.set_ylim(0.0, 1.02)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(frameon=True)
    plt.tight_layout()
    p = figures_dir / "conflict_ml_pr_curves.png"
    fig.savefig(p, dpi=200)
    plt.close(fig)
    saved.append(p)

    # 3. Precision & Recall per type (rules vs best ML)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), dpi=200)
    x = np.arange(len(CONFLICT_ONLY_TYPES))
    w = 0.35
    rules_pt = primary["models"]["rules_only"]["candidate_metrics"]["per_type"]
    ml_pt = primary["models"][best_model]["strategies"][best_strat]["candidate_metrics"]["per_type"]
    for ax, metric_key, title in [
        (axes[0], "precision", "Candidate Precision per Type (Test)"),
        (axes[1], "recall", "Candidate Recall per Type (Test)"),
    ]:
        ax.bar(x - w / 2, [rules_pt[t][metric_key] for t in CONFLICT_ONLY_TYPES], w, label="rules_only")
        ax.bar(x + w / 2, [ml_pt[t][metric_key] for t in CONFLICT_ONLY_TYPES], w, label=f"{best_model} ({best_strat})")
        ax.set_xticks(x)
        ax.set_xticklabels(CONFLICT_ONLY_TYPES)
        ax.set_ylim(0.0, 1.08)
        ax.set_title(title)
        ax.grid(axis="y", linestyle=":", alpha=0.6)
        ax.legend(frameon=True)
    plt.tight_layout()
    p = figures_dir / "conflict_ml_per_type_pr.png"
    fig.savefig(p, dpi=200)
    plt.close(fig)
    saved.append(p)

    # 4. Feature importance (LR top-12 coefficients + GB top-12 permutation importance)
    fig, axes = plt.subplots(1, 2, figsize=(14, 6), dpi=200)
    lr_top = list(reversed(primary["feature_importance"]["logistic_regression_coefficients"][:12]))
    gb_top = list(reversed(primary["feature_importance"]["gradient_boosting_permutation_val_f1"][:12]))
    axes[0].barh([d["feature"] for d in lr_top], [d["coef"] for d in lr_top], color="#1f77b4")
    axes[0].set_title("LR Top 12 Coefficients (Standardized)")
    axes[0].axvline(0, color="black", linewidth=0.8)
    axes[1].barh([d["feature"] for d in gb_top], [d["importance_mean"] for d in gb_top], color="#ff7f0e")
    axes[1].set_title("GB Top 12 Permutation Importance (Val F1)")
    axes[1].axvline(0, color="black", linewidth=0.8)
    plt.tight_layout()
    p = figures_dir / "conflict_ml_feature_importance.png"
    fig.savefig(p, dpi=200)
    plt.close(fig)
    saved.append(p)

    # 5. Ablation bars (rule only, rule + predicted, rule + gold)
    ablation = results.get("ablation", {})
    if ablation:
        ab_names = list(ablation.keys())
        lr_f1s = [ablation[k]["logistic_regression_global_test_f1"] for k in ab_names]
        gb_f1s = [ablation[k]["gradient_boosting_global_test_f1"] for k in ab_names]
        fig, ax = plt.subplots(figsize=(9, 5), dpi=200)
        xa = np.arange(len(ab_names))
        ax.bar(xa - 0.18, lr_f1s, 0.36, label="Logistic Regression (global)")
        ax.bar(xa + 0.18, gb_f1s, 0.36, label="Gradient Boosting (global)")
        ax.set_xticks(xa)
        ax.set_xticklabels(ab_names)
        ax.set_ylim(0.0, 1.05)
        ax.set_ylabel("Test Candidate F1")
        ax.set_title("Emotion Feature Ablation (Test Candidate F1)")
        ax.grid(axis="y", linestyle=":", alpha=0.6)
        ax.legend(frameon=True)
        plt.tight_layout()
        p = figures_dir / "conflict_ml_ablation.png"
        fig.savefig(p, dpi=200)
        plt.close(fig)
        saved.append(p)

    return saved


def run_training_pipeline(config_path: str | Path = "configs/config.yaml") -> dict[str, Any]:
    cfg = load_config(config_path)
    seed = int(cfg.get("seed", 42))
    set_seed(seed)

    ml_cfg = cfg.get("conflict", {}).get("ml", {})
    data_path = Path(ml_cfg.get("data_path", "data/group_decision_custom/generated.jsonl"))
    splits_path = Path(ml_cfg.get("splits_path", "data/custom/conflict_splits.json"))
    cache_path = Path(ml_cfg.get("emotion_signals_cache", "data/custom/emotion_signals.json"))
    model_dir = Path(ml_cfg.get("model_dir", "models/conflict_ml"))
    results_json = Path(ml_cfg.get("results_json", "reports/conflict_ml_results.json"))
    figures_dir = Path(ml_cfg.get("figures_dir", "reports/figures"))
    precision_target = float(ml_cfg.get("precision_target", 0.90))
    cv_folds = int(ml_cfg.get("cv_folds", 5))
    bootstrap_draws = int(ml_cfg.get("bootstrap_draws", 1000))
    configured_emo_mode = str(ml_cfg.get("emotion_mode", "predicted")).lower()

    conversations = load_conversations(data_path)
    splits = create_or_load_splits(conversations, splits_path=splits_path, seed=seed)
    conflict_cfg = load_conflict_config()

    conv_by_id = {str(c["conversation_id"]): c for c in conversations}
    train_convs = [conv_by_id[cid] for cid in splits["train"]]
    val_convs = [conv_by_id[cid] for cid in splits["val"]]
    test_convs = [conv_by_id[cid] for cid in splits["test"]]

    print("[*] Building rule-fired candidate rows across splits...")
    train_rows, train_sum = build_candidate_rows(train_convs, conflict_cfg, seed=seed, verbose=False)
    val_rows, val_sum = build_candidate_rows(val_convs, conflict_cfg, seed=seed, verbose=False)
    test_rows, test_sum = build_candidate_rows(test_convs, conflict_cfg, seed=seed, verbose=False)
    _, full_sum = build_candidate_rows(conversations, conflict_cfg, seed=seed, sample_plausible_negatives=20, verbose=True)

    # Resolve emotion signals for primary configured mode (and for ablations)
    signals_pred, effective_pred_mode = resolve_emotion_signals(
        conversations, emotion_mode=configured_emo_mode, cache_path=cache_path, config=cfg
    )
    signals_gold, _ = resolve_emotion_signals(
        conversations, emotion_mode="gold", cache_path=cache_path, config=cfg
    )

    primary_features = get_ordered_feature_names(emotion_mode=configured_emo_mode)
    X_train = _build_feature_matrix(train_rows, signals_pred, configured_emo_mode, cfg, conflict_cfg, primary_features)
    X_val = _build_feature_matrix(val_rows, signals_pred, configured_emo_mode, cfg, conflict_cfg, primary_features)
    X_test = _build_feature_matrix(test_rows, signals_pred, configured_emo_mode, cfg, conflict_cfg, primary_features)

    print(f"\n[*] Training models on primary `label` (emotion_mode={configured_emo_mode}, effective={effective_pred_mode})...")
    label_results, label_artifacts = _evaluate_suite_for_label(
        "label", train_rows, val_rows, test_rows, test_convs,
        X_train, X_val, X_test, primary_features,
        precision_target, cv_folds, bootstrap_draws, seed,
    )

    print("[*] Training models on `strict_label` (ignores member-overlap check)...")
    strict_results, _ = _evaluate_suite_for_label(
        "strict_label", train_rows, val_rows, test_rows, test_convs,
        X_train, X_val, X_test, primary_features,
        precision_target, cv_folds, bootstrap_draws, seed,
    )

    # Ablation: rule features only, rule + predicted emotion, rule + gold emotion
    print("[*] Running emotion feature ablation (none / predicted / gold)...")
    ablation_results: dict[str, Any] = {}
    for ab_name, ab_mode, ab_sigs, ab_eff in [
        ("rule_only", "none", {}, "none"),
        ("rule_plus_predicted_emotion", "predicted", signals_pred, effective_pred_mode),
        ("rule_plus_gold_emotion", "gold", signals_gold, "gold"),
    ]:
        ab_feats = get_ordered_feature_names(emotion_mode=ab_mode)
        ax_tr = _build_feature_matrix(train_rows, ab_sigs, ab_mode, cfg, conflict_cfg, ab_feats)
        ax_va = _build_feature_matrix(val_rows, ab_sigs, ab_mode, cfg, conflict_cfg, ab_feats)
        ax_te = _build_feature_matrix(test_rows, ab_sigs, ab_mode, cfg, conflict_cfg, ab_feats)
        ab_suite, _ = _evaluate_suite_for_label(
            "label", train_rows, val_rows, test_rows, test_convs,
            ax_tr, ax_va, ax_te, ab_feats,
            precision_target, cv_folds, bootstrap_draws, seed,
        )
        ablation_results[ab_name] = {
            "effective_emotion_mode": ab_eff,
            "num_features": len(ab_feats),
            "logistic_regression_global_test_precision": ab_suite["models"]["logistic_regression"]["strategies"]["global"]["candidate_metrics"]["overall"]["precision"],
            "logistic_regression_global_test_recall": ab_suite["models"]["logistic_regression"]["strategies"]["global"]["candidate_metrics"]["overall"]["recall"],
            "logistic_regression_global_test_f1": ab_suite["models"]["logistic_regression"]["strategies"]["global"]["candidate_metrics"]["overall"]["f1"],
            "gradient_boosting_global_test_precision": ab_suite["models"]["gradient_boosting"]["strategies"]["global"]["candidate_metrics"]["overall"]["precision"],
            "gradient_boosting_global_test_recall": ab_suite["models"]["gradient_boosting"]["strategies"]["global"]["candidate_metrics"]["overall"]["recall"],
            "gradient_boosting_global_test_f1": ab_suite["models"]["gradient_boosting"]["strategies"]["global"]["candidate_metrics"]["overall"]["f1"],
        }

    # Plain commentary on whether emotion features helped
    base_lr_f1 = ablation_results["rule_only"]["logistic_regression_global_test_f1"]
    pred_lr_f1 = ablation_results["rule_plus_predicted_emotion"]["logistic_regression_global_test_f1"]
    gold_lr_f1 = ablation_results["rule_plus_gold_emotion"]["logistic_regression_global_test_f1"]
    base_gb_f1 = ablation_results["rule_only"]["gradient_boosting_global_test_f1"]
    pred_gb_f1 = ablation_results["rule_plus_predicted_emotion"]["gradient_boosting_global_test_f1"]
    gold_gb_f1 = ablation_results["rule_plus_gold_emotion"]["gradient_boosting_global_test_f1"]
    emotion_verdict = (
        f"Emotion ablation delta (test candidate F1 vs rule_only): "
        f"LR predicted={pred_lr_f1 - base_lr_f1:+.4f}, LR gold={gold_lr_f1 - base_lr_f1:+.4f}; "
        f"GB predicted={pred_gb_f1 - base_gb_f1:+.4f}, GB gold={gold_gb_f1 - base_gb_f1:+.4f}. "
    )
    if max(pred_lr_f1 - base_lr_f1, pred_gb_f1 - base_gb_f1) <= 0.0:
        emotion_verdict += "Emotion features did not improve test candidate F1 over rule-only features in this run."
    else:
        emotion_verdict += "Check bootstrap 95% CIs before concluding emotion gains are reliable."

    # Save best model bundle to models/conflict_ml/
    model_dir.mkdir(parents=True, exist_ok=True)
    preferred_type = str(ml_cfg.get("model_type", "logistic_regression")).lower()
    if preferred_type == "gradient_boosting":
        saved_model = label_artifacts["gb_model"]
        saved_type = "gradient_boosting"
    else:
        saved_model = label_artifacts["lr_model"]
        saved_type = "logistic_regression"

    saved_lr_strat = label_results["models"][saved_type]["strategies"]
    joblib.dump(saved_model, model_dir / "model.joblib")
    with open(model_dir / "features.json", "w", encoding="utf-8") as f:
        json.dump(primary_features, f, indent=2)
    with open(model_dir / "threshold.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "model_type": saved_type,
                "emotion_mode": configured_emo_mode,
                "effective_emotion_mode": effective_pred_mode,
                "precision_target": precision_target,
                "global_threshold": saved_lr_strat["global"]["threshold_global"],
                "per_type_thresholds": saved_lr_strat["per_type"]["threshold_per_type"],
            },
            f,
            indent=2,
        )
    with open(model_dir / "config_used.json", "w", encoding="utf-8") as f:
        json.dump(cfg.get("conflict", {}).get("ml", {}), f, indent=2)

    results_payload: dict[str, Any] = {
        "seed": seed,
        "precision_target": precision_target,
        "configured_emotion_mode": configured_emo_mode,
        "effective_emotion_mode": effective_pred_mode,
        "saved_model_type": saved_type,
        "rule_priority_order": RULE_PRIORITY_ORDER,
        "splits": {k: len(v) for k, v in splits.items()},
        "candidate_dataset_summary": {
            "train": {k: v for k, v in train_sum.items() if k != "plausible_other_conflict_samples_20"},
            "val": {k: v for k, v in val_sum.items() if k != "plausible_other_conflict_samples_20"},
            "test": {k: v for k, v in test_sum.items() if k != "plausible_other_conflict_samples_20"},
            "full": full_sum,
        },
        "caveats": [
            "Labels come from the synthetic generator and are single conversation-level conflict types (weak labels: genuine secondary conflicts are labelled negative).",
            "Data are synthetic, so reported scores will be optimistic compared to real group chats.",
            "ML acts strictly as a confirmation layer over rule-fired candidates; recall can never exceed the rules' recall ceiling.",
            "Judge any gain over rules-only using the bootstrap 95% confidence intervals (1,000 conversation draws).",
        ],
        "emotion_ablation_note": emotion_verdict,
        "label_results": label_results,
        "strict_label_results": strict_results,
        "ablation": ablation_results,
    }

    saved_figs = _generate_figures(results_payload, label_artifacts["pr_curves"], figures_dir)
    results_payload["figures"] = [str(p) for p in saved_figs]

    results_json.parent.mkdir(parents=True, exist_ok=True)
    with open(results_json, "w", encoding="utf-8") as f:
        json.dump(results_payload, f, indent=2)

    print(f"\n[+] Saved model bundle to: {model_dir.resolve()}")
    print(f"[+] Saved results JSON to: {results_json.resolve()}")
    print(f"[+] {emotion_verdict}")
    return results_payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and evaluate Step 9b conflict ML confirmation layer.")
    parser.add_argument("--config", type=str, default="configs/config.yaml")
    args = parser.parse_args()
    run_training_pipeline(config_path=args.config)


if __name__ == "__main__":
    main()
