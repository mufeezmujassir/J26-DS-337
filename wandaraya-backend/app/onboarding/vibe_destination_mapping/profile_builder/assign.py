"""Coordinate-based attraction-to-area assignment.

Assignment uses nearest area centre within radius, then district/city as
tie-breakers.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from .loader import is_filled


class AreaAssignment(BaseModel):
    """One attraction assignment result."""

    model_config = ConfigDict(extra="forbid")

    attraction_id: int | None
    area_id: str | None
    distance_km: float | None = None
    status: str  # assigned | unassigned
    reason: str | None = None
    tie_break: str | None = None


class AssignmentSummary(BaseModel):
    """Counters and grouped unassigned rows from one assignment run."""

    model_config = ConfigDict(extra="forbid")

    total: int = 0
    assigned: int = 0
    unassigned: int = 0
    per_area: dict[str, int] = Field(default_factory=dict)
    unassigned_by_district: dict[str, int] = Field(default_factory=dict)
    districts_without_area: dict[str, int] = Field(default_factory=dict)
    duplicate_names_flagged: int = 0


@dataclass
class _AssignmentResult:
    assignments: list[AreaAssignment] = field(default_factory=list)
    summary: AssignmentSummary = field(default_factory=AssignmentSummary)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in kilometres."""
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * radius_km * math.asin(math.sqrt(a))


def _norm(value: Any) -> str:
    return str(value or "").strip().lower()


def load_area_definitions(path: str | Path) -> list[dict[str, Any]]:
    """Load active area definitions; proposed areas are intentionally ignored."""
    import json

    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    areas = payload.get("areas", []) if isinstance(payload, dict) else []
    if not isinstance(areas, list):
        raise ValueError("area_definitions.json 'areas' must be a list")
    return [a for a in areas if isinstance(a, dict)]


def _district_city_bonus(row: dict[str, Any], area: dict[str, Any]) -> int:
    """Return tie-break score from district/city agreement (higher is better)."""
    score = 0
    districts = {_norm(d) for d in area.get("districts", []) if is_filled(d)}
    cities = {_norm(c) for c in area.get("cities", []) if is_filled(c)}
    row_district = _norm(row.get("district"))
    row_city = _norm(row.get("city"))
    if row_district and row_district in districts:
        score += 2
    if row_city and row_city in cities:
        score += 1
    return score


def assign_attractions(
    records: list[dict[str, Any]],
    areas: list[dict[str, Any]],
    config: dict[str, Any],
) -> _AssignmentResult:
    """Assign each attraction to the nearest eligible area centre within radius.

    District/city agreement is only a tie-breaker among near-equidistant areas;
    it never replaces coordinate proximity.
    """
    builder_cfg = config.get("profile_builder", {}) or {}
    tie_break_km = float(builder_cfg.get("assignment_tie_break_km", 1.0))
    large_district_threshold = int(builder_cfg.get("large_district_threshold", 20))
    configured_radii = builder_cfg.get("area_radii_km", {}) or {}

    usable_areas: list[dict[str, Any]] = []
    for area in areas:
        area_id = str(area.get("area_id") or "")
        try:
            centre_lat = float(area["centre_latitude"])
            centre_lon = float(area["centre_longitude"])
        except (KeyError, TypeError, ValueError):
            continue

        if area_id in configured_radii:
            try:
                radius_km = float(configured_radii[area_id])
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"Invalid configured radius for area '{area_id}': {configured_radii[area_id]!r}"
                ) from exc
            radius_source = "config"
        else:
            try:
                radius_km = float(area["radius_km"])
            except (KeyError, TypeError, ValueError):
                continue
            radius_source = "area_definitions.json"

        if not (-90.0 <= centre_lat <= 90.0 and -180.0 <= centre_lon <= 180.0 and radius_km > 0):
            continue
        area_view = dict(area)
        area_view["radius_km"] = radius_km
        area_view["radius_source"] = radius_source
        usable_areas.append(area_view)

    known_area_districts = {
        _norm(d)
        for area in usable_areas
        for d in area.get("districts", [])
        if is_filled(d)
    }

    result = _AssignmentResult()
    result.summary.total = len(records)
    result.summary.duplicate_names_flagged = sum(
        1 for r in records if bool(r.get("_duplicate_name_flag"))
    )
    district_counts: dict[str, int] = {}
    districts_without_area_counts: dict[str, int] = {}

    for row in records:
        district = str(row.get("district") or "unknown").strip() or "unknown"
        district_counts[district] = district_counts.get(district, 0) + 1
        if _norm(district) not in known_area_districts:
            districts_without_area_counts[district] = districts_without_area_counts.get(district, 0) + 1

        try:
            lat = float(row["latitude"])
            lon = float(row["longitude"])
        except (KeyError, TypeError, ValueError):
            result.assignments.append(
                AreaAssignment(
                    attraction_id=row.get("attraction_id"),
                    area_id=None,
                    status="unassigned",
                    reason="missing or invalid coordinates",
                )
            )
            result.summary.unassigned += 1
            result.summary.unassigned_by_district[district] = result.summary.unassigned_by_district.get(district, 0) + 1
            continue

        candidates: list[tuple[float, int, dict[str, Any], float]] = []
        for area in usable_areas:
            distance = haversine_km(lat, lon, float(area["centre_latitude"]), float(area["centre_longitude"]))
            if distance <= float(area["radius_km"]):
                candidates.append(
                    (distance, _district_city_bonus(row, area), area, distance)
                )

        if not candidates:
            result.assignments.append(
                AreaAssignment(
                    attraction_id=row.get("attraction_id"),
                    area_id=None,
                    status="unassigned",
                    reason="no area centre within radius",
                )
            )
            result.summary.unassigned += 1
            result.summary.unassigned_by_district[district] = result.summary.unassigned_by_district.get(district, 0) + 1
            continue

        best_distance = min(c[0] for c in candidates)
        near = [c for c in candidates if c[0] <= best_distance + tie_break_km]
        chosen = max(near, key=lambda c: (c[1], -c[0]))
        distance, bonus, area, _ = chosen
        tie_break = None
        if len(near) > 1:
            tie_break = f"district_city_bonus={bonus}" if bonus else "nearest distance"

        area_id = str(area["area_id"])
        result.assignments.append(
            AreaAssignment(
                attraction_id=row.get("attraction_id"),
                area_id=area_id,
                distance_km=round(distance, 3),
                status="assigned",
                tie_break=tie_break,
            )
        )
        result.summary.assigned += 1
        result.summary.per_area[area_id] = result.summary.per_area.get(area_id, 0) + 1

    result.summary.districts_without_area = {
        district: count
        for district, count in sorted(
            districts_without_area_counts.items(),
            key=lambda kv: (-kv[1], kv[0]),
        )
        if count >= large_district_threshold
    }
    return result
