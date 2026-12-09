"""Feature-matching scorer for destination areas.

Scores a destination against a VibeProfile using explainable components.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from .filters import DestinationFilter
from .models import DestinationProfile, PPEProfile, ScoreBreakdown, VibeProfile
from .utils import clamp, load_config, month_day_weights

LOGGER = logging.getLogger(__name__)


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

        budget_cfg = self.config.get("budget_fit", {})
        self.budget_tier_targets: Dict[str, float] = {
            str(k): float(v)
            for k, v in (budget_cfg.get("tier_targets", {}) or {}).items()
        }
        # Defaults match config.yaml starting values.
        self.budget_tier_targets.setdefault("budget", 1.0)
        self.budget_tier_targets.setdefault("mid", 2.0)
        self.budget_tier_targets.setdefault("luxury", 3.5)
        self.under_tier_penalty_factor = float(budget_cfg.get("under_tier_penalty_factor", 0.3))

        practical_cfg = self.config.get("practical_fit", {})
        self.max_travel_hours = float(practical_cfg.get("max_travel_hours", 10.0))
        self.assume_colombo_arrival = bool(practical_cfg.get("assume_colombo_arrival", False))

        stay_cfg = self.config.get("stay_fit", {})
        self.long_trip_days = int(stay_cfg.get("long_trip_days", 4))

        filters_cfg = self.config.get("filters", {})
        colombo_like = filters_cfg.get(
            "colombo_like_departure_points",
            [
                "colombo",
                "colombo airport",
                "cmb",
                "katunayake",
                "bandaranaike international airport",
                "negombo",
            ],
        )
        self.colombo_like_departure_points = {
            str(p).strip().lower() for p in colombo_like if str(p).strip()
        }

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

        target = self.budget_tier_targets.get(str(tier))
        if target is None:
            return 0.5, f"Unrecognised budget tier '{tier}'; budget fit set to neutral (0.5)."

        diff = float(destination.price_level) - float(target)
        if diff > 0:
            # Over budget target: full penalty.
            penalty = diff / 3.0
        else:
            # Under budget target: softer penalty.
            penalty = (abs(diff) / 3.0) * self.under_tier_penalty_factor

        score = 1.0 - penalty
        return clamp(score, 0.0, 1.0), None

    def _season_fit(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> Tuple[float, Optional[str]]:
        """Compute season fit from month suitability over trip dates."""
        weights = month_day_weights(profile.start_date, profile.end_date)
        if not weights:
            return 0.5, "No trip dates provided; season fit set to neutral (0.5)."

        weighted_sum = 0.0
        total_days = 0
        for month, days in weights.items():
            month_score = float(destination.month_suitability[month - 1])
            weighted_sum += month_score * days
            total_days += days

        if total_days <= 0:
            return 0.5, "No trip dates provided; season fit set to neutral (0.5)."
        return clamp(weighted_sum / total_days, 0.0, 1.0), None

    def _stay_fit(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> Tuple[float, Optional[str]]:
        """Compute stay fit from trip duration vs typical stay range."""
        duration = profile.duration_days
        if duration is None:
            return 0.5, "No trip duration provided; stay fit set to neutral (0.5)."

        target_days = float(duration)
        if int(duration) > self.long_trip_days:
            shortlist_size = self._target_shortlist_size_for_duration(int(duration))
            shortlist_size = max(1, shortlist_size)
            target_days = float(duration) / float(shortlist_size)

        min_days = float(destination.typical_stay_days_min)
        max_days = float(destination.typical_stay_days_max)
        if min_days <= target_days <= max_days:
            return 1.0, None

        if target_days < min_days:
            distance = min_days - target_days
            scale = max(1.0, min_days)
        else:
            distance = target_days - max_days
            scale = max(1.0, max_days)

        score = 1.0 - (distance / (scale + 2.0))
        return clamp(score, 0.0, 1.0), None

    def _target_shortlist_size_for_duration(self, duration_days: int) -> int:
        """Return configured shortlist size used as long-trip stay divisor."""
        shortlist_cfg = self.config.get("shortlist_size", {})
        short_trip_days = int(shortlist_cfg.get("short_trip_days", 3))
        long_trip_days = int(shortlist_cfg.get("long_trip_days", 7))
        if duration_days < short_trip_days:
            return int(shortlist_cfg.get("short_trip_size", 3))
        if duration_days >= long_trip_days:
            return int(shortlist_cfg.get("long_trip_size", 7))
        return int(shortlist_cfg.get("medium_trip_size", 5))

    def _is_colombo_like_departure(self, profile: PPEProfile) -> bool:
        """Return True when departure is explicitly Colombo-like."""
        departure = (profile.departure_point or "").strip().lower()
        return bool(departure) and departure in self.colombo_like_departure_points

    def _practical_fit(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> Tuple[float, Optional[str]]:
        """Compute practical fit from accessibility and travel time."""
        accessibility = clamp(float(destination.accessibility_score), 0.0, 1.0)

        departure = (profile.departure_point or "").strip()
        colombo_like = self._is_colombo_like_departure(profile)
        assumption: Optional[str] = None

        if colombo_like:
            travel_score = 1.0 - clamp(
                float(destination.hours_from_colombo) / max(self.max_travel_hours, 0.001),
                0.0,
                1.0,
            )
        elif self.assume_colombo_arrival:
            travel_score = 1.0 - clamp(
                float(destination.hours_from_colombo) / max(self.max_travel_hours, 0.001),
                0.0,
                1.0,
            )
            assumption = "Departure not Colombo-like; assumed Colombo arrival for travel-time estimate."
        else:
            # Missing or unknown departure: do not use Colombo proxy.
            travel_score = 0.5
            assumption = "travel distance not considered"
            # Keep local variable referenced for clarity when departure exists but is unknown.
            _ = departure

        # If elderly, accessibility matters more.
        if profile.has_elderly:
            score = 0.7 * accessibility + 0.3 * travel_score
        else:
            score = 0.5 * accessibility + 0.5 * travel_score

        return clamp(score, 0.0, 1.0), assumption
