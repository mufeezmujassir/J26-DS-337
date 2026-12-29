"""
Tests for Multi-Stopover Routing, Scenic Stopover Detour/Visit Enrichment,
and Honest Telemetry Disclosure in POST /routes/best-select.
"""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.routers import routes
from app.routers.routes import get_multimodal_graph
from app.services.graph import Edge, GraphMode, MultimodalGraph, Node


def _build_stopover_test_graph() -> MultimodalGraph:
    g = MultimodalGraph()
    g.add_node(Node("colombo", lat=6.9271, lon=79.8612, properties={"name": "Colombo"}))
    g.add_node(Node("kegalle", lat=7.2513, lon=80.3464, properties={"name": "Kegalle"}))
    g.add_node(Node("kandy", lat=7.2906, lon=80.6337, properties={"name": "Kandy"}))
    g.add_node(Node("kurunegala", lat=7.4863, lon=80.3623, properties={"name": "Kurunegala"}))

    # Direct Colombo -> Kandy (shorter, skips Kegalle)
    g.add_edge(Edge("colombo", "kurunegala", GraphMode.ROAD, directed=False, attributes={"distance_km": 90.0, "travel_time_min": 120.0, "cost_lkr": 400.0}))
    g.add_edge(Edge("kurunegala", "kandy", GraphMode.ROAD, directed=False, attributes={"distance_km": 42.0, "travel_time_min": 60.0, "cost_lkr": 200.0}))

    # Via Kegalle stopover
    g.add_edge(Edge("colombo", "kegalle", GraphMode.BUS, directed=False, attributes={"distance_km": 78.0, "travel_time_min": 115.0, "cost_lkr": 260.0}))
    g.add_edge(Edge("kegalle", "kandy", GraphMode.BUS, directed=False, attributes={"distance_km": 38.0, "travel_time_min": 65.0, "cost_lkr": 150.0}))
    return g


def test_best_select_with_stopovers_scenic_and_telemetry(monkeypatch):
    from datetime import date
    from app.services.weather_risk_service import WeatherPointAssessment, weather_risk_service
    from app.services.flood_warning_service import FloodPointAssessment, flood_warning_service
    from app.services.warning_service import WarningAssessmentResult, STATUS_NONE_FOUND, warning_service

    monkeypatch.setattr(
        weather_risk_service,
        "assess_point_weather",
        lambda lat, lon, travel_date=None: WeatherPointAssessment(
            latitude=lat, longitude=lon, travel_date=travel_date or date.today(),
            available=True, status="NO_RISK_DETECTED", risk_level="NONE",
            precipitation_mm=0.0, wind_speed_mps=2.0, visibility_m=10000.0,
            weather_descriptions=["clear sky"],
        ),
    )
    monkeypatch.setattr(
        flood_warning_service,
        "assess_point_flood",
        lambda lat, lon, travel_date=None: FloodPointAssessment(
            latitude=lat, longitude=lon, travel_date=travel_date or date.today(),
            available=True, flood_warning_level="NONE", flood_risk_score=0.0,
            source="GLOFAS_LIVE",
        ),
    )
    monkeypatch.setattr(
        warning_service,
        "check_official_landslide_warnings",
        lambda coords, **kwargs: WarningAssessmentResult(
            warning_status=STATUS_NONE_FOUND,
            official_source="NBRO_MOCK",
            retrieval_time_utc="2026-01-01T00:00:00Z",
            data_freshness_seconds=0.0,
            source_status="MOCK_VERIFIED",
            active_warnings=[],
        ),
    )
    app = FastAPI()
    app.include_router(routes.router)
    g = _build_stopover_test_graph()
    app.dependency_overrides[get_multimodal_graph] = lambda: g

    client = TestClient(app)
    resp = client.post(
        "/routes/best-select",
        json={
            "origin": "Colombo",
            "origin_coord": {"latitude": 6.9271, "longitude": 79.8612},
            "destination": "Kandy",
            "destination_coord": {"latitude": 7.2906, "longitude": 80.6337},
            "stopovers": [{"name": "Kegalle", "latitude": 7.2513, "longitude": 80.3464}],
            "optimization_preference": "best_balanced",
            "include_scenic_stopovers": True,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["stopovers"]) == 1
    assert data["stopovers"][0]["node_id"] == "kegalle"
    rec = data["recommended_route"]
    assert rec is not None
    assert "kegalle" in rec["nodes"]

    # Scenic places include detour & visit duration metadata when matched
    assert isinstance(data["scenic_places"], list)
    if data["scenic_places"]:
        sp0 = data["scenic_places"][0]
        assert "detour_distance_km" in sp0
        assert "estimated_extra_travel_min" in sp0
        assert "recommended_visit_duration_min" in sp0

    # Honest telemetry status disclosure
    tel = data["telemetry_and_coverage_status"]
    assert tel["dmc_cap_flood_feed"] == "NOT_INTEGRATED"
    assert tel["live_traffic_feed"] == "NOT_INTEGRATED"
    assert tel["road_condition_and_accidents"] == "NOT_INTEGRATED"
