"""Pydantic schemas for the Wandaraya disruption detection module."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

#: Allowed values for Disruption.source.
SOURCES = ("weather", "places", "complaint", "gps")

#: Allowed values for Disruption.category.
CATEGORIES = ("weather", "attraction", "transport", "user_report")

#: Allowed values for Disruption.severity, ordered weakest first.
SEVERITIES = ("step", "day", "plan")


class AffectedElement(BaseModel):
    """Itinerary element impacted by a disruption."""

    activity_name: str
    time_slot: str
    day: str
    location: str


class DisruptionReason(BaseModel):
    """Human-readable reason for a disruption."""

    short: str
    description: str
    details: str


class DetectedBy(BaseModel):
    """Provenance of a hybrid (rules + ML) disruption decision."""

    rules: List[str] = Field(default_factory=list)
    ml_classifier: bool = False
    ml_severity: str = "none"


class Disruption(BaseModel):
    """Structured disruption object consumed by the replanning pipeline."""

    disruption_id: str
    source: str
    category: str
    severity: str
    affected_element: AffectedElement
    reason: DisruptionReason
    confidence: float = Field(ge=0.0, le=1.0)
    requires_confirmation: bool
    prompt_id: Optional[str] = None
    detected_at: datetime
    detected_by: Optional[DetectedBy] = None


class DisruptionBatch(BaseModel):
    """Collection of disruptions detected in one pass."""

    disruptions: List[Disruption]
    detected_at: datetime


class DisruptionCheckRequest(BaseModel):
    """Request payload for disruption detection over a trip context."""

    location: Optional[Dict[str, Any]] = None
    place: Optional[Dict[str, Any]] = None
    itinerary: Optional[Dict[str, Any]] = None
    route_waypoints: Optional[List[Dict[str, Any]]] = None
    chat_message: str = ""
    planner: Optional[Dict[str, Any]] = None
    tz_offset_minutes: Optional[int] = None
    complaint_explicit: bool = False
    category_hint: Optional[str] = None


class DisruptionReportRequest(BaseModel):
    """Explicit user report (button/chip) of a disruption."""

    trip_context: Optional[Dict[str, Any]] = None
    category_chip: Optional[str] = None
    text: str = ""
    user_id: Optional[str] = None


class DisruptionConfirmRequest(BaseModel):
    """Resolve a maybe-complaint prompt."""

    prompt_id: str
    answer: Literal["yes", "no"]


__all__ = [
    "SOURCES",
    "CATEGORIES",
    "SEVERITIES",
    "AffectedElement",
    "DisruptionReason",
    "DetectedBy",
    "Disruption",
    "DisruptionBatch",
]