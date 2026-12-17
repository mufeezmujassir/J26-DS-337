"""Build generated destination AREA profiles from assigned raw attractions.
"""

from __future__ import annotations

import json
import logging
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..models import DestinationProfile
from ..tags import ALLOWED_TAG_SET
from ..utils import clamp
from .assign import assign_attractions, load_area_definitions
from .loader import is_filled, load_attractions

LOGGER = logging.getLogger(__name__)

ESTIMATE_FIELDS = (
    "price_level",
    "crowd_level",
    "month_suitability",
    "typical_stay_days_min",
    "typical_stay_days_max",
    "accessibility_score",
    "hours_from_colombo",
)


class GeneratedAreaProfile(BaseModel):
    """Generated draft profile; nullable estimates are allowed here only."""

    model_config = ConfigDict(extra="forbid")

    area_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    district: str = Field(min_length=1)
    region: str = Field(min_length=1)
    latitude: float
    longitude: float
    tags: dict[str, float] = Field(default_factory=dict)
    tag_support: dict[str, int] = Field(default_factory=dict)
    price_level: int | None = None
    crowd_level: int | None = None
    month_suitability: list[float] | None = None
    typical_stay_days_min: int | None = None
    typical_stay_days_max: int | None = None
    accessibility_score: float | None = None
    hours_from_colombo: float | None = None
    evidence_score: float = Field(ge=0.0, le=1.0)
    source: Literal["seed", "kb", "mixed", "manual"]
    data_version: str = Field(min_length=1)
    radius_km: float = Field(gt=0)
    radius_source: Literal["config", "area_definitions.json"]
    attraction_count: int = Field(ge=0)
    average_distance_km: float | None = None
    description: str = ""
    description_source_attraction_ids: list[int] = Field(default_factory=list)
    estimate_provenance: dict[str, str] = Field(default_factory=dict)
    estimate_evidence_label: str
    estimate_evidence_score: float = Field(ge=0.0, le=1.0)
    missing_estimate_fields: list[str] = Field(default_factory=list)
    contract_ready: bool
    source_urls: list[str] = Field(default_factory=list)
    notes: str | None = None

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: dict[str, float]) -> dict[str, float]:
        """Validate generated tags against the module tag vocabulary."""
        cleaned: dict[str, float] = {}
        for tag, strength in value.items():
            if tag not in ALLOWED_TAG_SET:
                raise ValueError(f"Invalid generated tag '{tag}'")
            if not isinstance(strength, (int, float)):
                raise ValueError(f"Tag '{tag}' strength must be a number")
            cleaned[tag] = round(clamp(float(strength)), 3)
        return cleaned

    @field_validator("month_suitability")
    @classmethod
    def validate_month_suitability(cls, value: list[float] | None) -> list[float] | None:
        """Validate nullable copied month suitability."""
        if value is None:
            return None
        if len(value) != 12:
            raise ValueError("month_suitability must contain exactly 12 values")
        return [clamp(float(v)) for v in value]


class AreaAttractionMapping(BaseModel):
    """Generated area-to-attraction mapping for one active area."""

    model_config = ConfigDict(extra="forbid")

    area_id: str = Field(min_length=1)
    attraction_ids: list[int] = Field(default_factory=list)
    duplicate_name_attraction_ids: list[int] = Field(default_factory=list)
    average_distance_km: float | None = None
    radius_km: float = Field(gt=0)
    radius_source: Literal["config", "area_definitions.json"]
    description_source_attraction_ids: list[int] = Field(default_factory=list)
    source_urls: list[str] = Field(default_factory=list)


class ProfileBuildSummary(BaseModel):
    """Counters for one B3 build."""

    model_config = ConfigDict(extra="forbid")

    data_version: str
    radius_source: str
    total_areas: int = 0
    total_assigned_attractions: int = 0
    total_unassigned_attractions: int = 0
    areas_with_seed_estimates: int = 0
    areas_with_missing_estimates: int = 0
    contract_ready_profiles: int = 0
    low_evidence_fields: list[str] = Field(default_factory=list)
    tag_rule_count: int = 0


@dataclass
class _BuildResult:
    """Internal mutable B3 build accumulator."""

    profiles: list[GeneratedAreaProfile] = field(default_factory=list)
    mappings: list[AreaAttractionMapping] = field(default_factory=list)
    summary: ProfileBuildSummary | None = None


def read_json(path: str | Path) -> Any:
    """Read a UTF-8 JSON file strictly."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def to_destination_profile(profile: GeneratedAreaProfile) -> DestinationProfile:
    """Convert a contract-ready generated profile to DestinationProfile.
    """
    missing = [f for f in ESTIMATE_FIELDS if getattr(profile, f) is None]
    if not profile.contract_ready or missing:
        raise ValueError(
            f"Generated profile '{profile.area_id}' is not contract-ready; "
            f"missing estimates: {missing}"
        )

    provenance = "; ".join(
        f"{name}: {profile.estimate_provenance.get(name, 'unknown')}"
        for name in ESTIMATE_FIELDS
    )
    combined_notes = "; ".join(
        part for part in (profile.notes, provenance) if part
    )
    return DestinationProfile.model_validate(
        {
            "area_id": profile.area_id,
            "name": profile.name,
            "district": profile.district,
            "region": profile.region,
            "latitude": profile.latitude,
            "longitude": profile.longitude,
            "tags": profile.tags,
            "price_level": profile.price_level,
            "crowd_level": profile.crowd_level,
            "month_suitability": profile.month_suitability,
            "typical_stay_days_min": profile.typical_stay_days_min,
            "typical_stay_days_max": profile.typical_stay_days_max,
            "accessibility_score": profile.accessibility_score,
            "hours_from_colombo": profile.hours_from_colombo,
            "evidence_score": profile.evidence_score,
            "source": profile.source,
            "notes": combined_notes,
        }
    )


def _norm(value: Any) -> str:
    return str(value or "").strip().lower()


def _strip_non_text(text: str, config: dict[str, Any]) -> str:
    """Remove URLs, emails and phone numbers before text matching."""
    desc_cfg = config.get("profile_builder", {}).get("description", {}) or {}
    cleaned = text
    for pattern_name in ("url_pattern", "email_pattern", "phone_pattern"):
        pattern = str(desc_cfg.get(pattern_name, ""))
        if pattern:
            cleaned = re.sub(pattern, " ", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip()


def _split_categories(value: Any, pattern: str) -> list[str]:
    """Split a raw category field into trimmed values."""
    if not is_filled(value):
        return []
    if isinstance(value, (list, tuple, set)):
        raw_items = [str(v) for v in value]
    else:
        raw_items = re.split(pattern, str(value))
    return [item.strip() for item in raw_items if item.strip()]


def _extract_activities(row: dict[str, Any], field_name: str) -> list[str]:
    """Extract activity names from a parsed or raw activity JSON field."""
    parsed = (row.get("_parsed_json_fields") or {}).get(field_name)
    if parsed is None and field_name in row:
        try:
            parsed = json.loads(str(row[field_name]))
        except (TypeError, ValueError):
            parsed = None
    if isinstance(parsed, dict):
        parsed = [parsed]
    if not isinstance(parsed, list):
        return []
    activities: list[str] = []
    for item in parsed:
        if isinstance(item, dict):
            name = item.get("activity")
        else:
            name = item
        if is_filled(name):
            activities.append(str(name).strip())
    return activities


def _compile_keyword_patterns(
    keyword_payload: dict[str, Any], config: dict[str, Any]
) -> list[tuple[str, re.Pattern[str]]]:
    """Compile keyword rules from the data file into tag patterns."""
    builder_cfg = config.get("profile_builder", {}).get("tag_build", {}) or {}
    keyword_cfg = builder_cfg.get("keyword_source", "data/tag_keywords.json")
    LOGGER.debug("Using keyword rules from %s", keyword_cfg)

    rules = keyword_payload.get("rules", {})
    if not isinstance(rules, dict):
        raise ValueError("tag_keywords.json 'rules' must be an object")

    case_sensitive = bool(keyword_payload.get("case_sensitive", False))
    word_boundaries = bool(keyword_payload.get("word_boundaries", True))
    flags = 0 if case_sensitive else re.IGNORECASE

    compiled: list[tuple[str, re.Pattern[str]]] = []
    for tag, keywords in rules.items():
        if not isinstance(keywords, list):
            raise ValueError(f"Keyword rule for '{tag}' must be a list")
        terms = sorted(
            (str(k).strip() for k in keywords if is_filled(k)),
            key=len,
            reverse=True,
        )
        if not terms:
            continue
        if not case_sensitive:
            terms = [term.lower() for term in terms]
        body = "|".join(re.escape(term) for term in terms)
        pattern_text = rf"\b(?:{body})\b" if word_boundaries else rf"(?:{body})"
        compiled.append((str(tag), re.compile(pattern_text, flags)))
    return compiled


def _attraction_tag_contributions(
    row: dict[str, Any],
    tag_map: dict[str, Any],
    keyword_patterns: list[tuple[str, re.Pattern[str]]],
    config: dict[str, Any],
    case_sensitive: bool,
) -> dict[str, float]:
    """Compute one attraction's tag strengths from mappings and keywords."""
    tag_cfg = config.get("profile_builder", {}).get("tag_build", {}) or {}
    category_multiplier = float(tag_cfg.get("category_weight_multiplier", 1.0))
    activity_multiplier = float(tag_cfg.get("activity_weight_multiplier", 1.0))
    keyword_weight = float(tag_cfg.get("keyword_tag_weight", 0.35))
    combine = str(tag_cfg.get("attraction_combine", "max"))
    split_pattern = str(tag_cfg.get("category_split_pattern", r"[,;/|]+"))

    contributions: dict[str, float] = {}

    def add(tag_value: Any, weight_value: Any) -> None:
        tag = str(tag_value)
        if tag not in ALLOWED_TAG_SET:
            raise ValueError(f"Mapping produced invalid tag '{tag}'")
        weight = clamp(float(weight_value))
        if combine == "sum":
            contributions[tag] = clamp(contributions.get(tag, 0.0) + weight)
        else:
            contributions[tag] = max(contributions.get(tag, 0.0), weight)

    category_source = str(tag_cfg.get("category_source", "categories"))
    category_map = tag_map.get("category_to_tags", {}) or {}
    for category in _split_categories(row.get(category_source), split_pattern):
        for mapping in category_map.get(category, []) or []:
            add(mapping["tag"], float(mapping["weight"]) * category_multiplier)

    activity_source = str(tag_cfg.get("activity_source", "activity_details_json"))
    activity_map = tag_map.get("activity_to_tags", {}) or {}
    for activity in _extract_activities(row, activity_source):
        for mapping in activity_map.get(activity, []) or []:
            add(mapping["tag"], float(mapping["weight"]) * activity_multiplier)

    match_field = str(tag_cfg.get("keyword_match_field", "name + description"))
    parts: list[str] = []
    if "name" in match_field:
        parts.append(str(row.get("name") or ""))
    if "description" in match_field:
        parts.append(str(row.get("description") or ""))
    if not parts:
        parts = [str(row.get("name") or ""), str(row.get("description") or "")]
    text = _strip_non_text(" ".join(parts), config)
    if not text:
        return contributions
    haystack = text if case_sensitive else text.lower()
    for tag, pattern in keyword_patterns:
        if pattern.search(haystack):
            add(tag, keyword_weight)
    return contributions


def _aggregate_tags(
    rows: list[dict[str, Any]],
    tag_map: dict[str, Any],
    keyword_payload: dict[str, Any],
    keyword_patterns: list[tuple[str, re.Pattern[str]]],
    config: dict[str, Any],
) -> tuple[dict[str, float], dict[str, int]]:
    """Aggregate attraction tags into one area tag vector."""
    tag_cfg = config.get("profile_builder", {}).get("tag_build", {}) or {}
    decimals = int(tag_cfg.get("round_decimals", 3))
    mode = str(tag_cfg.get("area_aggregation", "mean_present"))
    case_sensitive = bool(keyword_payload.get("case_sensitive", False))

    totals: dict[str, float] = defaultdict(float)
    support: dict[str, int] = defaultdict(int)
    for row in rows:
        for tag, strength in _attraction_tag_contributions(
            row, tag_map, keyword_patterns, config, case_sensitive
        ).items():
            totals[tag] += strength
            support[tag] += 1

    aggregated: dict[str, float] = {}
    for tag, total in totals.items():
        if mode == "mean_all":
            denominator = max(1, len(rows))
        else:
            denominator = max(1, support[tag])
        aggregated[tag] = round(clamp(total / denominator), decimals)
    return aggregated, {tag: support[tag] for tag in sorted(support)}


def _evidence_score(attraction_count: int, config: dict[str, Any]) -> float:
    """Compute evidence score from assigned attraction count."""
    evidence_cfg = config.get("profile_builder", {}).get("evidence", {}) or {}
    saturation = max(2, int(evidence_cfg.get("saturation_count", 50)))
    minimum = clamp(float(evidence_cfg.get("min_score", 0.05)))
    maximum = clamp(float(evidence_cfg.get("max_score", 1.0)))
    if attraction_count <= 1:
        score = minimum
    else:
        score = minimum + (attraction_count - 1) * (maximum - minimum) / (saturation - 1)
    decimals = int(
        (config.get("profile_builder", {}).get("tag_build", {}) or {}).get("round_decimals", 3)
    )
    return round(clamp(score, minimum, maximum), decimals)


def _copy_estimates(
    seed_row: dict[str, Any] | None, config: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, str], list[str]]:
    """Copy non-derivable estimates from seed, or mark them NULL with a note."""
    estimate_cfg = config.get("profile_builder", {}).get("estimates", {}) or {}
    seed_note = str(estimate_cfg.get("seed_note", "seed estimate, not from export"))
    missing_note = str(
        estimate_cfg.get("missing_note", "NULL: no seed entry; not derivable from export")
    )

    values: dict[str, Any] = {}
    provenance: dict[str, str] = {}
    missing: list[str] = []

    for name in ESTIMATE_FIELDS:
        value = seed_row.get(name) if seed_row else None
        if not is_filled(value):
            values[name] = None
            provenance[name] = missing_note
            missing.append(name)
            continue
        if name == "month_suitability":
            if not isinstance(value, (list, tuple)) or len(value) != 12:
                raise ValueError(f"Seed month_suitability for '{seed_row.get('area_id')}' must have 12 values")
            values[name] = [clamp(float(v)) for v in value]
        elif name in ("typical_stay_days_min", "typical_stay_days_max", "price_level", "crowd_level"):
            values[name] = int(value)
        else:
            values[name] = float(value)
        provenance[name] = seed_note

    return values, provenance, missing


def _build_description(
    rows: list[dict[str, Any]], config: dict[str, Any]
) -> tuple[str, list[int]]:
    """Create an extractive description from long attraction descriptions only."""
    desc_cfg = config.get("profile_builder", {}).get("description", {}) or {}
    min_source_chars = int(desc_cfg.get("min_source_chars", 200))
    min_sentence_chars = int(desc_cfg.get("min_sentence_chars", 40))
    max_chars = int(desc_cfg.get("max_chars", 1200))
    max_sentences = int(desc_cfg.get("max_sentences", 8))
    sentence_pattern = str(desc_cfg.get("sentence_pattern", r"(?<=[.!?])\s+"))

    selected: list[str] = []
    source_ids: list[int] = []
    seen: set[str] = set()
    total_chars = 0

    for row in rows:
        raw_description = str(row.get("description") or "")
        if len(raw_description.strip()) <= min_source_chars:
            continue
        cleaned = _strip_non_text(raw_description, config)
        for sentence in re.split(sentence_pattern, cleaned):
            sentence = sentence.strip()
            if len(sentence) < min_sentence_chars or sentence in seen:
                continue
            projected = total_chars + len(sentence) + (1 if selected else 0)
            if projected > max_chars or len(selected) >= max_sentences:
                return " ".join(selected), source_ids
            selected.append(sentence)
            seen.add(sentence)
            total_chars = projected
            if row.get("attraction_id") is not None:
                source_ids.append(int(row["attraction_id"]))

    return " ".join(selected), source_ids


def build_area_profiles(
    input_path: str | Path,
    areas_path: str | Path,
    tag_map_path: str | Path,
    keywords_path: str | Path,
    seed_path: str | Path,
    config: dict[str, Any],
) -> _BuildResult:
    """Build generated area profiles and area-to-attraction mappings."""
    builder_cfg = config.get("profile_builder", {}) or {}
    data_version = str(builder_cfg.get("data_version", "unknown"))
    if data_version == "unknown":
        raise ValueError("profile_builder.data_version must be configured")

    tag_map = read_json(tag_map_path)
    keyword_payload = read_json(keywords_path)
    seed_rows = read_json(seed_path)
    if not isinstance(tag_map, dict) or not isinstance(keyword_payload, dict):
        raise ValueError("Tag mapping files must contain JSON objects")
    if not isinstance(seed_rows, list):
        raise ValueError("Seed profiles must contain a JSON list")

    seed_by_id = {
        str(row.get("area_id")): row
        for row in seed_rows
        if isinstance(row, dict) and row.get("area_id")
    }

    keyword_patterns = _compile_keyword_patterns(keyword_payload, config)
    LOGGER.info("Compiled %s keyword tag rules", len(keyword_patterns))

    loaded = load_attractions(input_path, config)
    areas = load_area_definitions(areas_path)
    assignment = assign_attractions(loaded.records, areas, config)

    rows_by_id = {row.get("attraction_id"): row for row in loaded.records}
    assigned_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    distances: dict[str, list[float]] = defaultdict(list)
    for item in assignment.assignments:
        if item.status == "assigned" and item.area_id:
            row = rows_by_id.get(item.attraction_id)
            if row:
                assigned_rows[item.area_id].append(row)
            if item.distance_km is not None:
                distances[item.area_id].append(item.distance_km)

    result = _BuildResult()
    estimate_cfg = builder_cfg.get("estimates", {}) or {}
    estimate_label = str(estimate_cfg.get("evidence_label", "low"))
    estimate_score = clamp(float(estimate_cfg.get("low_evidence_score", 0.1)))

    for area in areas:
        area_id = str(area.get("area_id") or "")
        if not area_id:
            continue
        rows = sorted(
            assigned_rows.get(area_id, []),
            key=lambda r: (r.get("attraction_id") is None, r.get("attraction_id")),
        )
        tags, tag_support = _aggregate_tags(
            rows, tag_map, keyword_payload, keyword_patterns, config
        )
        evidence = _evidence_score(len(rows), config)
        estimates, provenance, missing_fields = _copy_estimates(
            seed_by_id.get(area_id), config
        )
        description, description_ids = _build_description(rows, config)

        area_distances = distances.get(area_id, [])
        average_distance = (
            round(sum(area_distances) / len(area_distances), 3) if area_distances else None
        )
        configured_radii = builder_cfg.get("area_radii_km", {}) or {}
        if area_id in configured_radii:
            radius_km = float(configured_radii[area_id])
            radius_source: Literal["config", "area_definitions.json"] = "config"
        else:
            radius_km = float(area.get("radius_km", 0.0))
            radius_source = "area_definitions.json"
        if radius_km <= 0:
            raise ValueError(f"No usable radius for area '{area_id}'")

        source_urls = sorted(
            {
                str(row["website_url"]).strip()
                for row in rows
                if is_filled(row.get("website_url"))
            }
        )
        duplicate_ids = [
            int(row["attraction_id"])
            for row in rows
            if row.get("_duplicate_name_flag") and row.get("attraction_id") is not None
        ]
        notes = (
            f"Generated from export; tags and description come only from {len(rows)} "
            f"assigned attractions; copied estimates are {estimate_label} evidence."
        )
        if missing_fields:
            notes += " " + str(estimate_cfg.get("missing_note", "NULL: no seed entry; not derivable from export"))

        profile = GeneratedAreaProfile.model_validate(
            {
                "area_id": area_id,
                "name": str(area.get("name") or area_id),
                "district": str((area.get("districts") or ["unknown"])[0]),
                "region": str(area.get("region") or "unknown"),
                "latitude": float(area["centre_latitude"]),
                "longitude": float(area["centre_longitude"]),
                "tags": tags,
                "tag_support": tag_support,
                "price_level": estimates["price_level"],
                "crowd_level": estimates["crowd_level"],
                "month_suitability": estimates["month_suitability"],
                "typical_stay_days_min": estimates["typical_stay_days_min"],
                "typical_stay_days_max": estimates["typical_stay_days_max"],
                "accessibility_score": estimates["accessibility_score"],
                "hours_from_colombo": estimates["hours_from_colombo"],
                "evidence_score": evidence,
                "source": "mixed",
                "data_version": data_version,
                "radius_km": radius_km,
                "radius_source": radius_source,
                "attraction_count": len(rows),
                "average_distance_km": average_distance,
                "description": description,
                "description_source_attraction_ids": description_ids,
                "estimate_provenance": provenance,
                "estimate_evidence_label": estimate_label,
                "estimate_evidence_score": estimate_score,
                "missing_estimate_fields": missing_fields,
                "contract_ready": not missing_fields,
                "source_urls": source_urls,
                "notes": notes,
            }
        )
        result.profiles.append(profile)
        result.mappings.append(
            AreaAttractionMapping.model_validate(
                {
                    "area_id": area_id,
                    "attraction_ids": [
                        int(r["attraction_id"])
                        for r in rows
                        if r.get("attraction_id") is not None
                    ],
                    "duplicate_name_attraction_ids": duplicate_ids,
                    "average_distance_km": average_distance,
                    "radius_km": radius_km,
                    "radius_source": radius_source,
                    "description_source_attraction_ids": description_ids,
                    "source_urls": source_urls,
                }
            )
        )

    summary = ProfileBuildSummary.model_validate(
        {
            "data_version": data_version,
            "radius_source": "config.yaml:profile_builder.area_radii_km",
            "total_areas": len(result.profiles),
            "total_assigned_attractions": assignment.summary.assigned,
            "total_unassigned_attractions": assignment.summary.unassigned,
            "areas_with_seed_estimates": sum(
                1 for p in result.profiles if not p.missing_estimate_fields
            ),
            "areas_with_missing_estimates": sum(
                1 for p in result.profiles if p.missing_estimate_fields
            ),
            "contract_ready_profiles": sum(1 for p in result.profiles if p.contract_ready),
            "low_evidence_fields": sorted(ESTIMATE_FIELDS),
            "tag_rule_count": len(keyword_patterns),
        }
    )
    result.summary = summary
    LOGGER.info(
        "Built %s generated area profiles (assigned=%s, unassigned=%s)",
        summary.total_areas,
        summary.total_assigned_attractions,
        summary.total_unassigned_attractions,
    )
    return result
