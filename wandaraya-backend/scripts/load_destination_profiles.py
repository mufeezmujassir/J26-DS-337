"""Load generated destination profiles into Postgres.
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

from app.onboarding.vibe_destination_mapping.utils import load_config

MODULE_DIR = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping"
GENERATED_DIR = MODULE_DIR / "data" / "generated"
CONTRACT_PATH = GENERATED_DIR / "destination_profiles_contract_ready.json"
GENERATED_PROFILES_PATH = GENERATED_DIR / "area_profiles_from_export.json"
AREA_MAP_PATH = GENERATED_DIR / "area_attraction_map.json"

DEST_PROFILES_TABLE = "destination_profiles"
DEST_GENERATED_TABLE = "destination_profiles_generated"
AREA_MAP_TABLE = "area_attraction_map"

DEST_PROFILES_COLUMNS = {
    "area_id", "name", "district", "region", "latitude", "longitude", "tags",
    "price_level", "crowd_level", "month_suitability", "typical_stay_days_min",
    "typical_stay_days_max", "accessibility_score", "hours_from_colombo",
    "evidence_score", "source", "notes", "data_version", "created_at", "updated_at",
}
DEST_GENERATED_COLUMNS = {
    "area_id", "data_version", "radius_km", "radius_source", "attraction_count",
    "average_distance_km", "description", "description_source_attraction_ids",
    "tag_support", "estimate_provenance", "estimate_evidence_label",
    "estimate_evidence_score", "missing_estimate_fields", "contract_ready",
    "source_urls", "built_from_export", "created_at", "updated_at",
}
AREA_MAP_COLUMNS = {
    "area_id", "attraction_id", "distance_km", "is_duplicate_name",
    "assignment_status", "data_version", "created_at",
}

EXPECTED_TABLES = {
    DEST_PROFILES_TABLE: DEST_PROFILES_COLUMNS,
    DEST_GENERATED_TABLE: DEST_GENERATED_COLUMNS,
    AREA_MAP_TABLE: AREA_MAP_COLUMNS,
}


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _expand_area_mappings(area_map: dict[str, Any], mappings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Expand aggregated or per-row mapping JSON into per-attraction rows.
    """
    data_version = area_map.get("data_version")
    expanded: list[dict[str, Any]] = []
    for entry in mappings:
        if not isinstance(entry, dict) or not entry.get("area_id"):
            continue
        area_id = str(entry["area_id"])
        # Per-row format.
        if "attraction_id" in entry and "attraction_ids" not in entry:
            status = entry.get("status") or entry.get("assignment_status") or "assigned"
            if status != "assigned":
                continue
            expanded.append(
                {
                    "area_id": area_id,
                    "attraction_id": int(entry["attraction_id"]),
                    "distance_km": entry.get("distance_km"),
                    "is_duplicate_name": bool(entry.get("is_duplicate_name")),
                    "status": "assigned",
                    "data_version": entry.get("data_version") or data_version,
                }
            )
            continue

        # Aggregated format.
        dupes = {int(x) for x in (entry.get("duplicate_name_attraction_ids") or [])}
        for attraction_id in entry.get("attraction_ids") or []:
            aid = int(attraction_id)
            expanded.append(
                {
                    "area_id": area_id,
                    "attraction_id": aid,
                    "distance_km": entry.get("distance_km"),
                    "is_duplicate_name": aid in dupes,
                    "status": "assigned",
                    "data_version": entry.get("data_version") or data_version,
                }
            )
    # Deterministic order; dedupe by (area_id, attraction_id) keeping first.
    seen: set[tuple[str, int]] = set()
    out: list[dict[str, Any]] = []
    for row in sorted(expanded, key=lambda r: (str(r["area_id"]), int(r["attraction_id"]))):
        key = (str(row["area_id"]), int(row["attraction_id"]))
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


def load_inputs(
    contract_path: Path = CONTRACT_PATH,
    generated_profiles_path: Path = GENERATED_PROFILES_PATH,
    area_map_path: Path = AREA_MAP_PATH,
) -> dict[str, Any]:
    """Load and minimally validate generated JSON inputs."""
    for p in (contract_path, generated_profiles_path, area_map_path):
        if not p.exists():
            raise FileNotFoundError(f"Required generated file not found: {p}")

    contract = _load_json(contract_path)
    contract_rows = contract if isinstance(contract, list) else contract.get("profiles")
    if not isinstance(contract_rows, list):
        raise ValueError("Contract-ready JSON must be a list or an object with 'profiles' list")

    generated = _load_json(generated_profiles_path)
    generated_rows = generated.get("profiles") if isinstance(generated, dict) else None
    if not isinstance(generated_rows, list):
        raise ValueError("Generated area profiles JSON must contain a 'profiles' list")

    area_map = _load_json(area_map_path)
    mappings = area_map.get("mappings") if isinstance(area_map, dict) else None
    if not isinstance(mappings, list):
        raise ValueError("Area attraction map JSON must contain a 'mappings' list")

    by_area = {str(r["area_id"]): r for r in contract_rows}
    gen_by_area = {str(r["area_id"]): r for r in generated_rows}
    if set(by_area.keys()) != set(gen_by_area.keys()):
        missing_in_gen = sorted(set(by_area.keys()) - set(gen_by_area.keys()))
        missing_in_contract = sorted(set(gen_by_area.keys()) - set(by_area.keys()))
        raise ValueError(
            "Contract/generated area_id mismatch: "
            f"missing_in_generated={missing_in_gen} missing_in_contract={missing_in_contract}"
        )

    assigned_mappings = _expand_area_mappings(area_map, mappings)
    return {
        "contract_rows": [by_area[k] for k in sorted(by_area.keys())],
        "generated_rows": [gen_by_area[k] for k in sorted(gen_by_area.keys())],
        "mappings": mappings,
        "assigned_mappings": assigned_mappings,
        "contract_path": str(contract_path),
        "generated_profiles_path": str(generated_profiles_path),
        "area_map_path": str(area_map_path),
    }


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgresql+psycopg://"):
        return "postgresql://" + url[len("postgresql+psycopg://"):]
    if url.startswith("postgresql://") or url.startswith("postgres://"):
        return url
    raise ValueError(
        "Unsupported DATABASE_URL scheme; expected postgresql:// or postgresql+psycopg://"
    )


def _get_database_url_from_env() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise ValueError("DATABASE_URL is not set in the process environment")
    return _normalize_database_url(url)


def _connect(database_url: str):
    try:
        import psycopg
        from psycopg.rows import dict_row
    except ImportError as exc:  # pragma: no cover
        raise ImportError("psycopg is required for --apply database loading") from exc
    # Do not log/print the URL.
    return psycopg.connect(database_url, row_factory=dict_row)


def _check_allowed_database(conn, config: dict[str, Any]) -> str:
    allowed = (
        config.get("profile_builder", {}).get("loader", {}).get("allowed_databases", [])
    )
    allowed = [str(x) for x in allowed]
    with conn.cursor() as cur:
        cur.execute("SELECT current_database() AS db")
        row = cur.fetchone()
    db_name = str((row or {}).get("db"))
    if not allowed:
        raise ValueError("profile_builder.loader.allowed_databases is empty; refusing to write")
    if db_name not in allowed:
        raise RuntimeError(
            f"Refusing to write: connected database '{db_name}' is not in allowed_databases {allowed}"
        )
    return db_name


def _fetch_existing_columns(conn, table_name: str) -> set[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s
            """,
            (table_name,),
        )
        rows = cur.fetchall()
    return {str(r["column_name"]) for r in rows}


def _check_tables_and_columns(conn) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    missing_tables: list[str] = []
    missing_columns: dict[str, list[str]] = {}
    for table, expected in EXPECTED_TABLES.items():
        cols = _fetch_existing_columns(conn, table)
        found[table] = cols
        if not cols:
            missing_tables.append(table)
            continue
        missing = sorted(expected - cols)
        if missing:
            missing_columns[table] = missing
    if missing_tables or missing_columns:
        parts: list[str] = []
        if missing_tables:
            parts.append(f"missing tables: {missing_tables}")
        if missing_columns:
            parts.append(f"missing columns: {missing_columns}")
        raise RuntimeError("Schema check failed; " + "; ".join(parts))
    return found


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _profile_row_payload(contract_row: dict[str, Any], generated_row: dict[str, Any]) -> dict[str, Any]:
    return {
        "area_id": contract_row["area_id"],
        "name": contract_row["name"],
        "district": contract_row["district"],
        "region": contract_row["region"],
        "latitude": contract_row["latitude"],
        "longitude": contract_row["longitude"],
        "tags": _json_dump(contract_row.get("tags") or {}),
        "price_level": contract_row.get("price_level"),
        "crowd_level": contract_row.get("crowd_level"),
        "month_suitability": _json_dump(contract_row.get("month_suitability")),
        "typical_stay_days_min": contract_row.get("typical_stay_days_min"),
        "typical_stay_days_max": contract_row.get("typical_stay_days_max"),
        "accessibility_score": contract_row.get("accessibility_score"),
        "hours_from_colombo": contract_row.get("hours_from_colombo"),
        "evidence_score": contract_row.get("evidence_score"),
        "source": contract_row.get("source"),
        "notes": contract_row.get("notes"),
        "data_version": generated_row.get("data_version"),
    }


def _generated_row_payload(generated_row: dict[str, Any]) -> dict[str, Any]:
    return {
        "area_id": generated_row["area_id"],
        "data_version": generated_row["data_version"],
        "radius_km": generated_row["radius_km"],
        "radius_source": generated_row["radius_source"],
        "attraction_count": generated_row["attraction_count"],
        "average_distance_km": generated_row.get("average_distance_km"),
        "description": generated_row.get("description") or "",
        "description_source_attraction_ids": _json_dump(generated_row.get("description_source_attraction_ids") or []),
        "tag_support": _json_dump(generated_row.get("tag_support") or {}),
        "estimate_provenance": _json_dump(generated_row.get("estimate_provenance") or {}),
        "estimate_evidence_label": generated_row.get("estimate_evidence_label") or "low",
        "estimate_evidence_score": generated_row.get("estimate_evidence_score") if generated_row.get("estimate_evidence_score") is not None else 0.1,
        "missing_estimate_fields": _json_dump(generated_row.get("missing_estimate_fields") or []),
        "contract_ready": bool(generated_row.get("contract_ready")),
        "source_urls": _json_dump(generated_row.get("source_urls") or []),
        "built_from_export": True,
    }


def normalize_mapping_defaults(row: dict[str, Any]) -> dict[str, Any]:
    """Apply the shared defaults for an area-attraction map row.

    Used by both the loader and the verify script so JSON rows (which may omit
    these fields) and DB rows (which have table defaults) are treated the same:
    - assignment_status missing/empty -> 'assigned' (also reads legacy 'status')
    - is_duplicate_name missing/None -> False

    No other field is changed, so real differences still fail verification.
    """
    out = dict(row)
    status = out.get("assignment_status")
    if status is None:
        status = out.get("status")
    if status is None or status == "":
        status = "assigned"
    out["assignment_status"] = status
    if out.get("is_duplicate_name") is None:
        out["is_duplicate_name"] = False
    else:
        out["is_duplicate_name"] = bool(out["is_duplicate_name"])
    return out


def _mapping_row_payload(mapping: dict[str, Any]) -> dict[str, Any]:
    row = normalize_mapping_defaults(mapping)
    return {
        "area_id": row["area_id"],
        "attraction_id": row["attraction_id"],
        "distance_km": row.get("distance_km"),
        "is_duplicate_name": row["is_duplicate_name"],
        "assignment_status": row["assignment_status"],
        "data_version": row.get("data_version"),
    }


def _row_exists(cur, table: str, key_col: str, key_value: Any) -> bool:
    cur.execute(f"SELECT 1 FROM {table} WHERE {key_col} = %s", (key_value,))
    return cur.fetchone() is not None


def _upsert_destination_profile(cur, payload: dict[str, Any]) -> str:
    existed = _row_exists(cur, DEST_PROFILES_TABLE, "area_id", payload["area_id"])
    cur.execute(
        """
        INSERT INTO destination_profiles (
            area_id, name, district, region, latitude, longitude, tags,
            price_level, crowd_level, month_suitability, typical_stay_days_min,
            typical_stay_days_max, accessibility_score, hours_from_colombo,
            evidence_score, source, notes, data_version, updated_at
        ) VALUES (
            %(area_id)s, %(name)s, %(district)s, %(region)s, %(latitude)s, %(longitude)s, %(tags)s::jsonb,
            %(price_level)s, %(crowd_level)s, %(month_suitability)s::jsonb, %(typical_stay_days_min)s,
            %(typical_stay_days_max)s, %(accessibility_score)s, %(hours_from_colombo)s,
            %(evidence_score)s, %(source)s, %(notes)s, %(data_version)s, NOW()
        )
        ON CONFLICT (area_id) DO UPDATE SET
            name = EXCLUDED.name,
            district = EXCLUDED.district,
            region = EXCLUDED.region,
            latitude = EXCLUDED.latitude,
            longitude = EXCLUDED.longitude,
            tags = EXCLUDED.tags,
            price_level = EXCLUDED.price_level,
            crowd_level = EXCLUDED.crowd_level,
            month_suitability = EXCLUDED.month_suitability,
            typical_stay_days_min = EXCLUDED.typical_stay_days_min,
            typical_stay_days_max = EXCLUDED.typical_stay_days_max,
            accessibility_score = EXCLUDED.accessibility_score,
            hours_from_colombo = EXCLUDED.hours_from_colombo,
            evidence_score = EXCLUDED.evidence_score,
            source = EXCLUDED.source,
            notes = EXCLUDED.notes,
            data_version = EXCLUDED.data_version,
            updated_at = NOW()
        """,
        payload,
    )
    return "updated" if existed else "inserted"


def _upsert_generated_profile(cur, payload: dict[str, Any]) -> str:
    existed = _row_exists(cur, DEST_GENERATED_TABLE, "area_id", payload["area_id"])
    cur.execute(
        """
        INSERT INTO destination_profiles_generated (
            area_id, data_version, radius_km, radius_source, attraction_count,
            average_distance_km, description, description_source_attraction_ids,
            tag_support, estimate_provenance, estimate_evidence_label,
            estimate_evidence_score, missing_estimate_fields, contract_ready,
            source_urls, built_from_export, updated_at
        ) VALUES (
            %(area_id)s, %(data_version)s, %(radius_km)s, %(radius_source)s, %(attraction_count)s,
            %(average_distance_km)s, %(description)s, %(description_source_attraction_ids)s::jsonb,
            %(tag_support)s::jsonb, %(estimate_provenance)s::jsonb, %(estimate_evidence_label)s,
            %(estimate_evidence_score)s, %(missing_estimate_fields)s::jsonb, %(contract_ready)s,
            %(source_urls)s::jsonb, %(built_from_export)s, NOW()
        )
        ON CONFLICT (area_id) DO UPDATE SET
            data_version = EXCLUDED.data_version,
            radius_km = EXCLUDED.radius_km,
            radius_source = EXCLUDED.radius_source,
            attraction_count = EXCLUDED.attraction_count,
            average_distance_km = EXCLUDED.average_distance_km,
            description = EXCLUDED.description,
            description_source_attraction_ids = EXCLUDED.description_source_attraction_ids,
            tag_support = EXCLUDED.tag_support,
            estimate_provenance = EXCLUDED.estimate_provenance,
            estimate_evidence_label = EXCLUDED.estimate_evidence_label,
            estimate_evidence_score = EXCLUDED.estimate_evidence_score,
            missing_estimate_fields = EXCLUDED.missing_estimate_fields,
            contract_ready = EXCLUDED.contract_ready,
            source_urls = EXCLUDED.source_urls,
            built_from_export = EXCLUDED.built_from_export,
            updated_at = NOW()
        """,
        payload,
    )
    return "updated" if existed else "inserted"


def _replace_area_links(cur, area_id: str, mappings: list[dict[str, Any]]) -> dict[str, int]:
    cur.execute("SELECT COUNT(*) AS n FROM area_attraction_map WHERE area_id = %s", (area_id,))
    row = cur.fetchone()
    deleted = int((row or {}).get("n") or 0)
    cur.execute("DELETE FROM area_attraction_map WHERE area_id = %s", (area_id,))
    inserted = 0
    for mapping in mappings:
        payload = _mapping_row_payload(mapping)
        cur.execute(
            """
            INSERT INTO area_attraction_map (
                area_id, attraction_id, distance_km, is_duplicate_name, assignment_status, data_version
            ) VALUES (
                %(area_id)s, %(attraction_id)s, %(distance_km)s, %(is_duplicate_name)s, %(assignment_status)s, %(data_version)s
            )
            """,
            payload,
        )
        inserted += 1
    return {"deleted": deleted, "inserted": inserted}


def apply_load(inputs: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    """Apply idempotent DB load inside one transaction."""
    database_url = _get_database_url_from_env()
    contract_rows = inputs["contract_rows"]
    generated_rows = inputs["generated_rows"]
    gen_by_area = {r["area_id"]: r for r in generated_rows}
    mappings_by_area: dict[str, list[dict[str, Any]]] = {}
    for m in inputs["assigned_mappings"]:
        mappings_by_area.setdefault(str(m["area_id"]), []).append(m)
    for area_id in mappings_by_area:
        mappings_by_area[area_id].sort(key=lambda x: (int(x.get("attraction_id") or 0),))

    summary = {
        "destination_profiles": {"inserted": 0, "updated": 0},
        "destination_profiles_generated": {"inserted": 0, "updated": 0},
        "area_attraction_map": {"areas_replaced": 0, "deleted": 0, "inserted": 0},
        "database": None,
    }

    with _connect(database_url) as conn:
        db_name = _check_allowed_database(conn, config)
        summary["database"] = db_name
        _check_tables_and_columns(conn)
        try:
            with conn.transaction():
                with conn.cursor() as cur:
                    for contract_row in contract_rows:
                        area_id = str(contract_row["area_id"])
                        payload = _profile_row_payload(contract_row, gen_by_area[area_id])
                        result = _upsert_destination_profile(cur, payload)
                        summary["destination_profiles"][result] += 1

                    for generated_row in generated_rows:
                        result = _upsert_generated_profile(cur, _generated_row_payload(generated_row))
                        summary["destination_profiles_generated"][result] += 1

                    for area_id in sorted(mappings_by_area.keys()):
                        stats = _replace_area_links(cur, area_id, mappings_by_area[area_id])
                        summary["area_attraction_map"]["areas_replaced"] += 1
                        summary["area_attraction_map"]["deleted"] += stats["deleted"]
                        summary["area_attraction_map"]["inserted"] += stats["inserted"]
        except Exception:
            # psycopg transaction context rolls back automatically on exception, but be explicit.
            try:
                conn.rollback()
            except Exception:
                pass
            raise
    return summary


def dry_run_report(inputs: dict[str, Any], config: dict[str, Any]) -> str:
    contract_rows = inputs["contract_rows"]
    generated_rows = inputs["generated_rows"]
    mappings = inputs["assigned_mappings"]
    allowed = config.get("profile_builder", {}).get("loader", {}).get("allowed_databases", [])
    by_area_counts: dict[str, int] = {}
    for m in mappings:
        aid = str(m["area_id"])
        by_area_counts[aid] = by_area_counts.get(aid, 0) + 1
    lines = [
        "LOAD DESTINATION PROFILES - DRY RUN (no DB connection, no writes)",
        f"contract_rows={len(contract_rows)} (destination_profiles upserts by area_id)",
        f"generated_metadata_rows={len(generated_rows)} (destination_profiles_generated upserts by area_id)",
        f"area_attraction_map_rows={len(mappings)} (replace-per-area for {len(by_area_counts)} areas with assigned mappings)",
        f"allowed_databases={allowed}",
        "",
        "Planned actions with --apply (single transaction, rollback on any error):",
        "- Check DATABASE_URL exists in process env (not printed).",
        "- Connect and verify current_database() is in allowed_databases.",
        "- Verify tables/columns exist (no CREATE TABLE).",
        "- Upsert destination_profiles by area_id.",
        "- Upsert destination_profiles_generated by area_id.",
        "- Replace area_attraction_map rows per area_id (delete+insert).",
        "",
        "Per-area mapping counts (assigned):",
    ]
    for aid in sorted(by_area_counts):
        lines.append(f"- {aid}: {by_area_counts[aid]}")
    lines.extend([
        "",
        f"contract_source={inputs['contract_path']}",
        f"generated_source={inputs['generated_profiles_path']}",
        f"area_map_source={inputs['area_map_path']}",
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Load generated destination profiles (dry-run by default).")
    parser.add_argument("--apply", action="store_true", help="Apply DB writes (default is dry-run).")
    parser.add_argument("--contract", default=str(CONTRACT_PATH))
    parser.add_argument("--generated-profiles", default=str(GENERATED_PROFILES_PATH))
    parser.add_argument("--area-map", default=str(AREA_MAP_PATH))
    args = parser.parse_args(argv)

    config = load_config()
    inputs = load_inputs(Path(args.contract), Path(args.generated_profiles), Path(args.area_map))

    if not args.apply:
        print(dry_run_report(inputs, config))
        return 0

    summary = apply_load(inputs, config)
    print("LOAD DESTINATION PROFILES - APPLY COMPLETE")
    print(f"database={summary['database']}")
    print(f"destination_profiles: inserted={summary['destination_profiles']['inserted']} updated={summary['destination_profiles']['updated']}")
    print(f"destination_profiles_generated: inserted={summary['destination_profiles_generated']['inserted']} updated={summary['destination_profiles_generated']['updated']}")
    m = summary["area_attraction_map"]
    print(f"area_attraction_map: areas_replaced={m['areas_replaced']} deleted={m['deleted']} inserted={m['inserted']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
