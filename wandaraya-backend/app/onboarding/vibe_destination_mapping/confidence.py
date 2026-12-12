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

    def estimate(
        self,
        profile: PPEProfile,
        items: List[ShortlistItem],
        assumptions: List[str],
        close_scores: bool = False,
    ) -> Tuple[float, str, Dict[str, float]]:
        """Estimate overall confidence.

        Formula (plain product, default):
            confidence = input_conf * evidence_conf * margin_conf * (1 - assumption_share)
        All components are clamped to 0..1.
        """
        input_conf = self._input_confidence(profile)
        evidence_conf = self._evidence_confidence(items)
        margin_conf = self._margin_confidence(items, close_scores)
        assumption_share = self._assumption_share(assumptions)

        overall = input_conf * evidence_conf * margin_conf * (1.0 - assumption_share)
        overall = clamp(overall, 0.0, 1.0)

        breakdown = {
            "input_conf": round(input_conf, 6),
            "evidence_conf": round(evidence_conf, 6),
            "margin_conf": round(margin_conf, 6),
            "assumption_share": round(assumption_share, 6),
            "overall": round(overall, 6),
        }
        explanation = (
            f"Confidence {overall:.2f} (input={input_conf:.2f}, evidence={evidence_conf:.2f}, "
            f"margin={margin_conf:.2f}, assumption_share={assumption_share:.2f})."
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
