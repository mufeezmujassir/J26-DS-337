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
        import os
        from datetime import datetime, timezone
        from app.services.rail_graph_loader import rail_graph_loader
        from app.services.bus_graph_loader import bus_graph_loader
        from app.services.road_distance_service import road_distance_service
        from app.services.transfer_loader import build_transfers
        from app.services.graph import Node, Edge, GraphMode

        ds_ts: Dict[str, str] = {}
        for lbl, loader_obj in (("rail_csv", rail_graph_loader), ("bus_csv", bus_graph_loader), ("road_csv", road_distance_service)):
            p = getattr(loader_obj, "csv_path", None) or getattr(loader_obj, "fares_path", None)
            if p and os.path.exists(p):
                ds_ts[lbl] = datetime.fromtimestamp(os.path.getmtime(p), tz=timezone.utc).isoformat()

        fb = MultimodalGraph(
            graph_source="LOCAL_CSV_FALLBACK",
            data_version="local-csv-v1",
            dataset_timestamps=ds_ts,
        )
        rail_graph_loader.load_into_graph(fb)
        bus_graph_loader.load_into_graph(fb)

        # Load inter-city road/car edges from empirical Sri Lanka road distance matrix
        road_distance_service._ensure_loaded()
        for city_k, (clat, clon) in road_distance_service._hub_coords.items():
            nid = f"ROAD_HUB_{city_k.upper().replace(' ', '_')}"
            if nid not in fb.nodes:
                fb.add_node(Node(node_id=nid, lat=clat, lon=clon, properties={"node_type": "road_hub", "name": city_k.title()}))
        for (c1, c2), (dkm, dmin) in road_distance_service._pairs.items():
            if dkm > 90.0:
                continue
            n1 = f"ROAD_HUB_{c1.upper().replace(' ', '_')}"
            n2 = f"ROAD_HUB_{c2.upper().replace(' ', '_')}"
            if n1 in fb.nodes and n2 in fb.nodes:
                # ~26.27 LKR/km (Petrol 92 @ 394 LKR/L, 15 km/L)
                fuel_lkr = round((dkm / 15.0) * 394.0, 2)
                fb.add_edge(Edge(
                    from_node=n1,
                    to_node=n2,
                    mode=GraphMode.CAR,
                    attributes={
                        "distance_km": round(dkm, 2),
                        "travel_time_min": round(dmin, 1),
                        "cost_lkr": fuel_lkr,
                        "source_dataset": "sri_lanka_island_wide_distances.csv",
                        "is_estimated": True,
                        "label": f"Car/Road ({c1.title()} -> {c2.title()})",
                    },
                ))

        build_transfers(fb)

        # Bridge ROAD_HUB_* nodes to nearest bus/rail stop within 5.0 km so road hubs form one connected component
        from app.services.spatial import haversine_km
        transit_nodes = [
            n for nid, n in fb.nodes.items()
            if not nid.startswith("ROAD_HUB_") and n.lat is not None and n.lon is not None
        ]
        for nid, node in list(fb.nodes.items()):
            if not nid.startswith("ROAD_HUB_") or node.lat is None or node.lon is None:
                continue
            best_t = None
            best_d = 5.01
            for tn in transit_nodes:
                d_km = haversine_km(node.lat, node.lon, tn.lat, tn.lon)
                if d_km < best_d:
                    best_d = d_km
                    best_t = tn
            if best_t is not None:
                w_min = round((best_d / 4.5) * 60.0, 1)
                fb.add_edge(Edge(
                    from_node=nid,
                    to_node=best_t.node_id,
                    mode=GraphMode.WALKING,
                    directed=False,
                    attributes={
                        "distance_km": round(best_d, 2),
                        "travel_time_min": max(1.0, w_min),
                        "cost_lkr": 0.0,
                        "transfer_type": "road_hub_to_transit",
                        "is_estimated": True,
                    },
                ))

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
        source="local_dijkstra",
        graph_source=getattr(graph, "graph_source", "CUSTOM"),
        graph_metadata=graph.get_metadata() if hasattr(graph, "get_metadata") else {},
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

    allowed = set(m.lower().strip() for m in payload.allowed_modes) if payload.allowed_modes else None
    excluded = set(m.lower().strip() for m in payload.excluded_modes) if payload.excluded_modes else None
    eff_modes = (allowed - excluded) if (allowed and excluded) else allowed

    # Priority 1: For car/road-only requests, build exact PostGIS corridor road graph via GiST spatial index
    active_graph = graph
    if eff_modes and eff_modes.issubset({"car", "road", "driving"}) and getattr(graph, "graph_source", "") != "POSTGIS_DATABASE":
        try:
            from app.services.postgis_road_router import postgis_road_router
            pg_graph, pg_diag = postgis_road_router.build_corridor_graph(s_lat, s_lon, e_lat, e_lon, buffer_deg=0.06)
            if pg_graph is not None and pg_graph.nodes:
                pg_o, _ = find_nearest_routable_node(pg_graph, lat=s_lat, lon=s_lon, direction="outgoing", max_radius_km=10.0, allowed_modes=eff_modes)
                pg_d, _ = find_nearest_routable_node(pg_graph, lat=e_lat, lon=e_lon, direction="incoming", max_radius_km=10.0, allowed_modes=eff_modes)
                if pg_o is not None and pg_d is not None and pg_o != pg_d:
                    active_graph = pg_graph
        except Exception as pg_exc:
            logger.warning(f"PostGIS corridor routing unavailable, keeping {graph.graph_source}: {pg_exc}")

    origin_node, _ = find_nearest_routable_node(active_graph, lat=s_lat, lon=s_lon, direction="outgoing", max_radius_km=35.0, allowed_modes=eff_modes)
    dest_node, _ = find_nearest_routable_node(active_graph, lat=e_lat, lon=e_lon, direction="incoming", max_radius_km=35.0, allowed_modes=eff_modes)
    if origin_node is None or dest_node is None:
        raise HTTPException(status_code=422, detail="Origin or destination is outside graph coverage area (35 km).")

    # Resolve optional intermediate stopover waypoints
    stopover_meta: List[Dict[str, Any]] = []
    waypoint_nodes: List[str] = [origin_node]
    for idx_s, st in enumerate(payload.stopovers or []):
        st_name = st.name if hasattr(st, "name") else str(st)
        st_lat = getattr(st, "latitude", None) if hasattr(st, "latitude") else None
        st_lon = getattr(st, "longitude", None) if hasattr(st, "longitude") else None
        if st_lat is None or st_lon is None:
            st_lat, st_lon, resolved_lbl = geocoder.resolve(st_name, allow_network=True)
            st_name = resolved_lbl or st_name
        if st_lat is None or st_lon is None:
            raise HTTPException(status_code=422, detail=f"Could not resolve stopover '{st_name}'.")
        st_node, _ = find_nearest_routable_node(active_graph, lat=st_lat, lon=st_lon, direction="outgoing", max_radius_km=35.0, allowed_modes=eff_modes)
        if st_node is None:
            raise HTTPException(status_code=422, detail=f"Stopover '{st_name}' is outside graph coverage area (35 km).")
        waypoint_nodes.append(st_node)
        stopover_meta.append({"order": idx_s + 1, "name": st_name, "lat": st_lat, "lon": st_lon, "node_id": st_node})
    waypoint_nodes.append(dest_node)

    def _edge_to_seg(e: Any) -> Dict[str, Any]:
        fn = active_graph.get_node(e.from_node)
        tn = active_graph.get_node(e.to_node)
        return {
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
        }

    t_date = None
    if payload.travel_date:
        try:
            t_date = dt_date.fromisoformat(payload.travel_date[:10])
        except Exception:
            t_date = None

    def _reprice_segments_in_place(segs_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Applies shared official SLR Gazette & NTC tariffs to Sri Lanka transit segments."""
        has_sl_transit = any(
            str(s.get("from_node", "")).startswith(("rail_", "bus_"))
            or str(s.get("to_node", "")).startswith(("rail_", "bus_"))
            or str(s.get("mode", "")).lower() in ("rail", "bus")
            for s in segs_list
        )
        if not has_sl_transit or not segs_list:
            return segs_list
        try:
            from app.services.rail_graph_loader import reprice_transit_segments_with_official_tariffs
            repriced_fares, _ = reprice_transit_segments_with_official_tariffs(segs_list)
            out: List[Dict[str, Any]] = []
            for seg_d, rf in zip(segs_list, repriced_fares):
                sc = dict(seg_d)
                m_low = str(sc.get("mode", "")).lower()
                if m_low in ("rail", "bus", "walking", "transfer", "bike"):
                    sc["fare_lkr"] = rf
                out.append(sc)
            return out
        except Exception:
            return segs_list

    candidates_raw: List[Dict[str, Any]] = []
    for obj in ("shortest", "fastest", "cheapest", "slower", "scenic", "safety", "min_transfer"):
        try:
            d_router = DijkstraRouter(
                active_graph,
                objective=obj,
                allowed_modes=eff_modes,
                departure_time=payload.departure_time,
                travel_date=t_date,
            )
            all_nodes: List[str] = []
            segs: List[Dict[str, Any]] = []
            leg_ok = True
            for leg_i in range(len(waypoint_nodes) - 1):
                u_n, v_n = waypoint_nodes[leg_i], waypoint_nodes[leg_i + 1]
                if u_n == v_n:
                    continue
                res = d_router.route(u_n, v_n)
                if not all_nodes:
                    all_nodes.extend(res.nodes)
                else:
                    all_nodes.extend(res.nodes[1:])
                segs.extend(_edge_to_seg(e) for e in res.edges)
            if not segs:
                leg_ok = False
            if leg_ok:
                candidates_raw.append({
                    "route_id": f"dijkstra_{obj}",
                    "route_name": f"{obj.replace('_', ' ').title()} Dijkstra Baseline",
                    "source_algorithm": "DIJKSTRA",
                    "nodes": all_nodes,
                    "segments": _reprice_segments_in_place(segs),
                })
        except Exception:
            continue

    if not stopover_meta:
        try:
            ragro_res = RAGROOptimizer(
                active_graph,
                config=RAGROConfig(
                    population_size=16,
                    max_generations=12,
                    max_detour_ratio=payload.max_detour_ratio,
                    max_budget_lkr=payload.max_budget_lkr,
                    max_duration_min=payload.max_duration_min,
                    max_transfers=payload.max_transfers,
                    max_walking_km=payload.max_walking_km,
                    max_acceptable_risk=payload.max_acceptable_risk,
                    max_acceptable_segment_risk=payload.max_acceptable_segment_risk,
                ),
                allowed_modes=eff_modes,
            ).optimize(origin_node, dest_node)

            def _chrom_to_segs(chrom_obj: Any) -> List[Dict[str, Any]]:
                raw_segs = []
                for s in chrom_obj.segments:
                    fn = active_graph.get_node(s.from_node)
                    tn = active_graph.get_node(s.to_node)
                    m_low = str(s.mode or "").lower()
                    raw_segs.append({
                        "from_node": s.from_node,
                        "to_node": s.to_node,
                        "from_name": (fn.properties.get("name") if fn else None) or s.from_node,
                        "to_name": (tn.properties.get("name") if tn else None) or s.to_node,
                        "mode": "walking" if m_low == "transfer" else m_low,
                        "distance_km": s.distance_km,
                        "travel_time_min": s.travel_time_min,
                        "fare_lkr": s.cost_lkr,
                        "coords": [[pt[0], pt[1]] for pt in s.coordinates],
                    })
                return _reprice_segments_in_place(raw_segs)

            rec_chrom = ragro_res.get("recommended_lowest_risk_route")
            if rec_chrom:
                candidates_raw.append({
                    "route_id": "ragro_optimized",
                    "route_name": "RAGRO Risk-Aware Optimized Route",
                    "source_algorithm": "RAGRO",
                    "nodes": list(rec_chrom.nodes),
                    "segments": _chrom_to_segs(rec_chrom),
                })

            for idx_c, chrom in enumerate(ragro_res.get("distinct_alternatives", [])):
                candidates_raw.append({
                    "route_id": f"ragro_alt_{idx_c + 1}",
                    "route_name": f"RAGRO Optimized Route #{idx_c + 1}",
                    "source_algorithm": "RAGRO",
                    "nodes": list(chrom.nodes),
                    "segments": _chrom_to_segs(chrom),
                })
        except Exception:
            pass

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
        max_acceptable_risk=payload.max_acceptable_risk,
        max_acceptable_segment_risk=payload.max_acceptable_segment_risk,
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

    scenic_places: List[Dict[str, Any]] = []
    if payload.include_scenic_stopovers:
        try:
            from app.services.scenic_service import scenic_service
            rec_route = sel.get("recommended_route") or (sel["ranked_routes"][0] if sel.get("ranked_routes") else None)
            route_pts: List[tuple] = []
            if rec_route:
                for seg in rec_route.get("segments", []):
                    for pt in seg.get("coords", []):
                        if len(pt) >= 2:
                            route_pts.append((float(pt[0]), float(pt[1])))
            if not route_pts:
                route_pts = [(s_lat, s_lon), (e_lat, e_lon)]
            raw_scenic = scenic_service.find_scenic_places_along_nodes(
                route_pts,
                corridor_radius_km=payload.scenic_corridor_radius_km,
            )
            for sp in raw_scenic[:10]:
                detour_km = round(float(sp.get("distance_km", 0.0)) * 2.0, 2)
                extra_travel_min = round((detour_km / 30.0) * 60.0, 1)
                cat = str(sp.get("category", "")).lower()
                visit_min = 45 if ("waterfall" in cat or "reserve" in cat or "peak" in cat) else 30
                scenic_places.append({
                    **sp,
                    "detour_distance_km": detour_km,
                    "estimated_extra_travel_min": extra_travel_min,
                    "recommended_visit_duration_min": visit_min,
                })
        except Exception as e:
            logger.warning(f"Scenic stopover enrichment skipped: {e}")

    telemetry_status = {
        "weather_telemetry": "OpenWeatherMap + Station Climatology Fallback",
        "flood_telemetry": "GloFAS Live / GDACS Alerts (Google Flood Hub when configured)",
        "official_warnings": "DMC / NBRO / Met Bulletins (WarningService)",
        "dmc_cap_flood_feed": "NOT_INTEGRATED",
        "live_traffic_feed": "NOT_INTEGRATED",
        "road_condition_and_accidents": "NOT_INTEGRATED",
    }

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
        "stopovers": stopover_meta,
        "scenic_places": scenic_places,
        "telemetry_and_coverage_status": telemetry_status,
        "graph_source": getattr(active_graph, "graph_source", "CUSTOM"),
        "graph_metadata": active_graph.get_metadata() if hasattr(active_graph, "get_metadata") else {},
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
