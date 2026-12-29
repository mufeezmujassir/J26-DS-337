"""
All-Island Digital Elevation Model (SRTM / Copernicus 90m) & Slope Service
=========================================================================
Retrieves real terrain elevation (meters) and computes local slope angle (degrees)
for any Sri Lankan coordinate using the public Open-Meteo Elevation API (SRTM/Copernicus DEM),
with strict zero-fabrication fallback when offline.
"""

from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

import httpx

logger = logging.getLogger(__name__)

OPEN_METEO_ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"
HTTP_TIMEOUT_SECONDS = 0.5
STENCIL_DEG = 0.0009  # ~100 m spacing at Sri Lanka latitudes
_DEM_COOLDOWN_UNTIL = 0.0


@dataclass
class TerrainAssessment:
    latitude: float
    longitude: float
    available: bool
    elevation_m: Optional[float]
    slope_degrees: Optional[float]
    terrain_class: str  # "STEEP_MOUNTAIN_SLOPE" | "MODERATE_HILL_SLOPE" | "FLAT_OR_LOWLAND" | "UNKNOWN"
    is_mountain_terrain: bool
    dem_source: str = "UNAVAILABLE"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "latitude": round(self.latitude, 5),
            "longitude": round(self.longitude, 5),
            "available": self.available,
            "elevation_m": round(self.elevation_m, 1) if self.elevation_m is not None else None,
            "slope_degrees": round(self.slope_degrees, 2) if self.slope_degrees is not None else None,
            "terrain_class": self.terrain_class,
            "is_mountain_terrain": self.is_mountain_terrain,
            "dem_source": self.dem_source,
        }


class ElevationService:
    """Computes elevation and slope angle from Copernicus/SRTM DEM for any Sri Lankan location."""

    def __init__(self) -> None:
        self._cache: Dict[Tuple[float, float], TerrainAssessment] = {}

    @staticmethod
    def classify_terrain(elevation_m: float, slope_degrees: float) -> Tuple[str, bool]:
        if slope_degrees >= 25.0 or (elevation_m >= 600.0 and slope_degrees >= 15.0):
            return "STEEP_MOUNTAIN_SLOPE", True
        if slope_degrees >= 12.0 or elevation_m >= 300.0:
            return "MODERATE_HILL_SLOPE", True
        return "FLAT_OR_LOWLAND", False

    @staticmethod
    def compute_slope_from_stencil(
        z_n: float,
        z_s: float,
        z_e: float,
        z_w: float,
        lat: float,
        stencil_deg: float = STENCIL_DEG,
    ) -> float:
        """Computes terrain slope angle in degrees from a 4-point N/S/E/W elevation stencil."""
        dy_m = 2.0 * stencil_deg * 111320.0
        dx_m = 2.0 * stencil_deg * 111320.0 * max(0.2, math.cos(math.radians(lat)))
        dz_dy = (z_n - z_s) / dy_m
        dz_dx = (z_e - z_w) / dx_m
        grad = math.sqrt(dz_dx * dz_dx + dz_dy * dz_dy)
        return math.degrees(math.atan(grad))

    def assess_point_terrain(self, lat: float, lon: float) -> TerrainAssessment:
        global _DEM_COOLDOWN_UNTIL
        key = (round(float(lat), 2), round(float(lon), 2))
        if key in self._cache:
            return self._cache[key]

        if time.time() < _DEM_COOLDOWN_UNTIL:
            return TerrainAssessment(
                latitude=lat,
                longitude=lon,
                available=False,
                elevation_m=None,
                slope_degrees=None,
                terrain_class="UNKNOWN",
                is_mountain_terrain=False,
                dem_source="UNAVAILABLE",
            )

        # 5-point batch query: center, N, S, E, W
        lats = [lat, lat + STENCIL_DEG, lat - STENCIL_DEG, lat, lat]
        lons = [lon, lon, lon, lon + STENCIL_DEG, lon - STENCIL_DEG]
        try:
            with httpx.Client(timeout=HTTP_TIMEOUT_SECONDS) as client:
                resp = client.get(
                    OPEN_METEO_ELEVATION_URL,
                    params={
                        "latitude": ",".join(f"{x:.5f}" for x in lats),
                        "longitude": ",".join(f"{y:.5f}" for y in lons),
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    elevs = data.get("elevation")
                    if isinstance(elevs, list) and len(elevs) == 5 and all(e is not None for e in elevs):
                        z_c, z_n, z_s, z_e, z_w = [float(v) for v in elevs]
                        slope_deg = self.compute_slope_from_stencil(z_n, z_s, z_e, z_w, lat)
                        t_cls, is_mtn = self.classify_terrain(z_c, slope_deg)
                        out = TerrainAssessment(
                            latitude=lat,
                            longitude=lon,
                            available=True,
                            elevation_m=z_c,
                            slope_degrees=slope_deg,
                            terrain_class=t_cls,
                            is_mountain_terrain=is_mtn,
                            dem_source="COPERNICUS_SRTM_90M",
                        )
                        self._cache[key] = out
                        return out
                elif resp.status_code == 429:
                    _DEM_COOLDOWN_UNTIL = time.time() + 60.0
        except Exception as exc:
            _DEM_COOLDOWN_UNTIL = time.time() + 60.0
            logger.debug(f"Elevation DEM lookup unavailable for ({lat}, {lon}): {exc}")

        return TerrainAssessment(
            latitude=lat,
            longitude=lon,
            available=False,
            elevation_m=None,
            slope_degrees=None,
            terrain_class="UNKNOWN",
            is_mountain_terrain=False,
            dem_source="UNAVAILABLE",
        )


elevation_service = ElevationService()
