"""Confidence estimation for destination shortlists."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Tuple

from .models import PPEProfile, ShortlistItem
from .utils import clamp, load_config

LOGGER = logging.getLogger(__name__)


class ConfidenceEstimator:
    """Estimate overall confidence for a shortlist result."""

    def __init__(self, config: Dict[str, Any] | None = None) -> None:
        self.config = config or load_config()
        conf = self.config.get("confidence", {})
        self.margin_full = float(conf.get("margin_full", 0.10))
        self.single_item_margin_conf = float(conf.get("single_item_margin_conf", 0.6))
        self.no_input_conf = float(conf.get("no_input_conf", 0.3))
        self.max_assumption_slots = int(conf.get("max_assumption_slots", 6))
        self.close_score_cap = float(conf.get("close_score_cap", 0.4))
        stab = self.config.get("stability", {}) or {}
        self.stability_enabled = bool(stab.get("enabled", False))
        self.stability_perturbations = max(1, int(stab.get("perturbations", 10)))
        self.stability_epsilon = float(stab.get("epsilon", 0.05))
        self.stability_seed = int(stab.get("seed", 42))

    def estimate(
        self,
        profile: PPEProfile,
        items: List[ShortlistItem],
        assumptions: List[str],
        close_scores: bool = False,
        stability_conf: float | None = None,
    ) -> Tuple[float, str, Dict[str, float]]:
        """Estimate overall confidence.

        Formula (plain product, default):
            confidence = input_conf * evidence_conf * margin_conf * (1 - assumption_share)
        When stability_conf is provided (stability enabled), it is folded in:
            confidence = ... * stability_conf
        All components are clamped to 0..1.
        """
        input_conf = self._input_confidence(profile)
        evidence_conf = self._evidence_confidence(items)
        margin_conf = self._margin_confidence(items, close_scores)
        assumption_share = self._assumption_share(assumptions)

        overall = input_conf * evidence_conf * margin_conf * (1.0 - assumption_share)
        if stability_conf is not None:
            overall = overall * clamp(float(stability_conf), 0.0, 1.0)
        overall = clamp(overall, 0.0, 1.0)

        breakdown = {
            "input_conf": round(input_conf, 6),
            "evidence_conf": round(evidence_conf, 6),
            "margin_conf": round(margin_conf, 6),
            "assumption_share": round(assumption_share, 6),
        }
        if stability_conf is not None:
            breakdown["stability_conf"] = round(clamp(float(stability_conf), 0.0, 1.0), 6)
        breakdown["overall"] = round(overall, 6)
        explanation = (
            f"Confidence {overall:.2f} (input={input_conf:.2f}, evidence={evidence_conf:.2f}, "
            f"margin={margin_conf:.2f}, assumption_share={assumption_share:.2f}"
            + (f", stability={float(stability_conf):.2f}" if stability_conf is not None else "")
            + ")."
        )
        LOGGER.info(explanation)
        return round(overall, 4), explanation, breakdown

    def _input_confidence(self, profile: PPEProfile) -> float:
        """Average confidence of provided profile fields."""
        if not profile.field_confidence:
            return self.no_input_conf
        values = [float(v) for v in profile.field_confidence.values()]
        if not values:
            return self.no_input_conf
        return clamp(sum(values) / len(values), 0.0, 1.0)

    @staticmethod
    def _evidence_confidence(items: List[ShortlistItem]) -> float:
        """Average evidence score of shortlisted areas."""
        if not items:
            return 0.0
        values = [float(item.evidence_score) for item in items]
        return clamp(sum(values) / len(values), 0.0, 1.0)

    def _margin_confidence(self, items: List[ShortlistItem], close_scores: bool) -> float:
        """Confidence from score margin between top score-sorted items."""
        if len(items) < 2:
            return self.single_item_margin_conf

        # Sort by score descending before reading top two (do not rely on list order).
        sorted_items = sorted(items, key=lambda it: float(it.score), reverse=True)
        top = float(sorted_items[0].score)
        second = float(sorted_items[1].score)
        margin = abs(top - second)

        denom = self.margin_full if self.margin_full > 0 else 0.10
        margin_conf = clamp(margin / denom, 0.0, 1.0)
        if close_scores:
            margin_conf = min(margin_conf, self.close_score_cap)
        return margin_conf

    def _assumption_share(self, assumptions: List[str]) -> float:
        """Share of assumption slots used by distinct assumptions."""
        distinct = {str(a).strip() for a in assumptions if str(a).strip()}
        slots = max(1, self.max_assumption_slots)
        return clamp(len(distinct) / float(slots), 0.0, 1.0)

    def compute_item_stability(
        self,
        profile: Any,
        vibe_profile: Any,
        candidates: List[Any],
        scorer: Any,
        top_k: int,
    ) -> Dict[str, float]:
        """Compute top-k stability under deterministic weight perturbation.

        Returns map of area_id -> stability in 0..1 (fraction of perturbations
        where the area remains in top-k by total score).
        """
        if not self.stability_enabled or not candidates or top_k <= 0:
            return {}

        import random

        rng = random.Random(self.stability_seed)
        area_ids = [c.destination.area_id for c in candidates]
        counts = {area_id: 0 for area_id in area_ids}
        # Baseline top-k from current totals.
        baseline_sorted = sorted(candidates, key=lambda c: float(c.breakdown.total), reverse=True)
        baseline_top = {c.destination.area_id for c in baseline_sorted[:top_k]}

        base_weights = {
            "tag_match": float(getattr(scorer, "weight_tag_match", 0.0)),
            "budget_fit": float(getattr(scorer, "weight_budget_fit", 0.0)),
            "season_fit": float(getattr(scorer, "weight_season_fit", 0.0)),
            "stay_fit": float(getattr(scorer, "weight_stay_fit", 0.0)),
            "practical_fit": float(getattr(scorer, "weight_practical_fit", 0.0)),
            "semantic_match": float(getattr(scorer, "weight_semantic_match", 0.0)),
        }
        weight_keys = list(base_weights.keys())

        # Include baseline as first run.
        runs = self.stability_perturbations
        for run_idx in range(runs):
            if run_idx == 0:
                top_ids = baseline_top
            else:
                perturbed = {}
                for k in weight_keys:
                    delta = rng.uniform(-self.stability_epsilon, self.stability_epsilon)
                    perturbed[k] = max(0.0, base_weights[k] + delta)
                total = sum(perturbed.values())
                if total <= 0:
                    perturbed = dict(base_weights)
                    total = sum(perturbed.values()) or 1.0
                for k in perturbed:
                    perturbed[k] = perturbed[k] / total

                rescored: List[Tuple[str, float]] = []
                for cand in candidates:
                    sem = cand.breakdown.semantic_match
                    # Recompute raw score with perturbed weights; keep components/semantic value.
                    raw = (
                        perturbed["tag_match"] * float(cand.breakdown.tag_match)
                        + perturbed["budget_fit"] * float(cand.breakdown.budget_fit)
                        + perturbed["season_fit"] * float(cand.breakdown.season_fit)
                        + perturbed["stay_fit"] * float(cand.breakdown.stay_fit)
                        + perturbed["practical_fit"] * float(cand.breakdown.practical_fit)
                    )
                    if sem is not None:
                        raw += perturbed["semantic_match"] * float(sem)
                    penalty_total = sum(max(0.0, float(v)) for v in (cand.breakdown.penalties or {}).values())
                    total_score = clamp(raw - penalty_total, 0.0, 1.0)
                    rescored.append((cand.destination.area_id, total_score))
                rescored.sort(key=lambda x: x[1], reverse=True)
                top_ids = {area_id for area_id, _ in rescored[:top_k]}

            for area_id in top_ids:
                if area_id in counts:
                    counts[area_id] += 1

        return {area_id: round(counts.get(area_id, 0) / float(runs), 6) for area_id in area_ids}
