"""Tests for contract-ready export.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.models import DestinationProfile
from scripts.export_contract_ready_profiles import build_report


def _generated_profile(*, area_id: str, contract_ready: bool) -> dict:
    return {
        "area_id": area_id,
        "name": area_id.title(),
        "district": "Test District",
        "region": "test_region",
        "latitude": 6.0,
        "longitude": 80.0,
        "tags": {"scenic": 1.0},
        "tag_support": {"scenic": 1},
        "price_level": 2 if contract_ready else None,
        "crowd_level": 3 if contract_ready else None,
        "month_suitability": [0.5] * 12 if contract_ready else None,
        "typical_stay_days_min": 1 if contract_ready else None,
        "typical_stay_days_max": 2 if contract_ready else None,
        "accessibility_score": 0.7 if contract_ready else None,
        "hours_from_colombo": 4.0 if contract_ready else None,
        "evidence_score": 0.2,
        "source": "mixed",
        "data_version": "2026-12-16",
        "radius_km": 10.0,
        "radius_source": "config",
        "attraction_count": 1,
        "average_distance_km": 1.0,
        "description": "Extractive description.",
        "description_source_attraction_ids": [1],
        "estimate_provenance": {
            "price_level": "seed estimate, not from export" if contract_ready else "NULL: no seed entry; not derivable from export"
        },
        "estimate_evidence_label": "low",
        "estimate_evidence_score": 0.1,
        "missing_estimate_fields": [] if contract_ready else ["price_level"],
        "contract_ready": contract_ready,
        "source_urls": ["https://example.invalid/source"],
        "notes": "synthetic",
    }


def test_export_writes_only_contract_ready_profiles(tmp_path: Path):
    input_path = tmp_path / "generated.json"
    output_path = tmp_path / "contract.json"
    payload = {
        "profiles": [
            _generated_profile(area_id="ready_area", contract_ready=True),
            _generated_profile(area_id="missing_area", contract_ready=False),
        ]
    }
    input_path.write_text(json.dumps(payload), encoding="utf-8")

    report = build_report(input_path=input_path, output_path=output_path)

    exported = json.loads(output_path.read_text(encoding="utf-8"))
    assert len(exported) == 1
    assert exported[0]["area_id"] == "ready_area"
    assert DestinationProfile.model_validate(exported[0]).area_id == "ready_area"
    assert "source_urls" not in exported[0]
    assert "contract_ready_exported=1" in report
    assert "skipped_not_contract_ready=1" in report
