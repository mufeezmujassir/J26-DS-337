"""Strict load/clean stage for raw attraction exports.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

LOGGER = logging.getLogger(__name__)

JSON_TEXT_FIELDS = (
    "activity_details_json",
    "vibe_tags_json",
    "experience_tags_json",
    "best_visit_months_json",
    "opening_hours_json",
    "enriched_descriptions_json",
)


class LoadSummary(BaseModel):
    """Counters and warnings from one attraction load."""

    model_config = ConfigDict(extra="forbid")

    total_raw: int = 0
    total_kept: int = 0
    excluded: list[dict[str, str]] = Field(default_factory=list)
    merged: list[dict[str, Any]] = Field(default_factory=list)
    duplicate_names: list[dict[str, Any]] = Field(default_factory=list)
    parse_warnings: list[str] = Field(default_factory=list)
    decode_warning: str | None = None


@dataclass
class _LoadResult:
    """Internal mutable load accumulator."""

    records: list[dict[str, Any]] = field(default_factory=list)
    summary: LoadSummary = field(default_factory=LoadSummary)


def is_filled(value: Any) -> bool:
    """Return True if a value is non-empty after trimming/normalisation."""
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict, tuple, set)):
        return bool(value)
    return True


def parse_json_text_field(
    value: Any,
    field_name: str,
    row_index: int,
    warnings: list[str],
) -> Any:
    """Parse JSON stored as text; empty/malformed values become None with a warning."""
    if not is_filled(value):
        return None
    if isinstance(value, (dict, list)):
        return value if is_filled(value) else None
    try:
        parsed = json.loads(str(value))
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        warning = f"row {row_index}: malformed JSON in {field_name}: {exc}"
        warnings.append(warning)
        LOGGER.warning(warning)
        return None
    return parsed if is_filled(parsed) else None


def read_strict_json(path: Path) -> tuple[Any, str | None]:
    """Read JSON with strict UTF-8; return data and an optional decode warning."""
    try:
        raw = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        warning = f"strict UTF-8 decode failed for {path}: {exc}"
        LOGGER.error("%s; refusing silent replacement", warning)
        raise ValueError(warning) from exc
    return json.loads(raw), None


def _norm(value: Any) -> str:
    return str(value or "").strip().lower()


def _coord_key(row: dict[str, Any]) -> tuple[str, float | None, float | None]:
    """Return exact-duplicate key: name + latitude + longitude."""
    try:
        lat = float(row["latitude"]) if row.get("latitude") is not None else None
        lon = float(row["longitude"]) if row.get("longitude") is not None else None
    except (TypeError, ValueError):
        lat = None
        lon = None
    return (_norm(row.get("name")), lat, lon)


def load_attractions(
    input_path: str | Path,
    config: dict[str, Any],
) -> _LoadResult:
    """Load, parse, filter, and de-duplicate raw attraction records.
    """
    path = Path(input_path)
    payload, decode_warning = read_strict_json(path)
    if not isinstance(payload, list):
        raise ValueError(f"Expected a JSON list of attractions in {path}")

    builder_cfg = config.get("profile_builder", {}) or {}
    junk_patterns = [str(p).strip().lower() for p in builder_cfg.get("junk_patterns", []) if str(p).strip()]
    if "station" in junk_patterns:
        raise ValueError("profile_builder.junk_patterns must not contain 'station'; railway stations are valid attractions")

    result = _LoadResult()
    result.summary.decode_warning = decode_warning
    result.summary.total_raw = len(payload)

    seen_exact: dict[tuple[str, float | None, float | None], dict[str, Any]] = {}
    name_coords: dict[str, set[tuple[float | None, float | None]]] = {}

    for index, raw_row in enumerate(payload):
        if not isinstance(raw_row, dict):
            result.summary.excluded.append({"name": "", "reason": "row is not an object"})
            continue

        row = dict(raw_row)
        parsed: dict[str, Any] = {}
        for field_name in JSON_TEXT_FIELDS:
            parsed[field_name] = parse_json_text_field(
                row.get(field_name), field_name, index, result.summary.parse_warnings
            )
        row["_parsed_json_fields"] = parsed

        haystack = f"{row.get('name') or ''} {row.get('categories') or ''}".strip().lower()
        matched_junk = next((p for p in junk_patterns if p in haystack), None)
        if matched_junk:
            result.summary.excluded.append(
                {
                    "name": str(row.get("name") or ""),
                    "reason": f"junk pattern '{matched_junk}'",
                }
            )
            continue

        coord_key = _coord_key(row)
        if coord_key in seen_exact:
            existing = seen_exact[coord_key]
            result.summary.merged.append(
                {
                    "name": str(row.get("name") or ""),
                    "kept_attraction_id": existing.get("attraction_id"),
                    "merged_attraction_id": row.get("attraction_id"),
                    "reason": "same name and coordinates",
                }
            )
            continue

        name = str(row.get("name") or "").strip()
        coords = (coord_key[1], coord_key[2])
        if name:
            name_coords.setdefault(_norm(name), set()).add(coords)

        row["_duplicate_name_flag"] = False
        seen_exact[coord_key] = row
        result.records.append(row)

    for name, coords_set in name_coords.items():
        if len(coords_set) > 1:
            result.summary.duplicate_names.append(
                {"name": name, "distinct_coordinates": len(coords_set), "action": "kept"}
            )
            for row in result.records:
                if _norm(row.get("name")) == name:
                    row["_duplicate_name_flag"] = True

    result.summary.total_kept = len(result.records)
    LOGGER.info(
        "Loaded attractions: raw=%s kept=%s excluded=%s merged=%s duplicate_names=%s",
        result.summary.total_raw,
        result.summary.total_kept,
        len(result.summary.excluded),
        len(result.summary.merged),
        len(result.summary.duplicate_names),
    )
    return result
