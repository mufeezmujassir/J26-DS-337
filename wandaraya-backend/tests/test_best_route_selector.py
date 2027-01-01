"""
Comprehensive Validation Suite for WANDARAYA Component 2 Best Route Selection Model.
Covers:
  - Preference profile weight normalization (6 profiles + custom)
  - Hard feasibility filtering & NO_FEASIBLE_ROUTE diagnostics (never fabricates)
  - Min-max normalization + missing-value uncertainty policy
  - Pareto non-dominated filtering
  - Region-fair segment-level risk R_i = f(H_i, E_i, W_i, Q_i) & length-weighted aggregation
  - Temporal decay & consistency across different journeys
  - Jaccard edge deduplication
  - End-to-end FastAPI endpoint validation
"""

from datetime import date
import pytest
from fastapi.testclient import TestClient

from app.services.best_route_selector import (
    BestRouteSelector,
    RouteSelectionPreferences,
    SafetyPreferences,
    compute_pareto_front_flags,
    deduplicate_candidates,
    normalize_objectives_minmax,
    normalize_preference_weights,
)
from app.services.environmental_risk_service import EnvironmentalRiskService
from app.services.landslide_service import LandslideService, compute_temporal_decay_weight
from app.services.dijkstra import DijkstraRouter
from app.services.graph import MultimodalGraph, Node, Edge, GraphMode


def _make_sample_candidate(
    route_id: str,
    name: str,
    mode: str,
    dist_km: float,
    time_min: float,
    cost_lkr,
    coords,
    from_n: str = "A",
    to_n: str = "B",
):
    return {
        "route_id": route_id,
        "route_name": name,
        "source_algorithm": "DIJKSTRA",
        "nodes": [from_n, to_n],
        "segments": [
            {
                "segment_id": f"{from_n}->{to_n}",
                "from_node": from_n,
                "to_node": to_n,
                "from_name": from_n,
                "to_name": to_n,
                "mode": mode,
                "distance_km": dist_km,
                "travel_time_min": time_min,
                "fare_lkr": cost_lkr,
                "coords": coords,
            }
        ],
    }


def test_preference_profiles_sum_to_one_and_custom_normalization():
    for pref in ("best_balanced", "safest", "fastest", "cheapest", "shortest", "min_transfer"):
        w, canon, _ = normalize_preference_weights(pref)
        assert canon == pref
        assert abs(sum(w.values()) - 1.0) < 1e-6
        assert all(v >= 0.0 for v in w.values())

    # Balanced weights match agreed research defaults
    w_bal, _, _ = normalize_preference_weights("best_balanced")
    assert w_bal == {"risk": 0.40, "time": 0.35, "cost": 0.15, "distance": 0.10, "transfers": 0.00}

    # Custom weights normalized cleanly
    w_cust, canon_c, _ = normalize_preference_weights("custom", {"risk": 2, "time": 2, "cost": 1, "distance": 0, "transfers": 0})
    assert canon_c == "custom"
    assert abs(sum(w_cust.values()) - 1.0) < 1e-6
    assert w_cust["risk"] == 0.4 and w_cust["time"] == 0.4 and w_cust["cost"] == 0.2

    with pytest.raises(ValueError):
        normalize_preference_weights("custom", {"risk": -1.0, "time": 1.0})


def test_minmax_normalization_and_missing_value_policy():
    cands = [
        {"route_id": "r1", "route_risk": 10.0, "travel_time_min": 60.0, "total_cost_lkr": 200.0, "distance_km": 50.0, "transfers": 0},
        {"route_id": "r2", "route_risk": 50.0, "travel_time_min": 120.0, "total_cost_lkr": None, "distance_km": 50.0, "transfers": 2},
    ]
    normalize_objectives_minmax(cands, missing_policy_penalty=0.75)

    assert cands[0]["normalized_objectives"]["risk"] == 0.0
    assert cands[1]["normalized_objectives"]["risk"] == 1.0
    # Identical min == max -> 0.0
    assert cands[0]["normalized_objectives"]["distance"] == 0.0
    assert cands[1]["normalized_objectives"]["distance"] == 0.0
    # Missing cost MUST NOT become 0.0
    assert cands[1]["normalized_objectives"]["cost"] == 0.75
    assert "cost" in cands[1]["missing_objectives"]


def test_pareto_dominance_filtering():
    cands = [
        {"route_id": "dom_winner", "route_risk": 10.0, "travel_time_min": 60.0, "total_cost_lkr": 150.0, "distance_km": 40.0, "transfers": 0},
        {"route_id": "dominated", "route_risk": 25.0, "travel_time_min": 75.0, "total_cost_lkr": 200.0, "distance_km": 45.0, "transfers": 1},
        {"route_id": "tradeoff_fast", "route_risk": 30.0, "travel_time_min": 45.0, "total_cost_lkr": 300.0, "distance_km": 42.0, "transfers": 0},
    ]
    pareto = compute_pareto_front_flags(cands)
    pareto_ids = {p["route_id"] for p in pareto}
    assert pareto_ids == {"dom_winner", "tradeoff_fast"}
    assert cands[1]["is_pareto_optimal"] is False


def test_hard_feasibility_constraints_never_silently_relaxed():
    selector = BestRouteSelector()
    # Jaffna flat corridor with live calm weather
    w_calm = {
        (9.66, 80.02): {"available": True, "status": "LIVE", "precipitation_mm": 0.0, "wind_speed_mps": 4.0, "visibility_m": 10000.0, "weather_descriptions": ["clear sky"], "risk_level": "NONE"},
    }
    cands = [
        _make_sample_candidate("bus_r", "Bus Route", "bus", 60.0, 90.0, 220.0, [[9.66, 80.02], [9.38, 80.38]]),
        _make_sample_candidate("rail_r", "Rail Route", "rail", 62.0, 75.0, 150.0, [[9.66, 80.02], [9.38, 80.38]]),
    ]
    prefs = RouteSelectionPreferences(
        optimization_preference="best_balanced",
        max_budget_lkr=100.0,  # Strict budget below cheapest 150 LKR
    )
    res = selector.select_best_routes(cands, prefs, weather_by_point=w_calm)
    assert res["status"] == "NO_FEASIBLE_ROUTE"
    assert res["recommended_route"] is None
    assert res["ranked_routes"] == []
    assert any("150" in s for s in res["feasibility_diagnostics"]["suggestions"])


def test_region_fair_coastal_storm_and_consistency():
    env = EnvironmentalRiskService()
    # Flat coastal Colombo-Negombo segment under severe cyclone/flooding (outside NBRO hill-country LHZM)
    storm_weather = {
        "available": True,
        "status": "LIVE",
        "precipitation_mm": 115.0,
        "wind_speed_mps": 22.0,
        "visibility_m": 400.0,
        "weather_descriptions": ["heavy thunderstorm"],
        "risk_level": "HIGH",
    }
    seg_coords = [(6.9389, 79.8542), (7.2008, 79.8737)]
    r1 = env.evaluate_segment_risk(seg_coords, mode="bus", distance_km=38.0, travel_date=date(2026, 12, 13), weather_snapshot=storm_weather)
    r2 = env.evaluate_segment_risk(seg_coords, mode="bus", distance_km=38.0, travel_date=date(2026, 12, 13), weather_snapshot=storm_weather)

    # Coastal storm must not be artificially capped at 30/100
    assert r1["regional_regime"] == "HYDRO_METEOROLOGICAL_PLAIN"
    assert r1["segment_risk"] >= 65.0
    # Consistency: identical segment + identical conditions = identical risk across calls
    assert r1["segment_risk"] == r2["segment_risk"]

    # Missing weather must NOT return 0.0 risk
    missing_weather = {"available": False, "status": "UNKNOWN", "precipitation_mm": 0.0}
    r_miss = env.evaluate_segment_risk(seg_coords, mode="bus", distance_km=43.0, travel_date=date(2026, 12, 13), weather_snapshot=missing_weather)
    assert r_miss["segment_risk"] > 0.0
    assert r_miss["q_coverage_pct"] < 50.0
    assert r_miss["safety_score"] is None


def test_temporal_decay_weights_recent_higher_than_old():
    w_recent = compute_temporal_decay_weight("2025-11-10", reference_year=2026)
    w_old = compute_temporal_decay_weight("2011-05-01", reference_year=2026)
    assert w_recent > w_old
    assert 0.35 <= w_old < 0.50


def test_min_transfer_dijkstra_objective():
    g = MultimodalGraph()
    for nid in ("S", "A", "B", "D"):
        g.add_node(Node(nid, lat=7.0, lon=80.0))
    # Direct bus S -> D (0 transfers, 120 min)
    g.add_edge(Edge("S", "D", GraphMode.BUS, True, {"distance_km": 50.0, "travel_time_min": 120.0, "cost_lkr": 200.0}))
    # Faster 2-transfer route S -> A -> B -> D (90 min, 2 walking/transfer hops)
    g.add_edge(Edge("S", "A", GraphMode.WALKING, True, {"distance_km": 0.5, "travel_time_min": 6.0, "cost_lkr": 0.0, "transfer_type": "walk_to_rail"}))
    g.add_edge(Edge("A", "B", GraphMode.RAIL, True, {"distance_km": 48.0, "travel_time_min": 78.0, "cost_lkr": 120.0}))
    g.add_edge(Edge("B", "D", GraphMode.WALKING, True, {"distance_km": 0.5, "travel_time_min": 6.0, "cost_lkr": 0.0, "transfer_type": "rail_to_dest"}))

    res = DijkstraRouter(g, objective="min_transfer").route("S", "D")
    assert res.nodes == ["S", "D"]
    assert res.transfers_count == 0


def test_preference_profiles_change_selected_winner():
    selector = BestRouteSelector()
    w_calm = {
        (6.93, 79.85): {"available": True, "status": "LIVE", "precipitation_mm": 0.0, "wind_speed_mps": 3.0, "visibility_m": 10000.0, "weather_descriptions": ["clear"], "risk_level": "NONE"},
    }
    # Candidate 1: Express Car (fast 60 min, costly 1500 LKR, 95 km)
    c_fast = _make_sample_candidate("fast_car", "Expressway Car", "car", 95.0, 60.0, 1500.0, [[6.93, 79.85], [7.20, 79.84]])
    # Candidate 2: Cheap Train (slower 140 min, cheap 180 LKR, 105 km)
    c_cheap = _make_sample_candidate("cheap_rail", "Commuter Rail", "rail", 105.0, 140.0, 180.0, [[6.93, 79.85], [7.20, 79.84]])
    # Candidate 3: Short Bus (short 82 km, 115 min, 290 LKR)
    c_short = _make_sample_candidate("short_bus", "Direct Trunk Bus", "bus", 82.0, 115.0, 290.0, [[6.93, 79.85], [7.20, 79.84]])

    cands = [c_fast, c_cheap, c_short]

    r_fast = selector.select_best_routes(cands, RouteSelectionPreferences(optimization_preference="fastest"), weather_by_point=w_calm)
    r_cheap = selector.select_best_routes(cands, RouteSelectionPreferences(optimization_preference="cheapest"), weather_by_point=w_calm)
    r_short = selector.select_best_routes(cands, RouteSelectionPreferences(optimization_preference="shortest"), weather_by_point=w_calm)

    assert r_fast["recommended_route"]["route_id"] == "fast_car"
    assert r_cheap["recommended_route"]["route_id"] == "cheap_rail"
    assert r_short["recommended_route"]["route_id"] == "short_bus"


def test_jaccard_deduplication_collapses_near_identical_routes():
    c1 = _make_sample_candidate("r1", "Route 1", "bus", 50.0, 60.0, 150.0, [[7.0, 80.0], [7.2, 80.2]])
    c1["route_risk"] = 20.0
    c2 = _make_sample_candidate("r2", "Route 2", "bus", 50.5, 60.5, 152.0, [[7.0, 80.0], [7.2, 80.2]])
    c2["route_risk"] = 20.5
    c3 = _make_sample_candidate("r3", "Route 3", "rail", 52.0, 55.0, 110.0, [[7.0, 80.0], [7.2, 80.2]])
    c3["route_risk"] = 14.0

    deduped = deduplicate_candidates([c1, c2, c3])
    assert [d["route_id"] for d in deduped] == ["r1", "r3"]


def _run_coro_sync(coro):
    """Runs an async coroutine cleanly with an active event loop (required by asyncio.to_thread)."""
    import asyncio
    return asyncio.run(coro)


def test_run_swagger_best_select_endpoint(monkeypatch):
    from scripts.run_swagger import app, best_select_route
    from app.services.route_validation import RouteValidationService
    from app.schemas.route import RouteResult, BestRouteSelectionRequest
    from app.services.fare_verifier import fare_verifier
    from app.services.weather_risk_service import weather_risk_service, WeatherPointAssessment

    async def _fast_validate(self, request, local_distance_km=None, local_duration=None):
        return RouteResult(distance=local_distance_km, duration=local_duration, geometry=None, source="local_database_fallback")

    monkeypatch.setattr(RouteValidationService, "validate_route", _fast_validate)
    monkeypatch.setattr(fare_verifier, "verify_fares", lambda **kw: {"source": "rule_fallback", "status": "VERIFIED", "analysis_text": "Verified against NTC/SLR tariff schedules."})
    monkeypatch.setattr(
        weather_risk_service,
        "assess_point_weather",
        lambda lat, lon, travel_date=None, force_fresh=False: WeatherPointAssessment(
            latitude=lat, longitude=lon, travel_date=travel_date or date.today(),
            available=True, status="NO_RISK_DETECTED", precipitation_mm=4.0,
            weather_descriptions=["scattered clouds"], risk_level="NONE",
        ),
    )

    # Confirm FastAPI route registration for /api/routes/best-select
    registered_paths = {getattr(r, "path", None) for r in app.routes}
    assert "/api/routes/best-select" in registered_paths

    req = BestRouteSelectionRequest(
        origin="Colombo",
        destination="Negombo",
        optimization_preference="best_balanced",
        num_travellers=1,
    )
    data = _run_coro_sync(best_select_route(req))
    assert data["status"] == "OPTIMAL"
    assert data["recommended_route"] is not None
    assert len(data["ranked_routes"]) >= 1
    assert "recommendation_categories" in data
    assert "scope_and_assumptions" in data
    assert data["recommended_route"]["explanation"]

    # Hard duration + budget constraints must return NO_FEASIBLE_ROUTE cleanly without silent relaxation
    tight_req = BestRouteSelectionRequest(
        origin="Colombo",
        destination="Negombo",
        optimization_preference="cheapest",
        max_budget_lkr=1.0,
        max_duration_min=1.0,
    )
    tight_data = _run_coro_sync(best_select_route(tight_req))
    assert tight_data["status"] == "NO_FEASIBLE_ROUTE"
    assert tight_data["recommended_route"] is None
    assert tight_data["feasibility_diagnostics"]["feasible_count"] == 0


def test_orchestrator_nested_contract_and_dataset_inventory(monkeypatch):
    from scripts.run_swagger import best_select_route
    from app.services.route_validation import RouteValidationService
    from app.schemas.route import RouteResult, BestRouteSelectionRequest
    from app.services.fare_verifier import fare_verifier
    from app.services.weather_risk_service import weather_risk_service, WeatherPointAssessment
    from app.services.landslide_service import landslide_service

    async def _fast_validate(self, request, local_distance_km=None, local_duration=None):
        return RouteResult(distance=local_distance_km, duration=local_duration, geometry=None, source="local_database_fallback")

    monkeypatch.setattr(RouteValidationService, "validate_route", _fast_validate)
    monkeypatch.setattr(fare_verifier, "verify_fares", lambda **kw: {"source": "rule_fallback", "status": "VERIFIED", "analysis_text": "OK"})
    monkeypatch.setattr(
        weather_risk_service,
        "assess_point_weather",
        lambda lat, lon, travel_date=None, force_fresh=False: WeatherPointAssessment(
            latitude=lat, longitude=lon, travel_date=travel_date or date.today(),
            available=True, status="NO_RISK_DETECTED", precipitation_mm=4.0,
            weather_descriptions=["clear sky"], risk_level="NONE",
        ),
    )

    meta = landslide_service.get_dataset_inventory_metadata()
    assert meta["historical_incidents_year_count"] >= 16
    assert "2026" in meta["historical_incidents_years_span"]
    assert meta["historical_incidents_valid_records"] >= 20000
    assert meta["lhzm_1_50000_grid_points"] == 194016

    # Section 6 Group Orchestrator JSON Contract (nested origin/dest + transport_modes + maximum_budget)
    orch_req = BestRouteSelectionRequest.model_validate({
        "origin": {"name": "Weligama"},
        "destination": {"name": "Nuwara Eliya"},
        "travel_date": "2026-12-14",
        "transport_modes": ["bus", "train", "walking"],
        "maximum_budget": 2000,
        "optimization_preference": "safest",
    })
    assert orch_req.origin == "Weligama"
    assert orch_req.destination == "Nuwara Eliya"
    assert orch_req.max_budget_lkr == 2000
    assert orch_req.allowed_modes == ["bus", "train", "walking"]

    data = _run_coro_sync(best_select_route(orch_req))
    assert data["status"] == "OPTIMAL"
    rec = data["recommended_route"]
    assert rec is not None
    assert rec["total_cost_lkr"] <= 2000.0
    assert "car" not in rec["modes"]
    assert data["scope_and_assumptions"]["dataset_inventory"]["historical_incidents_year_count"] >= 16


def test_neutral_mode_factor_and_sensitivity_override():
    """Neutral mode_factor=1.00 by default; optional mode_factors enables sensitivity testing."""
    from app.services.component2.environmental_risk.environmental_risk_service import EnvironmentalRiskService

    env = EnvironmentalRiskService()
    snap = {"available": True, "status": "LIVE", "precipitation_mm": 35.0, "wind_speed_mps": 12.0, "visibility_m": 2000.0, "weather_descriptions": ["moderate rain"], "risk_level": "MODERATE", "provider": "openweathermap"}
    coords = [(6.9271, 79.8612), (7.0500, 79.9500)]

    r_bus = env.evaluate_segment_risk(coords, mode="bus", distance_km=20.0, travel_date=date(2027, 1, 8), weather_snapshot=snap)
    r_car = env.evaluate_segment_risk(coords, mode="car", distance_km=20.0, travel_date=date(2027, 1, 8), weather_snapshot=snap)
    r_rail = env.evaluate_segment_risk(coords, mode="rail", distance_km=20.0, travel_date=date(2027, 1, 8), weather_snapshot=snap)

    assert r_bus["mode_factor_applied"] == 1.0
    assert r_car["mode_factor_applied"] == 1.0
    assert r_rail["mode_factor_applied"] == 1.0
    assert r_bus["segment_risk"] == r_car["segment_risk"] == r_rail["segment_risk"]

    r_rail_sens = env.evaluate_segment_risk(
        coords, mode="rail", distance_km=20.0, travel_date=date(2027, 1, 8),
        weather_snapshot=snap, mode_factors={"rail": 0.70},
    )
    assert r_rail_sens["mode_factor_applied"] == 0.70
    assert r_rail_sens["segment_risk"] < r_rail["segment_risk"]


def test_min_transfer_lexicographic_tie_breaking_and_weather_transparency():
    """min_transfer ranks lowest transfers first, then risk/time/dist/cost; weather summary exposes provider/visibility."""
    selector = BestRouteSelector()
    w_om = {
        (6.93, 79.85): {
            "available": True,
            "status": "NO_RISK_DETECTED",
            "precipitation_mm": 8.0,
            "wind_speed_mps": 4.0,
            "visibility_m": None,
            "weather_descriptions": ["light rain"],
            "risk_level": "LOW",
            "provider": "open_meteo",
            "forecast_horizon_days": 16,
            "timestamp_utc": "2027-01-08T02:00:00+00:00",
        }
    }
    c_bus_0 = _make_sample_candidate("bus_0", "Direct Bus", "bus", 160.0, 220.0, 750.0, [[6.93, 79.85], [7.20, 79.84]])
    c_car_0 = _make_sample_candidate("car_0", "Direct Car", "car", 160.0, 160.0, 4600.0, [[6.93, 79.85], [7.20, 79.84]])
    # Give bus_0 slightly lower risk via flood snapshot or equal risk -> time tie-breaker;
    # here equal risk -> car_0 wins on time (160 < 220), and both beat 1-transfer rail even if rail is faster!
    c_rail_1 = {
        "route_id": "rail_1",
        "route_name": "Fast 1-Transfer Rail",
        "source_algorithm": "DIJKSTRA",
        "segments": [
            {"from_node": "A", "to_node": "B", "mode": "walking", "distance_km": 0.4, "travel_time_min": 5.0, "fare_lkr": 0.0, "coords": [[6.93, 79.85], [6.94, 79.85]]},
            {"from_node": "B", "to_node": "C", "mode": "rail", "distance_km": 100.0, "travel_time_min": 90.0, "fare_lkr": 300.0, "coords": [[6.94, 79.85], [7.20, 79.84]]},
        ],
        "nodes": ["A", "B", "C"],
    }
    res = selector.select_best_routes(
        [c_rail_1, c_bus_0, c_car_0],
        RouteSelectionPreferences(optimization_preference="min_transfer", travel_date=date(2027, 1, 8)),
        weather_by_point=w_om,
    )
    assert res["recommended_route"]["transfers"] == 0
    wx_sum = res["recommended_route"]["route_risk_profile"]["weather"]
    assert wx_sum["provider"] == "open_meteo"
    assert wx_sum["timestamp_utc"] == "2027-01-08T02:00:00+00:00"
    assert wx_sum["visibility_m"] is None
    assert wx_sum["visibility_disclosure"] is not None
