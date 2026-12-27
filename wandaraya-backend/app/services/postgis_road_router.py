"""
WANDARAYA Component 2: On-Demand PostGIS Corridor Road Graph Builder
===================================================================
Queries the 1.28M-row PostgreSQL/PostGIS `roads` table using its GiST spatial
index (`idx_roads_geometry`) over the O-D bounding box so car-only routing snaps
directly to the nearest real road segment (no 87-city hub approximation) and
executes in milliseconds without loading the entire national road table into RAM.
"""

from __future__ import annotations

import logging
import math
from collections import deque
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from sqlalchemy import create_engine, text

from app.config import settings
from app.services.graph import Edge, GraphMode, MultimodalGraph, Node
from app.services.spatial import haversine_km

logger = logging.getLogger(__name__)


class PostGISRoadRouter:
    """Builds exact corridor road graphs from PostgreSQL/PostGIS `roads`."""

    def __init__(self) -> None:
        self._engine = None

    def _get_engine(self):
        if self._engine is None:
            db_url = settings.DATABASE_URL.replace("+asyncpg", "+psycopg")
            self._engine = create_engine(
                db_url,
                pool_pre_ping=True,
                connect_args={"connect_timeout": 3},
            )
        return self._engine

    @staticmethod
    def _vkey(lat: float, lon: float) -> str:
        # 5 decimal places (~1.1 m) merges adjacent road endpoints topologically
        return f"PG_{round(lat, 5):.5f}_{round(lon, 5):.5f}"

    @staticmethod
    def _largest_component_nodes(graph: MultimodalGraph) -> Set[str]:
        visited: Set[str] = set()
        best_comp: Set[str] = set()
        for start in graph.nodes:
            if start in visited:
                continue
            comp: Set[str] = set()
            q = deque([start])
            visited.add(start)
            while q:
                cur = q.popleft()
                comp.add(cur)
                for e in graph.get_all_edges_from(cur):
                    if e.to_node not in visited:
                        visited.add(e.to_node)
                        q.append(e.to_node)
            if len(comp) > len(best_comp):
                best_comp = comp
        return best_comp

    def build_corridor_graph(
        self,
        s_lat: float,
        s_lon: float,
        e_lat: float,
        e_lon: float,
        buffer_deg: float = 0.08,
    ) -> Tuple[Optional[MultimodalGraph], Dict[str, Any]]:
        """
        Loads PostGIS `roads` inside the O-D bounding box + buffer using GiST index.
        Returns (MultimodalGraph | None, diagnostics_dict).
        """
        min_lat = min(s_lat, e_lat) - buffer_deg
        max_lat = max(s_lat, e_lat) + buffer_deg
        min_lon = min(s_lon, e_lon) - buffer_deg
        max_lon = max(s_lon, e_lon) + buffer_deg

        sql = text(
            """
            SELECT
                road_id,
                name,
                road_class,
                speed_limit,
                closure_status,
                total_length_km,
                ST_Y(ST_StartPoint(ST_CurveToLine(ST_LineMerge(geometry)))) AS y1,
                ST_X(ST_StartPoint(ST_CurveToLine(ST_LineMerge(geometry)))) AS x1,
                ST_Y(ST_EndPoint(ST_CurveToLine(ST_LineMerge(geometry))))   AS y2,
                ST_X(ST_EndPoint(ST_CurveToLine(ST_LineMerge(geometry))))   AS x2
            FROM roads
            WHERE geometry IS NOT NULL
              AND geometry && ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326)
            """
        )

        try:
            engine = self._get_engine()
            with engine.connect() as conn:
                rows = conn.execute(
                    sql,
                    {
                        "min_lon": min_lon,
                        "min_lat": min_lat,
                        "max_lon": max_lon,
                        "max_lat": max_lat,
                    },
                ).fetchall()
        except Exception as exc:
            logger.warning(f"PostGIS corridor query failed: {exc}")
            return None, {"postgis_available": False, "error": str(exc)}

        if not rows:
            return None, {"postgis_available": True, "rows_fetched": 0}

        graph = MultimodalGraph(
            graph_source="POSTGIS_DATABASE",
            data_version="postgis-roads-corridor-v1",
            dataset_timestamps={"postgis_roads": datetime.now(timezone.utc).isoformat()},
        )

        edges_added = 0
        closed_count = 0
        for r in rows:
            road_id, name, road_class, speed_limit, closure_status, length_km, y1, x1, y2, x2 = r
            if None in (y1, x1, y2, x2):
                continue
            lat1, lon1, lat2, lon2 = float(y1), float(x1), float(y2), float(x2)
            if not (math.isfinite(lat1) and math.isfinite(lon1) and math.isfinite(lat2) and math.isfinite(lon2)):
                continue

            n1 = self._vkey(lat1, lon1)
            n2 = self._vkey(lat2, lon2)
            if n1 == n2:
                continue

            if n1 not in graph.nodes:
                graph.add_node(Node(node_id=n1, lat=lat1, lon=lon1, properties={"node_type": "postgis_road_vertex"}))
            if n2 not in graph.nodes:
                graph.add_node(Node(node_id=n2, lat=lat2, lon=lon2, properties={"node_type": "postgis_road_vertex"}))

            dkm = float(length_km) if (length_km is not None and float(length_km) > 0) else haversine_km(lat1, lon1, lat2, lon2)
            if dkm <= 0:
                dkm = 0.01
            spd = float(speed_limit) if (speed_limit is not None and 10.0 <= float(speed_limit) <= 110.0) else 35.0
            tmin = (dkm / spd) * 60.0
            fuel_lkr = (dkm / 15.0) * 394.0

            is_closed = bool(closure_status and str(closure_status).strip().lower() in ("closed", "blocked", "restricted"))
            if is_closed:
                closed_count += 1

            lbl = str(name).strip() if name else (str(road_class).strip() if road_class else f"Road {road_id}")
            attrs = {
                "distance_km": round(dkm, 4),
                "travel_time_min": round(tmin, 3),
                "cost_lkr": round(fuel_lkr, 2),
                "source_id": str(road_id) if road_id is not None else None,
                "source_dataset": "postgis_roads",
                "road_class": str(road_class) if road_class else None,
                "label": lbl,
                "is_closed": is_closed,
                "closure_reason": str(closure_status) if is_closed else None,
                "is_estimated": True,
            }
            graph.add_edge(Edge(from_node=n1, to_node=n2, mode=GraphMode.CAR, directed=False, attributes=attrs))
            edges_added += 1

        main_comp = self._largest_component_nodes(graph)
        # Prune disconnected micro-spurs so origin/destination snapping always lands on the connected road network
        isolated_nodes = [nid for nid in list(graph.nodes.keys()) if nid not in main_comp]
        if main_comp and isolated_nodes:
            for nid in isolated_nodes:
                graph.nodes.pop(nid, None)
                graph.edges.pop(nid, None)
            for src_map in graph.edges.values():
                for nid in isolated_nodes:
                    src_map.pop(nid, None)
        diag = {
            "postgis_available": True,
            "rows_fetched": len(rows),
            "nodes_count": len(graph.nodes),
            "edges_added": edges_added,
            "closed_segments": closed_count,
            "largest_component_nodes": len(main_comp),
            "isolated_spurs_pruned": len(isolated_nodes),
            "bbox": [min_lat, min_lon, max_lat, max_lon],
        }
        return graph, diag


postgis_road_router = PostGISRoadRouter()
