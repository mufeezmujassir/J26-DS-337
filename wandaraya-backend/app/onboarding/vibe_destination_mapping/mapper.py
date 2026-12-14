"""Main mapper for the Vibe-to-Destination Mapping module.

This module maps a PPEProfile to a diverse shortlist of destination AREAS.
It is a fast first filter and suggestion; Component 1 ranks attractions inside
selected areas.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from .confidence import ConfidenceEstimator
from .explainer import ShortlistExplainer
from .filters import DestinationFilter
from .models import DestinationShortlist, PPEProfile, ShortlistItem, VibeProfile
from .ppe_adapter import PPEAdapter, PPEValidationError
from .repository import ProfileRepository, get_repository
from .scorer import DestinationScorer
from .shortlist import ScoredCandidate, ShortlistBuilder
from .utils import config_hash, configure_logging, load_config
from .vibe_profile import VibeProfileBuilder

LOGGER = logging.getLogger(__name__)


class VibeToDestinationMapper:
    """Map a PPEProfile to destination area shortlist suggestions."""

    def __init__(
        self,
        config_path: str = "config.yaml",
        repository: ProfileRepository | None = None,
    ) -> None:
        """Create a mapper."""
        self.config = load_config(config_path)
        configure_logging(self.config)
        self.config_path = config_path
        self.repository = repository or get_repository(self.config)
        self.adapter = PPEAdapter(self.config)
        self.vibe_builder = VibeProfileBuilder(self.config)
        self.filter = DestinationFilter(self.config)
        self.scorer = DestinationScorer(self.config, destination_filter=self.filter)
        self.shortlist_builder = ShortlistBuilder(self.config)
        self.explainer = ShortlistExplainer()
        self.confidence_estimator = ConfidenceEstimator(self.config)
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
        notes: List[str] = []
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
                    notes=notes,
                    removed=[],
                    data_source=data_source,
                    overall_confidence=0.0,
                    confidence_breakdown={},
                    confidence_explanation="",
                )

            # 4. Apply hard filters (record removed areas).
            LOGGER.info("Step 4/9: applying hard filters")
            kept, removed = self.filter.apply_hard_filters(normalised_profile, vibe_profile, destinations)

            # Must-include handling (rules C1-C5).
            kept, removed, scored_restored, must_notes, must_warning_by_area = self._apply_must_include_rules(
                normalised_profile, destinations, kept, removed
            )
            notes.extend(must_notes)

            # 5. Score each remaining destination.
            LOGGER.info("Step 5/9: scoring destinations")
            semantic_candidates = list(kept)
            seen_semantic = {d.area_id for d in kept}
            for cand in scored_restored:
                if cand.destination.area_id not in seen_semantic:
                    semantic_candidates.append(cand.destination)
                    seen_semantic.add(cand.destination.area_id)
            semantic_scores, semantic_used, semantic_notes = self._semantic_scores_for_candidates(
                normalised_profile, semantic_candidates
            )
            notes.extend(semantic_notes)
            scored = self._score_destinations(normalised_profile, vibe_profile, kept, assumptions, semantic_scores)
            # Ensure restored must-include candidates carry semantic score when available.
            if semantic_scores:
                rescored_restored: List[ScoredCandidate] = []
                for cand in scored_restored:
                    sem = semantic_scores.get(cand.destination.area_id)
                    if sem is None:
                        rescored_restored.append(cand)
                        continue
                    breakdown, _score_assumptions = self.scorer.score_with_assumptions(
                        normalised_profile,
                        vibe_profile,
                        cand.destination,
                        semantic_match=sem,
                    )
                    rescored_restored.append(ScoredCandidate(destination=cand.destination, breakdown=breakdown))
                scored_restored = rescored_restored
            scored = self._merge_scored(scored, scored_restored)

            # Relax least important filters if empty (distance first, then season).
            if not scored:
                LOGGER.warning("No candidates after hard filtering; attempting relaxed fallback")
                scored, removed, relax_assumption = self._relax_and_score(
                    normalised_profile, vibe_profile, destinations, assumptions
                )
                if relax_assumption:
                    assumptions.append(relax_assumption)
                semantic_used = semantic_used or any(c.breakdown.semantic_match is not None for c in scored)

            # 6. Build the diverse shortlist and the reserve list.
            LOGGER.info("Step 6/9: building shortlist")
            primary, reserve, member_coverage = self.shortlist_builder.build(
                scored, normalised_profile, vibe_profile
            )
            notes.extend(self.shortlist_builder.last_notes)

            # 7. Generate reasons.
            LOGGER.info("Step 7/9: generating reasons")
            primary = self._attach_reasons(primary, vibe_profile, must_warning_by_area)
            reserve = self._attach_reasons(reserve, vibe_profile, must_warning_by_area={})

            # 8. Compute confidence.
            LOGGER.info("Step 8/9: computing confidence")
            overall_confidence, confidence_explanation, confidence_breakdown = self.confidence_estimator.estimate(
                profile=normalised_profile,
                items=primary,
                assumptions=assumptions,
                close_scores=self.shortlist_builder.last_close_scores,
            )

            # 9. Return shortlist.
            LOGGER.info("Step 9/9: returning shortlist with %s primary and %s reserve areas", len(primary), len(reserve))
            return DestinationShortlist(
                contract_version="v1",
                config_hash=config_hash(self.config),
                data_version=None,
                scoring_mode="hybrid" if semantic_used else "tags_only",
                selection_diagnostics={},
                counterfactuals=[],
                items=primary,
                reserve=reserve,
                vibe_profile=vibe_profile,
                assumptions=assumptions,
                notes=notes,
                removed=removed,
                overall_confidence=overall_confidence,
                confidence_breakdown=confidence_breakdown,
                confidence_explanation=confidence_explanation,
                data_source=data_source,
                member_coverage=member_coverage,
            )

        except PPEValidationError:
            # Invalid input must propagate as a typed validation error.
            raise
        except Exception as exc:
            LOGGER.exception("Mapper failed internally: %s", exc)
            fallback_vibe = VibeProfile(weights={}, hard_avoid=[], sources={})
            return self._empty_shortlist(
                vibe_profile=fallback_vibe,
                assumptions=["Mapper failed internally; returned empty shortlist."],
                notes=[],
                removed=[],
                data_source=self.get_data_source(),
                overall_confidence=0.0,
                confidence_breakdown={},
                confidence_explanation="",
            )

    def _apply_must_include_rules(
        self,
        profile: PPEProfile,
        all_destinations: List[Any],
        kept: List[Any],
        removed: List[Dict[str, str]],
    ) -> Tuple[List[Any], List[Dict[str, str]], List[ScoredCandidate], List[str], Dict[str, str]]:
        """Apply must-include rules (C1-C5).

        Returns:
            (kept, removed, restored_scored_candidates, notes, warning_by_area_id)
        """
        notes: List[str] = []
        warning_by_area: Dict[str, str] = {}
        restored_scored: List[ScoredCandidate] = []

        must_include = [a for a in (profile.must_include_areas or []) if a]
        if not must_include:
            return kept, removed, restored_scored, notes, warning_by_area

        dest_by_id = {d.area_id: d for d in all_destinations}
        kept_ids = {d.area_id for d in kept}
        removed_by_id = {r["area_id"]: r["reason"] for r in removed}
        exclude_set = set(profile.exclude_areas or [])

        # C1: exclude_areas always wins.
        conflicting = [a for a in must_include if a in exclude_set]
        for area_id in conflicting:
            notes.append(
                f"Must-include area '{area_id}' conflicts with exclude_areas; exclusion wins (area not included)."
            )

        for area_id in must_include:
            if area_id in exclude_set:
                continue

            # C3: unknown id
            if area_id not in dest_by_id:
                notes.append(f"Must-include area '{area_id}' not found in destination profiles.")
                continue

            # C2: removed by other hard filter -> restore into scored candidates
            if area_id in removed_by_id:
                original_reason = removed_by_id[area_id]
                warning = f"User asked for this area, but: {original_reason}"
                warning_by_area[area_id] = warning
                notes.append(
                    f"Must-include area '{area_id}' was hard-filtered ({original_reason}); restored as primary candidate with warning."
                )

                # Restore: remove from removed list and score it.
                removed = [r for r in removed if r["area_id"] != area_id]
                if area_id not in kept_ids:
                    dest = dest_by_id[area_id]
                    breakdown, _score_assumptions = self.scorer.score_with_assumptions(
                        profile, self.vibe_builder.build(profile), dest
                    )
                    restored_scored.append(ScoredCandidate(destination=dest, breakdown=breakdown))
                    kept_ids.add(area_id)
                continue

            # Already kept: nothing special.

        return kept, removed, restored_scored, notes, warning_by_area

    @staticmethod
    def _merge_scored(
        scored: List[ScoredCandidate], restored: List[ScoredCandidate]
    ) -> List[ScoredCandidate]:
        """Merge restored must-include candidates without duplicates."""
        if not restored:
            return scored
        seen = {c.destination.area_id for c in scored}
        merged = list(scored)
        for cand in restored:
            if cand.destination.area_id not in seen:
                merged.append(cand)
                seen.add(cand.destination.area_id)
        return merged

    def _semantic_scores_for_candidates(
        self,
        profile: PPEProfile,
        destinations: List[Any],
    ) -> Tuple[Dict[str, float], bool, List[str]]:
        """Compute semantic_match scores for destinations when enabled.

        Returns:
            (scores_by_area_id, semantic_used, notes)
        """
        semantic_cfg = (self.config.get("semantic") or {})
        if not bool(semantic_cfg.get("enabled", False)):
            return {}, False, []

        notes: List[str] = []
        phrases = [str(p).strip() for p in (profile.vibe_phrases or []) if str(p).strip()]
        if not phrases:
            notes.append("Semantic scoring enabled but no vibe_phrases provided; semantic_match not used.")
            return {}, False, notes

        try:
            from .embeddings import (
                AreaEmbeddingStore,
                FakeEmbeddingProvider,
                SentenceTransformerProvider,
                compute_semantic_scores,
            )

            provider_name = str(semantic_cfg.get("provider", "sentence_transformer"))
            if provider_name == "fake":
                provider = FakeEmbeddingProvider()
            else:
                provider = SentenceTransformerProvider(
                    model_name=str(semantic_cfg.get("model_name", "intfloat/multilingual-e5-small")),
                    query_prefix=str(semantic_cfg.get("query_prefix", "query: ")),
                    passage_prefix=str(semantic_cfg.get("passage_prefix", "passage: ")),
                    cache_dir=semantic_cfg.get("embedding_cache_dir", "data/embedding_cache"),
                )

            store = AreaEmbeddingStore(
                embeddings_path=semantic_cfg.get("embeddings_path", "data/area_embeddings.npz"),
                meta_path=semantic_cfg.get("embedding_meta_path", "data/embedding_meta.json"),
            )

            # Collect area vectors; only score areas present in store.
            area_ids: List[str] = []
            vectors: List[Any] = []
            missing: List[str] = []
            for destination in destinations:
                vector = store.get(destination.area_id)
                if vector is None:
                    missing.append(destination.area_id)
                    continue
                area_ids.append(destination.area_id)
                vectors.append(vector)

            if not area_ids:
                notes.append("Semantic scoring enabled but no area embeddings were available; semantic_match not used.")
                return {}, False, notes
            if missing:
                notes.append(
                    f"Semantic embeddings missing for {len(missing)} area(s); those areas use no semantic_match."
                )

            # If store model differs from provider, warn but continue (fake/store or compatible dims).
            if store.model and provider.name and store.model != provider.name:
                notes.append(
                    f"Semantic store model '{store.model}' differs from provider '{provider.name}'; scores may be unreliable."
                )

            import numpy as np

            query_vectors = provider.embed(phrases, kind="query")
            area_matrix = np.stack([np.asarray(v, dtype=np.float32) for v in vectors])
            scores = compute_semantic_scores(
                query_vectors=query_vectors,
                area_ids=area_ids,
                area_matrix=area_matrix,
                aggregation=str(semantic_cfg.get("phrase_aggregation", "mean")),
                normalisation=str(semantic_cfg.get("normalisation", "minmax")),
            )
            return scores, True, notes
        except Exception as exc:
            LOGGER.warning("Semantic scoring unavailable; falling back to tags-only: %s", exc)
            notes.append(f"Semantic scoring unavailable ({exc}); fell back to tags-only scoring.")
            return {}, False, notes

    def _score_destinations(
        self,
        profile: PPEProfile,
        vibe_profile: VibeProfile,
        destinations: List[Any],
        assumptions: List[str],
        semantic_scores: Optional[Dict[str, float]] = None,
    ) -> List[ScoredCandidate]:
        """Score destinations and collect assumptions."""
        scored: List[ScoredCandidate] = []
        seen_assumptions = set(assumptions)
        semantic_scores = semantic_scores or {}
        for destination in destinations:
            semantic_match = semantic_scores.get(destination.area_id)
            breakdown, score_assumptions = self.scorer.score_with_assumptions(
                profile,
                vibe_profile,
                destination,
                semantic_match=semantic_match,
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
        assumptions: List[str],
    ) -> Tuple[List[ScoredCandidate], List[Dict[str, str]], Optional[str]]:
        """Relax least important hard filters when no candidates remain.
        """
        relax_attempts: List[set[str]] = [
            {"short_trip_distance"},
            {"short_trip_distance", "season"},
        ]

        last_removed: List[Dict[str, str]] = []
        for relax_set in relax_attempts:
            kept, removed = self.filter.apply_hard_filters(
                profile, vibe_profile, destinations, relax=relax_set
            )
            last_removed = removed
            if kept:
                semantic_scores, _semantic_used, semantic_notes = self._semantic_scores_for_candidates(profile, kept)
                for note in semantic_notes:
                    if note not in assumptions:
                        # notes are not assumptions; but keep mapper simple - ignore here
                        pass
                scored = self._score_destinations(profile, vibe_profile, kept, assumptions, semantic_scores)
                if scored:
                    relaxed_names = ", ".join(sorted(relax_set))
                    msg = (
                        f"Relaxed filters: {relaxed_names} because no area matched all constraints."
                    )
                    return scored, removed, msg

        # Still empty after allowed relaxations.
        return [], last_removed, "No candidates available even after relaxing softest filters (season, short_trip_distance)."

    def _attach_reasons(
        self,
        items: List[ShortlistItem],
        vibe_profile: VibeProfile,
        must_warning_by_area: Dict[str, str] | None = None,
    ) -> List[ShortlistItem]:
        """Attach reasons to shortlist items."""
        must_warning_by_area = must_warning_by_area or {}
        explained: List[ShortlistItem] = []
        for item in items:
            destination = self.repository.get(item.area_id)
            reasons_for = list(item.reasons_for)
            reasons_against = list(item.reasons_against)
            if destination is not None:
                reasons_for, reasons_against = self.explainer.explain(item, vibe_profile, destination)
            warning = must_warning_by_area.get(item.area_id)
            if warning:
                # Prefix as required, keep it prominent.
                if warning not in reasons_against:
                    reasons_against = [warning] + reasons_against
            explained.append(item.model_copy(update={"reasons_for": reasons_for, "reasons_against": reasons_against}))
        return explained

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
        # Departure-distance assumption is emitted by the scorer as
        # "travel distance not considered" (deduped once across areas).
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
        notes: List[str],
        removed: List[Dict[str, str]],
        data_source: str,
        overall_confidence: float,
        confidence_breakdown: Dict[str, float],
        confidence_explanation: str,
        member_coverage: Dict[str, str] | None = None,
    ) -> DestinationShortlist:
        """Build an empty but valid shortlist response."""
        return DestinationShortlist(
            contract_version="v1",
            config_hash=config_hash(self.config),
            data_version=None,
            scoring_mode="tags_only",
            selection_diagnostics={},
            counterfactuals=[],
            items=[],
            reserve=[],
            vibe_profile=vibe_profile,
            assumptions=assumptions,
            notes=notes,
            removed=removed,
            overall_confidence=overall_confidence,
            confidence_breakdown=confidence_breakdown,
            confidence_explanation=confidence_explanation,
            data_source=data_source,
            member_coverage=member_coverage or {},
        )

    def explain(self, shortlist: DestinationShortlist) -> str:
        """Return a human-readable explanation of a shortlist."""
        lines: List[str] = []
        lines.append("Vibe-to-Destination shortlist (destination areas, not individual attractions):")
        lines.append(f"Data source: {shortlist.data_source} | Overall confidence: {shortlist.overall_confidence:.2f}")
        if shortlist.confidence_explanation:
            lines.append(f"Confidence: {shortlist.confidence_explanation}")
        if shortlist.assumptions:
            lines.append("Assumptions:")
            for assumption in shortlist.assumptions[:8]:
                lines.append(f"- {assumption}")
        if shortlist.notes:
            lines.append("Notes:")
            for note in shortlist.notes[:8]:
                lines.append(f"- {note}")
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
