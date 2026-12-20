"""
WANDARAYA Component 2: Single-File Full End-to-End Terminal Runner
===================================================================
Run this one file in the terminal to enter all journey inputs interactively
(or pass CLI flags) and inspect the complete Component 2 output:
- Geocoding & Multimodal Graph Snapping
- Dijkstra (7 objectives) + RAGRO + BestRouteSelector (Pareto + Ranking)
- Landslide Shape Matching (NBROPolygon, LHZM, Dithawa Inspections, Incidents)
- Live Weather, Flood Warning (GloFAS / GDACS), and Official DMC Warnings
- Vehicle Fuel Cost Estimation (CEYPETCO)
"""

import argparse
import json
import os
import sys
from datetime import date
from typing import Any, Dict, List, Optional, Set

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from scripts.run_swagger import get_graph
from app.services.best_route_selector import (
    RouteSelectionPreferences,
    SafetyPreferences,
    best_route_selector,
)
from app.services.dijkstra import DijkstraRouter
from app.services.environmental_risk_service import environmental_risk_service
from app.services.fuel_service import fuel_service
from app.services.island_geocoder import geocoder
from app.services.landslide_service import landslide_service
from app.services.ragro import RAGROConfig, RAGROOptimizer
from app.services.spatial import find_nearest_routable_node


def _prompt(label: str, default: Optional[str] = None) -> str:
    suffix = f" [{default}]" if default is not None else ""
    val = input(f"{label}{suffix}: ").strip()
    return val if val else (default or "")


def _prompt_float(label: str) -> Optional[float]:
    val = input(f"{label} (Enter to skip): ").strip()
    if not val:
        return None
    try:
        return float(val)
    except ValueError:
        return None


def _prompt_int(label: str, default: Optional[int] = None) -> Optional[int]:
    suffix = f" [{default}]" if default is not None else " (Enter to skip)"
    val = input(f"{label}{suffix}: ").strip()
    if not val:
        return default
    try:
        return int(val)
    except ValueError:
        return default


def _prompt_bool(label: str, default: bool = False) -> bool:
    d_str = "Y/n" if default else "y/N"
    val = input(f"{label} [{d_str}]: ").strip().lower()
    if not val:
        return default
    return val in ("y", "yes", "1", "true")


def gather_inputs(args: argparse.Namespace) -> Dict[str, Any]:
    if args.origin and args.destination:
        return {
            "origin": args.origin,
            "destination": args.destination,
            "preference": args.preference,
            "allowed_modes": [m.strip().lower() for m in args.modes.split(",") if m.strip()] if args.modes else None,
            "excluded_modes": [m.strip().lower() for m in args.exclude.split(",") if m.strip()] if args.exclude else None,
            "num_travellers": args.travellers,
            "max_budget_lkr": args.max_budget,
            "max_duration_min": args.max_duration,
            "max_transfers": args.max_transfers,
            "avoid_high_susceptibility": args.avoid_high_susc,
            "avoid_known_hazards": args.avoid_hazards,
            "vehicle_id": args.vehicle_id,
            "is_return_trip": args.return_trip,
            "show_json": args.json,
        }

    print("=" * 75)
    print("  WANDARAYA COMPONENT 2: FULL INTERACTIVE TERMINAL TEST")
    print("=" * 75)
    origin = _prompt("1. Origin place or 'lat,lon'", "Kandy")
    destination = _prompt("2. Destination place or 'lat,lon'", "Nuwara Eliya")
    preference = _prompt(
        "3. Optimization preference (best_balanced/safest/fastest/cheapest/shortest/min_transfer)",
        "best_balanced",
    )
    modes_raw = _prompt("4. Allowed modes comma-separated (blank = all: road,bus,rail,walking)", "")
    excl_raw = _prompt("5. Excluded modes comma-separated (blank = none)", "")
    num_travellers = _prompt_int("6. Number of travellers", 1) or 1
    max_budget = _prompt_float("7. Max budget in LKR")
    max_duration = _prompt_float("8. Max duration in minutes")
    max_transfers = _prompt_int("9. Max transfers")
    avoid_high_susc = _prompt_bool("10. Avoid high landslide susceptibility?", False)
    avoid_hazards = _prompt_bool("11. Avoid known hazard corridors?", False)
    vehicle_id = _prompt_int("12. Vehicle ID for fuel estimate (1=Alto, 2=Vitz, etc.)", 1) or 1
    is_return = _prompt_bool("13. Return trip (doubles distance for fuel)?", False)
    show_json = _prompt_bool("14. Print full JSON output at the end?", False)

    return {
        "origin": origin,
        "destination": destination,
        "preference": preference,
        "allowed_modes": [m.strip().lower() for m in modes_raw.split(",") if m.strip()] if modes_raw else None,
        "excluded_modes": [m.strip().lower() for m in excl_raw.split(",") if m.strip()] if excl_raw else None,
        "num_travellers": num_travellers,
        "max_budget_lkr": max_budget,
        "max_duration_min": max_duration,
        "max_transfers": max_transfers,
        "avoid_high_susceptibility": avoid_high_susc,
        "avoid_known_hazards": avoid_hazards,
        "vehicle_id": vehicle_id,
        "is_return_trip": is_return,
        "show_json": show_json,
    }


def run_pipeline(cfg: Dict[str, Any]) -> Dict[str, Any]:
    print("\n[1/5] Loading Multimodal Transport Graph...")
    graph = get_graph()
    stats = graph.get_statistics()
    print(f"      Loaded {stats.get('total_nodes', len(graph.nodes)):,} nodes and {stats.get('total_edges', 0):,} edges.")

    print("[2/5] Resolving Origin & Destination...")
    s_lat, s_lon, s_lbl = geocoder.resolve(cfg["origin"], allow_network=True)
    e_lat, e_lon, e_lbl = geocoder.resolve(cfg["destination"], allow_network=True)
    if s_lat is None or e_lat is None:
        raise ValueError(f"Could not geocode origin '{cfg['origin']}' or destination '{cfg['destination']}'.")

    origin_node, o_snap_km = find_nearest_routable_node(graph, s_lat, s_lon, direction="outgoing", max_radius_km=35.0)
    dest_node, d_snap_km = find_nearest_routable_node(graph, e_lat, e_lon, direction="incoming", max_radius_km=35.0)
    if origin_node is None or dest_node is None:
        raise ValueError("Origin or destination is outside 35 km graph coverage.")
    print(f"      Origin      : {s_lbl or cfg['origin']} ({s_lat:.4f}, {s_lon:.4f}) -> node '{origin_node}' ({o_snap_km:.2f} km)")
    print(f"      Destination : {e_lbl or cfg['destination']} ({e_lat:.4f}, {e_lon:.4f}) -> node '{dest_node}' ({d_snap_km:.2f} km)")

    allowed: Optional[Set[str]] = set(cfg["allowed_modes"]) if cfg["allowed_modes"] else None
    excluded: Optional[Set[str]] = set(cfg["excluded_modes"]) if cfg["excluded_modes"] else None
    eff_modes = (allowed - excluded) if (allowed and excluded) else allowed

    print("[3/5] Generating Dijkstra (7 objectives) + RAGRO Candidates...")
    candidates_raw: List[Dict[str, Any]] = []
    for obj in ("shortest", "fastest", "cheapest", "slower", "scenic", "safety", "min_transfer"):
        try:
            res = DijkstraRouter(graph, objective=obj, allowed_modes=eff_modes).route(origin_node, dest_node)
            segs = []
            for e in res.edges:
                fn = graph.get_node(e.from_node)
                tn = graph.get_node(e.to_node)
                segs.append({
                    "from_node": e.from_node,
                    "to_node": e.to_node,
                    "from_name": (fn.properties.get("name") if fn else None) or e.from_node,
                    "to_name": (tn.properties.get("name") if tn else None) or e.to_node,
                    "mode": e.mode.value if hasattr(e.mode, "value") else str(e.mode),
                    "distance_km": e.attributes.get("distance_km"),
                    "travel_time_min": e.attributes.get("travel_time_min"),
                    "fare_lkr": e.attributes.get("cost_lkr"),
                    "coords": [[fn.lat, fn.lon], [tn.lat, tn.lon]] if (fn and tn and fn.lat and tn.lat) else [],
                    "is_estimated": e.attributes.get("is_estimated", False),
                })
            candidates_raw.append({
                "route_id": f"dijkstra_{obj}",
                "route_name": f"{obj.replace('_', ' ').title()} Dijkstra Baseline",
                "source_algorithm": "DIJKSTRA",
                "nodes": res.nodes,
                "segments": segs,
            })
        except Exception:
            continue

    try:
        ragro_res = RAGROOptimizer(
            graph,
            config=RAGROConfig(population_size=16, max_generations=12, max_detour_ratio=1.30),
            allowed_modes=eff_modes,
        ).optimize(origin_node, dest_node)
        for idx_c, chrom in enumerate(ragro_res.get("distinct_alternatives", [])):
            segs = [
                {
                    "from_node": s.from_node,
                    "to_node": s.to_node,
                    "from_name": s.from_node,
                    "to_name": s.to_node,
                    "mode": s.mode,
                    "distance_km": s.distance_km,
                    "travel_time_min": s.travel_time_min,
                    "fare_lkr": s.cost_lkr,
                    "coords": [[pt[0], pt[1]] for pt in s.coordinates],
                }
                for s in chrom.segments
            ]
            candidates_raw.append({
                "route_id": f"ragro_alt_{idx_c + 1}",
                "route_name": f"RAGRO Optimized Route #{idx_c + 1}",
                "source_algorithm": "RAGRO",
                "nodes": chrom.nodes,
                "segments": segs,
            })
    except Exception:
        pass
    print(f"      Generated {len(candidates_raw)} candidate routes.")

    print("[4/5] Running BestRouteSelector + Spatial Landslide Shapes + Live Weather/Flood...")
    prefs = RouteSelectionPreferences(
        optimization_preference=cfg["preference"],
        travel_date=date.today(),
        num_travellers=cfg["num_travellers"],
        max_budget_lkr=cfg["max_budget_lkr"],
        max_duration_min=cfg["max_duration_min"],
        max_transfers=cfg["max_transfers"],
        allowed_modes=allowed,
        excluded_modes=excluded,
        safety_preferences=SafetyPreferences(
            prioritize_low_risk=True,
            avoid_high_susceptibility=cfg["avoid_high_susceptibility"],
            avoid_known_hazards=cfg["avoid_known_hazards"],
            prefer_high_risk_coverage=True,
        ),
    )
    sel = best_route_selector.select_best_routes(candidates_raw, prefs)

    rec = sel.get("recommended_route") or (sel["ranked_routes"][0] if sel.get("ranked_routes") else None)
    route_coords: List[tuple] = []
    if rec:
        for seg in rec.get("segments", []):
            for pt in seg.get("coords", []):
                if len(pt) >= 2:
                    route_coords.append((float(pt[0]), float(pt[1])))
    if not route_coords:
        route_coords = [(s_lat, s_lon), (e_lat, e_lon)]

    env_live = environmental_risk_service.assess_route(route_coords, route_id=f"{origin_node}->{dest_node}").to_dict()

    fuel_est = None
    if rec and rec.get("distance_km"):
        fuel_est = fuel_service.estimate_fuel_cost(
            distance_km=float(rec["distance_km"]),
            vehicle_id=cfg["vehicle_id"],
            is_return_trip=cfg["is_return_trip"],
        )

    print("[5/5] Formatting Output...\n")
    print("=" * 75)
    print(f"  STATUS: {sel['status']} | PREFERENCE: {sel['optimization_preference']}")
    print("=" * 75)

    if rec:
        print(f"  RECOMMENDED ROUTE : {rec['route_name']} ({rec['source_algorithm']})")
        print(f"  Distance          : {rec.get('distance_km')} km")
        print(f"  Duration          : {rec.get('travel_time_min')} min")
        print(f"  Transit Cost      : LKR {rec.get('total_cost_lkr')}")
        print(f"  Transfers         : {rec.get('transfers')} | Modes: {rec.get('modes_used')}")
        print(f"  Route Risk (Avg)  : {rec.get('route_risk')} | Max Segment Risk: {rec.get('max_segment_risk')}")
        print(f"  Data Coverage     : {rec.get('data_coverage_pct')}% ({rec.get('risk_confidence')})")
        print(f"  Pareto Optimal    : {rec.get('is_pareto_optimal')}")
    else:
        print("  NO FEASIBLE ROUTE MATCHED YOUR HARD CONSTRAINTS.")

    print("\n--- CURRENT ROUTE WARNING & LIVE RISK ---")
    print(f"  Overall Status         : {env_live['status']} | Rating: {env_live['risk_rating']}")
    print(f"  Current Route Risk     : {env_live['environmental_risk_score']} | Safety Indicator: {env_live['environmental_safety_indicator']}")
    print(f"  Confidence / Freshness : {env_live['confidence_status']} | {env_live['data_freshness_seconds']}s")
    print(f"  Landslide Warning      : {env_live['current_landslide_warning']['warning_level']} - {env_live['current_landslide_warning']['warning_message']}")
    flood = env_live.get("flood_assessment", {})
    print(f"  Flood Warning / Source : {flood.get('highest_warning_level', 'UNKNOWN')} ({flood.get('flood_source', 'UNAVAILABLE')}) | Score: {flood.get('max_flood_risk_score')}")
    print(f"  Official Warnings      : {env_live['official_warning_status']} ({len(env_live['official_warnings'])} active)")
    if env_live.get("official_warnings"):
        for w in env_live["official_warnings"]:
            print(f"    * {w.get('hazard_type', 'WARNING')}: {w.get('warning_level')} - {w.get('headline') or w.get('district')}")

    if fuel_est:
        print("\n--- PRIVATE CAR FUEL COST ESTIMATE ---")
        print(f"  Fuel Cost              : LKR {fuel_est.get('estimated_fuel_cost_lkr')} | Litres: {fuel_est.get('estimated_fuel_litres')}")

    print("\n--- RANKED CANDIDATE SUMMARY ---")
    for idx_r, r in enumerate(sel.get("ranked_routes", []), start=1):
        print(
            f"  #{idx_r} {r['route_id']:<20} | {r.get('distance_km', 0):>6.1f} km | "
            f"{r.get('travel_time_min', 0):>5.1f} min | LKR {r.get('total_cost_lkr', 0):>6.1f} | "
            f"Risk {r.get('route_risk')} (Max {r.get('max_segment_risk')}) | Pareto={r.get('is_pareto_optimal')}"
        )

    output_bundle = {
        "selection": sel,
        "current_route_warning_and_risk": {
            "status": env_live["status"],
            "risk_rating": env_live["risk_rating"],
            "environmental_risk_score": env_live["environmental_risk_score"],
            "environmental_safety_indicator": env_live["environmental_safety_indicator"],
            "confidence_status": env_live["confidence_status"],
            "data_freshness_seconds": env_live["data_freshness_seconds"],
            "current_landslide_warning": env_live["current_landslide_warning"],
            "flood_assessment": env_live["flood_assessment"],
            "official_warning_status": env_live["official_warning_status"],
            "official_warnings": env_live["official_warnings"],
        },
        "fuel_estimate": fuel_est,
    }
    if cfg.get("show_json"):
        print("\n--- FULL JSON OUTPUT ---")
        print(json.dumps(output_bundle, indent=2, default=str))
    return output_bundle


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full Component 2 pipeline in terminal")
    parser.add_argument("--origin", type=str, help="Origin location or 'lat,lon'")
    parser.add_argument("--destination", type=str, help="Destination location or 'lat,lon'")
    parser.add_argument("--preference", type=str, default="best_balanced")
    parser.add_argument("--modes", type=str, default="")
    parser.add_argument("--exclude", type=str, default="")
    parser.add_argument("--travellers", type=int, default=1)
    parser.add_argument("--max-budget", type=float, default=None)
    parser.add_argument("--max-duration", type=float, default=None)
    parser.add_argument("--max-transfers", type=int, default=None)
    parser.add_argument("--avoid-high-susc", action="store_true")
    parser.add_argument("--avoid-hazards", action="store_true")
    parser.add_argument("--vehicle-id", type=int, default=1)
    parser.add_argument("--return-trip", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    cfg = gather_inputs(args)
    run_pipeline(cfg)


if __name__ == "__main__":
    main()
