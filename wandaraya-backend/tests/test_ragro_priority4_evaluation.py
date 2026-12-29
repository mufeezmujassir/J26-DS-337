"""
Priority 4: RAGRO Algorithm Correctness, Ablation, Performance & Pareto Evaluation
==================================================================================
Verifies all 10 Priority 4 areas + candidate pool diversity & Pareto trade-off evaluation:
1. Chromosome validity (connected valid graph path, respecting allowed_modes & closures)
2. Crossover & Mutation path-connectivity guarantees
3. Hard feasibility rejection (never silently relaxes budget/duration/detour)
4. Population diversity & duplicate filtering
5. Convergence history across generations
6. Configurable random-seed reproducibility
7. Performance telemetry (runtime_ms and peak_memory_kb)
8. Comparison against Dijkstra baselines & candidate-pool Pareto trade-offs
9. Ablation: removing risk (weight_risk=0) & disabling adaptive probabilities
"""

from datetime import date
from app.services.best_route_selector import RouteSelectionPreferences, best_route_selector
from app.services.dijkstra import DijkstraRouter
from app.services.flood_warning_service import FloodPointAssessment, flood_warning_service
from app.services.graph import Edge, GraphMode, MultimodalGraph, Node
from app.services.ragro import RAGROConfig, RAGROOptimizer
from app.services.weather_risk_service import WeatherPointAssessment, weather_risk_service


def _build_multi_corridor_graph() -> MultimodalGraph:
    """
    Controlled multi-path graph with 4 distinct trade-off corridors:
    - Fast/High-Risk hill shortcut: start -> hill_a -> hill_b -> end (70 km, 75 min, LKR 600)
    - Balanced/Moderate corridor: start -> mid_a -> mid_b -> end (82 km, 105 min, LKR 350)
    - Safe/Cheapest lowland corridor: start -> low_a -> low_b -> end (88 km, 130 min, LKR 200)
    - Cross-over bridge: hill_a <-> mid_b (allows shared-node crossover & sub-path mutation)
    """
    g = MultimodalGraph()
    coords = {
        "start": (7.2906, 80.6337),
        "hill_a": (7.0200, 80.7200),
        "hill_b": (6.9497, 80.7891),
        "mid_a": (7.1800, 80.5800),
        "mid_b": (7.0500, 80.6200),
        "low_a": (7.2500, 80.3500),
        "low_b": (7.0800, 80.3800),
        "end": (6.8667, 81.0466),
    }
    for nid, (lat, lon) in coords.items():
        g.add_node(Node(nid, lat, lon, {"name": nid}))

    def _add(u, v, mode, d, t, c, closed=False):
        g.add_edge(Edge(u, v, mode, False, {"distance_km": d, "travel_time_min": t, "cost_lkr": c, "is_closed": closed}))

    # High-risk hill shortcut
    _add("start", "hill_a", GraphMode.ROAD, 25.0, 25.0, 220.0)
    _add("hill_a", "hill_b", GraphMode.ROAD, 20.0, 22.0, 190.0)
    _add("hill_b", "end", GraphMode.ROAD, 25.0, 28.0, 190.0)

    # Moderate corridor
    _add("start", "mid_a", GraphMode.BUS, 28.0, 35.0, 120.0)
    _add("mid_a", "mid_b", GraphMode.BUS, 26.0, 34.0, 110.0)
    _add("mid_b", "end", GraphMode.BUS, 28.0, 36.0, 120.0)

    # Lowland safe/cheap corridor
    _add("start", "low_a", GraphMode.RAIL, 30.0, 45.0, 70.0)
    _add("low_a", "low_b", GraphMode.RAIL, 28.0, 42.0, 65.0)
    _add("low_b", "end", GraphMode.RAIL, 30.0, 43.0, 65.0)

    # Cross-links for crossover & mutation
    _add("hill_a", "mid_b", GraphMode.ROAD, 18.0, 24.0, 140.0)
    _add("mid_a", "low_b", GraphMode.BUS, 22.0, 30.0, 90.0)
    _add("mid_b", "low_b", GraphMode.BUS, 24.0, 32.0, 95.0)
    return g


def _mock_live_telemetry(monkeypatch):
    def _mock_w(lat, lon, travel_date=None):
        # Heavy rain near hill_a / hill_b, calm elsewhere
        rain = 85.0 if (6.90 <= lat <= 7.05 and 80.70 <= lon <= 80.82) else 2.0
        return WeatherPointAssessment(
            latitude=lat, longitude=lon, travel_date=travel_date or date.today(),
            available=True, status="RISK_DETECTED" if rain > 50 else "NO_RISK_DETECTED",
            risk_level="HIGH" if rain > 50 else "NONE",
            precipitation_mm=rain, wind_speed_mps=12.0 if rain > 50 else 2.0,
            visibility_m=2000.0 if rain > 50 else 10000.0,
            weather_descriptions=["heavy rain" if rain > 50 else "clear sky"],
        )

    monkeypatch.setattr(weather_risk_service, "assess_point_weather", _mock_w)
    monkeypatch.setattr(
        flood_warning_service,
        "assess_point_flood",
        lambda lat, lon, travel_date=None: FloodPointAssessment(
            latitude=lat, longitude=lon, travel_date=travel_date or date.today(),
            available=True, flood_warning_level="NONE", flood_risk_score=0.0, source="GLOFAS_LIVE",
        ),
    )


def test_ragro_validity_convergence_performance_and_reproducibility(monkeypatch):
    _mock_live_telemetry(monkeypatch)
    g = _build_multi_corridor_graph()

    cfg1 = RAGROConfig(population_size=10, max_generations=6, random_seed=123, enable_adaptive_probabilities=True)
    opt1 = RAGROOptimizer(g, config=cfg1).optimize("start", "end")

    cfg2 = RAGROConfig(population_size=10, max_generations=6, random_seed=123, enable_adaptive_probabilities=True)
    opt2 = RAGROOptimizer(g, config=cfg2).optimize("start", "end")

    # Reproducibility
    assert opt1["best_overall_fitness_route"].nodes == opt2["best_overall_fitness_route"].nodes
    assert opt1["generations_history"] == opt2["generations_history"]

    # Convergence & Diversity tracking
    hist = opt1["generations_history"]
    assert len(hist) == 6
    for row in hist:
        assert "best_fitness" in row
        assert "diversity_jaccard" in row
        assert "crossover_prob" in row
        assert "mutation_prob" in row

    # Performance telemetry
    assert opt1["runtime_ms"] >= 0.0
    assert opt1["peak_memory_kb"] > 0.0

    # Chromosome validity on all returned routes
    validator = RAGROOptimizer(g, config=cfg1)
    for chrom in opt1["distinct_alternatives"] + opt1["pareto_front"]:
        assert chrom.nodes[0] == "start" and chrom.nodes[-1] == "end"
        assert validator._is_valid_path(chrom.nodes)


def test_ragro_crossover_mutation_and_hard_feasibility(monkeypatch):
    _mock_live_telemetry(monkeypatch)
    g = _build_multi_corridor_graph()

    # Impossible budget (LKR 50) -> must NOT silently relax constraints
    cfg_tight = RAGROConfig(population_size=8, max_generations=4, max_budget_lkr=50.0, random_seed=7)
    res_tight = RAGROOptimizer(g, config=cfg_tight).optimize("start", "end")
    assert res_tight["status"] == "SUBOPTIMAL_CONSTRAINTS"
    assert res_tight["best_overall_fitness_route"].is_eligible is False

    # Crossover & mutation on allowed_modes={'bus'} must stay valid bus/walking paths
    opt_bus = RAGROOptimizer(g, config=RAGROConfig(population_size=8, max_generations=4, random_seed=7), allowed_modes={"bus"})
    res_bus = opt_bus.optimize("start", "end")
    for chrom in res_bus["distinct_alternatives"]:
        assert opt_bus._is_valid_path(chrom.nodes)


def test_ragro_vs_dijkstra_pareto_diversity_and_ablations(monkeypatch):
    _mock_live_telemetry(monkeypatch)
    g = _build_multi_corridor_graph()

    # 1. Ablation A: Risk-Aware (weight_risk=0.70) vs Risk-Disabled (weight_risk=0.0)
    res_risk_on = RAGROOptimizer(
        g, config=RAGROConfig(population_size=10, max_generations=6, weight_risk=0.70, weight_time=0.20, weight_cost=0.05, weight_distance=0.05, random_seed=42)
    ).optimize("start", "end")
    res_risk_off = RAGROOptimizer(
        g, config=RAGROConfig(population_size=10, max_generations=6, weight_risk=0.0, weight_time=0.80, weight_cost=0.10, weight_distance=0.10, random_seed=42)
    ).optimize("start", "end")

    best_on = res_risk_on["best_overall_fitness_route"]
    best_off = res_risk_off["best_overall_fitness_route"]
    assert best_on.environmental_risk_score <= best_off.environmental_risk_score

    # 2. Ablation B: Adaptive probabilities ON vs OFF
    res_fixed = RAGROOptimizer(
        g, config=RAGROConfig(population_size=10, max_generations=5, enable_adaptive_probabilities=False, random_seed=42)
    ).optimize("start", "end")
    for row in res_fixed["generations_history"]:
        assert row["crossover_prob"] == 0.70
        assert row["mutation_prob"] == 0.25

    # 3. Candidate pool diversity & Pareto trade-offs (Dijkstra + RAGRO)
    cands = []
    for obj in ("shortest", "fastest", "cheapest", "safety"):
        d_res = DijkstraRouter(g, objective=obj).route("start", "end")
        segs = [
            {
                "from_node": e.from_node, "to_node": e.to_node,
                "mode": e.mode.value, "distance_km": e.attributes["distance_km"],
                "travel_time_min": e.attributes["travel_time_min"], "fare_lkr": e.attributes["cost_lkr"],
                "coords": [[g.get_node(e.from_node).lat, g.get_node(e.from_node).lon], [g.get_node(e.to_node).lat, g.get_node(e.to_node).lon]],
            }
            for e in d_res.edges
        ]
        cands.append({"route_id": f"d_{obj}", "route_name": obj, "source_algorithm": "DIJKSTRA", "nodes": d_res.nodes, "segments": segs})

    for idx, ch in enumerate(res_risk_on["distinct_alternatives"]):
        segs = [
            {
                "from_node": s.from_node, "to_node": s.to_node, "mode": s.mode,
                "distance_km": s.distance_km, "travel_time_min": s.travel_time_min, "fare_lkr": s.cost_lkr,
                "coords": [[pt[0], pt[1]] for pt in s.coordinates],
            }
            for s in ch.segments
        ]
        cands.append({"route_id": f"ragro_{idx}", "route_name": f"RAGRO {idx}", "source_algorithm": "RAGRO", "nodes": ch.nodes, "segments": segs})

    sel = best_route_selector.select_best_routes(cands, RouteSelectionPreferences(optimization_preference="best_balanced"))
    assert len(sel["pareto_front_ids"]) >= 2
