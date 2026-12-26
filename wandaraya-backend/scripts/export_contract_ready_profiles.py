"""Export contract-ready generated area profiles as DestinationProfile JSON.

Task-created helper. Output is written to gitignored generated/output locations.
This does not change mapper behavior; it only converts B3 generated profiles that
are already contract-ready.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.profile_builder.compare import read_json
from app.onboarding.vibe_destination_mapping.profile_builder.profiles import (
    GeneratedAreaProfile,
    to_destination_profile,
)

MODULE_DIR = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping"
GENERATED_DIR = MODULE_DIR / "data" / "generated"
PROFILES_IN = GENERATED_DIR / "area_profiles_from_export.json"
CONTRACT_OUT = GENERATED_DIR / "destination_profiles_contract_ready.json"
REPORT_OUT = BACKEND_ROOT / "scripts" / "output" / "export_contract_ready_profiles_report.txt"


def _write_json(path: Path, payload: object) -> None:
    """Write UTF-8 JSON deterministically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_report(input_path: Path = PROFILES_IN, output_path: Path = CONTRACT_OUT) -> str:
    """Convert contract-ready generated profiles and return a report."""
    payload = read_json(input_path)
    rows = payload.get("profiles", [])
    if not isinstance(rows, list):
        raise ValueError("Generated profiles payload must contain a 'profiles' list")

    generated = [GeneratedAreaProfile.model_validate(row) for row in rows]
    contract_profiles = []
    skipped: list[str] = []
    for profile in generated:
        if not profile.contract_ready:
            skipped.append(profile.area_id)
            continue
        contract_profiles.append(to_destination_profile(profile).model_dump(mode="json"))

    _write_json(output_path, contract_profiles)

    lines = [
        "BUILT FROM EXPORT - CONTRACT EXPORT",
        f"generated_profiles={len(generated)}",
        f"contract_ready_exported={len(contract_profiles)}",
        f"skipped_not_contract_ready={len(skipped)}",
        "skipped_area_ids=" + (", ".join(skipped) if skipped else "(none)"),
        "",
        "Output:",
        f"- {output_path}",
        "",
        "Notes:",
        "- Export contains only DestinationProfile contract fields.",
        "- Copied seed estimates remain marked in generated source notes/provenance, not in contract fields.",
        "- Use only with explicit review; generated data is draft.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    """Print and save the Export export report."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    report = build_report()
    print(report, end="")
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
