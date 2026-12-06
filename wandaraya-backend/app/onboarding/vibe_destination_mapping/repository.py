"""Repository layer for destination profile data.

The scoring/mapper code reads destination data only through this interface.
"""

from __future__ import annotations

import json
import logging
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

    The seed data is for development only and must not be presented as measured
    or expert-validated ground truth.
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
    """Postgres-backed destination profile repository (not yet implemented).

    Raises ``NotImplementedError`` until the ``destination_profile`` table and
    migration exist. Use ``data.backend='seed'`` in the meantime.

    Expected ``destination_profile`` table columns (mirrors DestinationProfile):
        - area_id TEXT PRIMARY KEY
        - name TEXT NOT NULL
        - district TEXT NOT NULL
        - region TEXT NOT NULL
        - latitude DOUBLE PRECISION NOT NULL
        - longitude DOUBLE PRECISION NOT NULL
        - tags JSONB NOT NULL                  -- tag -> strength (0..1)
        - price_level INTEGER NOT NULL         -- 1 budget .. 4 luxury
        - crowd_level INTEGER NOT NULL         -- 1 quiet .. 5 very crowded
        - month_suitability JSONB NOT NULL     -- 12 values, Jan..Dec (0..1)
        - typical_stay_days_min INTEGER NOT NULL
        - typical_stay_days_max INTEGER NOT NULL
        - accessibility_score DOUBLE PRECISION NOT NULL  -- 0..1
        - hours_from_colombo DOUBLE PRECISION NOT NULL
        - evidence_score DOUBLE PRECISION NOT NULL       -- 0..1
        - source TEXT NOT NULL                 -- seed | kb | mixed | manual
        - notes TEXT NULL

    The table is intended to be built from Component 1's knowledge base.
    """

    def __init__(self, database_url: Optional[str] = None, config: Optional[Dict[str, Any]] = None) -> None:
        """Create a Postgres repository stub."""

        self.database_url = database_url
        self.config = config or load_config()

    def get_all(self) -> List[DestinationProfile]:
        """Raise until the Postgres backend is implemented."""
        raise NotImplementedError(
            "PostgresProfileRepository is a stub: the destination_profile table/backend "
            "is not implemented yet. Use data.backend='seed' until the KB-derived table exists."
        )

    def get(self, area_id: str) -> Optional[DestinationProfile]:
        """Raise until the Postgres backend is implemented."""
        raise NotImplementedError(
            "PostgresProfileRepository is a stub: the destination_profile table/backend "
            "is not implemented yet. Use data.backend='seed' until the KB-derived table exists."
        )

    def data_source_name(self) -> str:
        """Return the postgres source name."""
        return "postgres"


def get_repository(config: Optional[Dict[str, Any]] = None) -> ProfileRepository:
    """Return the configured destination profile repository."""
    cfg = config or load_config()
    backend = str(cfg.get("data", {}).get("backend", "seed")).strip().lower()
    LOGGER.info("Selecting destination profile repository backend: %s", backend)

    if backend == "seed":
        return SeedProfileRepository(config=cfg)
    if backend == "postgres":
        return PostgresProfileRepository(config=cfg)

    raise ValueError(
        f"Unknown destination profile backend '{backend}'. Supported backends: seed, postgres"
    )
