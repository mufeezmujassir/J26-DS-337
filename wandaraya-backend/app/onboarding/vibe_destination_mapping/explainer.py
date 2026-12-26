"""Generate plain-English reasons for shortlist items."""

from __future__ import annotations

import logging
from typing import Dict, List, Tuple

from .models import DestinationProfile, ShortlistItem, VibeProfile
from .utils import format_reason

LOGGER = logging.getLogger(__name__)

TAG_LABELS = {
    "beach": "beach",
    "surf": "surf",
    "hiking": "hiking",
    "wildlife": "wildlife",
    "culture_heritage": "culture and heritage",
    "spiritual": "spiritual sites",
    "wellness": "wellness",
    "nightlife": "nightlife",
    "food": "food",
    "scenic": "scenic views",
    "romantic": "romantic vibe",
    "family_friendly": "family-friendly",
    "adventure_sports": "adventure sports",
    "tea_country": "tea country",
}

PENALTY_LABELS = {
    "crowded_for_relaxed_vibe": "Can feel crowded for a relaxed trip",
    "far_from_departure_point": "Far from your departure point",
    "low_accessibility_for_elderly": "Lower accessibility for elderly travellers",
}


class ShortlistExplainer:
    """Create short reasons for and against a shortlisted area."""

    def explain(
        self,
        item: ShortlistItem,
        vibe_profile: VibeProfile,
        destination: DestinationProfile,
        best_phrase: str | None = None,
        semantic_active: bool = False,
        is_top_third: bool = False,
    ) -> Tuple[List[str], List[str]]:
        """Generate reasons for and against a shortlist item."""
        reasons_for = self._reasons_for(item, vibe_profile, destination, best_phrase, semantic_active, is_top_third)
        reasons_against = self._reasons_against(item)
        return reasons_for, reasons_against

    def _reasons_for(
        self,
        item: ShortlistItem,
        vibe_profile: VibeProfile,
        destination: DestinationProfile,
        best_phrase: str | None = None,
        semantic_active: bool = False,
        is_top_third: bool = False,
    ) -> List[str]:
        """Build positive reasons."""
        reasons: List[str] = []

        if semantic_active and is_top_third and best_phrase:
            reasons.append(format_reason(f"Matches your vibe: '{best_phrase}'"))

        contributions: List[Tuple[str, float]] = []
        for tag, weight in vibe_profile.weights.items():
            if weight <= 0:
                continue
            strength = float(destination.tags.get(tag, 0.0))
            contribution = float(weight) * strength
            if contribution > 0:
                contributions.append((tag, contribution))

        contributions.sort(key=lambda x: x[1], reverse=True)
        for tag, _score in contributions[:3]:
            label = TAG_LABELS.get(tag, tag.replace("_", " "))
            reasons.append(format_reason(f"Good match for {label}"))

        if item.breakdown.budget_fit >= 0.8:
            reasons.append(format_reason("Fits your budget well"))
        if item.breakdown.season_fit >= 0.8:
            reasons.append(format_reason("Good season for your travel dates"))

        # Deduplicate while preserving order.
        seen: set[str] = set()
        unique: List[str] = []
        for reason in reasons:
            key = reason.lower()
            if key in seen or not reason:
                continue
            seen.add(key)
            unique.append(reason)
        return unique[:5]

    def _reasons_against(self, item: ShortlistItem) -> List[str]:
        """Build negative reasons from penalties and weak fits."""
        reasons: List[str] = []

        penalties = sorted(item.breakdown.penalties.items(), key=lambda x: x[1], reverse=True)
        for name, value in penalties:
            if value <= 0:
                continue
            label = PENALTY_LABELS.get(name, name.replace("_", " ").capitalize())
            reasons.append(format_reason(label))

        if item.breakdown.season_fit < 0.45:
            reasons.append(format_reason("Lower season fit for your dates"))
        if item.breakdown.practical_fit < 0.45:
            reasons.append(format_reason("Travel or access may be less convenient"))
        if item.breakdown.budget_fit < 0.45:
            reasons.append(format_reason("May not match your budget well"))

        seen: set[str] = set()
        unique: List[str] = []
        for reason in reasons:
            key = reason.lower()
            if key in seen or not reason:
                continue
            seen.add(key)
            unique.append(reason)
        return unique[:4]
