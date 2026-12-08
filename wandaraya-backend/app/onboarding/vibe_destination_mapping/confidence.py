"""Confidence estimation for destination shortlists."""

from __future__ import annotations

import logging
from typing import Dict, List, Tuple

from .models import PPEProfile, ShortlistItem
from .utils import clamp

LOGGER = logging.getLogger(__name__)


class ConfidenceEstimator:
    """Estimate overall confidence for a shortlist result."""

    def estimate(
        self,
        profile: PPEProfile,
        items: List[ShortlistItem],
        assumptions: List[str],
        close_scores: bool = False,
    ) -> Tuple[float, str]:
        """Estimate overall confidence.

        Confidence combines:
        - average field confidence of provided input fields
        - average evidence score of shortlisted areas
        - score margin between top items (close scores reduce confidence)
        - assumption share (more assumptions reduce confidence)
        """
        input_conf = self._input_confidence(profile)
        evidence_conf = self._evidence_confidence(items)
        margin_conf = self._margin_confidence(items, close_scores)
        assumption_conf = self._assumption_confidence(assumptions)

        # Weighted combination.
        overall = (
            0.35 * input_conf
            + 0.25 * evidence_conf
            + 0.20 * margin_conf
            + 0.20 * assumption_conf
        )
        overall = clamp(overall, 0.0, 1.0)

        explanation = (
            f"Confidence {overall:.2f} (input={input_conf:.2f}, evidence={evidence_conf:.2f}, "
            f"margin={margin_conf:.2f}, assumptions={assumption_conf:.2f})."
        )
        LOGGER.info(explanation)
        return round(overall, 4), explanation

    @staticmethod
    def _input_confidence(profile: PPEProfile) -> float:
        """Average confidence of provided profile fields."""
        if not profile.field_confidence:
            return 0.3
        values = [float(v) for v in profile.field_confidence.values()]
        if not values:
            return 0.3
        return clamp(sum(values) / len(values), 0.0, 1.0)

    @staticmethod
    def _evidence_confidence(items: List[ShortlistItem]) -> float:
        """Average evidence score of shortlisted areas."""
        if not items:
            return 0.0
        values = [float(item.evidence_score) for item in items]
        return clamp(sum(values) / len(values), 0.0, 1.0)

    @staticmethod
    def _margin_confidence(items: List[ShortlistItem], close_scores: bool) -> float:
        """Confidence from score margin between top items."""
        if len(items) < 2:
            return 0.6
        top = items[0].score
        second = items[1].score
        margin = abs(top - second)
        # Larger margin => more confidence. 0.10+ margin is strong.
        margin_score = clamp(margin / 0.10, 0.0, 1.0)
        if close_scores:
            margin_score = min(margin_score, 0.4)
        return margin_score

    @staticmethod
    def _assumption_confidence(assumptions: List[str]) -> float:
        """Confidence penalty based on number of assumptions."""
        count = len(assumptions)
        # 0 assumptions => 1.0, 5+ assumptions => low.
        return clamp(1.0 - (count * 0.1), 0.2, 1.0)
