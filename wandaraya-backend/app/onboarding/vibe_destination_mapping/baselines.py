"""Baseline recommenders for evaluation comparison.

These baselines are intentionally simple and are used only for evaluation.
They are not the production mapping logic.

NOTE: RULE_TABLE is author-written and is a baseline, not ground truth.
"""

from __future__ import annotations

import logging
import random
from typing import Dict, List, Optional, Tuple

from .filters import DestinationFilter
from .models import (
    DestinationProfile,
    DestinationShortlist,
    PPEProfile,
    ScoreBreakdown,
    ShortlistItem,
    VibeProfile,
)
from .repository import ProfileRepository, get_repository
from .shortlist import ShortlistBuilder
from .utils import cosine_similarity, load_config
from .vibe_profile import VibeProfileBuilder

LOGGER = logging.getLogger(__name__)

# Author-written baseline mapping (not ground truth).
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


class BaseBaseline:
    """Common baseline interface."""

    name: str = "baseline"

    def map_to_destinations(self, profile: PPEProfile) -> DestinationShortlist:  # pragma: no cover - interface
        raise NotImplementedError


class _ConstraintAwareBaseline(BaseBaseline):
    """Shared helpers for baselines that respect explicit user constraints."""

    def __init__(self, repository: ProfileRepository | None = None, config: Dict | None = None) -> None:
        self.config = config or load_config()
        self.repository = repository or get_repository(self.config)
        self.filter = DestinationFilter(self.config)
        self.vibe_builder = VibeProfileBuilder(self.config)
        self.shortlist_builder = ShortlistBuilder(self.config)

    def _allowed_destinations(self, profile: PPEProfile) -> Tuple[List[DestinationProfile], List[Dict[str, object]], VibeProfile]:
        """Return destinations allowed by explicit constraints (exclude/avoid only)."""
        vibe_profile = self.vibe_builder.build(profile)
        all_destinations = self.repository.get_all()
        kept, removed = self.filter.apply_explicit_constraints(profile, vibe_profile, all_destinations)
        return kept, removed, vibe_profile

    def _target_size(self, profile: PPEProfile) -> int:
        return self.shortlist_builder.target_size(profile)

    def _build_shortlist(
        self,
        profile: PPEProfile,
        ordered_ids: List[str],
        label: str,
    ) -> DestinationShortlist:
        """Build baseline shortlist from ordered area IDs with constraint filtering."""
        allowed, removed, _vibe_profile = self._allowed_destinations(profile)
        allowed_ids = [d.area_id for d in allowed]
        allowed_set = set(allowed_ids)

        # Keep requested order, but only allowed IDs.
        selected_ids: List[str] = [aid for aid in ordered_ids if aid in allowed_set]

        assumptions = [f"Baseline output ({label}); not personalized scoring."]
        # Fill from remaining areas in list order when fixed list runs out after filtering.
        if len(selected_ids) < self._target_size(profile):
            for aid in allowed_ids:
                if aid not in selected_ids:
                    selected_ids.append(aid)
                if len(selected_ids) >= self._target_size(profile):
                    break
            if len(selected_ids) < len([aid for aid in ordered_ids if aid in allowed_set]) or len(ordered_ids) > 0:
                # Note when fill was needed (including when filtered items removed candidates).
                if any(aid not in allowed_set for aid in ordered_ids) or len([aid for aid in ordered_ids if aid in allowed_set]) < self._target_size(profile):
                    assumptions.append(
                        f"Baseline {label} filled remaining slots from allowed areas in repository order after constraint filtering."
                    )

        target = self._target_size(profile)
        selected_ids = selected_ids[:target]

        items: List[ShortlistItem] = []
        score = 1.0
        for rank, area_id in enumerate(selected_ids, start=1):
            dest = self.repository.get(area_id)
            if dest is None or dest.area_id not in allowed_set:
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
            assumptions=assumptions,
            removed=removed,
            overall_confidence=0.2,
            data_source=self.repository.data_source_name(),
        )


class RuleTableBaseline(_ConstraintAwareBaseline):
    """Fixed rule-table baseline: (trip_type, vibe) -> area list."""

    name = "rule_table"

    def map_to_destinations(self, profile: PPEProfile) -> DestinationShortlist:
        """Return a fixed shortlist based on trip type and vibe."""
        area_ids = RULE_TABLE.get((profile.trip_type, profile.vibe), POPULARITY_LIST[:])
        return self._build_shortlist(profile, area_ids, label="rule_table_baseline")


class PopularityBaseline(_ConstraintAwareBaseline):
    """Popularity baseline: same most-visited areas regardless of input."""

    name = "popularity"

    def map_to_destinations(self, profile: PPEProfile) -> DestinationShortlist:
        """Return a fixed popularity shortlist."""
        return self._build_shortlist(profile, POPULARITY_LIST[:], label="popularity_baseline")


class RandomBaseline(_ConstraintAwareBaseline):
    """Random valid-areas baseline with fixed seed (deterministic)."""

    name = "random"

    def __init__(
        self,
        repository: ProfileRepository | None = None,
        config: Dict | None = None,
        seed: int = 42,
    ) -> None:
        super().__init__(repository=repository, config=config)
        self.seed = seed

    def map_to_destinations(self, profile: PPEProfile) -> DestinationShortlist:
        """Return a deterministic random shortlist from allowed areas."""
        allowed, removed, _vibe_profile = self._allowed_destinations(profile)
        ids = [d.area_id for d in allowed]
        rng = random.Random(self.seed)
        rng.shuffle(ids)
        target = self._target_size(profile)
        selected = ids[:target]

        items: List[ShortlistItem] = []
        score = 1.0
        for rank, area_id in enumerate(selected, start=1):
            dest = self.repository.get(area_id)
            if dest is None:
                continue
            items.append(
                ShortlistItem(
                    area_id=dest.area_id,
                    name=dest.name,
                    region=dest.region,
                    score=round(score, 4),
                    rank=rank,
                    reasons_for=[f"Baseline suggestion (random_baseline, seed={self.seed})"],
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
            vibe_profile=VibeProfile(weights={}, hard_avoid=[], sources={"baseline": "random_baseline", "seed": str(self.seed)}),
            assumptions=[f"Baseline output (random_baseline, seed={self.seed}); not personalized scoring."],
            removed=removed,
            overall_confidence=0.2,
            data_source=self.repository.data_source_name(),
        )


class TagOnlyBaseline(_ConstraintAwareBaseline):
    """Tag-only baseline: cosine similarity between vibe vector and area tags.

    No budget, season, stay, penalties, or MMR.
    """

    name = "tag_only"

    def map_to_destinations(self, profile: PPEProfile) -> DestinationShortlist:
        """Rank allowed areas by plain tag cosine similarity."""
        allowed, removed, vibe_profile = self._allowed_destinations(profile)
        scored: List[Tuple[float, DestinationProfile]] = []
        for dest in allowed:
            sim = cosine_similarity(vibe_profile.weights, dest.tags)
            scored.append((sim, dest))
        scored.sort(key=lambda x: x[0], reverse=True)

        target = self._target_size(profile)
        selected = scored[:target]
        items: List[ShortlistItem] = []
        for rank, (sim, dest) in enumerate(selected, start=1):
            items.append(
                ShortlistItem(
                    area_id=dest.area_id,
                    name=dest.name,
                    region=dest.region,
                    score=round(max(0.0, min(1.0, float(sim))), 4),
                    rank=rank,
                    reasons_for=[f"Baseline suggestion (tag_only_baseline)"],
                    reasons_against=[],
                    breakdown=_make_breakdown(sim),
                    evidence_score=dest.evidence_score,
                    role="primary",
                )
            )

        return DestinationShortlist(
            items=items,
            reserve=[],
            vibe_profile=VibeProfile(weights=vibe_profile.weights, hard_avoid=vibe_profile.hard_avoid, sources={"baseline": "tag_only_baseline"}),
            assumptions=["Baseline output (tag_only_baseline); not personalized scoring (no budget/season/stay/penalties/MMR)."],
            removed=removed,
            overall_confidence=0.2,
            data_source=self.repository.data_source_name(),
        )
