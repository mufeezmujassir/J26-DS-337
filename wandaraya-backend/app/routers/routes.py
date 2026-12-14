import logging
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.schemas.route import (
    DijkstraRouteRequest,
    DijkstraRouteResponse,
    RouteEdgeResponse,
    BestRouteSelectionRequest,
    BestRouteSelectionResponse,
    RouteChatRequest,
)
from app.services.graph import MultimodalGraph
from app.services.graph_builder import graph_builder
from app.services.dijkstra import DijkstraRouter
from app.services.spatial import find_nearest_routable_node

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Routes"])

async def get_db_session():
    async with AsyncSessionLocal() as session:
        yield session

_LOCAL_FALLBACK_GRAPH: Optional[MultimodalGraph] = None


async def get_multimodal_graph(session: AsyncSession = Depends(get_db_session)) -> MultimodalGraph:
    """
    Returns the multimodal graph instance.
    Cached in-memory by graph_builder, with automatic local CSV transit graph fallback
    if PostgreSQL/PostGIS is unreachable or running under ProactorEventLoop.
    """
    global _LOCAL_FALLBACK_GRAPH
    g = await graph_builder.build(session, force_reload=False)
    if g.nodes:
        return g
    if _LOCAL_FALLBACK_GRAPH is None or not _LOCAL_FALLBACK_GRAPH.nodes:
        from app.services.rail_graph_loader import rail_graph_loader
        from app.services.bus_graph_loader import bus_graph_loader
        from app.services.transfer_loader import build_transfers
        fb = MultimodalGraph()
        rail_graph_loader.load_into_graph(fb)
        bus_graph_loader.load_into_graph(fb)
        build_transfers(fb)
        _LOCAL_FALLBACK_GRAPH = fb
    return _LOCAL_FALLBACK_GRAPH

@router.post("/routes/dijkstra", response_model=DijkstraRouteResponse)
@router.post("/api/routes/dijkstra", response_model=DijkstraRouteResponse, include_in_schema=False)
async def calculate_dijkstra_route(
    payload: DijkstraRouteRequest,
    graph: MultimodalGraph = Depends(get_multimodal_graph)
) -> DijkstraRouteResponse:
    """
    Calculates the shortest multimodal route using the local Dijkstra baseline.
    Maps geographic coordinates to nearest routable graph nodes using Haversine distance.
    Returns ordered path, mode sequences, transfers count, and distance metadata.
    """
    # 1. Validate request parameters
    has_origin_coord = payload.origin is not None
    has_origin_id = bool(payload.origin_node_id and payload.origin_node_id.strip())
    if not has_origin_coord and not has_origin_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Either origin coordinates or origin_node_id must be provided."
        )

    has_dest_coord = payload.destination is not None
    has_dest_id = bool(payload.destination_node_id and payload.destination_node_id.strip())
    if not has_dest_coord and not has_dest_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Either destination coordinates or destination_node_id must be provided."
        )

    # 2. Check graph availability
    if not graph.nodes:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Transport graph is empty or not yet loaded from data sources."
        )

    # 3. Resolve origin node
    origin_node = None
    if has_origin_id:
        if payload.origin_node_id in graph.nodes:
            origin_node = payload.origin_node_id
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Origin node '{payload.origin_node_id}' does not exist in graph."
            )
    else:
        origin_node, dist_km = find_nearest_routable_node(
            graph,
            lat=payload.origin.latitude,
            lon=payload.origin.longitude,
            direction="outgoing",
            max_radius_km=payload.max_snap_distance_km
        )
        if origin_node is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Origin location ({payload.origin.latitude}, {payload.origin.longitude}) "
                       f"is outside graph coverage area (no connected node within {payload.max_snap_distance_km} km)."
            )

    # 4. Resolve destination node
    dest_node = None
    if has_dest_id:
        if payload.destination_node_id in graph.nodes:
            dest_node = payload.destination_node_id
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Destination node '{payload.destination_node_id}' does not exist in graph."
            )
    else:
        dest_node, dist_km = find_nearest_routable_node(
            graph,
            lat=payload.destination.latitude,
            lon=payload.destination.longitude,
            direction="incoming",
            max_radius_km=payload.max_snap_distance_km
        )
        if dest_node is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Destination location ({payload.destination.latitude}, {payload.destination.longitude}) "
                       f"is outside graph coverage area (no connected node within {payload.max_snap_distance_km} km)."
            )

    # 5. Run Dijkstra routing
    try:
        router = DijkstraRouter(graph, objective=payload.objective, allowed_modes=payload.allowed_modes)
        result = router.route(origin_node, dest_node)
    except ValueError as e:
        err_msg = str(e)
        if "unreachable" in err_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Destination node '{dest_node}' is unreachable from origin node '{origin_node}'."
            )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Routing error: {err_msg}"
        )
    except Exception as e:
        logger.error(f"Unexpected routing failure: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while calculating the route."
        )

    # 6. Environmental risk assessment along route coordinates
    env_assessment = None
    route_coords = [
        (graph.get_node(n).lat, graph.get_node(n).lon)
        for n in result.nodes
        if graph.get_node(n) and graph.get_node(n).lat is not None and graph.get_node(n).lon is not None
    ]
    if route_coords:
        try:
            from app.services.environmental_risk_service import environmental_risk_service
            from app.services.warning_service import warning_service
            assessment = environmental_risk_service.assess_route(route_coords, route_id=f"{origin_node}->{dest_node}")
            env_assessment = assessment.to_dict()
            ls_w = warning_service.check_official_landslide_warnings(route_coords)
            met_w = warning_service.check_official_weather_warnings(route_coords)
            env_assessment["landslide_warning_status"] = ls_w.warning_status
            env_assessment["weather_warning_status"] = met_w.warning_status
            env_assessment["active_warnings"] = [w.to_dict() for w in (ls_w.active_warnings + met_w.active_warnings)]
        except Exception as e:
            logger.warning(f"Environmental risk assessment failed: {e}")

    # 7. Format and return response
    return DijkstraRouteResponse(
        origin_node=origin_node,
        destination_node=dest_node,
        total_distance_km=result.total_distance_km,
        nodes=result.nodes,
        nodes_count=result.node_count,
        edges_count=result.edge_count,
        modes_used=result.modes_used,
        mode_sequence=result.mode_sequence,
        mode_changes_count=result.mode_changes_count,
        transfers_count=result.transfers_count,
        transfer_locations=result.transfer_locations,
        total_travel_time_min=result.total_travel_time_min,
        travel_time_complete=result.travel_time_complete,
        known_travel_time_min=result.known_travel_time_min,
        total_waiting_time_min=result.total_waiting_time_min,
        total_transfer_time_min=result.total_transfer_time_min,
        total_journey_time_min=result.total_journey_time_min,
        journey_time_complete=result.journey_time_complete,
        is_travel_time_estimated=result.is_travel_time_estimated,
        total_cost_lkr=result.total_cost_lkr,
        cost_complete=result.cost_complete,
        known_cost_lkr=result.known_cost_lkr,
        is_cost_estimated=result.is_cost_estimated,
        objective=result.objective,
        optimized_weight=result.optimized_weight,
        warnings=result.warnings,
        edges=[
            RouteEdgeResponse(
                from_node=e.from_node,
                to_node=e.to_node,
                mode=e.mode.value if hasattr(e.mode, "value") else str(e.mode),
                distance_km=e.attributes.get("distance_km"),
                travel_time_min=e.attributes.get("travel_time_min"),
                cost_lkr=e.attributes.get("cost_lkr"),
                waiting_time_min=e.attributes.get("waiting_time_min"),
                transfer_time_min=e.attributes.get("transfer_time_min"),
                transfer_type=e.attributes.get("transfer_type"),
                source_id=e.attributes.get("source_id"),
                source_dataset=e.attributes.get("source_dataset"),
                is_estimated=e.attributes.get("is_estimated", False)
            )
            for e in result.edges
        ],
        environmental_assessment=env_assessment,
        source="local_dijkstra"
    )


@router.post("/routes/best-select", response_model=BestRouteSelectionResponse)
@router.post("/api/routes/best-select", response_model=BestRouteSelectionResponse, include_in_schema=False)
async def select_best_multimodal_route(
    payload: BestRouteSelectionRequest,
    graph: MultimodalGraph = Depends(get_multimodal_graph),
) -> Dict[str, Any]:
    """
    Executes the full Risk-Aware Multi-Objective Best Route Selection Model
    over the multimodal transport graph (Dijkstra baselines + RAGRO + Feasibility +
    Min-Max Normalization + Pareto Filtering + Preference Ranking + Explanations).
    """
    from datetime import date as dt_date
    from app.services.island_geocoder import geocoder
    from app.services.best_route_selector import (
        best_route_selector,
        RouteSelectionPreferences,
        SafetyPreferences,
    )
    from app.services.ragro import RAGROConfig, RAGROOptimizer

    if payload.origin_coord:
        s_lat, s_lon, s_lbl = payload.origin_coord.latitude, payload.origin_coord.longitude, payload.origin
    else:
        s_lat, s_lon, s_lbl = geocoder.resolve(payload.origin, allow_network=True)
        if s_lat is None or s_lon is None:
            raise HTTPException(status_code=422, detail=f"Could not resolve origin '{payload.origin}'.")

    if payload.destination_coord:
        e_lat, e_lon, e_lbl = payload.destination_coord.latitude, payload.destination_coord.longitude, payload.destination
    else:
        e_lat, e_lon, e_lbl = geocoder.resolve(payload.destination, allow_network=True)
        if e_lat is None or e_lon is None:
            raise HTTPException(status_code=422, detail=f"Could not resolve destination '{payload.destination}'.")

    if not graph.nodes:
        raise HTTPException(status_code=503, detail="Transport graph is empty or not yet loaded.")

    origin_node, _ = find_nearest_routable_node(graph, lat=s_lat, lon=s_lon, direction="outgoing", max_radius_km=35.0)
    dest_node, _ = find_nearest_routable_node(graph, lat=e_lat, lon=e_lon, direction="incoming", max_radius_km=35.0)
    if origin_node is None or dest_node is None:
        raise HTTPException(status_code=422, detail="Origin or destination is outside graph coverage area (35 km).")

    allowed = set(m.lower().strip() for m in payload.allowed_modes) if payload.allowed_modes else None
    excluded = set(m.lower().strip() for m in payload.excluded_modes) if payload.excluded_modes else None
    eff_modes = (allowed - excluded) if (allowed and excluded) else allowed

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
            config=RAGROConfig(population_size=16, max_generations=12, max_detour_ratio=payload.max_detour_ratio),
            allowed_modes=eff_modes,
        ).optimize(origin_node, dest_node)
        for idx_c, chrom in enumerate(ragro_res.get("distinct_alternatives", [])):
            segs = []
            for s in chrom.segments:
                segs.append({
                    "from_node": s.from_node,
                    "to_node": s.to_node,
                    "from_name": s.from_node,
                    "to_name": s.to_node,
                    "mode": s.mode,
                    "distance_km": s.distance_km,
                    "travel_time_min": s.travel_time_min,
                    "fare_lkr": s.cost_lkr,
                    "coords": [[pt[0], pt[1]] for pt in s.coordinates],
                })
            candidates_raw.append({
                "route_id": f"ragro_alt_{idx_c + 1}",
                "route_name": f"RAGRO Optimized Route #{idx_c + 1}",
                "source_algorithm": "RAGRO",
                "nodes": chrom.nodes,
                "segments": segs,
            })
    except Exception:
        pass

    t_date = None
    if payload.travel_date:
        try:
            t_date = dt_date.fromisoformat(payload.travel_date[:10])
        except Exception:
            t_date = None

    prefs = RouteSelectionPreferences(
        optimization_preference=payload.optimization_preference,
        custom_weights=payload.custom_weights.model_dump() if payload.custom_weights else None,
        travel_date=t_date,
        departure_time=payload.departure_time,
        num_travellers=payload.num_travellers,
        max_budget_lkr=payload.max_budget_lkr,
        max_duration_min=payload.max_duration_min,
        max_walking_km=payload.max_walking_km,
        max_transfers=payload.max_transfers,
        max_detour_ratio=payload.max_detour_ratio,
        allowed_modes=allowed,
        excluded_modes=excluded,
        safety_preferences=SafetyPreferences(
            prioritize_low_risk=payload.safety_preferences.prioritize_low_risk,
            avoid_high_susceptibility=payload.safety_preferences.avoid_high_susceptibility,
            avoid_known_hazards=payload.safety_preferences.avoid_known_hazards,
            prefer_high_risk_coverage=payload.safety_preferences.prefer_high_risk_coverage,
        ),
    )
    sel = best_route_selector.select_best_routes(candidates_raw, prefs)
    return {
        "status": sel["status"],
        "origin": {"name": s_lbl or payload.origin, "lat": s_lat, "lon": s_lon},
        "destination": {"name": e_lbl or payload.destination, "lat": e_lat, "lon": e_lon},
        "optimization_preference": sel["optimization_preference"],
        "preference_rationale": sel["preference_rationale"],
        "weights_used": sel["weights_used"],
        "recommended_route": sel["recommended_route"],
        "ranked_routes": sel["ranked_routes"],
        "infeasible_routes": sel["infeasible_routes"],
        "pareto_front_ids": sel["pareto_front_ids"],
        "recommendation_categories": sel["recommendation_categories"],
        "safest_withheld_reason": sel["safest_withheld_reason"],
        "feasibility_diagnostics": sel["feasibility_diagnostics"],
        "scope_and_assumptions": sel["scope_and_assumptions"],
    }


@router.post("/routes/chat")
async def chat_with_route_assistant(
    payload: RouteChatRequest,
    graph: MultimodalGraph = Depends(get_multimodal_graph),
) -> Dict[str, Any]:
    """Guided Q&A chatbot endpoint backed directly by BestRouteSelector."""
    from app.services.route_chat_service import route_chat_service

    async def _run_opt(best_req_dict: Dict[str, Any]) -> Dict[str, Any]:
        req_model = BestRouteSelectionRequest.model_validate(best_req_dict)
        return await select_best_multimodal_route(req_model, graph=graph)

    return await route_chat_service.handle_chat_turn(
        session_id=payload.session_id,
        message=payload.message,
        reset=payload.reset,
        optimizer_fn=_run_opt,
    )
