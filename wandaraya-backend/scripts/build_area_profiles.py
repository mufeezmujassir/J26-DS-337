"""Build area profiles from the raw export and print a short report.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.profile_builder.profiles import (
    build_area_profiles,
    to_destination_profile,
)
from app.onboarding.vibe_destination_mapping.utils import load_config

MODULE_DIR = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping"
RAW_PATH = BACKEND_ROOT / "data_raw" / "attractions.json"
AREAS_PATH = MODULE_DIR / "data" / "area_definitions.json"
TAG_MAP_PATH = MODULE_DIR / "data" / "tag_mapping.json"
KEYWORDS_PATH = MODULE_DIR / "data" / "tag_keywords.json"
SEED_PATH = MODULE_DIR / "data" / "seed_destination_profiles.json"
GENERATED_DIR = MODULE_DIR / "data" / "generated"
PROFILES_OUT = GENERATED_DIR / "area_profiles_from_export.json"
MAPPING_OUT = GENERATED_DIR / "area_attraction_map.json"
REPORT_OUT = BACKEND_ROOT / "scripts" / "output" / "area_profiles_build_report.txt"


def _write_json(path: Path, payload: object) -> None:
    """Write UTF-8 JSON deterministically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_report() -> str:
    """Build generated outputs and return the Build report text."""
    config = load_config()
    result = build_area_profiles(
        RAW_PATH, AREAS_PATH, TAG_MAP_PATH, KEYWORDS_PATH, SEED_PATH, config
    )
    if result.summary is None:
        raise RuntimeError("Build builder produced no summary")

    contract_valid = 0
    for profile in result.profiles:
        if profile.contract_ready:
            to_destination_profile(profile)
            contract_valid += 1

    profiles_payload = {
        "status": "BUILT FROM EXPORT - DRAFT, NEEDS EXPERT REVIEW",
        "built_from_export": True,
        "data_version": result.summary.data_version,
        "radius_source": result.summary.radius_source,
        "profiles": [p.model_dump(mode="json") for p in result.profiles],
        "summary": result.summary.model_dump(mode="json"),
    }
    mapping_payload = {
        "status": "BUILT FROM EXPORT - DRAFT, NEEDS EXPERT REVIEW",
        "built_from_export": True,
        "data_version": result.summary.data_version,
        "radius_source": result.summary.radius_source,
        "mappings": [m.model_dump(mode="json") for m in result.mappings],
    }
    _write_json(PROFILES_OUT, profiles_payload)
    _write_json(MAPPING_OUT, mapping_payload)

    lines = [
        f"BUILT FROM EXPORT - DATA VERSION {result.summary.data_version}",
        f"radius_source={result.summary.radius_source}",
        f"profiles={result.summary.total_areas}",
        f"contract_valid_profiles={contract_valid}",
        f"assigned_attractions={result.summary.total_assigned_attractions}",
        f"unassigned_attractions={result.summary.total_unassigned_attractions}",
        f"areas_with_seed_estimates={result.summary.areas_with_seed_estimates}",
        f"areas_with_missing_estimates={result.summary.areas_with_missing_estimates}",
        f"keyword_rules={result.summary.tag_rule_count}",
        "",
        "| area_id | attractions | evidence_score | radius_km | avg_km | data_share | tag_prov (data/blend/prior) | top_tags | estimates |",
        "|---|---:|---:|---:|---:|---:|---|---|---|",
    ]
    for profile in result.profiles:
        top_tags = ", ".join(
            f"{tag}={strength}"
            for tag, strength in sorted(
                profile.tags.items(), key=lambda kv: (-kv[1], kv[0])
            )[:4]
        ) or "(none)"
        estimate_status = (
            "seed copied" if not profile.missing_estimate_fields else "NULL (no seed)"
        )
        avg_km = "-" if profile.average_distance_km is None else f"{profile.average_distance_km:.3f}"
        prov = profile.tag_provenance or {}
        prov_counts = {
            "data": sum(1 for v in prov.values() if v == "data"),
            "blend": sum(1 for v in prov.values() if v == "blend"),
            "prior": sum(1 for v in prov.values() if v == "prior"),
        }
        prov_str = f"{prov_counts['data']}/{prov_counts['blend']}/{prov_counts['prior']}"
        lines.append(
            f"| {profile.area_id} | {profile.attraction_count} | "
            f"{profile.evidence_score:.3f} | {profile.radius_km:.1f} | {avg_km} | "
            f"{profile.data_share:.3f} | {prov_str} | "
            f"{top_tags} | {estimate_status} |"
        )

    few = [p for p in result.profiles if p.attraction_count < 5]
    lines.extend(["", "Areas with fewer than 5 assigned attractions:"])
    if few:
        for profile in few:
            lines.append(f"- {profile.area_id}: {profile.attraction_count}")
    else:
        lines.append("- none")

    estimate_cfg = config.get("profile_builder", {}).get("estimates", {}) or {}
    lines.extend(
        [
            "",
            f"seed_estimate_note={estimate_cfg.get('seed_note', 'seed estimate, not from export')}",
            f"estimate_evidence_label={result.profiles[0].estimate_evidence_label if result.profiles else 'n/a'}",
            "Non-derivable estimates copied from seed are marked low evidence; "
            "NULL fields carry an explicit note and are not contract-ready.",
            "data_share = sum(w*data_tag)/sum(final_tag) over tags; tag_data_share = per-tag w = support/(support+k) (effective support; tags failing min-support count as 0).",
            "provenance: prior when no effective support; data when w >= tag_prior.data_min_weight; else blend.",
            "",
            "Generated files:",
            f"- {PROFILES_OUT}",
            f"- {MAPPING_OUT}",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    """Print and save the Build report."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    report = build_report()
    print(report, end="")
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
