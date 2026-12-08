"""Vibe-to-Destination Mapping module (Component 4).

This module maps a PPEProfile to a diverse shortlist of destination AREAS.
It is a fast first filter; Component 1 ranks attractions inside selected areas.
"""

from .models import (
    ALLOWED_TAGS,
    DestinationProfile,
    DestinationShortlist,
    PPEProfile,
    ScoreBreakdown,
    ShortlistItem,
    VibeProfile,
)
from .ppe_adapter import PPEAdapter
from .repository import (
    PostgresProfileRepository,
    ProfileRepository,
    SeedProfileRepository,
    get_repository,
)
from .utils import budget_to_tier, clamp, load_config, month_range

__all__ = [
    "ALLOWED_TAGS",
    "DestinationProfile",
    "DestinationShortlist",
    "PPEProfile",
    "ScoreBreakdown",
    "ShortlistItem",
    "VibeProfile",
    "PPEAdapter",
    "PostgresProfileRepository",
    "ProfileRepository",
    "SeedProfileRepository",
    "get_repository",
    "budget_to_tier",
    "clamp",
    "load_config",
    "month_range",
]
