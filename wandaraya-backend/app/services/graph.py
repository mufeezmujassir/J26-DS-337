from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Any, List, Optional, Set

class GraphMode(str, Enum):
    ROAD = 'road'
    BUS = 'bus'
    RAIL = 'rail'
    WALKING = 'walking'
    TRANSFER = 'transfer'
    BIKE = 'bike'
    CAR = 'car'

class Node:
    def __init__(self, node_id: str, lat: Optional[float] = None, lon: Optional[float] = None, properties: Optional[Dict[str, Any]] = None):
        self.node_id = node_id
        self.lat = lat
        self.lon = lon
        self.properties = properties or {}

    def __repr__(self):
        return f"Node(id={self.node_id}, properties={self.properties})"

class Edge:
    def __init__(self, from_node: str, to_node: str, mode: GraphMode, directed: bool = True, attributes: Optional[Dict[str, Any]] = None):
        self.from_node = from_node
        self.to_node = to_node
        self.mode = mode
        self.directed = directed
        default_attrs = {
            "distance_km": None,
            "travel_time_min": None,
            "cost_lkr": None,
            "waiting_time_min": None,
            "transfer_time_min": None,
            "source_id": None,
            "source_dataset": None,
            "transfer_type": None,
            "is_estimated": False,
            "operating_hours": None,      # Optional (start_hour_0_23, end_hour_0_23)
            "available_months": None,     # Optional List[int] e.g. [1..12]
            "is_closed": False,           # Authoritative closure flag
            "closure_reason": None,
            "timetable_headway_min": None,
        }
        self.attributes = {**default_attrs, **(attributes or {})}

    def __repr__(self):
        return f"Edge({self.from_node} -> {self.to_node}, mode={self.mode}, directed={self.directed})"

class MultimodalGraph:
    def __init__(
        self,
        graph_source: str = "CUSTOM",
        data_version: str = "1.0.0",
        built_at_utc: Optional[str] = None,
        dataset_timestamps: Optional[Dict[str, str]] = None,
    ):
        self.nodes: Dict[str, Node] = {}
        # Adjacency list: from_node_id -> Dict of to_node_id -> List of Edges 
        # (multigraph capability since there can be multiple modes between two nodes)
        self.edges: Dict[str, Dict[str, List[Edge]]] = {}
        self.graph_source: str = graph_source
        self.data_version: str = data_version
        self.built_at_utc: str = built_at_utc or datetime.now(timezone.utc).isoformat()
        self.dataset_timestamps: Dict[str, str] = dataset_timestamps or {}

    def add_node(self, node: Node):
        if node.node_id not in self.nodes:
            self.nodes[node.node_id] = node
            self.edges.setdefault(node.node_id, {})

    def add_edge(self, edge: Edge):
        if edge.from_node not in self.nodes or edge.to_node not in self.nodes:
            raise ValueError(f"Nodes must exist in the graph before adding an edge. Missing {edge.from_node} or {edge.to_node}")

        existing_fwd = self.edges[edge.from_node].setdefault(edge.to_node, [])
        if not any(e.mode == edge.mode for e in existing_fwd):
            existing_fwd.append(edge)
        if not edge.directed:
            existing_rev = self.edges[edge.to_node].setdefault(edge.from_node, [])
            if not any(e.mode == edge.mode for e in existing_rev):
                reversed_edge = Edge(
                    from_node=edge.to_node,
                    to_node=edge.from_node,
                    mode=edge.mode,
                    directed=edge.directed,
                    attributes=edge.attributes
                )
                existing_rev.append(reversed_edge)

    def get_node(self, node_id: str) -> Optional[Node]:
        return self.nodes.get(node_id)
        
    def get_edges(self, from_node: str, to_node: str) -> List[Edge]:
        if from_node in self.edges and to_node in self.edges[from_node]:
            return self.edges[from_node][to_node]
        return []

    def get_all_edges_from(self, node_id: str) -> List[Edge]:
        if node_id not in self.edges:
            return []
        all_outgoing = []
        for to_node, edges in self.edges[node_id].items():
            all_outgoing.extend(edges)
        return all_outgoing

    def get_connectivity_report(self) -> Dict[str, Any]:
        """Analyzes isolated nodes and connected components across the undirected projection."""
        total_nodes = len(self.nodes)
        if total_nodes == 0:
            return {
                "total_nodes": 0,
                "isolated_nodes_count": 0,
                "connected_components_count": 0,
                "largest_component_nodes": 0,
                "largest_component_pct": 0.0,
            }
        undirected: Dict[str, Set[str]] = {nid: set() for nid in self.nodes}
        for u, to_dict in self.edges.items():
            for v, edge_list in to_dict.items():
                if edge_list:
                    undirected.setdefault(u, set()).add(v)
                    undirected.setdefault(v, set()).add(u)

        isolated = sum(1 for nbrs in undirected.values() if len(nbrs) == 0)
        visited: Set[str] = set()
        comp_sizes: List[int] = []
        for nid in self.nodes:
            if nid in visited:
                continue
            stack = [nid]
            visited.add(nid)
            size = 0
            while stack:
                curr = stack.pop()
                size += 1
                for nxt in undirected.get(curr, ()):
                    if nxt not in visited:
                        visited.add(nxt)
                        stack.append(nxt)
            comp_sizes.append(size)

        largest = max(comp_sizes) if comp_sizes else 0
        return {
            "total_nodes": total_nodes,
            "isolated_nodes_count": isolated,
            "connected_components_count": len(comp_sizes),
            "largest_component_nodes": largest,
            "largest_component_pct": round((largest / total_nodes) * 100.0, 1),
        }

    def get_metadata(self) -> Dict[str, Any]:
        stats = self.get_statistics()
        return {
            "graph_source": self.graph_source,
            "data_version": self.data_version,
            "built_at_utc": self.built_at_utc,
            "dataset_timestamps": self.dataset_timestamps,
            "total_nodes": stats["total_nodes"],
            "total_edges": stats["total_edges"],
        }

    def get_statistics(self) -> Dict[str, Any]:
        node_count = len(self.nodes)
        edge_count_by_mode = {mode: 0 for mode in GraphMode}
        total_edges = 0
        for from_node, to_dict in self.edges.items():
            for to_node, edge_list in to_dict.items():
                for edge in edge_list:
                    edge_count_by_mode[edge.mode] += 1
                    total_edges += 1
        
        return {
            "total_nodes": node_count,
            "total_edges": total_edges,
            "edges_by_mode": edge_count_by_mode,
            "graph_source": self.graph_source,
            "data_version": self.data_version,
            "built_at_utc": self.built_at_utc,
        }
