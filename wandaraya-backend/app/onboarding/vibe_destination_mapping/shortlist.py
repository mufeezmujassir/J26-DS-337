"""Diversity-aware shortlist builder.

Builds a primary shortlist and reserve list from scored destination candidates.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from .models import DestinationProfile, PPEProfile, ScoreBreakdown, ShortlistItem, VibeProfile
from .utils import cosine_similarity, load_config

LOGGER = logging.getLogger(__name__)


@dataclass
class ScoredCandidate:
    """A destination candidate with its computed score breakdown."""

    destination: DestinationProfile
    breakdown: ScoreBreakdown


class ShortlistBuilder:
    """Build primary and reserve shortlists with diversity constraints."""

    def __init__(self, config: Dict[str, Any] | None = None) -> None:
        """Create a shortlist builder.

        Args:
            config: Optional loaded configuration.
        """
        self.config = config or load_config()
        thresholds = self.config.get("thresholds", {})
        self.diversity_lambda = float(thresholds.get("diversity_lambda", 0.7))
        self.close_score_margin = float(thresholds.get("close_score_margin", 0.05))
        shortlist_cfg = self.config.get("shortlist_size", {})
        self.short_trip_days = int(shortlist_cfg.get("short_trip_days", 3))
        self.short_trip_size = int(shortlist_cfg.get("short_trip_size", 3))
        self.medium_trip_size = int(shortlist_cfg.get("medium_trip_size", 5))
        self.long_trip_days = int(shortlist_cfg.get("long_trip_days", 7))
        self.long_trip_size = int(shortlist_cfg.get("long_trip_size", 7))
        self.reserve_size = int(shortlist_cfg.get("reserve_size", 3))
        self.last_notes: List[str] = []
        self.last_close_scores: bool = False
        self.last_interest_coverage: Dict[str, str] = {}

    def build(
        self,
        scored: List[ScoredCandidate],
        profile: PPEProfile,
        vibe_profile: VibeProfile,
    ) -> Tuple[List[ShortlistItem], List[ShortlistItem]]:
        """Build primary and reserve shortlists.
        """
        self.last_notes = []
        self.last_close_scores = False
        self.last_interest_coverage = {}

        if not scored:
            return [], []

        target_size = self._target_size(profile)
        ranked = sorted(scored, key=lambda c: c.breakdown.total, reverse=True)

        # Determine close-score situation.
        self.last_close_scores = self._has_close_scores(ranked, target_size)
        if self.last_close_scores:
            self.last_notes.append(
                "Top candidate scores were very close; shortlist kept diverse candidates within the size limit."
            )

        # Must-include handling (only among available scored candidates).
        must_include = [a for a in profile.must_include_areas if a]
        must_items: List[ScoredCandidate] = []
        remaining: List[ScoredCandidate] = []
        must_set = set(must_include)
        for cand in ranked:
            if cand.destination.area_id in must_set:
                must_items.append(cand)
            else:
                remaining.append(cand)

        missing_must = [a for a in must_include if a not in {c.destination.area_id for c in must_items}]
        for area_id in missing_must:
            self.last_notes.append(
                f"Must-include area '{area_id}' was not available in scored candidates (may have been filtered)."
            )

        selected: List[ScoredCandidate] = []
        # Add must-include first (they are always included).
        for cand in must_items:
            selected.append(cand)

        # Fill remaining slots using MMR.
        while len(selected) < target_size and remaining:
            best_idx = self._select_next_mmr(remaining, selected)
            selected.append(remaining.pop(best_idx))

        # Interest coverage: ensure each member's top interest is covered when possible.
        if profile.member_top_interests:
            selected, remaining, coverage_notes = self._ensure_interest_coverage(
                selected, remaining, ranked, profile, target_size
            )
            self.last_notes.extend(coverage_notes)

        # Build primary items.
        primary: List[ShortlistItem] = []
        for rank, cand in enumerate(selected, start=1):
            primary.append(
                ShortlistItem(
                    area_id=cand.destination.area_id,
                    name=cand.destination.name,
                    region=cand.destination.region,
                    score=round(clamp01(cand.breakdown.total), 6),
                    rank=rank,
                    reasons_for=[],
                    reasons_against=[],
                    breakdown=cand.breakdown,
                    evidence_score=cand.destination.evidence_score,
                    role="primary",
                )
            )

        # Reserve list: next best by score, not already selected, never hard-filtered (scored only).
        selected_ids = {c.destination.area_id for c in selected}
        reserve_candidates = [c for c in ranked if c.destination.area_id not in selected_ids]
        reserve: List[ShortlistItem] = []
        for idx, cand in enumerate(reserve_candidates[: self.reserve_size], start=1):
            reserve.append(
                ShortlistItem(
                    area_id=cand.destination.area_id,
                    name=cand.destination.name,
                    region=cand.destination.region,
                    score=round(clamp01(cand.breakdown.total), 6),
                    rank=idx,
                    reasons_for=[],
                    reasons_against=[],
                    breakdown=cand.breakdown,
                    evidence_score=cand.destination.evidence_score,
                    role="reserve",
                )
            )

        LOGGER.info(
            "Built shortlist: primary=%s reserve=%s target_size=%s close_scores=%s",
            [i.area_id for i in primary],
            [i.area_id for i in reserve],
            target_size,
            self.last_close_scores,
        )
        return primary, reserve

    def _target_size(self, profile: PPEProfile) -> int:
        """Determine primary shortlist size by trip length."""
        days = profile.duration_days
        if days is None:
            return self.medium_trip_size
        if days <= self.short_trip_days:
            return self.short_trip_size
        if days > self.long_trip_days:
            return self.long_trip_size
        return self.medium_trip_size

    def _has_close_scores(self, ranked: List[ScoredCandidate], target_size: int) -> bool:
        """Return True when top candidates are very close in score."""
        if len(ranked) < 2:
            return False
        top = ranked[: max(target_size, 2)]
        if len(top) < 2:
            return False
        spread = top[0].breakdown.total - top[-1].breakdown.total
        return spread <= self.close_score_margin

    def _select_next_mmr(
        self, remaining: List[ScoredCandidate], selected: List[ScoredCandidate]
    ) -> int:
        """Select next candidate index using MMR."""
        best_idx = 0
        best_score = float("-inf")
        for idx, cand in enumerate(remaining):
            relevance = cand.breakdown.total
            redundancy = 0.0
            if selected:
                redundancy = max(self._similarity(cand.destination, s.destination) for s in selected)
            mmr = self.diversity_lambda * relevance - (1.0 - self.diversity_lambda) * redundancy
            if mmr > best_score:
                best_score = mmr
                best_idx = idx
        return best_idx

    def _similarity(self, a: DestinationProfile, b: DestinationProfile) -> float:
        """Compute similarity combining region and tag similarity."""
        region_sim = 1.0 if a.region == b.region else 0.0
        tag_sim = cosine_similarity(a.tags, b.tags)
        # Combine region and tag similarity.
        return 0.5 * region_sim + 0.5 * tag_sim

    def _ensure_interest_coverage(
        self,
        selected: List[ScoredCandidate],
        remaining: List[ScoredCandidate],
        ranked: List[ScoredCandidate],
        profile: PPEProfile,
        target_size: int,
    ) -> Tuple[List[ScoredCandidate], List[ScoredCandidate], List[str]]:
        """Ensure each member's top interest is covered when possible."""
        notes: List[str] = []
        coverage: Dict[str, str] = {}

        for member, interests in (profile.member_top_interests or {}).items():
            if not interests:
                continue
            top_interest = interests[0]
            covered = self._interest_covered(top_interest, selected)
            if covered:
                coverage[member] = f"{top_interest}:covered"
                continue

            # Find best candidate in remaining or ranked that covers this interest.
            replacement = None
            replacement_idx = None
            for idx, cand in enumerate(remaining):
                if self._destination_covers_interest(cand.destination, top_interest):
                    replacement = cand
                    replacement_idx = idx
                    break

            if replacement is not None and replacement_idx is not None:
                if len(selected) >= target_size:
                    # Replace the lowest-scoring selected item that is not must-include and not needed.
                    must_set = set(profile.must_include_areas or [])
                    replaceable = [
                        i for i, c in enumerate(selected)
                        if c.destination.area_id not in must_set
                    ]
                    if replaceable:
                        # remove lowest score among replaceable
                        worst = min(replaceable, key=lambda i: selected[i].breakdown.total)
                        removed = selected.pop(worst)
                        remaining.append(removed)
                        selected.append(remaining.pop(replacement_idx))
                        notes.append(
                            f"Adjusted shortlist to cover member '{member}' top interest '{top_interest}'."
                        )
                        coverage[member] = f"{top_interest}:covered"
                    else:
                        notes.append(
                            f"Could not adjust shortlist for member '{member}' top interest '{top_interest}' (no replaceable slot)."
                        )
                        coverage[member] = f"{top_interest}:not_covered"
                else:
                    selected.append(remaining.pop(replacement_idx))
                    notes.append(f"Added area to cover member '{member}' top interest '{top_interest}'.")
                    coverage[member] = f"{top_interest}:covered"
            else:
                notes.append(
                    f"No available area covers member '{member}' top interest '{top_interest}'."
                )
                coverage[member] = f"{top_interest}:not_covered"

        self.last_interest_coverage = coverage
        if coverage:
            notes.append(f"Interest coverage: {coverage}")
        return selected, remaining, notes

    @staticmethod
    def _destination_covers_interest(destination: DestinationProfile, interest: str) -> bool:
        """Check whether a destination reasonably covers an interest tag."""
        return float(destination.tags.get(interest, 0.0)) >= 0.5

    @staticmethod
    def _interest_covered(interest: str, selected: List[ScoredCandidate]) -> bool:
        """Check if any selected candidate covers the interest."""
        return any(float(c.destination.tags.get(interest, 0.0)) >= 0.5 for c in selected)


def clamp01(value: float) -> float:
    """Clamp score to 0..1."""
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value
