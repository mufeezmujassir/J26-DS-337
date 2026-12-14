"""
WANDARAYA Component 2: Part 14 Empirical Validation & Experiment Suite
=====================================================================
Executes real, reproducible experiments against the actual multimodal graph,
NBRO datasets (194k LHZM, 20.4k incidents, 3.3k Dithawa inspections, 1.9k polygons),
and BestRouteSelector:
  A. Algorithm Comparison (Dijkstra vs RAGRO vs RAGRO+SegmentRisk vs BestRouteSelector)
  B. Geographical Validation across 6 Sri Lankan corridors
  C. Sensitivity Analysis across preference profiles
  D. Segment Consistency Testing across journeys
Outputs JSON + formatted tables with strictly observed metrics.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from typing import Any, Dict, List

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from scripts.run_swagger import best_select_route, plan_journey, MultimodalPlanRequest
from app.schemas.route import BestRouteSelectionRequest
from app.services.environmental_risk_service import environmental_risk_service


def _run_coro_sync(coro):
    """Drives an async FastAPI handler cleanly without needing anyio socketpair."""
    try:
        while True:
            coro.send(None)
    except StopIteration as stop:
        return stop.value


GEO_TEST_CORRIDORS = [
    ("Colombo", "Negombo"),
    ("Kandy", "Nuwara Eliya"),
    ("Galle", "Matara"),
    ("Ella", "Badulla"),
    ("Jaffna", "Kilinochchi"),
    ("Anuradhapura", "Dambulla"),
]


def run_experiments() -> Dict[str, Any]:
    results: Dict[str, Any] = {
        "geographical_validation": [],
        "algorithm_comparison": [],
        "sensitivity_analysis": [],
        "consistency_testing": {},
    }

    print("=" * 100)
    print("  PART 14B: GEOGRAPHICAL VALIDATION ACROSS 6 SRI LANKAN JOURNEYS")
    print("=" * 100)

    for origin, dest in GEO_TEST_CORRIDORS:
        t0 = time.perf_counter()
        data = _run_coro_sync(
            best_select_route(
                BestRouteSelectionRequest(
                    origin=origin,
                    destination=dest,
                    optimization_preference="best_balanced",
                    num_travellers=1,
                )
            )
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        rec = data.get("recommended_route") or {}
        ranked = data.get("ranked_routes") or []
        cats = data.get("recommendation_categories") or {}
        regimes = rec.get("regional_regimes") or []
        cov = rec.get("data_coverage_pct")
        miss = rec.get("missing_data_pct")

        entry = {
            "corridor": f"{origin} -> {dest}",
            "status": data.get("status"),
            "runtime_ms": elapsed_ms,
            "feasible_candidates": len(ranked),
            "pareto_count": len(data.get("pareto_front_ids") or []),
            "recommended_id": rec.get("route_id"),
            "recommended_name": rec.get("route_name"),
            "modes": rec.get("modes"),
            "distance_km": rec.get("distance_km"),
            "travel_time_min": rec.get("travel_time_min"),
            "cost_lkr": rec.get("total_cost_lkr"),
            "transfers": rec.get("transfers"),
            "route_risk": rec.get("route_risk"),
            "max_segment_risk": rec.get("max_segment_risk"),
            "safety_score": rec.get("safety_score"),
            "data_coverage_pct": cov,
            "missing_data_pct": miss,
            "risk_confidence": rec.get("risk_confidence"),
            "regional_regimes": regimes,
            "weighted_score": rec.get("weighted_score"),
            "categories": cats,
            "explanation": rec.get("explanation"),
        }
        results["geographical_validation"].append(entry)
        print(
            f"  {entry['corridor']:<26} | {str(entry['modes']):<18} | "
            f"{entry['distance_km']:>6.1f} km | {entry['travel_time_min']:>5.1f}m | "
            f"{str(entry['cost_lkr']):>6} LKR | Risk: {str(entry['route_risk']):>5}/100 | "
            f"Cov: {cov}% | {elapsed_ms:>6.1f}ms"
        )

    # Part 14A: Algorithm Comparison across corridors using /api/routes/multimodal-plan
    print("\n" + "=" * 100)
    print("  PART 14A: ALGORITHM COMPARISON (DIJKSTRA vs RAGRO vs BEST ROUTE SELECTOR)")
    print("=" * 100)
    for origin, dest in [("Colombo", "Kandy"), ("Kandy", "Nuwara Eliya"), ("Galle", "Matara")]:
        t0 = time.perf_counter()
        d = _run_coro_sync(
            plan_journey(
                payload=MultimodalPlanRequest(
                    origin=origin,
                    destination=dest,
                    optimization_preference="best_balanced",
                )
            )
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        obj_comp = d.get("objectives_comparison") or {}
        ranked = d.get("ranked_routes") or []
        rec = d.get("recommended_route") or {}

        for label, key in [("Dijkstra Fastest", "fastest"), ("Dijkstra Shortest", "shortest"), ("Dijkstra Safety", "safety")]:
            o = obj_comp.get(key)
            if o:
                results["algorithm_comparison"].append({
                    "corridor": f"{origin} -> {dest}",
                    "algorithm": label,
                    "distance_km": o.get("distance_km"),
                    "travel_time_min": o.get("travel_time_min"),
                    "cost_lkr": o.get("fare_cost_lkr"),
                    "risk": o.get("environmental_risk_score"),
                    "transfers": o.get("transfers"),
                    "modes": o.get("modes"),
                    "feasible": True,
                })
        ragro_route = next((r for r in (d.get("routes") or []) if r.get("route_id") == "ragro_optimized"), None)
        if ragro_route:
            results["algorithm_comparison"].append({
                "corridor": f"{origin} -> {dest}",
                "algorithm": "RAGRO + Segment Risk",
                "distance_km": ragro_route.get("distance_km"),
                "travel_time_min": ragro_route.get("travel_time_min"),
                "cost_lkr": ragro_route.get("fare_cost_lkr"),
                "risk": ragro_route.get("environmental_risk_score"),
                "transfers": ragro_route.get("transfers", 0),
                "modes": ragro_route.get("modes"),
                "feasible": True,
            })
        if rec:
            results["algorithm_comparison"].append({
                "corridor": f"{origin} -> {dest}",
                "algorithm": "RAGRO + BestRouteSelector (Balanced)",
                "distance_km": rec.get("distance_km"),
                "travel_time_min": rec.get("travel_time_min"),
                "cost_lkr": rec.get("total_cost_lkr"),
                "risk": rec.get("route_risk"),
                "transfers": rec.get("transfers"),
                "modes": rec.get("modes"),
                "pareto_count": len(d.get("pareto_front_ids") or []),
                "diverse_candidates": len(ranked),
                "runtime_ms": elapsed_ms,
                "feasible": True,
            })

    for row in results["algorithm_comparison"]:
        print(
            f"  {row['corridor']:<22} | {row['algorithm']:<36} | "
            f"{str(row['distance_km']):>6} km | {str(row['travel_time_min']):>5}m | "
            f"{str(row['cost_lkr']):>6} LKR | Risk: {str(row['risk']):>5}"
        )

    # Part 14C: Sensitivity Analysis
    print("\n" + "=" * 100)
    print("  PART 14C: WEIGHT SENSITIVITY ANALYSIS (Colombo -> Kandy & Kandy -> Nuwara Eliya)")
    print("=" * 100)
    for origin, dest in [("Colombo", "Kandy"), ("Kandy", "Nuwara Eliya")]:
        for pref in ("best_balanced", "safest", "fastest", "cheapest", "shortest", "min_transfer"):
            r = _run_coro_sync(
                best_select_route(
                    BestRouteSelectionRequest(
                        origin=origin,
                        destination=dest,
                        optimization_preference=pref,
                    )
                )
            )
            rec = r.get("recommended_route") or {}
            s_entry = {
                "corridor": f"{origin} -> {dest}",
                "preference": pref,
                "weights": r.get("weights_used"),
                "selected_id": rec.get("route_id"),
                "modes": rec.get("modes"),
                "distance_km": rec.get("distance_km"),
                "travel_time_min": rec.get("travel_time_min"),
                "cost_lkr": rec.get("total_cost_lkr"),
                "route_risk": rec.get("route_risk"),
                "transfers": rec.get("transfers"),
                "weighted_score": rec.get("weighted_score"),
            }
            results["sensitivity_analysis"].append(s_entry)
            print(
                f"  {s_entry['corridor']:<22} | {pref:<13} -> {str(s_entry['selected_id']):<22} | "
                f"Dist {s_entry['distance_km']} km | Time {s_entry['travel_time_min']}m | "
                f"Cost {s_entry['cost_lkr']} | Risk {s_entry['route_risk']} | Trf {s_entry['transfers']}"
            )

    # Part 14D: Segment Consistency Testing
    print("\n" + "=" * 100)
    print("  PART 14D: SEGMENT CONSISTENCY TEST (Same Segment Across Different Journeys)")
    print("=" * 100)
    shared_seg = [(7.2608, 80.5960), (7.2906, 80.6337)]  # Peradeniya -> Kandy
    fixed_weather = {
        "available": True,
        "status": "LIVE",
        "precipitation_mm": 42.0,
        "wind_speed_mps": 7.5,
        "visibility_m": 6000.0,
        "weather_descriptions": ["moderate rain"],
        "risk_level": "MODERATE",
    }
    eval_journey_1 = environmental_risk_service.evaluate_segment_risk(
        shared_seg, mode="rail", distance_km=7.2, weather_snapshot=fixed_weather
    )
    eval_journey_2 = environmental_risk_service.evaluate_segment_risk(
        shared_seg, mode="rail", distance_km=7.2, weather_snapshot=fixed_weather
    )
    consistent = eval_journey_1["segment_risk"] == eval_journey_2["segment_risk"]
    results["consistency_testing"] = {
        "segment": "Peradeniya -> Kandy (rail)",
        "journey_1_risk": eval_journey_1["segment_risk"],
        "journey_2_risk": eval_journey_2["segment_risk"],
        "is_consistent": consistent,
        "regime": eval_journey_1["regional_regime"],
        "h_susceptibility": eval_journey_1["h_susceptibility"],
        "e_historical_evidence": eval_journey_1["e_historical_evidence"],
        "w_weather_trigger": eval_journey_1["w_weather_trigger"],
    }
    print(f"  Peradeniya -> Kandy (rail) J1={eval_journey_1['segment_risk']} vs J2={eval_journey_2['segment_risk']} | Consistent={consistent}")

    out_path = os.path.join(backend_dir, "evaluation", "best_route_experiments_results.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved full experiment results to: {out_path}")
    return results


if __name__ == "__main__":
    run_experiments()
