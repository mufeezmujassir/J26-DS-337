"""
WANDARAYA Component 2: Live Public Transport Tracking & Route Recalculation Router
=================================================================================
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.routers.routes import get_multimodal_graph
from app.schemas.transit import (
    LiveRouteRecalculateRequest,
    TrainStatus,
    TransitDisruption,
    TransitVehiclePosition,
    VehicleStatus,
)
from app.services.graph import MultimodalGraph
from app.services.live_transit_service import (
    live_graph_overlay_service,
    live_transit_engine,
    transit_eta_service,
)
from app.services.train_timetable_service import train_timetable_service
from app.services.metro_bus_service import metro_bus_service

router = APIRouter(prefix="/api/transit", tags=["Live Public Transport Tracking"])


class DemoScenarioRequest(BaseModel):
    scenario: str = "bus_delay"  # "bus_delay" | "train_cancellation" | "clear"
    route_id: str = "bus_colombo->bus_kandy"
    delay_minutes: int = 25


@router.get("/providers")
async def list_transit_providers() -> Dict[str, Any]:
    providers = live_transit_engine.get_providers_status()
    return {
        "status": "success",
        "count": len(providers),
        "providers": [p.model_dump(mode="json") for p in providers],
    }


@router.get("/providers/status")
async def get_transit_providers_status() -> Dict[str, Any]:
    providers = live_transit_engine.get_providers_status()
    connected = sum(1 for p in providers if p.access_status.value == "CONNECTED")
    blocked = sum(1 for p in providers if p.access_status.value == "BLOCKED_BY_API_ACCESS")
    return {
        "status": "success",
        "summary": {
            "total": len(providers),
            "connected": connected,
            "blocked_by_api_access": blocked,
        },
        "providers": [p.model_dump(mode="json") for p in providers],
    }


@router.get("/vehicles/live")
async def get_live_vehicles(
    mode: Optional[str] = Query(None, description="Filter by mode: bus, metro_bus, rail"),
    provider_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> Dict[str, Any]:
    vehicles = live_transit_engine.collect_live_updates()
    if mode:
        vehicles = [v for v in vehicles if v.mode.lower() == mode.lower()]
    if provider_id:
        vehicles = [v for v in vehicles if v.provider_id == provider_id]
    total = len(vehicles)
    sliced = vehicles[offset : offset + limit]
    return {
        "status": "success",
        "total": total,
        "limit": limit,
        "offset": offset,
        "vehicles": [v.model_dump(mode="json") for v in sliced],
    }


@router.get("/vehicles/{vehicle_id}")
async def get_vehicle_details(vehicle_id: str) -> Dict[str, Any]:
    v = live_transit_engine.get_vehicle(vehicle_id)
    if not v:
        raise HTTPException(status_code=404, detail=f"Vehicle '{vehicle_id}' not found or provider blocked.")
    return {"status": "success", "vehicle": v.model_dump(mode="json")}


@router.get("/routes/{route_id}/vehicles")
async def get_route_vehicles(route_id: str) -> Dict[str, Any]:
    vehicles = live_transit_engine.collect_live_updates(route_id=route_id)
    return {
        "status": "success",
        "route_id": route_id,
        "count": len(vehicles),
        "vehicles": [v.model_dump(mode="json") for v in vehicles],
    }


@router.get("/stops/{stop_id}/arrivals")
async def get_stop_arrivals(
    stop_id: str,
    route_id: str = Query("default_route"),
    graph: MultimodalGraph = Depends(get_multimodal_graph),
) -> Dict[str, Any]:
    node = graph.get_node(stop_id)
    stop_name = (node.properties.get("name") if node else None) or stop_id
    stop_lat = node.lat if (node and node.lat is not None) else 6.9344
    stop_lon = node.lon if (node and node.lon is not None) else 79.8428

    vehicles = live_transit_engine.collect_live_updates()
    matching = [v for v in vehicles if v.next_stop_id == stop_id or v.route_id == route_id]
    arrivals = []
    for v in matching:
        disr = [d for d in live_transit_engine.active_disruptions.values() if d.route_id == v.route_id]
        delay_m = max((d.delay_minutes for d in disr), default=0)
        arrivals.append(
            transit_eta_service.calculate_bus_eta(
                stop_id=stop_id,
                stop_name=stop_name,
                stop_lat=stop_lat,
                stop_lon=stop_lon,
                route_id=v.route_id,
                vehicle=v,
                delay_minutes=delay_m,
            ).model_dump(mode="json")
        )
    if not arrivals:
        arrivals.append(
            transit_eta_service.calculate_bus_eta(
                stop_id=stop_id,
                stop_name=stop_name,
                stop_lat=stop_lat,
                stop_lon=stop_lon,
                route_id=route_id,
                vehicle=None,
            ).model_dump(mode="json")
        )
    return {"status": "success", "stop_id": stop_id, "stop_name": stop_name, "arrivals": arrivals}


@router.get("/trains/{train_id}/status")
async def get_train_status(train_id: str) -> Dict[str, Any]:
    if train_id in live_transit_engine.train_statuses:
        ts = live_transit_engine.train_statuses[train_id]
    else:
        slr = live_transit_engine.providers.get("sri_lanka_railways")
        ts = slr.fetch_train_status(train_id) if hasattr(slr, "fetch_train_status") else TrainStatus(train_id=train_id, route_id="unknown")
    eta_ts = transit_eta_service.calculate_rail_eta(ts)
    return {"status": "success", "train_status": eta_ts.model_dump(mode="json")}


@router.get("/routes/{route_id}/disruptions")
async def get_route_disruptions(route_id: str) -> Dict[str, Any]:
    disruptions = live_transit_engine.get_disruptions(route_id=route_id)
    return {
        "status": "success",
        "route_id": route_id,
        "count": len(disruptions),
        "disruptions": [d.model_dump(mode="json") for d in disruptions],
    }


@router.post("/routes/recalculate")
async def recalculate_live_route(
    payload: LiveRouteRecalculateRequest,
    graph: MultimodalGraph = Depends(get_multimodal_graph),
) -> Dict[str, Any]:
    try:
        return live_graph_overlay_service.recalculate_live_route(graph, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/routes/{route_id}/live-status")
async def get_route_live_status(route_id: str) -> Dict[str, Any]:
    vehicles = live_transit_engine.collect_live_updates(route_id=route_id)
    disruptions = live_transit_engine.get_disruptions(route_id=route_id)
    return {
        "status": "success",
        "route_id": route_id,
        "vehicles_count": len(vehicles),
        "disruptions_count": len(disruptions),
        "vehicles": [v.model_dump(mode="json") for v in vehicles],
        "disruptions": [d.model_dump(mode="json") for d in disruptions],
        "providers_status": [p.model_dump(mode="json") for p in live_transit_engine.get_providers_status()],
    }


@router.post("/demo/scenario")
async def trigger_simulated_demo_scenario(payload: DemoScenarioRequest) -> Dict[str, Any]:
    """
    Clearly labeled SIMULATED_DEMO endpoint for Phase 12 demonstrations when
    authorized external Sri Lankan transit APIs are BLOCKED_BY_API_ACCESS.
    """
    if payload.scenario == "clear":
        live_transit_engine.clear_simulated_demo()
        return {"status": "cleared", "source_type": "SIMULATED_DEMO"}

    now = datetime.now(timezone.utc)
    if payload.scenario == "train_cancellation":
        live_transit_engine.ingest_disruption(
            TransitDisruption(
                disruption_id=f"demo_cancel_{payload.route_id}",
                provider_id="sri_lanka_railways",
                route_id=payload.route_id,
                mode="rail",
                disruption_type="CANCELLATION",
                is_cancelled=True,
                message="SIMULATED_DEMO: Intercity Express Train cancelled due to operational disruption.",
                observed_at=now,
            )
        )
        live_transit_engine.ingest_train_status(
            TrainStatus(
                train_id="1005_PODI_MENIKE",
                train_name="Podi Menike (SIMULATED_DEMO)",
                route_id=payload.route_id,
                is_cancelled=True,
                running_status="CANCELLED",
                source_type="SIMULATED_DEMO",
                provider_id="sri_lanka_railways",
            )
        )
    else:
        live_transit_engine.ingest_vehicle_position(
            TransitVehiclePosition(
                vehicle_id="DEMO_BUS_ND_4512",
                mode="bus",
                provider_id="ntc_national_bus",
                route_id=payload.route_id,
                trip_id="TRIP_DEMO_01",
                latitude=7.1250,
                longitude=80.1950,
                speed=22.0,
                bearing=65.0,
                next_stop_id="bus_kegalle",
                observed_at=now,
                source="NTC (SIMULATED_DEMO)",
                source_type="SIMULATED_DEMO",
                confidence="MODERATE",
                service_status=VehicleStatus.DELAYED,
            ),
            now_utc=now,
        )
        live_transit_engine.ingest_disruption(
            TransitDisruption(
                disruption_id=f"demo_delay_{payload.route_id}",
                provider_id="ntc_national_bus",
                route_id=payload.route_id,
                mode="bus",
                disruption_type="DELAY",
                delay_minutes=payload.delay_minutes,
                is_cancelled=False,
                message=f"SIMULATED_DEMO: Bus delayed by {payload.delay_minutes} min along corridor.",
                observed_at=now,
            )
        )
    return {"status": "active", "scenario": payload.scenario, "source_type": "SIMULATED_DEMO"}


@router.get("/trains/timetable")
async def get_train_timetable(
    origin: Optional[str] = Query(None, description="Origin station filter, e.g., 'Colombo Fort'"),
    destination: Optional[str] = Query(None, description="Destination station filter, e.g., 'Kandy', 'Badulla'"),
    after_time: Optional[str] = Query(None, description="Optional HH:MM filter to compute exact wait_minutes"),
) -> Dict[str, Any]:
    """
    Returns Sri Lanka Railways timetable schedules (synced from induwara.lk into PostgreSQL).
    Clearly labeled TIMETABLE_SCHEDULE (not live GPS).
    """
    schedules = train_timetable_service.get_schedules(
        origin=origin,
        destination=destination,
        after_time=after_time,
    )
    return {
        "status": "success",
        "source_type": "TIMETABLE_SCHEDULE",
        "data_source": train_timetable_service._data_source,
        "count": len(schedules),
        "schedules": schedules,
    }


@router.post("/trains/timetable/sync")
async def sync_train_timetable() -> Dict[str, Any]:
    """Fetches and persists the latest Sri Lanka train timetable from induwara.lk into PostgreSQL."""
    return train_timetable_service.sync_from_induwara()


@router.get("/metro-bus/timetable")
async def get_metro_bus_timetable(
    origin: Optional[str] = Query(None, description="Origin stop, e.g., 'Colombo Fort', 'Makumbura'"),
    destination: Optional[str] = Query(None, description="Destination stop, e.g., 'Makumbura', 'Kadawatha'"),
    after_time: Optional[str] = Query(None, description="Optional HH:MM filter to compute wait_minutes"),
) -> Dict[str, Any]:
    """Returns Metro Bus schedules (synced from metrobus.lk into PostgreSQL)."""
    schedules = metro_bus_service.get_schedules(origin=origin, destination=destination, after_time=after_time)
    return {
        "status": "success",
        "source_type": "TIMETABLE_SCHEDULE",
        "data_source": metro_bus_service._data_source,
        "count": len(schedules),
        "schedules": schedules,
    }


@router.get("/metro-bus/fare")
async def get_metro_bus_fare(
    origin: str = Query(..., description="Origin Metro Bus stop"),
    destination: str = Query(..., description="Destination Metro Bus stop"),
) -> Dict[str, Any]:
    """Returns verified Metro Bus fare from metrobus.lk / PostgreSQL."""
    return metro_bus_service.get_live_fare(origin=origin, destination=destination)


@router.post("/metro-bus/sync")
async def sync_metro_bus_timetables() -> Dict[str, Any]:
    """Fetches and persists Metro Bus timetables from metrobus.lk into PostgreSQL."""
    return metro_bus_service.sync_corridors()
