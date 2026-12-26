"""Compare seed vs Postgres shortlists for the 7 reference profiles.

Read-only diagnostic:
- DATABASE_URL is read from the process environment only (never .env, never logged).
- Refuses to run unless the connected database is in
  profile_builder.loader.allowed_databases.
- Uses the real mapper with a SeedProfileRepository and a
  PostgresProfileRepository. Output is descriptive only, not evidence.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.mapper import VibeToDestinationMapper
from app.onboarding.vibe_destination_mapping.repository import (
    PostgresProfileRepository,
    SeedProfileRepository,
)
from app.onboarding.vibe_destination_mapping.utils import load_config

from scripts.load_destination_profiles import _connect, _get_database_url_from_env

MODULE_DIR = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping"
REFERENCE_BASELINE_PATH = MODULE_DIR / "data" / "reference" / "baseline_v1.json"
TOP_K = 5
DISCLAIMER = "DESCRIPTIVE ONLY - NOT EVIDENCE"


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def check_allowed_database(conn: Any, config: dict[str, Any]) -> str:
    """Return current_database() only if it is in the configured allowlist."""
    allowed = [
        str(x)
        for x in config.get("profile_builder", {})
        .get("loader", {})
        .get("allowed_databases", [])
    ]
    with conn.cursor() as cur:
        cur.execute("SELECT current_database() AS db")
        row = cur.fetchone()
    db_name = str((row or {}).get("db"))
    if not allowed:
        raise RuntimeError("Refusing to run: profile_builder.loader.allowed_databases is empty")
    if db_name not in allowed:
        raise RuntimeError(
            f"Refusing to run: database '{db_name}' is not in allowed_databases {allowed}"
        )
    return db_name


def _top5(result: Any) -> list[str]:
    """Return the top-5 area ids from a real mapper shortlist."""
    return [str(item.area_id) for item in list(getattr(result, "items", []) or [])[:TOP_K]]


def run_compare(
    config: dict[str, Any] | None = None,
    reference_path: Path = REFERENCE_BASELINE_PATH,
    connect: Any = None,
) -> dict[str, Any]:
    """Run the 7 reference profiles against seed and Postgres repositories."""
    cfg = config or load_config()
    database_url = _get_database_url_from_env()
    connect_fn = connect if connect is not None else _connect

    # Safety gate first, before building any repository or running the mapper.
    with connect_fn(database_url) as conn:
        db_name = check_allowed_database(conn, cfg)

    reference = _load_json(reference_path)
    profiles = list(reference.get("profiles") or [])

    seed_mapper = VibeToDestinationMapper(repository=SeedProfileRepository(config=cfg))
    postgres_repo = PostgresProfileRepository(database_url=database_url, config=cfg)
    postgres_mapper = VibeToDestinationMapper(repository=postgres_repo)

    sections: list[tuple[str, list[str], list[str]]] = []
    for ref in profiles:
        name = str(ref.get("name") or "<unnamed>")
        profile_input = ref.get("profile") or {}
        seed_top = _top5(seed_mapper.map_to_destinations(profile_input))
        postgres_top = _top5(postgres_mapper.map_to_destinations(profile_input))
        sections.append((name, seed_top, postgres_top))

    return {
        "database": db_name,
        "profile_count": len(profiles),
        "sections": sections,
    }


def format_report(result: dict[str, Any]) -> str:
    """Render the two top-5 lists side by side for each reference profile."""
    lines = [
        "SEED vs POSTGRES SHORTLIST COMPARISON (read-only)",
        f"database={result['database']}",
        f"reference_profiles={result['profile_count']}",
        "",
        f"  rank | {'seed top-5':<24} | postgres top-5",
    ]
    for name, seed_top, postgres_top in result["sections"]:
        lines.append(f"[{name}]")
        for i in range(TOP_K):
            seed_cell = seed_top[i] if i < len(seed_top) else "-"
            postgres_cell = postgres_top[i] if i < len(postgres_top) else "-"
            lines.append(f"  {i + 1:>4} | {seed_cell:<24} | {postgres_cell}")
        lines.append("")
    lines.append(DISCLAIMER)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare seed vs Postgres shortlists for the 7 reference profiles (read-only)."
    )
    parser.add_argument("--reference-baseline", default=str(REFERENCE_BASELINE_PATH))
    args = parser.parse_args(argv)

    result = run_compare(reference_path=Path(args.reference_baseline))
    print(format_report(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
