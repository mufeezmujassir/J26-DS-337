"""B7 local readiness verification test.

Read-only; uses local generated artifacts and seed baseline already in repo.
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from scripts.verify_vibe_destination_mapping_pipeline import build_report


def test_b7_pipeline_verify_report_is_ok():
    report = build_report()
    assert "PIPELINE VERIFY - LOCAL READ-ONLY" in report
    assert "generated_profiles=20" in report
    assert "generated_contract_ready=20" in report
    assert "contract_export_profiles=20" in report
    assert "baseline_profiles_unchanged=7/7" in report
    assert "status=OK" in report
