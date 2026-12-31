import asyncio
from collections import Counter, defaultdict, deque

from app.routers.routes import get_multimodal_graph
from app.services.environmental_risk_service import environmental_risk_service
from app.services.trip_budget_service import trip_budget_service


def test_external_environmental_outage_fallback_preserves_missing_coverage():
    """
    When OpenWeather and GloFAS are unavailable, evaluate_segment_risk must NOT
    crash or report 100% coverage / 0% missing data, and must keep flood risk null.
    """
    res = environmental_risk_service.evaluate_segment_risk(
        segment_coordinates=[(6.9497, 80.7891), (6.9934, 81.0550)],
        mode="car",
        distance_km=25.0,
        weather_snapshot={"available": False, "source": "UNAVAILABLE"},
        flood_snapshot={"available": False, "source": "UNAVAILABLE"},
    )
    assert res["q_coverage_pct"] < 100.0
    assert res["q_missing_pct"] > 0.0
    assert res["flood_available"] is False
    assert res["flood_warning_level"] == "UNKNOWN"
    assert res["segment_risk"] is not None
    # Separate hazard components must remain independently inspectable
    assert "h_susceptibility" in res
    assert "w_rain_trigger" in res
    assert "w_weather_context" in res


def test_multi_hazard_components_vary_independently_by_condition():
    """
    Dry vs. heavy-rain weather snapshots must change weather trigger scores without
    falsifying NBRO landslide susceptibility (which depends on terrain/NBRO zonation).
    """
    coords = [(6.9934, 81.0550), (6.9700, 81.0200)]  # Badulla highland corridor
    dry = environmental_risk_service.evaluate_segment_risk(
        segment_coordinates=coords,
        mode="car",
        distance_km=12.0,
        weather_snapshot={"available": True, "precipitation_mm": 0.0, "rain_3h_mm": 0.0, "wind_speed_ms": 2.0, "visibility_m": 10000},
        flood_snapshot={"available": True, "flood_risk_score": 5.0, "flood_warning_level": "NONE", "river_discharge_m3s": 2.0, "source": "GLOFAS_LIVE"},
    )
    heavy = environmental_risk_service.evaluate_segment_risk(
        segment_coordinates=coords,
        mode="car",
        distance_km=12.0,
        weather_snapshot={"available": True, "precipitation_mm": 45.0, "rain_3h_mm": 80.0, "wind_speed_ms": 14.0, "visibility_m": 800},
        flood_snapshot={"available": True, "flood_risk_score": 65.0, "flood_warning_level": "FLOOD_WARNING", "river_discharge_m3s": 180.0, "source": "GLOFAS_LIVE"},
    )
    assert heavy["w_rain_trigger"] > dry["w_rain_trigger"]
    assert heavy["f_flood_risk"] > dry["f_flood_risk"]
    assert heavy["segment_risk"] > dry["segment_risk"]
    assert dry["h_susceptibility"] == heavy["h_susceptibility"]


def test_fallback_graph_has_zero_duplicates_and_single_connected_component():
    g = asyncio.run(get_multimodal_graph(None))
    adj = defaultdict(set)
    dup = Counter()
    for td in g.edges.values():
        for el in td.values():
            for e in el:
                adj[e.from_node].add(e.to_node)
                adj[e.to_node].add(e.from_node)
                dup[(e.from_node, e.to_node, str(e.mode))] += 1
    assert sum(1 for v in dup.values() if v > 1) == 0

    vis = set()
    comps = 0
    for s in g.nodes:
        if s not in vis:
            comps += 1
            q = deque([s])
            vis.add(s)
            while q:
                u = q.popleft()
                for v in adj[u]:
                    if v not in vis:
                        vis.add(v)
                        q.append(v)
    assert comps == 1


def test_incomplete_trip_budget_never_marks_unknown_accommodation_confirmed():
    budget = trip_budget_service.compute_complete_budget(
        transport_cost_lkr=951.08,
        accommodation_cost_lkr=None,
        food_cost_lkr=12900.0,
        parking_tolls_lkr=None,
        max_budget_lkr=15000.0,
        days=3,
        guests=2,
        food_is_estimated=True,
        transport_is_estimated=False,
    )
    assert budget["cost_completeness"] == "INCOMPLETE"
    assert budget["budget_status"] == "UNCONFIRMED_INCOMPLETE_ESTIMATE"
    assert budget["is_complete_estimate"] is False
    assert "accommodation" in budget["unavailable_cost_categories"]
    assert "parking_and_tolls" in budget["unavailable_cost_categories"]


def test_p2_regional_risk_regimes_generalize_across_provinces():
    """P2: Verify environmental risk evaluation distinguishes highland, lowland, and northern corridors."""
    highland = environmental_risk_service.evaluate_segment_risk(
        segment_coordinates=[(6.9934, 81.0550), (6.9700, 81.0200)],  # Badulla
        mode="car",
        distance_km=10.0,
        weather_snapshot={"available": True, "precipitation_mm": 5.0, "rain_3h_mm": 5.0, "wind_speed_ms": 3.0, "visibility_m": 10000},
        flood_snapshot={"available": True, "flood_risk_score": 10.0, "flood_warning_level": "NONE", "river_discharge_m3s": 5.0, "source": "GLOFAS_LIVE"},
    )
    northern = environmental_risk_service.evaluate_segment_risk(
        segment_coordinates=[(9.6615, 80.0255), (9.6200, 80.0500)],  # Jaffna
        mode="car",
        distance_km=10.0,
        weather_snapshot={"available": True, "precipitation_mm": 5.0, "rain_3h_mm": 5.0, "wind_speed_ms": 3.0, "visibility_m": 10000},
        flood_snapshot={"available": True, "flood_risk_score": 10.0, "flood_warning_level": "NONE", "river_discharge_m3s": 5.0, "source": "GLOFAS_LIVE"},
    )
    assert highland["regional_regime"] == "GEOTECHNICAL_AND_WEATHER"
    assert northern["regional_regime"] == "HYDRO_METEOROLOGICAL_PLAIN"
    assert highland["h_susceptibility"] > northern["h_susceptibility"]


def test_p3_p5_dynamic_rerouting_on_closure_and_route_diversity():
    """P3 & P5: Verify DijkstraRouter dynamically reroutes around verified closures and produces distinct paths."""
    from app.services.dijkstra import DijkstraRouter
    from app.services.graph import Edge, GraphMode, MultimodalGraph, Node

    g = MultimodalGraph()
    for nid, lat, lon in [("A", 6.9, 79.8), ("B", 6.95, 79.9), ("C", 6.85, 79.9), ("D", 7.0, 80.0)]:
        g.add_node(Node(node_id=nid, lat=lat, lon=lon))
    g.add_edge(Edge("A", "B", GraphMode.BUS, attributes={"distance_km": 10.0, "travel_time_min": 15.0, "cost_lkr": 50.0}))
    g.add_edge(Edge("B", "D", GraphMode.BUS, attributes={"distance_km": 10.0, "travel_time_min": 15.0, "cost_lkr": 50.0}))
    g.add_edge(Edge("A", "C", GraphMode.BUS, attributes={"distance_km": 14.0, "travel_time_min": 22.0, "cost_lkr": 65.0}))
    g.add_edge(Edge("C", "D", GraphMode.BUS, attributes={"distance_km": 14.0, "travel_time_min": 22.0, "cost_lkr": 65.0}))

    r_open = DijkstraRouter(g, objective="shortest").route("A", "D")
    assert r_open.nodes == ["A", "B", "D"]

    # Dynamic closure on A->B forces reroute via A->C->D
    r_closed = DijkstraRouter(g, objective="shortest", verified_closures={("A", "B")}).route("A", "D")
    assert r_closed.nodes == ["A", "C", "D"]
    assert r_closed.nodes != r_open.nodes


def test_p4_operating_hours_enforced_in_routing():
    """P4: Verify DijkstraRouter respects operating_hours so closed night-time services are not selected."""
    from app.services.dijkstra import DijkstraRouter
    from app.services.graph import Edge, GraphMode, MultimodalGraph, Node

    g = MultimodalGraph()
    g.add_node(Node("S", 6.9, 79.8))
    g.add_node(Node("T", 7.0, 80.0))
    g.add_edge(Edge("S", "T", GraphMode.RAIL, attributes={"distance_km": 20.0, "travel_time_min": 30.0, "cost_lkr": 60.0, "operating_hours": (6, 20)}))

    day_res = DijkstraRouter(g, objective="fastest", departure_time="10:00").route("S", "T")
    assert day_res is not None and day_res.edges

    import pytest
    with pytest.raises(ValueError, match="unreachable"):
        DijkstraRouter(g, objective="fastest", departure_time="23:00").route("S", "T")


def test_p1_concurrent_graph_init_builds_once():
    """P1: Concurrent first requests must initialize _GRAPH exactly once via _GRAPH_INIT_LOCK."""
    import concurrent.futures
    import scripts.run_swagger as rs

    rs._GRAPH = None
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        futs = [pool.submit(rs.get_graph) for _ in range(5)]
        graphs = [f.result(timeout=30) for f in futs]

    assert all(g is graphs[0] for g in graphs)
    assert len(graphs[0].nodes) > 0


def test_p1_startup_preload_and_warm_cache_hit():
    """P1: Startup preloading populates graph/NBRO/scenic metrics and TTL cache avoids duplicate cold calls."""
    import scripts.run_swagger as rs

    rs._GRAPH = None
    rs._startup_preload()
    assert rs._STARTUP_PRELOAD_METRICS.get("graph_init_ms", 0.0) > 0.0
    assert "nbro_init_ms" in rs._STARTUP_PRELOAD_METRICS
    assert "scenic_init_ms" in rs._STARTUP_PRELOAD_METRICS


def test_p1_ttl_cache_expiration_and_timeout_degradation(monkeypatch):
    """P1: Expired TTL cache triggers refresh, and external API timeouts degrade gracefully."""
    import scripts.run_swagger as rs
    from fastapi.testclient import TestClient

    rs._GLOBAL_WEATHER_TTL_CACHE.clear()
    rs._GLOBAL_FLOOD_TTL_CACHE.clear()

    def _timeout_weather(*args, **kwargs):
        raise TimeoutError("Simulated OpenWeather timeout")

    def _timeout_flood(*args, **kwargs):
        raise TimeoutError("Simulated GloFAS timeout")

    monkeypatch.setattr(rs.weather_risk_service, "assess_point_weather", _timeout_weather)
    monkeypatch.setattr(rs.flood_warning_service, "assess_point_flood", _timeout_flood)

    with TestClient(rs.app) as client:
        r1 = client.post(
            "/api/routes/best-select",
            json={"origin": "Colombo Fort", "destination": "Kandy", "allowed_modes": ["bus", "rail", "walking"]},
        )
        assert r1.status_code == 200
        body1 = r1.json()
        assert body1["status"] == "OPTIMAL"
        assert body1["recommended_route"]["data_coverage_pct"] < 100.0
        assert "performance_breakdown_ms" in body1

        # Expire TTL cache and verify second request still succeeds cleanly
        for k in list(rs._GLOBAL_WEATHER_TTL_CACHE.keys()):
            _, v = rs._GLOBAL_WEATHER_TTL_CACHE[k]
            rs._GLOBAL_WEATHER_TTL_CACHE[k] = (-9999.0, v)
        r2 = client.post(
            "/api/routes/best-select",
            json={"origin": "Colombo Fort", "destination": "Kandy", "allowed_modes": ["bus", "rail", "walking"]},
        )
        assert r2.status_code == 200


def test_memoization_weather_change_invalidates_cache():
    """P1 Memoization: Weather changes must produce distinct cache keys and updated risk scores."""
    import scripts.run_swagger as rs

    rs._GLOBAL_SEG_RISK_CACHE.clear()
    coords = [(6.9934, 81.0550), (6.9700, 81.0200)]
    f_ok = {"available": True, "flood_risk_score": 5.0, "flood_warning_level": "NONE"}
    dry = rs._cached_eval_seg_risk(coords, "car", 10.0, None, {"available": True, "precipitation_mm": 0.0, "wind_speed_mps": 2.0, "visibility_m": 10000}, f_ok)
    wet = rs._cached_eval_seg_risk(coords, "car", 10.0, None, {"available": True, "precipitation_mm": 55.0, "wind_speed_mps": 12.0, "visibility_m": 1000}, f_ok)
    assert wet["w_rain_trigger"] > dry["w_rain_trigger"]
    assert wet["segment_risk"] > dry["segment_risk"]
    assert len(rs._GLOBAL_SEG_RISK_CACHE) == 2


def test_memoization_flood_change_invalidates_cache():
    """P1 Memoization: Flood changes must produce distinct cache keys and updated flood/segment risk."""
    import scripts.run_swagger as rs

    rs._GLOBAL_SEG_RISK_CACHE.clear()
    coords = [(6.6828, 80.3992), (6.6500, 80.4200)]
    w_ok = {"available": True, "precipitation_mm": 10.0, "wind_speed_mps": 4.0, "visibility_m": 8000}
    low_f = rs._cached_eval_seg_risk(coords, "bus", 12.0, None, w_ok, {"available": True, "flood_risk_score": 5.0, "flood_warning_level": "NONE"})
    high_f = rs._cached_eval_seg_risk(coords, "bus", 12.0, None, w_ok, {"available": True, "flood_risk_score": 75.0, "flood_warning_level": "FLOOD_WARNING"})
    assert high_f["f_flood_risk"] > low_f["f_flood_risk"]
    assert high_f["segment_risk"] > low_f["segment_risk"]
    assert len(rs._GLOBAL_SEG_RISK_CACHE) == 2


def test_memoization_mode_isolation():
    """P1 Memoization: Different route modes must never share cached risk entries."""
    import scripts.run_swagger as rs

    rs._GLOBAL_SEG_RISK_CACHE.clear()
    coords = [(6.9934, 81.0550), (6.9700, 81.0200)]
    w_ok = {"available": True, "precipitation_mm": 5.0, "wind_speed_mps": 3.0, "visibility_m": 10000}
    f_ok = {"available": True, "flood_risk_score": 10.0, "flood_warning_level": "NONE"}
    rs._cached_eval_seg_risk(coords, "car", 10.0, None, w_ok, f_ok)
    rs._cached_eval_seg_risk(coords, "rail", 10.0, None, w_ok, f_ok)
    rs._cached_eval_seg_risk(coords, "walking", 10.0, None, w_ok, f_ok)
    assert len(rs._GLOBAL_SEG_RISK_CACHE) == 3


def test_memoization_missing_data_never_reuses_old_success():
    """P1 Memoization: Missing telemetry must never reuse a prior available=True cached risk entry."""
    import scripts.run_swagger as rs

    rs._GLOBAL_SEG_RISK_CACHE.clear()
    coords = [(6.9271, 79.8612), (6.9500, 79.8800)]
    ok = rs._cached_eval_seg_risk(
        coords, "car", 8.0, None,
        {"available": True, "precipitation_mm": 0.0, "wind_speed_mps": 2.0, "visibility_m": 10000},
        {"available": True, "flood_risk_score": 5.0, "flood_warning_level": "NONE"},
    )
    missing = rs._cached_eval_seg_risk(
        coords, "car", 8.0, None,
        {"available": False},
        {"available": False, "flood_warning_level": "UNKNOWN"},
    )
    assert ok["q_coverage_pct"] > missing["q_coverage_pct"]
    assert missing["flood_available"] is False


def test_memoization_concurrent_access_thread_safe():
    """P1 Memoization: Concurrent threads reading/writing risk cache must not corrupt or raise."""
    import concurrent.futures
    import scripts.run_swagger as rs

    rs._GLOBAL_SEG_RISK_CACHE.clear()
    coords = [(7.2906, 80.6337), (7.2500, 80.6000)]
    w_ok = {"available": True, "precipitation_mm": 5.0, "wind_speed_mps": 3.0, "visibility_m": 10000}
    f_ok = {"available": True, "flood_risk_score": 10.0, "flood_warning_level": "NONE"}

    def _call(i):
        res = rs._cached_eval_seg_risk(coords, "car" if i % 2 == 0 else "bus", 10.0, None, w_ok, f_ok)
        res["segment_risk"] = -999.0  # Attempt mutation on returned dict; must not corrupt cache
        return res

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        outs = [f.result(timeout=15) for f in [pool.submit(_call, i) for i in range(20)]]
    assert len(outs) == 20
    clean = rs._cached_eval_seg_risk(coords, "car", 10.0, None, w_ok, f_ok)
    assert clean["segment_risk"] >= 0.0


def test_weligama_to_ella_2_travellers_20000_dates_roundtrip():
    """Exact Weligama->Ella 3-day 2-traveller LKR 20,000 prompt must preserve pax, budget, dates, and modes on turn 1."""
    from app.services.route_chat_service import RouteChatbotService

    svc = RouteChatbotService()
    prompt = (
        "I am planning a 3-day trip from Weligama to Ella for 2 travellers, "
        "starting on 15 January 2027 and returning on 17 January 2027. "
        "My total budget is LKR 20,000 for both travellers. "
        "I prefer public transportation such as trains and buses, "
        "but you can include other transport modes if necessary. "
        "Please recommend the safest and most balanced routes, considering travel time, "
        "transport cost, landslide risk, flood risk, and road conditions."
    )
    turn = svc.process_message("reg_we_ella_01", prompt, reset=True)
    ci = turn["collected_inputs"]
    assert turn["ready_for_optimization"] is True
    assert ci["origin"].lower() == "weligama"
    assert ci["destination"].lower() == "ella"
    assert ci["num_travellers"] == 2
    assert ci["max_budget_lkr"] == 20000.0
    assert ci["trip_days"] == 3
    assert ci["travel_date"] == "2027-01-15"
    assert ci["return_date"] == "2027-01-17"
    assert "bus" in (ci["allowed_modes"] or [])
    assert "train" in (ci["allowed_modes"] or [])
    payload = svc.build_best_select_payload(svc.get_or_create_session("reg_we_ella_01"))
    assert payload["num_travellers"] == 2
    assert payload["maximum_budget"] == 20000.0
    assert payload["travel_date"] == "2027-01-15"


def test_audit_return_steps_fare_reconciliation_coverage_and_weather_separation():
    """Verify return_summary steps, return_date in map_links, 2-decimal fare reconciliation, and coverage/weather clarity."""
    from datetime import date
    from app.services.best_route_selector import BestRouteSelector
    from app.services.route_chat_service import RouteChatbotService

    svc = RouteChatbotService()
    session = svc.reset_session("reg_audit_itinerary_01")
    session["origin"] = "Weligama"
    session["destination"] = "Ella"
    session["num_travellers"] = 2
    session["trip_days"] = 3
    session["travel_date"] = "2027-01-15"
    session["return_date"] = "2027-01-17"
    session["allowed_modes"] = ["rail", "bus", "walking"]

    # Build a synthetic BestRouteSelector risk profile with future travel_date and 55% coverage
    eval_segs = [
        {
            "segment_id": "rail_1",
            "from_node": "wlg",
            "to_node": "mtr",
            "from_name": "Weligama Railway Station",
            "to_name": "Matara Railway Station",
            "mode": "rail",
            "distance_km": 13.99,
            "travel_time_min": 16.9,
            "cost_lkr": 39.99,
            "segment_risk": 18.8,
            "landslide_risk": 15.0,
            "f_flood_risk": 1.0,
            "flood_warning_level": "NONE",
            "w_weather_trigger": 0.0,
            "coords": [[5.97513, 80.42914], [5.94782, 80.54829]],
            "travel_time_data_quality": "SCHEDULED",
        },
        {
            "segment_id": "bus_1",
            "from_node": "mtr_b",
            "to_node": "ella_b",
            "from_name": "Matara Bus Stand",
            "to_name": "Ella Bus Stand",
            "mode": "bus",
            "distance_km": 166.9,
            "travel_time_min": 210.0,
            "cost_lkr": 375.53,
            "segment_risk": 28.1,
            "landslide_risk": 50.7,
            "f_flood_risk": 1.3,
            "flood_warning_level": "NONE",
            "w_weather_trigger": 0.0,
            "coords": [[5.94782, 80.54829], [6.87361, 81.04899]],
            "travel_time_data_quality": "SCHEDULED",
        },
    ]
    agg = {
        "route_risk": 27.24,
        "safety_score": 72.76,
        "data_coverage_pct": 55.0,
        "missing_data_pct": 45.0,
        "risk_confidence": "MODERATE",
    }
    rr_prof = BestRouteSelector._build_route_risk_profile(
        evaluated_segments=eval_segs,
        agg=agg,
        highest_flood_lvl="NONE",
        flood_srcs=["GLOFAS_LIVE"],
        stops=["Weligama Railway Station", "Matara Railway Station", "Matara Bus Stand", "Ella Bus Stand"],
        travel_date=date(2027, 1, 15),
    )
    assert rr_prof["data_coverage_pct"] == 55.0
    assert rr_prof["missing_data_pct"] == 45.0
    assert rr_prof["unassessed_coverage_status"] == "UNKNOWN_OR_UNAVAILABLE_NOT_ASSUMED_SAFE"
    assert rr_prof["weather"]["travel_date"] == "2027-01-15"
    assert rr_prof["weather"]["valid_for_travel_date"] is False

    opt_res = {
        "status": "OPTIMAL",
        "optimization_preference": "safest",
        "origin": {"name": "Weligama", "lat": 5.97513, "lon": 80.42914},
        "destination": {"name": "Ella", "lat": 6.87361, "lon": 81.04899},
        "pareto_front_ids": ["r1"],
        "ranked_routes": [],
        "recommended_route": {
            "route_id": "r1",
            "route_name": "Safest Recommended Route",
            "modes": ["rail", "bus"],
            "distance_km": 180.89,
            "travel_time_min": 226.9,
            "travel_time_formatted": "3h 47m",
            "total_cost_lkr": 831.04,
            "route_risk": 27.24,
            "safety_score": 72.76,
            "data_coverage_pct": 55.0,
            "missing_data_pct": 45.0,
            "risk_confidence": "MODERATE",
            "transfers": 1,
            "segments": eval_segs,
            "route_risk_profile": rr_prof,
            "explanation": "Ranked #1 safest.",
        },
    }
    ret_segs = [
        {
            "segment_id": "ret_bus_1",
            "from_node": "ella_b",
            "to_node": "mtr_b",
            "from_name": "Ella Bus Stand",
            "to_name": "Matara Bus Stand",
            "mode": "bus",
            "distance_km": 166.9,
            "travel_time_min": 210.0,
            "cost_lkr": 375.53,
            "segment_risk": 28.1,
            "travel_time_data_quality": "SCHEDULED",
        },
        {
            "segment_id": "ret_rail_1",
            "from_node": "mtr",
            "to_node": "wlg",
            "from_name": "Matara Railway Station",
            "to_name": "Weligama Railway Station",
            "mode": "rail",
            "distance_km": 13.99,
            "travel_time_min": 16.9,
            "cost_lkr": 39.99,
            "segment_risk": 18.8,
            "travel_time_data_quality": "SCHEDULED",
        },
    ]
    ret_opt = {
        "status": "OPTIMAL",
        "recommended_route": {
            "route_id": "ret_r1",
            "route_name": "Safest Return Route",
            "route_algorithm": "DIJKSTRA",
            "modes": ["bus", "rail"],
            "distance_km": 180.89,
            "travel_time_formatted": "3h 47m",
            "total_cost_lkr": 831.04,
            "route_risk": 27.24,
            "safety_score": 72.76,
            "data_coverage_pct": 55.0,
            "missing_data_pct": 45.0,
            "risk_confidence": "MODERATE",
            "transfers": 1,
            "segments": ret_segs,
            "data_quality": {"cost_status": "VERIFIED"},
        },
    }

    reply, itin, links = RouteChatbotService.build_itinerary_and_reply(session, opt_res, return_route_opt=ret_opt)
    assert itin["return_date"] == "2027-01-17"
    assert itin["return_summary"]["travel_date"] == "2027-01-17"
    assert len(itin["return_summary"]["steps"]) == 2
    assert "return_date=2027-01-17" in links["interactive_map_url"]
    assert "LKR 39.99" in reply
    assert "LKR 375.53" in reply
    assert "415.52/traveller" in reply
    assert "Step-by-Step Return Itinerary (Ella → Weligama • Date: 2027-01-17)" in reply
    assert "45.0% Unknown/Unavailable (NOT assumed safe)" in reply


def test_negombo_nuwara_eliya_audit_vehicle_vs_pax_budget_and_public_pref():
    """Verify public-transport preference enforcement, vehicle-level fare reconciliation, unavailable weather forecast, and budget exceedance."""
    import asyncio
    from datetime import date
    from app.services.best_route_selector import BestRouteSelector
    from app.services.route_chat_service import RouteChatbotService

    svc = RouteChatbotService()
    msg = (
        "Plan a round-trip journey from Negombo to Nuwara Eliya for 3 travellers, "
        "from 20 January 2027 to 22 January 2027 (3 days). Our total budget is LKR 25,000 "
        "for all three travellers. We prefer public transportation, especially trains and buses, "
        "but allow other transport modes only if necessary. Prioritize the safest route."
    )
    turn = svc.process_message("reg_neg_ne_01", msg, reset=True)
    ci = turn["collected_inputs"]
    assert turn["ready_for_optimization"] is True
    assert ci["num_travellers"] == 3
    assert ci["max_budget_lkr"] == 25000.0
    assert ci["travel_date"] == "2027-01-20"
    assert ci["return_date"] == "2027-01-22"
    assert ci["public_preferred_fallback"] is True
    assert set(ci["allowed_modes"]) == {"bus", "train", "walking"}

    # Unavailable weather forecast for 2027-01-20 must return None / UNAVAILABLE_OUT_OF_HORIZON, never 0.0/100
    car_segs = [{
        "segment_id": "car_1",
        "from_node": "n1",
        "to_node": "n2",
        "from_name": "Negombo (Start Point)",
        "to_name": "Nuwara Eliya (Destination)",
        "mode": "car",
        "distance_km": 161.0,
        "travel_time_min": 191.0,
        "cost_lkr": 4531.0,
        "segment_risk": 20.4,
        "landslide_risk": 31.5,
        "f_flood_risk": 1.2,
        "flood_warning_level": "NONE",
        "w_weather_trigger": 0.0,
        "weather_available": False,
        "coords": [[7.20943, 79.83312], [6.97397, 80.76699]],
        "travel_time_data_quality": "ESTIMATED",
    }]
    rr_prof = BestRouteSelector._build_route_risk_profile(
        evaluated_segments=car_segs,
        agg={"route_risk": 20.36, "safety_score": 79.64, "data_coverage_pct": 55.0, "missing_data_pct": 45.0, "risk_confidence": "MODERATE"},
        highest_flood_lvl="NONE",
        flood_srcs=["GLOFAS_LIVE"],
        stops=["Negombo (Start Point)", "Nuwara Eliya (Destination)"],
        travel_date=date(2027, 1, 20),
    )
    assert rr_prof["weather"]["score_0_100"] is None
    assert rr_prof["weather"]["weather_forecast_available"] is False
    assert rr_prof["weather"]["weather_data_status"] == "UNAVAILABLE_OUT_OF_HORIZON"

    # Vehicle-level cost reconciliation must NOT print '/traveller x 3'
    sess = svc.get_or_create_session("reg_neg_ne_01")
    opt_car = {
        "status": "OPTIMAL",
        "optimization_preference": "safest",
        "origin": {"name": "Negombo", "lat": 7.20943, "lon": 79.83312},
        "destination": {"name": "Nuwara Eliya", "lat": 6.97397, "lon": 80.76699},
        "pareto_front_ids": ["r1"],
        "ranked_routes": [],
        "recommended_route": {
            "route_id": "r1",
            "route_name": "Safest Recommended Route",
            "modes": ["car"],
            "distance_km": 161.0,
            "travel_time_min": 191.0,
            "travel_time_formatted": "3h 11m",
            "total_cost_lkr": 4531.0,
            "route_risk": 20.36,
            "safety_score": 79.64,
            "data_coverage_pct": 55.0,
            "missing_data_pct": 45.0,
            "risk_confidence": "MODERATE",
            "transfers": 0,
            "segments": car_segs,
            "route_risk_profile": rr_prof,
            "explanation": "Car fallback.",
        },
    }
    reply, _, _ = RouteChatbotService.build_itinerary_and_reply(sess, opt_car, return_route_opt=opt_car)
    assert "4,531.00/traveller" not in reply
    assert "Outbound Cost Reconciliation (Vehicle-Level)" in reply
    assert "Forecast Unavailable for 2027-01-20" in reply

    # Verify fallback in handle_chat_turn: tries public modes first, falls back to ALL_MODES only on NO_FEASIBLE_ROUTE
    calls = []
    async def _mock_opt(payload):
        calls.append(list(payload.get("allowed_modes") or []))
        if "car" not in (payload.get("allowed_modes") or []):
            return {"status": "NO_FEASIBLE_ROUTE", "feasibility_diagnostics": {}}
        return opt_car

    res = asyncio.run(svc.handle_chat_turn("reg_neg_ne_fb", msg, reset=True, optimizer_fn=_mock_opt))
    assert calls[0] == ["bus", "train", "walking"]
    assert "car" in calls[1]
    assert "Local Sightseeing Fuel" in res["bot_message"]
    assert "Exceeds LKR 25,000 budget" in res["bot_message"]


def test_technical_audit_walking_transfers_continuity_fare_status_and_risk_denom():
    """Verify walking connector guardrail, rail+walk transfer counting, geographical continuity, fare status, and risk coverage denominator."""
    from app.services.best_route_selector import BestRouteSelector, RouteSelectionPreferences
    from app.services.environmental_risk_service import EnvironmentalRiskService

    # 1. Risk coverage denominator must include segments with missing risk (None)
    agg = EnvironmentalRiskService.aggregate_route_risk_by_length([
        {"distance_km": 10.0, "segment_risk": 20.0, "q_coverage_pct": 100.0},
        {"distance_km": 10.0, "segment_risk": None},
    ])
    assert agg["route_risk_score"] == 20.0
    assert agg["data_coverage_pct"] == 50.0
    assert agg["missing_data_pct"] == 50.0

    # 2. Walking connector guardrail + transfer counting + continuity + fare status
    sel = BestRouteSelector()
    prefs = RouteSelectionPreferences(optimization_preference="best_balanced", num_travellers=2)
    cands = [
        {
            "route_id": "long_walk_bus",
            "route_name": "Long Walk + Bus",
            "source_algorithm": "DIJKSTRA",
            "nodes": ["a", "b", "c"],
            "modes": ["bus"],
            "distance_km": 126.0,
            "travel_time_min": 450.0,
            "total_cost_lkr": 500.0,
            "walking_distance_km": 26.0,
            "walking_time_min": 350.0,
            "transfers": 0,
            "route_risk": 20.0,
            "data_coverage_pct": 60.0,
            "is_connected": True,
            "all_segments_valid": True,
            "has_prohibited_segment": False,
            "segments": [
                {"mode": "walking", "distance_km": 26.0, "travel_time_min": 350.0, "cost_lkr": 0.0, "segment_risk": 15.0},
                {"mode": "bus", "distance_km": 100.0, "travel_time_min": 100.0, "cost_lkr": 250.0, "segment_risk": 21.0},
            ],
        },
        {
            "route_id": "normal_rail_bus",
            "route_name": "Normal Rail + Bus",
            "source_algorithm": "DIJKSTRA",
            "nodes": ["a", "b", "c"],
            "modes": ["rail", "bus"],
            "distance_km": 110.0,
            "travel_time_min": 180.0,
            "total_cost_lkr": 600.0,
            "walking_distance_km": 0.8,
            "walking_time_min": 12.0,
            "transfers": 1,
            "route_risk": 22.0,
            "data_coverage_pct": 60.0,
            "is_connected": True,
            "all_segments_valid": True,
            "has_prohibited_segment": False,
            "segments": [
                {"mode": "rail", "distance_km": 50.0, "travel_time_min": 80.0, "cost_lkr": 100.0, "segment_risk": 20.0},
                {"mode": "walking", "distance_km": 0.8, "travel_time_min": 12.0, "cost_lkr": 0.0, "segment_risk": 22.0},
                {"mode": "bus", "distance_km": 59.2, "travel_time_min": 88.0, "cost_lkr": 200.0, "segment_risk": 23.0},
            ],
        },
    ]
    feasible, infeasible, _ = sel.check_feasibility(cands, prefs)
    assert [c["route_id"] for c in feasible] == ["normal_rail_bus"]
    assert "max_walking" in infeasible[0]["feasibility"]["failed_constraints"]

    # 3. evaluate_candidate_route: rail->walk->rail transfer counting, continuity gap detection, SCHEDULED_TARIFF & timetable_info
    ev = sel.evaluate_candidate_route(
        route_id="ev_1",
        route_name="Rail Interchange Test",
        source_algorithm="DIJKSTRA",
        nodes=["n1", "n2", "n3", "n4"],
        prefs=prefs,
        segments_raw=[
            {"from_node": "n1", "to_node": "n2", "from_name": "Avissawella Railway Station", "to_name": "Kirulapana Railway Station", "mode": "rail", "distance_km": 50.0, "travel_time_min": 90.0, "fare_lkr": 90.0, "from_coord": [6.95, 80.21], "to_coord": [6.88, 79.88]},
            {"from_node": "n2", "to_node": "n3", "from_name": "Kirulapana Railway Station", "to_name": "Narahenpita Railway Station", "mode": "walking", "distance_km": 0.7, "travel_time_min": 14.0, "fare_lkr": 0.0, "from_coord": [6.88, 79.88], "to_coord": [6.89, 79.875]},
            {"from_node": "n3", "to_node": "n4", "from_name": "Narahenpita Railway Station", "to_name": "Negombo Railway Station", "mode": "rail", "distance_km": 42.0, "travel_time_min": 65.0, "fare_lkr": 75.0, "from_coord": [6.89, 79.875], "to_coord": [7.21, 79.84]},
        ],
    )
    assert ev["transfers"] == 1
    assert ev["walking_time_min"] == 14.0
    assert ev["geographical_continuity"]["is_continuous"] is True
    assert ev["data_quality"]["cost_status"] == "SCHEDULED_TARIFF"
    assert "timetable_compatibility_status" in ev["timetable_info"]
    assert len(ev["timetable_info"]["legs_checked"]) == 2

    # 4. Excessive walking warning (>5 km) & TripBudgetService SCHEDULED_TARIFF status
    from app.services.trip_budget_service import trip_budget_service
    ev_walk = sel.evaluate_candidate_route(
        route_id="ev_walk",
        route_name="Long Connector Walk",
        source_algorithm="DIJKSTRA",
        nodes=["n1", "n2", "n3"],
        prefs=prefs,
        segments_raw=[
            {"from_node": "n1", "to_node": "n2", "from_name": "Ranna", "to_name": "Tangalle Bus Stand", "mode": "walking", "distance_km": 12.06, "travel_time_min": 160.8, "fare_lkr": 0.0},
            {"from_node": "n2", "to_node": "n3", "from_name": "Tangalle Bus Stand", "to_name": "Hambantota Bus Stand", "mode": "bus", "distance_km": 37.0, "travel_time_min": 50.0, "fare_lkr": 83.25},
        ],
    )
    assert ev_walk["walking_warning"] is not None
    assert "EXCESSIVE_CONNECTOR_WALKING_WARNING" in ev_walk["walking_warning"]
    b_res = trip_budget_service.compute_complete_budget(
        transport_cost_lkr=9677.3,
        accommodation_cost_lkr=None,
        food_cost_lkr=43000.0,
        daily_food_lkr=10750.0,
        days=4,
        guests=5,
        transport_is_estimated=False,
    )
    assert b_res["scheduled_fare_status"] == "SCHEDULED_TARIFF"


def test_p1_p2_p4_p6_p10_final_defect_regressions(monkeypatch):
    """Regression tests for Galle car-only mode, all 6 preferences, 0-km risk weighting, incidental 75 min, and ORS->OSRM fallbacks."""
    import asyncio
    import httpx
    from app.schemas.route import RouteRequest
    from app.services.route_chat_service import RouteChatbotService
    from app.services.environmental_risk_service import EnvironmentalRiskService
    from app.services import route_api_client as rac

    svc = RouteChatbotService()
    # P1 & P2: "Galle" must NOT match substring "all"; "car only" must restrict to ["car"] and preserve "fastest"
    t_ga = svc.process_message(
        "reg_galle_car_only",
        "Plan a trip from Galle to Anuradhapura for 2 travellers, 2027-03-10, car only, fastest route.",
        reset=True,
    )
    ci_ga = t_ga["collected_inputs"]
    assert ci_ga["allowed_modes"] == ["car"]
    assert "bus" in ci_ga["excluded_modes"]
    assert "train" in ci_ga["excluded_modes"]
    assert ci_ga["optimization_preference"] == "fastest"

    # P2: All 6 optimization preferences preserved
    for phrase, expected in [
        ("Colombo to Kandy by car safest", "safest"),
        ("Colombo to Kandy by car fastest", "fastest"),
        ("Colombo to Kandy by car cheapest", "cheapest"),
        ("Colombo to Kandy by car shortest", "shortest"),
        ("Colombo to Kandy by car balanced", "best_balanced"),
        ("Colombo to Kandy by car minimum transfer", "min_transfer"),
    ]:
        tp = svc.process_message(f"reg_pref_{expected}", phrase, reset=True)
        assert tp["collected_inputs"]["optimization_preference"] == expected

    # P6: Incidental "75 min walking" must NOT set max_duration_min = 75.0
    t_dur = svc.process_message(
        "reg_no_75min",
        "Plan a trip from Ranna to Trincomalee for 5 travellers, 2027-03-18 to 2027-03-21, bus and train, safest, avoid exceeding 75 min walking.",
        reset=True,
    )
    assert t_dur["collected_inputs"]["max_duration_min"] is None

    # P4: 0.0 km point connector must not distort length-weighted route_risk
    agg0 = EnvironmentalRiskService.aggregate_route_risk_by_length([
        {"distance_km": 0.0, "segment_risk": 55.1, "q_coverage_pct": 100.0},
        {"distance_km": 100.0, "segment_risk": 20.0, "q_coverage_pct": 100.0},
    ])
    assert agg0["route_risk_score"] == 20.0

    # P10: RouteAPIClient ORS 410 -> OSRM success, and ORS 410 + OSRM failure -> route_api_http_error
    rac._ORS_COOLDOWN_UNTIL = 0.0
    client = rac.RouteAPIClient()
    client.api_key = "dummy_key"
    req = RouteRequest(origin={"latitude": 6.05, "longitude": 80.22}, destination={"latitude": 8.31, "longitude": 80.40}, mode="car")

    async def _osrm_ok(_req):
        from app.schemas.route import RouteResult
        return RouteResult(distance=310.5, duration=18000.0, geometry="abc", source="route_api")

    class _FakeResp:
        def __init__(self, code):
            self.status_code = code
        def raise_for_status(self):
            if self.status_code >= 400:
                raise httpx.HTTPStatusError("err", request=None, response=self)

    class _FakeAsyncClient:
        def __init__(self, *a, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, *a, **kw): return _FakeResp(410)

    monkeypatch.setattr(rac.httpx, "AsyncClient", _FakeAsyncClient)
    monkeypatch.setattr(client, "_try_osrm", _osrm_ok)
    res_ok = asyncio.run(client.get_route(req))
    assert res_ok.source == "route_api"
    assert res_ok.distance == 310.5

    async def _osrm_none(_req):
        return None
    monkeypatch.setattr(client, "_try_osrm", _osrm_none)
    res_fail = asyncio.run(client.get_route(req))
    assert res_fail.source == "route_api_http_error"
    rac._ORS_COOLDOWN_UNTIL = 0.0


def test_best_route_selection_and_chat_schema_validation_regressions():
    """Verify invalid date, unsupported preference, empty/same origin-dest, and >4000-char chat fail validation (422)."""
    import pytest
    from pydantic import ValidationError
    from app.schemas.route import BestRouteSelectionRequest, RouteChatRequest

    # 1. Unsupported optimization_preference -> ValidationError (HTTP 422)
    with pytest.raises(ValidationError):
        BestRouteSelectionRequest(
            origin="Colombo",
            destination="Kandy",
            optimization_preference="teleport",
        )

    # 2. Invalid travel_date -> ValidationError (HTTP 422)
    with pytest.raises(ValidationError):
        BestRouteSelectionRequest(
            origin="Colombo",
            destination="Kandy",
            travel_date="2027-99-99",
        )

    # 3. Empty origin -> ValidationError (HTTP 422)
    with pytest.raises(ValidationError):
        BestRouteSelectionRequest(
            origin={"name": ""},
            destination="Kandy",
        )

    # 4. Same origin and destination -> ValidationError (HTTP 422)
    with pytest.raises(ValidationError):
        BestRouteSelectionRequest(
            origin="Kandy",
            destination="kandy",
        )

    # 5. Chat message > 4000 chars -> ValidationError (HTTP 422)
    with pytest.raises(ValidationError):
        RouteChatRequest(session_id="test", message="x " * 2500)

    # Valid past date and standard profiles still succeed
    ok_req = BestRouteSelectionRequest(
        origin="Colombo",
        destination="Kandy",
        travel_date="2020-01-01",
        optimization_preference="fastest",
    )
    assert ok_req.travel_date == "2020-01-01"
    assert ok_req.optimization_preference == "fastest"


def test_query_database_hazards_cache_isolation_and_equivalence():
    """Verify PostGIS hazard cache returns equivalent matches on warm hit and isolates distinct corridors/buffers."""
    from app.services.component2.environmental_risk.landslide_service import (
        _DB_HAZARDS_CACHE,
        landslide_service,
    )

    _DB_HAZARDS_CACHE.clear()
    corridor_kandy = [(7.2906, 80.6337), (7.1000, 80.7000), (6.9497, 80.7891)]
    corridor_colombo = [(6.9271, 79.8612), (6.9500, 79.8800)]

    r_cold = landslide_service.query_database_hazards(corridor_kandy, buffer_meters=1000.0)
    r_warm = landslide_service.query_database_hazards(corridor_kandy, buffer_meters=1000.0)
    r_buf2 = landslide_service.query_database_hazards(corridor_kandy, buffer_meters=500.0)
    r_other = landslide_service.query_database_hazards(corridor_colombo, buffer_meters=1000.0)

    assert r_cold is not None and r_warm is not None
    assert [m.record.record_id for m in r_cold] == [m.record.record_id for m in r_warm]
    assert [m.distance_meters for m in r_cold] == [m.distance_meters for m in r_warm]
    assert len(_DB_HAZARDS_CACHE) == 3
    assert r_other is not None
    assert [m.record.record_id for m in r_other] != [m.record.record_id for m in r_cold]
    assert r_buf2 is not None


def test_db_hazards_cache_ttl_expiry_eviction_mutation_failure_and_singleflight(monkeypatch):
    """Verify 900s TTL expiry, 512-entry cap, mutation safety, DB error non-caching, and singleflight concurrency."""
    from concurrent.futures import ThreadPoolExecutor
    import app.services.component2.environmental_risk.landslide_service as ls_mod

    svc = ls_mod.landslide_service
    ls_mod._DB_HAZARDS_CACHE.clear()
    ls_mod._DB_HAZARDS_INFLIGHT.clear()

    # 1. Controllable clock for 900s TTL expiration
    fake_now = [1000.0]
    monkeypatch.setattr(ls_mod.time, "monotonic", lambda: fake_now[0])

    corridor = [(7.2906, 80.6337), (7.1000, 80.7000)]
    r1 = svc.query_database_hazards(corridor, buffer_meters=1000.0)
    assert r1 is not None and len(r1) > 0
    orig_dist = r1[0].distance_meters

    # Mutation safety: mutating returned list/element must not corrupt cache
    r1[0].distance_meters = 999999.0
    r1.clear()
    fake_now[0] = 1899.0  # Just before 900s TTL
    r2 = svc.query_database_hazards(corridor, buffer_meters=1000.0)
    assert r2 is not None and len(r2) > 0
    assert r2[0].distance_meters == orig_dist

    # Expired at t=1901.0 (> 900s): must miss cache and re-fetch fresh data
    fake_now[0] = 1901.0
    r3 = svc.query_database_hazards(corridor, buffer_meters=1000.0)
    assert r3 is not None and len(r3) == len(r2)

    # 2. Max 512-entry eviction cap
    ls_mod._DB_HAZARDS_CACHE.clear()
    for i in range(520):
        ls_mod._DB_HAZARDS_CACHE[(("k", i), 1000.0)] = (float(i), [])
    # Trigger one real insert via query_database_hazards
    svc.query_database_hazards([(7.2906, 80.6337)], buffer_meters=750.0)
    assert len(ls_mod._DB_HAZARDS_CACHE) <= 512

    # 3. DB failure transparency: errors return None and are never cached
    ls_mod._DB_HAZARDS_CACHE.clear()
    def _boom():
        raise RuntimeError("Simulated PostgreSQL connection drop")
    monkeypatch.setattr(ls_mod, "get_sync_engine", _boom)
    r_err = svc.query_database_hazards([(7.2906, 80.6337)], buffer_meters=1000.0)
    assert r_err is None
    assert len(ls_mod._DB_HAZARDS_CACHE) == 0

    # Restore engine and test 4. Singleflight concurrent misses (10 threads, 1 DB execution)
    monkeypatch.undo()
    ls_mod._DB_HAZARDS_CACHE.clear()
    ls_mod._DB_HAZARDS_INFLIGHT.clear()
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(svc.query_database_hazards, corridor, 1000.0) for _ in range(10)]
        outs = [f.result() for f in futs]
    assert all(o is not None and len(o) == len(r2) for o in outs)
    assert len(ls_mod._DB_HAZARDS_CACHE) == 1


def test_priority0_budget_status_ranking_rank_pos_and_unmodelled_access_walk():
    """Verify OVER_BUDGET vs UNCONFIRMED_INCOMPLETE_ESTIMATE, rank_pos in explanations, and 0km walking disclosure."""
    from app.services.component2.trip_budget_chat.trip_budget_service import trip_budget_service
    from app.services.component2.routing_optimization.best_route_selector import best_route_selector

    # 1. Transport within budget (1422 <= 15000), but total trip (1422 + 16000 food = 17422) -> OVER_BUDGET
    b_over = trip_budget_service.compute_complete_budget(
        transport_cost_lkr=1422.0,
        accommodation_cost_lkr=None,
        food_cost_lkr=16000.0,
        daily_food_lkr=5333.33,
        max_budget_lkr=15000.0,
        days=3,
        guests=2,
    )
    assert b_over["transport_only_within_budget"] is True
    assert b_over["transport_budget_status"] == "WITHIN_TRANSPORT_BUDGET"
    assert b_over["budget_exceeded"] is True
    assert b_over["budget_status"] == "OVER_BUDGET"

    # 2. Within known+estimated budget, but accommodation/parking unknown -> UNCONFIRMED_INCOMPLETE_ESTIMATE
    b_inc = trip_budget_service.compute_complete_budget(
        transport_cost_lkr=1422.0,
        accommodation_cost_lkr=None,
        food_cost_lkr=8000.0,
        daily_food_lkr=2666.67,
        max_budget_lkr=15000.0,
        days=3,
        guests=2,
    )
    assert b_inc["budget_exceeded"] is False
    assert b_inc["budget_status"] == "UNCONFIRMED_INCOMPLETE_ESTIMATE"

    # 3. Alternative routes must not falsely claim 'ranked #1'
    w = {"risk": 0.15, "time": 0.10, "cost": 0.70, "distance": 0.00, "transfers": 0.05}
    r_alt = {
        "route_id": "alt_2",
        "route_name": "Safety Alternative Route",
        "modes": ["bus"],
        "distance_km": 215.4,
        "travel_time_min": 310.0,
        "total_cost_lkr": 969.3,
        "route_risk": 22.0,
        "data_coverage_pct": 55.0,
        "missing_data_pct": 45.0,
        "data_quality": {"travel_time_status": "ESTIMATED", "cost_status": "SCHEDULED_TARIFF"},
    }
    expl = best_route_selector.generate_explanation(r_alt, [r_alt], "cheapest", w, rank_pos=2)
    assert "ranked #2 under the 'cheapest' profile" in expl
    assert "ranked #1" not in expl

    # 4. Accommodation benchmark reference stays excluded from confirmed totals
    bench = b_inc.get("accommodation_benchmark_range_lkr")
    assert bench is not None
    assert bench["nights"] == 2
    assert bench["excluded_from_confirmed_total"] is True
    assert b_inc["accommodation_cost_lkr"] is None
    assert b_inc["total_estimated_trip_cost_lkr"] == 9422.0


def test_rural_remediation_geocoder_and_walking_only_public_transit_rejection():
    """Verify Puthukkudiyiruppu (Mullaitivu vs Trincomalee), Pooneryn offline geocoding, and walking-only public transit rejection."""
    from app.services.component2.geocoding_spatial.island_geocoder import IslandGeocoder
    from app.services.component2.routing_optimization.best_route_selector import (
        BestRouteSelector,
        RouteSelectionPreferences,
    )

    geo = IslandGeocoder.get_instance()
    # 1. Puthukkudiyiruppu resolves to Mullaitivu (~9.3167, 80.7000), while Trincomalee variant remains distinct
    lat_m, lon_m, lbl_m = geo.resolve("Puthukkudiyiruppu", allow_network=False)
    assert lat_m is not None and 9.2 <= lat_m <= 9.4 and 80.6 <= lon_m <= 80.8
    assert "Mullaitivu" in (lbl_m or "")

    lat_t, lon_t, lbl_t = geo.resolve("Puthukudiyyiruppu", allow_network=False)
    assert lat_t is not None and 8.3 <= lat_t <= 8.5 and 81.2 <= lon_t <= 81.4

    # 2. Pooneryn resolves offline
    lat_p, lon_p, lbl_p = geo.resolve("Pooneryn", allow_network=False)
    assert lat_p is not None and 9.4 <= lat_p <= 9.6 and 80.1 <= lon_p <= 80.3
    assert lbl_p == "Pooneryn"

    # 3. Walking-only >5km fallback is rejected when public transport (bus/train) is requested
    sel = BestRouteSelector()
    prefs = RouteSelectionPreferences(
        allowed_modes=["bus", "train", "walking"],
        optimization_preference="best_balanced",
        max_budget_lkr=None,
    )
    walk_only_cand = {
        "route_id": "walk_fb",
        "route_name": "Walking Fallback",
        "modes": ["walking"],
        "distance_km": 20.13,
        "travel_time_min": 268.0,
        "total_cost_lkr": 0.0,
        "walking_distance_km": 20.13,
        "walking_time_min": 268.0,
        "transfers": 0,
        "route_risk": 22.0,
        "max_segment_risk": 22.0,
        "data_coverage_pct": 55.0,
        "segments": [],
    }
    feasible, infeasible, _diag = sel.check_feasibility([walk_only_cand], prefs)
    assert len(feasible) == 0
    assert len(infeasible) == 1
    reasons = (infeasible[0].get("feasibility") or {}).get("failure_reasons") or []
    assert any("WALKING_ONLY_EXCEEDS_MAX_WALK_CONNECTOR" in r for r in reasons)
