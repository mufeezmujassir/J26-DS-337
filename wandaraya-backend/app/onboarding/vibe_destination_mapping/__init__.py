"""Vibe-to-Destination Mapping module (Component 4).

Maps a PPEProfile to a diverse shortlist of destination AREAs.
"""

from .baselines import PopularityBaseline, RandomBaseline, RuleTableBaseline, TagOnlyBaseline
from .confidence import ConfidenceEstimator
from .embeddings import AreaEmbeddingStore, EmbeddingProvider, FakeEmbeddingProvider
from .evaluation import EvaluationHarness
from .explainer import ShortlistExplainer
from .filters import DestinationFilter
from .mapper import VibeToDestinationMapper
from .models import (
    Counterfactual,
    DestinationProfile,
    DestinationShortlist,
    PPEProfile,
    ScoreBreakdown,
    ShortlistItem,
    VibeProfile,
)
from .ppe_adapter import PPEAdapter, PPEValidationError
from .repository import PostgresProfileRepository, ProfileRepository, SeedProfileRepository
from .scorer import DestinationScorer
from .semantic import SemanticMatcher
from .shortlist import ShortlistBuilder
from .vibe_profile import VibeProfileBuilder

__all__ = [
    "VibeToDestinationMapper",
    "PPEAdapter",
    "PPEValidationError",
    "PPEProfile",
    "DestinationProfile",
    "DestinationShortlist",
    "ShortlistItem",
    "VibeProfile",
    "ScoreBreakdown",
    "Counterfactual",
    "DestinationScorer",
    "DestinationFilter",
    "ShortlistBuilder",
    "ShortlistExplainer",
    "ConfidenceEstimator",
    "VibeProfileBuilder",
    "SemanticMatcher",
    "EmbeddingProvider",
    "FakeEmbeddingProvider",
    "AreaEmbeddingStore",
    "EvaluationHarness",
    "ProfileRepository",
    "SeedProfileRepository",
    "PostgresProfileRepository",
    "RuleTableBaseline",
    "PopularityBaseline",
    "RandomBaseline",
    "TagOnlyBaseline",
]
