"""
WANDARAYA Component 2: Risk-Aware Multi-Objective Best Route Selection Model
============================================================================
Scientifically grounded multi-stage route selection engine:
  1. Candidate generation & Jaccard edge-similarity deduplication
  2. Coordinate-based segment-level geographical risk R_i = f(H_i, E_i, W_i, Q_i)
  3. Length-weighted route risk aggregation & coverage/confidence accounting
  4. Hard feasibility filtering (constraints NEVER silently relaxed)
  5. Min-max objective normalization with conservative missing-data uncertainty policy
  6. True Pareto non-dominated filtering (separate from preference weighting)
  7. Profile-specific weighted ranking (6 profiles + normalized custom weights)
  8. Evidence-based recommendation explanation engine (zero LLM score fabrication)
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Optional, Set, Tuple

from app.services.environmental_risk_service import (
    EnvironmentalRiskService,
    environmental_risk_service,
)
from app.services.warning_service import (
    OfficialWarningService,
    STATUS_ACTIVE,
    warning_service,
)
from app.services.graph import Edge, GraphMode, MultimodalGraph
from app.services.dijkstra import DijkstraRouter
from app.services.ragro import RAGROConfig, RAGROOptimizer

logger = logging.getLogger(__name__)


# ============================================================================
# Preference Profiles (each strictly sums to 1.0)
# ============================================================================

OPTIMIZATION_PROFILES: Dict[str, Dict[str, Any]] = {
    "best_balanced": {
        "label": "Best Balanced Route",
        "rationale": "Research default balancing geographical risk (40%), travel time (35%), cost (15%), and distance (10%).",
        "weights": {"risk": 0.40, "time": 0.35, "cost": 0.15, "distance": 0.10, "transfers": 0.00},
    },
    "safest": {
        "label": "Safest Route",
        "rationale": "Risk-dominant weighting (70%) prioritizing lowest geographical hazard exposure and verified data coverage.",
        "weights": {"risk": 0.70, "time": 0.15, "cost": 0.05, "distance": 0.05, "transfers": 0.05},
    },
    "fastest": {
        "label": "Fastest Route",
        "rationale": "Time-dominant weighting (70%) minimizing total estimated journey time while retaining risk & transfer awareness.",
        "weights": {"risk": 0.15, "time": 0.70, "cost": 0.00, "distance": 0.05, "transfers": 0.10},
    },
    "cheapest": {
        "label": "Cheapest Route",
        "rationale": "Cost-dominant weighting (70%) prioritizing lowest passenger fare or fuel expenditure.",
        "weights": {"risk": 0.15, "time": 0.10, "cost": 0.70, "distance": 0.00, "transfers": 0.05},
    },
    "shortest": {
        "label": "Shortest Route",
        "rationale": "Distance-dominant weighting (70%) minimizing physical route kilometers.",
        "weights": {"risk": 0.15, "time": 0.10, "cost": 0.05, "distance": 0.70, "transfers": 0.00},
    },
    "min_transfer": {
        "label": "Minimum Transfer Route",
        "rationale": "Transfer-dominant weighting (65%) minimizing modal switches and connection complexity.",
        "weights": {"risk": 0.15, "time": 0.15, "cost": 0.00, "distance": 0.05, "transfers": 0.65},
    },
}

DEFAULT_MISSING_OBJECTIVE_PENALTY = 0.75
MIN_SAFEST_COVERAGE_PCT = 50.0
HIGH_SUSCEPTIBILITY_THRESHOLD = 75.0
KNOWN_HAZARD_SEGMENT_THRESHOLD = 70.0
DEFAULT_MAX_CONNECTOR_WALK_KM = 5.0
DEFAULT_MAX_CONNECTOR_WALK_MIN = 75.0


@dataclass
class SafetyPreferences:
    prioritize_low_risk: bool = True
    avoid_high_susceptibility: bool = False
    avoid_known_hazards: bool = False
    prefer_high_risk_coverage: bool = True


@dataclass
class RouteSelectionPreferences:
    optimization_preference: str = "best_balanced"
    custom_weights: Optional[Dict[str, float]] = None
    travel_date: Optional[date] = None
    departure_time: Optional[str] = None
    num_travellers: int = 1
    max_budget_lkr: Optional[float] = None
    max_duration_min: Optional[float] = None
    max_walking_km: Optional[float] = None
    max_walking_min: Optional[float] = None
    max_transfers: Optional[int] = None
    max_detour_ratio: float = 1.30
    max_acceptable_risk: Optional[float] = None
    max_acceptable_segment_risk: Optional[float] = None
    allowed_modes: Optional[Set[str]] = None
    excluded_modes: Optional[Set[str]] = None
    safety_preferences: SafetyPreferences = field(default_factory=SafetyPreferences)


def normalize_preference_weights(
    preference: str,
    custom_weights: Optional[Dict[str, float]] = None,
) -> Tuple[Dict[str, float], str, str]:
    """
    Resolves and validates profile weights so all weights are non-negative and sum to 1.0.
    Returns (weights_dict, canonical_profile_name, rationale).
    """
    pref = (preference or "best_balanced").strip().lower()
    aliases = {
        "balanced": "best_balanced",
        "best": "best_balanced",
        "safety": "safest",
        "safe": "safest",
        "fast": "fastest",
        "time": "fastest",
        "cheap": "cheapest",
        "cost": "cheapest",
        "short": "shortest",
        "distance": "shortest",
        "minimum_transfer": "min_transfer",
        "min_transfers": "min_transfer",
        "transfers": "min_transfer",
    }
    pref = aliases.get(pref, pref)

    if pref == "custom":
        if not custom_weights:
            raise ValueError("custom_weights must be provided when optimization_preference='custom'.")
        keys = ("risk", "time", "cost", "distance", "transfers")
        cleaned: Dict[str, float] = {}
        for k in keys:
            val = float(custom_weights.get(k, 0.0) or 0.0)
            if not math.isfinite(val) or val < 0.0:
                raise ValueError(f"Custom weight '{k}' must be non-negative and finite.")
            cleaned[k] = val
        total = sum(cleaned.values())
        if total <= 0.0:
            raise ValueError("Custom weights must contain at least one strictly positive value.")
        normalized = {k: round(v / total, 4) for k, v in cleaned.items()}
        # Adjust rounding residual on largest key so sum == 1.0 exactly
        diff = round(1.0 - sum(normalized.values()), 4)
        if abs(diff) > 0:
            max_k = max(normalized, key=lambda x: normalized[x])
            normalized[max_k] = round(normalized[max_k] + diff, 4)
        return normalized, "custom", "User-defined custom multi-objective weights normalized to sum to 1.0."

    if pref not in OPTIMIZATION_PROFILES:
        raise ValueError(
            f"Unsupported optimization_preference '{preference}'. "
            f"Valid options: {list(OPTIMIZATION_PROFILES.keys()) + ['custom']}."
        )

    prof = OPTIMIZATION_PROFILES[pref]
    return dict(prof["weights"]), pref, prof["rationale"]


def normalize_objectives_minmax(
    candidates: List[Dict[str, Any]],
    missing_policy_penalty: float = DEFAULT_MISSING_OBJECTIVE_PENALTY,
) -> Dict[str, Tuple[Optional[float], Optional[float]]]:
    """
    Applies min-max normalization across feasible candidates for:
      risk, time, cost, distance, transfers.
    - Handles identical min and max (normalized = 0.0).
    - Never assigns 0.0 to missing values; assigns documented conservative uncertainty penalty.
    Populates candidate['normalized_objectives'] and candidate['missing_objectives'] in place.
    """
    metrics = [
        ("risk", "route_risk"),
        ("time", "travel_time_min"),
        ("cost", "total_cost_lkr"),
        ("distance", "distance_km"),
        ("transfers", "transfers"),
    ]
    ranges: Dict[str, Tuple[Optional[float], Optional[float]]] = {}

    for norm_key, field_key in metrics:
        vals = [
            float(c[field_key])
            for c in candidates
            if c.get(field_key) is not None
            and not isinstance(c.get(field_key), bool)
            and math.isfinite(float(c[field_key]))
        ]
        if vals:
            ranges[norm_key] = (min(vals), max(vals))
        else:
            ranges[norm_key] = (None, None)

    for c in candidates:
        norm_map: Dict[str, float] = {}
        missing_objs: List[str] = []
        for norm_key, field_key in metrics:
            raw = c.get(field_key)
            min_v, max_v = ranges[norm_key]
            if raw is None or isinstance(raw, bool) or not math.isfinite(float(raw)) or min_v is None or max_v is None:
                norm_map[norm_key] = round(missing_policy_penalty, 4)
                missing_objs.append(norm_key)
            elif abs(max_v - min_v) < 1e-9:
                norm_map[norm_key] = 0.0
            else:
                norm_val = (float(raw) - min_v) / (max_v - min_v)
                norm_map[norm_key] = round(min(1.0, max(0.0, norm_val)), 4)
        c["normalized_objectives"] = norm_map
        c["missing_objectives"] = missing_objs

    return ranges


def compute_pareto_front_flags(candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Identifies non-dominated candidates across (route_risk, travel_time_min, total_cost_lkr, distance_km, transfers).
    Missing objective values are treated conservatively as +inf for dominance checks so incomplete routes
    cannot falsely dominate complete routes.
    """
    def vec(c: Dict[str, Any]) -> Tuple[float, float, float, float, float]:
        return (
            float(c["route_risk"]) if c.get("route_risk") is not None else float("inf"),
            float(c["travel_time_min"]) if c.get("travel_time_min") is not None else float("inf"),
            float(c["total_cost_lkr"]) if c.get("total_cost_lkr") is not None else float("inf"),
            float(c["distance_km"]) if c.get("distance_km") is not None else float("inf"),
            float(c["transfers"]) if c.get("transfers") is not None else float("inf"),
        )

    vecs = [vec(c) for c in candidates]
    pareto_routes: List[Dict[str, Any]] = []

    for i, c in enumerate(candidates):
        dominated_by: List[str] = []
        vi = vecs[i]
        for j, other in enumerate(candidates):
            if i == j:
                continue
            vj = vecs[j]
            if all(vj[k] <= vi[k] for k in range(5)) and any(vj[k] < vi[k] for k in range(5)):
                dominated_by.append(str(other.get("route_id", f"cand_{j}")))
        c["is_pareto_optimal"] = (len(dominated_by) == 0)
        c["dominated_by"] = dominated_by
        if c["is_pareto_optimal"]:
            pareto_routes.append(c)

    return pareto_routes


def jaccard_edge_similarity(edges_a: List[Dict[str, Any]], edges_b: List[Dict[str, Any]]) -> float:
    """Computes Jaccard similarity of directed (from_node, to_node, mode) segment sets."""
    sa = {(str(s.get("from_node")), str(s.get("to_node")), str(s.get("mode", "")).lower()) for s in edges_a}
    sb = {(str(s.get("from_node")), str(s.get("to_node")), str(s.get("mode", "")).lower()) for s in edges_b}
    union = len(sa.union(sb))
    if union == 0:
        return 1.0
    return len(sa.intersection(sb)) / union


def deduplicate_candidates(
    candidates: List[Dict[str, Any]],
    jaccard_threshold: float = 0.85,
) -> List[Dict[str, Any]]:
    """
    Removes duplicate or near-identical candidate routes based on Jaccard edge similarity
    while keeping meaningfully different routes in modes, geometry, time, cost, or risk.
    Ignores zero-distance virtual walking connectors when non-zero edges exist so a
    collocated 0.0 km stop hop cannot bypass deduplication.
    """
    def _effective_edges(segs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        non_zero = [
            s for s in segs
            if not (
                str(s.get("mode", "")).lower() in ("walking", "transfer")
                and float(s.get("distance_km") or 0.0) == 0.0
            )
        ]
        return non_zero if non_zero else segs

    kept: List[Dict[str, Any]] = []
    for cand in candidates:
        c_segs = _effective_edges(cand.get("segments") or [])
        c_modes = set(cand.get("modes") or [])
        is_dup = False
        for existing in kept:
            e_segs = _effective_edges(existing.get("segments") or [])
            e_modes = set(existing.get("modes") or [])
            sim = jaccard_edge_similarity(c_segs, e_segs)
            if sim >= jaccard_threshold and c_modes == e_modes:
                # Preserve if metrics diverge meaningfully (>5% difference in distance/time/cost or >=2.0 risk)
                d_diff = abs((cand.get("distance_km") or 0) - (existing.get("distance_km") or 0)) / max(1.0, existing.get("distance_km") or 1.0)
                t_diff = abs((cand.get("travel_time_min") or 0) - (existing.get("travel_time_min") or 0)) / max(1.0, existing.get("travel_time_min") or 1.0)
                c_val = cand.get("total_cost_lkr")
                e_val = existing.get("total_cost_lkr")
                if (c_val is None) != (e_val is None):
                    c_diff = 1.0
                elif c_val is not None and e_val is not None and max(float(c_val), float(e_val)) > 0.0:
                    c_diff = abs(float(c_val) - float(e_val)) / max(1.0, float(e_val))
                else:
                    c_diff = 0.0
                r_diff = abs((cand.get("route_risk") or 0) - (existing.get("route_risk") or 0))
                if d_diff < 0.05 and t_diff < 0.05 and c_diff < 0.05 and r_diff < 2.0:
                    is_dup = True
                    # Merge candidate source label for transparency
                    existing.setdefault("merged_aliases", []).append(cand.get("route_id"))
                    break
        if not is_dup:
            kept.append(cand)
    return kept


class BestRouteSelector:
    """
    Coordinates end-to-end candidate evaluation, geographical risk assessment,
    feasibility filtering, min-max normalization, Pareto filtering, preference ranking,
    and dynamic evidence-based explanations.
    """

    def __init__(
        self,
        env_service: Optional[EnvironmentalRiskService] = None,
        warning_svc: Optional[OfficialWarningService] = None,
    ) -> None:
        self.env_service = env_service or environmental_risk_service
        self.warning_service = warning_svc or getattr(self.env_service, "warning_service", None) or warning_service

    def evaluate_candidate_route(
        self,
        route_id: str,
        route_name: str,
        source_algorithm: str,
        segments_raw: List[Dict[str, Any]],
        nodes: List[str],
        prefs: RouteSelectionPreferences,
        weather_by_point: Optional[Dict[Tuple[float, float], Dict[str, Any]]] = None,
        flood_by_point: Optional[Dict[Tuple[float, float], Dict[str, Any]]] = None,
        is_connected: bool = True,
        has_prohibited_segment: bool = False,
        prohibited_reasons: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Divides candidate route into geographical segments, computes R_i = f(H_i, E_i, W_i, Q_i),
        performs length-weighted RouteRisk aggregation, and builds full candidate metrics.
        """
        evaluated_segments: List[Dict[str, Any]] = []
        total_dist = 0.0
        total_time = 0.0
        total_cost: Optional[float] = 0.0
        missing_cost = False
        missing_time = False
        walk_km = 0.0
        walk_min = 0.0
        elapsed_min = 0.0
        modes_used: List[str] = []
        stops: List[str] = []
        all_coords: List[List[float]] = []

        from datetime import datetime as _dt_cls, timedelta as _td_cls, timezone as _tz_cls
        _sl_tz = _tz_cls(_td_cls(hours=5, minutes=30))
        _base_dep_utc: Optional[_dt_cls] = (
            _dt_cls(prefs.travel_date.year, prefs.travel_date.month, prefs.travel_date.day, 8, 0, tzinfo=_sl_tz).astimezone(_tz_cls.utc)
            if prefs.travel_date is not None
            else None
        )

        # Pre-fetch temporally valid official Met Dept weather warnings ONCE per candidate route
        # instead of repeating network/cache calls per segment (preserves exact per-segment district matching).
        valid_route_wx_warns: List[Any] = []
        try:
            from datetime import datetime as _dt, timedelta as _td, timezone as _tz
            _cand_all_coords: List[Tuple[float, float]] = []
            _cand_all_stops: List[str] = []
            for _s in segments_raw:
                for _pt in (_s.get("coords") or _s.get("coordinates") or []):
                    if isinstance(_pt, (list, tuple)) and len(_pt) >= 2:
                        _cand_all_coords.append((float(_pt[0]), float(_pt[1])))
                for _nm in (_s.get("from_name"), _s.get("to_name")):
                    if _nm:
                        _cand_all_stops.append(str(_nm))
            wx_route_warn = self.warning_service.check_official_weather_warnings(
                _cand_all_coords,
                destination_name=_cand_all_stops[-1] if _cand_all_stops else None,
                stop_names=_cand_all_stops or None,
            )
            if wx_route_warn.warning_status == STATUS_ACTIVE and wx_route_warn.active_warnings:
                _sl_tz_r = _tz(_td(hours=5, minutes=30))
                _now_utc_r = _dt.now(_tz.utc)
                for _w_item in wx_route_warn.active_warnings:
                    if not getattr(_w_item, "is_active", True):
                        continue
                    _eff_str = getattr(_w_item, "effective_from_utc", None)
                    if _eff_str and prefs.travel_date:
                        try:
                            _eff_dt = _dt.fromisoformat(str(_eff_str).replace("Z", "+00:00"))
                            if prefs.travel_date < _eff_dt.astimezone(_sl_tz_r).date():
                                continue
                        except Exception:
                            pass
                    _exp_str = getattr(_w_item, "expires_at_utc", None)
                    if _exp_str:
                        try:
                            _exp_dt = _dt.fromisoformat(str(_exp_str).replace("Z", "+00:00"))
                            if _exp_dt < _now_utc_r:
                                continue
                            if prefs.travel_date and prefs.travel_date > _exp_dt.astimezone(_sl_tz_r).date():
                                continue
                        except Exception:
                            pass
                    valid_route_wx_warns.append(_w_item)
        except Exception:
            valid_route_wx_warns = []

        for idx, seg in enumerate(segments_raw):
            mode_str = str(seg.get("mode", "road")).lower()
            dist_km = seg.get("distance_km")
            t_min = seg.get("travel_time_min")
            cost_val = seg.get("fare_lkr") if "fare_lkr" in seg else seg.get("cost_lkr")

            if dist_km is None or not isinstance(dist_km, (int, float)) or not math.isfinite(float(dist_km)) or float(dist_km) < 0:
                valid_dist = 0.0
                seg_valid = False
            else:
                valid_dist = float(dist_km)
                seg_valid = True
            total_dist += valid_dist

            if t_min is None or not isinstance(t_min, (int, float)) or not math.isfinite(float(t_min)) or float(t_min) < 0:
                missing_time = True
                valid_time = None
            else:
                valid_time = float(t_min)
                total_time += valid_time

            if cost_val is None or isinstance(cost_val, bool) or not math.isfinite(float(cost_val)):
                missing_cost = True
                valid_cost = None
            else:
                valid_cost = float(cost_val)
                if total_cost is not None:
                    total_cost += valid_cost

            if mode_str in ("walking", "transfer"):
                walk_km += valid_dist
                if valid_time is not None:
                    walk_min += valid_time
            else:
                if mode_str not in modes_used:
                    modes_used.append(mode_str)

            from_name = str(seg.get("from_name") or seg.get("from_node") or f"Node_{idx}")
            to_name = str(seg.get("to_name") or seg.get("to_node") or f"Node_{idx + 1}")
            if not stops:
                stops.append(from_name)
            if to_name != stops[-1]:
                stops.append(to_name)

            raw_coords = seg.get("coords") or seg.get("coordinates") or []
            seg_coords: List[Tuple[float, float]] = []
            for pt in raw_coords:
                if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                    lat, lon = float(pt[0]), float(pt[1])
                    seg_coords.append((lat, lon))
                    if not all_coords or all_coords[-1] != [lat, lon]:
                        all_coords.append([lat, lon])
            if not seg_coords:
                fc = seg.get("from_coord")
                tc = seg.get("to_coord")
                if isinstance(fc, (list, tuple)) and len(fc) >= 2:
                    seg_coords.append((float(fc[0]), float(fc[1])))
                if isinstance(tc, (list, tuple)) and len(tc) >= 2:
                    seg_coords.append((float(tc[0]), float(tc[1])))

            # Resolve pre-cached weather and flood snapshots via nearest corridor point
            w_snap = None
            f_snap = None
            if seg_coords:
                mid = seg_coords[len(seg_coords) // 2]
                if weather_by_point:
                    wk_exact = weather_by_point.get((round(mid[0], 2), round(mid[1], 2)))
                    if wk_exact is not None:
                        w_snap = wk_exact
                    else:
                        best_wk = min(weather_by_point.keys(), key=lambda k: (k[0] - mid[0]) ** 2 + (k[1] - mid[1]) ** 2)
                        w_snap = weather_by_point[best_wk]
                if flood_by_point:
                    fk_exact = flood_by_point.get((round(mid[0], 1), round(mid[1], 1)))
                    if fk_exact is not None:
                        f_snap = fk_exact
                    else:
                        best_fk = min(flood_by_point.keys(), key=lambda k: (k[0] - mid[0]) ** 2 + (k[1] - mid[1]) ** 2)
                        f_snap = flood_by_point[best_fk]

            seg_mid_elapsed = elapsed_min + (0.5 * valid_time if valid_time is not None else 0.0)
            seg_arrival_utc = (_base_dep_utc + _td_cls(minutes=seg_mid_elapsed)) if _base_dep_utc is not None else None
            if valid_time is not None:
                elapsed_min += valid_time

            try:
                seg_risk_info = self.env_service.evaluate_segment_risk(
                    segment_coordinates=seg_coords,
                    mode=mode_str,
                    distance_km=valid_dist,
                    travel_date=prefs.travel_date,
                    weather_snapshot=w_snap,
                    flood_snapshot=f_snap,
                    arrival_time_utc=seg_arrival_utc,
                )
            except TypeError:
                seg_risk_info = self.env_service.evaluate_segment_risk(
                    segment_coordinates=seg_coords,
                    mode=mode_str,
                    distance_km=valid_dist,
                    travel_date=prefs.travel_date,
                    weather_snapshot=w_snap,
                    flood_snapshot=f_snap,
                )

            # Incorporate active, temporally valid official Met Dept weather warnings into segment weather & overall risk
            # Calibration: Level 1 Yellow/Watch = 35.0, Level 2 Amber/Alert = 55.0, Level 3 Red/Evacuation = 80.0
            measured_wx = float(seg_risk_info.get("w_weather_trigger") or 0.0)
            eff_wx = measured_wx
            wx_warn_active = False
            wx_warn_sev: Optional[str] = None
            if valid_route_wx_warns:
                try:
                    from app.services.warning_service import _normalize_district_name
                    seg_dists = set(
                        self.warning_service.match_corridor_to_districts(
                            seg_coords,
                            destination_name=to_name,
                            stop_names=[from_name, to_name],
                        )
                    )
                    seg_valid_warns = []
                    for w_item in valid_route_wx_warns:
                        norm_dists = [
                            _normalize_district_name(str(d))
                            for d in (getattr(w_item, "affected_districts", None) or [])
                        ]
                        if "all_island" in norm_dists or any(nd in seg_dists for nd in norm_dists):
                            seg_valid_warns.append(w_item)
                    if seg_valid_warns:
                        wx_warn_active = True
                        wx_warn_sev = str(seg_valid_warns[0].severity_level or "ACTIVE")
                        sev_up = wx_warn_sev.upper()
                        floor_wx = 80.0 if ("RED" in sev_up or "LEVEL_3" in sev_up) else (55.0 if ("AMBER" in sev_up or "LEVEL_2" in sev_up) else 35.0)
                        if floor_wx > eff_wx:
                            eff_wx = floor_wx
                            seg_risk_info["w_weather_trigger"] = round(eff_wx, 2)
                            if seg_risk_info.get("segment_risk") is not None:
                                base_sr = float(seg_risk_info["segment_risk"])
                                boosted_sr = round(min(100.0, max(base_sr, base_sr + 0.25 * (eff_wx - measured_wx))), 2)
                                seg_risk_info["segment_risk"] = boosted_sr
                                seg_risk_info["safety_score"] = round(max(0.0, 100.0 - boosted_sr), 2)
                except Exception:
                    pass

            # Data quality classification per segment (initial default; refined for rail/bus after timetable check)
            is_est = bool(seg.get("is_estimated", False))
            if mode_str in ("rail", "bus") and not is_est:
                travel_time_source = "ESTIMATED_HEADWAY"
            elif mode_str in ("car", "road") and seg.get("route_api_source") in ("route_api", "osrm"):
                travel_time_source = "VERIFIED_ROAD_API"
            else:
                travel_time_source = "ESTIMATED"

            evaluated_segments.append({
                "segment_id": seg.get("segment_id", f"{seg.get('from_node', idx)}->{seg.get('to_node', idx+1)}"),
                "from_node": seg.get("from_node", f"n_{idx}"),
                "to_node": seg.get("to_node", f"n_{idx+1}"),
                "from_name": from_name,
                "to_name": to_name,
                "mode": mode_str,
                "label": seg.get("label", ""),
                "distance_km": round(valid_dist, 2),
                "travel_time_min": round(valid_time, 1) if valid_time is not None else None,
                "cost_lkr": round(valid_cost, 2) if valid_cost is not None else None,
                "fare_lkr": round(valid_cost, 2) if valid_cost is not None else None,
                "fare_status": seg.get("fare_status"),
                "fare_source": seg.get("fare_source"),
                "fare_effective_date": seg.get("fare_effective_date"),
                "is_estimated_fallback": seg.get("is_estimated_fallback"),
                "is_confirmed_price": seg.get("is_confirmed_price"),
                "coords": [[p[0], p[1]] for p in seg_coords],
                "is_valid_segment": seg_valid,
                "travel_time_data_quality": travel_time_source,
                "risk_data_quality": seg_risk_info["data_status"],
                "h_susceptibility": seg_risk_info["h_susceptibility"],
                "e_historical_evidence": seg_risk_info["e_historical_evidence"],
                "landslide_risk": round(
                    min(100.0, 0.62 * float(seg_risk_info["h_susceptibility"]) + 0.38 * float(seg_risk_info["e_historical_evidence"])),
                    1,
                ),
                "w_weather_trigger": seg_risk_info["w_weather_trigger"],
                "weather_risk_score": round(eff_wx, 2),
                "measured_weather_score": round(measured_wx, 2),
                "official_weather_warning_active": wx_warn_active,
                "official_weather_severity": wx_warn_sev,
                "f_flood_risk": seg_risk_info.get("f_flood_risk") if (seg_risk_info.get("flood_warning_level", "UNKNOWN") != "UNKNOWN" and seg_risk_info.get("f_flood_risk") is not None) else None,
                "flood_warning_level": seg_risk_info.get("flood_warning_level", "UNKNOWN"),
                "river_discharge_m3s": seg_risk_info.get("river_discharge_m3s"),
                "flood_source": seg_risk_info.get("flood_source", "UNAVAILABLE"),
                "flood_available": bool(seg_risk_info.get("flood_available", seg_risk_info.get("flood_warning_level", "UNKNOWN") != "UNKNOWN" and seg_risk_info.get("f_flood_risk") is not None)),
                "flood_telemetry_state": seg_risk_info.get("flood_telemetry_state") or (
                    "ASSESSED_ZERO_RISK"
                    if (seg_risk_info.get("flood_warning_level", "UNKNOWN") == "NONE" and seg_risk_info.get("f_flood_risk") == 0.0)
                    else ("ASSESSED" if (seg_risk_info.get("flood_warning_level", "UNKNOWN") != "UNKNOWN" and seg_risk_info.get("f_flood_risk") is not None) else "SOURCE_UNAVAILABLE")
                ),
                "flood_error": seg_risk_info.get("flood_error"),
                "google_flood_hub_status": seg_risk_info.get("google_flood_hub_status", "UNCONFIGURED"),
                "q_coverage_pct": seg_risk_info["q_coverage_pct"],
                "q_missing_pct": seg_risk_info["q_missing_pct"],
                "q_confidence": seg_risk_info["q_confidence"],
                "regional_regime": seg_risk_info["regional_regime"],
                "segment_risk": seg_risk_info["segment_risk"],
                "safety_score": seg_risk_info["safety_score"],
                "lhzm_covered": seg_risk_info["lhzm_covered"],
                "weather_available": seg_risk_info["weather_available"],
                "weather_provider": seg_risk_info.get("weather_provider", "UNAVAILABLE"),
                "weather_timestamp_utc": seg_risk_info.get("weather_timestamp_utc"),
                "weather_visibility_m": seg_risk_info.get("weather_visibility_m"),
                "weather_forecast_horizon_days": seg_risk_info.get("weather_forecast_horizon_days"),
                "evidence": seg_risk_info.get("evidence", {}),
            })

        # Length-weighted RouteRisk aggregation
        agg = self.env_service.aggregate_route_risk_by_length(evaluated_segments)

        # Transfers count: count actual vehicle/service changes (mode switches, transfer bridges,
        # walking connectors between distinct transit hubs, bus route changes, and rail line interchanges).
        transfers = 0
        prev_mode: Optional[str] = None
        prev_service = ""
        saw_transfer_bridge = False
        for s in evaluated_segments:
            m = s["mode"]
            if m in ("walking", "transfer"):
                if prev_mode is not None and (
                    m == "transfer"
                    or float(s.get("distance_km") or 0.0) > 0.05
                    or str(s.get("from_node") or "") != str(s.get("to_node") or "")
                ):
                    saw_transfer_bridge = True
                continue
            svc = str(s.get("label") or "").split(" (via ")[0].strip()
            svc_upper = svc.upper()
            is_generic_bus = m == "bus" and (not svc_upper or svc_upper in ("BUS", "BUS ROUTE", "INTERCITY BUS"))
            prev_is_generic_bus = prev_mode == "bus" and (not prev_service or prev_service.upper() in ("BUS", "BUS ROUTE", "INTERCITY BUS"))
            if prev_mode is not None:
                if (
                    m != prev_mode
                    or saw_transfer_bridge
                    or (m == "bus" and (is_generic_bus or prev_is_generic_bus or svc != prev_service))
                    or (m == "rail" and svc and prev_service and svc != prev_service)
                ):
                    transfers += 1
            prev_mode = m
            prev_service = svc
            saw_transfer_bridge = False

        # Geographical continuity check between consecutive segments
        from app.services.spatial import haversine_km as _hav_km
        continuity_gaps: List[Dict[str, Any]] = []
        max_gap_km = 0.0
        for idx_c in range(len(evaluated_segments) - 1):
            s_a = evaluated_segments[idx_c]
            s_b = evaluated_segments[idx_c + 1]
            c_a = s_a.get("coords") or []
            c_b = s_b.get("coords") or []
            if c_a and c_b:
                gap_km = _hav_km(float(c_a[-1][0]), float(c_a[-1][1]), float(c_b[0][0]), float(c_b[0][1]))
                if gap_km > max_gap_km:
                    max_gap_km = gap_km
                if gap_km > 1.5 and str(s_a.get("to_node") or "") != str(s_b.get("from_node") or ""):
                    continuity_gaps.append({
                        "at_step": idx_c + 1,
                        "from_name": s_a.get("to_name"),
                        "to_name": s_b.get("from_name"),
                        "gap_km": round(gap_km, 2),
                    })
        geographical_continuity = {
            "is_continuous": len(continuity_gaps) == 0,
            "max_gap_km": round(max_gap_km, 2),
            "gaps": continuity_gaps,
        }

        # Group cost scaling for multi-traveller public transit tickets (private vehicle cost not multiplied)
        travellers = max(1, int(prefs.num_travellers or 1))
        if missing_cost or total_cost is None:
            effective_cost_lkr = None
        else:
            public_cost = sum(
                (s["cost_lkr"] or 0.0) for s in evaluated_segments if s["mode"] in ("bus", "rail")
            )
            private_cost = sum(
                (s["cost_lkr"] or 0.0) for s in evaluated_segments if s["mode"] not in ("bus", "rail")
            )
            effective_cost_lkr = round(public_cost * travellers + private_cost, 2)

        effective_time = round(total_time, 1) if not missing_time else None

        # Aggregate data quality tags
        time_tags = sorted({s["travel_time_data_quality"] for s in evaluated_segments})
        risk_tags = sorted({s["risk_data_quality"] for s in evaluated_segments})
        flood_scores = [
            float(s["f_flood_risk"])
            for s in evaluated_segments
            if s.get("f_flood_risk") is not None and str(s.get("flood_warning_level") or "UNKNOWN") != "UNKNOWN"
        ]
        flood_rank = {"UNKNOWN": -1, "NONE": 0, "FLOOD_WATCH": 1, "FLOOD_WARNING": 2, "SEVERE_FLOOD_WARNING": 3}
        highest_flood_lvl = max(
            (str(s.get("flood_warning_level") or "UNKNOWN") for s in evaluated_segments),
            key=lambda lv: flood_rank.get(lv, -1),
            default="UNKNOWN",
        )
        _NON_VERIFIED_FLOOD_SRCS = {None, "", "UNAVAILABLE", "TIMEOUT", "FAILED", "ERROR", "Not reached"}
        flood_srcs = sorted({
            str(s.get("flood_source"))
            for s in evaluated_segments
            if s.get("flood_source") not in _NON_VERIFIED_FLOOD_SRCS
            and str(s.get("flood_warning_level") or "UNKNOWN") != "UNKNOWN"
            and s.get("f_flood_risk") is not None
        })

        # Route-scoped Risk & Safety Profile (strictly THIS route's traversed places & segments + official bulletins)
        route_risk_profile = self._build_route_risk_profile(
            evaluated_segments=evaluated_segments,
            agg=agg,
            highest_flood_lvl=highest_flood_lvl,
            flood_srcs=flood_srcs,
            stops=stops,
            coordinates=all_coords,
            warning_svc=self.warning_service,
            travel_date=prefs.travel_date,
        )

        # Chronological timetable compatibility validation across consecutive transit legs
        timetable_info: Dict[str, Any] = {
            "is_timetable_exact": False,
            "waiting_time_source": "ESTIMATED_HEADWAY_10MIN" if any(m in ("bus", "rail") for m in modes_used) else "NONE",
            "timetable_compatibility_status": "NOT_APPLICABLE" if not any(m in ("bus", "rail") for m in modes_used) else "ESTIMATED_HEADWAY",
            "chronological_feasible": None,
            "legs_checked": [],
            "total_waiting_min": 0.0,
        }
        if any(m in ("bus", "rail") for m in modes_used):
            try:
                from app.services.train_timetable_service import train_timetable_service
                from app.services.metro_bus_service import metro_bus_service
                base_hhmm = prefs.departure_time or "06:00"
                bh, bm = [int(x) for x in base_hhmm.split(":")[:2]]
                cur_clock_min = bh * 60 + bm
                legs_checked: List[Dict[str, Any]] = []
                tot_wait = 0.0
                exact_cnt = 0
                chrono_ok = True
                for s_tt in evaluated_segments:
                    m_tt = s_tt.get("mode")
                    dur_tt = float(s_tt.get("travel_time_min") or 0.0)
                    if m_tt in ("walking", "transfer"):
                        cur_clock_min += dur_tt
                        continue
                    if m_tt not in ("rail", "bus"):
                        cur_clock_min += dur_tt
                        continue
                    hh = (int(cur_clock_min) // 60) % 24
                    mm = int(cur_clock_min) % 60
                    req_hhmm = f"{hh:02d}:{mm:02d}"
                    orig_tt = str(s_tt.get("from_name") or "")
                    dest_tt = str(s_tt.get("to_name") or "")
                    match_tt = (
                        train_timetable_service.compute_waiting_minutes(orig_tt, dest_tt, req_hhmm)
                        if m_tt == "rail"
                        else metro_bus_service.compute_waiting_minutes(orig_tt, dest_tt, req_hhmm)
                    )
                    if match_tt:
                        wait_m = float(match_tt.get("waiting_minutes") or 0.0)
                        if wait_m < 0:
                            chrono_ok = False
                        tot_wait += max(0.0, wait_m)
                        exact_cnt += 1
                        cur_clock_min += max(0.0, wait_m) + dur_tt
                        s_tt["travel_time_data_quality"] = "SCHEDULED_TIMETABLE"
                        legs_checked.append({
                            "mode": m_tt,
                            "from": orig_tt,
                            "to": dest_tt,
                            "requested_hhmm": req_hhmm,
                            "waiting_min": round(wait_m, 1),
                            "status": "SCHEDULED_TIMETABLE",
                        })
                    else:
                        cur_clock_min += dur_tt
                        s_tt["travel_time_data_quality"] = "ESTIMATED_HEADWAY"
                        legs_checked.append({
                            "mode": m_tt,
                            "from": orig_tt,
                            "to": dest_tt,
                            "requested_hhmm": req_hhmm,
                            "waiting_min": None,
                            "status": "ESTIMATED_HEADWAY",
                        })
                if legs_checked:
                    timetable_info = {
                        "is_timetable_exact": exact_cnt == len(legs_checked),
                        "waiting_time_source": (
                            "POSTGRES_TIMETABLE"
                            if exact_cnt == len(legs_checked)
                            else ("MIXED_TIMETABLE_AND_HEADWAY" if exact_cnt > 0 else "ESTIMATED_HEADWAY_10MIN")
                        ),
                        "timetable_compatibility_status": (
                            "CHRONOLOGICALLY_VERIFIED"
                            if (exact_cnt == len(legs_checked) and chrono_ok)
                            else ("PARTIAL_SCHEDULE_ESTIMATED_TRANSFER" if exact_cnt > 0 else "ESTIMATED_HEADWAY")
                        ),
                        "chronological_feasible": chrono_ok if exact_cnt > 0 else None,
                        "requested_time": base_hhmm,
                        "legs_checked": legs_checked,
                        "total_waiting_min": round(tot_wait, 1),
                    }
            except Exception:
                pass

        return {
            "route_id": route_id,
            "route_name": route_name,
            "source_algorithm": source_algorithm,
            "nodes": list(nodes),
            "segments": evaluated_segments,
            "modes": modes_used or ["walking"],
            "stops": stops,
            "coordinates": all_coords,
            "distance_km": round(total_dist, 2),
            "travel_time_min": effective_time,
            "travel_time_formatted": (
                f"{int(round(effective_time)) // 60}h {int(round(effective_time)) % 60:02d}m"
                if effective_time is not None else "Unavailable"
            ),
            "total_cost_lkr": effective_cost_lkr,
            "per_person_cost_lkr": round(total_cost, 2) if (not missing_cost and total_cost is not None) else None,
            "walking_distance_km": round(walk_km, 2),
            "walking_time_min": round(walk_min, 1),
            "transfers": transfers,
            "geographical_continuity": geographical_continuity,
            "route_risk": agg["route_risk_score"],
            "safety_score": agg["safety_score"],
            "peak_aware_risk_score": agg.get("peak_aware_risk_score"),
            "peak_aware_safety_score": agg.get("peak_aware_safety_score"),
            "max_segment_risk": agg["max_segment_risk"],
            "safety_warning": (
                f"HIGH_RISK_TRADE_OFF_WARNING: Route carries elevated environmental risk "
                f"(route={agg['route_risk_score']:.1f}/100, peak_segment={agg['max_segment_risk']:.1f}/100)."
                if ((agg.get("route_risk_score") or 0.0) >= 45.0 or (agg.get("max_segment_risk") or 0.0) >= 60.0)
                else None
            ),
            "walking_warning": (
                f"EXCESSIVE_CONNECTOR_WALKING_WARNING: Includes "
                f"{max(walk_km, total_dist if (modes_used or ['walking']) == ['walking'] else 0.0):.2f} km "
                f"({max(walk_min, (effective_time or 0.0) if (modes_used or ['walking']) == ['walking'] else 0.0):.0f} min) walking "
                f"(exceeds {DEFAULT_MAX_CONNECTOR_WALK_KM:.1f} km / {DEFAULT_MAX_CONNECTOR_WALK_MIN:.0f} min limit; "
                f"no closer transit stop in dataset — local tuk-tuk/feeder transport recommended)."
                if (
                    max(walk_km, total_dist if (modes_used or ["walking"]) == ["walking"] else 0.0) > DEFAULT_MAX_CONNECTOR_WALK_KM
                    or max(walk_min, (effective_time or 0.0) if (modes_used or ["walking"]) == ["walking"] else 0.0) > DEFAULT_MAX_CONNECTOR_WALK_MIN
                )
                else None
            ),
            "public_transport_coverage_disclosure": (
                "INCOMPLETE_PUBLIC_TRANSPORT_COVERAGE: Rural/feeder transit stops or verified timetables are incomplete "
                "for parts of this corridor; local feeder transport (tuk-tuk/regional bus) may be required."
                if (
                    max(walk_km, total_dist if (modes_used or ["walking"]) == ["walking"] else 0.0) > DEFAULT_MAX_CONNECTOR_WALK_KM
                    or max(walk_min, (effective_time or 0.0) if (modes_used or ["walking"]) == ["walking"] else 0.0) > DEFAULT_MAX_CONNECTOR_WALK_MIN
                )
                else None
            ),
            "highest_risk_segment": agg["highest_risk_segment"],
            "elevated_hazard_length_km": agg["elevated_hazard_length_km"],
            "elevated_hazard_length_pct": agg["elevated_hazard_length_pct"],
            "data_coverage_pct": agg["data_coverage_pct"],
            "missing_data_pct": agg["missing_data_pct"],
            "risk_confidence": agg["risk_confidence"],
            "regional_regimes": agg["regional_regimes"],
            "max_flood_risk": (route_risk_profile.get("flood") or {}).get("peak_segment_score"),
            "flood_data_available": bool((route_risk_profile.get("flood") or {}).get("flood_data_available", False)),
            "flood_coverage_pct": (route_risk_profile.get("flood") or {}).get("flood_coverage_pct", 0.0),
            "flood_telemetry_state": (route_risk_profile.get("flood") or {}).get("telemetry_state", "SOURCE_UNAVAILABLE"),
            "flood_warning_level": highest_flood_lvl if bool((route_risk_profile.get("flood") or {}).get("flood_data_available", False)) else "UNKNOWN",
            "flood_sources": flood_srcs if bool((route_risk_profile.get("flood") or {}).get("flood_data_available", False)) else [],
            "timetable_info": timetable_info,
            "route_risk_profile": route_risk_profile,
            "is_connected": is_connected and len(evaluated_segments) > 0,
            "all_segments_valid": all(s["is_valid_segment"] for s in evaluated_segments) and len(evaluated_segments) > 0,
            "has_prohibited_segment": has_prohibited_segment,
            "prohibited_reasons": prohibited_reasons or [],
            "missing_time": missing_time,
            "missing_cost": missing_cost,
            "data_quality": {
                "travel_time_status": (
                    (lambda _t: (
                        _t[0] if len(_t) == 1
                        else (
                            "MIXED_SCHEDULED_AND_ESTIMATED"
                            if "SCHEDULED_TIMETABLE" in _t
                            else ("ESTIMATED_WITH_HEADWAY" if "ESTIMATED_HEADWAY" in _t else "ESTIMATED")
                        )
                    ))(sorted({s["travel_time_data_quality"] for s in evaluated_segments}))
                ),
                "cost_status": (
                    "UNAVAILABLE"
                    if missing_cost
                    else (
                        "ESTIMATED_FALLBACK"
                        if (
                            any(
                                s.get("fare_status") == "ESTIMATED_FALLBACK" or bool(s.get("is_estimated_fallback"))
                                for s in evaluated_segments
                                if s["mode"] == "bus"
                            )
                            and not any(
                                (s["mode"] == "rail")
                                or (s["mode"] == "bus" and s.get("fare_status") == "VERIFIED_OFFICIAL_TABLE")
                                for s in evaluated_segments
                            )
                            and not any(m in ("car", "bike") for m in modes_used)
                        )
                        else (
                            "MIXED_SCHEDULED_AND_ESTIMATED"
                            if (
                                any(
                                    s.get("fare_status") == "ESTIMATED_FALLBACK" or bool(s.get("is_estimated_fallback"))
                                    for s in evaluated_segments
                                    if s["mode"] == "bus"
                                )
                                or (any(m in ("bus", "rail") for m in modes_used) and any(m in ("car", "bike") for m in modes_used))
                            )
                            else (
                                "VERIFIED_OFFICIAL_TABLE"
                                if (
                                    any(m == "bus" for m in modes_used)
                                    and not any(m == "rail" for m in modes_used)
                                    and all(
                                        s.get("fare_status") == "VERIFIED_OFFICIAL_TABLE"
                                        for s in evaluated_segments
                                        if s["mode"] == "bus"
                                    )
                                )
                                else ("SCHEDULED_TARIFF" if any(m in ("bus", "rail") for m in modes_used) else "ESTIMATED")
                            )
                        )
                    )
                ),
                "risk_status": risk_tags[0] if len(risk_tags) == 1 else ("STALE" if "STALE" in risk_tags else "LIVE"),
                "live_gps_available": False,
                "live_traffic_available": False,
            },
        }

    @staticmethod
    def _build_route_risk_profile(
        evaluated_segments: List[Dict[str, Any]],
        agg: Dict[str, Any],
        highest_flood_lvl: str,
        flood_srcs: List[str],
        stops: List[str],
        coordinates: Optional[List[Tuple[float, float]]] = None,
        warning_svc: Optional[OfficialWarningService] = None,
        travel_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """
        Builds a strictly corridor-scoped risk summary for ONLY the current route
        and its exact traversed places/segments:
        - Landslide risk (present vs none, score 0-100, affected places)
        - Flood risk (present vs none, score 0-100, warning level, discharge, affected places)
        - Weather risk (present vs none, score 0-100, affected places)
        - Total risk (0-100) & Safety score (0-100%)
        - Ordered per-place/segment breakdown along this route only.
        """
        total_len = sum(max(0.05, float(s.get("distance_km") or 0.0)) for s in evaluated_segments) or 1.0
        ls_weighted = round(
            sum(max(0.05, float(s.get("distance_km") or 0.0)) * float(s.get("landslide_risk") or 0.0) for s in evaluated_segments) / total_len,
            1,
        )
        # D4: Distance-weighted coverage excluding 0.0 km collocated connectors from the denominator
        non_zero_segs = [s for s in evaluated_segments if float(s.get("distance_km") or 0.0) > 0.0]
        if non_zero_segs:
            nz_total_len = sum(float(s["distance_km"]) for s in non_zero_segs)
            fl_avail_segs = [
                s for s in non_zero_segs
                if s.get("f_flood_risk") is not None and str(s.get("flood_warning_level") or "UNKNOWN") != "UNKNOWN"
            ]
            fl_avail_len = sum(float(s["distance_km"]) for s in fl_avail_segs)
            fl_cov = round(100.0 * fl_avail_len / nz_total_len, 1)
            fl_data_available = fl_avail_len > 0.0

            wx_avail_segs = [
                s for s in non_zero_segs
                if s.get("weather_available") or s.get("official_weather_warning_active")
            ]
            wx_avail_len = sum(float(s["distance_km"]) for s in wx_avail_segs)
            wx_cov_pct = round(100.0 * wx_avail_len / nz_total_len, 1)
            wx_forecast_available = wx_avail_len > 0.0

            ls_lhzm_len = sum(float(s["distance_km"]) for s in non_zero_segs if bool(s.get("lhzm_covered")))
            ls_lhzm_cov_pct = round(100.0 * ls_lhzm_len / nz_total_len, 1)
        else:
            fl_avail_segs = [
                s for s in evaluated_segments
                if s.get("f_flood_risk") is not None and str(s.get("flood_warning_level") or "UNKNOWN") != "UNKNOWN"
            ]
            fl_cov = round(100.0 * len(fl_avail_segs) / max(1, len(evaluated_segments)), 1)
            fl_data_available = len(fl_avail_segs) > 0
            fl_avail_len = sum(max(0.05, float(s.get("distance_km") or 0.0)) for s in fl_avail_segs) or 1.0

            wx_avail_segs = [
                s for s in evaluated_segments
                if s.get("weather_available") or s.get("official_weather_warning_active")
            ]
            wx_cov_pct = round(100.0 * len(wx_avail_segs) / max(1, len(evaluated_segments)), 1)
            wx_forecast_available = len(wx_avail_segs) > 0
            wx_avail_len = sum(max(0.05, float(s.get("distance_km") or 0.0)) for s in wx_avail_segs) or 1.0

            ls_lhzm_cov_pct = round(
                100.0 * sum(1 for s in evaluated_segments if bool(s.get("lhzm_covered"))) / max(1, len(evaluated_segments)),
                1,
            )

        if fl_data_available:
            fl_weighted: Optional[float] = round(
                sum(max(0.05, float(s.get("distance_km") or 0.0)) * float(s["f_flood_risk"]) for s in fl_avail_segs) / max(0.05, fl_avail_len),
                1,
            )
            fl_peak: Optional[float] = round(max(float(s["f_flood_risk"]) for s in fl_avail_segs), 1)
        else:
            fl_weighted = None
            fl_peak = None

        if wx_forecast_available:
            wx_weighted = round(
                sum(max(0.05, float(s.get("distance_km") or 0.0)) * float(s.get("w_weather_trigger") or 0.0) for s in wx_avail_segs)
                / max(0.05, wx_avail_len),
                1,
            )
            wx_peak = round(max((float(s.get("w_weather_trigger") or 0.0) for s in wx_avail_segs), default=0.0), 1)
            wx_data_status = "COMPLETE" if wx_cov_pct >= 99.9 else "PARTIAL"
        else:
            wx_weighted = None
            wx_peak = None
            wx_data_status = "UNAVAILABLE_OUT_OF_HORIZON"

        ls_peak = round(max((float(s.get("landslide_risk") or 0.0) for s in evaluated_segments), default=0.0), 1)
        discharges = [float(s["river_discharge_m3s"]) for s in evaluated_segments if s.get("river_discharge_m3s") is not None]
        peak_q = round(max(discharges), 1) if discharges else None

        ls_places: List[str] = []
        fl_places: List[str] = []
        wx_places: List[str] = []
        place_breakdown: List[Dict[str, Any]] = []

        for s in evaluated_segments:
            f_name = str(s.get("from_name") or s.get("from_node") or "Start")
            t_name = str(s.get("to_name") or s.get("to_node") or "End")
            place_lbl = f"{f_name} -> {t_name}" if f_name != t_name else f_name
            ls_v = round(float(s.get("landslide_risk") or 0.0), 1)
            fl_lvl = str(s.get("flood_warning_level") or "UNKNOWN")
            fl_v = round(float(s["f_flood_risk"]), 1) if (s.get("f_flood_risk") is not None and fl_lvl != "UNKNOWN") else None
            wx_v = (
                round(float(s.get("w_weather_trigger") or 0.0), 1)
                if (s.get("weather_available") or s.get("official_weather_warning_active"))
                else None
            )
            tot_v = round(float(s.get("segment_risk") or 0.0), 1)
            saf_v = s.get("safety_score")

            has_ls = ls_v >= 25.0 or bool(s.get("lhzm_covered") and ls_v >= 15.0)
            has_fl = fl_lvl in ("FLOOD_WATCH", "FLOOD_WARNING", "SEVERE_FLOOD_WARNING") or (fl_v is not None and fl_v >= 35.0)
            has_wx = (wx_v is not None and wx_v >= 25.0) or bool(s.get("official_weather_warning_active"))

            f_clean = re.sub(r"\s*\((?:Start Point|Destination)\)\s*$", "", str(f_name or "")).strip() or f_name
            t_clean = re.sub(r"\s*\((?:Start Point|Destination)\)\s*$", "", str(t_name or "")).strip() or t_name
            seg_dist_km = float(s.get("distance_km") or 0.0)
            if seg_dist_km >= 25.0 and f_clean != t_clean:
                # Never blame an unrelated destination (e.g., flat coastal Mannar) for hazard exposure
                # on a long corridor segment; attribute to matched hazard district(s) when available,
                # otherwise to the full "Origin–Destination corridor".
                ev_obj = s.get("evidence") or {}
                hz_dists: List[str] = []
                for hz in (ev_obj.get("hazards") or []):
                    if isinstance(hz, dict):
                        rec = hz.get("record") if isinstance(hz.get("record"), dict) else hz
                        d_val = str(rec.get("district") or "").strip().title()
                        if d_val and d_val not in hz_dists:
                            hz_dists.append(d_val)
                if hz_dists:
                    ls_loc_lbl = f"{', '.join(hz_dists[:2])} (along {f_clean}–{t_clean} corridor)"
                else:
                    ls_loc_lbl = f"{f_clean}–{t_clean} corridor"
                loc_lbl = f"{f_clean}–{t_clean} corridor"
            else:
                ls_loc_lbl = t_name
                loc_lbl = t_name
            if has_ls and ls_loc_lbl not in ls_places:
                ls_places.append(ls_loc_lbl)
            if has_fl and loc_lbl not in fl_places:
                fl_places.append(loc_lbl)
            if has_wx and loc_lbl not in wx_places:
                wx_places.append(loc_lbl)

            active_here: List[str] = []
            if has_fl:
                active_here.append("FLOOD")
            if has_ls:
                active_here.append("LANDSLIDE")
            if has_wx:
                active_here.append("WEATHER")

            coords = s.get("coords") or []
            mid_pt = coords[len(coords) // 2] if coords else None
            place_breakdown.append({
                "segment_label": place_lbl,
                "from_name": f_name,
                "to_name": t_name,
                "mode": str(s.get("mode") or "road"),
                "lat": mid_pt[0] if mid_pt and len(mid_pt) >= 2 else None,
                "lon": mid_pt[1] if mid_pt and len(mid_pt) >= 2 else None,
                "landslide_risk": ls_v,
                "flood_risk": fl_v,
                "flood_data_available": fl_v is not None,
                "flood_telemetry_state": s.get("flood_telemetry_state") or ("ASSESSED" if fl_v is not None else "SOURCE_UNAVAILABLE"),
                "flood_warning_level": fl_lvl,
                "weather_risk": wx_v,
                "total_risk": tot_v,
                "safety_score": saf_v,
                "has_landslide_risk": has_ls,
                "has_flood_risk": has_fl,
                "has_weather_risk": has_wx,
                "active_risks_here": active_here,
            })

        w_svc = warning_svc or warning_service
        coords_for_warn = list(coordinates or [])
        if not coords_for_warn:
            for s in evaluated_segments:
                for pt in (s.get("coords") or []):
                    if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                        coords_for_warn.append((float(pt[0]), float(pt[1])))
        dest_hint = stops[-1] if stops else None
        corridor_districts = [
            d.title()
            for d in w_svc.match_corridor_to_districts(
                coords_for_warn, destination_name=dest_hint, stop_names=stops
            )
        ]

        ls_warn = w_svc.check_official_landslide_warnings(
            coords_for_warn, destination_name=dest_hint, stop_names=stops
        )
        fl_warn = w_svc.check_official_flood_warnings(
            coords_for_warn, destination_name=dest_hint, stop_names=stops
        )
        wx_warn = w_svc.check_official_weather_warnings(
            coords_for_warn, destination_name=dest_hint, stop_names=stops
        )

        ls_official_active = ls_warn.warning_status == STATUS_ACTIVE
        fl_official_active = fl_warn.warning_status == STATUS_ACTIVE
        wx_official_active = wx_warn.warning_status == STATUS_ACTIVE

        from datetime import datetime as _dt, timedelta as _td, timezone as _tz
        _sl_tz = _tz(_td(hours=5, minutes=30))
        _now_utc = _dt.now(_tz.utc)
        _today_sl = _now_utc.astimezone(_sl_tz).date()
        _is_future_beyond_realtime = bool(travel_date and travel_date > (_today_sl + _td(days=1)))

        def _is_valid_for_travel_date(warn_res, is_active_flag: bool) -> bool:
            if is_active_flag and warn_res.active_warnings:
                for _w in warn_res.active_warnings:
                    if not getattr(_w, "is_active", True):
                        continue
                    _eff_ok = True
                    _exp_ok = True
                    if getattr(_w, "effective_from_utc", None) and travel_date:
                        try:
                            _eff_dt = _dt.fromisoformat(str(_w.effective_from_utc).replace("Z", "+00:00"))
                            if travel_date < _eff_dt.astimezone(_sl_tz).date():
                                _eff_ok = False
                        except Exception:
                            pass
                    if getattr(_w, "expires_at_utc", None):
                        try:
                            _exp_dt = _dt.fromisoformat(str(_w.expires_at_utc).replace("Z", "+00:00"))
                            if _exp_dt < _now_utc:
                                _exp_ok = False
                            elif travel_date and travel_date > _exp_dt.astimezone(_sl_tz).date():
                                _exp_ok = False
                        except Exception:
                            pass
                    if _eff_ok and _exp_ok:
                        return True
                return False
            # When no active bulletin matches: only applicable to today/tomorrow if feed is verified and not expired
            if travel_date is None:
                return warn_res.warning_status != "WARNING_STATUS_UNKNOWN" and not getattr(warn_res, "latest_bulletin_is_expired", False)
            if _is_future_beyond_realtime:
                return False
            return warn_res.warning_status != "WARNING_STATUS_UNKNOWN" and not getattr(warn_res, "latest_bulletin_is_expired", False)

        ls_valid_for_travel_date = _is_valid_for_travel_date(ls_warn, ls_official_active)
        fl_valid_for_travel_date = _is_valid_for_travel_date(fl_warn, fl_official_active)
        wx_valid_for_travel_date = _is_valid_for_travel_date(wx_warn, wx_official_active)
        _future_horizon_note = (
            f"Official NBRO, DMC/Irrigation, and Met Dept bulletins cover real-time short-horizon (12–24h) conditions only and are NOT applicable to future travel date {travel_date.isoformat()}; absence or expiration of current bulletins does NOT confirm future safety."
            if _is_future_beyond_realtime and travel_date
            else None
        )

        ls_has = bool(ls_places) or ls_peak >= 25.0 or ls_official_active
        fl_has = (
            highest_flood_lvl in ("FLOOD_WATCH", "FLOOD_WARNING", "SEVERE_FLOOD_WARNING")
            or (fl_peak is not None and fl_peak >= 35.0)
            or fl_official_active
        )
        wx_has = bool(wx_places) or (wx_peak is not None and wx_peak >= 25.0) or wx_official_active

        # Classify explicit hydrological flood telemetry state (never conflate unavailable/timeout with assessed zero)
        if not fl_data_available:
            seg_fl_states = {str(s.get("flood_telemetry_state") or "").upper() for s in evaluated_segments}
            seg_fl_srcs = {str(s.get("flood_source") or "").upper() for s in evaluated_segments}
            if "SOURCE_TIMEOUT" in seg_fl_states or "TIMEOUT" in seg_fl_srcs:
                fl_telemetry_state = "SOURCE_TIMEOUT"
            elif "SOURCE_FAILED" in seg_fl_states or "FAILED" in seg_fl_srcs or "ERROR" in seg_fl_srcs:
                fl_telemetry_state = "SOURCE_FAILED"
            elif "INSUFFICIENT_DATA" in seg_fl_states:
                fl_telemetry_state = "INSUFFICIENT_DATA"
            else:
                fl_telemetry_state = "SOURCE_UNAVAILABLE"
        elif fl_cov < 99.9:
            fl_telemetry_state = "INSUFFICIENT_DATA"
        elif fl_peak == 0.0 and highest_flood_lvl == "NONE" and not fl_official_active:
            fl_telemetry_state = "ASSESSED_ZERO_RISK"
        else:
            fl_telemetry_state = "ASSESSED"

        if flood_srcs:
            fl_sources_display = ", ".join(flood_srcs)
        elif fl_telemetry_state == "SOURCE_TIMEOUT":
            fl_sources_display = "Timed out (GloFAS/Flood Hub not reached)"
        elif fl_telemetry_state == "SOURCE_FAILED":
            fl_sources_display = "Failed (external flood feed error)"
        elif fl_telemetry_state == "INSUFFICIENT_DATA":
            fl_sources_display = "Insufficient river discharge data"
        else:
            fl_sources_display = "Unavailable (Not reached)"

        def _tier(val: Optional[float], present: bool) -> str:
            if val is None:
                return "MODERATE" if present else "UNAVAILABLE"
            if not present and val < 15.0:
                return "NONE"
            if val >= 75.0:
                return "HIGH"
            if val >= 50.0:
                return "ELEVATED"
            if val >= 25.0 or present:
                return "MODERATE"
            return "LOW"

        def _compact_bulletins(res_obj) -> List[Dict[str, Any]]:
            return [
                {
                    "warning_id": w.warning_id,
                    "warning_type": w.warning_type,
                    "severity_level": w.severity_level,
                    "headline": w.headline,
                    "details": w.details,
                    "affected_districts": [d.title() for d in w.affected_districts],
                    "affected_ds_divisions": w.affected_ds_divisions,
                    "source_reference": w.source_reference,
                    "expires_at_utc": w.expires_at_utc,
                }
                for w in res_obj.active_warnings
            ]

        ls_bulletins = _compact_bulletins(ls_warn)
        fl_bulletins = _compact_bulletins(fl_warn)
        wx_bulletins = _compact_bulletins(wx_warn)
        all_route_bulletins = ls_bulletins + fl_bulletins + wx_bulletins

        overall_tot = agg.get("route_risk_score")
        overall_saf = agg.get("safety_score")
        any_present = ls_has or fl_has or wx_has or (overall_tot is not None and float(overall_tot) >= 35.0)

        ls_msg = (
            f"ACTIVE NBRO Warning: {ls_bulletins[0]['headline']}."
            if ls_bulletins
            else (
                f"Landslide susceptibility/risk near {', '.join(ls_places[:4])} (peak {ls_peak}/100)."
                if ls_has
                else "No active landslide warning or high susceptibility zone detected along this route."
            )
        )
        if fl_bulletins:
            fl_msg = f"ACTIVE Flood Warning: {fl_bulletins[0]['headline']}."
        elif fl_has and fl_peak is not None:
            fl_msg = f"Flood alert ({highest_flood_lvl}) near {', '.join(fl_places[:4]) or 'corridor rivers'} (peak {fl_peak}/100)."
        elif not fl_data_available:
            if fl_telemetry_state == "SOURCE_TIMEOUT":
                fl_msg = "Hydrological flood telemetry timed out (GloFAS/Flood Hub not reached — flood risk UNKNOWN, NOT assumed zero risk)."
            elif fl_telemetry_state == "SOURCE_FAILED":
                fl_msg = "Hydrological flood telemetry failed (external source error — flood risk UNKNOWN, NOT assumed zero risk)."
            elif fl_telemetry_state == "INSUFFICIENT_DATA":
                fl_msg = "Insufficient hydrological discharge data for this corridor (flood risk UNKNOWN, NOT assumed zero risk)."
            else:
                fl_msg = "Hydrological flood telemetry unavailable (source not reached — flood risk UNKNOWN, NOT assumed zero risk)."
        elif fl_telemetry_state == "ASSESSED_ZERO_RISK":
            fl_msg = "Assessed hydrological flood risk is 0.0/100 (verified normal discharge; no active flood warning along this route)."
        else:
            fl_msg = "No active flood warning along this route."
        wx_msg = (
            f"ACTIVE Met Advisory: {wx_bulletins[0]['headline']}."
            if wx_bulletins
            else (
                f"Elevated weather risk near {', '.join(wx_places[:4])} (peak {wx_peak}/100)."
                if wx_has
                else (
                    "Weather forecast unavailable for requested travel date (outside forecast horizon; NOT assumed zero risk)."
                    if not wx_forecast_available
                    else "No severe weather advisory or hazard active along this route."
                )
            )
        )

        cov_pct = float(agg.get("data_coverage_pct") or 0.0)
        miss_pct = float(agg.get("missing_data_pct") if agg.get("missing_data_pct") is not None else round(100.0 - cov_pct, 1))
        wx_model_basis = (
            "Advisory floor applied to numerical weather score for travel date."
            if (wx_official_active and wx_valid_for_travel_date)
            else (
                f"Current live Met Dept advisory is active today, but travel_date ({travel_date.isoformat()}) is outside its validity window and beyond the live forecast horizon; forecast is unavailable (NOT assumed zero risk) and kept separate from current live bulletins."
                if (wx_official_active and travel_date and not wx_valid_for_travel_date and not wx_forecast_available)
                else (
                    f"Current live Met Dept advisory is active today, but travel_date ({travel_date.isoformat()}) is outside its validity window; numerical weather-risk model ({wx_weighted}/100) is kept separate from current live bulletins."
                    if (wx_official_active and travel_date and not wx_valid_for_travel_date)
                    else (
                        "Weather forecast unavailable (outside forecast horizon; NOT assumed zero risk)."
                        if not wx_forecast_available
                        else "Numerical weather-risk model based on forecast/telemetry precipitation and wind triggers."
                    )
                )
            )
        )

        return {
            "scope": "CURRENT_ROUTE_CORRIDOR_ONLY",
            "traversed_places": list(stops),
            "corridor_districts": corridor_districts,
            "total_risk_score": overall_tot,
            "safety_score": overall_saf,
            "data_coverage_pct": cov_pct,
            "missing_data_pct": miss_pct,
            "coverage_breakdown": {
                "overall_data_coverage_pct": cov_pct,
                "flood_coverage_pct": fl_cov,
                "weather_coverage_pct": wx_cov_pct,
                "landslide_lhzm_coverage_pct": ls_lhzm_cov_pct,
            },
            "risk_confidence": agg.get("risk_confidence", "UNKNOWN"),
            "unassessed_coverage_status": "UNKNOWN_OR_UNAVAILABLE_NOT_ASSUMED_SAFE",
            "overall_status": "HAZARD_PRESENT" if any_present else "CLEAR_OR_LOW_RISK",
            "official_warnings": {
                "landslide_warning_status": ls_warn.warning_status,
                "flood_warning_status": fl_warn.warning_status,
                "weather_warning_status": wx_warn.warning_status,
                "landslide_bulletin_state": getattr(ls_warn, "bulletin_state", "NO_ACTIVE_WARNING"),
                "flood_bulletin_state": getattr(fl_warn, "bulletin_state", "NO_ACTIVE_WARNING"),
                "weather_bulletin_state": getattr(wx_warn, "bulletin_state", "NO_ACTIVE_WARNING"),
                "landslide_valid_for_travel_date": ls_valid_for_travel_date,
                "flood_valid_for_travel_date": fl_valid_for_travel_date,
                "weather_valid_for_travel_date": wx_valid_for_travel_date,
                "travel_date": travel_date.isoformat() if travel_date else None,
                "future_date_applicability_disclosure": _future_horizon_note,
                "retrieval_timestamps_utc": {
                    "landslide": ls_warn.retrieval_time_utc,
                    "flood": fl_warn.retrieval_time_utc,
                    "weather": wx_warn.retrieval_time_utc,
                },
                "data_freshness_seconds": {
                    "landslide": round(float(ls_warn.data_freshness_seconds or 0.0), 1),
                    "flood": round(float(fl_warn.data_freshness_seconds or 0.0), 1),
                    "weather": round(float(wx_warn.data_freshness_seconds or 0.0), 1),
                },
                "source_statuses": {
                    "landslide": ls_warn.source_status,
                    "flood": fl_warn.source_status,
                    "weather": wx_warn.source_status,
                },
                "expired_bulletins_present": bool(
                    getattr(ls_warn, "latest_bulletin_is_expired", False)
                    or getattr(fl_warn, "latest_bulletin_is_expired", False)
                    or getattr(wx_warn, "latest_bulletin_is_expired", False)
                ),
                "any_active_warning": bool(all_route_bulletins),
                "active_warnings_count": len(all_route_bulletins),
                "active_warnings": all_route_bulletins,
                "corridor_districts": corridor_districts,
            },
            "landslide": {
                "has_risk": ls_has,
                "score_0_100": ls_weighted,
                "peak_segment_score": ls_peak,
                "lhzm_coverage_pct": ls_lhzm_cov_pct,
                "status": _tier(max(ls_peak, 40.0 if ls_official_active else 0.0), ls_has),
                "affected_places": ls_places,
                "official_warning_status": ls_warn.warning_status,
                "bulletin_state": getattr(ls_warn, "bulletin_state", "NO_ACTIVE_WARNING"),
                "official_source": ls_warn.official_source,
                "retrieval_time_utc": ls_warn.retrieval_time_utc,
                "data_freshness_seconds": round(float(ls_warn.data_freshness_seconds or 0.0), 1),
                "source_status": ls_warn.source_status,
                "latest_bulletin_is_expired": getattr(ls_warn, "latest_bulletin_is_expired", False),
                "latest_bulletin_age_hours": getattr(ls_warn, "latest_bulletin_age_hours", None),
                "expired_hours_ago": getattr(ls_warn, "expired_hours_ago", None),
                "valid_for_travel_date": ls_valid_for_travel_date,
                "active_bulletins": ls_bulletins,
                "latest_bulletin_info": ls_warn.latest_bulletin_info,
                "official_disclosure": (
                    f"{ls_warn.disclosures_and_limitations} {_future_horizon_note}"
                    if _future_horizon_note else ls_warn.disclosures_and_limitations
                ),
                "message": ls_msg,
            },
            "flood": {
                "has_risk": fl_has,
                "score_0_100": fl_weighted,
                "peak_segment_score": fl_peak,
                "flood_data_available": fl_data_available,
                "telemetry_state": fl_telemetry_state,
                "status": _tier(fl_peak, fl_has),
                "warning_level": highest_flood_lvl,
                "flood_coverage_pct": fl_cov,
                "flood_data_status": (
                    "COMPLETE"
                    if fl_cov >= 99.9
                    else ("PARTIAL" if fl_cov > 0 else "UNAVAILABLE")
                ),
                "flood_confidence": "HIGH" if fl_cov >= 90.0 else ("PARTIAL" if fl_cov > 0 else "UNAVAILABLE"),
                "peak_discharge_m3s": peak_q,
                "sources": flood_srcs,
                "sources_display": fl_sources_display,
                "affected_places": fl_places,
                "official_warning_status": fl_warn.warning_status,
                "bulletin_state": getattr(fl_warn, "bulletin_state", "NO_ACTIVE_WARNING"),
                "official_source": fl_warn.official_source,
                "retrieval_time_utc": fl_warn.retrieval_time_utc,
                "data_freshness_seconds": round(float(fl_warn.data_freshness_seconds or 0.0), 1),
                "source_status": fl_warn.source_status,
                "latest_bulletin_is_expired": getattr(fl_warn, "latest_bulletin_is_expired", False),
                "latest_bulletin_age_hours": getattr(fl_warn, "latest_bulletin_age_hours", None),
                "expired_hours_ago": getattr(fl_warn, "expired_hours_ago", None),
                "valid_for_travel_date": fl_valid_for_travel_date,
                "active_bulletins": fl_bulletins,
                "latest_bulletin_info": fl_warn.latest_bulletin_info,
                "official_disclosure": (
                    f"{fl_warn.disclosures_and_limitations} {_future_horizon_note}"
                    if _future_horizon_note else fl_warn.disclosures_and_limitations
                ),
                "message": (
                    f"{fl_msg} (Partial flood telemetry: {fl_cov}% of route distance assessed; remaining {round(100.0 - fl_cov, 1)}% unavailable — NOT assumed zero risk)"
                    if (0.0 < fl_cov < 99.9) else fl_msg
                ),
            },
            "weather": {
                "has_risk": wx_has,
                "score_0_100": wx_weighted,
                "peak_segment_score": wx_peak,
                "weather_forecast_available": wx_forecast_available,
                "weather_data_status": wx_data_status,
                "weather_coverage_pct": wx_cov_pct,
                "provider": (
                    ", ".join(sorted({
                        str(s.get("weather_provider"))
                        for s in evaluated_segments
                        if s.get("weather_available") and s.get("weather_provider") not in (None, "", "UNAVAILABLE")
                    })) or "UNAVAILABLE"
                ),
                "timestamp_utc": max(
                    (str(s["weather_timestamp_utc"]) for s in evaluated_segments if s.get("weather_timestamp_utc")),
                    default=None,
                ),
                "forecast_horizon_days": max(
                    (int(s["weather_forecast_horizon_days"]) for s in evaluated_segments if s.get("weather_forecast_horizon_days") is not None),
                    default=None,
                ),
                "visibility_m": (
                    wx_vis_min := min(
                        (float(s["weather_visibility_m"]) for s in evaluated_segments if s.get("weather_available") and s.get("weather_visibility_m") is not None),
                        default=None,
                    )
                ),
                "visibility_disclosure": (
                    "Visibility data unavailable from forecast provider (not assumed clear or zero risk)."
                    if (wx_forecast_available and wx_vis_min is None)
                    else None
                ),
                "status": _tier(wx_peak, wx_has),
                "valid_for_travel_date": wx_valid_for_travel_date,
                "travel_date": travel_date.isoformat() if travel_date else None,
                "numerical_weather_model_basis": wx_model_basis,
                "calibration_note": "Official warning floors: Level 1 Yellow=35, Level 2 Amber=55, Level 3 Red=80 (temporally & spatially matched).",
                "affected_places": wx_places,
                "official_warning_status": wx_warn.warning_status,
                "bulletin_state": getattr(wx_warn, "bulletin_state", "NO_ACTIVE_WARNING"),
                "official_source": wx_warn.official_source,
                "retrieval_time_utc": wx_warn.retrieval_time_utc,
                "data_freshness_seconds": round(float(wx_warn.data_freshness_seconds or 0.0), 1),
                "source_status": wx_warn.source_status,
                "latest_bulletin_is_expired": getattr(wx_warn, "latest_bulletin_is_expired", False),
                "latest_bulletin_age_hours": getattr(wx_warn, "latest_bulletin_age_hours", None),
                "expired_hours_ago": getattr(wx_warn, "expired_hours_ago", None),
                "active_bulletins": wx_bulletins,
                "latest_bulletin_info": wx_warn.latest_bulletin_info,
                "official_disclosure": (
                    f"{wx_warn.disclosures_and_limitations} {_future_horizon_note}"
                    if _future_horizon_note else wx_warn.disclosures_and_limitations
                ),
                "message": wx_msg,
            },
            "place_breakdown": place_breakdown,
        }

    def check_feasibility(
        self,
        candidates: List[Dict[str, Any]],
        prefs: RouteSelectionPreferences,
        baseline_min_dist_km: Optional[float] = None,
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
        """
        Applies hard feasibility constraints BEFORE ranking. Never silently relaxes hard rules.
        Returns (feasible_candidates, infeasible_candidates, diagnostics).
        """
        if baseline_min_dist_km is None:
            connected_dists = [
                c["distance_km"]
                for c in candidates
                if c.get("is_connected") and c.get("all_segments_valid") and c.get("distance_km", 0) > 0
            ]
            baseline_min_dist_km = min(connected_dists) if connected_dists else None

        effective_allowed: Optional[Set[str]] = None
        if prefs.allowed_modes is not None:
            effective_allowed = {m.lower().strip() for m in prefs.allowed_modes}
            if prefs.excluded_modes:
                effective_allowed -= {m.lower().strip() for m in prefs.excluded_modes}
        elif prefs.excluded_modes:
            excluded = {m.lower().strip() for m in prefs.excluded_modes}
            effective_allowed = {"bus", "rail", "train", "car", "road", "bike", "walking", "transfer"} - excluded

        explicit_walk_excluded = bool(
            prefs.excluded_modes
            and ("walking" in {x.lower() for x in prefs.excluded_modes} or "walk" in {x.lower() for x in prefs.excluded_modes})
        )

        def _mode_ok(m: str, seg_modes_set: Set[str], walk_km: float) -> bool:
            if effective_allowed is None:
                return True
            ml = m.lower()
            if ml in effective_allowed:
                return True
            if ml == "rail" and "train" in effective_allowed:
                return True
            if ml == "train" and "rail" in effective_allowed:
                return True
            if ml in ("car", "road") and ("car" in effective_allowed or "road" in effective_allowed):
                return True
            if ml in ("walking", "transfer"):
                if explicit_walk_excluded:
                    return False
                if "walking" in effective_allowed or "walk" in effective_allowed:
                    return True
                # Allow short station/stop access walking legs on transit itineraries (e.g. allowed_modes=['train'])
                has_motorized_transit = any(sm.lower() in ("bus", "rail", "train") for sm in seg_modes_set)
                if has_motorized_transit and walk_km <= 3.0:
                    return True
            return False

        feasible: List[Dict[str, Any]] = []
        infeasible: List[Dict[str, Any]] = []
        failed_counts: Dict[str, int] = {}

        for c in candidates:
            reasons: List[str] = []
            failed_keys: List[str] = []

            if not c.get("is_connected"):
                reasons.append("Route does not connect origin and destination.")
                failed_keys.append("connectivity")

            if not c.get("all_segments_valid"):
                reasons.append("Route contains invalid or missing segment distances.")
                failed_keys.append("valid_segments")

            if c.get("has_prohibited_segment"):
                reasons.append("Route contains prohibited or closed segments: " + "; ".join(c.get("prohibited_reasons") or []))
                failed_keys.append("prohibited_segments")

            # Mode compliance
            seg_modes = {s["mode"] for s in c.get("segments", [])}
            walk_km_tot = float(c.get("walking_distance_km") or 0.0)
            bad_modes = [m for m in seg_modes if not _mode_ok(m, seg_modes, walk_km_tot)]
            if bad_modes:
                reasons.append(f"Uses disallowed transport mode(s): {', '.join(sorted(bad_modes))}.")
                failed_keys.append("allowed_modes")

            # Maximum detour constraint (130% baseline)
            if baseline_min_dist_km and baseline_min_dist_km > 0 and prefs.max_detour_ratio:
                max_d = baseline_min_dist_km * prefs.max_detour_ratio
                if c.get("distance_km", 0.0) > max_d + 0.1:
                    reasons.append(
                        f"Exceeds max detour guardrail ({c['distance_km']:.1f} km > {max_d:.1f} km, "
                        f"{int(prefs.max_detour_ratio * 100)}% of baseline)."
                    )
                    failed_keys.append("max_detour")

            # Hard budget constraint
            if prefs.max_budget_lkr is not None:
                cost = c.get("total_cost_lkr")
                if cost is None:
                    reasons.append("Cost unavailable; cannot verify strict max_budget_lkr constraint.")
                    failed_keys.append("max_budget")
                elif cost > prefs.max_budget_lkr:
                    reasons.append(f"Cost ({cost:.2f} LKR) exceeds max_budget_lkr ({prefs.max_budget_lkr:.2f} LKR).")
                    failed_keys.append("max_budget")

            # Hard duration constraint
            if prefs.max_duration_min is not None:
                dur = c.get("travel_time_min")
                if dur is None:
                    reasons.append("Travel time unavailable; cannot verify strict max_duration_min constraint.")
                    failed_keys.append("max_duration")
                elif dur > prefs.max_duration_min:
                    reasons.append(f"Duration ({dur:.1f} min) exceeds max_duration_min ({prefs.max_duration_min:.1f} min).")
                    failed_keys.append("max_duration")

            # Hard walking constraints
            wk = c.get("walking_distance_km", 0.0)
            wt = c.get("walking_time_min", 0.0)
            c_modes_set = {str(m).lower() for m in (c.get("modes") or [])}
            req_modes_set = {str(m).lower() for m in (prefs.allowed_modes or [])}
            wants_public_transit = bool(req_modes_set & {"bus", "train", "rail"})
            if (
                wants_public_transit
                and req_modes_set != {"walking"}
                and c_modes_set == {"walking"}
                and max(wk, float(c.get("distance_km") or 0.0)) > DEFAULT_MAX_CONNECTOR_WALK_KM
            ):
                reasons.append(
                    f"WALKING_ONLY_EXCEEDS_MAX_WALK_CONNECTOR: Public transport requested, but no bus/rail stop "
                    f"is within {DEFAULT_MAX_CONNECTOR_WALK_KM:.1f} km (walking-only fallback "
                    f"{max(wk, float(c.get('distance_km') or 0.0)):.2f} km)."
                )
                failed_keys.append("walking_only_no_transit")
            if prefs.max_walking_km is not None and wk > prefs.max_walking_km:
                reasons.append(f"Walking distance ({wk:.2f} km) exceeds max_walking_km ({prefs.max_walking_km:.2f} km).")
                failed_keys.append("max_walking")
            if prefs.max_walking_min is not None and wt > prefs.max_walking_min:
                reasons.append(f"Walking duration ({wt:.1f} min) exceeds max_walking_min ({prefs.max_walking_min:.1f} min).")
                failed_keys.append("max_walking")

            # Hard transfers constraint
            if prefs.max_transfers is not None:
                tr = c.get("transfers", 0)
                if tr > prefs.max_transfers:
                    reasons.append(f"Transfers ({tr}) exceed max_transfers ({prefs.max_transfers}).")
                    failed_keys.append("max_transfers")

            # Safety preferences
            if prefs.max_acceptable_risk is not None:
                rr = c.get("route_risk")
                if rr is None:
                    reasons.append("Route risk unavailable; cannot verify strict max_acceptable_risk constraint.")
                    failed_keys.append("max_acceptable_risk")
                elif rr > prefs.max_acceptable_risk:
                    reasons.append(f"Route risk ({rr:.1f}/100) exceeds max_acceptable_risk ({prefs.max_acceptable_risk:.1f}/100).")
                    failed_keys.append("max_acceptable_risk")

            if prefs.max_acceptable_segment_risk is not None:
                bad_risk_segs = [
                    s for s in c.get("segments", [])
                    if (s.get("segment_risk") if s.get("segment_risk") is not None else 100.0) > prefs.max_acceptable_segment_risk
                ]
                if bad_risk_segs:
                    reasons.append(
                        f"{len(bad_risk_segs)} segment(s) exceed max_acceptable_segment_risk ({prefs.max_acceptable_segment_risk:.1f}/100)."
                    )
                    failed_keys.append("max_acceptable_segment_risk")

            sp = prefs.safety_preferences
            if sp.avoid_high_susceptibility:
                high_susc_segs = [s for s in c.get("segments", []) if (s.get("h_susceptibility") or 0.0) >= HIGH_SUSCEPTIBILITY_THRESHOLD]
                if high_susc_segs:
                    reasons.append(
                        f"Passes through {len(high_susc_segs)} high landslide-susceptibility segment(s) (H >= {HIGH_SUSCEPTIBILITY_THRESHOLD})."
                    )
                    failed_keys.append("avoid_high_susceptibility")

            if sp.avoid_known_hazards:
                haz_segs = [s for s in c.get("segments", []) if (s.get("segment_risk") or 0.0) >= KNOWN_HAZARD_SEGMENT_THRESHOLD]
                if haz_segs:
                    reasons.append(
                        f"Contains {len(haz_segs)} segment(s) with high hazard exposure (SegmentRisk >= {KNOWN_HAZARD_SEGMENT_THRESHOLD})."
                    )
                    failed_keys.append("avoid_known_hazards")

            is_feas = (len(reasons) == 0)
            c["feasibility"] = {
                "is_feasible": is_feas,
                "failed_constraints": failed_keys,
                "failure_reasons": reasons,
            }

            if is_feas:
                feasible.append(c)
            else:
                infeasible.append(c)
                for fk in failed_keys:
                    failed_counts[fk] = failed_counts.get(fk, 0) + 1

        # Apply MIN_SAFEST_COVERAGE_PCT only when at least one *otherwise feasible* candidate meets it.
        # Otherwise (e.g. Northern/Eastern/Southern corridors where only infeasible detours reach >=50% coverage),
        # keep the connected routes feasible while withholding safety_score (<50% coverage) and disclosing uncertainty.
        if prefs.optimization_preference == "safest" and feasible:
            cov_ok_feasible = [c for c in feasible if (c.get("data_coverage_pct") or 0.0) >= MIN_SAFEST_COVERAGE_PCT]
            if cov_ok_feasible:
                kept_feasible: List[Dict[str, Any]] = []
                for c in feasible:
                    if (c.get("data_coverage_pct") or 0.0) >= MIN_SAFEST_COVERAGE_PCT:
                        kept_feasible.append(c)
                    else:
                        msg = (
                            f"Risk-data coverage ({c.get('data_coverage_pct', 0.0)}%) is below "
                            f"{MIN_SAFEST_COVERAGE_PCT}% minimum for safest recommendation."
                        )
                        c["feasibility"]["is_feasible"] = False
                        c["feasibility"]["failed_constraints"].append("risk_data_coverage")
                        c["feasibility"]["failure_reasons"].append(msg)
                        infeasible.append(c)
                        failed_counts["risk_data_coverage"] = failed_counts.get("risk_data_coverage", 0) + 1
                feasible = kept_feasible

        # Default connector walking guardrail (5 km / 75 min) for multimodal transit routes when user did not set explicit walking limits,
        # applied ONLY if at least one feasible multimodal candidate satisfies it (prevents 26+ km walking connectors when rail/bus alternatives exist).
        if prefs.max_walking_km is None and prefs.max_walking_min is None and feasible:
            walk_ok = [
                c for c in feasible
                if (c.get("modes") == ["walking"])
                or (
                    float(c.get("walking_distance_km") or 0.0) <= DEFAULT_MAX_CONNECTOR_WALK_KM
                    and float(c.get("walking_time_min") or 0.0) <= DEFAULT_MAX_CONNECTOR_WALK_MIN
                )
            ]
            if walk_ok and len(walk_ok) < len(feasible):
                kept_walk: List[Dict[str, Any]] = []
                for c in feasible:
                    if c in walk_ok:
                        kept_walk.append(c)
                    else:
                        msg = (
                            f"Connector walking ({c.get('walking_distance_km', 0.0):.1f} km, "
                            f"{c.get('walking_time_min', 0.0):.0f} min) exceeds default connector limit "
                            f"({DEFAULT_MAX_CONNECTOR_WALK_KM:.1f} km / {DEFAULT_MAX_CONNECTOR_WALK_MIN:.0f} min)."
                        )
                        c["feasibility"]["is_feasible"] = False
                        c["feasibility"]["failed_constraints"].append("max_walking")
                        c["feasibility"]["failure_reasons"].append(msg)
                        infeasible.append(c)
                        failed_counts["max_walking"] = failed_counts.get("max_walking", 0) + 1
                feasible = kept_walk

        suggestions = self._build_infeasibility_suggestions(infeasible, prefs) if not feasible else []
        diagnostics = {
            "total_evaluated": len(candidates),
            "feasible_count": len(feasible),
            "infeasible_count": len(infeasible),
            "failed_constraint_summary": failed_counts,
            "baseline_min_distance_km": round(baseline_min_dist_km, 2) if baseline_min_dist_km else None,
            "suggestions": suggestions,
        }
        return feasible, infeasible, diagnostics

    @staticmethod
    def _build_infeasibility_suggestions(
        infeasible: List[Dict[str, Any]],
        prefs: RouteSelectionPreferences,
    ) -> List[str]:
        suggestions: List[str] = []
        if not infeasible:
            return ["No path exists between origin and destination for the current transport network."]

        costs = [c["total_cost_lkr"] for c in infeasible if c.get("total_cost_lkr") is not None]
        if prefs.max_budget_lkr is not None and costs:
            min_c = min(costs)
            if min_c > prefs.max_budget_lkr:
                suggestions.append(f"Increase max_budget_lkr from {prefs.max_budget_lkr:.0f} to at least {math.ceil(min_c)} LKR.")

        durs = [c["travel_time_min"] for c in infeasible if c.get("travel_time_min") is not None]
        if prefs.max_duration_min is not None and durs:
            min_t = min(durs)
            if min_t > prefs.max_duration_min:
                suggestions.append(f"Increase max_duration_min from {prefs.max_duration_min:.0f} to at least {math.ceil(min_t)} min.")

        trs = [c["transfers"] for c in infeasible if c.get("transfers") is not None]
        if prefs.max_transfers is not None and trs:
            min_tr = min(trs)
            if min_tr > prefs.max_transfers:
                suggestions.append(f"Increase max_transfers from {prefs.max_transfers} to at least {min_tr}.")

        wks = [c["walking_distance_km"] for c in infeasible if c.get("walking_distance_km") is not None]
        if prefs.max_walking_km is not None and wks:
            min_wk = min(wks)
            if min_wk > prefs.max_walking_km:
                suggestions.append(f"Increase max_walking_km from {prefs.max_walking_km:.2f} to at least {min_wk:.2f} km.")

        if prefs.safety_preferences.avoid_high_susceptibility or prefs.safety_preferences.avoid_known_hazards:
            suggestions.append("No corridor completely avoids hazard zones; consider disabling strict hazard exclusion to view lowest-risk alternatives.")

        if not suggestions:
            suggestions.append("Relax one or more hard constraints (allowed transport modes, budget, duration, or detour limit).")
        return suggestions

    def generate_explanation(
        self,
        route: Dict[str, Any],
        all_feasible: List[Dict[str, Any]],
        profile_name: str,
        weights: Dict[str, float],
        rank_pos: int = 1,
    ) -> str:
        """
        Generates a dynamic, evidence-based explanation strictly from evaluated route metrics.
        Never fabricates risk scores, transit links, or optimization results.
        """
        r_name = route.get("route_name", route.get("route_id", "Selected Route"))
        risk = route.get("route_risk")
        max_seg = route.get("max_segment_risk")
        dur = route.get("travel_time_min")
        cost = route.get("total_cost_lkr")
        dist = route.get("distance_km")
        transfers = route.get("transfers", 0)
        cov = route.get("data_coverage_pct", 0.0)
        modes = ", ".join(m.capitalize() for m in (route.get("modes") or []))

        parts: List[str] = []
        top_obj = max(weights.items(), key=lambda kv: kv[1])[0]
        parts.append(
            f"'{r_name}' ({modes}) ranked #{rank_pos} under the '{profile_name}' profile "
            f"(weights: risk={weights['risk']:.2f}, time={weights['time']:.2f}, cost={weights['cost']:.2f}, "
            f"distance={weights['distance']:.2f}, transfers={weights['transfers']:.2f}; dominant driver: {top_obj})."
        )

        # Compare against alternatives
        others = [c for c in all_feasible if c.get("route_id") != route.get("route_id")]
        if others:
            shorter = [c for c in others if (c.get("distance_km") or 9999) < (dist or 9999)]
            if shorter and risk is not None:
                s_best = min(shorter, key=lambda c: c.get("distance_km") or 9999)
                if s_best.get("route_risk") is not None and s_best["route_risk"] > risk:
                    parts.append(
                        f"Although '{s_best.get('route_name')}' is shorter ({s_best['distance_km']:.1f} km vs {dist:.1f} km), "
                        f"it carries higher assessed geographical risk ({s_best['route_risk']:.1f}/100 vs {risk:.1f}/100)."
                    )
            cheaper = [c for c in others if c.get("total_cost_lkr") is not None and cost is not None and c["total_cost_lkr"] < cost]
            if cheaper:
                c_best = min(cheaper, key=lambda c: c["total_cost_lkr"])
                parts.append(
                    f"Lower-cost alternative '{c_best.get('route_name')}' ({c_best['total_cost_lkr']:.0f} LKR vs {cost:.0f} LKR) "
                    f"ranked lower due to weighted trade-offs in time ({c_best.get('travel_time_min')} min) or risk ({c_best.get('route_risk')}/100)."
                )

        # Data quality & estimation caveats
        dq = route.get("data_quality", {})
        if dq.get("travel_time_status") != "VERIFIED" or route.get("missing_time") or route.get("missing_cost"):
            parts.append(
                f"Note: Travel time status is {dq.get('travel_time_status')}; cost status is {dq.get('cost_status')} "
                "(live traffic congestion and live transit GPS are unavailable)."
            )
        if cov < 80.0:
            parts.append(
                f"Geographical risk-data coverage is {cov:.1f}% ({route.get('missing_data_pct', 0.0):.1f}% outside NBRO LHZM or missing telemetry)."
            )

        # Peak segment safety flag + active official route warnings
        if max_seg is not None and max_seg >= 50.0:
            hseg = route.get("highest_risk_segment") or {}
            parts.append(
                f"Safety Advisory: Highest-risk segment '{hseg.get('segment_id', 'unknown')}' reaches {max_seg:.1f}/100 "
                f"(elevated exposure along {route.get('elevated_hazard_length_pct', 0.0):.1f}% of route length)."
            )
        ow = (route.get("route_risk_profile") or {}).get("official_warnings") or {}
        if ow.get("any_active_warning"):
            headlines = "; ".join(b.get("headline", "") for b in (ow.get("active_warnings") or [])[:2] if b.get("headline"))
            parts.append(f"Official Corridor Warnings Active ({ow.get('active_warnings_count', 0)}): {headlines}.")

        return " ".join(parts)

    def select_best_routes(
        self,
        candidates_raw: List[Dict[str, Any]],
        prefs: RouteSelectionPreferences,
        weather_by_point: Optional[Dict[Tuple[float, float], Dict[str, Any]]] = None,
        flood_by_point: Optional[Dict[Tuple[float, float], Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Executes the full evaluation, deduplication, feasibility filtering, normalization,
        Pareto filtering, preference ranking, category assignment, and explanation pipeline.
        """
        weights, canonical_profile, profile_rationale = normalize_preference_weights(
            prefs.optimization_preference,
            prefs.custom_weights,
        )

        # D5: Pre-populate weather_by_point once across all candidates when omitted
        if weather_by_point is None and candidates_raw and hasattr(self.env_service, "weather_service"):
            w_svc = self.env_service.weather_service
            if hasattr(w_svc, "assess_point_weather"):
                from datetime import datetime as _dt_cls, timedelta as _td_cls, timezone as _tz_cls
                _sl_tz = _tz_cls(_td_cls(hours=5, minutes=30))
                _dep_utc = (
                    _dt_cls(prefs.travel_date.year, prefs.travel_date.month, prefs.travel_date.day, 8, 0, tzinfo=_sl_tz).astimezone(_tz_cls.utc)
                    if prefs.travel_date is not None
                    else None
                )
                pts_to_fetch: Dict[Tuple[float, float], Optional[_dt_cls]] = {}
                for raw in candidates_raw:
                    cand_elapsed = 0.0
                    for seg in raw.get("segments", []):
                        seg_t = seg.get("travel_time_min")
                        seg_t_val = float(seg_t) if isinstance(seg_t, (int, float)) and math.isfinite(float(seg_t)) and float(seg_t) >= 0 else 0.0
                        pts = seg.get("coords") or seg.get("coordinates") or []
                        if not pts:
                            fc, tc = seg.get("from_coord"), seg.get("to_coord")
                            pts = [p for p in (fc, tc) if isinstance(p, (list, tuple)) and len(p) >= 2]
                        if pts:
                            mid = pts[len(pts) // 2]
                            if isinstance(mid, (list, tuple)) and len(mid) >= 2:
                                key = (round(float(mid[0]), 2), round(float(mid[1]), 2))
                                if key not in pts_to_fetch and len(pts_to_fetch) < 12:
                                    arr_dt = (_dep_utc + _td_cls(minutes=cand_elapsed + 0.5 * seg_t_val)) if _dep_utc is not None else None
                                    pts_to_fetch[key] = arr_dt
                        cand_elapsed += seg_t_val
                if pts_to_fetch:
                    populated: Dict[Tuple[float, float], Dict[str, Any]] = {}
                    for key, arr_dt in pts_to_fetch.items():
                        try:
                            try:
                                pa = w_svc.assess_point_weather(key[0], key[1], travel_date=prefs.travel_date, arrival_time_utc=arr_dt)
                            except TypeError:
                                pa = w_svc.assess_point_weather(key[0], key[1], travel_date=prefs.travel_date)
                            if hasattr(pa, "to_dict"):
                                populated[key] = pa.to_dict()
                        except Exception:
                            pass
                    if populated:
                        weather_by_point = populated

        # 1. Evaluate segment-level risk & route aggregation for every candidate
        evaluated: List[Dict[str, Any]] = []
        for idx, raw in enumerate(candidates_raw):
            ev = self.evaluate_candidate_route(
                route_id=str(raw.get("route_id", f"cand_{idx}")),
                route_name=str(raw.get("route_name", f"Candidate Route {idx + 1}")),
                source_algorithm=str(raw.get("source_algorithm", "DIJKSTRA")),
                segments_raw=raw.get("segments", []),
                nodes=raw.get("nodes", []),
                prefs=prefs,
                weather_by_point=weather_by_point,
                flood_by_point=flood_by_point,
                is_connected=raw.get("is_connected", True),
                has_prohibited_segment=raw.get("has_prohibited_segment", False),
                prohibited_reasons=raw.get("prohibited_reasons"),
            )
            evaluated.append(ev)

        # 2. Deduplicate near-identical candidates using Jaccard edge similarity
        distinct_candidates = deduplicate_candidates(evaluated)

        # 3. Apply hard feasibility constraints BEFORE ranking
        feasible, infeasible, feas_diag = self.check_feasibility(distinct_candidates, prefs)

        if not feasible:
            return {
                "status": "NO_FEASIBLE_ROUTE",
                "optimization_preference": canonical_profile,
                "preference_rationale": profile_rationale,
                "weights_used": weights,
                "recommended_route": None,
                "ranked_routes": [],
                "infeasible_routes": infeasible,
                "pareto_front_ids": [],
                "recommendation_categories": {
                    "best_balanced": None,
                    "safest_eligible": None,
                    "fastest": None,
                    "cheapest": None,
                    "shortest": None,
                    "min_transfer": None,
                },
                "safest_withheld_reason": "No feasible route satisfied all hard constraints.",
                "feasibility_diagnostics": feas_diag,
                "scope_and_assumptions": self.env_service.get_scope_and_assumptions(),
            }

        # 4. Normalize objectives across feasible candidates (min-max + missing-data uncertainty)
        norm_ranges = normalize_objectives_minmax(feasible)

        # 5. Pareto dominance filtering
        pareto_front = compute_pareto_front_flags(feasible)
        pareto_ids = [r["route_id"] for r in pareto_front]

        # 6. Compute preference-weighted score & rank feasible routes
        for c in feasible:
            norm = c["normalized_objectives"]
            w_score = (
                weights["risk"] * norm["risk"]
                + weights["time"] * norm["time"]
                + weights["cost"] * norm["cost"]
                + weights["distance"] * norm["distance"]
                + weights["transfers"] * norm["transfers"]
            )
            # Small coverage uncertainty tie-breaker when prioritizing safety
            if canonical_profile == "safest" or prefs.safety_preferences.prefer_high_risk_coverage:
                cov_penalty = ((100.0 - (c.get("data_coverage_pct") or 0.0)) / 100.0) * 0.05
                w_score += cov_penalty
            c["weighted_score"] = round(w_score, 4)

        if canonical_profile == "min_transfer":
            feasible.sort(
                key=lambda c: (
                    int(c.get("transfers") if c.get("transfers") is not None else 999),
                    float(c.get("route_risk") if c.get("route_risk") is not None else 100.0),
                    float(c.get("travel_time_min") if c.get("travel_time_min") is not None else float("inf")),
                    float(c.get("distance_km") if c.get("distance_km") is not None else float("inf")),
                    float(c.get("total_cost_lkr") if c.get("total_cost_lkr") is not None else float("inf")),
                    not c["is_pareto_optimal"],
                )
            )
        else:
            feasible.sort(
                key=lambda c: (
                    c["weighted_score"],
                    not c["is_pareto_optimal"],
                    -(c.get("data_coverage_pct") or 0.0),
                    c.get("travel_time_min") if c.get("travel_time_min") is not None else float("inf"),
                )
            )

        _PROFILE_TITLES = {
            "safest": "Safest Recommended Route",
            "fastest": "Fastest Recommended Route",
            "cheapest": "Cheapest Recommended Route",
            "shortest": "Shortest Recommended Route",
            "min_transfer": "Minimum-Transfer Recommended Route",
            "best_balanced": "Best Balanced Recommended Route",
        }
        for rank_idx, c in enumerate(feasible, start=1):
            c["rank"] = rank_idx
            c["is_recommended"] = (rank_idx == 1)
            c["selection_profile"] = canonical_profile
            c["route_algorithm"] = c.get("source_algorithm")
            c["recommendation_label"] = "#1 Recommended" if rank_idx == 1 else f"#{rank_idx} Alternative"
            if rank_idx == 1 and canonical_profile in _PROFILE_TITLES:
                c["route_name"] = _PROFILE_TITLES[canonical_profile]
            c["explanation"] = self.generate_explanation(c, feasible, canonical_profile, weights, rank_pos=rank_idx)

        recommended = feasible[0]

        # 7. Populate the 6 Recommendation Categories (may identify the same route)
        def _pick_by(key_fn, pool=feasible):
            return min(pool, key=key_fn) if pool else None

        # Best balanced (using 40/35/15/10 weights regardless of active query preference)
        bal_w = OPTIMIZATION_PROFILES["best_balanced"]["weights"]
        best_bal = _pick_by(
            lambda c: (
                bal_w["risk"] * c["normalized_objectives"]["risk"]
                + bal_w["time"] * c["normalized_objectives"]["time"]
                + bal_w["cost"] * c["normalized_objectives"]["cost"]
                + bal_w["distance"] * c["normalized_objectives"]["distance"]
            )
        )

        # Safest eligible: requires sufficient risk-data coverage and excludes unsafe max-segment violations
        safest_pool = [
            c for c in feasible
            if (c.get("data_coverage_pct") or 0.0) >= MIN_SAFEST_COVERAGE_PCT
            and c.get("route_risk") is not None
        ]
        safest_withheld_reason = None
        if safest_pool:
            safest_elig = _pick_by(
                lambda c: (
                    float(
                        c["peak_aware_risk_score"]
                        if c.get("peak_aware_risk_score") is not None
                        else c["route_risk"]
                    ),
                    float(c["max_segment_risk"] if c.get("max_segment_risk") is not None else 100.0),
                    float(c["travel_time_min"] if c.get("travel_time_min") is not None else 99999.0),
                ),
                pool=safest_pool,
            )
        else:
            safest_elig = None
            safest_withheld_reason = (
                "Safest-route recommendation withheld: no feasible route met the "
                f"{MIN_SAFEST_COVERAGE_PCT}% minimum geographical risk-data coverage threshold."
            )

        fastest_pool = [c for c in feasible if c.get("travel_time_min") is not None]
        fastest_r = _pick_by(lambda c: (c["travel_time_min"], c.get("route_risk") or 100.0), pool=fastest_pool)

        cheapest_pool = [c for c in feasible if c.get("total_cost_lkr") is not None]
        cheapest_r = _pick_by(lambda c: (c["total_cost_lkr"], c.get("travel_time_min") or 99999.0), pool=cheapest_pool)

        shortest_r = _pick_by(lambda c: (c.get("distance_km") or 99999.0, c.get("route_risk") or 100.0))
        min_tr_r = _pick_by(lambda c: (c.get("transfers", 99), c.get("travel_time_min") or 99999.0))

        categories = {
            "best_balanced": best_bal.get("route_id") if best_bal else None,
            "safest_eligible": safest_elig.get("route_id") if safest_elig else None,
            "fastest": fastest_r.get("route_id") if fastest_r else None,
            "cheapest": cheapest_r.get("route_id") if cheapest_r else None,
            "shortest": shortest_r.get("route_id") if shortest_r else None,
            "min_transfer": min_tr_r.get("route_id") if min_tr_r else None,
        }

        return {
            "status": "OPTIMAL",
            "optimization_preference": canonical_profile,
            "preference_rationale": profile_rationale,
            "weights_used": weights,
            "normalization_ranges": norm_ranges,
            "pareto_note": (
                "Pareto filtering identifies trade-off-efficient non-dominated routes; "
                "weighted scoring then ranks them according to the selected preference profile."
            ),
            "pareto_front_ids": pareto_ids,
            "recommended_route": recommended,
            "ranked_routes": feasible,
            "infeasible_routes": infeasible,
            "recommendation_categories": categories,
            "safest_withheld_reason": safest_withheld_reason,
            "feasibility_diagnostics": feas_diag,
            "scope_and_assumptions": self.env_service.get_scope_and_assumptions(),
        }


best_route_selector = BestRouteSelector()
