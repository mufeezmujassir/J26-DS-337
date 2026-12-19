"""Main mapper for the Vibe-to-Destination Mapping module.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from .confidence import ConfidenceEstimator
from .explainer import ShortlistExplainer
from .filters import DestinationFilter
from .models import Counterfactual, DestinationShortlist, PPEProfile, ShortlistItem, VibeProfile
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

    def _fallback_data_source_label(self) -> Optional[str]:
        """Return the repository's fallback label, if it is reporting one."""
        return getattr(self.repository, "fallback_data_source_label", None)

    def get_data_source(self) -> str:
        """Return the active data source name """
        fallback_label = self._fallback_data_source_label()
        if fallback_label:
            return fallback_label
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
            semantic_result = self.scorer.prepare(normalised_profile, vibe_profile, semantic_candidates)
            assumptions.extend([a for a in semantic_result.assumptions if a not in assumptions])
            notes.extend(semantic_result.notes)
            semantic_used = bool(semantic_result.active)

            scored = self._score_destinations(normalised_profile, vibe_profile, kept, assumptions)
            # Ensure restored must-include candidates are scored with prepared semantic context.
            if scored_restored:
                rescored_restored: List[ScoredCandidate] = []
                for cand in scored_restored:
                    breakdown, _score_assumptions = self.scorer.score_with_assumptions(
                        normalised_profile,
                        vibe_profile,
                        cand.destination,
                    )
                    rescored_restored.append(ScoredCandidate(destination=cand.destination, breakdown=breakdown))
                scored_restored = rescored_restored
            scored = self._merge_scored(scored, scored_restored)

            # Relax least important filters if empty (distance first, then season).
            if not scored:
                LOGGER.warning("No candidates after hard filtering; attempting relaxed fallback")
                scored, removed, relax_assumption, relax_notes = self._relax_and_score(
                    normalised_profile, vibe_profile, destinations, assumptions
                )
                if relax_assumption:
                    assumptions.append(relax_assumption)
                notes.extend(relax_notes)
                semantic_used = semantic_used or any(c.breakdown.semantic_match is not None for c in scored)

            # 6. Build the diverse shortlist and the reserve list.
            LOGGER.info("Step 6/9: building shortlist")
            primary, reserve, member_coverage = self.shortlist_builder.build(
                scored, normalised_profile, vibe_profile
            )
            notes.extend(self.shortlist_builder.last_notes)
            selection_diagnostics = dict(getattr(self.shortlist_builder, "last_selection_diagnostics", {}) or {})

            # 7. Generate reasons.
            LOGGER.info("Step 7/9: generating reasons")
            best_phrases = (
                self.scorer.last_semantic.best_phrase_by_area_id
                if self.scorer.last_semantic is not None and self.scorer.last_semantic.active
                else {}
            )
            primary = self._attach_reasons(
                primary,
                vibe_profile,
                must_warning_by_area,
                semantic_active=semantic_used,
                best_phrases=best_phrases,
            )
            reserve = self._attach_reasons(
                reserve,
                vibe_profile,
                must_warning_by_area={},
                semantic_active=semantic_used,
                best_phrases=best_phrases,
            )

            # 8. Compute confidence (and optional stability).
            LOGGER.info("Step 8/9: computing confidence")
            stability_conf = None
            if getattr(self.confidence_estimator, "stability_enabled", False):
                stability_map = self.confidence_estimator.compute_item_stability(
                    profile=normalised_profile,
                    vibe_profile=vibe_profile,
                    candidates=scored,
                    scorer=self.scorer,
                    top_k=len(primary),
                )
                if stability_map:
                    primary = [
                        item.model_copy(update={"stability": stability_map.get(item.area_id)})
                        for item in primary
                    ]
                    reserve = [
                        item.model_copy(update={"stability": stability_map.get(item.area_id)})
                        for item in reserve
                    ]
                    pvals = [float(stability_map[item.area_id]) for item in primary if item.area_id in stability_map]
                    if pvals:
                        stability_conf = sum(pvals) / len(pvals)

            overall_confidence, confidence_explanation, confidence_breakdown = self.confidence_estimator.estimate(
                profile=normalised_profile,
                items=primary,
                assumptions=assumptions,
                close_scores=self.shortlist_builder.last_close_scores,
                stability_conf=stability_conf,
            )

            # 9. Return shortlist.
            LOGGER.info("Step 9/9: returning shortlist with %s primary and %s reserve areas", len(primary), len(reserve))
            return DestinationShortlist(
                contract_version="v1",
                config_hash=config_hash(self.config),
                data_version=None,
                scoring_mode="hybrid" if semantic_used else "tags_only",
                selection_diagnostics=selection_diagnostics,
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
                profile,
                vibe_profile,
                destination,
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
    ) -> Tuple[List[ScoredCandidate], List[Dict[str, str]], Optional[str], List[str]]:
        """Relax least important hard filters when no candidates remain."""
        relax_attempts: List[set[str]] = [
            {"short_trip_distance"},
            {"short_trip_distance", "season"},
        ]

        last_removed: List[Dict[str, str]] = []
        notes: List[str] = []
        for relax_set in relax_attempts:
            kept, removed = self.filter.apply_hard_filters(
                profile, vibe_profile, destinations, relax=relax_set
            )
            last_removed = removed
            if kept:
                semantic_result = self.scorer.prepare(profile, vibe_profile, kept)
                assumptions.extend([a for a in semantic_result.assumptions if a not in assumptions])
                notes.extend(semantic_result.notes)
                scored = self._score_destinations(profile, vibe_profile, kept, assumptions)
                if scored:
                    relaxed_names = ", ".join(sorted(relax_set))
                    msg = (
                        f"Relaxed filters: {relaxed_names} because no area matched all constraints."
                    )
                    return scored, removed, msg, notes

        # Still empty after allowed relaxations.
        return [], last_removed, "No candidates available even after relaxing softest filters (season, short_trip_distance).", notes

    def _attach_reasons(
        self,
        items: List[ShortlistItem],
        vibe_profile: VibeProfile,
        must_warning_by_area: Dict[str, str] | None = None,
        semantic_active: bool = False,
        best_phrases: Optional[Dict[str, str]] = None,
    ) -> List[ShortlistItem]:
        """Attach reasons to shortlist items."""
        must_warning_by_area = must_warning_by_area or {}
        best_phrases = best_phrases or {}
        explained: List[ShortlistItem] = []
        n = len(items)
        top_third_cutoff = max(1, (n + 2) // 3)  # ceil(n/3)
        for idx, item in enumerate(items, start=1):
            destination = self.repository.get(item.area_id)
            reasons_for = list(item.reasons_for)
            reasons_against = list(item.reasons_against)
            if destination is not None:
                reasons_for, reasons_against = self.explainer.explain(
                    item,
                    vibe_profile,
                    destination,
                    best_phrase=best_phrases.get(item.area_id),
                    semantic_active=semantic_active,
                    is_top_third=(idx <= top_third_cutoff),
                )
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
        """Resolve data source label from repository and loaded profiles.
        """
        fallback_label = self._fallback_data_source_label()
        if fallback_label:
            return fallback_label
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

    def counterfactuals(
        self,
        profile: PPEProfile,
        base_result: DestinationShortlist | None = None,
        max_items: int = 3,
    ) -> List[Counterfactual]:
        """Compute small what-if counterfactuals (explicit call; not run by default).

        Args:
            profile: Original PPE profile.
            base_result: Optional already-computed base shortlist.
            max_items: Maximum number of counterfactuals to return.

        Returns:
            List of Counterfactual entries describing observed ranking/score changes.
        """
        if max_items <= 0:
            return []
        normalised_profile, _ = self.adapter.adapt(profile)
        base = base_result or self.map_to_destinations(normalised_profile)
        base_rank = {item.area_id: item.rank for item in base.items}
        base_score = {item.area_id: item.score for item in base.items}
        base_top = base.items[0].area_id if base.items else None

        candidates: List[Tuple[str, PPEProfile]] = []
        tier_order = ["budget", "mid", "luxury"]
        if normalised_profile.budget_tier in tier_order:
            idx = tier_order.index(normalised_profile.budget_tier)
            if idx + 1 < len(tier_order):
                candidates.append(
                    (
                        f"budget_tier={tier_order[idx + 1]}",
                        normalised_profile.model_copy(update={"budget_tier": tier_order[idx + 1]}),
                    )
                )
            if idx - 1 >= 0:
                candidates.append(
                    (
                        f"budget_tier={tier_order[idx - 1]}",
                        normalised_profile.model_copy(update={"budget_tier": tier_order[idx - 1]}),
                    )
                )
        if normalised_profile.duration_days is not None:
            longer = int(normalised_profile.duration_days) + 2
            shorter = int(normalised_profile.duration_days) - 2
            if shorter >= 2:
                candidates.append(
                    (f"duration_days={shorter}", normalised_profile.model_copy(update={"duration_days": shorter}))
                )
            candidates.append(
                (f"duration_days={longer}", normalised_profile.model_copy(update={"duration_days": longer}))
            )
        if normalised_profile.avoid_tags:
            removed = normalised_profile.avoid_tags[0]
            candidates.append(
                (
                    f"remove avoid_tag '{removed}'",
                    normalised_profile.model_copy(update={"avoid_tags": [t for t in normalised_profile.avoid_tags if t != removed]}),
                )
            )

        results: List[Counterfactual] = []
        seen_changes: set[str] = set()
        for change, changed_profile in candidates:
            if change in seen_changes:
                continue
            seen_changes.add(change)
            try:
                alt = self.map_to_destinations(changed_profile)
            except Exception:
                continue
            alt_rank = {item.area_id: item.rank for item in alt.items}
            alt_score = {item.area_id: item.score for item in alt.items}
            alt_top = alt.items[0].area_id if alt.items else None

            # Prefer reporting a top-area change.
            if base_top and alt_top and alt_top != base_top:
                results.append(
                    Counterfactual(
                        change=change,
                        effect_text=f"Top area changes from '{base_top}' to '{alt_top}'.",
                        area_id=alt_top,
                        direction="promoted",
                    )
                )
                if len(results) >= max_items:
                    break
                continue

            # Otherwise report largest rank/score movement among base top items.
            best_move: Tuple[int, float, str, str] | None = None  # (rank_delta, score_delta, area_id, direction)
            for area_id, old_rank in base_rank.items():
                new_rank = alt_rank.get(area_id)
                new_score = alt_score.get(area_id, base_score.get(area_id, 0.0))
                old_score = base_score.get(area_id, 0.0)
                if new_rank is None:
                    # dropped out of primary shortlist
                    delta_rank = len(alt.items) + 1 - old_rank
                    delta_score = new_score - old_score
                    move = (abs(delta_rank), abs(delta_score), area_id, "demoted")
                else:
                    delta_rank = old_rank - new_rank  # positive means promoted
                    delta_score = new_score - old_score
                    direction = "promoted" if delta_rank > 0 or delta_score > 0.0001 else ("demoted" if delta_rank < 0 or delta_score < -0.0001 else "unchanged")
                    move = (abs(delta_rank), abs(delta_score), area_id, direction)
                if move[3] == "unchanged":
                    continue
                if best_move is None or (move[0], move[1]) > (best_move[0], best_move[1]):
                    best_move = move

            if best_move is None:
                continue
            _, _, area_id, direction = best_move
            old_rank = base_rank.get(area_id)
            new_rank = alt_rank.get(area_id)
            if new_rank is None:
                effect = f"'{area_id}' drops out of the primary shortlist (was rank {old_rank})."
            elif old_rank is None:
                effect = f"'{area_id}' enters the primary shortlist at rank {new_rank}."
            elif new_rank != old_rank:
                effect = f"'{area_id}' moves from rank {old_rank} to {new_rank}."
            else:
                delta = alt_score.get(area_id, 0.0) - base_score.get(area_id, 0.0)
                sign = "+" if delta >= 0 else ""
                effect = f"'{area_id}' stays rank {new_rank} but score changes ({sign}{delta:.3f})."
            results.append(
                Counterfactual(
                    change=change,
                    effect_text=effect,
                    area_id=area_id,
                    direction=direction,
                )
            )
            if len(results) >= max_items:
                break

        return results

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
