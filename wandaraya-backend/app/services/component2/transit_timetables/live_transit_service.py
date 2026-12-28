"""
Live Vehicle Tracking Engine, Real-Time ETA Service, and Non-Destructive
Multimodal Graph Overlay + Route Reoptimization for WANDARAYA Component 2.
==========================================================================
"""

from __future__ import annotations

import copy
import logging
import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from app.schemas.transit import (
    LiveRouteRecalculateRequest,
    TrainStatus,
    TransitDisruption,
    TransitProvider,
    TransitStopArrival,
    TransitVehiclePosition,
    VehicleStatus,
)
from app.services.best_route_selector import (
    RouteSelectionPreferences,
    SafetyPreferences,
    best_route_selector,
)
from app.services.dijkstra import DijkstraRouter
from app.services.graph import Edge, GraphMode, MultimodalGraph
from app.services.island_geocoder import IslandGeocoder, geocoder
from app.services.ragro import RAGROConfig, RAGROOptimizer
from app.services.spatial import find_nearest_routable_node, haversine_km
from app.services.transit_providers import (
    CentralProvinceBusAdapter,
    CommunityTrainStatusAdapter,
    LankaMetroTransitAdapter,
    NTCBusTrackingAdapter,
    SouthernProvinceBusAdapter,
    SriLankaRailwayAdapter,
    TransitProviderInterface,
)

logger = logging.getLogger(__name__)


class LiveTransitTrackingEngine:
    """
    Collects, validates, normalizes, and tracks vehicle positions across independent
    Sri Lankan transit providers with configurable freshness thresholds and zero fabrication.
    """

    def __init__(self, providers: Optional[List[TransitProviderInterface]] = None) -> None:
        self.providers: Dict[str, TransitProviderInterface] = {}
        default_list = providers or [
            LankaMetroTransitAdapter(),
            CentralProvinceBusAdapter(),
            SouthernProvinceBusAdapter(),
            NTCBusTrackingAdapter(),
            SriLankaRailwayAdapter(),
            CommunityTrainStatusAdapter(),
        ]
        for p in default_list:
            self.providers[p.provider_id] = p

        # Latest and historical vehicle positions keyed by vehicle_id
        self.latest_positions: Dict[str, TransitVehiclePosition] = {}
        self.position_history: Dict[str, List[TransitVehiclePosition]] = {}
        self.active_disruptions: Dict[str, TransitDisruption] = {}
        self.train_statuses: Dict[str, TrainStatus] = {}

    def get_providers_status(self) -> List[TransitProvider]:
        statuses: List[TransitProvider] = []
        for p in self.providers.values():
            try:
                statuses.append(p.get_provider_info())
            except Exception as exc:
                logger.warning(f"Provider status check failed for {p.provider_id}: {exc}")
        return statuses

    def _classify_vehicle_freshness(
        self,
        pos: TransitVehiclePosition,
        now_utc: datetime,
    ) -> TransitVehiclePosition:
        """Evaluates GPS validity and freshness against provider thresholds."""
        ok_coord, _ = IslandGeocoder.validate_coordinates(pos.latitude, pos.longitude)
        if not ok_coord:
            return pos.model_copy(
                update={
                    "latitude": None,
                    "longitude": None,
                    "service_status": VehicleStatus.UNKNOWN,
                    "confidence": "LOW",
                }
            )

        prov = self.providers.get(pos.provider_id)
        thresh = prov.freshness_threshold_sec if prov else 120
        obs = pos.observed_at or pos.received_at
        if obs.tzinfo is None:
            obs = obs.replace(tzinfo=timezone.utc)
        age_sec = max(0.0, (now_utc - obs).total_seconds())

        if age_sec > thresh * 5:
            return pos.model_copy(
                update={
                    "service_status": VehicleStatus.OFFLINE,
                    "source_type": "LAST_KNOWN_GPS" if pos.source_type == "LIVE_GPS" else pos.source_type,
                    "confidence": "LOW",
                }
            )
        if age_sec > thresh:
            return pos.model_copy(
                update={
                    "service_status": VehicleStatus.STALE,
                    "source_type": "LAST_KNOWN_GPS" if pos.source_type == "LIVE_GPS" else pos.source_type,
                    "confidence": "MODERATE",
                }
            )
        if pos.service_status == VehicleStatus.UNKNOWN:
            return pos.model_copy(update={"service_status": VehicleStatus.LIVE})
        return pos

    def ingest_vehicle_position(self, pos: TransitVehiclePosition, now_utc: Optional[datetime] = None) -> TransitVehiclePosition:
        now = now_utc or datetime.now(timezone.utc)
        normalized = self._classify_vehicle_freshness(pos, now)
        prev = self.latest_positions.get(normalized.vehicle_id)
        if prev and normalized.service_status == VehicleStatus.UNKNOWN and prev.latitude is not None:
            # Preserve last known position if new packet lost GPS fix
            normalized = normalized.model_copy(
                update={
                    "latitude": prev.latitude,
                    "longitude": prev.longitude,
                    "source_type": "LAST_KNOWN_GPS",
                    "service_status": VehicleStatus.STALE,
                }
            )
        # Deduplicate identical timestamp + coords
        hist = self.position_history.setdefault(normalized.vehicle_id, [])
        if not hist or hist[-1].observed_at != normalized.observed_at or hist[-1].latitude != normalized.latitude:
            hist.append(normalized)
            if len(hist) > 100:
                hist.pop(0)
        self.latest_positions[normalized.vehicle_id] = normalized
        return normalized

    def ingest_disruption(self, disruption: TransitDisruption) -> TransitDisruption:
        self.active_disruptions[disruption.disruption_id] = disruption
        return disruption

    def ingest_train_status(self, status: TrainStatus) -> TrainStatus:
        self.train_statuses[status.train_id] = status
        return status

    def clear_simulated_demo(self) -> None:
        self.latest_positions = {
            vid: v for vid, v in self.latest_positions.items() if v.source_type != "SIMULATED_DEMO"
        }
        self.active_disruptions = {
            did: d for did, d in self.active_disruptions.items() if not did.startswith("demo_")
        }
        self.train_statuses = {
            tid: t for tid, t in self.train_statuses.items() if t.source_type != "SIMULATED_DEMO"
        }

    def collect_live_updates(self, route_id: Optional[str] = None) -> List[TransitVehiclePosition]:
        """Polls all configured providers independently; unavailable ones never block others."""
        now = datetime.now(timezone.utc)
        for pid, prov in self.providers.items():
            try:
                vehicles = prov.fetch_live_vehicles(route_id=route_id)
                for v in vehicles:
                    self.ingest_vehicle_position(v, now_utc=now)
                disruptions = prov.fetch_delays_and_cancellations(route_id=route_id)
                for d in disruptions:
                    self.ingest_disruption(d)
            except Exception as exc:
                logger.warning(f"Provider {pid} poll isolated failure: {exc}")

        # Re-evaluate freshness of stored vehicles
        results: List[TransitVehiclePosition] = []
        for vid, pos in list(self.latest_positions.items()):
            updated = self._classify_vehicle_freshness(pos, now)
            self.latest_positions[vid] = updated
            if route_id is None or updated.route_id == route_id:
                results.append(updated)
        return results

    def get_vehicle(self, vehicle_id: str) -> Optional[TransitVehiclePosition]:
        if vehicle_id in self.latest_positions:
            return self._classify_vehicle_freshness(self.latest_positions[vehicle_id], datetime.now(timezone.utc))
        for prov in self.providers.values():
            try:
                v = prov.fetch_vehicle_details(vehicle_id)
                if v:
                    return self.ingest_vehicle_position(v)
            except Exception:
                continue
        return None

    def get_disruptions(self, route_id: Optional[str] = None) -> List[TransitDisruption]:
        self.collect_live_updates(route_id=route_id)
        return [
            d for d in self.active_disruptions.values()
            if route_id is None or d.route_id == route_id
        ]


class TransitETAService:
    """
    Calculates real-time and timetable-based ETAs for buses/metro-buses and trains.
    Uses railway-specific running status & station sequence for trains, and
    GPS/speed/delay geometry for buses.
    """

    @staticmethod
    def calculate_bus_eta(
        stop_id: str,
        stop_name: str,
        stop_lat: float,
        stop_lon: float,
        route_id: str,
        vehicle: Optional[TransitVehiclePosition] = None,
        delay_minutes: int = 0,
        scheduled_travel_min: float = 30.0,
        now_utc: Optional[datetime] = None,
    ) -> TransitStopArrival:
        now = now_utc or datetime.now(timezone.utc)
        scheduled_arr = now + timedelta(minutes=scheduled_travel_min)

        if vehicle and vehicle.latitude is not None and vehicle.longitude is not None and vehicle.service_status in (VehicleStatus.LIVE, VehicleStatus.DELAYED):
            rem_km = haversine_km(vehicle.latitude, vehicle.longitude, stop_lat, stop_lon)
            speed_kmh = float(vehicle.speed) if (vehicle.speed and vehicle.speed > 5.0) else 28.0
            eta_min = (rem_km / speed_kmh) * 60.0 + max(0, delay_minutes)
            obs = vehicle.observed_at or vehicle.received_at
            if obs.tzinfo is None:
                obs = obs.replace(tzinfo=timezone.utc)
            fresh_sec = round(max(0.0, (now - obs).total_seconds()), 1)
            return TransitStopArrival(
                stop_id=stop_id,
                stop_name=stop_name,
                route_id=route_id,
                trip_id=vehicle.trip_id,
                vehicle_id=vehicle.vehicle_id,
                mode=vehicle.mode,
                scheduled_arrival=scheduled_arr,
                estimated_arrival=now + timedelta(minutes=eta_min),
                delay_minutes=delay_minutes,
                remaining_distance_km=round(rem_km, 2),
                data_freshness_seconds=fresh_sec,
                source_type=vehicle.source_type,
                eta_confidence="HIGH" if vehicle.service_status == VehicleStatus.LIVE else "MODERATE",
                status="DELAYED" if delay_minutes > 0 else "ON_TIME",
            )

        # Timetable-based fallback (explicitly labeled)
        est_arr = scheduled_arr + timedelta(minutes=max(0, delay_minutes))
        return TransitStopArrival(
            stop_id=stop_id,
            stop_name=stop_name,
            route_id=route_id,
            vehicle_id=vehicle.vehicle_id if vehicle else None,
            mode=vehicle.mode if vehicle else "bus",
            scheduled_arrival=scheduled_arr,
            estimated_arrival=est_arr,
            delay_minutes=delay_minutes,
            remaining_distance_km=None,
            data_freshness_seconds=None,
            source_type="TIMETABLE_ESTIMATE",
            eta_confidence="LOW",
            status="DELAYED" if delay_minutes > 0 else "SCHEDULED",
        )

    @staticmethod
    def calculate_rail_eta(
        train_status: TrainStatus,
        remaining_stations: int = 1,
        remaining_distance_km: float = 15.0,
        scheduled_travel_min: float = 25.0,
        now_utc: Optional[datetime] = None,
    ) -> TrainStatus:
        """Railway-specific ETA using station sequence, track distance (~42 km/h avg), and running delay."""
        now = now_utc or datetime.now(timezone.utc)
        if train_status.is_cancelled:
            return train_status.model_copy(
                update={"running_status": "CANCELLED", "estimated_arrival": None}
            )
        sched = train_status.scheduled_arrival or (now + timedelta(minutes=scheduled_travel_min))
        rail_run_min = (remaining_distance_km / 42.0) * 60.0 + max(0, remaining_stations - 1) * 2.0
        delay_m = max(0, train_status.delay_minutes)
        est = max(sched + timedelta(minutes=delay_m), now + timedelta(minutes=rail_run_min + delay_m))
        return train_status.model_copy(
            update={
                "scheduled_arrival": sched,
                "estimated_arrival": est,
                "running_status": "DELAYED" if delay_m > 0 else "ON_TIME",
            }
        )


class LiveGraphOverlayService:
    """
    Applies non-destructive live transit disruptions (delays, cancellations, missed
    connections) as a dynamic overlay over `MultimodalGraph` without altering static
    graph edges or environmental safety risk scores.
    """

    def __init__(self, tracking_engine: LiveTransitTrackingEngine) -> None:
        self.tracking = tracking_engine

    def build_overlay_graph(
        self,
        base_graph: MultimodalGraph,
        route_disruptions: Optional[List[TransitDisruption]] = None,
        affected_edge_keys: Optional[List[str]] = None,
    ) -> Tuple[MultimodalGraph, Set[Tuple[str, str]], List[Dict[str, Any]]]:
        """
        Creates a lightweight scoped graph overlay with adjusted travel/waiting times
        and disabled cancelled edges. Never mutates `base_graph` or env risk.
        """
        disruptions = route_disruptions if route_disruptions is not None else self.tracking.get_disruptions()
        explicit_keys = set(affected_edge_keys or [])

        overlay = MultimodalGraph(
            graph_source=base_graph.graph_source,
            data_version=base_graph.data_version,
            built_at_utc=base_graph.built_at_utc,
            dataset_timestamps=dict(base_graph.dataset_timestamps),
        )
        for nid, node in base_graph.nodes.items():
            overlay.add_node(node)

        closed_edges: Set[Tuple[str, str]] = set()
        applied_events: List[Dict[str, Any]] = []

        # Index disruptions by normalized route_id / mode
        for u, to_dict in base_graph.edges.items():
            for v, edge_list in to_dict.items():
                for e in edge_list:
                    new_attrs = dict(e.attributes)
                    mode_str = e.mode.value if hasattr(e.mode, "value") else str(e.mode)
                    edge_key = f"{u}->{v}"
                    rev_key = f"{v}->{u}"

                    for d in disruptions:
                        r_match = (
                            d.route_id.lower() in (str(new_attrs.get("source_id") or "").lower(), edge_key.lower(), rev_key.lower())
                            or (d.route_id.lower() in u.lower() and d.route_id.lower() in v.lower())
                            or (d.route_id == "*" and d.mode.lower() == mode_str.lower())
                        )
                        if r_match or edge_key in explicit_keys or rev_key in explicit_keys:
                            if d.is_cancelled:
                                new_attrs["is_closed"] = True
                                new_attrs["closure_reason"] = d.message or "Service cancelled"
                                closed_edges.add((u, v))
                                applied_events.append({
                                    "edge": edge_key,
                                    "mode": mode_str,
                                    "type": "CANCELLATION",
                                    "message": d.message,
                                })
                            elif d.delay_minutes > 0:
                                base_t = float(new_attrs.get("travel_time_min") or 0.0)
                                base_w = float(new_attrs.get("waiting_time_min") or 0.0)
                                new_attrs["travel_time_min"] = round(base_t + d.delay_minutes, 1)
                                new_attrs["waiting_time_min"] = round(base_w + min(15.0, d.delay_minutes * 0.5), 1)
                                new_attrs["live_delay_min"] = d.delay_minutes
                                applied_events.append({
                                    "edge": edge_key,
                                    "mode": mode_str,
                                    "type": "DELAY",
                                    "delay_minutes": d.delay_minutes,
                                    "message": d.message,
                                })

                    overlay.add_edge(Edge(u, v, e.mode, directed=True, attributes=new_attrs))

        return overlay, closed_edges, applied_events

    def recalculate_live_route(
        self,
        base_graph: MultimodalGraph,
        req: LiveRouteRecalculateRequest,
    ) -> Dict[str, Any]:
        """
        Real-time route recalculation connecting live transit disruptions into
        DijkstraRouter, RAGROOptimizer, and BestRouteSelector while preserving hard constraints.
        """
        s_lat, s_lon, s_lbl = geocoder.resolve(req.origin, allow_network=True)
        e_lat, e_lon, e_lbl = geocoder.resolve(req.destination, allow_network=True)
        if s_lat is None or e_lat is None:
            raise ValueError(f"Could not resolve origin '{req.origin}' or destination '{req.destination}'.")

        origin_node, _ = find_nearest_routable_node(base_graph, s_lat, s_lon, direction="outgoing", max_radius_km=35.0)
        dest_node, _ = find_nearest_routable_node(base_graph, e_lat, e_lon, direction="incoming", max_radius_km=35.0)
        if origin_node is None or dest_node is None:
            raise ValueError("Origin or destination is outside 35 km graph coverage.")

        disruptions = self.tracking.get_disruptions()
        overlay_graph, closed_edges, applied_events = self.build_overlay_graph(
            base_graph,
            route_disruptions=disruptions,
            affected_edge_keys=req.affected_edge_keys,
        )

        allowed = set(m.lower().strip() for m in req.allowed_modes) if req.allowed_modes else None
        excluded = set(m.lower().strip() for m in req.excluded_modes) if req.excluded_modes else None
        eff_modes = (allowed - excluded) if (allowed and excluded) else allowed

        candidates_raw: List[Dict[str, Any]] = []
        for obj in ("shortest", "fastest", "cheapest", "slower", "scenic", "safety", "min_transfer"):
            try:
                res = DijkstraRouter(
                    overlay_graph,
                    objective=obj,
                    allowed_modes=eff_modes,
                    verified_closures=closed_edges,
                ).route(origin_node, dest_node)
                segs = []
                for e in res.edges:
                    fn = overlay_graph.get_node(e.from_node)
                    tn = overlay_graph.get_node(e.to_node)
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
                    })
                candidates_raw.append({
                    "route_id": f"dijkstra_{obj}",
                    "route_name": f"{obj.replace('_', ' ').title()} Live-Adjusted Route",
                    "source_algorithm": "DIJKSTRA",
                    "nodes": res.nodes,
                    "segments": segs,
                })
            except Exception:
                continue

        try:
            ragro_res = RAGROOptimizer(
                overlay_graph,
                config=RAGROConfig(population_size=12, max_generations=8, max_detour_ratio=1.30),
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
                    "route_id": f"ragro_live_{idx_c + 1}",
                    "route_name": f"RAGRO Live-Adjusted #{idx_c + 1}",
                    "source_algorithm": "RAGRO",
                    "nodes": chrom.nodes,
                    "segments": segs,
                })
        except Exception:
            pass

        prefs = RouteSelectionPreferences(
            optimization_preference=req.optimization_preference,
            max_budget_lkr=req.max_budget_lkr,
            max_duration_min=req.max_duration_min,
            max_transfers=req.max_transfers,
            allowed_modes=allowed,
            excluded_modes=excluded,
            safety_preferences=SafetyPreferences(prioritize_low_risk=True),
        )
        sel = best_route_selector.select_best_routes(candidates_raw, prefs)

        providers = self.tracking.get_providers_status()
        any_connected = any(p.access_status.value == "CONNECTED" for p in providers)
        notifications: List[Dict[str, Any]] = []
        if not any_connected and not applied_events:
            notifications.append({
                "type": "LIVE_DATA_UNAVAILABLE",
                "severity": "INFO",
                "message": "Live GPS feeds are currently blocked by provider API access; showing timetable-based estimates.",
            })
        for ev in applied_events:
            notifications.append({
                "type": ev["type"],
                "severity": "HIGH" if ev["type"] == "CANCELLATION" else "MODERATE",
                "message": f"{ev['mode'].upper()} {ev['edge']}: {ev['message']}",
            })

        return {
            "status": sel["status"],
            "origin": {"name": s_lbl or req.origin, "lat": s_lat, "lon": s_lon},
            "destination": {"name": e_lbl or req.destination, "lat": e_lat, "lon": e_lon},
            "recalculation_triggered": len(applied_events) > 0,
            "applied_disruptions": applied_events,
            "notifications": notifications,
            "recommended_route": sel["recommended_route"],
            "ranked_routes": sel["ranked_routes"],
            "infeasible_routes": sel["infeasible_routes"],
            "pareto_front_ids": sel["pareto_front_ids"],
            "providers_status": [p.model_dump(mode="json") for p in providers],
            "source_type": "LIVE_OVERLAY" if any_connected or applied_events else "TIMETABLE_ESTIMATE",
        }


live_transit_engine = LiveTransitTrackingEngine()
transit_eta_service = TransitETAService()
live_graph_overlay_service = LiveGraphOverlayService(live_transit_engine)
