"""Print B4 data comparisons for export-derived area profiles.

Task-created helper. All comparisons are descriptive only and are labelled
``DATA COMPARISON - NOT EVIDENCE``. The mapper code and seed backend are not
modified; generated profiles are supplied through a local in-memory repository.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.mapper import VibeToDestinationMapper
from app.onboarding.vibe_destination_mapping.models import DestinationProfile
from app.onboarding.vibe_destination_mapping.profile_builder.compare import (
    build_comparison,
    read_json,
)
from app.onboarding.vibe_destination_mapping.profile_builder.profiles import (
    GeneratedAreaProfile,
    to_destination_profile,
)
from app.onboarding.vibe_destination_mapping.repository import (
    ProfileRepository,
    get_repository,
)
from app.onboarding.vibe_destination_mapping.utils import load_config

MODULE_DIR = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping"
GENERATED_DIR = MODULE_DIR / "data" / "generated"
PROFILES_OUT = GENERATED_DIR / "area_profiles_from_export.json"
SEED_PATH = MODULE_DIR / "data" / "seed_destination_profiles.json"
BASELINE_PATH = MODULE_DIR / "data" / "reference" / "baseline_v1.json"
COMPARISON_OUT = GENERATED_DIR / "profile_comparison_b4.json"
REPORT_OUT = BACKEND_ROOT / "scripts" / "output" / "profile_comparison_b4_report.txt"


class GeneratedProfileRepository(ProfileRepository):
    """Read-only in-memory repository for contract-ready generated profiles."""

    def __init__(self, profiles: list[DestinationProfile]) -> None:
        """Store generated destination profiles by area_id."""
        self._profiles = list(profiles)
        self._by_id = {profile.area_id: profile for profile in self._profiles}

    def get_all(self) -> list[DestinationProfile]:
        """Return all generated profiles."""
        return list(self._profiles)

    def get(self, area_id: str) -> DestinationProfile | None:
        """Return one generated profile by area_id."""
        return self._by_id.get(area_id)

    def data_source_name(self) -> str:
        """Return the generated data source name."""
        return "generated_export"


def _write_json(path: Path, payload: Any) -> None:
    """Write UTF-8 JSON deterministically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_report() -> str:
    """Build the B4 comparison report and generated comparison JSON."""
    config = load_config()
    generated_payload = read_json(PROFILES_OUT)
    generated_raw = generated_payload.get("profiles", [])
    if not isinstance(generated_raw, list):
        raise ValueError("Generated profiles payload must contain a 'profiles' list")
    generated = [GeneratedAreaProfile.model_validate(row) for row in generated_raw]
    contract_ready = [to_destination_profile(p) for p in generated if p.contract_ready]
    skipped = len(generated) - len(contract_ready)

    seed_rows = read_json(SEED_PATH)
    baseline_payload = read_json(BASELINE_PATH)
    if not isinstance(seed_rows, list) or not isinstance(baseline_payload, dict):
        raise ValueError("Seed and baseline files have unexpected shapes")

    seed_mapper = VibeToDestinationMapper(repository=get_repository(config))
    generated_mapper = VibeToDestinationMapper(
        repository=GeneratedProfileRepository(contract_ready)
    )
    comparison = build_comparison(
        generated, seed_rows, baseline_payload, seed_mapper, generated_mapper, config
    )
    if comparison.summary is None:
        raise RuntimeError("B4 comparison produced no summary")
    summary = comparison.summary

    comparison_payload = {
        "status": "DATA COMPARISON - NOT EVIDENCE",
        "data_version": summary.data_version,
        "generated_profiles_skipped_not_contract_ready": skipped,
        "area_comparisons": [row.model_dump(mode="json") for row in comparison.areas],
        "baseline_checks": [row.model_dump(mode="json") for row in comparison.baseline_checks],
        "shortlist_comparisons": [row.model_dump(mode="json") for row in comparison.shortlists],
        "summary": summary.model_dump(mode="json"),
    }
    _write_json(COMPARISON_OUT, comparison_payload)

    lines = [
        "DATA COMPARISON - NOT EVIDENCE",
        f"data_version={summary.data_version}",
        f"areas_compared={summary.total_areas}",
        f"areas_with_tag_changes={summary.areas_with_tag_changes}",
        f"mean_tag_jaccard={summary.mean_tag_jaccard:.3f}",
        f"baseline_profiles_unchanged={summary.baseline_profiles_unchanged}/{summary.baseline_profiles_total}",
        f"generated_profiles_skipped_not_contract_ready={skipped}",
        f"evidence_policy={summary.evidence_policy}",
        "copied_estimate_fields=" + ", ".join(summary.copied_estimate_fields),
        "",
        "Baseline regression (seed backend, contract check only):",
        "| profile | unchanged | max_total_abs_diff |",
        "|---|---|---:|",
    ]
    for check in comparison.baseline_checks:
        lines.append(
            f"| {check.name} | {'yes' if check.unchanged else 'NO'} | "
            f"{check.max_total_abs_diff:.6f} |"
        )

    lines.extend(
        [
            "",
            "Seed-vs-generated shortlists (descriptive only):",
            "| profile | overlap@3 | overlap@5 | changed_positions |",
            "|---|---:|---:|---:|",
        ]
    )
    for row in comparison.shortlists:
        lines.append(
            f"| {row.name} | {row.overlap_at_3} | {row.overlap_at_5} | {row.changed_positions} |"
        )

    lines.extend(
        [
            "",
            "Area tag comparison:",
            "| area | seed_tags | generated_tags | added | removed | jaccard | seed_evidence | generated_evidence | copied_estimates |",
            "|---|---:|---:|---|---|---:|---:|---:|---:|",
        ]
    )
    for area in comparison.areas:
        seed_evidence = (
            "-" if area.seed_evidence_score is None else f"{area.seed_evidence_score:.3f}"
        )
        lines.append(
            f"| {area.area_id} | {len(area.tags.seed_tags)} | "
            f"{len(area.tags.generated_tags)} | {','.join(area.tags.added_tags) or '-'} | "
            f"{','.join(area.tags.removed_tags) or '-'} | {area.tags.jaccard:.3f} | "
            f"{seed_evidence} | {area.generated_evidence_score:.3f} | "
            f"{len(area.copied_estimate_fields)} |"
        )

    lines.extend(
        [
            "",
            "Interpretation guards:",
            "- Numeric and seasonal estimates were copied from seed profiles; they are not independent export evidence.",
            "- Generated evidence_score comes only from assigned attraction count.",
            "- Seed baseline matching checks contract stability, not recommendation quality.",
            "- Shortlist differences are descriptive; no scoring, filtering, or repository behaviour was changed.",
            "",
            f"Generated comparison JSON: {COMPARISON_OUT}",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    """Print and save the B4 comparison report."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    report = build_report()
    print(report, end="")
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
