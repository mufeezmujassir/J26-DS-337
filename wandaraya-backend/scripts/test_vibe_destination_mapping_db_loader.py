"""Mock-based tests for destination profile DB loader/verify scripts.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.models import DestinationProfile
import importlib.util

def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

loader = _load_module("load_destination_profiles", BACKEND_ROOT / "scripts" / "load_destination_profiles.py")
verify = _load_module("verify_loaded_profiles", BACKEND_ROOT / "scripts" / "verify_loaded_profiles.py")
compare = _load_module(
    "compare_seed_vs_postgres_shortlists",
    BACKEND_ROOT / "scripts" / "compare_seed_vs_postgres_shortlists.py",
)

AREA_MAP_TABLE = loader.AREA_MAP_TABLE
DEST_GENERATED_TABLE = loader.DEST_GENERATED_TABLE
DEST_PROFILES_TABLE = loader.DEST_PROFILES_TABLE
_check_allowed_database = loader._check_allowed_database
_check_tables_and_columns = loader._check_tables_and_columns
apply_load = loader.apply_load
dry_run_report = loader.dry_run_report
load_inputs = loader.load_inputs

_InMemoryProfileRepository = verify._InMemoryProfileRepository
compare_db_to_json = verify.compare_db_to_json
compare_mapper_shortlists = verify.compare_mapper_shortlists


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _sample_inputs(tmp_path: Path) -> dict[str, Path]:
    contract = [
        {
            "area_id": "ella",
            "name": "Ella",
            "district": "Badulla",
            "region": "hill_country",
            "latitude": 6.8667,
            "longitude": 81.0466,
            "tags": {"hiking": 0.9, "scenic": 0.8},
            "price_level": 2,
            "crowd_level": 4,
            "month_suitability": [0.7] * 12,
            "typical_stay_days_min": 2,
            "typical_stay_days_max": 4,
            "accessibility_score": 0.6,
            "hours_from_colombo": 6.0,
            "evidence_score": 0.3,
            "source": "seed",
            "notes": "seed estimate, not from export",
        }
    ]
    generated = {
        "status": "BUILT FROM EXPORT - DRAFT",
        "profiles": [
            {
                "area_id": "ella",
                "name": "Ella",
                "region": "hill_country",
                "district": "Badulla",
                "latitude": 6.8667,
                "longitude": 81.0466,
                "radius_km": 25.0,
                "radius_source": "config.yaml:profile_builder.area_radii_km",
                "attraction_count": 3,
                "average_distance_km": 1.23,
                "tags": {"hiking": 0.9, "scenic": 0.8},
                "tag_support": {"hiking": 3, "scenic": 2},
                "data_share": 0.5,
                "data_version": "2026-12-16",
                "description": "Desc",
                "description_source_attraction_ids": [1, 2],
                "source_urls": ["https://example.com/1"],
                "price_level": 2,
                "crowd_level": 4,
                "month_suitability": [0.7] * 12,
                "typical_stay_days_min": 2,
                "typical_stay_days_max": 4,
                "accessibility_score": 0.6,
                "hours_from_colombo": 6.0,
                "evidence_score": 0.3,
                "source": "seed",
                "notes": "seed estimate, not from export",
                "estimate_provenance": {"price_level": "seed"},
                "estimate_evidence_label": "low",
                "estimate_evidence_score": 0.1,
                "missing_estimate_fields": [],
                "contract_ready": True,
            }
        ],
    }
    area_map = {
        "status": "BUILT FROM EXPORT - DRAFT",
        "built_from_export": True,
        "data_version": "2026-12-16",
        "radius_source": "config.yaml:profile_builder.area_radii_km",
        "mappings": [
            {
                "area_id": "ella",
                "attraction_ids": [1, 2],
                "duplicate_name_attraction_ids": [2],
                "average_distance_km": 1.23,
                "radius_km": 25.0,
                "radius_source": "config.yaml:profile_builder.area_radii_km",
                "description_source_attraction_ids": [1, 2],
                "source_urls": ["https://example.com/1"],
            }
        ],
    }
    paths = {
        "contract": tmp_path / "contract.json",
        "generated": tmp_path / "generated.json",
        "area_map": tmp_path / "map.json",
    }
    _write_json(paths["contract"], contract)
    _write_json(paths["generated"], generated)
    _write_json(paths["area_map"], area_map)
    return paths


class FakeCursor:
    def __init__(self, conn: "FakeConnection"):
        self.conn = conn
        self._result: list[dict[str, Any]] = []

    def execute(self, query: str, params: Any = None) -> None:
        q = " ".join(query.split())
        self.conn.executed.append((q, params))
        # Simulate responses based on query.
        if q.startswith("SELECT current_database()"):
            self._result = [{"db": self.conn.db_name}]
        elif q.startswith("SELECT column_name FROM information_schema.columns"):
            table = params[0]
            cols = self.conn.columns_by_table.get(table, set())
            self._result = [{"column_name": c} for c in sorted(cols)]
        elif q.startswith("SELECT 1 FROM"):
            # existence check: use configured existing keys
            table = q.split("FROM ")[1].split(" WHERE")[0].strip()
            key_val = params[0] if isinstance(params, tuple) else params
            exists = key_val in self.conn.existing_keys.get(table, set())
            self._result = [{"?column?": 1}] if exists else []
        elif q.startswith("SELECT COUNT(*) AS n FROM area_attraction_map"):
            area_id = params[0]
            n = self.conn.map_counts.get(area_id, 0)
            self._result = [{"n": n}]
        elif q.startswith("DELETE FROM area_attraction_map"):
            area_id = params[0]
            self.conn.deleted_areas.append(area_id)
            self._result = []
        elif q.startswith("INSERT INTO destination_profiles "):
            self._result = []
        elif q.startswith("INSERT INTO destination_profiles_generated "):
            self._result = []
        elif q.startswith("INSERT INTO area_attraction_map "):
            self._result = []
        elif q.startswith("SELECT * FROM"):
            self._result = []
        else:
            self._result = []

    def fetchone(self):
        return self._result[0] if self._result else None

    def fetchall(self):
        return list(self._result)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class FakeConn:
    def __init__(self, db_name: str, columns_by_table: dict[str, set[str]], existing_keys: dict[str, set[Any]] | None = None, map_counts: dict[str, int] | None = None):
        self.db_name = db_name
        self.columns_by_table = columns_by_table
        self.existing_keys = existing_keys or {}
        self.map_counts = map_counts or {}
        self.executed: list[tuple[str, Any]] = []
        self.deleted_areas: list[str] = []
        self.committed = False
        self.rolled_back = False

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def transaction(self):
        return self


# Alias for type hints in helpers
FakeConnection = FakeConn


def _install_fake_psycopg(monkeypatch: pytest.MonkeyPatch, conn: FakeConn) -> dict[str, Any]:
    captured: dict[str, Any] = {}

    def fake_connect(url: str, row_factory=None):
        captured["url"] = url
        captured["row_factory"] = row_factory
        captured["conn"] = conn
        return conn

    fake_module = SimpleNamespace(connect=fake_connect, rows=SimpleNamespace(dict_row=object()))
    monkeypatch.setitem(sys.modules, "psycopg", fake_module)
    monkeypatch.setitem(sys.modules, "psycopg.rows", fake_module.rows)
    return captured


def test_dry_run_does_not_connect(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    paths = _sample_inputs(tmp_path)
    inputs = load_inputs(paths["contract"], paths["generated"], paths["area_map"])
    config = {"profile_builder": {"loader": {"allowed_databases": ["wandaraya_dev"]}}}

    def boom(*args, **kwargs):
        raise AssertionError("connect must not be called during dry run")

    monkeypatch.setattr(loader, "_connect", boom)
    report = dry_run_report(inputs, config)

    assert "DRY RUN" in report
    assert "contract_rows=1" in report
    assert "generated_metadata_rows=1" in report
    assert "area_attraction_map_rows=2" in report
    assert "allowed_databases=['wandaraya_dev']" in report


def test_allowed_database_check_blocks_wrong_db():
    conn = FakeConn("wandaraya_prod", {DEST_PROFILES_TABLE: {"area_id"}})
    config = {"profile_builder": {"loader": {"allowed_databases": ["wandaraya_dev"]}}}
    with pytest.raises(RuntimeError, match="Refusing to write"):
        _check_allowed_database(conn, config)


def test_schema_check_reports_missing_table_and_columns():
    conn = FakeConn(
        "wandaraya_dev",
        {
            DEST_PROFILES_TABLE: {"area_id", "name"},  # missing many
            # DEST_GENERATED_TABLE missing entirely
            AREA_MAP_TABLE: {"area_id", "attraction_id", "distance_km", "is_duplicate_name", "assignment_status", "data_version", "created_at"},
        },
    )
    with pytest.raises(RuntimeError, match="Schema check failed") as exc:
        _check_tables_and_columns(conn)
    msg = str(exc.value)
    assert "missing tables" in msg
    assert DEST_GENERATED_TABLE in msg
    assert "missing columns" in msg
    assert DEST_PROFILES_TABLE in msg


def test_apply_load_upserts_and_replaces_mappings_in_transaction(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    paths = _sample_inputs(tmp_path)
    inputs = load_inputs(paths["contract"], paths["generated"], paths["area_map"])
    config = {"profile_builder": {"loader": {"allowed_databases": ["wandaraya_dev"]}}}

    full_cols = {
        DEST_PROFILES_TABLE: {
            "area_id", "name", "district", "region", "latitude", "longitude", "tags",
            "price_level", "crowd_level", "month_suitability", "typical_stay_days_min",
            "typical_stay_days_max", "accessibility_score", "hours_from_colombo",
            "evidence_score", "source", "notes", "data_version", "created_at", "updated_at",
        },
        DEST_GENERATED_TABLE: {
            "area_id", "data_version", "radius_km", "radius_source", "attraction_count",
            "average_distance_km", "description", "description_source_attraction_ids",
            "tag_support", "estimate_provenance", "estimate_evidence_label",
            "estimate_evidence_score", "missing_estimate_fields", "contract_ready",
            "source_urls", "built_from_export", "created_at", "updated_at",
        },
        AREA_MAP_TABLE: {
            "area_id", "attraction_id", "distance_km", "is_duplicate_name",
            "assignment_status", "data_version", "created_at",
        },
    }
    conn = FakeConn("wandaraya_dev", full_cols, existing_keys={}, map_counts={"ella": 5})
    _install_fake_psycopg(monkeypatch, conn)
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:secret@example.invalid:5432/wandaraya_dev")

    summary = apply_load(inputs, config)

    assert summary["database"] == "wandaraya_dev"
    assert summary["destination_profiles"] == {"inserted": 1, "updated": 0}
    assert summary["destination_profiles_generated"] == {"inserted": 1, "updated": 0}
    assert summary["area_attraction_map"] == {"areas_replaced": 1, "deleted": 5, "inserted": 2}

    queries = [q for q, _ in conn.executed]
    assert any(q.startswith("SELECT current_database()") for q in queries)
    assert any(q.startswith("INSERT INTO destination_profiles") and "ON CONFLICT (area_id) DO UPDATE" in q for q in queries)
    assert any(q.startswith("INSERT INTO destination_profiles_generated") and "ON CONFLICT (area_id) DO UPDATE" in q for q in queries)
    # replace per area: delete then inserts
    delete_idx = next(i for i, q in enumerate(queries) if q.startswith("DELETE FROM area_attraction_map"))
    insert_map_idxs = [i for i, q in enumerate(queries) if q.startswith("INSERT INTO area_attraction_map")]
    assert insert_map_idxs and min(insert_map_idxs) > delete_idx
    assert conn.deleted_areas == ["ella"]


def test_apply_load_rolls_back_on_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    paths = _sample_inputs(tmp_path)
    inputs = load_inputs(paths["contract"], paths["generated"], paths["area_map"])
    config = {"profile_builder": {"loader": {"allowed_databases": ["wandaraya_dev"]}}}

    full_cols = {
        DEST_PROFILES_TABLE: {"area_id","name","district","region","latitude","longitude","tags","price_level","crowd_level","month_suitability","typical_stay_days_min","typical_stay_days_max","accessibility_score","hours_from_colombo","evidence_score","source","notes","data_version","created_at","updated_at"},
        DEST_GENERATED_TABLE: {"area_id","data_version","radius_km","radius_source","attraction_count","average_distance_km","description","description_source_attraction_ids","tag_support","estimate_provenance","estimate_evidence_label","estimate_evidence_score","missing_estimate_fields","contract_ready","source_urls","built_from_export","created_at","updated_at"},
        AREA_MAP_TABLE: {"area_id","attraction_id","distance_km","is_duplicate_name","assignment_status","data_version","created_at"},
    }

    class BoomCursor(FakeCursor):
        def execute(self, query: str, params: Any = None) -> None:
            q = " ".join(query.split())
            if q.startswith("INSERT INTO destination_profiles_generated"):
                raise RuntimeError("boom")
            return super().execute(query, params)

    class BoomConn(FakeConn):
        def cursor(self):
            return BoomCursor(self)

    conn = BoomConn("wandaraya_dev", full_cols)
    _install_fake_psycopg(monkeypatch, conn)
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:secret@example.invalid:5432/wandaraya_dev")

    with pytest.raises(RuntimeError, match="boom"):
        apply_load(inputs, config)
    assert conn.rolled_back is True


def test_verify_compare_db_to_json_reports_field_difference():
    contract = [{
        "area_id": "ella", "name": "Ella", "district": "Badulla", "region": "hill_country",
        "latitude": 6.8667, "longitude": 81.0466, "tags": {"hiking": 0.9}, "price_level": 2,
        "crowd_level": 4, "month_suitability": [0.7]*12, "typical_stay_days_min": 2,
        "typical_stay_days_max": 4, "accessibility_score": 0.6, "hours_from_colombo": 6.0,
        "evidence_score": 0.3, "source": "seed", "notes": "n",
    }]
    generated = [{"area_id": "ella", "data_version": "2026-12-16", "radius_km": 25.0, "radius_source": "config", "attraction_count": 3,
                  "average_distance_km": 1.23, "description": "Desc", "description_source_attraction_ids": [1], "tag_support": {"hiking": 1},
                  "estimate_provenance": {}, "estimate_evidence_label": "low", "estimate_evidence_score": 0.1,
                  "missing_estimate_fields": [], "contract_ready": True, "source_urls": ["https://example.com"], "built_from_export": True}]
    inputs = {"contract_rows": contract, "generated_rows": generated, "assigned_mappings": [
        {"area_id": "ella", "attraction_id": 1, "distance_km": None, "is_duplicate_name": False, "assignment_status": "assigned", "data_version": "2026-12-16"}
    ]}
    db_state = {
        DEST_PROFILES_TABLE: [{**contract[0], "data_version": "2026-12-16", "name": "WRONG"}],
        DEST_GENERATED_TABLE: generated,
        AREA_MAP_TABLE: inputs["assigned_mappings"],
    }
    diffs = compare_db_to_json(db_state, inputs)
    assert any("name" in d for d in diffs[DEST_PROFILES_TABLE])
    assert diffs[DEST_GENERATED_TABLE] == []
    assert diffs[AREA_MAP_TABLE] == []


def _mapping_only_inputs(assigned_mappings: list[dict]) -> dict:
    """Minimal inputs/db state for mapping-only verify comparisons (no DB)."""
    inputs = {"contract_rows": [], "generated_rows": [], "assigned_mappings": assigned_mappings}
    db_state = {DEST_PROFILES_TABLE: [], DEST_GENERATED_TABLE: [], AREA_MAP_TABLE: []}
    return inputs, db_state


def test_verify_mapping_missing_assignment_status_defaults_to_assigned():
    # JSON row has no assignment_status / is_duplicate_name (as in generated files).
    expected_row = {"area_id": "ella", "attraction_id": 1, "distance_km": None, "data_version": "2026-12-16"}
    # DB row has the table defaults: assignment_status='assigned', is_duplicate_name=False.
    db_row = {**expected_row, "assignment_status": "assigned", "is_duplicate_name": False}
    inputs, db_state = _mapping_only_inputs([expected_row])
    db_state[AREA_MAP_TABLE] = [db_row]

    diffs = compare_db_to_json(db_state, inputs)

    assert diffs[AREA_MAP_TABLE] == []


def test_verify_mapping_unassigned_vs_assigned_still_fails():
    expected_row = {"area_id": "ella", "attraction_id": 1, "distance_km": None, "data_version": "2026-12-16"}
    inputs, db_state = _mapping_only_inputs([expected_row])
    db_state[AREA_MAP_TABLE] = [
        {**expected_row, "assignment_status": "unassigned", "is_duplicate_name": False}
    ]

    diffs = compare_db_to_json(db_state, inputs)

    assert any("assignment_status" in d for d in diffs[AREA_MAP_TABLE])


def test_verify_mapping_missing_or_extra_row_still_fails():
    row = {"area_id": "ella", "attraction_id": 1, "distance_km": None, "data_version": "2026-12-16",
           "assignment_status": "assigned", "is_duplicate_name": False}

    inputs, db_state = _mapping_only_inputs([row])
    diffs = compare_db_to_json(db_state, inputs)  # no DB row
    assert any("missing keys" in d for d in diffs[AREA_MAP_TABLE])

    inputs, db_state = _mapping_only_inputs([])
    db_state[AREA_MAP_TABLE] = [row]
    diffs = compare_db_to_json(db_state, inputs)  # extra DB row
    assert any("extra keys" in d for d in diffs[AREA_MAP_TABLE])


def test_verify_mapping_distance_and_data_version_still_fail():
    expected_row = {"area_id": "ella", "attraction_id": 1, "distance_km": 1.5, "data_version": "2026-12-16"}
    inputs, db_state = _mapping_only_inputs([expected_row])
    db_state[AREA_MAP_TABLE] = [
        {"area_id": "ella", "attraction_id": 1, "distance_km": 2.5, "data_version": "2026-12-17",
         "assignment_status": "assigned", "is_duplicate_name": False}
    ]

    diffs = compare_db_to_json(db_state, inputs)

    assert any("distance_km" in d for d in diffs[AREA_MAP_TABLE])
    assert any("data_version" in d for d in diffs[AREA_MAP_TABLE])


def test_shared_mapping_defaults_helper_is_used_by_loader_and_verify():
    row = {"area_id": "ella", "attraction_id": 1, "status": "assigned"}
    normalized = loader.normalize_mapping_defaults(row)
    assert normalized["assignment_status"] == "assigned"
    assert normalized["is_duplicate_name"] is False
    # verify helper applies the same defaults
    compare_row = verify._mapping_as_compare_row(row)
    assert compare_row["assignment_status"] == "assigned"
    assert compare_row["is_duplicate_name"] is False


def test_compare_script_refuses_wrong_database(monkeypatch: pytest.MonkeyPatch):
    secret = "SuperSecretPassword123"
    conn = FakeConn("wandaraya_prod", {})
    monkeypatch.setattr(compare, "_connect", lambda url: conn)
    monkeypatch.setenv(
        "DATABASE_URL",
        f"postgresql://user:{secret}@example.invalid:5432/wandaraya_prod",
    )
    config = {"profile_builder": {"loader": {"allowed_databases": ["wandaraya_dev"]}}}

    with pytest.raises(RuntimeError, match="Refusing to run") as exc:
        compare.run_compare(config=config)

    assert secret not in str(exc.value)
    # Refusal happens before any repository/mapper work: only the DB-name check ran.
    assert [q for q, _ in conn.executed] == ["SELECT current_database() AS db"]


def test_compare_report_is_side_by_side_and_descriptive_only():
    report = compare.format_report(
        {
            "database": "wandaraya_dev",
            "profile_count": 1,
            "sections": [("honeymoon_relaxed_luxury", ["ella", "mirissa"], ["kandy", "galle"])],
        }
    )
    assert "seed top-5" in report
    assert "postgres top-5" in report
    assert "ella" in report and "kandy" in report
    assert compare.DISCLAIMER in report
    assert report.strip().endswith(compare.DISCLAIMER)


def test_verify_compare_mapper_shortlists_identical_for_same_repo():
    # Use a real reference profile shape from the baseline (no DB, no network).
    baseline_path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "reference" / "baseline_v1.json"
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    reference = [baseline["profiles"][0]]  # real shape

    profile = DestinationProfile(
        area_id="ella", name="Ella", district="Badulla", region="hill_country",
        latitude=6.8667, longitude=81.0466, tags={"hiking": 0.9, "scenic": 0.8},
        price_level=2, crowd_level=4, month_suitability=[0.7]*12,
        typical_stay_days_min=2, typical_stay_days_max=4, accessibility_score=0.6,
        hours_from_colombo=6.0, evidence_score=0.3, source="seed", notes="n",
    )
    # Same repository object type/contents for both sides: should be identical.
    mem_repo = _InMemoryProfileRepository([profile])
    # compare_mapper_shortlists builds its own in-memory repo from contract rows and uses db_repo passed in.
    # Pass the same in-memory repo as "db_repo" to validate comparison logic.
    diffs = compare_mapper_shortlists(reference, mem_repo, [profile.model_dump(mode="json")])
    assert diffs == []
