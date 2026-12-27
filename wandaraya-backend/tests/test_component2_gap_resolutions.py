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
