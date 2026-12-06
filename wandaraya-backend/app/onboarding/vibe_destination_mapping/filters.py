"""Hard filters and soft penalties for destination candidates.

Hard filters remove candidates that are unsuitable. Soft penalties reduce score
but do not remove candidates. Every removal/penalty includes a reason.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Tuple

from .models import DestinationProfile, PPEProfile, VibeProfile
from .utils import load_config, month_range

LOGGER = logging.getLogger(__name__)

# Budget tier ordering for hard-filter comparisons.
BUDGET_TIER_LEVEL = {
    "budget": 1,
    "mid": 2,
    "luxury": 3,
}

# Crowd levels considered "high" for relaxed-vibe soft penalty.
HIGH_CROWD_LEVEL = 4
RELAXED_CROWD_PENALTY = 0.10
FAR_FROM_DEPARTURE_PENALTY = 0.08
LOW_ACCESSIBILITY_ELDERLY_PENALTY = 0.10

# Departure points treated as Colombo-equivalent for distance heuristics.
COLOMBO_LIKE_DEPARTURE_POINTS = {
    "colombo",
    "colombo airport",
    "cmb",
    "katunayake",
    "bandaranaike international airport",
    "negombo",
}


class DestinationFilter:
    """Apply hard filters and soft penalties to destination candidates."""

    def __init__(self, config: Dict[str, Any] | None = None) -> None:
        """Create a filter.

        Args:
            config: Optional loaded configuration.
        """
        self.config = config or load_config()
        thresholds = self.config.get("thresholds", {})
        self.avoid_tag_strength = float(thresholds.get("avoid_tag_strength", 0.5))
        self.min_month_suitability = float(thresholds.get("min_month_suitability", 0.35))

    def apply_hard_filters(
        self,
        profile: PPEProfile,
        vibe_profile: VibeProfile,
        destinations: List[DestinationProfile],
    ) -> Tuple[List[DestinationProfile], List[Dict[str, str]]]:
        """Apply hard filters and return kept destinations and removals.

        Args:
            profile: PPE profile.
            vibe_profile: Built vibe profile.
            destinations: Candidate destination profiles.

        Returns:
            Tuple of (kept_destinations, removed_records). Each removed record
            contains ``area_id`` and ``reason``.
        """
        kept: List[DestinationProfile] = []
        removed: List[Dict[str, str]] = []

        for destination in destinations:
            reasons = self._hard_filter_reasons(profile, vibe_profile, destination)
            if reasons:
                reason_text = "; ".join(reasons)
                removed.append({"area_id": destination.area_id, "reason": reason_text})
                LOGGER.info("Hard-filtered %s: %s", destination.area_id, reason_text)
            else:
                kept.append(destination)

        LOGGER.info(
            "Hard filters kept %s/%s destinations (removed=%s)",
            len(kept),
            len(destinations),
            len(removed),
        )
        return kept, removed

    def _hard_filter_reasons(
        self,
        profile: PPEProfile,
        vibe_profile: VibeProfile,
        destination: DestinationProfile,
    ) -> List[str]:
        """Return hard-filter reasons for a destination (empty if kept)."""
        reasons: List[str] = []

        # 1. exclude_areas
        if destination.area_id in set(profile.exclude_areas):
            reasons.append("Excluded by user (exclude_areas)")

        # 2. hard_avoid tag strength above threshold
        for tag in vibe_profile.hard_avoid:
            strength = float(destination.tags.get(tag, 0.0))
            if strength > self.avoid_tag_strength:
                reasons.append(
                    f"Has avoided tag '{tag}' with strength {strength:.2f} > {self.avoid_tag_strength:.2f}"
                )

        # 3. price_level more than one level above budget tier
        budget_reason = self._budget_hard_filter_reason(profile, destination)
        if budget_reason:
            reasons.append(budget_reason)

        # 4. every trip month has suitability below min_month_suitability
        season_reason = self._season_hard_filter_reason(profile, destination)
        if season_reason:
            reasons.append(season_reason)

        # 5. too far for a very short trip
        distance_reason = self._short_trip_distance_reason(profile, destination)
        if distance_reason:
            reasons.append(distance_reason)

        return reasons

    def _budget_hard_filter_reason(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> str | None:
        """Return budget hard-filter reason when destination is too expensive."""
        tier = profile.budget_tier
        if not tier or tier == "unknown":
            return None
        tier_level = BUDGET_TIER_LEVEL.get(tier)
        if tier_level is None:
            return None
        # "More than one level above the budget tier"
        if destination.price_level - tier_level > 1:
            return (
                f"Price level {destination.price_level} is more than one level above "
                f"budget tier '{tier}'"
            )
        return None

    def _season_hard_filter_reason(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> str | None:
        """Return season hard-filter reason when all trip months are poor."""
        months = month_range(profile.start_date, profile.end_date)
        if not months:
            return None
        scores = [float(destination.month_suitability[m - 1]) for m in months]
        if scores and all(score < self.min_month_suitability for score in scores):
            months_str = ",".join(str(m) for m in months)
            max_score = max(scores)
            return (
                f"All trip months [{months_str}] have suitability below "
                f"{self.min_month_suitability:.2f} (max {max_score:.2f})"
            )
        return None

    def _short_trip_distance_reason(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> str | None:
        """Return distance hard-filter reason for very short trips."""
        duration = profile.duration_days
        if duration is None or duration >= 4:
            return None
        trip_hours = float(duration) * 24.0
        round_trip_hours = float(destination.hours_from_colombo) * 2.0
        # Spec: "hours_from_colombo × 2 greater than half the trip hours for trips under 4 days"
        if round_trip_hours > (trip_hours / 2.0):
            return (
                f"Too far for short trip ({duration} days): round trip "
                f"{round_trip_hours:.1f}h > half trip hours {trip_hours / 2.0:.1f}h"
            )
        return None

    def soft_penalties(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> Dict[str, float]:
        """Compute soft penalties for a destination.

        Args:
            profile: PPE profile.
            destination: Destination profile.

        Returns:
            Dict of penalty_name -> penalty value (positive numbers). Empty dict
            means no penalties.
        """
        penalties: Dict[str, float] = {}

        # Crowd penalty when vibe is relaxed.
        if profile.vibe == "relaxed" and destination.crowd_level >= HIGH_CROWD_LEVEL:
            penalties["crowded_for_relaxed_vibe"] = RELAXED_CROWD_PENALTY

        # Far from departure point (only when we can interpret departure point).
        departure = (profile.departure_point or "").strip().lower()
        if departure and departure in COLOMBO_LIKE_DEPARTURE_POINTS:
            # Use hours_from_colombo as a simple proxy.
            if destination.hours_from_colombo >= 6.0:
                penalties["far_from_departure_point"] = FAR_FROM_DEPARTURE_PENALTY
            elif destination.hours_from_colombo >= 4.0:
                penalties["far_from_departure_point"] = FAR_FROM_DEPARTURE_PENALTY / 2

        # Low accessibility when traveller has elderly members.
        if profile.has_elderly and destination.accessibility_score < 0.5:
            penalties["low_accessibility_for_elderly"] = LOW_ACCESSIBILITY_ELDERLY_PENALTY

        if penalties:
            LOGGER.debug("Soft penalties for %s: %s", destination.area_id, penalties)
        return penalties
