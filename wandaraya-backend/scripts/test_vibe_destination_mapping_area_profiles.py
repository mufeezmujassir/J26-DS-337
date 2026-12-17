"""Tests for generated area profiles.

Uses only small synthetic fixtures in pytest tmp_path. No network, no real raw
export.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.models import DestinationProfile
from app.onboarding.vibe_destination_mapping.profile_builder.profiles import (
    build_area_profiles,
    to_destination_profile,
)
from app.onboarding.vibe_destination_mapping.utils import load_config

AREA_ID = "test_area"

LONG_DESCRIPTION = (
    "The reserve protects a quiet stretch of coastal land and low forest. "
    "Visitors describe a shaded path that leads to a broad sandy beach. "
    "See https://example.invalid/source for more details. "
    "The temple near the lane is still used for daily worship."
)
SHORT_DESCRIPTION = "SHORT_ONLY is too short to be a description source."

ROWS: list[dict[str, Any]] = [
    {
        "attraction_id": 1,
        "name": "Coastal Temple Reserve",
        "latitude": 6.0,
        "longitude": 80.0,
        "city": "Test City",
        "district": "Test District",
        "categories": "Heritage",
        "activity_details_json": json.dumps([{"activity": "Hiking"}]),
        "description": LONG_DESCRIPTION,
        "website_url": "https://example.invalid/one",
    },
    {
        "attraction_id": 2,
        "name": "Surf Beach Point",
        "latitude": 6.045,
        "longitude": 80.0,
        "city": "Test City",
        "district": "Test District",
        "categories": "Scenic",
        "activity_details_json": json.dumps([{"activity": "Photography"}]),
        "description": "Surf lessons run near the shore every morning. " + SHORT_DESCRIPTION,
        "website_url": "https://example.invalid/two",
    },
    {
        "attraction_id": 3,
        "name": "Empty Fields",
        "latitude": 6.0,
        "longitude": 80.01,
        "city": "Test City",
        "district": "Test District",
        "categories": "",
        "activity_details_json": "",
        "description": "",
        "website_url": "",
    },
]

AREAS = [
    {
        "area_id": AREA_ID,
        "name": "Test Area",
        "region": "test_region",
        "districts": ["Test District"],
        "cities": ["Test City"],
        "centre_latitude": 6.0,
        "centre_longitude": 80.0,
        "radius_km": 3.0,
        "notes": "synthetic fixture; config radius must override this",
    }
]

TAG_MAP = {
    "category_to_tags": {
        "Heritage": [{"tag": "culture_heritage", "weight": 1.0}],
        "Scenic": [{"tag": "scenic", "weight": 1.0}],
    },
    "activity_to_tags": {
        "Hiking": [{"tag": "hiking", "weight": 1.0}],
        "Photography": [{"tag": "scenic", "weight": 0.4}],
    },
}

TAG_KEYWORDS = {
    "match_field": "name + description",
    "case_sensitive": False,
    "word_boundaries": True,
    "rules": {
        "beach": {"status": "draft, needs expert review", "phrases": ["beach", "sandy beach"], "exclude_phrases": ["sea level"]},
        "surf": {"status": "draft, needs expert review", "phrases": ["surf", "surf break"], "exclude_phrases": []},
        "spiritual": {"status": "draft, needs expert review", "phrases": ["temple"], "exclude_phrases": []},
        "food": {"status": "draft, needs expert review", "phrases": ["restaurant", "cafe"], "exclude_phrases": []},
        "nightlife": {"status": "draft, needs expert review", "phrases": ["nightclub"], "exclude_phrases": []},
        "romantic": {"status": "draft, needs expert review", "phrases": ["honeymoon", "romantic", "couples"], "exclude_phrases": []},
        "family_friendly": {"status": "draft, needs expert review", "phrases": ["children", "kids", "family", "playground", "zoo"], "exclude_phrases": []},
        "tea_country": {"status": "draft, needs expert review", "phrases": ["tea plantation", "tea estate", "tea factory"], "exclude_phrases": []},
    },
}

SEED_ROW = {
    "area_id": AREA_ID,
    "name": "Seed Test Area",
    "district": "Test District",
    "region": "test_region",
    "latitude": 6.0,
    "longitude": 80.0,
    "tags": {"food": 0.9},
    "price_level": 2,
    "crowd_level": 4,
    "month_suitability": [0.5] * 12,
    "typical_stay_days_min": 1,
    "typical_stay_days_max": 3,
    "accessibility_score": 0.7,
    "hours_from_colombo": 4.0,
    "evidence_score": 0.3,
    "source": "seed",
    "notes": "seed estimate",
}


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _fixture_paths(tmp_path: Path, seed_rows: list[dict[str, Any]] | None = None) -> dict[str, Path]:
    paths = {
        "rows": tmp_path / "attractions.json",
        "areas": tmp_path / "areas.json",
        "tag_map": tmp_path / "tag_mapping.json",
        "keywords": tmp_path / "tag_keywords.json",
        "seed": tmp_path / "seed.json",
    }
    _write_json(paths["rows"], ROWS)
    _write_json(paths["areas"], {"areas": AREAS})
    _write_json(paths["tag_map"], TAG_MAP)
    _write_json(paths["keywords"], TAG_KEYWORDS)
    _write_json(paths["seed"], [SEED_ROW] if seed_rows is None else seed_rows)
    return paths


def _config() -> dict[str, Any]:
    config = load_config()
    builder = config["profile_builder"]
    builder["data_version"] = "2026-12-16"
    builder["area_radii_km"] = {AREA_ID: 8.0}
    builder["evidence"]["saturation_count"] = 4
    builder["description"]["max_sentences"] = 1
    # Make small synthetic fixture easy to reason about.
    builder["tag_build"]["min_support_count"] = 1
    builder["tag_build"]["min_support_count_low_evidence"] = 1
    builder["tag_build"]["min_support_share"] = 0.0
    builder["tag_build"]["cross_area_scaling"] = "max"
    builder["tag_build"]["scale_floor_raw"] = 0.0
    builder["tag_prior"]["enabled"] = False
    return config


def _build(tmp_path: Path, seed_rows: list[dict[str, Any]] | None = None):
    paths = _fixture_paths(tmp_path, seed_rows)
    return build_area_profiles(
        paths["rows"], paths["areas"], paths["tag_map"], paths["keywords"], paths["seed"], _config()
    )


def test_tags_come_from_category_activity_and_keyword_rules(tmp_path):
    result = _build(tmp_path)
    profile = result.profiles[0]
    assert profile.tags["culture_heritage"] == 1.0
    assert profile.tags["hiking"] == 1.0
    assert profile.tags["beach"] > 0
    assert profile.tags["surf"] > 0
    assert profile.tags["spiritual"] > 0
    assert profile.tag_support["culture_heritage"] == 1


def test_radius_comes_from_config_not_area_definitions(tmp_path):
    result = _build(tmp_path)
    profile = result.profiles[0]
    assert profile.radius_km == 8.0
    assert profile.radius_source == "config"
    assert result.mappings[0].radius_source == "config"


def test_evidence_score_comes_from_attraction_count(tmp_path):
    result = _build(tmp_path)
    profile = result.profiles[0]
    assert profile.attraction_count == 3
    expected = round(0.05 + 2 * (1.0 - 0.05) / 3, 3)
    assert profile.evidence_score == pytest.approx(expected)


def test_seed_estimates_are_copied_and_hours_estimated_from_coordinates(tmp_path):
    result = _build(tmp_path)
    profile = result.profiles[0]
    assert profile.price_level == 2
    assert profile.month_suitability == [0.5] * 12
    assert profile.estimate_provenance["price_level"] == "seed estimate, not from export"
    assert profile.estimate_provenance["month_suitability"] == "seed estimate, not from export"
    assert "estimated from coordinates" in profile.estimate_provenance["hours_from_colombo"]
    # coordinate estimate differs from seed 4.0 in this synthetic case (far from Colombo)
    assert profile.hours_from_colombo != 4.0
    assert profile.contract_ready is True
    assert isinstance(to_destination_profile(profile), DestinationProfile)


def test_missing_seed_estimates_are_null_with_note(tmp_path):
    result = _build(tmp_path, seed_rows=[])
    profile = result.profiles[0]
    assert profile.price_level is None
    assert profile.month_suitability is None
    assert "price_level" in profile.missing_estimate_fields
    assert "NULL: no seed entry" in profile.notes
    assert profile.contract_ready is False
    with pytest.raises(ValueError, match="not contract-ready"):
        to_destination_profile(profile)


def test_description_is_extractive_long_only_and_has_no_urls(tmp_path):
    result = _build(tmp_path)
    description = result.profiles[0].description
    assert "The reserve protects a quiet stretch of coastal land and low forest." in description
    assert "SHORT_ONLY" not in description
    assert "https://example.invalid" not in description
    assert result.profiles[0].description_source_attraction_ids == [1]


def test_source_urls_are_kept_in_generated_output_only(tmp_path):
    result = _build(tmp_path)
    assert result.profiles[0].source_urls == [
        "https://example.invalid/one",
        "https://example.invalid/two",
    ]

def test_min_support_drops_weak_tag(tmp_path):
    paths = _fixture_paths(tmp_path)
    config = _config()
    config["profile_builder"]["tag_build"]["min_support_count"] = 2
    config["profile_builder"]["tag_build"]["min_support_count_low_evidence"] = 2
    config["profile_builder"]["tag_build"]["min_support_share"] = 0.0
    result = build_area_profiles(paths["rows"], paths["areas"], paths["tag_map"], paths["keywords"], paths["seed"], config)
    profile = result.profiles[0]
    # culture_heritage has support 1 only -> dropped by min support 2
    assert profile.tags.get("culture_heritage", 0.0) == 0.0
    # beach supported by 2 attractions
    assert profile.tags.get("beach", 0.0) > 0


def test_scaling_floor_prevents_tiny_prevalence_becoming_one(tmp_path):
    paths = _fixture_paths(tmp_path)
    config = _config()
    # Make only one weakly-supported tag appear by giving it support but tiny weight via keyword.
    # Use a dedicated config: one area, tag present once with small keyword weight.
    config["profile_builder"]["tag_build"]["keyword_tag_weight"] = 0.05
    config["profile_builder"]["tag_build"]["scale_floor_raw"] = 0.15
    # limit mappings so only surf keyword contributes
    config["profile_builder"]["tag_build"]["category_weight_multiplier"] = 0.0
    config["profile_builder"]["tag_build"]["activity_weight_multiplier"] = 0.0
    result = build_area_profiles(paths["rows"], paths["areas"], paths["tag_map"], paths["keywords"], paths["seed"], config)
    profile = result.profiles[0]
    # surf is present (keyword match) but raw prevalence is small (<0.15), so scaled must be < 1.0
    assert 0.0 < profile.tags.get("surf", 0.0) < 1.0


def test_per_tag_min_support_override_allows_rare_tag(tmp_path):
    paths = _fixture_paths(tmp_path)
    config = _config()
    config["profile_builder"]["tag_build"]["min_support_count"] = 3
    config["profile_builder"]["tag_build"]["min_support_count_low_evidence"] = 3
    config["profile_builder"]["tag_build"]["min_support_count_by_tag"] = {"spiritual": 1}
    result = build_area_profiles(paths["rows"], paths["areas"], paths["tag_map"], paths["keywords"], paths["seed"], config)
    profile = result.profiles[0]
    # spiritual has support 1 in fixture; global min 3 would drop it, per-tag override keeps it.
    assert profile.tags.get("spiritual", 0.0) > 0
    # culture_heritage support 1 but no override -> dropped
    assert profile.tags.get("culture_heritage", 0.0) == 0.0


def test_prior_blending_uses_support_weight_and_provenance(tmp_path):
    paths = _fixture_paths(tmp_path)
    config = _config()
    config["profile_builder"]["tag_prior"]["enabled"] = True
    config["profile_builder"]["tag_prior"]["k"] = 5
    config["profile_builder"]["tag_build"]["min_support_count"] = 1
    config["profile_builder"]["tag_build"]["min_support_count_low_evidence"] = 1
    config["profile_builder"]["tag_build"]["min_support_share"] = 0.0
    config["profile_builder"]["tag_build"]["scale_floor_raw"] = 0.0
    result = build_area_profiles(paths["rows"], paths["areas"], paths["tag_map"], paths["keywords"], paths["seed"], config)
    profile = result.profiles[0]
    # food has no support in fixture but seed prior is 0.9 => final should be prior
    assert profile.tags.get("food") == 0.9
    assert profile.tag_provenance["food"] == "prior"
    assert profile.tag_data_share["food"] == 0.0
    # culture_heritage has support 1, no seed prior => blended/data with weight 1/(1+5)
    assert profile.tag_support.get("culture_heritage") == 1
    assert profile.tag_provenance["culture_heritage"] in ("blend", "data")
    assert 0.0 < profile.tags_data_only.get("culture_heritage", 0.0) <= 1.0
    assert profile.data_share >= 0.0


def test_hours_from_colombo_uses_region_override(tmp_path):
    paths = _fixture_paths(tmp_path)
    # make a hill_country-like area
    areas = json.loads(paths["areas"].read_text(encoding="utf-8"))
    areas["areas"][0]["region"] = "hill_country"
    _write_json(paths["areas"], areas)
    config = _config()
    config["profile_builder"]["estimates"]["hours_by_region"] = {
        "hill_country": {"road_factor": 2.0, "average_speed_kmh": 10.0}
    }
    result = build_area_profiles(paths["rows"], paths["areas"], paths["tag_map"], paths["keywords"], paths["seed"], config)
    profile = result.profiles[0]
    # with slow hill settings hours should be larger than default
    config_default = _config()
    config_default["profile_builder"]["estimates"]["hours_by_region"] = {}
    result_default = build_area_profiles(paths["rows"], paths["areas"], paths["tag_map"], paths["keywords"], paths["seed"], config_default)
    assert profile.hours_from_colombo > result_default.profiles[0].hours_from_colombo


def test_prior_provenance_uses_data_min_weight_threshold(tmp_path):
    paths = _fixture_paths(tmp_path)
    config = _config()
    config["profile_builder"]["tag_prior"]["enabled"] = True
    config["profile_builder"]["tag_prior"]["k"] = 1
    config["profile_builder"]["tag_prior"]["data_min_weight"] = 0.75
    config["profile_builder"]["tag_build"]["min_support_count"] = 1
    config["profile_builder"]["tag_build"]["min_support_count_low_evidence"] = 1
    config["profile_builder"]["tag_build"]["min_support_share"] = 0.0
    config["profile_builder"]["tag_build"]["scale_floor_raw"] = 0.0
    # build with default 3 rows: culture_heritage support is 1 => w=1/(1+1)=0.5 < 0.75 => blend
    result = build_area_profiles(paths["rows"], paths["areas"], paths["tag_map"], paths["keywords"], paths["seed"], config)
    profile = result.profiles[0]
    assert profile.tag_support.get("culture_heritage") == 1
    assert profile.tag_data_share["culture_heritage"] == 0.5
    assert profile.tag_provenance["culture_heritage"] == "blend"

    # now 3 supporting rows => w=3/(3+1)=0.75 => data
    rows = json.loads(paths["rows"].read_text(encoding="utf-8"))
    rows.append({
        "attraction_id": 4,
        "name": "Extra Heritage",
        "latitude": 6.01,
        "longitude": 80.0,
        "city": "Test City",
        "district": "Test District",
        "categories": "Heritage",
        "activity_details_json": "",
        "description": "A heritage place.",
        "website_url": "",
    })
    rows.append({
        "attraction_id": 5,
        "name": "Extra Heritage 2",
        "latitude": 6.02,
        "longitude": 80.0,
        "city": "Test City",
        "district": "Test District",
        "categories": "Heritage",
        "activity_details_json": "",
        "description": "Another heritage place.",
        "website_url": "",
    })
    _write_json(paths["rows"], rows)
    result2 = build_area_profiles(paths["rows"], paths["areas"], paths["tag_map"], paths["keywords"], paths["seed"], config)
    profile2 = result2.profiles[0]
    assert profile2.tag_support.get("culture_heritage") == 3
    assert profile2.tag_data_share["culture_heritage"] == 0.75
    assert profile2.tag_provenance["culture_heritage"] == "data"


def test_failed_min_support_counts_as_no_evidence_for_blending(tmp_path):
    paths = _fixture_paths(tmp_path)
    config = _config()
    # culture_heritage has actual support 1 in fixture but will fail min support 2.
    config["profile_builder"]["tag_build"]["min_support_count"] = 2
    config["profile_builder"]["tag_build"]["min_support_count_low_evidence"] = 2
    config["profile_builder"]["tag_build"]["min_support_share"] = 0.0
    config["profile_builder"]["tag_prior"]["enabled"] = True
    config["profile_builder"]["tag_prior"]["k"] = 5
    # give culture_heritage a seed prior so we can see it falls back to prior
    seed = json.loads(paths["seed"].read_text(encoding="utf-8"))
    seed[0]["tags"]["culture_heritage"] = 0.8
    _write_json(paths["seed"], seed)

    result = build_area_profiles(paths["rows"], paths["areas"], paths["tag_map"], paths["keywords"], paths["seed"], config)
    profile = result.profiles[0]

    # actual support exists in raw observation
    assert profile.tag_support.get("culture_heritage") == 1
    # but it failed min-support => no evidence for blending
    assert profile.tag_provenance["culture_heritage"] == "prior"
    assert profile.tag_data_share["culture_heritage"] == 0.0
    assert profile.tags.get("culture_heritage") == 0.8
    assert profile.tags_data_only.get("culture_heritage", 0.0) == 0.0


def test_exclude_phrase_removed_then_include_matched(tmp_path):
    paths = _fixture_paths(tmp_path)
    # Row text contains both an excluded phrase and a real include phrase.
    rows = json.loads(paths["rows"].read_text(encoding="utf-8"))
    rows[0]["description"] = "Elephant Rock is nearby. Elephant safari is popular here."
    rows[0]["categories"] = ""
    rows[0]["activity_details_json"] = ""
    _write_json(paths["rows"], rows)

    keywords = json.loads(paths["keywords"].read_text(encoding="utf-8"))
    keywords["rules"]["wildlife"] = {
        "status": "draft, needs expert review",
        "phrases": ["elephant", "safari"],
        "exclude_phrases": ["elephant rock"],
    }
    _write_json(paths["keywords"], keywords)

    # Make mapping not contribute wildlife so keyword rule is isolated.
    tag_map = json.loads(paths["tag_map"].read_text(encoding="utf-8"))
    _write_json(paths["tag_map"], tag_map)

    config = _config()
    result = build_area_profiles(paths["rows"], paths["areas"], paths["tag_map"], paths["keywords"], paths["seed"], config)
    profile = result.profiles[0]

    # "elephant rock" is removed, but "elephant safari" / "safari" should still match.
    assert profile.tags_data_only.get("wildlife", 0.0) > 0
    assert profile.tag_support.get("wildlife", 0) >= 1
