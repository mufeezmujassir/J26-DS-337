"""Build a VibeProfile from a PPEProfile.

The VibeProfile is an explainable weighted tag vector used by the scorer.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from .models import ALLOWED_TAGS, PPEProfile, VibeProfile
from .utils import clamp, load_config

LOGGER = logging.getLogger(__name__)

# Context adjustment magnitudes (small, explainable defaults).
CHILDREN_FAMILY_FRIENDLY_BOOST = 0.25
CHILDREN_NIGHTLIFE_PENALTY = -0.30
ELDERLY_HIKING_PENALTY = -0.30
ELDERLY_ADVENTURE_SPORTS_PENALTY = -0.30
ELDERLY_SURF_PENALTY = -0.30
LUXURY_WELLNESS_BOOST = 0.20
LUXURY_ROMANTIC_BOOST = 0.15


class VibeProfileBuilder:
    """Build a weighted vibe profile from PPE input."""

    def __init__(self, config: Dict[str, Any] | None = None) -> None:
        """Create a builder.

        Args:
            config: Optional loaded configuration.
        """
        self.config = config or load_config()

    def build(self, profile: PPEProfile) -> VibeProfile:
        """Build a VibeProfile from a PPEProfile.
        """
        weights: Dict[str, float] = {tag: 0.0 for tag in ALLOWED_TAGS}
        sources: Dict[str, List[str]] = {tag: [] for tag in ALLOWED_TAGS}

        self._apply_trip_type_base(profile, weights, sources)
        self._apply_vibe_shift(profile, weights, sources)
        self._apply_context(profile, weights, sources)
        self._apply_interest_vector(profile, weights, sources)
        hard_avoid = self._apply_avoid_tags(profile, weights, sources)

        # Clamp and drop empty source entries for cleanliness.
        final_weights: Dict[str, float] = {}
        final_sources: Dict[str, str] = {}
        for tag in ALLOWED_TAGS:
            final_weights[tag] = float(clamp(weights.get(tag, 0.0), 0.0, 1.0))
            if sources.get(tag):
                # Preserve order but remove duplicates.
                seen: set[str] = set()
                ordered: List[str] = []
                for src in sources[tag]:
                    if src not in seen:
                        seen.add(src)
                        ordered.append(src)
                final_sources[tag] = ",".join(ordered)

        vibe_profile = VibeProfile(
            weights=final_weights,
            hard_avoid=hard_avoid,
            sources=final_sources,
        )
        LOGGER.info(
            "Built vibe profile for trip_type=%s vibe=%s (nonzero_tags=%s, hard_avoid=%s)",
            profile.trip_type,
            profile.vibe,
            sum(1 for v in final_weights.values() if v > 0),
            hard_avoid,
        )
        return vibe_profile

    def _apply_trip_type_base(
        self, profile: PPEProfile, weights: Dict[str, float], sources: Dict[str, List[str]]
    ) -> None:
        """Apply trip-type base weights."""
        trip_base = self.config.get("trip_type_base", {})
        base = trip_base.get(profile.trip_type, {})
        if not isinstance(base, dict):
            LOGGER.warning("trip_type_base for '%s' is not a mapping; skipping", profile.trip_type)
            return
        if not base:
            LOGGER.warning("No trip_type_base found for trip_type='%s'", profile.trip_type)
            return
        for tag, value in base.items():
            if tag not in weights:
                LOGGER.warning("Ignoring unknown tag '%s' in trip_type_base.%s", tag, profile.trip_type)
                continue
            weights[tag] += float(value)
            sources[tag].append("trip_type")

    def _apply_vibe_shift(
        self, profile: PPEProfile, weights: Dict[str, float], sources: Dict[str, List[str]]
    ) -> None:
        """Apply vibe shift weights."""
        vibe_shifts = self.config.get("vibe_shift", {})
        vibe = profile.vibe

        if vibe == "mixed":
            relaxed = vibe_shifts.get("relaxed", {})
            active = vibe_shifts.get("active", {})
            self._apply_shift_dict(relaxed, 0.5, weights, sources, "vibe:mixed(relaxed)")
            self._apply_shift_dict(active, 0.5, weights, sources, "vibe:mixed(active)")
            return

        shift = vibe_shifts.get(vibe, {})
        if not isinstance(shift, dict):
            LOGGER.warning("vibe_shift for '%s' is not a mapping; skipping", vibe)
            return
        self._apply_shift_dict(shift, 1.0, weights, sources, f"vibe:{vibe}")

    def _apply_shift_dict(
        self,
        shift: Dict[str, Any],
        scale: float,
        weights: Dict[str, float],
        sources: Dict[str, List[str]],
        source_label: str,
    ) -> None:
        """Apply a weighted shift dictionary."""
        for tag, value in shift.items():
            if tag not in weights:
                LOGGER.warning("Ignoring unknown tag '%s' in %s", tag, source_label)
                continue
            weights[tag] += float(value) * scale
            sources[tag].append(source_label)

    def _apply_context(
        self, profile: PPEProfile, weights: Dict[str, float], sources: Dict[str, List[str]]
    ) -> None:
        """Apply context adjustments for children, elderly, and budget tier."""
        if profile.has_children:
            self._add(weights, sources, "family_friendly", CHILDREN_FAMILY_FRIENDLY_BOOST, "context:has_children")
            self._add(weights, sources, "nightlife", CHILDREN_NIGHTLIFE_PENALTY, "context:has_children")

        if profile.has_elderly:
            self._add(weights, sources, "hiking", ELDERLY_HIKING_PENALTY, "context:has_elderly")
            self._add(weights, sources, "adventure_sports", ELDERLY_ADVENTURE_SPORTS_PENALTY, "context:has_elderly")
            self._add(weights, sources, "surf", ELDERLY_SURF_PENALTY, "context:has_elderly")

        if profile.budget_tier == "luxury":
            self._add(weights, sources, "wellness", LUXURY_WELLNESS_BOOST, "context:luxury")
            self._add(weights, sources, "romantic", LUXURY_ROMANTIC_BOOST, "context:luxury")

    def _apply_interest_vector(
        self, profile: PPEProfile, weights: Dict[str, float], sources: Dict[str, List[str]]
    ) -> None:
        """Apply Component 3 interest vector as a capped boost."""
        if not profile.interest_vector:
            return

        max_boost = float(self.config.get("thresholds", {}).get("interest_boost_max", 0.15))
        for tag, interest in profile.interest_vector.items():
            if tag not in weights:
                LOGGER.warning("Ignoring unknown tag '%s' in interest_vector", tag)
                continue
            try:
                interest_val = float(interest)
            except (TypeError, ValueError):
                LOGGER.warning("Invalid interest_vector value for '%s': %r", tag, interest)
                continue
            boost = clamp(interest_val, 0.0, 1.0) * max_boost
            if boost > 0:
                weights[tag] += boost
                sources[tag].append("component3_interest")

    def _apply_avoid_tags(
        self, profile: PPEProfile, weights: Dict[str, float], sources: Dict[str, List[str]]
    ) -> List[str]:
        """Apply avoid tags by zeroing weight and recording hard_avoid."""
        hard_avoid: List[str] = []
        for tag in profile.avoid_tags:
            if tag not in weights:
                LOGGER.warning("Ignoring unknown avoid tag '%s'", tag)
                continue
            weights[tag] = 0.0
            hard_avoid.append(tag)
            sources[tag].append("avoid")
        return hard_avoid

    @staticmethod
    def _add(
        weights: Dict[str, float],
        sources: Dict[str, List[str]],
        tag: str,
        delta: float,
        source_label: str,
    ) -> None:
        """Add a delta to a tag weight and record source."""
        if tag not in weights:
            return
        weights[tag] += float(delta)
        sources[tag].append(source_label)
