"""Main mapper for the Vibe-to-Destination Mapping module.

This module maps a PPEProfile to a diverse shortlist of destination AREAS.
It is a fast first filter and suggestion; Component 1 ranks attractions inside
selected areas.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from .confidence import ConfidenceEstimator
from .explainer import ShortlistExplainer
from .filters import DestinationFilter
from .models import DestinationShortlist, PPEProfile, ShortlistItem, VibeProfile
from .ppe_adapter import PPEAdapter
from .repository import ProfileRepository, get_repository
from .scorer import DestinationScorer
from .shortlist import ScoredCandidate, ShortlistBuilder
from .utils import configure_logging, load_config
from .vibe_profile import VibeProfileBuilder

LOGGER = logging.getLogger(__name__)


class VibeToDestinationMapper:
    """Map a PPEProfile to destination area shortlist suggestions."""

    def __init__(
        self,
        config_path: str = "config.yaml",
        repository: ProfileRepository | None = None,
    ) -> None:
        """Create a mapper.

        Args:
            config_path: Path to YAML config.
            repository: Optional destination profile repository. When omitted,
                a repository is selected from config.
        """
        self.config = load_config(config_path)
        configure_logging(self.config)
        self.config_path = config_path
        self.repository = repository or get_repository(self.config)
        self.adapter = PPEAdapter(self.config)
        self.vibe_builder = VibeProfileBuilder(self.config)
        self.filter = DestinationFilter(self.config)
        self.scorer = DestinationScorer(self.config)
        self.shortlist_builder = ShortlistBuilder(self.config)
        self.explainer = ShortlistExplainer()
        self.confidence_estimator = ConfidenceEstimator()
        LOGGER.info(
            "VibeToDestinationMapper initialized (data_source=%s)",
            self.get_data_source(),
        )

    def get_data_source(self) -> str:
        """Return the active data source name."""
        return self.repository.data_source_name()

    def map_to_destinations(self, profile: PPEProfile) -> DestinationShortlist:
        """Map a PPE profile to a destination area shortlist.

        Args:
            profile: PPE profile input.

        Returns:
            DestinationShortlist with primary and reserve area suggestions.
        """
        assumptions: List[str] = []
        try:
            # 1. Validate profile and fill defaults, recording assumptions.
            LOGGER.info("Step 1/9: validating PPE profile")
            normalised_profile, adapter_assumptions = self.adapter.adapt(profile)
            assumptions.extend(adapter_assumptions)
            assumptions.extend(self._profile_assumptions(normalised_profile))

            # 2. Build the vibe profile.
            LOGGER.info("Step 2/9: building vibe profile")
            vibe_profile = self.vibe_builder.build(normalised_profile)

            # 3. Load destinations from the repository.
            LOGGER.info("Step 3/9: loading destination profiles")
            destinations = self.repository.get_all()
            data_source = self._resolve_data_source(destinations)
            if not destinations:
                LOGGER.warning("No destination profiles available from repository")
                assumptions.append("No destination profiles were available from the repository.")
                return self._empty_shortlist(
                    vibe_profile=vibe_profile,
                    assumptions=assumptions,
                    removed=[],
                    data_source=data_source,
                    overall_confidence=0.0,
                )

            # 4. Apply hard filters (record removed areas).
            LOGGER.info("Step 4/9: applying hard filters")
            kept, removed = self.filter.apply_hard_filters(normalised_profile, vibe_profile, destinations)
            assumptions.extend(self._must_include_removed_assumptions(normalised_profile, removed))

            # 5. Score each remaining destination.
            LOGGER.info("Step 5/9: scoring destinations")
            scored = self._score_destinations(normalised_profile, vibe_profile, kept, assumptions)

            # Relax least important filter if empty.
            if not scored:
                LOGGER.warning("No candidates after hard filtering; attempting relaxed fallback")
                scored, removed, relax_assumption = self._relax_and_score(
                    normalised_profile, vibe_profile, destinations, removed
                )
                if relax_assumption:
                    assumptions.append(relax_assumption)

            # 6. Build the diverse shortlist and the reserve list.
            LOGGER.info("Step 6/9: building shortlist")
            primary, reserve = self.shortlist_builder.build(scored, normalised_profile, vibe_profile)
            assumptions.extend(self.shortlist_builder.last_notes)

            # 7. Generate reasons.
            LOGGER.info("Step 7/9: generating reasons")
            primary = self._attach_reasons(primary, vibe_profile)
            reserve = self._attach_reasons(reserve, vibe_profile)

            # 8. Compute confidence.
            LOGGER.info("Step 8/9: computing confidence")
            overall_confidence, confidence_explanation = self.confidence_estimator.estimate(
                profile=normalised_profile,
                items=primary,
                assumptions=assumptions,
                close_scores=self.shortlist_builder.last_close_scores,
            )
            assumptions.append(confidence_explanation)

            # 9. Return shortlist.
            LOGGER.info("Step 9/9: returning shortlist with %s primary and %s reserve areas", len(primary), len(reserve))
            return DestinationShortlist(
                items=primary,
                reserve=reserve,
                vibe_profile=vibe_profile,
                assumptions=assumptions,
                removed=removed,
                overall_confidence=overall_confidence,
                data_source=data_source,
            )

        except Exception as exc:
            LOGGER.exception("Failed to map destinations: %s", exc)
            fallback_vibe = VibeProfile(weights={}, hard_avoid=[], sources={})
            assumptions.append(f"Mapping failed gracefully: {exc}")
            return self._empty_shortlist(
                vibe_profile=fallback_vibe,
                assumptions=assumptions,
                removed=[],
                data_source=self.get_data_source(),
                overall_confidence=0.0,
            )

    def _score_destinations(
        self,
        profile: PPEProfile,
        vibe_profile: VibeProfile,
        destinations: List[Any],
        assumptions: List[str],
    ) -> List[ScoredCandidate]:
        """Score destinations and collect assumptions."""
        scored: List[ScoredCandidate] = []
        seen_assumptions = set(assumptions)
        for destination in destinations:
            breakdown, score_assumptions = self.scorer.score_with_assumptions(
                profile, vibe_profile, destination
            )
            for assumption in score_assumptions:
                if assumption not in seen_assumptions:
                    assumptions.append(assumption)
                    seen_assumptions.add(assumption)
            scored.append(ScoredCandidate(destination=destination, breakdown=breakdown))
        return scored

    def _relax_and_score(
        self,
        profile: PPEProfile,
        vibe_profile: VibeProfile,
        destinations: List[Any],
        original_removed: List[Dict[str, str]],
    ) -> tuple[List[ScoredCandidate], List[Dict[str, str]], Optional[str]]:
        """Relax the least important hard filter when no candidates remain.

        Relaxation order (least important first): short-trip distance, then season.
        Exclude-areas, avoid-tag, and budget hard filters are not relaxed.
        """
        # Try relaxing short-trip distance first.
        relaxed_kept: List[Any] = []
        relaxed_removed: List[Dict[str, str]] = []
        for dest in destinations:
            if dest.area_id in set(profile.exclude_areas):
                relaxed_removed.append({"area_id": dest.area_id, "reason": "Excluded by user (exclude_areas)"})
                continue
            # keep avoid-tag and budget hard filters
            hard_reasons = []
            for tag in vibe_profile.hard_avoid:
                strength = float(dest.tags.get(tag, 0.0))
                if strength > float(self.config.get("thresholds", {}).get("avoid_tag_strength", 0.5)):
                    hard_reasons.append(f"Has avoided tag '{tag}' with strength {strength:.2f}")
            # budget hard filter
            budget_reason = self.filter._budget_hard_filter_reason(profile, dest)
            if budget_reason:
                hard_reasons.append(budget_reason)
            if hard_reasons:
                relaxed_removed.append({"area_id": dest.area_id, "reason": "; ".join(hard_reasons)})
            else:
                relaxed_kept.append(dest)

        if relaxed_kept:
            assumptions: List[str] = []
            scored = self._score_destinations(profile, vibe_profile, relaxed_kept, assumptions)
            msg = (
                "No candidates remained after strict hard filters; relaxed short-trip distance "
                "and season hard filters (kept exclude/avoid/budget constraints)."
            )
            # Merge scorer assumptions into message context by returning them via caller
            # (caller already has assumptions list; we return only the relax message).
            return scored, relaxed_removed, msg

        return [], original_removed, "No candidates available even after relaxing softest filters."

    def _attach_reasons(
        self,
        items: List[ShortlistItem],
        vibe_profile: VibeProfile,
    ) -> List[ShortlistItem]:
        """Attach reasons to shortlist items."""
        explained: List[ShortlistItem] = []
        for item in items:
            destination = self.repository.get(item.area_id)
            if destination is None:
                explained.append(item)
                continue
            reasons_for, reasons_against = self.explainer.explain(item, vibe_profile, destination)
            explained.append(item.model_copy(update={"reasons_for": reasons_for, "reasons_against": reasons_against}))
        return explained

    def _must_include_removed_assumptions(
        self,
        profile: PPEProfile,
        removed: List[Dict[str, str]],
    ) -> List[str]:
        """Record assumptions for must-include areas that were hard-filtered."""
        notes: List[str] = []
        removed_by_id = {r["area_id"]: r["reason"] for r in removed}
        for area_id in profile.must_include_areas:
            if area_id in removed_by_id:
                notes.append(
                    f"Must-include area '{area_id}' was hard-filtered: {removed_by_id[area_id]}"
                )
        return notes

    def _profile_assumptions(self, profile: PPEProfile) -> List[str]:
        """Record assumptions for missing key inputs."""
        assumptions: List[str] = []
        if profile.budget_per_person_per_day is None and profile.budget_tier is None:
            assumptions.append("No budget provided; budget fit will be neutral.")
        if profile.start_date is None or profile.end_date is None:
            if not (profile.start_date and profile.duration_days):
                assumptions.append("No complete trip dates provided; season fit may be neutral.")
        if profile.duration_days is None:
            assumptions.append("No trip duration provided; stay fit will be neutral.")
        if not profile.departure_point:
            assumptions.append("No departure point provided; travel-time fit will be neutral.")
        if not profile.field_confidence:
            assumptions.append("No field confidence scores provided; using neutral confidence assumptions.")
        return assumptions

    def _resolve_data_source(self, destinations: List[Any]) -> str:
        """Resolve data source label from repository and loaded profiles."""
        names = {getattr(d, "source", None) for d in destinations}
        names.discard(None)
        if not names:
            return self.get_data_source()
        if len(names) == 1:
            return next(iter(names))
        return "mixed"

    def _empty_shortlist(
        self,
        vibe_profile: VibeProfile,
        assumptions: List[str],
        removed: List[Dict[str, str]],
        data_source: str,
        overall_confidence: float,
    ) -> DestinationShortlist:
        """Build an empty but valid shortlist response."""
        return DestinationShortlist(
            items=[],
            reserve=[],
            vibe_profile=vibe_profile,
            assumptions=assumptions,
            removed=removed,
            overall_confidence=overall_confidence,
            data_source=data_source,
        )

    def explain(self, shortlist: DestinationShortlist) -> str:
        """Return a human-readable explanation of a shortlist.

        Args:
            shortlist: Mapper output.

        Returns:
            Multi-line explanation string.
        """
        lines: List[str] = []
        lines.append("Vibe-to-Destination shortlist (destination areas, not individual attractions):")
        lines.append(f"Data source: {shortlist.data_source} | Overall confidence: {shortlist.overall_confidence:.2f}")
        if shortlist.assumptions:
            lines.append("Assumptions:")
            for assumption in shortlist.assumptions[:8]:
                lines.append(f"- {assumption}")
        lines.append("")
        lines.append("Primary areas:")
        for item in shortlist.items:
            lines.append(f"{item.rank}. {item.name} ({item.region}) score={item.score:.3f}")
            if item.reasons_for:
                lines.append(f"   Why: {'; '.join(item.reasons_for)}")
            if item.reasons_against:
                lines.append(f"   Watch-outs: {'; '.join(item.reasons_against)}")
        if shortlist.reserve:
            lines.append("")
            lines.append("Reserve areas:")
            for item in shortlist.reserve:
                lines.append(f"- {item.name} ({item.region}) score={item.score:.3f}")
        if shortlist.removed:
            lines.append("")
            lines.append(f"Filtered out: {len(shortlist.removed)} area(s)")
        return "\n".join(lines)


if __name__ == "__main__":
    sample_profiles = [
        PPEProfile(
            trip_type="honeymoon",
            vibe="relaxed",
            budget_per_person_per_day=150,
            budget_currency="USD",
            budget_tier="luxury",
            start_date="2026-01-15",
            end_date="2026-01-20",
            duration_days=6,
            group_size=2,
            departure_point="Colombo",
            field_confidence={"trip_type": 0.9, "vibe": 0.9, "budget_per_person_per_day": 0.8, "start_date": 0.9, "duration_days": 0.9},
        ),
        PPEProfile(
            trip_type="friends",
            vibe="adventurous",
            budget_per_person_per_day=40,
            budget_currency="USD",
            budget_tier="mid",
            start_date="2026-08-10",
            end_date="2026-08-16",
            duration_days=7,
            group_size=4,
            departure_point="Colombo",
            avoid_tags=["nightlife"],
            field_confidence={"trip_type": 0.8, "vibe": 0.8, "budget_per_person_per_day": 0.7},
        ),
        PPEProfile(
            trip_type="family",
            vibe="relaxed",
            budget_tier="mid",
            duration_days=3,
            group_size=4,
            has_children=True,
            has_elderly=True,
            departure_point="Colombo",
            field_confidence={"trip_type": 0.8, "vibe": 0.7, "group_size": 1.0},
        ),
    ]

    mapper = VibeToDestinationMapper()
    for idx, sample in enumerate(sample_profiles, start=1):
        print("=" * 80)
        print(f"Sample {idx}: {sample.trip_type} / {sample.vibe}")
        result = mapper.map_to_destinations(sample)
        print(mapper.explain(result))
