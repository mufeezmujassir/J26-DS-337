"""Tests for the optional Postgres destination profile repository.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.repository import PostgresProfileRepository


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
