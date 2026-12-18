"""Pipeline verify readiness verification for the vibe destination mapping pipeline.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.mapper import VibeToDestinationMapper
from app.onboarding.vibe_destination_mapping.models import DestinationProfile
from app.onboarding.vibe_destination_mapping.profile_builder.compare import (
    check_reference_baseline,
    read_json,
)
from app.onboarding.vibe_destination_mapping.profile_builder.profiles import (
    GeneratedAreaProfile,
    to_destination_profile,
)
from app.onboarding.vibe_destination_mapping.repository import get_repository
from app.onboarding.vibe_destination_mapping.utils import load_config

MODULE_DIR = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping"
GENERATED = MODULE_DIR / "data" / "generated" / "area_profiles_from_export.json"
CONTRACT = MODULE_DIR / "data" / "generated" / "destination_profiles_contract_ready.json"
BASELINE = MODULE_DIR / "data" / "reference" / "baseline_v1.json"
REPORT_OUT = BACKEND_ROOT / "scripts" / "output" / "pipeline_verify_report.txt"


def build_report() -> str:
    """Run local readiness checks and return a report."""
    # Pinned to seed: deterministic/database-free local check regardless of runtime default.
    config = load_config()
    config.setdefault("data", {})["backend"] = "seed"
    generated_payload = read_json(GENERATED)
    generated_rows = generated_payload.get("profiles", [])
    generated = [GeneratedAreaProfile.model_validate(row) for row in generated_rows]
    contract_ready = [p for p in generated if p.contract_ready]
    for profile in contract_ready:
        to_destination_profile(profile)

    contract_payload = read_json(CONTRACT)
    if not isinstance(contract_payload, list):
        raise ValueError("Contract export must be a JSON list")
    contract_models = [DestinationProfile.model_validate(row) for row in contract_payload]

    baseline_payload = read_json(BASELINE)
    mapper = VibeToDestinationMapper(repository=get_repository(config))
    checks = check_reference_baseline(mapper, baseline_payload, config)

    lines = [
        "PIPELINE VERIFY - LOCAL READ-ONLY",
        f"data_version={config.get('profile_builder', {}).get('data_version')}",
        f"generated_profiles={len(generated)}",
        f"generated_contract_ready={len(contract_ready)}",
        f"contract_export_profiles={len(contract_models)}",
        f"baseline_profiles_unchanged={sum(1 for c in checks if c.unchanged)}/{len(checks)}",
        f"radius_source={config.get('profile_builder', {}).get('area_radii_km') is not None}",
        "status=OK",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    """Print and save the Pipeline verify report."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    report = build_report()
    print(report, end="")
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
