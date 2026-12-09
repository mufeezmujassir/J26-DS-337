"""Baseline recommenders for evaluation comparison.

These baselines are intentionally simple and are used only for evaluation.
They are not the production mapping logic.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Tuple

from .models import (
    DestinationShortlist,
    PPEProfile,
    ScoreBreakdown,
    ShortlistItem,
    VibeProfile,
)
from .repository import ProfileRepository, get_repository
from .utils import load_config

LOGGER = logging.getLogger(__name__)

RULE_TABLE: Dict[Tuple[str, str], List[str]] = {
    ("honeymoon", "relaxed"): ["bentota", "tangalle", "mirissa", "nuwara_eliya", "pasikudah"],
    ("honeymoon", "active"): ["ella", "mirissa", "kandy", "sigiriya", "trincomalee"],
    ("honeymoon", "adventurous"): ["ella", "arugam_bay", "yala", "mirissa", "sigiriya"],
    ("honeymoon", "mixed"): ["mirissa", "ella", "kandy", "bentota", "sigiriya"],
    ("honeymoon", "cultural"): ["kandy", "sigiriya", "anuradhapura", "galle", "nuwara_eliya"],
    ("friends", "relaxed"): ["mirissa", "unawatuna", "hikkaduwa", "arugam_bay", "negombo"],
    ("friends", "active"): ["ella", "arugam_bay", "sigiriya", "kandy", "weligama"],
    ("friends", "adventurous"): ["ella", "arugam_bay", "yala", "sinharaja", "trincomalee"],
    ("friends", "mixed"): ["ella", "kandy", "sigiriya", "mirissa", "arugam_bay"],
    ("friends", "cultural"): ["kandy", "sigiriya", "anuradhapura", "polonnaruwa", "galle"],
    ("family", "relaxed"): ["bentota", "kandy", "nuwara_eliya", "galle", "pasikudah"],
    ("family", "active"): ["sigiriya", "kandy", "yala", "ella", "galle"],
    ("family", "adventurous"): ["yala", "sigiriya", "ella", "sinharaja", "trincomalee"],
    ("family", "mixed"): ["kandy", "sigiriya", "galle", "bentota", "yala"],
    ("family", "cultural"): ["kandy", "anuradhapura", "sigiriya", "polonnaruwa", "galle"],
    ("solo", "relaxed"): ["mirissa", "ella", "unawatuna", "galle", "negombo"],
    ("solo", "active"): ["ella", "sigiriya", "arugam_bay", "kandy", "weligama"],
    ("solo", "adventurous"): ["ella", "arugam_bay", "sinharaja", "yala", "weligama"],
    ("solo", "mixed"): ["ella", "kandy", "mirissa", "sigiriya", "galle"],
    ("solo", "cultural"): ["anuradhapura", "kandy", "sigiriya", "polonnaruwa", "jaffna"],
    ("cultural", "relaxed"): ["kandy", "anuradhapura", "galle", "polonnaruwa", "nuwara_eliya"],
    ("cultural", "active"): ["sigiriya", "kandy", "anuradhapura", "polonnaruwa", "ella"],
    ("cultural", "adventurous"): ["sigiriya", "ella", "yala", "anuradhapura", "kandy"],
    ("cultural", "mixed"): ["kandy", "sigiriya", "anuradhapura", "polonnaruwa", "galle"],
    ("cultural", "cultural"): ["anuradhapura", "polonnaruwa", "kandy", "sigiriya", "jaffna"],
    ("pilgrimage", "relaxed"): ["anuradhapura", "kandy", "polonnaruwa", "jaffna", "sigiriya"],
    ("pilgrimage", "active"): ["anuradhapura", "kandy", "sigiriya", "polonnaruwa", "ella"],
    ("pilgrimage", "adventurous"): ["sigiriya", "anuradhapura", "ella", "kandy", "yala"],
    ("pilgrimage", "mixed"): ["anuradhapura", "kandy", "polonnaruwa", "sigiriya", "jaffna"],
    ("pilgrimage", "cultural"): ["anuradhapura", "polonnaruwa", "kandy", "jaffna", "sigiriya"],
}

POPULARITY_LIST = ["sigiriya", "kandy", "ella", "galle", "mirissa", "yala", "nuwara_eliya"]


def _make_breakdown(score: float) -> ScoreBreakdown:
    """Create a simple neutral breakdown for baseline outputs."""
    s = max(0.0, min(1.0, float(score)))
    return ScoreBreakdown(
        tag_match=s,
        budget_fit=0.5,
        season_fit=0.5,
        stay_fit=0.5,
        practical_fit=0.5,
        penalties={},
        total=s,
    )


class RuleTableBaseline:
    """Fixed rule-table baseline: (trip_type, vibe) -> area list."""

    def __init__(self, repository: ProfileRepository | None = None, config: Dict | None = None) -> None:
        """Create baseline.

        Args:
            repository: Destination repository.
            config: Optional config.
        """
        self.config = config or load_config()
        self.repository = repository or get_repository(self.config)

    def map_to_destinations(self, profile: PPEProfile) -> DestinationShortlist:
        """Return a fixed shortlist based on trip type and vibe."""
        area_ids = RULE_TABLE.get((profile.trip_type, profile.vibe), POPULARITY_LIST[:5])
        return _build_shortlist_from_ids(
            repository=self.repository,
            area_ids=area_ids,
            profile=profile,
            label="rule_table_baseline",
        )


class PopularityBaseline:
    """Popularity baseline: same most-visited areas regardless of input."""

    def __init__(self, repository: ProfileRepository | None = None, config: Dict | None = None) -> None:
        """Create baseline.

        Args:
            repository: Destination repository.
            config: Optional config.
        """
        self.config = config or load_config()
        self.repository = repository or get_repository(self.config)

    def map_to_destinations(self, profile: PPEProfile) -> DestinationShortlist:
        """Return a fixed popularity shortlist."""
        return _build_shortlist_from_ids(
            repository=self.repository,
            area_ids=POPULARITY_LIST[:5],
            profile=profile,
            label="popularity_baseline",
        )


def _build_shortlist_from_ids(
    repository: ProfileRepository,
    area_ids: List[str],
    profile: PPEProfile,
    label: str,
) -> DestinationShortlist:
    """Build a DestinationShortlist from area IDs."""
    items: List[ShortlistItem] = []
    score = 1.0
    for rank, area_id in enumerate(area_ids, start=1):
        dest = repository.get(area_id)
        if dest is None:
            continue
        items.append(
            ShortlistItem(
                area_id=dest.area_id,
                name=dest.name,
                region=dest.region,
                score=round(score, 4),
                rank=rank,
                reasons_for=[f"Baseline suggestion ({label})"],
                reasons_against=[],
                breakdown=_make_breakdown(score),
                evidence_score=dest.evidence_score,
                role="primary",
            )
        )
        score -= 0.05

    return DestinationShortlist(
        items=items,
        reserve=[],
        vibe_profile=VibeProfile(weights={}, hard_avoid=[], sources={"baseline": label}),
        assumptions=[f"Baseline output ({label}); not personalized scoring."],
        removed=[],
        overall_confidence=0.2,
        data_source=repository.data_source_name(),
    )
