"""Inference-time feature builder for Step 9b conflict ML confirmation layer.

Groups:
  (a) Rule features from the candidate (rule_id one-hot, severity, type one-hot,
      overlap_ratio, gap_size, members/supporters/opponents counts)
  (b) Context features (group size, share of members involved, candidate counts,
      messages mentioning disputed item, relative position of first disagreement)
  (c) Emotion features over involved members' messages + conversation mean negative intensity

FORBIDDEN INPUTS (never accessed or encoded as features):
  anything under "intended", consensus_outcome, conflict_type, minority_member,
  disagrees, member names, conversation_id, msg_id.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Mapping, Sequence

from app.group_decision.conflict.normalize import normalize_name
from app.group_decision.conflict.schemas import PreferenceRecord
from app.group_decision.intensity.estimator import DEFAULT_VALENCE_MAP, estimate_intensity
from app.group_decision.conflict.diagnose_rules import CONFLICT_ONLY_TYPES, RULE_PRIORITY_ORDER

logger = logging.getLogger(__name__)

TRACKED_NEG_EMOTIONS: tuple[str, ...] = (
    "annoyance",
    "disapproval",
    "disappointment",
    "anger",
    "disgust",
)

POSITIVE_EMOTIONS: frozenset[str] = frozenset(DEFAULT_VALENCE_MAP.get("positive", []))
NEGATIVE_EMOTIONS: frozenset[str] = frozenset(DEFAULT_VALENCE_MAP.get("negative", []))


def get_ordered_feature_names(emotion_mode: str = "predicted") -> list[str]:
    """Return canonical ordered list of feature names for the requested emotion mode."""
    names: list[str] = []
    # (a) Rule features
    for rid in RULE_PRIORITY_ORDER:
        names.append(f"rule_id_{rid}")
    names.append("severity_hard")
    for ctype in CONFLICT_ONLY_TYPES:
        names.append(f"type_{ctype}")
    names.extend([
        "overlap_ratio",
        "gap_size",
        "number_of_members_involved",
        "number_of_supporters",
        "number_of_opponents",
    ])
    # (b) Context features
    names.extend([
        "group_size",
        "share_of_members_involved",
        "num_candidates_in_conversation",
        "num_candidates_same_type",
        "num_messages_mentioning_disputed_item",
        "first_disagreement_rel_pos",
    ])
    # (c) Emotion features (omitted for emotion_mode == "none")
    if emotion_mode != "none":
        names.extend([
            "emo_neg_max_intensity",
            "emo_mean_intensity",
            "emo_count_annoyance",
            "emo_count_disapproval",
            "emo_count_disappointment",
            "emo_count_anger",
            "emo_count_disgust",
            "emo_count_positive",
            "emo_conv_mean_neg_intensity",
        ])
    return names


def _resolve_valence_sets(config: Mapping[str, Any] | None) -> tuple[set[str], set[str]]:
    val_map = (
        (config or {}).get("intensity_estimator", {}).get("valence_map")
        or DEFAULT_VALENCE_MAP
    )
    pos = {str(e).lower() for e in val_map.get("positive", [])}
    neg = {str(e).lower() for e in val_map.get("negative", [])}
    return pos, neg


def build_gold_emotion_signals(
    messages: Sequence[Mapping[str, Any]],
    config: Mapping[str, Any] | None = None,
    fixed_intensity: float = 0.5,
) -> dict[str, dict[str, Any]]:
    """Build emotion signals from generator message labels with fixed intensity 0.5."""
    pos_set, neg_set = _resolve_valence_sets(config)
    signals: dict[str, dict[str, Any]] = {}

    for msg in messages:
        msg_id = msg.get("msg_id")
        if msg_id is None:
            continue
        raw_emos = [str(e).strip().lower() for e in (msg.get("emotions") or []) if str(e).strip()]
        if not raw_emos:
            raw_emos = ["neutral"]

        dominant = raw_emos[0]
        if dominant in neg_set:
            valence, valence_sign = "negative", -1
        elif dominant in pos_set:
            valence, valence_sign = "positive", 1
        else:
            valence, valence_sign = "neutral", 0

        # If any listed emotion is negative, record its fixed intensity for max/mean tracking
        neg_intensity = fixed_intensity if any(e in neg_set for e in raw_emos) else 0.0
        intensity = 0.0 if raw_emos == ["neutral"] else fixed_intensity

        signals[str(msg_id)] = {
            "emotions": raw_emos,
            "dominant_emotion": dominant,
            "valence": valence,
            "valence_sign": valence_sign,
            "intensity": float(intensity),
            "neg_intensity": float(neg_intensity),
            "source": "gold",
        }
    return signals


def resolve_emotion_signals(
    conversations: Sequence[Mapping[str, Any]],
    emotion_mode: str = "predicted",
    cache_path: str | Path = "data/custom/emotion_signals.json",
    config: Mapping[str, Any] | None = None,
) -> tuple[dict[str, dict[str, Any]], str]:
    """Build or load cached emotion signals keyed by msg_id.

    Returns:
        (signals_by_msg_id, effective_emotion_mode)
    """
    mode = str(emotion_mode or "predicted").lower()
    all_messages = [m for c in conversations for m in (c.get("messages") or [])]

    if mode == "none":
        return {}, "none"

    if mode == "gold":
        return build_gold_emotion_signals(all_messages, config=config, fixed_intensity=0.5), "gold"

    # mode == "predicted": try cache first, then RoBERTa predict() + estimate_intensity()
    cache_file = Path(cache_path)
    cached: dict[str, dict[str, Any]] = {}
    if cache_file.is_file():
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                cached = loaded
        except Exception as exc:
            logger.warning("Could not read emotion signal cache %s: %s", cache_file, exc)

    missing_msgs = [
        m for m in all_messages if m.get("msg_id") is not None and str(m["msg_id"]) not in cached
    ]
    if not missing_msgs:
        return cached, "predicted"

    try:
        from app.group_decision.emotion.predict import EmotionPredictor, predict

        model_dir = Path(
            (config or {}).get("roberta_emotion", {}).get("paths", {}).get("model_dir", "models/roberta_emotion")
        )
        thresholds_path = Path(
            (config or {}).get("roberta_emotion", {}).get("paths", {}).get("thresholds_json", model_dir / "thresholds.json")
        )
        if not model_dir.exists():
            raise FileNotFoundError(f"RoBERTa model directory not found: {model_dir}")

        texts = [str(m.get("text", "")) for m in missing_msgs]
        pred_outputs = predict(
            texts,
            apply_thresholds=True,
            model_dir=model_dir,
            thresholds_path=thresholds_path,
        )
        predictor = EmotionPredictor(model_dir=model_dir, thresholds_path=thresholds_path)
        per_class_thr = predictor.per_class_thresholds
        pos_set, neg_set = _resolve_valence_sets(config)

        for msg, pred_item in zip(missing_msgs, pred_outputs):
            probs = pred_item["probabilities"]
            pred_labels = [str(e).lower() for e in pred_item["predicted_labels"]]
            est = estimate_intensity(str(msg.get("text", "")), probs, thresholds=per_class_thr)
            neg_int = est["intensity"] if est["valence"] == "negative" else 0.0
            cached[str(msg["msg_id"])] = {
                "emotions": pred_labels,
                "dominant_emotion": est["dominant_emotion"],
                "valence": est["valence"],
                "valence_sign": est["valence_sign"],
                "intensity": float(est["intensity"]),
                "neg_intensity": float(neg_int),
                "source": "predicted",
            }

        cache_file.parent.mkdir(parents=True, exist_ok=True)
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(cached, f, indent=2)
        return cached, "predicted"

    except Exception as exc:
        warning_banner = (
            "\n" + "!" * 78 + "\n"
            "  WARNING: emotion_mode='predicted' requested, but RoBERTa model is\n"
            f"  unavailable ({exc}).\n"
            "  Falling back to GENERATOR ('gold') emotion labels with fixed intensity 0.5.\n"
            + "!" * 78 + "\n"
        )
        print(warning_banner)
        logger.warning("RoBERTa emotion prediction unavailable; falling back to gold labels: %s", exc)
        return build_gold_emotion_signals(all_messages, config=config, fixed_intensity=0.5), "gold_fallback"


def _extract_disputed_terms(
    candidate: Mapping[str, Any],
    conflict_cfg: dict[str, Any] | None,
) -> tuple[str, set[str]]:
    """Extract candidate category and normalized disputed item strings."""
    ctype = str(candidate.get("type", ""))
    items = candidate.get("items") or {}
    terms: set[str] = set()

    if ctype == "Destination":
        if "destination" in items:
            terms.add(normalize_name(str(items["destination"]), category="Destination", config=conflict_cfg))
        for d in items.get("destinations", []) or []:
            terms.add(normalize_name(str(d), category="Destination", config=conflict_cfg))
    elif ctype == "Activity":
        if "activity" in items:
            terms.add(normalize_name(str(items["activity"]), category="Activity", config=conflict_cfg))
    return ctype, {t for t in terms if t}


def _message_mentions_disputed_item(
    msg: Mapping[str, Any],
    ctype: str,
    disputed_terms: set[str],
    conflict_cfg: dict[str, Any] | None,
) -> bool:
    """Check whether a message references the candidate's disputed item (via prefs or text)."""
    for pref in msg.get("preferences") or []:
        if not isinstance(pref, Mapping):
            continue
        if str(pref.get("category", "")) != ctype:
            continue
        if ctype in ("Budget", "Schedule"):
            return True
        val = pref.get("value") or {}
        if isinstance(val, Mapping) and val.get("name"):
            norm_val = normalize_name(str(val["name"]), category=ctype, config=conflict_cfg)
            if norm_val in disputed_terms:
                return True

    text_low = str(msg.get("text", "")).lower()
    if disputed_terms and any(term in text_low for term in disputed_terms):
        return True
    return False


def build_features(
    candidate: Mapping[str, Any],
    records: Sequence[Any],
    messages: Sequence[Mapping[str, Any]] | None,
    emotion_signals: Mapping[str, Mapping[str, Any]] | None,
    config: Mapping[str, Any] | None = None,
) -> dict[str, float]:
    """Build deterministic inference-time feature dict for one rule-fired candidate.

    Forbidden fields (intended, consensus_outcome, conflict_type, minority_member,
    disagrees, member names as features, conversation_id, msg_id) are never used.
    """
    cfg = config or {}
    ml_cfg = cfg.get("conflict", {}).get("ml", {})
    emotion_mode = str(cfg.get("_emotion_mode") or ml_cfg.get("emotion_mode", "predicted")).lower()
    conflict_cfg = cfg.get("_conflict_cfg")
    all_candidates = cfg.get("_all_candidates")

    feats: dict[str, float] = {}

    # ------------------------------------------------------------------
    # (a) Rule features from the candidate
    # ------------------------------------------------------------------
    rid = str(candidate.get("rule_id", ""))
    ctype = str(candidate.get("type", ""))
    severity = str(candidate.get("severity", "soft")).lower()
    raw_cfeats = candidate.get("features") or {}

    for known_rid in RULE_PRIORITY_ORDER:
        feats[f"rule_id_{known_rid}"] = 1.0 if rid == known_rid else 0.0
    feats["severity_hard"] = 1.0 if severity == "hard" else 0.0
    for known_type in CONFLICT_ONLY_TYPES:
        feats[f"type_{known_type}"] = 1.0 if ctype == known_type else 0.0

    involved_members = {str(m).strip().lower() for m in (candidate.get("members") or [])}
    feats["overlap_ratio"] = float(raw_cfeats.get("overlap_ratio", 0.0))
    feats["gap_size"] = float(raw_cfeats.get("gap_size", 0.0))
    feats["number_of_members_involved"] = float(
        raw_cfeats.get("number_of_members_involved", len(involved_members))
    )
    feats["number_of_supporters"] = float(raw_cfeats.get("number_of_supporters", 0.0))
    feats["number_of_opponents"] = float(raw_cfeats.get("number_of_opponents", 0.0))

    # ------------------------------------------------------------------
    # (b) Context features (strictly from records / messages / candidates)
    # ------------------------------------------------------------------
    member_set: set[str] = set()
    for r in records or []:
        m = r.member if isinstance(r, PreferenceRecord) else (r.get("member") if isinstance(r, Mapping) else None)
        if m:
            member_set.add(str(m).strip().lower())
    for msg in messages or []:
        m = msg.get("member")
        if m:
            member_set.add(str(m).strip().lower())
    member_set.update(involved_members)

    group_size = max(len(member_set), 1)
    feats["group_size"] = float(group_size)
    feats["share_of_members_involved"] = round(len(involved_members) / float(group_size), 6)

    if isinstance(all_candidates, Sequence):
        feats["num_candidates_in_conversation"] = float(len(all_candidates))
        feats["num_candidates_same_type"] = float(
            sum(1 for c in all_candidates if str(c.get("type", "")) == ctype)
        )
    else:
        feats["num_candidates_in_conversation"] = 1.0
        feats["num_candidates_same_type"] = 1.0

    msg_list = list(messages or [])
    _, disputed_terms = _extract_disputed_terms(candidate, conflict_cfg)

    mention_indices: list[int] = []
    first_disagree_idx: int | None = None
    seen_positive = False
    for idx, msg in enumerate(msg_list):
        if _message_mentions_disputed_item(msg, ctype, disputed_terms, conflict_cfg):
            mention_indices.append(idx)
            msg_member = str(msg.get("member", "")).strip().lower()
            stances_here = [
                str(p.get("stance", "")).lower()
                for p in (msg.get("preferences") or [])
                if isinstance(p, Mapping) and str(p.get("category", "")) == ctype
            ]
            if first_disagree_idx is None and msg_member in involved_members:
                if "negative" in stances_here or (seen_positive and "positive" in stances_here):
                    first_disagree_idx = idx
            if "positive" in stances_here:
                seen_positive = True

    feats["num_messages_mentioning_disputed_item"] = float(len(mention_indices))
    if not msg_list:
        feats["first_disagreement_rel_pos"] = 1.0
    elif first_disagree_idx is not None:
        denom = max(len(msg_list) - 1, 1)
        feats["first_disagreement_rel_pos"] = round(first_disagree_idx / float(denom), 6)
    elif mention_indices:
        denom = max(len(msg_list) - 1, 1)
        feats["first_disagreement_rel_pos"] = round(mention_indices[0] / float(denom), 6)
    else:
        feats["first_disagreement_rel_pos"] = 1.0

    # ------------------------------------------------------------------
    # (c) Emotion features (omitted when emotion_mode == "none")
    # ------------------------------------------------------------------
    if emotion_mode != "none":
        sig_map = emotion_signals or {}
        pos_set, neg_set = _resolve_valence_sets(cfg)

        involved_neg_intensities: list[float] = []
        involved_intensities: list[float] = []
        conv_neg_intensities: list[float] = []
        emo_counts = {e: 0 for e in TRACKED_NEG_EMOTIONS}
        pos_count = 0

        for msg in msg_list:
            msg_id = str(msg.get("msg_id")) if msg.get("msg_id") is not None else None
            msg_member = str(msg.get("member", "")).strip().lower()
            sig = sig_map.get(msg_id) if msg_id is not None else None
            if not sig:
                continue

            emos = [str(e).lower() for e in (sig.get("emotions") or [])]
            if not emos and sig.get("dominant_emotion"):
                emos = [str(sig["dominant_emotion"]).lower()]

            intensity = float(sig.get("intensity", 0.0))
            if "neg_intensity" in sig:
                neg_int = float(sig["neg_intensity"])
            elif sig.get("valence") == "negative" or any(e in neg_set for e in emos):
                neg_int = intensity
            else:
                neg_int = 0.0

            conv_neg_intensities.append(neg_int)

            if msg_member in involved_members:
                involved_intensities.append(intensity)
                involved_neg_intensities.append(neg_int)
                for e in emos:
                    if e in emo_counts:
                        emo_counts[e] += 1
                    if e in pos_set:
                        pos_count += 1

        feats["emo_neg_max_intensity"] = round(max(involved_neg_intensities), 6) if involved_neg_intensities else 0.0
        feats["emo_mean_intensity"] = (
            round(sum(involved_intensities) / len(involved_intensities), 6) if involved_intensities else 0.0
        )
        for e in TRACKED_NEG_EMOTIONS:
            feats[f"emo_count_{e}"] = float(emo_counts[e])
        feats["emo_count_positive"] = float(pos_count)
        feats["emo_conv_mean_neg_intensity"] = (
            round(sum(conv_neg_intensities) / len(conv_neg_intensities), 6) if conv_neg_intensities else 0.0
        )

    return feats
