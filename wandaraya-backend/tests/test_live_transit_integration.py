"""
Phase 11: Comprehensive Live Public Transport Tracking & Reoptimization Tests
==============================================================================
Uses clearly labeled SIMULATED_DEMO / mocked responses for tests only.
"""

from datetime import datetime, timedelta, timezone
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.routers import transit
from app.routers.routes import get_multimodal_graph
from app.schemas.transit import (
    LiveRouteRecalculateRequest,
    ProviderAccessStatus,
    TrainStatus,
    TransitDisruption,
    TransitVehiclePosition,
    VehicleStatus,
)
from app.services.graph import Edge, GraphMode, MultimodalGraph, Node
from app.services.live_transit_service import (
    LiveGraphOverlayService,
    LiveTransitTrackingEngine,
    TransitETAService,
)
from app.services.transit_providers import (
    CentralProvinceBusAdapter,
    CommunityTrainStatusAdapter,
    LankaMetroTransitAdapter,
    NTCBusTrackingAdapter,
    SouthernProvinceBusAdapter,
    SriLankaRailwayAdapter,
)


def _sample_transit_graph() -> MultimodalGraph:
    g = MultimodalGraph(graph_source="LOCAL_CSV_FALLBACK", data_version="test-v1")
    g.add_node(Node("rail_colombo", 6.9344, 79.8428, {"name": "Colombo Fort"}))
    g.add_node(Node("bus_colombo", 6.9360, 79.8500, {"name": "Pettah Bus"}))
    g.add_node(Node("rail_kandy", 7.2906, 80.6337, {"name": "Kandy Rail"}))
    g.add_node(Node("bus_kandy", 7.2920, 80.6350, {"name": "Kandy Bus"}))

    g.add_edge(Edge("rail_colombo", "rail_kandy", GraphMode.RAIL, False, {"distance_km": 115.0, "travel_time_min": 150.0, "cost_lkr": 250.0, "waiting_time_min": 10.0}))
    g.add_edge(Edge("bus_colombo", "bus_kandy", GraphMode.BUS, False, {"distance_km": 116.0, "travel_time_min": 190.0, "cost_lkr": 320.0, "waiting_time_min": 10.0}))
    g.add_edge(Edge("rail_colombo", "bus_colombo", GraphMode.WALKING, False, {"distance_km": 0.8, "travel_time_min": 10.0, "cost_lkr": 0.0}))
    g.add_edge(Edge("rail_kandy", "bus_kandy", GraphMode.WALKING, False, {"distance_km": 0.2, "travel_time_min": 3.0, "cost_lkr": 0.0}))
    return g


def test_providers_blocked_by_default_and_isolated():
    engine = LiveTransitTrackingEngine()
    statuses = engine.get_providers_status()
    assert len(statuses) == 6
    for st in statuses:
        assert st.access_status == ProviderAccessStatus.BLOCKED_BY_API_ACCESS
        assert st.api_configured is False


def test_provider_http_error_handling(monkeypatch):
    class FakeResp:
        def __init__(self, code, data=None):
            self.status_code = code
            self._data = data or []

        def json(self):
            return self._data

    class FakeClient:
        def __init__(self, code, data=None):
            self.code = code
            self.data = data

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def get(self, *args, **kwargs):
            return FakeResp(self.code, self.data)

    import httpx

    adapter = LankaMetroTransitAdapter(api_url="https://mock.lankametro.lk", api_key="test")
    monkeypatch.setattr(httpx, "Client", lambda **kw: FakeClient(401))
    assert adapter.fetch_live_vehicles() == []
    assert adapter.get_provider_info().access_status == ProviderAccessStatus.BLOCKED_BY_API_ACCESS

    monkeypatch.setattr(httpx, "Client", lambda **kw: FakeClient(429))
    assert adapter.fetch_live_vehicles() == []
    assert adapter.get_provider_info().access_status == ProviderAccessStatus.DEGRADED

    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **kw: FakeClient(200, [{"vehicle_id": "LMT_01", "route_id": "138", "latitude": 6.91, "longitude": 79.86, "speed": 30.0}]),
    )
    vehs = adapter.fetch_live_vehicles()
    assert len(vehs) == 1 and vehs[0].vehicle_id == "LMT_01"
    assert adapter.get_provider_info().access_status == ProviderAccessStatus.CONNECTED


def test_vehicle_tracking_freshness_stale_offline_and_invalid_coords():
    engine = LiveTransitTrackingEngine()
    now = datetime.now(timezone.utc)

    # Valid live position
    v_live = engine.ingest_vehicle_position(
        TransitVehiclePosition(
            vehicle_id="BUS_1", mode="bus", provider_id="ntc_national_bus",
            route_id="01", latitude=7.05, longitude=80.10, speed=32.0,
            observed_at=now - timedelta(seconds=20), source="SIMULATED_DEMO", source_type="SIMULATED_DEMO",
        ),
        now_utc=now,
    )
    assert v_live.service_status == VehicleStatus.LIVE

    # Stale position (> 120s for NTC) -> preserves position, marks STALE & LAST_KNOWN_GPS
    v_stale = engine.ingest_vehicle_position(
        TransitVehiclePosition(
            vehicle_id="BUS_2", mode="bus", provider_id="ntc_national_bus",
            route_id="01", latitude=7.10, longitude=80.20,
            observed_at=now - timedelta(seconds=200), source="SIMULATED_DEMO", source_type="LIVE_GPS",
        ),
        now_utc=now,
    )
    assert v_stale.service_status == VehicleStatus.STALE
    assert v_stale.source_type == "LAST_KNOWN_GPS"

    # Offline position (> 5x threshold)
    v_off = engine.ingest_vehicle_position(
        TransitVehiclePosition(
            vehicle_id="BUS_3", mode="bus", provider_id="ntc_national_bus",
            route_id="01", latitude=7.15, longitude=80.25,
            observed_at=now - timedelta(seconds=900), source="SIMULATED_DEMO", source_type="LIVE_GPS",
        ),
        now_utc=now,
    )
    assert v_off.service_status == VehicleStatus.OFFLINE

    # Invalid coordinates outside Sri Lanka -> UNKNOWN
    v_bad = engine.ingest_vehicle_position(
        TransitVehiclePosition(
            vehicle_id="BUS_BAD", mode="bus", provider_id="ntc_national_bus",
            route_id="01", latitude=51.5, longitude=-0.12,
            observed_at=now, source="SIMULATED_DEMO", source_type="SIMULATED_DEMO",
        ),
        now_utc=now,
    )
    assert v_bad.service_status == VehicleStatus.UNKNOWN and v_bad.latitude is None


def test_eta_bus_and_rail_and_timetable_fallback():
    now = datetime.now(timezone.utc)
    v = TransitVehiclePosition(
        vehicle_id="BUS_ETA", mode="bus", provider_id="ntc_national_bus",
        route_id="01", latitude=7.25, longitude=80.55, speed=30.0,
        observed_at=now, source="SIMULATED_DEMO", source_type="LIVE_GPS", service_status=VehicleStatus.LIVE,
    )
    eta_live = TransitETAService.calculate_bus_eta("bus_kandy", "Kandy", 7.2920, 80.6350, "01", vehicle=v, delay_minutes=10, now_utc=now)
    assert eta_live.delay_minutes == 10
    assert eta_live.source_type == "LIVE_GPS"
    assert eta_live.remaining_distance_km > 0

    eta_tt = TransitETAService.calculate_bus_eta("bus_kandy", "Kandy", 7.2920, 80.6350, "01", vehicle=None, now_utc=now)
    assert eta_tt.source_type == "TIMETABLE_ESTIMATE" and eta_tt.eta_confidence == "LOW"

    ts = TrainStatus(train_id="1005", route_id="main_line", delay_minutes=20, is_cancelled=False)
    ts_eta = TransitETAService.calculate_rail_eta(ts, remaining_stations=2, remaining_distance_km=20.0, now_utc=now)
    assert ts_eta.running_status == "DELAYED" and ts_eta.estimated_arrival is not None

    ts_cancel = TransitETAService.calculate_rail_eta(TrainStatus(train_id="1006", route_id="main_line", is_cancelled=True))
    assert ts_cancel.running_status == "CANCELLED" and ts_cancel.estimated_arrival is None


def test_live_graph_overlay_and_recalculation_scenarios():
    g = _sample_transit_graph()
    engine = LiveTransitTrackingEngine()
    overlay_svc = LiveGraphOverlayService(engine)

    # Scenario 1 & 2: Train cancellation forces fallback to Bus without mutating base graph
    engine.ingest_disruption(
        TransitDisruption(
            disruption_id="demo_rail_cancel",
            provider_id="sri_lanka_railways",
            route_id="rail_colombo->rail_kandy",
            mode="rail",
            disruption_type="CANCELLATION",
            is_cancelled=True,
            message="SIMULATED_DEMO: Rail line suspended",
        )
    )
    res = overlay_svc.recalculate_live_route(
        g,
        LiveRouteRecalculateRequest(origin="6.9344,79.8428", destination="7.2906,80.6337", optimization_preference="fastest"),
    )
    assert res["recalculation_triggered"] is True
    assert res["recommended_route"] is not None
    assert "bus" in res["recommended_route"]["modes"]
    # Static base graph must remain untouched
    assert g.get_edges("rail_colombo", "rail_kandy")[0].attributes.get("is_closed") is False


def test_transit_fastapi_endpoints():
    app = FastAPI()
    app.include_router(transit.router)
    g = _sample_transit_graph()
    app.dependency_overrides[get_multimodal_graph] = lambda: g
    client = TestClient(app)

    r_prov = client.get("/api/transit/providers/status")
    assert r_prov.status_code == 200
    assert r_prov.json()["summary"]["total"] == 6

    r_demo = client.post("/api/transit/demo/scenario", json={"scenario": "bus_delay", "route_id": "bus_colombo->bus_kandy", "delay_minutes": 25})
    assert r_demo.status_code == 200

    r_veh = client.get("/api/transit/vehicles/live")
    assert r_veh.status_code == 200
    assert r_veh.json()["total"] >= 1

    r_arr = client.get("/api/transit/stops/bus_kandy/arrivals?route_id=bus_colombo->bus_kandy")
    assert r_arr.status_code == 200

    r_clr = client.post("/api/transit/demo/scenario", json={"scenario": "clear"})
    assert r_clr.status_code == 200
