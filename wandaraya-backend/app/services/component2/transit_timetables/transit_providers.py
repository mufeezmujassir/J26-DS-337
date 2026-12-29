"""
Provider-Independent Public Transport Adapter Architecture for WANDARAYA Component 2.
=====================================================================================
Defines `TransitProviderInterface` and adapters for Sri Lankan bus and rail providers.
Strictly enforces zero-fabrication: providers without an authorized API endpoint/token
explicitly report `BLOCKED_BY_API_ACCESS` and never scrape restricted portals or
generate fake GPS coordinates.
"""

from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from app.schemas.transit import (
    ProviderAccessStatus,
    TrainStatus,
    TransitDisruption,
    TransitProvider,
    TransitRoute,
    TransitServiceAlert,
    TransitStopArrival,
    TransitVehiclePosition,
    VehicleStatus,
)

logger = logging.getLogger(__name__)


class TransitProviderInterface(ABC):
    """Abstract contract for every Sri Lankan public transport data provider."""

    provider_id: str
    name: str
    mode: str
    coverage: str
    freshness_threshold_sec: int = 120

    @abstractmethod
    def get_provider_info(self) -> TransitProvider:
        pass

    @abstractmethod
    def fetch_live_vehicles(self, route_id: Optional[str] = None) -> List[TransitVehiclePosition]:
        pass

    @abstractmethod
    def fetch_vehicle_details(self, vehicle_id: str) -> Optional[TransitVehiclePosition]:
        pass

    @abstractmethod
    def fetch_route_info(self, route_id: str) -> Optional[TransitRoute]:
        pass

    @abstractmethod
    def fetch_stop_arrivals(self, stop_id: str) -> List[TransitStopArrival]:
        pass

    @abstractmethod
    def fetch_service_status(self, route_id: Optional[str] = None) -> Dict[str, Any]:
        pass

    @abstractmethod
    def fetch_delays_and_cancellations(self, route_id: Optional[str] = None) -> List[TransitDisruption]:
        pass

    @abstractmethod
    def fetch_last_updated(self) -> Optional[datetime]:
        pass


class BaseAuthorizedTransitAdapter(TransitProviderInterface):
    """
    Shared resilient base adapter. Only queries an HTTP endpoint when an authorized
    base URL (and optional API key) is explicitly configured in environment variables.
    Otherwise returns `BLOCKED_BY_API_ACCESS` cleanly without failing other providers.
    """

    env_url_var: str = ""
    env_key_var: str = ""
    blocked_reason: str = "No authorized public REST/GTFS-RT API or institutional feed key configured."

    def __init__(self, api_url: Optional[str] = None, api_key: Optional[str] = None) -> None:
        self.api_url = (api_url or os.getenv(self.env_url_var, "")).strip()
        self.api_key = (api_key or os.getenv(self.env_key_var, "")).strip()
        self.last_checked_at: Optional[datetime] = None
        self.last_success_at: Optional[datetime] = None
        self.last_error: Optional[str] = None
        self._last_status: ProviderAccessStatus = (
            ProviderAccessStatus.CONNECTED if self.api_url else ProviderAccessStatus.BLOCKED_BY_API_ACCESS
        )

    def _headers(self) -> Dict[str, str]:
        h = {"Accept": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def _get_json(self, path: str, params: Optional[Dict[str, Any]] = None) -> Optional[Any]:
        self.last_checked_at = datetime.now(timezone.utc)
        if not self.api_url:
            self._last_status = ProviderAccessStatus.BLOCKED_BY_API_ACCESS
            self.last_error = self.blocked_reason
            return None
        try:
            url = f"{self.api_url.rstrip('/')}/{path.lstrip('/')}"
            with httpx.Client(timeout=2.0) as client:
                resp = client.get(url, params=params, headers=self._headers())
            if resp.status_code == 200:
                self.last_success_at = datetime.now(timezone.utc)
                self._last_status = ProviderAccessStatus.CONNECTED
                self.last_error = None
                return resp.json()
            if resp.status_code in (401, 403):
                self._last_status = ProviderAccessStatus.BLOCKED_BY_API_ACCESS
                self.last_error = f"Authentication failed (HTTP {resp.status_code})"
            elif resp.status_code == 429:
                self._last_status = ProviderAccessStatus.DEGRADED
                self.last_error = "Rate limit exceeded (HTTP 429)"
            else:
                self._last_status = ProviderAccessStatus.UNAVAILABLE
                self.last_error = f"Provider HTTP {resp.status_code}"
        except Exception as exc:
            self._last_status = ProviderAccessStatus.UNAVAILABLE
            self.last_error = str(exc)
        return None

    def get_provider_info(self) -> TransitProvider:
        return TransitProvider(
            provider_id=self.provider_id,
            name=self.name,
            mode=self.mode,
            coverage=self.coverage,
            access_status=self._last_status,
            freshness_threshold_sec=self.freshness_threshold_sec,
            last_checked_at=self.last_checked_at,
            last_success_at=self.last_success_at,
            error_message=self.last_error or (None if self.api_url else self.blocked_reason),
            api_configured=bool(self.api_url),
        )

    def fetch_live_vehicles(self, route_id: Optional[str] = None) -> List[TransitVehiclePosition]:
        params = {"route_id": route_id} if route_id else None
        raw = self._get_json("/vehicles/live", params=params)
        if not isinstance(raw, list):
            return []
        out: List[TransitVehiclePosition] = []
        for item in raw:
            if not isinstance(item, dict) or not item.get("vehicle_id"):
                continue
            try:
                out.append(
                    TransitVehiclePosition(
                        vehicle_id=str(item["vehicle_id"]),
                        mode=str(item.get("mode", self.mode)),
                        provider_id=self.provider_id,
                        route_id=str(item.get("route_id", route_id or "")),
                        trip_id=item.get("trip_id"),
                        latitude=item.get("latitude"),
                        longitude=item.get("longitude"),
                        speed=item.get("speed"),
                        bearing=item.get("bearing"),
                        next_stop_id=item.get("next_stop_id"),
                        observed_at=item.get("observed_at"),
                        source=self.name,
                        source_type=str(item.get("source_type", "LIVE_GPS")),
                        confidence=str(item.get("confidence", "HIGH")),
                        service_status=VehicleStatus(item.get("service_status", "LIVE")),
                    )
                )
            except Exception:
                continue
        return out

    def fetch_vehicle_details(self, vehicle_id: str) -> Optional[TransitVehiclePosition]:
        for v in self.fetch_live_vehicles():
            if v.vehicle_id == vehicle_id:
                return v
        return None

    def fetch_route_info(self, route_id: str) -> Optional[TransitRoute]:
        raw = self._get_json(f"/routes/{route_id}")
        if isinstance(raw, dict) and raw.get("route_id"):
            return TransitRoute(
                route_id=str(raw["route_id"]),
                provider_id=self.provider_id,
                route_number=raw.get("route_number"),
                route_name=str(raw.get("route_name", route_id)),
                mode=self.mode,
            )
        return None

    def fetch_stop_arrivals(self, stop_id: str) -> List[TransitStopArrival]:
        raw = self._get_json(f"/stops/{stop_id}/arrivals")
        if not isinstance(raw, list):
            return []
        arrivals: List[TransitStopArrival] = []
        for item in raw:
            if isinstance(item, dict) and item.get("route_id"):
                try:
                    arrivals.append(TransitStopArrival(**item))
                except Exception:
                    continue
        return arrivals

    def fetch_service_status(self, route_id: Optional[str] = None) -> Dict[str, Any]:
        info = self.get_provider_info()
        return {
            "provider_id": self.provider_id,
            "access_status": info.access_status.value,
            "route_id": route_id,
            "error_message": info.error_message,
        }

    def fetch_delays_and_cancellations(self, route_id: Optional[str] = None) -> List[TransitDisruption]:
        params = {"route_id": route_id} if route_id else None
        raw = self._get_json("/disruptions", params=params)
        if not isinstance(raw, list):
            return []
        out: List[TransitDisruption] = []
        for item in raw:
            if isinstance(item, dict) and item.get("route_id"):
                try:
                    out.append(
                        TransitDisruption(
                            disruption_id=str(item.get("disruption_id", f"{self.provider_id}_{item['route_id']}")),
                            provider_id=self.provider_id,
                            route_id=str(item["route_id"]),
                            mode=str(item.get("mode", self.mode)),
                            disruption_type=str(item.get("disruption_type", "DELAY")),
                            delay_minutes=int(item.get("delay_minutes", 0) or 0),
                            is_cancelled=bool(item.get("is_cancelled", False)),
                            message=str(item.get("message", "")),
                        )
                    )
                except Exception:
                    continue
        return out

    def fetch_last_updated(self) -> Optional[datetime]:
        return self.last_success_at


class LankaMetroTransitAdapter(BaseAuthorizedTransitAdapter):
    provider_id = "lmt_go"
    name = "Lanka Metro Transit (LMT-GO)"
    mode = "metro_bus"
    coverage = "Western Province / Metro Bus Corridors"
    freshness_threshold_sec = 60
    env_url_var = "LMT_GO_API_URL"
    env_key_var = "LMT_GO_API_KEY"
    blocked_reason = "BLOCKED_BY_API_ACCESS: LMT-GO (lankametro.lk) has no public open developer API; awaiting formal partner feed."


class CentralProvinceBusAdapter(BaseAuthorizedTransitAdapter):
    provider_id = "central_province_tsa"
    name = "Central Province Bus Live Tracking (TSA)"
    mode = "bus"
    coverage = "Central Province (Kandy, Matale, Nuwara Eliya)"
    freshness_threshold_sec = 90
    env_url_var = "CP_BUS_API_URL"
    env_key_var = "CP_BUS_API_KEY"
    blocked_reason = "BLOCKED_BY_API_ACCESS: tsa.cp.gov.lk/live_tracking/ has no authorized public REST/GTFS-RT API."


class SouthernProvinceBusAdapter(BaseAuthorizedTransitAdapter):
    provider_id = "southern_province_bus"
    name = "Southern Province Bus Tracking (SP Bus)"
    mode = "bus"
    coverage = "Southern Province (Galle, Matara, Hambantota)"
    freshness_threshold_sec = 90
    env_url_var = "SP_BUS_API_URL"
    env_key_var = "SP_BUS_API_KEY"
    blocked_reason = "BLOCKED_BY_API_ACCESS: Southern Province bus tracking requires authorized provincial authority API."


class NTCBusTrackingAdapter(BaseAuthorizedTransitAdapter):
    provider_id = "ntc_national_bus"
    name = "National Transport Commission (NTC) Bus Tracking"
    mode = "bus"
    coverage = "All-Island Inter-Provincial Corridors"
    freshness_threshold_sec = 120
    env_url_var = "NTC_TRACKING_API_URL"
    env_key_var = "NTC_TRACKING_API_KEY"
    blocked_reason = "BLOCKED_BY_API_ACCESS: NTC live GPS feed requires institutional API credentials (static fares active)."


class SriLankaRailwayAdapter(BaseAuthorizedTransitAdapter):
    provider_id = "sri_lanka_railways"
    name = "Sri Lanka Railways (SLR) Official Running Status"
    mode = "rail"
    coverage = "All-Island Railway Network (7 Corridors)"
    freshness_threshold_sec = 180
    env_url_var = "SLR_LIVE_API_URL"
    env_key_var = "SLR_LIVE_API_KEY"
    blocked_reason = "BLOCKED_BY_API_ACCESS: eservices.railway.gov.lk does not expose an authorized public live train-tracking API."

    def fetch_train_status(self, train_id: str) -> TrainStatus:
        raw = self._get_json(f"/trains/{train_id}/status")
        if isinstance(raw, dict) and raw.get("route_id"):
            return TrainStatus(
                train_id=train_id,
                train_name=raw.get("train_name"),
                route_id=str(raw["route_id"]),
                current_station=raw.get("current_station"),
                next_station=raw.get("next_station"),
                scheduled_arrival=raw.get("scheduled_arrival"),
                estimated_arrival=raw.get("estimated_arrival"),
                delay_minutes=int(raw.get("delay_minutes", 0) or 0),
                is_cancelled=bool(raw.get("is_cancelled", False)),
                running_status=str(raw.get("running_status", "UNKNOWN")),
                source_type=str(raw.get("source_type", "LIVE_GPS")),
                provider_id=self.provider_id,
            )
        return TrainStatus(
            train_id=train_id,
            route_id="unknown",
            running_status="UNKNOWN",
            source_type="TIMETABLE_ESTIMATE",
            provider_id=self.provider_id,
        )


class CommunityTrainStatusAdapter(BaseAuthorizedTransitAdapter):
    provider_id = "rdmns_community"
    name = "RDMNS Community Train Status"
    mode = "rail"
    coverage = "Major Sri Lankan Railway Lines"
    freshness_threshold_sec = 180
    env_url_var = "RDMNS_API_URL"
    env_key_var = "RDMNS_API_KEY"
    blocked_reason = "BLOCKED_BY_API_ACCESS: rdmns.lk requires explicit API authorization; restricted scraping prohibited."
