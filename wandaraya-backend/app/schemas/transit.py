"""
Standardized Common Transit Data Models for WANDARAYA Component 2.
Supports bus, metro bus, and railway services without conflating their structures.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class VehicleStatus(str, Enum):
    LIVE = "LIVE"
    DELAYED = "DELAYED"
    STALE = "STALE"
    OFFLINE = "OFFLINE"
    UNKNOWN = "UNKNOWN"


class ProviderAccessStatus(str, Enum):
    CONNECTED = "CONNECTED"
    BLOCKED_BY_API_ACCESS = "BLOCKED_BY_API_ACCESS"
    DEGRADED = "DEGRADED"
    UNAVAILABLE = "UNAVAILABLE"


class TransitProvider(BaseModel):
    provider_id: str
    name: str
    mode: str  # "bus" | "metro_bus" | "rail"
    coverage: str
    access_status: ProviderAccessStatus = ProviderAccessStatus.BLOCKED_BY_API_ACCESS
    freshness_threshold_sec: int = 120
    last_checked_at: Optional[datetime] = None
    last_success_at: Optional[datetime] = None
    error_message: Optional[str] = None
    api_configured: bool = False


class TransitRoute(BaseModel):
    route_id: str
    provider_id: str
    route_number: Optional[str] = None
    route_name: str
    mode: str
    origin_stop_id: Optional[str] = None
    destination_stop_id: Optional[str] = None


class TransitTrip(BaseModel):
    trip_id: str
    route_id: str
    provider_id: str
    mode: str
    scheduled_departure: Optional[datetime] = None
    scheduled_arrival: Optional[datetime] = None
    service_status: str = "SCHEDULED"


class TransitVehiclePosition(BaseModel):
    vehicle_id: str
    mode: str  # "bus" | "metro_bus" | "rail"
    provider_id: str
    route_id: str
    trip_id: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    speed: Optional[float] = None  # km/h
    bearing: Optional[float] = None
    next_stop_id: Optional[str] = None
    observed_at: Optional[datetime] = None
    received_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str
    source_type: str = "LIVE_GPS"  # "LIVE_GPS" | "LAST_KNOWN_GPS" | "TIMETABLE_ESTIMATE" | "SIMULATED_DEMO"
    confidence: str = "HIGH"       # "HIGH" | "MODERATE" | "LOW"
    service_status: VehicleStatus = VehicleStatus.UNKNOWN


class TransitStop(BaseModel):
    stop_id: str
    name: str
    mode: str
    latitude: float
    longitude: float
    district: Optional[str] = None


class TransitStopArrival(BaseModel):
    stop_id: str
    stop_name: Optional[str] = None
    route_id: str
    trip_id: Optional[str] = None
    vehicle_id: Optional[str] = None
    mode: str
    scheduled_arrival: Optional[datetime] = None
    estimated_arrival: Optional[datetime] = None
    delay_minutes: int = 0
    remaining_distance_km: Optional[float] = None
    data_freshness_seconds: Optional[float] = None
    source_type: str = "TIMETABLE_ESTIMATE"
    eta_confidence: str = "LOW"
    status: str = "ON_TIME"


class TransitServiceAlert(BaseModel):
    alert_id: str
    provider_id: str
    route_id: Optional[str] = None
    trip_id: Optional[str] = None
    mode: str
    severity: str = "INFO"  # "INFO" | "DELAY" | "CANCELLATION" | "DISRUPTION"
    headline: str
    description: Optional[str] = None
    effective_from: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    source_type: str = "OFFICIAL_FEED"


class TransitDelay(BaseModel):
    route_id: str
    trip_id: Optional[str] = None
    vehicle_id: Optional[str] = None
    mode: str
    delay_minutes: int
    reason: Optional[str] = None
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TransitDisruption(BaseModel):
    disruption_id: str
    provider_id: str
    route_id: str
    mode: str
    disruption_type: str  # "DELAY" | "CANCELLATION" | "DIVERSION"
    delay_minutes: int = 0
    is_cancelled: bool = False
    message: str
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TrainStatus(BaseModel):
    train_id: str
    train_name: Optional[str] = None
    route_id: str
    current_station: Optional[str] = None
    next_station: Optional[str] = None
    scheduled_arrival: Optional[datetime] = None
    estimated_arrival: Optional[datetime] = None
    delay_minutes: int = 0
    is_cancelled: bool = False
    running_status: str = "UNKNOWN"  # "ON_TIME" | "DELAYED" | "CANCELLED" | "UNKNOWN"
    data_freshness_seconds: Optional[float] = None
    source_type: str = "TIMETABLE_ESTIMATE"
    provider_id: str = "sri_lanka_railways"


class LiveRouteRecalculateRequest(BaseModel):
    origin: str
    destination: str
    optimization_preference: str = "best_balanced"
    max_budget_lkr: Optional[float] = None
    max_duration_min: Optional[float] = None
    max_transfers: Optional[int] = None
    allowed_modes: Optional[List[str]] = None
    excluded_modes: Optional[List[str]] = None
    current_route_id: Optional[str] = None
    affected_edge_keys: Optional[List[str]] = None
