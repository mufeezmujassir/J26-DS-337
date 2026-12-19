"""Verify loaded destination profiles against generated JSON (read-only).

Safety rules:
- DATABASE_URL is read from the process environment only (never .env, never logged).
- Read-only: SELECT queries only.
- After connecting, current_database() must be in profile_builder.loader.allowed_databases.
- Checks that expected tables/columns exist before comparing.

Compares DB rows with generated JSON files (counts and field-by-field), then runs
the 7 reference profiles through the real mapper with PostgresProfileRepository and
an in-memory generated repository. Prints PASS or differences.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.mapper import VibeToDestinationMapper
from app.onboarding.vibe_destination_mapping.models import DestinationProfile
from app.onboarding.vibe_destination_mapping.repository import PostgresProfileRepository
from app.onboarding.vibe_destination_mapping.utils import load_config

from scripts.load_destination_profiles import (
    AREA_MAP_TABLE,
    DEST_GENERATED_TABLE,
    DEST_PROFILES_TABLE,
    _check_allowed_database,
    _check_tables_and_columns,
    _connect,
    _get_database_url_from_env,
    _normalize_database_url,
    load_inputs,
    normalize_mapping_defaults,
)

MODULE_DIR = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping"
GENERATED_DIR = MODULE_DIR / "data" / "generated"
REFERENCE_BASELINE_PATH = MODULE_DIR / "data" / "reference" / "baseline_v1.json"

PROFILE_COMPARE_FIELDS = [
    "area_id", "name", "district", "region", "latitude", "longitude", "tags",
    "price_level", "crowd_level", "month_suitability", "typical_stay_days_min",
    "typical_stay_days_max", "accessibility_score", "hours_from_colombo",
    "evidence_score", "source", "notes", "data_version",
]
GENERATED_COMPARE_FIELDS = [
    "area_id", "data_version", "radius_km", "radius_source", "attraction_count",
    "average_distance_km", "description", "description_source_attraction_ids",
    "tag_support", "estimate_provenance", "estimate_evidence_label",
    "estimate_evidence_score", "missing_estimate_fields", "contract_ready",
    "source_urls", "built_from_export",
]
MAPPING_COMPARE_FIELDS = [
    "area_id", "attraction_id", "distance_km", "is_duplicate_name", "assignment_status", "data_version",
]


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _normalize_value(value: Any) -> Any:
    if isinstance(value, float):
        # Normalize float representation for stable comparison.
        return round(value, 10)
    if isinstance(value, dict):
        return {str(k): _normalize_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalize_value(v) for v in value]
    return value


def _values_equal(a: Any, b: Any) -> bool:
    return _normalize_value(a) == _normalize_value(b)


def compare_rows(expected_rows: list[dict[str, Any]], actual_rows: list[dict[str, Any]], key: str, fields: list[str]) -> list[str]:
    diffs: list[str] = []
    expected = {str(r[key]): r for r in expected_rows}
    actual = {str(r[key]): r for r in actual_rows}
    if len(expected_rows) != len(actual_rows):
        diffs.append(f"count mismatch: expected={len(expected_rows)} actual={len(actual_rows)}")
    missing = sorted(set(expected.keys()) - set(actual.keys()))
    extra = sorted(set(actual.keys()) - set(expected.keys()))
    if missing:
        diffs.append(f"missing keys: {missing}")
    if extra:
        diffs.append(f"extra keys: {extra}")
    for k in sorted(set(expected.keys()) & set(actual.keys())):
        for field in fields:
            if not _values_equal(expected[k].get(field), actual[k].get(field)):
                diffs.append(f"{k}.{field}: expected={expected[k].get(field)!r} actual={actual[k].get(field)!r}")
    return diffs


def compare_mappings(expected_rows: list[dict[str, Any]], actual_rows: list[dict[str, Any]]) -> list[str]:
    def key(r: dict[str, Any]) -> str:
        return f"{r.get('area_id')}::{r.get('attraction_id')}"
    return compare_rows(expected_rows, actual_rows, key="__key__", fields=MAPPING_COMPARE_FIELDS) if False else _compare_by_composite(
        expected_rows, actual_rows, ("area_id", "attraction_id"), MAPPING_COMPARE_FIELDS
    )


def _compare_by_composite(expected_rows: list[dict[str, Any]], actual_rows: list[dict[str, Any]], key_fields: tuple[str, ...], fields: list[str]) -> list[str]:
    diffs: list[str] = []
    def k(r: dict[str, Any]) -> tuple[str, ...]:
        return tuple(str(r.get(f)) for f in key_fields)
    expected = {k(r): r for r in expected_rows}
    actual = {k(r): r for r in actual_rows}
    if len(expected_rows) != len(actual_rows):
        diffs.append(f"count mismatch: expected={len(expected_rows)} actual={len(actual_rows)}")
    missing = sorted(set(expected.keys()) - set(actual.keys()))
    extra = sorted(set(actual.keys()) - set(expected.keys()))
    if missing:
        diffs.append(f"missing keys: {missing[:20]}{' ...' if len(missing) > 20 else ''}")
    if extra:
        diffs.append(f"extra keys: {extra[:20]}{' ...' if len(extra) > 20 else ''}")
    for key in sorted(set(expected.keys()) & set(actual.keys())):
        for field in fields:
            if not _values_equal(expected[key].get(field), actual[key].get(field)):
                diffs.append(
                    f"{key}.{field}: expected={expected[key].get(field)!r} actual={actual[key].get(field)!r}"
                )
    return diffs


class _InMemoryProfileRepository:
    def __init__(self, profiles: list[DestinationProfile], name: str = "generated_in_memory") -> None:
        self._profiles = list(profiles)
        self._name = name

    def get_all(self) -> list[DestinationProfile]:
        return list(self._profiles)

    def get(self, area_id: str) -> DestinationProfile | None:
        for p in self._profiles:
            if p.area_id == area_id:
                return p
        return None

    def data_source_name(self) -> str:
        return self._name


def _profile_as_compare_row(profile: dict[str, Any]) -> dict[str, Any]:
    return {field: profile.get(field) for field in PROFILE_COMPARE_FIELDS}


def _generated_as_compare_row(row: dict[str, Any]) -> dict[str, Any]:
    out = {field: row.get(field) for field in GENERATED_COMPARE_FIELDS}
    # JSON may omit built_from_export; loader writes True.
    if out.get("built_from_export") is None:
        out["built_from_export"] = True
    return out


def _mapping_as_compare_row(row: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_mapping_defaults(row)
    return {field: normalized.get(field) for field in MAPPING_COMPARE_FIELDS}


def fetch_db_state(conn) -> dict[str, list[dict[str, Any]]]:
    state: dict[str, list[dict[str, Any]]] = {}
    with conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {DEST_PROFILES_TABLE} ORDER BY area_id")
        state[DEST_PROFILES_TABLE] = [dict(r) for r in cur.fetchall()]
        cur.execute(f"SELECT * FROM {DEST_GENERATED_TABLE} ORDER BY area_id")
        state[DEST_GENERATED_TABLE] = [dict(r) for r in cur.fetchall()]
        cur.execute(f"SELECT * FROM {AREA_MAP_TABLE} ORDER BY area_id, attraction_id")
        state[AREA_MAP_TABLE] = [dict(r) for r in cur.fetchall()]
    return state


def compare_db_to_json(db_state: dict[str, list[dict[str, Any]]], inputs: dict[str, Any]) -> dict[str, list[str]]:
    contract_rows = [_profile_as_compare_row({**r, "data_version": inputs["generated_rows"][i].get("data_version")})
                     for i, r in enumerate(inputs["contract_rows"])]
    # data_version in destination_profiles comes from generated row; build expected rows by area_id.
    gen_by_area = {str(r["area_id"]): r for r in inputs["generated_rows"]}
    expected_profiles = []
    for r in inputs["contract_rows"]:
        row = dict(r)
        row["data_version"] = gen_by_area[str(r["area_id"])]["data_version"]
        expected_profiles.append(_profile_as_compare_row(row))

    expected_generated = [_generated_as_compare_row(r) for r in inputs["generated_rows"]]
    expected_mappings = [_mapping_as_compare_row(r) for r in inputs["assigned_mappings"]]

    actual_profiles = [_profile_as_compare_row(r) for r in db_state[DEST_PROFILES_TABLE]]
    actual_generated = [_generated_as_compare_row(r) for r in db_state[DEST_GENERATED_TABLE]]
    actual_mappings = [_mapping_as_compare_row(r) for r in db_state[AREA_MAP_TABLE]]

    return {
        DEST_PROFILES_TABLE: compare_rows(expected_profiles, actual_profiles, "area_id", PROFILE_COMPARE_FIELDS),
        DEST_GENERATED_TABLE: compare_rows(expected_generated, actual_generated, "area_id", GENERATED_COMPARE_FIELDS),
        AREA_MAP_TABLE: _compare_by_composite(expected_mappings, actual_mappings, ("area_id", "attraction_id"), MAPPING_COMPARE_FIELDS),
    }


def _mapper_shortlist(mapper: VibeToDestinationMapper, profile_input: dict[str, Any]) -> list[dict[str, Any]]:
    result = mapper.map_to_destinations(profile_input)
    items = list(getattr(result, "items", []) or [])
    out = []
    for it in items:
        out.append({
            "area_id": it.area_id,
            "score": round(float(it.score), 10),
            "rank": it.rank,
            "role": it.role,
            "selection_reason": it.selection_reason,
        })
    return out


def compare_mapper_shortlists(
    reference_profiles: list[dict[str, Any]],
    db_repo: Any,
    generated_contract_rows: list[dict[str, Any]],
) -> list[str]:
    generated_profiles = [DestinationProfile(**row) for row in generated_contract_rows]
    mem_repo = _InMemoryProfileRepository(generated_profiles)
    db_mapper = VibeToDestinationMapper(repository=db_repo)
    mem_mapper = VibeToDestinationMapper(repository=mem_repo)
    diffs: list[str] = []
    for ref in reference_profiles:
        name = ref.get("name") or "<unnamed>"
        profile_input = ref.get("profile") or {}
        db_list = _mapper_shortlist(db_mapper, profile_input)
        mem_list = _mapper_shortlist(mem_mapper, profile_input)
        if db_list != mem_list:
            diffs.append(f"{name}: shortlist differs")
            # compact detail
            db_ids = [x["area_id"] for x in db_list]
            mem_ids = [x["area_id"] for x in mem_list]
            if db_ids != mem_ids:
                diffs.append(f"  db_ids={db_ids}")
                diffs.append(f"  mem_ids={mem_ids}")
            else:
                for i, (a, b) in enumerate(zip(db_list, mem_list)):
                    if a != b:
                        diffs.append(f"  rank={i+1} db={a} mem={b}")
    return diffs


def run_verify(contract_path: Path, generated_profiles_path: Path, area_map_path: Path, reference_baseline_path: Path = REFERENCE_BASELINE_PATH) -> dict[str, Any]:
    config = load_config()
    inputs = load_inputs(contract_path, generated_profiles_path, area_map_path)
    reference = _load_json(reference_baseline_path)
    reference_profiles = reference.get("profiles") or []
    if len(reference_profiles) != 7:
        # still run, but report clearly
        pass

    database_url = _get_database_url_from_env()
    with _connect(database_url) as conn:
        db_name = _check_allowed_database(conn, config)
        _check_tables_and_columns(conn)
        db_state = fetch_db_state(conn)

        db_repo = PostgresProfileRepository(database_url=database_url)
        shortlist_diffs = compare_mapper_shortlists(reference_profiles, db_repo, inputs["contract_rows"])

    row_diffs = compare_db_to_json(db_state, inputs)
    return {
        "database": db_name,
        "row_diffs": row_diffs,
        "shortlist_diffs": shortlist_diffs,
        "reference_profile_count": len(reference_profiles),
    }


def format_report(result: dict[str, Any]) -> str:
    lines = [
        "VERIFY LOADED DESTINATION PROFILES (read-only)",
        f"database={result['database']}",
        f"reference_profiles={result['reference_profile_count']}",
        "",
    ]
    any_diff = False
    for table, diffs in result["row_diffs"].items():
        if diffs:
            any_diff = True
            lines.append(f"[DIFF] {table}: {len(diffs)} difference(s)")
            for d in diffs[:50]:
                lines.append(f"  - {d}")
            if len(diffs) > 50:
                lines.append(f"  - ... {len(diffs)-50} more")
        else:
            lines.append(f"[OK] {table}: matches JSON")

    if result["shortlist_diffs"]:
        any_diff = True
        lines.append(f"[DIFF] mapper shortlists: {len(result['shortlist_diffs'])} difference(s)")
        for d in result["shortlist_diffs"][:100]:
            lines.append(f"  - {d}")
    else:
        lines.append("[OK] mapper shortlists: identical for reference profiles (PostgresProfileRepository vs in-memory generated repository)")

    lines.append("")
    lines.append("PASS" if not any_diff else "FAIL")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify loaded destination profiles (read-only).")
    parser.add_argument("--contract", default=str(GENERATED_DIR / "destination_profiles_contract_ready.json"))
    parser.add_argument("--generated-profiles", default=str(GENERATED_DIR / "area_profiles_from_export.json"))
    parser.add_argument("--area-map", default=str(GENERATED_DIR / "area_attraction_map.json"))
    parser.add_argument("--reference-baseline", default=str(REFERENCE_BASELINE_PATH))
    args = parser.parse_args(argv)

    result = run_verify(Path(args.contract), Path(args.generated_profiles), Path(args.area_map), Path(args.reference_baseline))
    print(format_report(result))
    return 0 if not result["row_diffs"][DEST_PROFILES_TABLE] and not result["row_diffs"][DEST_GENERATED_TABLE] and not result["row_diffs"][AREA_MAP_TABLE] and not result["shortlist_diffs"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
