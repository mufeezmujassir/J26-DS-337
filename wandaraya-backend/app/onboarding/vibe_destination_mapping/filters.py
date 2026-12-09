"""Hard filters and soft penalties for destination candidates.

Hard filters remove candidates that are unsuitable. Soft penalties reduce score
but do not remove candidates. Every removal/penalty includes a reason.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from .models import DestinationProfile, PPEProfile, VibeProfile
from .utils import load_config, month_range

LOGGER = logging.getLogger(__name__)

# Budget tier ordering for hard-filter comparisons.
BUDGET_TIER_LEVEL = {
    "budget": 1,
    "mid": 2,
    "luxury": 3,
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
        filters_cfg = self.config.get("filters", {})
        practical_cfg = self.config.get("practical_fit", {})

        self.avoid_tag_strength = float(thresholds.get("avoid_tag_strength", 0.5))
        # Season hard filter: only a hard filter when ALL trip months are below it.
        self.season_hard_filter = float(thresholds.get("season_hard_filter", 0.2))

        # Soft-penalty magnitudes.
        self.high_crowd_level = int(filters_cfg.get("high_crowd_level", 4))
        self.relaxed_crowd_penalty = float(filters_cfg.get("relaxed_crowd_penalty", 0.10))
        self.far_from_departure_penalty = float(filters_cfg.get("far_from_departure_penalty", 0.08))
        self.low_accessibility_elderly_penalty = float(
            filters_cfg.get("low_accessibility_elderly_penalty", 0.10)
        )

        # Colombo-like departure points for distance heuristics.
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
        self.far_departure_hours = float(filters_cfg.get("far_departure_hours", 6.0))
        self.mid_departure_hours = float(filters_cfg.get("mid_departure_hours", 4.0))

        # Short-trip distance hard filter.
        self.short_trip_days = int(filters_cfg.get("short_trip_days", 4))
        self.usable_hours_per_day = float(filters_cfg.get("usable_hours_per_day", 10))
        self.max_travel_share = float(filters_cfg.get("max_travel_share", 0.4))

        # Shared flag with scorer: when true, treat unknown departure as Colombo arrival.
        self.assume_colombo_arrival = bool(practical_cfg.get("assume_colombo_arrival", False))

    def apply_hard_filters(
        self,
        profile: PPEProfile,
        vibe_profile: VibeProfile,
        destinations: List[DestinationProfile],
    ) -> Tuple[List[DestinationProfile], List[Dict[str, str]]]:
        """Apply hard filters and return kept destinations and removals.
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

    def _is_colombo_like_departure(self, profile: PPEProfile) -> bool:
        """Return True when departure can be treated as Colombo-like."""
        departure = (profile.departure_point or "").strip().lower()
        if not departure:
            return self.assume_colombo_arrival
        return departure in self.colombo_like_departure_points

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

        # 4. every trip month has suitability below season_hard_filter threshold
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
    ) -> Optional[str]:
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
    ) -> Optional[str]:
        """Return season hard-filter reason when all trip months are poor.
        """
        months = month_range(profile.start_date, profile.end_date)
        if not months:
            return None
        scores = [float(destination.month_suitability[m - 1]) for m in months]
        if scores and all(score < self.season_hard_filter for score in scores):
            months_str = ",".join(str(m) for m in months)
            max_score = max(scores)
            return (
                f"All trip months [{months_str}] have suitability below "
                f"{self.season_hard_filter:.2f} (max {max_score:.2f})"
            )
        return None

    def _short_trip_distance_reason(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> Optional[str]:
        """Return distance hard-filter reason for very short trips."""
        duration = profile.duration_days
        if duration is None or duration >= self.short_trip_days:
            return None

        # Only apply when departure is Colombo-like / assumed Colombo arrival.
        if not self._is_colombo_like_departure(profile):
            return None

        usable_hours = float(duration) * self.usable_hours_per_day
        round_trip_hours = 2.0 * float(destination.hours_from_colombo)
        max_travel_hours = self.max_travel_share * usable_hours
        if round_trip_hours > max_travel_hours:
            return (
                f"Too far for short trip ({duration} days, usable={usable_hours:.1f}h): "
                f"round trip {round_trip_hours:.1f}h > "
                f"{self.max_travel_share:.0%} of usable hours ({max_travel_hours:.1f}h)"
            )
        return None

    def soft_penalties(
        self, profile: PPEProfile, destination: DestinationProfile
    ) -> Dict[str, float]:
        """Compute soft penalties for a destination.
        """
        penalties: Dict[str, float] = {}

        # Crowd penalty when vibe is relaxed.
        if profile.vibe == "relaxed" and destination.crowd_level >= self.high_crowd_level:
            penalties["crowded_for_relaxed_vibe"] = self.relaxed_crowd_penalty

        # Far from departure point (only when departure is Colombo-like/assumed).
        if self._is_colombo_like_departure(profile):
            hours = float(destination.hours_from_colombo)
            if hours >= self.far_departure_hours:
                penalties["far_from_departure_point"] = self.far_from_departure_penalty
            elif hours >= self.mid_departure_hours:
                penalties["far_from_departure_point"] = self.far_from_departure_penalty / 2

        # Low accessibility when traveller has elderly members.
        if profile.has_elderly and destination.accessibility_score < 0.5:
            penalties["low_accessibility_for_elderly"] = self.low_accessibility_elderly_penalty

        if penalties:
            LOGGER.debug("Soft penalties for %s: %s", destination.area_id, penalties)
        return penalties
