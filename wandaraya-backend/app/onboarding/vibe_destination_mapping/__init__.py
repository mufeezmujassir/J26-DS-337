"""Vibe-to-Destination Mapping module (Component 4).

Maps a PPEProfile to a diverse shortlist of destination AREAs.
"""

from .baselines import PopularityBaseline, RandomBaseline, RuleTableBaseline, TagOnlyBaseline
from .mapper import VibeToDestinationMapper
from .scorer import DestinationScorer
from .shortlist import ShortlistBuilder

__all__ = [
    "VibeToDestinationMapper",
    "DestinationScorer",
    "ShortlistBuilder",
    "RuleTableBaseline",
    "PopularityBaseline",
    "RandomBaseline",
    "TagOnlyBaseline",
]
