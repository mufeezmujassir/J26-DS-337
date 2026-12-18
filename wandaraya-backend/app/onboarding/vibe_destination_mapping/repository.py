"""Repository layer for destination profile data.

The scoring/mapper code reads destination data only through this interface.
"""

from __future__ import annotations

import json
import logging
import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional

from .models import ALLOWED_TAGS, DestinationProfile
from .utils import load_config, resolve_module_path

LOGGER = logging.getLogger(__name__)


class ProfileRepository(ABC):
    """Abstract interface for destination profile storage."""

    @abstractmethod
    def get_all(self) -> List[DestinationProfile]:
        """Return all destination profiles."""

    @abstractmethod
    def get(self, area_id: str) -> Optional[DestinationProfile]:
        """Return one destination profile by area_id."""

    @abstractmethod
    def data_source_name(self) -> str:
        """Return the backend/data-source name."""


class SeedProfileRepository(ProfileRepository):
    """Load destination profiles from the local seed JSON file.

    The seed data is for development only
    """

    def __init__(self, seed_path: Optional[str] = None, config: Optional[Dict[str, Any]] = None) -> None:
        """Create a seed-backed repository.

        Args:
            seed_path: Optional path to the seed JSON file.
            config: Optional loaded config. Used to resolve default seed path.
        """
        self.config = config or load_config()
        configured_path = seed_path or self.config.get("data", {}).get(
            "seed_path", "data/seed_destination_profiles.json"
        )
        self.seed_path: Path = resolve_module_path(str(configured_path))
        self._profiles: List[DestinationProfile] = []
        self._by_id: Dict[str, DestinationProfile] = {}
        self._load()

    def _load(self) -> None:
        """Load and validate seed profiles from disk."""
        if not self.seed_path.exists():
            raise FileNotFoundError(f"Seed destination profile file not found: {self.seed_path}")

        with self.seed_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        if not isinstance(payload, list):
            raise ValueError(
                f"Seed destination profile file must contain a JSON list: {self.seed_path}"
            )

        profiles: List[DestinationProfile] = []
        seen_ids: set[str] = set()
        for index, row in enumerate(payload):
            if not isinstance(row, dict):
                raise ValueError(f"Seed row {index} must be an object/dict")
            try:
                profile = DestinationProfile.model_validate(row)
            except Exception as exc:
                raise ValueError(
                    f"Invalid seed destination profile at row {index} "
                    f"(area_id={row.get('area_id')!r}): {exc}"
                ) from exc

            # Explicit tag vocabulary guard (model also validates).
            invalid_tags = [tag for tag in profile.tags.keys() if tag not in ALLOWED_TAGS]
            if invalid_tags:
                raise ValueError(
                    f"Seed profile '{profile.area_id}' has invalid tags {invalid_tags}. "
                    f"Allowed tags: {ALLOWED_TAGS}"
                )

            if profile.area_id in seen_ids:
                raise ValueError(f"Duplicate area_id in seed data: {profile.area_id}")
            seen_ids.add(profile.area_id)
            profiles.append(profile)

        self._profiles = profiles
        self._by_id = {profile.area_id: profile for profile in profiles}

        LOGGER.warning(
            "Loaded %s destination profiles from SEED data (%s). "
            "Seed values are estimates for development only and must not be treated as measured data.",
            len(self._profiles),
            self.seed_path,
        )

    def get_all(self) -> List[DestinationProfile]:
        """Return all loaded seed destination profiles."""
        return list(self._profiles)

    def get(self, area_id: str) -> Optional[DestinationProfile]:
        """Return a seed destination profile by area_id."""
        return self._by_id.get(area_id)

    def data_source_name(self) -> str:
        """Return the seed data source name."""
        return "seed"


class PostgresProfileRepository(ProfileRepository):
    """Postgres-backed destination profile repository.
    """

    def __init__(
        self,
        database_url: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None,
        table_name: Optional[str] = None,
    ) -> None:
        """Create a Postgres repository.
        """
        self.config = config or load_config()
        self._database_url = database_url
        self.table_name = str(
            table_name
            or self.config.get("data", {}).get("postgres_table", "destination_profiles")
        )
        self._validate_table_name(self.table_name)

    @staticmethod
    def _validate_table_name(table_name: str) -> None:
        """Allow only a simple SQL identifier to avoid unsafe interpolation."""
        if not table_name or not all(part.isidentifier() for part in table_name.split(".")):
            raise ValueError("Invalid postgres table name")

    @staticmethod
    def _normalize_database_url(url: str) -> str:
        """Normalize supported SQLAlchemy-style URLs for psycopg."""
        if url.startswith("postgresql+psycopg://"):
            return "postgresql://" + url[len("postgresql+psycopg://") :]
        if url.startswith("postgresql://") or url.startswith("postgres://"):
            return url
        raise ValueError(
            "Unsupported DATABASE_URL scheme; expected postgresql:// or postgresql+psycopg://"
        )

    def _resolve_database_url(self) -> str:
        """Resolve the database URL from argument or environment."""
        url = self._database_url or os.getenv("DATABASE_URL")
        if not url:
            raise NotImplementedError(
                "PostgresProfileRepository is an optional stub until configured: "
                "set DATABASE_URL in the environment. "
                "Use data.backend='seed' when Postgres is not configured."
            )
        return self._normalize_database_url(url)

    def _connect(self):
        """Create a DB connection with a lazily imported driver."""
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:  # pragma: no cover - depends on environment
            raise ImportError(
                "psycopg is required for PostgresProfileRepository. "
                "Install the project DB dependencies or use data.backend='seed'."
            ) from exc
        return psycopg.connect(self._resolve_database_url(), row_factory=dict_row)

    @staticmethod
    def _coerce_json(value: Any) -> Any:
        """Decode JSON text values when drivers return them as strings."""
        if isinstance(value, str):
            return json.loads(value)
        return value

    def _row_to_profile(self, row: Dict[str, Any]) -> DestinationProfile:
        """Validate and convert a DB row to a DestinationProfile."""
        payload = {
            "area_id": row["area_id"],
            "name": row["name"],
            "district": row["district"],
            "region": row["region"],
            "latitude": row["latitude"],
            "longitude": row["longitude"],
            "tags": self._coerce_json(row["tags"]),
            "price_level": row["price_level"],
            "crowd_level": row["crowd_level"],
            "month_suitability": self._coerce_json(row["month_suitability"]),
            "typical_stay_days_min": row["typical_stay_days_min"],
            "typical_stay_days_max": row["typical_stay_days_max"],
            "accessibility_score": row["accessibility_score"],
            "hours_from_colombo": row["hours_from_colombo"],
            "evidence_score": row["evidence_score"],
            "source": row["source"],
            "notes": row.get("notes"),
        }
        return DestinationProfile.model_validate(payload)

    def _fetch_rows(self, where_clause: str = "", params: tuple[Any, ...] = ()) -> List[Dict[str, Any]]:
        """Fetch contract-compatible destination profile rows from Postgres."""
        contract_ready = (
            "price_level IS NOT NULL AND crowd_level IS NOT NULL "
            "AND month_suitability IS NOT NULL AND typical_stay_days_min IS NOT NULL "
            "AND typical_stay_days_max IS NOT NULL AND accessibility_score IS NOT NULL "
            "AND hours_from_colombo IS NOT NULL"
        )
        query = (
            "SELECT area_id, name, district, region, latitude, longitude, tags, "
            "price_level, crowd_level, month_suitability, typical_stay_days_min, "
            "typical_stay_days_max, accessibility_score, hours_from_colombo, "
            "evidence_score, source, notes "
            f"FROM {self.table_name} WHERE {contract_ready}"
        )
        if where_clause:
            query += f" AND ({where_clause})"
        query += " ORDER BY area_id"

        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                rows = cur.fetchall()
        return [dict(row) for row in rows]

    def get_all(self) -> List[DestinationProfile]:
        """Return all destination profiles from Postgres."""
        rows = self._fetch_rows()
        profiles = [self._row_to_profile(row) for row in rows]
        LOGGER.info("Loaded %s destination profiles from Postgres backend", len(profiles))
        return profiles

    def get(self, area_id: str) -> Optional[DestinationProfile]:
        """Return one destination profile by area_id."""
        rows = self._fetch_rows("area_id = %s", (area_id,))
        if not rows:
            return None
        return self._row_to_profile(rows[0])

    def data_source_name(self) -> str:
        """Return the postgres source name."""
        return "postgres"


class FallbackProfileRepository(ProfileRepository):
    """Wrap a seed repository used after a Postgres backend failure.

    This is a transparent delegate for reads. It adds a safe label so the
    mapper output can show that seed data was used as a fallback (without
    exposing any connection details).
    """

    def __init__(
        self,
        seed_repository: ProfileRepository,
        fallback_from: str,
        fallback_reason: str,
    ) -> None:
        self._seed = seed_repository
        self.fallback_from = fallback_from
        self.fallback_reason = fallback_reason
        self.fallback_data_source_label = (
            f"seed ({fallback_from} fallback: {fallback_reason})"
        )

    def get_all(self) -> List[DestinationProfile]:
        """Return profiles from the underlying seed repository."""
        return self._seed.get_all()

    def get(self, area_id: str) -> Optional[DestinationProfile]:
        """Return one profile from the underlying seed repository."""
        return self._seed.get(area_id)

    def data_source_name(self) -> str:
        """Return the underlying seed source name."""
        return self._seed.data_source_name()


def _fallback_to_seed(
    config: Dict[str, Any], reason: str, detail: Optional[str] = None
) -> FallbackProfileRepository:
    """Log a credential-free warning and return a seed fallback repository.

    """
    detail_text = {
        "connection_error": "connection or read failed",
        "empty_table": "returned zero rows",
    }.get(reason, reason)
    LOGGER.warning(
        "Postgres destination profile backend %s; using seed data as fallback "
        "(reason=%s%s). Check DATABASE_URL and the destination_profiles table.",
        detail_text,
        reason,
        f"; detail={detail}" if detail else "",
    )
    return FallbackProfileRepository(
        seed_repository=SeedProfileRepository(config=config),
        fallback_from="postgres",
        fallback_reason=reason,
    )


def get_repository(config: Optional[Dict[str, Any]] = None) -> ProfileRepository:
    """Return the configured destination profile repository.
    """
    cfg = config or load_config()
    backend = str(cfg.get("data", {}).get("backend", "seed")).strip().lower()
    LOGGER.info("Selecting destination profile repository backend: %s", backend)

    if backend == "seed":
        return SeedProfileRepository(config=cfg)
    if backend == "postgres":
        try:
            repo = PostgresProfileRepository(config=cfg)
            profiles = repo.get_all()
        except Exception as exc:
            return _fallback_to_seed(cfg, "connection_error", detail=type(exc).__name__)
        if not profiles:
            return _fallback_to_seed(cfg, "empty_table")
        return repo

    raise ValueError(
        f"Unknown destination profile backend '{backend}'. Supported backends: seed, postgres"
    )
