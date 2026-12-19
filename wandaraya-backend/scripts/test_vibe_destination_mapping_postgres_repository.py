"""Tests for the optional Postgres destination profile repository.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.mapper import VibeToDestinationMapper
from app.onboarding.vibe_destination_mapping.models import PPEProfile
from app.onboarding.vibe_destination_mapping.repository import (
    FallbackProfileRepository,
    PostgresProfileRepository,
    get_repository,
)


def _sample_row() -> dict[str, Any]:
    """Return a contract-compatible destination profile row."""
    return {
        "area_id": "ella",
        "name": "Ella",
        "district": "Badulla",
        "region": "hill_country",
        "latitude": 6.8667,
        "longitude": 81.0466,
        "tags": {"hiking": 0.9, "scenic": 0.8},
        "price_level": 2,
        "crowd_level": 4,
        "month_suitability": [0.7, 0.7, 0.8, 0.6, 0.5, 0.4, 0.5, 0.5, 0.6, 0.7, 0.7, 0.7],
        "typical_stay_days_min": 2,
        "typical_stay_days_max": 4,
        "accessibility_score": 0.6,
        "hours_from_colombo": 6.0,
        "evidence_score": 0.3,
        "source": "seed",
        "notes": "seed estimate, not from export",
    }


class _FakeCursor:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self.rows = rows
        self.executed: list[tuple[str, Any]] = []

    def execute(self, query: str, params: Any = None) -> None:
        self.executed.append((query, params))

    def fetchall(self) -> list[dict[str, Any]]:
        return list(self.rows)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeConnection:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self.cursor_obj = _FakeCursor(rows)

    def cursor(self):
        return self.cursor_obj

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def _install_fake_psycopg(monkeypatch: pytest.MonkeyPatch, rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Install a fake psycopg module and capture connect calls."""
    captured: dict[str, Any] = {}

    def fake_connect(url: str, row_factory=None):
        captured["url"] = url
        captured["row_factory"] = row_factory
        captured["connection"] = _FakeConnection(rows)
        return captured["connection"]

    fake_module = SimpleNamespace(connect=fake_connect, rows=SimpleNamespace(dict_row=object()))
    monkeypatch.setitem(sys.modules, "psycopg", fake_module)
    monkeypatch.setitem(sys.modules, "psycopg.rows", fake_module.rows)
    return captured


def test_normalizes_sqlalchemy_style_database_url(monkeypatch: pytest.MonkeyPatch):
    captured = _install_fake_psycopg(monkeypatch, [_sample_row()])
    repo = PostgresProfileRepository(
        database_url="postgresql+psycopg://user:secret@example.invalid:5432/wandaraya"
    )

    profile = repo.get("ella")

    assert profile is not None
    assert captured["url"] == "postgresql://user:secret@example.invalid:5432/wandaraya"
    assert "area_id = %s" in captured["connection"].cursor_obj.executed[0][0]


def test_reads_database_url_from_environment_only(monkeypatch: pytest.MonkeyPatch):
    captured = _install_fake_psycopg(monkeypatch, [_sample_row()])
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:secret@example.invalid:5432/wandaraya")
    repo = PostgresProfileRepository()

    profiles = repo.get_all()

    assert len(profiles) == 1
    assert profiles[0].area_id == "ella"
    assert captured["url"].startswith("postgresql://")


def test_missing_database_url_raises_clear_error(monkeypatch: pytest.MonkeyPatch):
    _install_fake_psycopg(monkeypatch, [_sample_row()])
    monkeypatch.delenv("DATABASE_URL", raising=False)
    repo = PostgresProfileRepository()

    with pytest.raises(NotImplementedError, match="optional stub until configured"):
        repo.get_all()


def test_unsupported_url_scheme_is_rejected(monkeypatch: pytest.MonkeyPatch):
    _install_fake_psycopg(monkeypatch, [_sample_row()])
    repo = PostgresProfileRepository(database_url="mysql://user:secret@example.invalid/db")

    with pytest.raises(ValueError, match="Unsupported DATABASE_URL scheme"):
        repo.get_all()


def test_invalid_table_name_is_rejected():
    with pytest.raises(ValueError, match="Invalid postgres table name"):
        PostgresProfileRepository(database_url="postgresql://example.invalid/db", table_name="profiles;drop table x")


def test_get_returns_none_when_not_found(monkeypatch: pytest.MonkeyPatch):
    _install_fake_psycopg(monkeypatch, [])
    repo = PostgresProfileRepository(database_url="postgresql://example.invalid/db")

    assert repo.get("missing") is None


# ---------------------------------------------------------------------------
# Safe fallback to seed when data.backend=postgres is unavailable
# ---------------------------------------------------------------------------


def _postgres_config() -> dict[str, Any]:
    return {"data": {"backend": "postgres"}}


def _sample_profile_input() -> PPEProfile:
    return PPEProfile(
        trip_type="honeymoon",
        vibe="relaxed",
        group_size=2,
        budget_tier="luxury",
        duration_days=3,
        departure_point="Colombo",
    )


def _warning_text(caplog: pytest.LogCaptureFixture) -> str:
    return "\n".join(
        record.getMessage()
        for record in caplog.records
        if record.levelno >= logging.WARNING
    )


def test_get_repository_connection_error_falls_back_to_seed(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    secret = "SuperSecretPassword123"
    monkeypatch.setenv(
        "DATABASE_URL",
        f"postgresql://user:{secret}@example.invalid:5432/wandaraya_dev",
    )

    def boom_connect(url, row_factory=None):
        raise OSError("connection refused")

    fake_module = SimpleNamespace(connect=boom_connect, rows=SimpleNamespace(dict_row=object()))
    monkeypatch.setitem(sys.modules, "psycopg", fake_module)
    monkeypatch.setitem(sys.modules, "psycopg.rows", fake_module.rows)

    with caplog.at_level(logging.WARNING):
        repo = get_repository(_postgres_config())

    assert isinstance(repo, FallbackProfileRepository)
    assert repo.fallback_from == "postgres"
    assert repo.fallback_reason == "connection_error"
    assert repo.data_source_name() == "seed"
    assert len(repo.get_all()) >= 20

    warnings = _warning_text(caplog)
    assert "fallback" in warnings.lower()
    assert "connection or read failed" in warnings
    assert secret not in warnings
    assert "postgresql://" not in warnings

    result = VibeToDestinationMapper(repository=repo).map_to_destinations(_sample_profile_input())
    assert "fallback" in result.data_source
    assert "seed" in result.data_source


def test_get_repository_empty_table_falls_back_to_seed(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    _install_fake_psycopg(monkeypatch, [])
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:x@example.invalid:5432/wandaraya_dev")
    with caplog.at_level(logging.WARNING):
        repo = get_repository(_postgres_config())

    assert isinstance(repo, FallbackProfileRepository)
    assert repo.fallback_reason == "empty_table"
    assert "returned zero rows" in _warning_text(caplog)

    result = VibeToDestinationMapper(repository=repo).map_to_destinations(_sample_profile_input())
    assert "fallback" in result.data_source
    assert "empty_table" in result.data_source


def test_get_repository_postgres_normal_path_uses_postgres_repo(monkeypatch: pytest.MonkeyPatch):
    captured = _install_fake_psycopg(monkeypatch, [_sample_row()])
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:x@example.invalid:5432/wandaraya_dev")

    repo = get_repository(_postgres_config())

    assert isinstance(repo, PostgresProfileRepository)
    assert not isinstance(repo, FallbackProfileRepository)
    assert repo.data_source_name() == "postgres"
    assert getattr(repo, "fallback_reason", None) is None
    assert [p.area_id for p in repo.get_all()] == ["ella"]
    assert captured["url"].startswith("postgresql://")

    mapper = VibeToDestinationMapper(repository=repo)
    assert mapper.get_data_source() == "postgres"
    result = mapper.map_to_destinations(_sample_profile_input())
    assert "fallback" not in result.data_source


def test_get_repository_no_database_url_falls_back_to_seed(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    # Ensure psycopg import would work but no DB URL is present; the repo should
    # fail on missing URL and fall back safely without any DB connection.
    _install_fake_psycopg(monkeypatch, [_sample_row()])

    with caplog.at_level(logging.WARNING):
        repo = get_repository(_postgres_config())

    assert isinstance(repo, FallbackProfileRepository)
    assert repo.fallback_reason == "connection_error"
    warnings = _warning_text(caplog)
    assert "fallback" in warnings.lower()
    assert "connection or read failed" in warnings
    assert "DATABASE_URL" not in warnings or "Check DATABASE_URL" in warnings
    assert "postgresql://" not in warnings
    assert "secret" not in warnings.lower()

    mapper = VibeToDestinationMapper(repository=repo)
    result = mapper.map_to_destinations(_sample_profile_input())
    assert len(result.items) > 0
    assert result.data_source == "seed (postgres fallback: connection_error)"
