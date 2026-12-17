"""tests for generated area profiles.

Uses only small synthetic fixtures in pytest tmp_path. No network, no real raw
export.
"""

from __future__ import annotations

import json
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
        "beach": ["beach", "sandy"],
        "surf": ["surf"],
        "spiritual": ["temple"],
        "food": ["rice and curry"],
        "nightlife": ["nightclub"],
        "romantic": ["honeymoon"],
        "family_friendly": ["children"],
        "tea_country": ["tea plantation"],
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
    "crowd_level": 3,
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
    """Write a synthetic JSON fixture."""
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _fixture_paths(tmp_path: Path, seed_rows: list[dict[str, Any]] | None = None) -> dict[str, Path]:
    """Create the five fixture files used by build_area_profiles."""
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
    """Load config and point the synthetic area radius at config."""
    config = load_config()
    builder = config["profile_builder"]
    builder["data_version"] = "2026-12-16"
    builder["area_radii_km"] = {AREA_ID: 8.0}
    builder["evidence"]["saturation_count"] = 4
    builder["description"]["max_sentences"] = 1
    return config


def _build(tmp_path: Path, seed_rows: list[dict[str, Any]] | None = None):
    """Run B3 against the synthetic fixtures."""
    paths = _fixture_paths(tmp_path, seed_rows)
    return build_area_profiles(
        paths["rows"],
        paths["areas"],
        paths["tag_map"],
        paths["keywords"],
        paths["seed"],
        _config(),
    )


def test_tags_come_from_category_activity_and_keyword_rules(tmp_path):
    result = _build(tmp_path)
    profile = result.profiles[0]
    assert profile.tags["culture_heritage"] == 1.0
    assert profile.tags["hiking"] == 1.0
    assert profile.tags["beach"] == pytest.approx(0.35)
    assert profile.tags["surf"] == pytest.approx(0.35)
    assert profile.tags["spiritual"] == pytest.approx(0.35)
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


def test_seed_estimates_are_copied_with_exact_note(tmp_path):
    result = _build(tmp_path)
    profile = result.profiles[0]
    assert profile.price_level == 2
    assert profile.month_suitability == [0.5] * 12
    assert profile.estimate_provenance["price_level"] == "seed estimate, not from export"
    assert profile.estimate_provenance["month_suitability"] == "seed estimate, not from export"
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
