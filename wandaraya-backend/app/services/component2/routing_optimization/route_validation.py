import logging
import math
from typing import Dict, Any, List, Optional, Set

from app.schemas.route import RouteRequest, RouteResult
from app.services.route_api_client import RouteAPIClient
from app.services.island_geocoder import IslandGeocoder

logger = logging.getLogger(__name__)

class RouteValidationService:
    def __init__(self):
        self.api_client = RouteAPIClient()

    def validate_distance(self, local_distance_km: float, api_distance_km: float) -> Dict[str, Any]:
        """
        Reusable distance comparison function.
        Calculates absolute difference and percentage difference.
        """
        absolute_difference = abs(local_distance_km - api_distance_km)
        percentage_difference = None
        
        if local_distance_km > 0:
            percentage_difference = (absolute_difference / local_distance_km) * 100.0
            
        return {
            "local_distance": local_distance_km,
            "api_distance": api_distance_km,
            "absolute_difference": absolute_difference,
            "percentage_difference": percentage_difference
        }

    async def validate_route(self, request: RouteRequest, local_distance_km: Optional[float] = None, local_duration: Optional[float] = None) -> RouteResult:
        """
        Validates road-routing information using the Route API.
        Implements safe fallback to use local data if API is unavailable.
        DOES NOT modify the local database.
        """
        try:
            api_result = await self.api_client.get_route(request)
        except Exception as exc:
            logger.error(f"External Route API unhandled exception: {exc}")
            api_result = RouteResult(source="route_api_error")
        
        # Validating Distance
        if api_result.distance is not None and local_distance_km is not None:
            comparison = self.validate_distance(local_distance_km, api_result.distance)
            logger.info(f"Distance Validation: {comparison}")

        # Validating Travel Time
        if api_result.duration is not None and local_duration is not None:
            diff = abs(local_duration - api_result.duration)
            logger.info(f"Travel Time Validation: Local={local_duration}, API={api_result.duration}, Diff={diff}")
        elif local_duration is None:
            logger.info("Travel Time Validation: Local travel-time value unavailable.")
            
        # Geometry Validation
        if api_result.geometry:
            logger.info("Geometry Validation: Geometry successfully retrieved and parsed from API.")
            
        final_res = api_result
        if api_result.source in ["route_api_timeout", "route_api_error", "route_api_http_error", "route_api_invalid_response", "route_api_unavailable"]:
            logger.warning(f"Route API failed with source: {api_result.source}. Checking local data fallback.")
            if local_distance_km is not None:
                logger.info("Fallback: Reverting to local validated distance.")
                return RouteResult(
                    distance=local_distance_km,
                    duration=local_duration,
                    geometry=None, # Missing geometry fallback usually requires a PostGIS ST_AsGeoJSON call outside this scope
                    source="local_database_fallback"
                )
            else:
                logger.error("Fallback: Local distance data unavailable. Returning error state.")
        
        return api_result

    @staticmethod
    def validate_route_structure(
        graph: Any,
        nodes: List[str],
        edges: List[Any],
        allowed_modes: Optional[Set[str]] = None,
        max_budget_lkr: Optional[float] = None,
        max_duration_min: Optional[float] = None,
        max_transfers: Optional[int] = None,
        max_detour_ratio: Optional[float] = None,
        baseline_distance_km: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Validates route connectivity, geometry/coordinates, edge existence, mode compatibility,
        distance/time/cost sanity, transfer feasibility, and hard user constraints.
        """
        errors: List[str] = []
        warnings: List[str] = []

        if not nodes:
            return {"is_valid": False, "is_feasible": False, "errors": ["Empty node sequence"], "warnings": []}

        # 1. Node existence & coordinate validity
        for nid in nodes:
            node = graph.get_node(nid) if hasattr(graph, "get_node") else None
            if node is None:
                errors.append(f"Missing node '{nid}' in graph")
                continue
            ok, reason = IslandGeocoder.validate_coordinates(node.lat, node.lon)
            if not ok:
                errors.append(f"Invalid geometry at node '{nid}': {reason}")

        # 2. Connectivity, edge existence, mode compatibility, and metric sanity
        if len(nodes) > 1 and len(edges) != len(nodes) - 1:
            errors.append(f"Disconnected path: {len(nodes)} nodes require {len(nodes) - 1} edges, got {len(edges)}")

        total_dist = 0.0
        total_time = 0.0
        total_cost = 0.0
        transfers = 0
        prev_mode = None

        norm_allowed = {m.lower().strip() for m in allowed_modes} if allowed_modes else None

        for idx, edge in enumerate(edges):
            u = getattr(edge, "from_node", None)
            v = getattr(edge, "to_node", None)
            if idx < len(nodes) - 1 and (u != nodes[idx] or v != nodes[idx + 1]):
                errors.append(f"Disconnected edge at step {idx}: expected {nodes[idx]}->{nodes[idx + 1]}, got {u}->{v}")

            if hasattr(graph, "get_edges") and u and v:
                existing = graph.get_edges(u, v)
                if not existing:
                    errors.append(f"Edge {u}->{v} does not exist in graph")

            mode_val = edge.mode.value if hasattr(edge.mode, "value") else str(edge.mode)
            if norm_allowed is not None and mode_val.lower() not in norm_allowed and mode_val.lower() not in ("walking", "transfer"):
                errors.append(f"Incompatible mode '{mode_val}' on edge {u}->{v}")

            attrs = getattr(edge, "attributes", {}) or {}
            if attrs.get("is_closed") is True:
                errors.append(f"Edge {u}->{v} is authoritatively closed")

            d = attrs.get("distance_km")
            t = attrs.get("travel_time_min")
            c = attrs.get("cost_lkr")
            if d is not None:
                if not math.isfinite(float(d)) or float(d) < 0:
                    errors.append(f"Invalid distance on {u}->{v}: {d}")
                else:
                    total_dist += float(d)
                    if mode_val.lower() in ("walking", "transfer") and float(d) > 3.0:
                        errors.append(f"Impossible walking transfer distance ({d} km) on {u}->{v}")
            if t is not None:
                if not math.isfinite(float(t)) or float(t) < 0:
                    errors.append(f"Invalid travel time on {u}->{v}: {t}")
                else:
                    total_time += float(t)
            if c is not None:
                if not math.isfinite(float(c)) or float(c) < 0:
                    errors.append(f"Invalid cost on {u}->{v}: {c}")
                else:
                    total_cost += float(c)

            if prev_mode is not None and mode_val != prev_mode and mode_val.lower() not in ("walking", "transfer"):
                transfers += 1
            if mode_val.lower() not in ("walking", "transfer"):
                prev_mode = mode_val

        # 3. Hard constraint & detour checks
        constraint_violations: List[str] = []
        if max_budget_lkr is not None and total_cost > max_budget_lkr:
            constraint_violations.append(f"Cost LKR {total_cost:.2f} exceeds budget LKR {max_budget_lkr:.2f}")
        if max_duration_min is not None and total_time > max_duration_min:
            constraint_violations.append(f"Duration {total_time:.1f} min exceeds limit {max_duration_min:.1f} min")
        if max_transfers is not None and transfers > max_transfers:
            constraint_violations.append(f"Transfers {transfers} exceeds max {max_transfers}")
        if max_detour_ratio is not None and baseline_distance_km and baseline_distance_km > 0:
            if (total_dist / baseline_distance_km) > max_detour_ratio:
                constraint_violations.append(f"Detour ratio {total_dist / baseline_distance_km:.2f} exceeds {max_detour_ratio:.2f}")

        is_valid = len(errors) == 0
        is_feasible = is_valid and len(constraint_violations) == 0
        return {
            "is_valid": is_valid,
            "is_feasible": is_feasible,
            "errors": errors,
            "constraint_violations": constraint_violations,
            "warnings": warnings,
            "summary": {
                "total_distance_km": round(total_dist, 3),
                "total_travel_time_min": round(total_time, 2),
                "total_cost_lkr": round(total_cost, 2),
                "transfers": transfers,
            },
        }
