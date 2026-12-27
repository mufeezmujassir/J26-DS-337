"""Read-only comparisons for export-derived area profiles.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..models import PPEProfile
from ..tags import ALLOWED_TAG_SET
from .profiles import GeneratedAreaProfile

LOGGER = logging.getLogger(__name__)


class TagComparison(BaseModel):
    """Tag-set and strength differences for one area."""

    model_config = ConfigDict(extra="forbid")

    area_id: str = Field(min_length=1)
    seed_tags: dict[str, float] = Field(default_factory=dict)
    generated_tags: dict[str, float] = Field(default_factory=dict)
    added_tags: list[str] = Field(default_factory=list)
    removed_tags: list[str] = Field(default_factory=list)
    strength_delta: dict[str, float] = Field(default_factory=dict)
    jaccard: float = Field(ge=0.0, le=1.0)

    @field_validator("seed_tags", "generated_tags")
    @classmethod
    def validate_tag_map(cls, value: dict[str, float]) -> dict[str, float]:
        """Validate comparison tag maps."""
        cleaned: dict[str, float] = {}
        for tag, strength in value.items():
            if tag not in ALLOWED_TAG_SET:
                raise ValueError(f"Invalid comparison tag '{tag}'")
            cleaned[tag] = float(strength)
        return cleaned


class AreaComparison(BaseModel):
    """Seed-vs-generated comparison for one area."""

    model_config = ConfigDict(extra="forbid")

    area_id: str = Field(min_length=1)
    attraction_count: int = Field(ge=0)
    seed_evidence_score: float | None = None
    generated_evidence_score: float = Field(ge=0.0, le=1.0)
    copied_estimate_fields: list[str] = Field(default_factory=list)
    estimate_note: str | None = None
    tags: TagComparison


class BaselineResultCheck(BaseModel):
    """Check that current seed-backed mapper output matches the locked baseline."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    area_ids_match: bool
    ranks_match: bool
    totals_match: bool
    confidence_match: bool
    max_total_abs_diff: float = Field(ge=0.0)
    expected_area_ids: list[str] = Field(default_factory=list)
    actual_area_ids: list[str] = Field(default_factory=list)
    expected_confidence: float | None = None
    actual_confidence: float | None = None

    @property
    def unchanged(self) -> bool:
        """Return True when every stored baseline field matches."""
        return (
            self.area_ids_match
            and self.ranks_match
            and self.totals_match
            and self.confidence_match
        )


class ShortlistComparisonRow(BaseModel):
    """Descriptive seed-vs-generated shortlist difference for one profile."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    seed_area_ids: list[str] = Field(default_factory=list)
    generated_area_ids: list[str] = Field(default_factory=list)
    overlap_at_3: int = Field(ge=0)
    overlap_at_5: int = Field(ge=0)
    changed_positions: int = Field(ge=0)


class ComparisonSummary(BaseModel):
    """Counts for a B4 comparison run."""

    model_config = ConfigDict(extra="forbid")

    data_version: str = Field(min_length=1)
    total_areas: int = Field(ge=0)
    areas_with_tag_changes: int = Field(ge=0)
    mean_tag_jaccard: float = Field(ge=0.0, le=1.0)
    baseline_profiles_total: int = Field(ge=0)
    baseline_profiles_unchanged: int = Field(ge=0)
    copied_estimate_fields: list[str] = Field(default_factory=list)
    evidence_policy: Literal["generated_from_attraction_count"] = "generated_from_attraction_count"
    comparison_status: Literal["DATA COMPARISON - NOT EVIDENCE"] = "DATA COMPARISON - NOT EVIDENCE"


@dataclass
class _ComparisonResult:
    """Internal mutable B4 comparison accumulator."""

    areas: list[AreaComparison] = field(default_factory=list)
    baseline_checks: list[BaselineResultCheck] = field(default_factory=list)
    shortlists: list[ShortlistComparisonRow] = field(default_factory=list)
    summary: ComparisonSummary | None = None


def read_json(path: str | Path) -> Any:
    """Read a UTF-8 JSON file strictly."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _tag_comparison(
    area_id: str,
    seed_tags: dict[str, Any],
    generated_tags: dict[str, float],
) -> TagComparison:
    """Compare one seed tag vector with one generated tag vector."""
    seed = {str(tag): float(strength) for tag, strength in seed_tags.items()}
    generated = dict(generated_tags)
    seed_set, generated_set = set(seed), set(generated)
    union = seed_set | generated_set
    common = seed_set & generated_set
    jaccard = len(common) / len(union) if union else 1.0
    return TagComparison.model_validate(
        {
            "area_id": area_id,
            "seed_tags": seed,
            "generated_tags": generated,
            "added_tags": sorted(generated_set - seed_set),
            "removed_tags": sorted(seed_set - generated_set),
            "strength_delta": {
                tag: round(generated[tag] - seed[tag], 3) for tag in sorted(common)
            },
            "jaccard": round(jaccard, 3),
        }
    )


def compare_area_profiles(
    generated: list[GeneratedAreaProfile],
    seed_rows: list[dict[str, Any]],
    config: dict[str, Any],
) -> list[AreaComparison]:
    """Compare generated tags and evidence with seed profiles, area by area."""
    seed_by_id = {
        str(row.get("area_id")): row
        for row in seed_rows
        if isinstance(row, dict) and row.get("area_id")
    }
    estimate_cfg = config.get("profile_builder", {}).get("estimates", {}) or {}
    seed_note = str(estimate_cfg.get("seed_note", "seed estimate, not from export"))

    comparisons: list[AreaComparison] = []
    for profile in generated:
        seed_row = seed_by_id.get(profile.area_id, {})
        seed_tags = seed_row.get("tags", {}) or {}
        if not isinstance(seed_tags, dict):
            raise ValueError(f"Seed tags for '{profile.area_id}' must be an object")
        seed_evidence = seed_row.get("evidence_score")
        copied_fields = [
            field_name
            for field_name in profile.estimate_provenance
            if profile.estimate_provenance[field_name] == seed_note
        ]
        comparisons.append(
            AreaComparison.model_validate(
                {
                    "area_id": profile.area_id,
                    "attraction_count": profile.attraction_count,
                    "seed_evidence_score": None if seed_evidence is None else float(seed_evidence),
                    "generated_evidence_score": profile.evidence_score,
                    "copied_estimate_fields": sorted(copied_fields),
                    "estimate_note": seed_note if copied_fields else None,
                    "tags": _tag_comparison(
                        profile.area_id, seed_tags, profile.tags
                    ).model_dump(),
                }
            )
        )
    return comparisons


def baseline_profiles(payload: dict[str, Any]) -> list[tuple[str, PPEProfile]]:
    """Parse the stored profiles from baseline_v1.json."""
    items = payload.get("profiles", [])
    if not isinstance(items, list):
        raise ValueError("baseline_v1.json 'profiles' must be a list")
    parsed: list[tuple[str, PPEProfile]] = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Baseline profile rows must be objects")
        parsed.append((str(item["name"]), PPEProfile.model_validate(item["profile"])))
    return parsed


def check_reference_baseline(
    mapper: Any,
    baseline_payload: dict[str, Any],
    config: dict[str, Any],
) -> list[BaselineResultCheck]:
    """Re-run the locked baseline profiles against the unchanged seed backend."""
    comparison_cfg = config.get("profile_builder", {}).get("comparison", {}) or {}
    tolerance = float(comparison_cfg.get("baseline_tolerance", 0.0001))
    checks: list[BaselineResultCheck] = []

    for name, profile in baseline_profiles(baseline_payload):
        item = next(
            (row for row in baseline_payload["profiles"] if row.get("name") == name),
            None,
        )
        if item is None:
            raise ValueError(f"Missing stored baseline row for '{name}'")
        expected = item["result"]
        result = mapper.map_to_destinations(profile)
        actual_ids = [i.area_id for i in result.items]
        actual_ranks = [i.rank for i in result.items]
        actual_totals = [round(i.score, 4) for i in result.items]
        expected_totals = [round(float(v), 4) for v in expected["totals"]]
        expected_confidence = float(expected["confidence"])
        actual_confidence = round(result.overall_confidence, 4)
        max_diff = (
            max((abs(a - b) for a, b in zip(actual_totals, expected_totals)), default=0.0)
            if len(actual_totals) == len(expected_totals)
            else 1.0
        )
        checks.append(
            BaselineResultCheck.model_validate(
                {
                    "name": name,
                    "area_ids_match": actual_ids == list(expected["area_ids"]),
                    "ranks_match": actual_ranks == list(expected["ranks"]),
                    "totals_match": (
                        len(actual_totals) == len(expected_totals)
                        and max_diff <= tolerance
                    ),
                    "confidence_match": abs(actual_confidence - expected_confidence) <= tolerance,
                    "max_total_abs_diff": round(max_diff, 6),
                    "expected_area_ids": list(expected["area_ids"]),
                    "actual_area_ids": actual_ids,
                    "expected_confidence": expected_confidence,
                    "actual_confidence": actual_confidence,
                }
            )
        )
    return checks


def compare_shortlist_ids(
    name: str,
    seed_area_ids: list[str],
    generated_area_ids: list[str],
    config: dict[str, Any],
) -> ShortlistComparisonRow:
    """Compare two shortlist ID sequences descriptively."""
    comparison_cfg = config.get("profile_builder", {}).get("comparison", {}) or {}
    k_values = [int(k) for k in comparison_cfg.get("shortlist_k_values", [3, 5])]
    k3 = k_values[0] if k_values else 3
    k5 = k_values[1] if len(k_values) > 1 else 5
    return ShortlistComparisonRow.model_validate(
        {
            "name": name,
            "seed_area_ids": seed_area_ids,
            "generated_area_ids": generated_area_ids,
            "overlap_at_3": len(set(seed_area_ids[:k3]) & set(generated_area_ids[:k3])),
            "overlap_at_5": len(set(seed_area_ids[:k5]) & set(generated_area_ids[:k5])),
            "changed_positions": sum(
                1 for a, b in zip(seed_area_ids, generated_area_ids) if a != b
            ),
        }
    )


def build_comparison(
    generated: list[GeneratedAreaProfile],
    seed_rows: list[dict[str, Any]],
    baseline_payload: dict[str, Any],
    seed_mapper: Any,
    generated_mapper: Any,
    config: dict[str, Any],
) -> _ComparisonResult:
    """Build all B4 comparisons without changing mapper or data sources."""
    result = _ComparisonResult()
    result.areas = compare_area_profiles(generated, seed_rows, config)
    result.baseline_checks = check_reference_baseline(seed_mapper, baseline_payload, config)

    for name, profile in baseline_profiles(baseline_payload):
        seed_result = seed_mapper.map_to_destinations(profile)
        generated_result = generated_mapper.map_to_destinations(profile)
        result.shortlists.append(
            compare_shortlist_ids(
                name,
                [i.area_id for i in seed_result.items],
                [i.area_id for i in generated_result.items],
                config,
            )
        )

    jaccards = [area.tags.jaccard for area in result.areas]
    changed = sum(
        1
        for area in result.areas
        if area.tags.added_tags
        or area.tags.removed_tags
        or any(abs(delta) > 0.0001 for delta in area.tags.strength_delta.values())
    )
    builder_cfg = config.get("profile_builder", {}) or {}
    result.summary = ComparisonSummary.model_validate(
        {
            "data_version": str(builder_cfg.get("data_version", "unknown")),
            "total_areas": len(result.areas),
            "areas_with_tag_changes": changed,
            "mean_tag_jaccard": round(sum(jaccards) / len(jaccards), 3) if jaccards else 0.0,
            "baseline_profiles_total": len(result.baseline_checks),
            "baseline_profiles_unchanged": sum(1 for check in result.baseline_checks if check.unchanged),
            "copied_estimate_fields": sorted(
                {
                    name
                    for area in result.areas
                    for name in area.copied_estimate_fields
                }
            ),
        }
    )
    LOGGER.info(
        "B4 comparison complete: areas=%s baseline_unchanged=%s/%s",
        result.summary.total_areas,
        result.summary.baseline_profiles_unchanged,
        result.summary.baseline_profiles_total,
    )
    return result
