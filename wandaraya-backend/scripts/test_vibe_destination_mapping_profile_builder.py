"""tests for loader/clean/assign with a small synthetic fixture.
No network and no real raw data are used.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.profile_builder.assign import assign_attractions
from app.onboarding.vibe_destination_mapping.profile_builder.loader import load_attractions
from app.onboarding.vibe_destination_mapping.utils import load_config


SYNTHETIC_ROWS = [
    {"attraction_id": 1, "name": "Ella Falls", "latitude": 6.856, "longitude": 81.063, "city": "Ella", "district": "Badulla", "description": "A long description.", "activity_details_json": "[]", "opening_hours_json": "{}"},
    {"attraction_id": 2, "name": "Ella Falls", "latitude": 6.857, "longitude": 81.064, "city": "Ella", "district": "Badulla", "description": "Duplicate name, different coordinates.", "activity_details_json": "", "opening_hours_json": ""},
    {"attraction_id": 3, "name": "Ella Falls", "latitude": 6.856, "longitude": 81.063, "city": "Ella", "district": "Badulla", "description": "Exact duplicate."},
    {"attraction_id": 4, "name": "Kandy Temple", "latitude": 7.294, "longitude": 80.641, "city": "Kandy", "district": "Kandy", "description": "Temple.", "activity_details_json": "[broken"},
    {"attraction_id": 5, "name": "Pattipola Railway station", "latitude": 6.858, "longitude": 81.065, "city": "Ella", "district": "Badulla", "description": "Historic railway station.", "categories": "Heritage"},
    {"attraction_id": 6, "name": "Colombo Bus Stand", "latitude": 6.93, "longitude": 79.85, "city": "Colombo", "district": "Colombo", "description": "Transit point."},
    {"attraction_id": 7, "name": "Colombo Travel Agency", "latitude": 6.94, "longitude": 79.86, "city": "Colombo", "district": "Colombo", "description": "Office."},
    {"attraction_id": 8, "name": "Village Junction", "latitude": 6.95, "longitude": 79.87, "city": "Colombo", "district": "Colombo", "description": "Road junction."},
    {"attraction_id": 9, "name": "Community Bank", "latitude": 6.96, "longitude": 79.88, "city": "Colombo", "district": "Colombo", "description": "Bank building."},
    {"attraction_id": 10, "name": "Far Waterfall", "latitude": 9.0, "longitude": 80.0, "city": "Vavuniya", "district": "Vavuniya", "description": "Far away.", "latitude_raw": "bad"},
    {"attraction_id": 11, "name": "Missing Coords", "city": "Kandy", "district": "Kandy", "description": "No coordinates."},
    {"attraction_id": 12, "name": "Galle Fort", "latitude": 6.027, "longitude": 80.218, "city": "Galle", "district": "Galle", "description": "Fort.", "vibe_tags_json": '["Heritage"]'},
]


SYNTHETIC_AREAS = [
    {"area_id": "ella", "centre_latitude": 6.856, "centre_longitude": 81.063, "radius_km": 10.0, "districts": ["Badulla"], "cities": ["Ella"]},
    {"area_id": "kandy", "centre_latitude": 7.294, "centre_longitude": 80.641, "radius_km": 10.0, "districts": ["Kandy"], "cities": ["Kandy"]},
    {"area_id": "galle", "centre_latitude": 6.027, "centre_longitude": 80.218, "radius_km": 10.0, "districts": ["Galle"], "cities": ["Galle"]},
]


def _write_fixture(tmp_path: Path) -> Path:
    path = tmp_path / "attractions.json"
    path.write_text(json.dumps(SYNTHETIC_ROWS), encoding="utf-8")
    return path


def test_loader_filters_junk_but_keeps_railway_station(tmp_path):
    config = load_config()
    loaded = load_attractions(_write_fixture(tmp_path), config)
    names = {row["name"] for row in loaded.records}
    assert "Pattipola Railway station" in names
    assert "Colombo Bus Stand" not in names
    assert "Colombo Travel Agency" not in names
    assert "Village Junction" not in names
    assert "Community Bank" not in names
    assert len(loaded.summary.excluded) == 4


def test_loader_merges_exact_duplicates_and_flags_same_name_different_coords(tmp_path):
    loaded = load_attractions(_write_fixture(tmp_path), load_config())
    ella_rows = [r for r in loaded.records if r["name"] == "Ella Falls"]
    assert len(ella_rows) == 2
    assert all(r["_duplicate_name_flag"] for r in ella_rows)
    assert len(loaded.summary.merged) == 1


def test_loader_parses_json_fields_and_warns_on_malformed_json(tmp_path):
    loaded = load_attractions(_write_fixture(tmp_path), load_config())
    kandy = next(r for r in loaded.records if r["attraction_id"] == 4)
    galle = next(r for r in loaded.records if r["attraction_id"] == 12)
    assert kandy["_parsed_json_fields"]["activity_details_json"] is None
    assert galle["_parsed_json_fields"]["vibe_tags_json"] == ["Heritage"]
    assert any("malformed JSON" in w for w in loaded.summary.parse_warnings)


def test_assignment_uses_coordinates_with_district_city_tie_break(tmp_path):
    loaded = load_attractions(_write_fixture(tmp_path), load_config())
    result = assign_attractions(loaded.records, SYNTHETIC_AREAS, load_config())
    by_id = {a.attraction_id: a for a in result.assignments}
    assert by_id[1].area_id == "ella"
    assert by_id[5].area_id == "ella"  # railway station assigned normally
    assert by_id[11].area_id is None
    assert result.summary.unassigned >= 2
    assert result.summary.per_area["ella"] >= 3


def test_assignment_does_not_use_name_matching():
    rows = [
        {
            "attraction_id": 99,
            "name": "Ella",
            "latitude": 7.294,
            "longitude": 80.641,
            "city": "Kandy",
            "district": "Kandy",
            "description": "",
        }
    ]
    result = assign_attractions(rows, SYNTHETIC_AREAS, load_config())
    assert result.assignments[0].area_id == "kandy"
