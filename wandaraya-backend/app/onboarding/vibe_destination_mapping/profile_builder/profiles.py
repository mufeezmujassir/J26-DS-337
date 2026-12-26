"""Build generated destination AREA profiles from assigned raw attractions.
"""

from __future__ import annotations

import json
import logging
import math
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median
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
    tags_data_only: dict[str, float] = Field(default_factory=dict)
    tag_support: dict[str, int] = Field(default_factory=dict)
    tag_provenance: dict[str, str] = Field(default_factory=dict)
    tag_data_share: dict[str, float] = Field(default_factory=dict)
    data_share: float = Field(default=0.0, ge=0.0, le=1.0)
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
    median_attraction_latitude: float | None = None
    median_attraction_longitude: float | None = None
    description: str = ""
    description_source_attraction_ids: list[int] = Field(default_factory=list)
    estimate_provenance: dict[str, str] = Field(default_factory=dict)
    estimate_evidence_label: str
    estimate_evidence_score: float = Field(ge=0.0, le=1.0)
    missing_estimate_fields: list[str] = Field(default_factory=list)
    contract_ready: bool
    source_urls: list[str] = Field(default_factory=list)
    notes: str | None = None

    @field_validator("tags", "tags_data_only")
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


@dataclass
class _KeywordRule:
    """Compiled keyword include/exclude rule for one tag."""

    tag: str
    include: re.Pattern[str] | None
    exclude: re.Pattern[str] | None


def _compile_keyword_patterns(
    keyword_payload: dict[str, Any], config: dict[str, Any]
) -> list[_KeywordRule]:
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

    compiled: list[_KeywordRule] = []
    for tag, rule in rules.items():
        if isinstance(rule, list):
            phrases = rule
            exclude_phrases: list[str] = []
        elif isinstance(rule, dict):
            phrases = rule.get("phrases", []) or []
            exclude_phrases = rule.get("exclude_phrases", []) or []
        else:
            raise ValueError(f"Keyword rule for '{tag}' must be a list or object")

        include = _compile_terms(phrases, case_sensitive, word_boundaries, flags)
        exclude = _compile_terms(exclude_phrases, case_sensitive, word_boundaries, flags)
        if include is not None:
            compiled.append(_KeywordRule(tag=str(tag), include=include, exclude=exclude))
    return compiled


def _compile_terms(
    terms_raw: list[Any], case_sensitive: bool, word_boundaries: bool, flags: int
) -> re.Pattern[str] | None:
    """Compile a term list into one regex, or None when empty."""
    terms = sorted(
        (str(k).strip() for k in terms_raw if is_filled(k)),
        key=len,
        reverse=True,
    )
    if not terms:
        return None
    if not case_sensitive:
        terms = [term.lower() for term in terms]
    body = "|".join(re.escape(term) for term in terms)
    pattern_text = rf"\b(?:{body})\b" if word_boundaries else rf"(?:{body})"
    return re.compile(pattern_text, flags)


def keyword_matches(
    rows: list[dict[str, Any]],
    keyword_payload: dict[str, Any],
    config: dict[str, Any],
    tag: str,
) -> list[dict[str, Any]]:
    """Read-only diagnostic: return rows where the real keyword rule matches `tag`.

    Uses the same compiled rules and exclude-then-include matching as the builder.
    """
    rules = _compile_keyword_patterns(keyword_payload, config)
    rule = next((r for r in rules if r.tag == tag), None)
    if rule is None or rule.include is None:
        return []
    case_sensitive = bool(keyword_payload.get("case_sensitive", False))
    tag_cfg = config.get("profile_builder", {}).get("tag_build", {}) or {}
    match_field = str(tag_cfg.get("keyword_match_field", "name + description"))
    out: list[dict[str, Any]] = []
    for row in rows:
        parts: list[str] = []
        if "name" in match_field:
            parts.append(str(row.get("name") or ""))
        if "description" in match_field:
            parts.append(str(row.get("description") or ""))
        if not parts:
            parts = [str(row.get("name") or ""), str(row.get("description") or "")]
        text = _strip_non_text(" ".join(parts), config)
        haystack = text if case_sensitive else text.lower()
        match_text = haystack
        if rule.exclude is not None:
            match_text = rule.exclude.sub(" ", haystack)
        m = rule.include.search(match_text)
        if m:
            out.append(
                {
                    "attraction_id": row.get("attraction_id"),
                    "name": row.get("name"),
                    "matched_term": m.group(0),
                }
            )
    return out


def _attraction_tag_contributions(
    row: dict[str, Any],
    tag_map: dict[str, Any],
    keyword_rules: list[_KeywordRule],
    config: dict[str, Any],
    case_sensitive: bool,
) -> dict[str, float]:
    """Compute one attraction's tag strengths from mappings and keywords."""
    tag_cfg = config.get("profile_builder", {}).get("tag_build", {}) or {}
    category_multiplier = float(tag_cfg.get("category_weight_multiplier", 1.0))
    activity_multiplier = float(tag_cfg.get("activity_weight_multiplier", 1.0))
    category_tag_multipliers = tag_cfg.get("category_tag_weight_multipliers", {}) or {}
    activity_tag_multipliers = tag_cfg.get("activity_tag_weight_multipliers", {}) or {}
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
            tag = str(mapping["tag"])
            mult = float(category_tag_multipliers.get(tag, category_multiplier))
            add(tag, float(mapping["weight"]) * mult)

    activity_source = str(tag_cfg.get("activity_source", "activity_details_json"))
    activity_map = tag_map.get("activity_to_tags", {}) or {}
    for activity in _extract_activities(row, activity_source):
        for mapping in activity_map.get(activity, []) or []:
            tag = str(mapping["tag"])
            mult = float(activity_tag_multipliers.get(tag, activity_multiplier))
            add(tag, float(mapping["weight"]) * mult)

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
    for rule in keyword_rules:
        if rule.include is None:
            continue
        match_text = haystack
        if rule.exclude is not None:
            # Remove excluded phrases first, then look for include phrases.
            match_text = rule.exclude.sub(" ", haystack)
        if rule.include.search(match_text):
            add(rule.tag, keyword_weight)
    return contributions


def _distance_weight(distance_km: float | None, radius_km: float, config: dict[str, Any]) -> float:
    """Compute distance weight; missing distance falls back to 1.0."""
    if distance_km is None:
        return 1.0
    tag_cfg = config.get("profile_builder", {}).get("tag_build", {}) or {}
    scale_factor = float(tag_cfg.get("distance_weight_scale_factor", 0.6))
    scale = max(0.1, radius_km * scale_factor)
    return math.exp(-((float(distance_km) / scale) ** 2))


def _aggregate_tags_raw(
    rows: list[dict[str, Any]],
    distances_km: list[float | None],
    radius_km: float,
    tag_map: dict[str, Any],
    keyword_payload: dict[str, Any],
    keyword_rules: list[_KeywordRule],
    config: dict[str, Any],
) -> tuple[dict[str, float], dict[str, int], dict[str, int], dict[str, int]]:
    """Aggregate attraction tags into raw (pre-scaling) area tag values.

    Prevalence: sum(distance_weight * attraction_strength) / sum(distance_weight)
    over ALL assigned attractions. A tag is zeroed when support is below config.
    """
    tag_cfg = config.get("profile_builder", {}).get("tag_build", {}) or {}
    case_sensitive = bool(keyword_payload.get("case_sensitive", False))
    min_support_count = int(tag_cfg.get("min_support_count", 3))
    min_support_share = float(tag_cfg.get("min_support_share", 0.05))
    low_evidence_threshold = int(tag_cfg.get("low_evidence_attraction_threshold", 10))
    if len(rows) < low_evidence_threshold:
        min_support_count = int(tag_cfg.get("min_support_count_low_evidence", 2))
    min_support_by_tag = tag_cfg.get("min_support_count_by_tag", {}) or {}

    weights = [_distance_weight(d, radius_km, config) for d in distances_km]
    total_weight = sum(weights)
    if total_weight <= 0:
        total_weight = float(len(rows) or 1)

    weighted_totals: dict[str, float] = defaultdict(float)
    support: dict[str, int] = defaultdict(int)
    for row, w in zip(rows, weights):
        contributions = _attraction_tag_contributions(
            row, tag_map, keyword_rules, config, case_sensitive
        )
        for tag, strength in contributions.items():
            if strength > 0:
                weighted_totals[tag] += w * strength
                support[tag] += 1

    raw: dict[str, float] = {}
    min_used: dict[str, int] = {}
    effective_support: dict[str, int] = {}
    for tag in ALLOWED_TAG_SET:
        count = support.get(tag, 0)
        share = (count / len(rows)) if rows else 0.0
        required = int(min_support_by_tag.get(tag, min_support_count))
        min_used[tag] = required
        if count < required or share < min_support_share:
            raw[tag] = 0.0
            effective_support[tag] = 0
            continue
        raw[tag] = clamp(weighted_totals.get(tag, 0.0) / total_weight)
        effective_support[tag] = count
    return raw, {tag: support.get(tag, 0) for tag in sorted(support)}, min_used, effective_support


def _blend_tags_with_prior(
    data_tags: dict[str, float],
    support: dict[str, int],
    seed_tags: dict[str, float] | None,
    config: dict[str, Any],
) -> tuple[dict[str, float], dict[str, str], dict[str, float], float]:
    """Blend data-driven tags with seed prior.

    Returns (final_tags, provenance, data_share_per_tag, area_data_share).
    """
    prior_cfg = config.get("profile_builder", {}).get("tag_prior", {}) or {}
    tag_cfg = config.get("profile_builder", {}).get("tag_build", {}) or {}
    enabled = bool(prior_cfg.get("enabled", False))
    k = float(prior_cfg.get("k", 5))
    data_min_weight = float(prior_cfg.get("data_min_weight", 0.75))
    default_prior = float(prior_cfg.get("default_when_no_seed", 0.0))
    decimals = int(tag_cfg.get("round_decimals", 3))
    seed_tags = seed_tags or {}

    final: dict[str, float] = {}
    provenance: dict[str, str] = {}
    data_share: dict[str, float] = {}
    shares: list[float] = []

    weighted_data_sum = 0.0
    final_sum = 0.0
    for tag in ALLOWED_TAG_SET:
        d = float(data_tags.get(tag, 0.0))
        p = float(seed_tags.get(tag, default_prior))
        s = int(support.get(tag, 0))
        if not enabled:
            final_val = d
            prov = "data"
            w = 1.0 if s > 0 else 0.0
        else:
            w = (s / (s + k)) if (s + k) > 0 else 0.0
            final_val = (w * d) + ((1.0 - w) * p)
            if s <= 0:
                prov = "prior"
            elif w >= data_min_weight:
                prov = "data"
            else:
                prov = "blend"
        if final_val > 0:
            final[tag] = round(clamp(final_val), decimals)
        provenance[tag] = prov
        data_share[tag] = round(clamp(w), 3)
        shares.append(clamp(w))
        # data_share(area) = share of final tag value coming from data.
        weighted_data_sum += clamp(w) * max(d, 0.0)
        final_sum += max(final_val, 0.0)

    area_share = round(weighted_data_sum / final_sum, 3) if final_sum > 0 else 0.0
    return final, provenance, data_share, area_share


def _scale_tags_across_areas(
    raw_by_area: dict[str, dict[str, float]], config: dict[str, Any]
) -> dict[str, dict[str, float]]:
    """Scale each tag across areas so top area gets 1.0 (configurable).

    A scale floor prevents tiny raw prevalences from becoming 1.0 just because
    they are the highest among areas.
    """
    tag_cfg = config.get("profile_builder", {}).get("tag_build", {}) or {}
    mode = str(tag_cfg.get("cross_area_scaling", "max"))
    p90 = float(tag_cfg.get("cross_area_p90", 0.9))
    decimals = int(tag_cfg.get("round_decimals", 3))
    scale_floor = float(tag_cfg.get("scale_floor_raw", 0.0))

    scaled: dict[str, dict[str, float]] = {area: {} for area in raw_by_area}
    for tag in ALLOWED_TAG_SET:
        values = [raw_by_area[a].get(tag, 0.0) for a in raw_by_area]
        if not values:
            continue
        if mode == "p90_capped":
            ordered = sorted(values)
            idx = min(len(ordered) - 1, max(0, int(math.ceil(p90 * len(ordered)) - 1)))
            denom = ordered[idx]
        else:
            denom = max(values)
        denom = max(denom, scale_floor)
        if denom <= 0:
            denom = 1.0
        for area_id in raw_by_area:
            value = raw_by_area[area_id].get(tag, 0.0)
            scaled_value = clamp(value / denom) if value > 0 else 0.0
            if scaled_value > 0:
                scaled[area_id][tag] = round(scaled_value, decimals)
    return scaled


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


def _estimate_hours_from_colombo(
    latitude: float, longitude: float, region: str, config: dict[str, Any]
) -> tuple[float, str]:
    """Estimate hours from Colombo from coordinates using config factors."""
    from .assign import haversine_km

    estimate_cfg = config.get("profile_builder", {}).get("estimates", {}) or {}
    colombo_lat = float(estimate_cfg.get("colombo_latitude", 6.9271))
    colombo_lon = float(estimate_cfg.get("colombo_longitude", 79.8612))
    road_factor = float(estimate_cfg.get("road_factor", 1.35))
    avg_speed = float(estimate_cfg.get("average_speed_kmh", 35.0))
    by_region = estimate_cfg.get("hours_by_region", {}) or {}
    region_cfg = by_region.get(region, {}) or {}
    road_factor = float(region_cfg.get("road_factor", road_factor))
    avg_speed = float(region_cfg.get("average_speed_kmh", avg_speed))
    decimals = int(estimate_cfg.get("round_hours", 2))
    note = str(
        estimate_cfg.get(
            "hours_from_colombo_note",
            "estimated from coordinates (straight-line km x road_factor / average_speed_kmh)",
        )
    )
    if avg_speed <= 0:
        raise ValueError("average_speed_kmh must be > 0")
    straight_km = haversine_km(latitude, longitude, colombo_lat, colombo_lon)
    hours = (straight_km * road_factor) / avg_speed
    return round(hours, decimals), note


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

    # Collect per-area rows/distances and compute raw tags first.
    per_area_rows: dict[str, list[dict[str, Any]]] = {}
    per_area_distances: dict[str, list[float | None]] = {}
    area_meta: dict[str, dict[str, Any]] = {}
    raw_tags_by_area: dict[str, dict[str, float]] = {}
    support_by_area: dict[str, dict[str, int]] = {}
    effective_support_by_area: dict[str, dict[str, int]] = {}

    # Build distance lookup per assigned row (by attraction id for this area pass).
    distance_by_area_id: dict[str, dict[int, float | None]] = defaultdict(dict)
    for item in assignment.assignments:
        if item.status == "assigned" and item.area_id and item.attraction_id is not None:
            distance_by_area_id[item.area_id][int(item.attraction_id)] = item.distance_km

    for area in areas:
        area_id = str(area.get("area_id") or "")
        if not area_id:
            continue
        rows = sorted(
            assigned_rows.get(area_id, []),
            key=lambda r: (r.get("attraction_id") is None, r.get("attraction_id")),
        )
        row_distances = [
            distance_by_area_id.get(area_id, {}).get(int(r["attraction_id"])) if r.get("attraction_id") is not None else None
            for r in rows
        ]
        per_area_rows[area_id] = rows
        per_area_distances[area_id] = row_distances
        configured_radii = builder_cfg.get("area_radii_km", {}) or {}
        if area_id in configured_radii:
            radius_km = float(configured_radii[area_id])
            radius_source: Literal["config", "area_definitions.json"] = "config"
        else:
            radius_km = float(area.get("radius_km", 0.0))
            radius_source = "area_definitions.json"
        if radius_km <= 0:
            raise ValueError(f"No usable radius for area '{area_id}'")
        area_meta[area_id] = {"area": area, "radius_km": radius_km, "radius_source": radius_source}
        raw_tags, support, _min_count, effective_support = _aggregate_tags_raw(
            rows, row_distances, radius_km, tag_map, keyword_payload, keyword_patterns, config
        )
        raw_tags_by_area[area_id] = raw_tags
        support_by_area[area_id] = support
        effective_support_by_area[area_id] = effective_support

    scaled_tags_by_area = _scale_tags_across_areas(raw_tags_by_area, config)

    for area_id, meta in area_meta.items():
        area = meta["area"]
        rows = per_area_rows[area_id]
        row_distances = per_area_distances[area_id]
        radius_km = meta["radius_km"]
        radius_source = meta["radius_source"]
        tags_data_only = scaled_tags_by_area.get(area_id, {})
        tag_support = support_by_area.get(area_id, {})
        evidence = _evidence_score(len(rows), config)
        seed_profile = seed_by_id.get(area_id)
        estimates, provenance, missing_fields = _copy_estimates(seed_profile, config)
        # hours_from_colombo is computed from coordinates (all numbers from config).
        hours_estimate, hours_note = _estimate_hours_from_colombo(
            float(area["centre_latitude"]),
            float(area["centre_longitude"]),
            str(area.get("region") or "unknown"),
            config,
        )
        seed_hours = (seed_profile or {}).get("hours_from_colombo")
        estimates["hours_from_colombo"] = hours_estimate
        provenance["hours_from_colombo"] = hours_note
        missing_fields = [f for f in missing_fields if f != "hours_from_colombo"]

        # Blend tags with seed prior (config switch). Contract tags use final tags.
        # Tags that failed min-support count as no evidence (effective support 0).
        seed_tags = (seed_profile or {}).get("tags") if isinstance(seed_profile, dict) else None
        blend_support = effective_support_by_area.get(area_id, tag_support)
        final_tags, tag_provenance, tag_data_share, data_share = _blend_tags_with_prior(
            tags_data_only, blend_support, seed_tags, config
        )

        description, description_ids = _build_description(rows, config)
        area_distances = [d for d in row_distances if d is not None]
        average_distance = (
            round(sum(area_distances) / len(area_distances), 3) if area_distances else None
        )
        median_lat = round(median([float(r["latitude"]) for r in rows]), 6) if rows else None
        median_lon = round(median([float(r["longitude"]) for r in rows]), 6) if rows else None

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
        low_evidence_threshold = int((builder_cfg.get("tag_build", {}) or {}).get("low_evidence_attraction_threshold", 10))
        if len(rows) < low_evidence_threshold:
            notes += f" Low evidence: fewer than {low_evidence_threshold} assigned attractions."
        if seed_hours is not None:
            notes += f" Seed hours_from_colombo was {seed_hours}; generated value is coordinate estimate."
        prior_cfg = builder_cfg.get("tag_prior", {}) or {}
        if bool(prior_cfg.get("enabled", False)):
            notes += " Tags blended with seed prior (w=support/(support+k))."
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
                "tags": final_tags,
                "tags_data_only": tags_data_only,
                "tag_support": tag_support,
                "tag_provenance": tag_provenance,
                "tag_data_share": tag_data_share,
                "data_share": data_share,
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
                "median_attraction_latitude": median_lat,
                "median_attraction_longitude": median_lon,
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
