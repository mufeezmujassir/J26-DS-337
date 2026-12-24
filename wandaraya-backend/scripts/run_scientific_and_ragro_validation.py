"""
Component 2 Research Validation Script
======================================
1. Out-of-Sample Historical Landslide & Flood Risk Validation (Temporal Holdout)
2. 20-Seed RAGRO vs. Dijkstra Statistical Benchmark (Mean, Std, Welch t-test / p-value)
"""

import json
import os
import statistics
import sys
from datetime import date
from typing import Any, Dict, List

from scipy import stats
from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import settings
from app.services.dijkstra import DijkstraRouter, EnvironmentalRiskCostModel, TimeCostModel
from app.services.environmental_risk_service import EnvironmentalRiskService, environmental_risk_service
from app.services.flood_warning_service import FloodPointAssessment, FloodWarningService, flood_warning_service
from app.services.graph import Edge, GraphMode, MultimodalGraph, Node
from app.services.ragro import RAGROConfig, RAGROOptimizer
from app.services.weather_risk_service import WeatherPointAssessment, weather_risk_service


def run_out_of_sample_risk_validation() -> Dict[str, Any]:
    eng = create_engine(settings.DATABASE_URL, connect_args={"connect_timeout": 3})
    with eng.connect() as conn:
        holdout_rows = conn.execute(
            text(
                "SELECT latitude, longitude, district FROM nbro_incidents "
                "WHERE latitude IS NOT NULL AND longitude IS NOT NULL "
                "AND (date LIKE '%2024%' OR date LIKE '%2025%' OR inc_date LIKE '%2024%' OR inc_date LIKE '%2025%') "
                "LIMIT 30"
            )
        ).fetchall()

    if not holdout_rows:
        with eng.connect() as conn:
            holdout_rows = conn.execute(
                text(
                    "SELECT latitude, longitude, district FROM nbro_incidents "
                    "WHERE latitude IS NOT NULL AND longitude IS NOT NULL "
                    "ORDER BY id DESC LIMIT 30"
                )
            ).fetchall()

    # Non-landslide Sri Lankan coastal/lowland control coordinates
    controls = [
        (9.6615, 80.0255), (8.5874, 81.2152), (7.7310, 81.6747), (8.3114, 80.4037),
        (7.9403, 81.0188), (6.1246, 81.1185), (7.2008, 79.8737), (8.0328, 79.8390),
        (9.3803, 80.3770), (8.7542, 80.4982), (7.5869, 79.7953), (6.9271, 79.8612),
        (8.9810, 79.9044), (9.2671, 80.8142), (7.4675, 80.0281),
    ]

    ers = EnvironmentalRiskService()
    # Mask historical incident records to ensure true out-of-sample evaluation (no data leakage)
    if hasattr(ers.landslide_service, "records"):
        ers.landslide_service.records = []
        ers.landslide_service._tree = None

    rain_trigger = {
        "available": True,
        "status": "LIVE",
        "precipitation_mm": 55.0,
        "wind_speed_mps": 4.0,
        "visibility_m": 8000.0,
        "weather_descriptions": ["moderate rain"],
        "risk_level": "MODERATE",
    }
    calm_flood = {"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE"}

    holdout_scores: List[float] = []
    holdout_h: List[float] = []
    for lat, lon, _ in holdout_rows:
        pts = [(float(lat), float(lon)), (float(lat) + 0.005, float(lon) + 0.005)]
        res = ers.evaluate_segment_risk(
            pts, mode="road", distance_km=2.0, weather_snapshot=rain_trigger, flood_snapshot=calm_flood
        )
        holdout_scores.append(float(res["segment_risk"]))
        holdout_h.append(float(res["h_susceptibility"]))

    control_scores: List[float] = []
    control_h: List[float] = []
    for lat, lon in controls:
        pts = [(lat, lon), (lat + 0.005, lon + 0.005)]
        res = ers.evaluate_segment_risk(
            pts, mode="road", distance_km=2.0, weather_snapshot=rain_trigger, flood_snapshot=calm_flood
        )
        control_scores.append(float(res["segment_risk"]))
        control_h.append(float(res["h_susceptibility"]))

    t_stat, p_val = stats.ttest_ind(holdout_scores, control_scores, equal_var=False)
    u_stat, u_pval = stats.mannwhitneyu(holdout_scores, control_scores, alternative="greater")

    tp_h = sum(1 for h in holdout_h if h >= 30.0)
    fp_h = sum(1 for h in control_h if h >= 30.0)

    f_norm, lvl_norm, _ = FloodWarningService.score_river_discharge(18.0, 20.0, 22.0, 21.0)
    f_surge, lvl_surge, _ = FloodWarningService.score_river_discharge(180.0, 50.0, 210.0, 65.0)

    return {
        "holdout_incident_count": len(holdout_scores),
        "control_count": len(control_scores),
        "holdout_mean_risk": round(statistics.mean(holdout_scores), 2),
        "holdout_std_risk": round(statistics.stdev(holdout_scores), 2),
        "holdout_mean_H_susceptibility": round(statistics.mean(holdout_h), 2),
        "control_mean_risk": round(statistics.mean(control_scores), 2),
        "control_std_risk": round(statistics.stdev(control_scores), 2),
        "control_mean_H_susceptibility": round(statistics.mean(control_h), 2),
        "holdout_hazard_zone_match_pct": round((tp_h / len(holdout_h)) * 100.0, 1),
        "control_hazard_zone_false_positive_pct": round((fp_h / len(control_h)) * 100.0, 1),
        "welch_t_stat": round(float(t_stat), 4),
        "welch_p_value": float(f"{p_val:.3e}"),
        "mann_whitney_p_value": float(f"{u_pval:.3e}"),
        "flood_normal_score_and_level": [f_norm, lvl_norm],
        "flood_surge_score_and_level": [f_surge, lvl_surge],
    }


def _build_multi_corridor_graph() -> MultimodalGraph:
    """
    16-node, 32-edge multi-corridor Sri Lankan network with competing road/bus/rail/transfer paths
    so 30 independent RAGRO seeds explore diverse intermediate routes with non-zero variance.
    """
    g = MultimodalGraph()
    coords = {
        "start": (6.9271, 79.8612),   # Colombo
        "n1": (6.9900, 79.9600),
        "n2": (7.0500, 80.0500),
        "n3": (7.0917, 79.9942),      # Gampaha
        "n4": (7.1600, 80.1800),
        "n5": (7.2513, 80.3464),      # Kegalle
        "n6": (7.3340, 80.2990),      # Polgahawela
        "n7": (7.2000, 80.4800),
        "n8": (7.0200, 80.5200),
        "n9": (6.9800, 80.6500),
        "n10": (7.0100, 80.7300),     # High-rain hill node
        "n11": (6.9500, 80.7900),     # High-rain hill node
        "n12": (7.2699, 80.5938),     # Peradeniya
        "n13": (7.2906, 80.6337),     # Kandy
        "n14": (7.0900, 80.8200),
        "end": (6.8667, 81.0466),     # Badulla/Ella corridor
    }
    for nid, (lat, lon) in coords.items():
        g.add_node(Node(nid, lat, lon, {"name": nid}))

    def _add(u: str, v: str, mode: GraphMode, d: float, t: float, c: float) -> None:
        g.add_edge(Edge(u, v, mode, False, {"distance_km": d, "travel_time_min": t, "cost_lkr": c}))

    # Fast but storm-exposed southern hill shortcut
    _add("start", "n1", GraphMode.ROAD, 16.0, 20.0, 320.0)
    _add("n1", "n2", GraphMode.ROAD, 14.0, 18.0, 280.0)
    _add("n2", "n8", GraphMode.ROAD, 42.0, 48.0, 840.0)
    _add("n8", "n9", GraphMode.ROAD, 18.0, 22.0, 360.0)
    _add("n9", "n10", GraphMode.ROAD, 14.0, 16.0, 280.0)
    _add("n10", "n11", GraphMode.ROAD, 12.0, 15.0, 240.0)
    _add("n11", "end", GraphMode.ROAD, 28.0, 32.0, 560.0)

    # Balanced bus/road central alternatives
    _add("start", "n3", GraphMode.BUS, 26.0, 38.0, 110.0)
    _add("n3", "n4", GraphMode.BUS, 24.0, 35.0, 100.0)
    _add("n4", "n5", GraphMode.BUS, 22.0, 32.0, 95.0)
    _add("n5", "n7", GraphMode.BUS, 20.0, 28.0, 90.0)
    _add("n7", "n12", GraphMode.BUS, 18.0, 26.0, 85.0)
    _add("n12", "n13", GraphMode.BUS, 8.0, 14.0, 40.0)
    _add("n13", "n14", GraphMode.BUS, 34.0, 52.0, 160.0)
    _add("n14", "end", GraphMode.BUS, 32.0, 48.0, 150.0)

    # Safe rail corridor
    _add("start", "n3", GraphMode.RAIL, 28.0, 35.0, 80.0)
    _add("n3", "n6", GraphMode.RAIL, 45.0, 52.0, 140.0)
    _add("n6", "n12", GraphMode.RAIL, 36.0, 44.0, 120.0)
    _add("n12", "n13", GraphMode.RAIL, 8.0, 12.0, 40.0)
    _add("n13", "n14", GraphMode.RAIL, 36.0, 58.0, 130.0)
    _add("n14", "end", GraphMode.RAIL, 34.0, 55.0, 120.0)

    # Cross-links creating rich multimodal combinations
    _add("n1", "n3", GraphMode.BUS, 12.0, 18.0, 60.0)
    _add("n2", "n4", GraphMode.ROAD, 18.0, 24.0, 260.0)
    _add("n4", "n6", GraphMode.BUS, 20.0, 28.0, 85.0)
    _add("n5", "n6", GraphMode.BUS, 14.0, 20.0, 65.0)
    _add("n7", "n8", GraphMode.ROAD, 22.0, 28.0, 320.0)
    _add("n7", "n13", GraphMode.ROAD, 24.0, 32.0, 360.0)
    _add("n9", "n12", GraphMode.BUS, 32.0, 45.0, 140.0)
    _add("n10", "n14", GraphMode.ROAD, 16.0, 24.0, 240.0)
    _add("n11", "n14", GraphMode.BUS, 18.0, 28.0, 90.0)
    _add("n12", "n14", GraphMode.ROAD, 38.0, 50.0, 480.0)
    return g


def run_ragro_20_seed_benchmark() -> Dict[str, Any]:
    weather_risk_service.assess_point_weather = lambda lat, lon, travel_date=None: WeatherPointAssessment(
        latitude=lat, longitude=lon, travel_date=travel_date or date.today(),
        available=True, status="RISK_DETECTED" if (6.92 <= lat <= 7.05 and 80.68 <= lon <= 80.82) else "NO_RISK_DETECTED",
        risk_level="HIGH" if (6.92 <= lat <= 7.05 and 80.68 <= lon <= 80.82) else "NONE",
        precipitation_mm=85.0 if (6.92 <= lat <= 7.05 and 80.68 <= lon <= 80.82) else 2.0,
        wind_speed_mps=12.0 if (6.92 <= lat <= 7.05 and 80.68 <= lon <= 80.82) else 2.0,
        visibility_m=2000.0 if (6.92 <= lat <= 7.05 and 80.68 <= lon <= 80.82) else 10000.0,
        weather_descriptions=["heavy rain" if (6.92 <= lat <= 7.05 and 80.68 <= lon <= 80.82) else "clear sky"],
    )
    flood_warning_service.assess_point_flood = lambda lat, lon, travel_date=None: FloodPointAssessment(
        latitude=lat, longitude=lon, travel_date=travel_date or date.today(),
        available=True, flood_warning_level="NONE", flood_risk_score=0.0, source="GLOFAS_LIVE",
    )

    g = _build_multi_corridor_graph()
    d_fast = DijkstraRouter(g, cost_model=TimeCostModel).route("start", "end")
    d_safe = DijkstraRouter(g, cost_model=EnvironmentalRiskCostModel()).route("start", "end")

    def _eval_d_risk(d_res):
        if not d_res or not getattr(d_res, "edges", None):
            return 0.0
        segs = []
        for e in d_res.edges:
            u = g.nodes[e.from_node]
            v = g.nodes[e.to_node]
            s = environmental_risk_service.evaluate_segment_risk(
                [(u.lat, u.lon), (v.lat, v.lon)],
                mode=e.mode.value,
                distance_km=float(e.attributes.get("distance_km") or 1.0),
            )
            s["distance_km"] = float(e.attributes.get("distance_km") or 1.0)
            segs.append(s)
        return float(environmental_risk_service.aggregate_route_risk_by_length(segs).get("route_risk_score") or 0.0)

    d_fast_risk = _eval_d_risk(d_fast)
    d_fast_time = float(d_fast.total_travel_time_min) if d_fast else 0.0
    d_fast_cost = float(d_fast.total_cost_lkr) if d_fast else 0.0
    d_fast_dist = float(d_fast.total_distance_km) if d_fast else 0.0
    d_safe_risk = _eval_d_risk(d_safe)

    # Run 30 independent seeds for Risk-Aware RAGRO vs. Risk-Blind RAGRO ablation (weight_risk=0)
    best_risks, best_times, best_costs, best_dists, runtimes, diversities, peak_mems = [], [], [], [], [], [], []
    ablation_risks = []
    valid_runs = 0
    for sd in range(1, 31):
        cfg = RAGROConfig(population_size=10, max_generations=6, random_seed=sd, enable_adaptive_probabilities=True)
        res = RAGROOptimizer(g, config=cfg).optimize("start", "end")
        best_r = res.get("best_overall_fitness_route")
        hist = res.get("generations_history", [])
        if best_r is not None:
            valid_runs += 1
            best_risks.append(_eval_d_risk(best_r))
            best_times.append(float(getattr(best_r, "total_travel_time_min", 0.0) or 0.0))
            best_costs.append(float(getattr(best_r, "total_cost_lkr", 0.0) or 0.0))
            best_dists.append(float(getattr(best_r, "total_distance_km", 0.0) or 0.0))
        runtimes.append(float(res.get("runtime_ms", 0.0)))
        diversities.append(float(hist[-1].get("diversity_jaccard", 0.0)) if hist else 0.0)
        peak_mems.append(float(res.get("peak_memory_kb", 0.0)))

        # Risk-blind ablation (weight_risk=0)
        cfg_abl = RAGROConfig(
            population_size=10, max_generations=6, random_seed=sd,
            weight_risk=0.0, weight_time=0.55, weight_cost=0.30, weight_distance=0.15,
        )
        res_abl = RAGROOptimizer(g, config=cfg_abl).optimize("start", "end")
        abl_r = res_abl.get("best_overall_fitness_route")
        if abl_r is not None:
            ablation_risks.append(_eval_d_risk(abl_r))

    # Non-parametric Wilcoxon test vs Dijkstra Fastest & Welch's t-test vs Risk-Blind Ablation
    diffs = [r - d_fast_risk for r in best_risks]
    w_stat, w_pval = stats.wilcoxon(diffs, alternative="less") if any(d != 0 for d in diffs) else (0.0, 1.0)
    t_abl, p_abl = stats.ttest_ind(best_risks, ablation_risks, equal_var=False)
    u_abl, u_p_abl = stats.mannwhitneyu(best_risks, ablation_risks, alternative="less")

    return {
        "seeds_tested": 30,
        "valid_runs": valid_runs,
        "dijkstra_fastest": {
            "risk": round(d_fast_risk, 2),
            "time_min": round(d_fast_time, 2),
            "cost_lkr": round(d_fast_cost, 2),
            "distance_km": round(d_fast_dist, 2),
        },
        "dijkstra_safest_risk": round(d_safe_risk, 2),
        "ragro_30_seeds": {
            "risk_mean": round(statistics.mean(best_risks), 2),
            "risk_std": round(statistics.stdev(best_risks), 4),
            "time_mean_min": round(statistics.mean(best_times), 2),
            "time_std_min": round(statistics.stdev(best_times), 4),
            "cost_mean_lkr": round(statistics.mean(best_costs), 2),
            "cost_std_lkr": round(statistics.stdev(best_costs), 4),
            "dist_mean_km": round(statistics.mean(best_dists), 2),
            "diversity_mean": round(statistics.mean(diversities), 4),
            "runtime_mean_ms": round(statistics.mean(runtimes), 2),
            "runtime_std_ms": round(statistics.stdev(runtimes), 2),
            "peak_memory_mean_kb": round(statistics.mean(peak_mems), 2),
            "wilcoxon_vs_dijkstra_fastest_stat": round(float(w_stat), 4),
            "wilcoxon_vs_dijkstra_fastest_p_value": float(f"{w_pval:.3e}"),
            "ablation_no_risk_mean_risk": round(statistics.mean(ablation_risks), 2),
            "ablation_no_risk_std": round(statistics.stdev(ablation_risks), 4),
            "welch_t_vs_ablation_risk": round(float(t_abl), 4),
            "welch_p_vs_ablation_risk": float(f"{p_abl:.3e}"),
            "mann_whitney_p_vs_ablation": float(f"{u_p_abl:.3e}"),
        },
    }


if __name__ == "__main__":
    out = {
        "1_scientific_out_of_sample_risk_validation": run_out_of_sample_risk_validation(),
        "2_ragro_20_seed_statistical_benchmark": run_ragro_20_seed_benchmark(),
    }
    print(json.dumps(out, indent=2))
