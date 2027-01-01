"""Hybrid rule + ML conflict confirmation API (Step 9b).

Leaves `app.group_decision.conflict.rules.detect_conflicts` completely untouched.
When `conflict.ml.enabled` is false, `detect_conflicts_hybrid` returns the exact
output of `detect_conflicts`. When model files are missing or feature schemas do
not match, logs a warning and returns rule candidates unchanged with
`confirmed=True`, `confidence=None`, and `explanation=[]`.
"""

from __future__ import annotations

import copy
import json
import logging
from pathlib import Path
from typing import Any, Mapping, Sequence

import joblib
import numpy as np

from app.group_decision.conflict.normalize import load_conflict_config
from app.group_decision.conflict.rules import detect_conflicts
from scripts.emotion_baseline import load_config
from .ml_features import build_features, resolve_emotion_signals

logger = logging.getLogger(__name__)


def _fallback_confirm(candidates: Sequence[dict[str, Any]], reason: str) -> list[dict[str, Any]]:
    """Return copies of candidates with confirmed=True, confidence=None on graceful fallback."""
    out: list[dict[str, Any]] = []
    for c in candidates:
        item = copy.deepcopy(c)
        item["confidence"] = None
        item["confirmed"] = True
        item["explanation"] = [reason] if reason else []
        out.append(item)
    return out


def _explain_lr_prediction(
    model: Any,
    x_row: np.ndarray,
    feature_names: Sequence[str],
    top_k: int = 3,
) -> list[str]:
    """Return plain-string top-K contributing features for a LogisticRegression pipeline."""
    scaler = getattr(model, "named_steps", {}).get("scaler")
    clf = getattr(model, "named_steps", {}).get("clf")
    if clf is None or not hasattr(clf, "coef_"):
        return []
    x_eff = scaler.transform(x_row)[0] if scaler is not None else x_row[0]
    coefs = clf.coef_[0]
    contribs = coefs * x_eff
    order = np.argsort(np.abs(contribs))[::-1][:top_k]
    explanations: list[str] = []
    for idx in order:
        fname = feature_names[idx]
        cval = float(contribs[idx])
        raw_val = float(x_row[0, idx])
        sign = "+" if cval >= 0 else ""
        explanations.append(f"{fname}: {sign}{cval:.3f} (value={raw_val:.2f})")
    return explanations


def _resolve_threshold(
    threshold_meta: Mapping[str, Any] | None,
    ml_cfg: Mapping[str, Any],
    candidate_type: str,
) -> float:
    strategy = str(ml_cfg.get("threshold_strategy", "global")).lower()
    if threshold_meta:
        if strategy == "per_type" and isinstance(threshold_meta.get("per_type_thresholds"), Mapping):
            per_type = threshold_meta["per_type_thresholds"]
            if candidate_type in per_type:
                return float(per_type[candidate_type])
        if "global_threshold" in threshold_meta:
            return float(threshold_meta["global_threshold"])
    return float(ml_cfg.get("threshold", 0.5))


def _load_bundle(model_path: Path) -> tuple[Any, list[str], dict[str, Any]] | tuple[None, None, None]:
    model_dir = model_path.parent
    features_file = model_dir / "features.json"
    threshold_file = model_dir / "threshold.json"
    if not model_path.is_file() or not features_file.is_file():
        return None, None, None
    model = joblib.load(model_path)
    with open(features_file, "r", encoding="utf-8") as f:
        feature_names = list(json.load(f))
    threshold_meta: dict[str, Any] = {}
    if threshold_file.is_file():
        with open(threshold_file, "r", encoding="utf-8") as f:
            threshold_meta = json.load(f)
    return model, feature_names, threshold_meta


def confirm_conflicts(
    candidates: list[dict[str, Any]],
    records: list[Any],
    messages: list[dict[str, Any]] | None = None,
    emotion_signals: dict[str, dict[str, Any]] | None = None,
    config_path: str | Path | None = None,
    config: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Confirm or filter rule-fired conflict candidates with the trained ML layer."""
    if not candidates:
        return []

    cfg = config if config is not None else load_config(config_path or "configs/config.yaml")
    ml_cfg = cfg.get("conflict", {}).get("ml", {})
    model_path = Path(ml_cfg.get("model_path", "models/conflict_ml/model.joblib"))

    try:
        model, feature_names, threshold_meta = _load_bundle(model_path)
    except Exception as exc:
        logger.warning("Failed to load conflict ML bundle from %s: %s", model_path, exc)
        return _fallback_confirm(candidates, "Fallback to rules: model failed to load.")

    if model is None or feature_names is None:
        logger.warning("Conflict ML model or features.json missing at %s; falling back to rules.", model_path)
        return _fallback_confirm(candidates, "Fallback to rules: ML model files missing.")

    conflict_cfg = load_conflict_config()
    emotion_mode = str(threshold_meta.get("emotion_mode") or ml_cfg.get("emotion_mode", "predicted")).lower()

    sig_map = emotion_signals
    if sig_map is None and messages and emotion_mode != "none":
        fake_conv = [{"conversation_id": "_runtime", "messages": messages}]
        sig_map, _ = resolve_emotion_signals(
            fake_conv,
            emotion_mode=emotion_mode,
            cache_path=ml_cfg.get("emotion_signals_cache", "data/custom/emotion_signals.json"),
            config=cfg,
        )

    feat_cfg = {
        **cfg,
        "_emotion_mode": emotion_mode,
        "_conflict_cfg": conflict_cfg,
        "_all_candidates": candidates,
    }

    results: list[dict[str, Any]] = []
    for cand in candidates:
        feat_dict = build_features(cand, records, messages, sig_map, feat_cfg)
        # Validate exact feature schema match
        missing = [f for f in feature_names if f not in feat_dict]
        extra = [f for f in feat_dict if f not in feature_names]
        if missing or extra:
            logger.warning(
                "Conflict ML feature mismatch (missing=%s, extra=%s); falling back to rules.",
                missing,
                extra,
            )
            return _fallback_confirm(candidates, "Fallback to rules: ML feature mismatch.")

        x_row = np.asarray([[float(feat_dict[f]) for f in feature_names]], dtype=np.float64)
        try:
            prob = float(model.predict_proba(x_row)[0, 1])
        except Exception as exc:
            logger.warning("Conflict ML inference failed: %s; falling back to rules.", exc)
            return _fallback_confirm(candidates, "Fallback to rules: ML inference error.")

        prob = max(0.0, min(1.0, prob))
        thr = _resolve_threshold(threshold_meta, ml_cfg, str(cand.get("type", "")))
        confirmed = bool(prob >= thr)

        explanation = _explain_lr_prediction(model, x_row, feature_names, top_k=3)
        if not explanation:
            explanation = [f"Model confidence {prob:.3f} vs threshold {thr:.3f}"]

        item = copy.deepcopy(cand)
        item["confidence"] = round(prob, 4)
        item["confirmed"] = confirmed
        item["explanation"] = explanation
        results.append(item)

    return results


def detect_conflicts_hybrid(
    records: list[Any],
    messages: list[dict[str, Any]] | None = None,
    emotion_signals: dict[str, dict[str, Any]] | None = None,
    config_path: str | Path | None = None,
    conflict_config_path: str | Path | None = None,
    config: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Run unmodified `detect_conflicts`, then optionally apply `confirm_conflicts`.

    When `conflict.ml.enabled` is false (default), returns the exact rule output unchanged.
    """
    candidates = detect_conflicts(records, config_path=conflict_config_path)
    cfg = config if config is not None else load_config(config_path or "configs/config.yaml")
    enabled = bool(cfg.get("conflict", {}).get("ml", {}).get("enabled", False))
    if not enabled:
        return candidates

    return confirm_conflicts(
        candidates,
        records,
        messages=messages,
        emotion_signals=emotion_signals,
        config=cfg,
    )
