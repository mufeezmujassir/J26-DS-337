"""B4 tests for read-only profile comparisons.

Synthetic comparisons use no real raw export. The baseline regression check is
read-only and uses the seed backend.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.mapper import VibeToDestinationMapper
from app.onboarding.vibe_destination_mapping.models import PPEProfile
from app.onboarding.vibe_destination_mapping.profile_builder.compare import (
    TagComparison,
    baseline_profiles,
    check_reference_baseline,
    compare_area_profiles,
    compare_shortlist_ids,
    read_json,
)
from app.onboarding.vibe_destination_mapping.profile_builder.profiles import (
    GeneratedAreaProfile,
)
from app.onboarding.vibe_destination_mapping.repository import get_repository
from app.onboarding.vibe_destination_mapping.utils import load_config

MODULE_DIR = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping"
BASELINE_PATH = MODULE_DIR / "data" / "reference" / "baseline_v1.json"


def _generated_profile(
    area_id: str,
    tags: dict[str, float],
    seed_note: str = "seed estimate, not from export",
) -> GeneratedAreaProfile:
    """Create one synthetic generated profile."""
    return GeneratedAreaProfile.model_validate(
        {
            "area_id": area_id,
            "name": area_id.title(),
            "district": "Test District",
            "region": "test_region",
            "latitude": 6.0,
            "longitude": 80.0,
            "tags": tags,
            "tag_support": {tag: 1 for tag in tags},
            "price_level": 2,
            "crowd_level": 3,
            "month_suitability": [0.5] * 12,
            "typical_stay_days_min": 1,
            "typical_stay_days_max": 3,
            "accessibility_score": 0.7,
            "hours_from_colombo": 4.0,
            "evidence_score": 0.5,
            "source": "mixed",
            "data_version": "2026-12-16",
            "radius_km": 10.0,
            "radius_source": "config",
            "attraction_count": 4,
            "average_distance_km": 2.0,
            "description": "Extractive description.",
            "description_source_attraction_ids": [1],
            "estimate_provenance": {
                "price_level": seed_note,
                "month_suitability": seed_note,
            },
            "estimate_evidence_label": "low",
            "estimate_evidence_score": 0.1,
            "missing_estimate_fields": [],
            "contract_ready": True,
            "source_urls": [],
            "notes": "synthetic",
        }
    )


def test_compare_area_profiles_reports_added_removed_and_strength_delta():
    generated = [
        _generated_profile("test_area", {"beach": 0.35, "hiking": 1.0})
    ]
    seed_rows = [
        {
            "area_id": "test_area",
            "tags": {"beach": 0.9, "food": 0.4},
            "evidence_score": 0.3,
        }
    ]
    comparison = compare_area_profiles(generated, seed_rows, load_config())[0]
    assert comparison.tags.added_tags == ["hiking"]
    assert comparison.tags.removed_tags == ["food"]
    assert comparison.tags.strength_delta["beach"] == pytest.approx(-0.55)
    assert comparison.tags.jaccard == pytest.approx(0.333)
    assert comparison.copied_estimate_fields == ["month_suitability", "price_level"]
    assert comparison.estimate_note == "seed estimate, not from export"
    assert comparison.generated_evidence_score == 0.5


def test_compare_shortlist_ids_uses_configured_k_values():
    config = load_config()
    row = compare_shortlist_ids(
        "synthetic",
        ["a", "b", "c", "d"],
        ["a", "x", "c", "e"],
        config,
    )
    assert row.overlap_at_3 == 2
    assert row.overlap_at_5 == 2
    assert row.changed_positions == 2


def test_baseline_profiles_parse_all_seven_stored_profiles():
    payload = read_json(BASELINE_PATH)
    rows = baseline_profiles(payload)
    assert len(rows) == 7
    assert all(isinstance(profile, PPEProfile) for _name, profile in rows)


def test_reference_baseline_is_unchanged_with_seed_backend():
    # Pinned to seed: baseline is the locked seed-based reference and this check
    # must stay deterministic/database-free regardless of runtime default backend.
    config = load_config()
    config.setdefault("data", {})["backend"] = "seed"
    payload = read_json(BASELINE_PATH)
    mapper = VibeToDestinationMapper(repository=get_repository(config))
    checks = check_reference_baseline(mapper, payload, config)
    assert len(checks) == 7
    assert all(check.unchanged for check in checks)
    assert all(check.max_total_abs_diff == 0.0 for check in checks)


def test_comparison_models_forbid_extra_fields():
    with pytest.raises(ValueError, match="Extra inputs are not permitted"):
        TagComparison.model_validate(
            {
                "area_id": "test_area",
                "jaccard": 1.0,
                "unexpected": "not allowed",
            }
        )
