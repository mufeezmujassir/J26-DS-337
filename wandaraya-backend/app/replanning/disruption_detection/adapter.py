"""Adapter helpers for handing disruptions to the dynamic replanner."""

from __future__ import annotations

from typing import Any, Dict

from app.schemas.disruption import Disruption


def disruption_to_replanner_dict(d: Disruption) -> Dict[str, Any]:
    """Convert a Disruption into the dict shape expected by DynamicReplanner.

    The replanner reads ``disruption_id``, ``severity`` (step/day/plan), and
    ``affected_element`` (dict with activity_name/time_slot/day/location). Source
    and category are included for downstream logging/selection context.
    """
    return {
        "disruption_id": d.disruption_id,
        "severity": d.severity,
        "affected_element": d.affected_element.model_dump(),
        "source": d.source,
        "category": d.category,
    }
