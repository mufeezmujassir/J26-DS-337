"""
Priority 3: Transport Graph & Multimodal Completeness Test Suite
================================================================
Verifies:
1. Graph-source indicator (POSTGIS_DATABASE vs LOCAL_CSV_FALLBACK) & metadata (version, timestamps)
2. Authoritative closure filtering (is_closed=True & verified_closures)
3. Service operating hours enforcement (departure_time)
4. Seasonal availability enforcement (travel_date month)
5. Graph connectivity diagnostics (isolated nodes & disconnected components)
"""

from datetime import date
import pytest

from app.services.dijkstra import DijkstraRouter
from app.services.graph import Edge, GraphMode, MultimodalGraph, Node


def test_graph_source_metadata_and_connectivity_report():
    g = MultimodalGraph(
        graph_source="LOCAL_CSV_FALLBACK",
        data_version="local-csv-v1",
        dataset_timestamps={"rail_csv": "2026-12-01T00:00:00+00:00"},
    )
    g.add_node(Node("a", 6.93, 79.85))
    g.add_node(Node("b", 7.29, 80.63))
    g.add_node(Node("isolated", 8.50, 81.20))
    g.add_edge(Edge("a", "b", GraphMode.RAIL, directed=False, attributes={"distance_km": 115.0, "travel_time_min": 150.0}))

    meta = g.get_metadata()
    assert meta["graph_source"] == "LOCAL_CSV_FALLBACK"
    assert meta["data_version"] == "local-csv-v1"
    assert "built_at_utc" in meta
    assert meta["dataset_timestamps"]["rail_csv"] == "2026-12-01T00:00:00+00:00"

    conn = g.get_connectivity_report()
    assert conn["total_nodes"] == 3
    assert conn["isolated_nodes_count"] == 1
    assert conn["connected_components_count"] == 2
    assert conn["largest_component_nodes"] == 2


def test_edge_closures_operating_hours_and_seasonal_availability():
    g = MultimodalGraph(graph_source="POSTGIS_DATABASE", data_version="postgis-v1")
    g.add_node(Node("orig", 6.93, 79.85))
    g.add_node(Node("dest", 7.29, 80.63))

    # Daytime-only rail edge (05:00 - 21:00), available all year except May (5)
    g.add_edge(
        Edge(
            "orig",
            "dest",
            GraphMode.RAIL,
            directed=False,
            attributes={
                "distance_km": 115.0,
                "travel_time_min": 150.0,
                "cost_lkr": 250.0,
                "operating_hours": (5, 21),
                "available_months": [1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12],
            },
        )
    )
    # 24/7 road edge that is authoritatively closed
    g.add_edge(
        Edge(
            "orig",
            "dest",
            GraphMode.ROAD,
            directed=False,
            attributes={
                "distance_km": 116.0,
                "travel_time_min": 180.0,
                "cost_lkr": 900.0,
                "is_closed": True,
                "closure_reason": "Landslide clearance",
            },
        )
    )

    # 1. Daytime in December -> Rail succeeds, closed road skipped
    r_day = DijkstraRouter(g, objective="shortest", departure_time="10:30", travel_date=date(2026, 12, 20)).route("orig", "dest")
    assert r_day.modes_used == ["rail"]

    # 2. Late night (23:30) -> Rail outside operating hours, road closed -> unreachable
    with pytest.raises(ValueError, match="unreachable"):
        DijkstraRouter(g, objective="shortest", departure_time="23:30", travel_date=date(2026, 12, 20)).route("orig", "dest")

    # 3. Daytime in May (month 5) -> Rail seasonally unavailable, road closed -> unreachable
    with pytest.raises(ValueError, match="unreachable"):
        DijkstraRouter(g, objective="shortest", departure_time="10:30", travel_date=date(2026, 5, 10)).route("orig", "dest")
