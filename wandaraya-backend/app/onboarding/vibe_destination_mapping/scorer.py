"""Feature-matching scorer for destination areas.

Scores a destination against a VibeProfile using explainable components.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from .filters import DestinationFilter
from .models import DestinationProfile, PPEProfile, ScoreBreakdown, VibeProfile
from .utils import clamp, load_config, month_range

LOGGER = logging.getLogger(__name__)

BUDGET_TIER_TO_PRICE = {
    "budget": 1.0,
    "mid": 2.0,
    "luxury": 3.5,  # luxury travellers can fit 3-4; use 3.5 as target centre
}

MAX_PRICE_LEVEL = 4.0
MAX_TRAVEL_HOURS = 10.0


class DestinationScorer:
    """Score destinations against a vibe profile."""

    def __init__(self, config: Dict[str, Any] | None = None) -> None:
        """Create a scorer.

        Args:
            config: Optional loaded configuration.
        """
        self.config = config or load_config()
        weights = self.config.get("scoring_weights", {})
        self.weight_tag_match = float(weights.get("tag_match", 0.55))
        self.weight_budget_fit = float(weights.get("budget_fit", 0.15))
        self.weight_season_fit = float(weights.get("season_fit", 0.15))
        self.weight_stay_fit = float(weights.get("stay_fit", 0.05))
        self.weight_practical_fit = float(weights.get("practical_fit", 0.10))
        self._filter = DestinationFilter(self.config)
        self.last_assumptions: List[str] = []

    def score(
        self,
        profile: PPEProfile,
        vibe_profile: VibeProfile,
        destination: DestinationProfile,
        penalties: Optional[Dict[str, float]] = None,
    ) -> ScoreBreakdown:
        """Score a destination area."""
        
        breakdown, _assumptions = self.score_with_assumptions(
            profile, vibe_profile, destination, penalties=penalties
        )
        return breakdown

    def score_with_assumptions(
        self,
        profile: PPEProfile,
        vibe_profile: VibeProfile,
        destination: DestinationProfile,
        penalties: Optional[Dict[str, float]] = None,
    ) -> Tuple[ScoreBreakdown, List[str]]:
        """Score a destination and return assumptions.

        The total score formula is:
            raw = w_tag*tag_match + w_budget*budget_fit + w_season*season_fit
                  + w_stay*stay_fit + w_practical*practical_fit
            total = clamp(raw - sum(penalties.values()), 0, 1)"""

        assumptions: List[str] = []

        tag_match = self._tag_match(vibe_profile, destination)
        budget_fit, budget_assumption = self._budget_fit(profile, destination)
        season_fit, season_assumption = self._season_fit(profile, destination)
        stay_fit, stay_assumption = self._stay_fit(profile, destination)
        practical_fit, practical_assumption = self._practical_fit(profile, destination)

        for assumption in [budget_assumption, season_assumption, stay_assumption, practical_assumption]:
            if assumption:
                assumptions.append(assumption)

        if penalties is None:
            penalties = self._filter.soft_penalties(profile, destination)
        else:
            penalties = dict(penalties)

        raw = (
            self.weight_tag_match * tag_match
            + self.weight_budget_fit * budget_fit
            + self.weight_season_fit * season_fit
            + self.weight_stay_fit * stay_fit
            + self.weight_practical_fit * practical_fit
        )
        penalty_total = sum(max(0.0, float(v)) for v in penalties.values())
        total = clamp(raw - penalty_total, 0.0, 1.0)

        breakdown = ScoreBreakdown(
            tag_match=round(clamp(tag_match), 6),
            budget_fit=round(clamp(budget_fit), 6),
            season_fit=round(clamp(season_fit), 6),
            stay_fit=round(clamp(stay_fit), 6),
            practical_fit=round(clamp(practical_fit), 6),
            penalties={k: round(float(v), 6) for k, v in penalties.items()},
            total=round(total, 6),
        )
        self.last_assumptions = assumptions
        return breakdown, assumptions

    def _tag_match(self, vibe_profile: VibeProfile, destination: DestinationProfile) -> float:
        """Compute weighted overlap tag match normalised to 0..1.

        Formula:
            Let w_t be the vibe weight for tag t (0..1), and d_t be the
            destination strength for tag t (0..1, missing treated as 0).
            numerator = sum_t (w_t * d_t)
            denom     = sum_t (w_t) over tags where w_t > 0
            tag_match = numerator / denom  if denom > 0 else 0"""

        numerator = 0.0
        denom = 0.0
        for tag, weight in vibe_profile.weights.items():
            w = float(weight)
            if w <= 0:
                continue
            d = float(destination.tags.get(tag, 0.0))
            numerator += w * d
            denom += w
        if denom <= 0:
            return 0.0
        return clamp(numerator / denom, 0.0, 1.0)

    def _budget_fit(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> Tuple[float, Optional[str]]:
        """Compute budget fit from destination price level and budget tier."""
        tier = profile.budget_tier
        amount = profile.budget_per_person_per_day

        if amount is None and not tier:
            return 0.5, "No budget amount provided; budget fit set to neutral (0.5)."

        if not tier or tier == "unknown":
            return 0.5, "Budget tier unknown; budget fit set to neutral (0.5)."

        target = BUDGET_TIER_TO_PRICE.get(tier)
        if target is None:
            return 0.5, f"Unrecognised budget tier '{tier}'; budget fit set to neutral (0.5)."

        diff = abs(float(destination.price_level) - target)
        # Max possible diff is 3 (price 1 vs target 4). Normalise by 3.
        score = 1.0 - (diff / 3.0)
        return clamp(score, 0.0, 1.0), None

    def _season_fit(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> Tuple[float, Optional[str]]:
        """Compute season fit from month suitability over trip dates."""
        months = month_range(profile.start_date, profile.end_date)
        if not months:
            return 0.5, "No trip dates provided; season fit set to neutral (0.5)."
        scores = [float(destination.month_suitability[m - 1]) for m in months]
        if not scores:
            return 0.5, "No trip dates provided; season fit set to neutral (0.5)."
        return clamp(sum(scores) / len(scores), 0.0, 1.0), None

    def _stay_fit(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> Tuple[float, Optional[str]]:
        """Compute stay fit from trip duration vs typical stay range."""
        duration = profile.duration_days
        if duration is None:
            return 0.5, "No trip duration provided; stay fit set to neutral (0.5)."

        min_days = int(destination.typical_stay_days_min)
        max_days = int(destination.typical_stay_days_max)
        if min_days <= duration <= max_days:
            return 1.0, None

        if duration < min_days:
            distance = min_days - duration
            scale = max(1, min_days)
        else:
            distance = duration - max_days
            scale = max(1, max_days)

        score = 1.0 - (distance / (scale + 2.0))
        return clamp(score, 0.0, 1.0), None

    def _practical_fit(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> Tuple[float, Optional[str]]:
        """Compute practical fit from accessibility and travel time."""
        assumptions: List[str] = []
        accessibility = clamp(float(destination.accessibility_score), 0.0, 1.0)

        # Travel score: closer is better. Use hours_from_colombo as general proxy.
        travel_score = 1.0 - clamp(float(destination.hours_from_colombo) / MAX_TRAVEL_HOURS, 0.0, 1.0)
        if not profile.departure_point:
            assumptions.append("No departure point provided; travel-time fit used Colombo proxy.")

        # If elderly, accessibility matters more.
        if profile.has_elderly:
            score = 0.7 * accessibility + 0.3 * travel_score
        else:
            score = 0.5 * accessibility + 0.5 * travel_score

        return clamp(score, 0.0, 1.0), (" ".join(assumptions) if assumptions else None)
