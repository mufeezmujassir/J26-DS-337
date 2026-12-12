"""Hard filters and soft penalties for destination candidates.

Hard filters remove candidates that are unsuitable. Soft penalties reduce score
but do not remove candidates. Every removal/penalty includes a reason.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Set, Tuple

from .models import DestinationProfile, PPEProfile, VibeProfile
from .utils import is_colombo_like_departure, load_config, month_range

LOGGER = logging.getLogger(__name__)

# Budget tier ordering for hard-filter comparisons.
BUDGET_TIER_LEVEL = {
    "budget": 1,
    "mid": 2,
    "luxury": 3,
}

# Stable hard filter IDs.
FILTER_EXCLUDE = "exclude"
FILTER_AVOID_TAG = "avoid_tag"
FILTER_BUDGET = "budget"
FILTER_SEASON = "season"
FILTER_SHORT_TRIP_DISTANCE = "short_trip_distance"

HARD_FILTER_IDS = {
    FILTER_EXCLUDE,
    FILTER_AVOID_TAG,
    FILTER_BUDGET,
    FILTER_SEASON,
    FILTER_SHORT_TRIP_DISTANCE,
}
NON_RELAXABLE_FILTERS = {FILTER_EXCLUDE, FILTER_AVOID_TAG, FILTER_BUDGET}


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

        self.far_departure_hours = float(filters_cfg.get("far_departure_hours", 6.0))
        self.mid_departure_hours = float(filters_cfg.get("mid_departure_hours", 4.0))

        # Short-trip distance hard filter.
        self.short_trip_distance_days = int(filters_cfg.get("short_trip_distance_days", 4))
        self.usable_hours_per_day = float(filters_cfg.get("usable_hours_per_day", 10))
        self.max_travel_share = float(filters_cfg.get("max_travel_share", 0.4))

    def apply_hard_filters(
        self,
        profile: PPEProfile,
        vibe_profile: VibeProfile,
        destinations: List[DestinationProfile],
        relax: Set[str] | None = None,
    ) -> Tuple[List[DestinationProfile], List[Dict[str, Any]]]:
        """Apply hard filters and return kept destinations and removals.

        Args:
            profile: Normalised PPE profile.
            vibe_profile: Vibe profile (hard_avoid used for avoid-tag filter).
            destinations: Candidate destinations.
            relax: Optional set of filter IDs to skip. Non-relaxable filters
                (exclude, avoid_tag, budget) are never relaxed even if passed.

        Returns:
            (kept, removed) where removed items contain area_id, reason, filter.
        """
        relax = self._normalise_relax(relax)
        kept: List[DestinationProfile] = []
        removed: List[Dict[str, Any]] = []

        for destination in destinations:
            reasons, filter_ids = self._hard_filter_reasons(
                profile, vibe_profile, destination, relax=relax
            )
            if reasons:
                reason_text = "; ".join(reasons)
                removed.append(
                    {
                        "area_id": destination.area_id,
                        "reason": reason_text,
                        "filter": filter_ids,
                    }
                )
                LOGGER.info("Hard-filtered %s: %s", destination.area_id, reason_text)
            else:
                kept.append(destination)

        LOGGER.info(
            "Hard filters kept %s/%s destinations (removed=%s, relaxed=%s)",
            len(kept),
            len(destinations),
            len(removed),
            sorted(relax),
        )
        return kept, removed

    def apply_explicit_constraints(
        self,
        profile: PPEProfile,
        vibe_profile: VibeProfile,
        destinations: List[DestinationProfile],
    ) -> Tuple[List[DestinationProfile], List[Dict[str, Any]]]:
        """Apply only explicit user constraints (exclude_areas + avoid_tags).

        This reuses the same filter logic as hard filtering but only for
        explicit constraints. Used by baselines for fair comparison.
        """
        kept: List[DestinationProfile] = []
        removed: List[Dict[str, Any]] = []
        for destination in destinations:
            reasons, filter_ids = self._hard_filter_reasons(
                profile,
                vibe_profile,
                destination,
                relax=set(),
                only={FILTER_EXCLUDE, FILTER_AVOID_TAG},
            )
            if reasons:
                reason_text = "; ".join(reasons)
                removed.append({"area_id": destination.area_id, "reason": reason_text, "filter": filter_ids})
                LOGGER.info("Constraint-filtered %s: %s", destination.area_id, reason_text)
            else:
                kept.append(destination)
        LOGGER.info(
            "Explicit constraints kept %s/%s destinations (removed=%s)",
            len(kept), len(destinations), len(removed),
        )
        return kept, removed

    def _normalise_relax(self, relax: Set[str] | None) -> Set[str]:
        """Validate and normalise relax set."""
        if not relax:
            return set()
        requested = {str(x) for x in relax}
        unknown = requested - HARD_FILTER_IDS
        if unknown:
            LOGGER.warning("Unknown filter IDs in relax set ignored: %s", sorted(unknown))
        blocked = requested & NON_RELAXABLE_FILTERS
        if blocked:
            LOGGER.warning(
                "Non-relaxable filters cannot be relaxed (ignored): %s",
                sorted(blocked),
            )
        return (requested & HARD_FILTER_IDS) - NON_RELAXABLE_FILTERS

    def _is_colombo_like_departure(self, profile: PPEProfile) -> bool:
        """Return True when departure can be treated as Colombo-like."""
        return is_colombo_like_departure(profile, self.config)

    def _hard_filter_reasons(
        self,
        profile: PPEProfile,
        vibe_profile: VibeProfile,
        destination: DestinationProfile,
        relax: Set[str] | None = None,
        only: Set[str] | None = None,
    ) -> Tuple[List[str], List[str]]:
        """Return hard-filter reasons and filter IDs for a destination."""
        relax = relax or set()
        active = set(only) if only is not None else set(HARD_FILTER_IDS)
        reasons: List[str] = []
        filter_ids: List[str] = []

        # 1. exclude_areas
        if FILTER_EXCLUDE in active and FILTER_EXCLUDE not in relax and destination.area_id in set(profile.exclude_areas):
            reasons.append("Excluded by user (exclude_areas)")
            filter_ids.append(FILTER_EXCLUDE)

        # 2. hard_avoid tag strength above threshold
        if FILTER_AVOID_TAG in active and FILTER_AVOID_TAG not in relax:
            for tag in vibe_profile.hard_avoid:
                strength = float(destination.tags.get(tag, 0.0))
                if strength > self.avoid_tag_strength:
                    reasons.append(
                        f"Has avoided tag '{tag}' with strength {strength:.2f} > {self.avoid_tag_strength:.2f}"
                    )
                    if FILTER_AVOID_TAG not in filter_ids:
                        filter_ids.append(FILTER_AVOID_TAG)

        # 3. price_level more than one level above budget tier
        if FILTER_BUDGET in active and FILTER_BUDGET not in relax:
            budget_reason = self._budget_hard_filter_reason(profile, destination)
            if budget_reason:
                reasons.append(budget_reason)
                filter_ids.append(FILTER_BUDGET)

        # 4. every trip month has suitability below season_hard_filter threshold
        if FILTER_SEASON in active and FILTER_SEASON not in relax:
            season_reason = self._season_hard_filter_reason(profile, destination)
            if season_reason:
                reasons.append(season_reason)
                filter_ids.append(FILTER_SEASON)

        # 5. too far for a very short trip
        if FILTER_SHORT_TRIP_DISTANCE in active and FILTER_SHORT_TRIP_DISTANCE not in relax:
            distance_reason = self._short_trip_distance_reason(profile, destination)
            if distance_reason:
                reasons.append(distance_reason)
                filter_ids.append(FILTER_SHORT_TRIP_DISTANCE)

        return reasons, filter_ids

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
        """Return season hard-filter reason when all trip months are poor."""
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
        if duration is None or duration >= self.short_trip_distance_days:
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
        """Compute soft penalties for a destination."""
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
