"""Diversity-aware shortlist builder.

Builds a primary shortlist and reserve list from scored destination candidates.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from .models import DestinationProfile, PPEProfile, ScoreBreakdown, ShortlistItem, VibeProfile
from .utils import cosine_similarity, load_config, target_shortlist_size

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
        self.similarity_region_weight = float(thresholds.get("similarity_region_weight", 0.3))
        self.similarity_tag_weight = float(thresholds.get("similarity_tag_weight", 0.7))
        shortlist_cfg = self.config.get("shortlist_size", {})
        self.short_trip_days = int(shortlist_cfg.get("short_trip_days", 3))
        self.short_trip_size = int(shortlist_cfg.get("short_trip_size", 3))
        self.medium_trip_size = int(shortlist_cfg.get("medium_trip_size", 5))
        self.long_trip_days = int(shortlist_cfg.get("long_trip_days", 7))
        self.long_trip_size = int(shortlist_cfg.get("long_trip_size", 7))
        self.reserve_size = int(shortlist_cfg.get("reserve_size", 3))
        calibration_cfg = self.config.get("shortlist_calibration", {}) or {}
        self.calibration_enabled = bool(calibration_cfg.get("enabled", False))
        self.calibration_min_score = float(calibration_cfg.get("min_score", 0.0))
        self.calibration_method = str(calibration_cfg.get("method", "none"))
        self.last_notes: List[str] = []
        self.last_close_scores: bool = False
        self.last_interest_coverage: Dict[str, str] = {}
        self.last_selection_diagnostics: Dict[str, float] = {}

    def build(
        self,
        scored: List[ScoredCandidate],
        profile: PPEProfile,
        vibe_profile: VibeProfile,
    ) -> Tuple[List[ShortlistItem], List[ShortlistItem], Dict[str, str]]:
        """Build primary and reserve shortlists.

        Returns:
            Tuple of (primary_items, reserve_items, member_coverage).
        """
        self.last_notes = []
        self.last_close_scores = False
        self.last_interest_coverage = {}
        self.last_selection_diagnostics = {}
        member_coverage: Dict[str, str] = {}

        if not scored:
            return [], [], {}

        scored, calibration_diagnostics, calibration_notes = self._apply_calibration(scored)
        self.last_selection_diagnostics = calibration_diagnostics
        self.last_notes.extend(calibration_notes)
        if not scored:
            return [], [], member_coverage

        target = self.target_size(profile)
        ranked = sorted(scored, key=lambda c: c.breakdown.total, reverse=True)

        # Determine close-score situation.
        self.last_close_scores = self._has_close_scores(ranked, target)
        if self.last_close_scores:
            self.last_notes.append(
                "Top candidate scores were very close; shortlist kept diverse candidates within the size limit."
            )

        # Min-max normalise relevance across all scored candidates once, before MMR.
        norm_relevance = self._normalised_relevance_map(scored)

        # Must-include handling (only among available scored candidates).
        must_include = [a for a in (profile.must_include_areas or []) if a]
        must_set = set(must_include)
        must_items: List[ScoredCandidate] = []
        remaining: List[ScoredCandidate] = []
        for cand in ranked:
            if cand.destination.area_id in must_set:
                must_items.append(cand)
            else:
                remaining.append(cand)

        selected: List[ScoredCandidate] = []
        selection_reasons: Dict[str, str] = {}

        # Add must-include first (they are always included).
        for cand in must_items:
            selected.append(cand)
            selection_reasons[cand.destination.area_id] = "must include"

        # First non-must pick must always be the highest-scoring non-must-include candidate.
        if len(selected) < target and remaining:
            first = remaining.pop(0)  # ranked already sorted desc
            selected.append(first)
            selection_reasons[first.destination.area_id] = "top score"

        # Fill remaining slots using MMR.
        while len(selected) < target and remaining:
            best_idx = self._select_next_mmr(remaining, selected, norm_relevance)
            chosen = remaining.pop(best_idx)
            selected.append(chosen)
            selection_reasons[chosen.destination.area_id] = "diversity pick"

        # Member interest coverage: enforce coverage without reducing covered count.
        if profile.member_top_interests:
            selected, remaining, selection_reasons, coverage, coverage_notes = self._ensure_interest_coverage(
                selected=selected,
                remaining=remaining,
                profile=profile,
                target_size=target,
                norm_relevance=norm_relevance,
                selection_reasons=selection_reasons,
            )
            member_coverage = coverage
            self.last_interest_coverage = coverage
            self.last_notes.extend(coverage_notes)

        # Build primary items. Keep displayed score as original total.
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
                    selection_reason=selection_reasons.get(cand.destination.area_id),
                )
            )

        # Log when displayed scores are not descending (selection order may differ).
        totals = [item.score for item in primary]
        if any(totals[i] < totals[i + 1] for i in range(len(totals) - 1)):
            LOGGER.info("Primary shortlist selection order is not strictly by score: %s", totals)

        # Reserve list: next best by score, not already selected.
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
                    selection_reason="reserve",
                )
            )

        LOGGER.info(
            "Built shortlist: primary=%s reserve=%s target_size=%s close_scores=%s",
            [i.area_id for i in primary],
            [i.area_id for i in reserve],
            target,
            self.last_close_scores,
        )
        return primary, reserve, member_coverage

    def target_size(self, profile: PPEProfile) -> int:
        """Determine primary shortlist size by trip length (public API)."""
        return target_shortlist_size(profile.duration_days, self.config)

    def _target_size(self, profile: PPEProfile) -> int:
        """Backward-compatible alias for target_size()."""
        return self.target_size(profile)

    def _apply_calibration(
        self, scored: List[ScoredCandidate]
    ) -> Tuple[List[ScoredCandidate], Dict[str, float], List[str]]:
        """Apply optional shortlist calibration.

        When disabled (default), returns candidates unchanged and no diagnostics.
        When enabled, computes score-distribution diagnostics and optionally filters
        by ``min_score``.
        """
        if not self.calibration_enabled:
            return scored, {}, []

        values = [float(c.breakdown.total) for c in scored]
        if not values:
            return scored, {}, []
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        std = variance ** 0.5
        diagnostics: Dict[str, float] = {
            "candidate_count": float(len(values)),
            "score_min": round(min(values), 6),
            "score_max": round(max(values), 6),
            "score_mean": round(mean, 6),
            "score_std": round(std, 6),
            "score_spread": round(max(values) - min(values), 6),
            "calibration_min_score": round(self.calibration_min_score, 6),
        }
        notes: List[str] = []
        filtered = scored
        if self.calibration_min_score > 0.0:
            filtered = [c for c in scored if float(c.breakdown.total) >= self.calibration_min_score]
            diagnostics["filtered_out_below_min_score"] = float(len(scored) - len(filtered))
            if len(filtered) != len(scored):
                notes.append(
                    f"Calibrated shortlist removed {len(scored) - len(filtered)} candidate(s) below min_score={self.calibration_min_score:.3f}."
                )
            if not filtered:
                # Safety: do not return empty due to aggressive threshold; keep original.
                notes.append("Calibration min_score removed all candidates; keeping unfiltered candidates.")
                filtered = scored
                diagnostics["min_score_fallback_used"] = 1.0
        diagnostics["kept_count"] = float(len(filtered))
        return filtered, diagnostics, notes

    def _normalised_relevance_map(self, scored: List[ScoredCandidate]) -> Dict[str, float]:
        """Min-max normalise relevance across all scored candidates once.

        If all scores are equal, treat relevance as 1.0 for all.
        """
        if not scored:
            return {}
        values = [float(c.breakdown.total) for c in scored]
        lo = min(values)
        hi = max(values)
        if hi <= lo:
            return {c.destination.area_id: 1.0 for c in scored}
        return {
            c.destination.area_id: (float(c.breakdown.total) - lo) / (hi - lo)
            for c in scored
        }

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
        self,
        remaining: List[ScoredCandidate],
        selected: List[ScoredCandidate],
        norm_relevance: Dict[str, float],
    ) -> int:
        """Select next candidate index using MMR with normalised relevance."""
        best_idx = 0
        best_score = float("-inf")
        for idx, cand in enumerate(remaining):
            relevance = float(norm_relevance.get(cand.destination.area_id, cand.breakdown.total))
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
        return self.similarity_region_weight * region_sim + self.similarity_tag_weight * tag_sim

    def _ensure_interest_coverage(
        self,
        selected: List[ScoredCandidate],
        remaining: List[ScoredCandidate],
        profile: PPEProfile,
        target_size: int,
        norm_relevance: Dict[str, float],
        selection_reasons: Dict[str, str],
    ) -> Tuple[List[ScoredCandidate], List[ScoredCandidate], Dict[str, str], Dict[str, str], List[str]]:
        """Ensure member top-interest coverage without reducing covered count.

        Coverage: a member is covered when at least one selected area has tag
        strength >= 0.5 for that member's top interest.
        """
        notes: List[str] = []
        coverage: Dict[str, str] = {}
        must_set = set(profile.must_include_areas or [])

        def covered_count(sel: List[ScoredCandidate]) -> int:
            count = 0
            for member, interests in (profile.member_top_interests or {}).items():
                if not interests:
                    continue
                if self._interest_covered(interests[0], sel):
                    count += 1
            return count

        # Initial coverage state (for reporting only; we compute per member below).
        for member, interests in (profile.member_top_interests or {}).items():
            if not interests:
                continue
            top_interest = interests[0]
            coverage[member] = f"{top_interest}:{'covered' if self._interest_covered(top_interest, selected) else 'not_covered'}"

        for member, interests in (profile.member_top_interests or {}).items():
            if not interests:
                continue
            top_interest = interests[0]
            if self._interest_covered(top_interest, selected):
                coverage[member] = f"{top_interest}:covered"
                continue

            # Find replacement candidates that cover this member's top interest.
            best_swap = None  # (removable_idx, remaining_idx, new_covered_count)
            current_count = covered_count(selected)

            for rem_idx, cand in enumerate(remaining):
                if not self._destination_covers_interest(cand.destination, top_interest):
                    continue
                # Try replacing the lowest-scoring removable selected area.
                removable_indices = [
                    i for i, s in enumerate(selected)
                    if s.destination.area_id not in must_set
                ]
                if not removable_indices:
                    continue
                # Prefer replacing lowest-scoring removable area.
                removable_indices_sorted = sorted(removable_indices, key=lambda i: selected[i].breakdown.total)
                for worst_idx in removable_indices_sorted:
                    new_selected = list(selected)
                    replaced = new_selected[worst_idx]
                    new_selected[worst_idx] = cand
                    new_count = covered_count(new_selected)
                    if new_count > current_count:
                        # Accept this swap (first that strictly improves; candidate order follows remaining/ranked)
                        best_swap = (worst_idx, rem_idx, new_count, replaced)
                        break
                if best_swap is not None:
                    break

            if best_swap is not None:
                worst_idx, rem_idx, _new_count, replaced = best_swap
                replacement = remaining.pop(rem_idx)
                removed_item = selected[worst_idx]
                selected[worst_idx] = replacement
                remaining.append(removed_item)
                # update selection reason
                selection_reasons.pop(removed_item.destination.area_id, None)
                selection_reasons[replacement.destination.area_id] = "member interest coverage"
                notes.append(
                    f"Adjusted shortlist to cover member '{member}' top interest '{top_interest}' (replaced {removed_item.destination.area_id})."
                )
                # refresh coverage map
                for m, ints in (profile.member_top_interests or {}).items():
                    if not ints:
                        continue
                    ti = ints[0]
                    coverage[m] = f"{ti}:{'covered' if self._interest_covered(ti, selected) else 'not_covered'}"
            else:
                coverage[member] = f"{top_interest}:not_covered"
                notes.append(
                    f"No coverage-improving swap found for member '{member}' top interest '{top_interest}'; left shortlist unchanged."
                )

        # Final coverage notes/field.
        not_covered = [m for m, v in coverage.items() if v.endswith(':not_covered')]
        if not_covered:
            notes.append(f"Members not covered: {not_covered}")
        if coverage:
            notes.append(f"Interest coverage: {coverage}")
        return selected, remaining, selection_reasons, coverage, notes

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
