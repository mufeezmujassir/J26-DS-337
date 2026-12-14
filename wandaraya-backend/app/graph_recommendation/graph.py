"""Deterministic, provenance preserving projection of verified tourism records."""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import asdict, dataclass, field
from datetime import datetime
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any, Iterable


NODE_TYPES = {"attraction", "category", "activity", "district", "province"}
RELATIONS = {"HAS_CATEGORY", "HAS_ACTIVITY", "LOCATED_IN", "BELONGS_TO"}


def node_id(kind: str, source_id: int | str) -> str:
    if kind not in NODE_TYPES or isinstance(source_id, bool) or str(source_id).strip() == "":
        raise ValueError("Invalid graph entity identifier")
    return f"{kind}:{source_id}"


def _timestamp(value: Any) -> str | None:
    return value.isoformat() if isinstance(value, datetime) else None


@dataclass(frozen=True)
class Node:
    id: str
    entity_type: str
    source_id: str
    name: str
    description: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)
    provenance: str = "postgresql"
    updated_at: str | None = None


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    relation: str
    provenance: str
    weight: float | None = None
    confidence: float | None = None
    updated_at: str | None = None


@dataclass
class GraphSnapshot:
    nodes: list[Node]
    edges: list[Edge]
    schema_version: str = "tourism_kg_v1"

    def validate(self) -> None:
        ids = [node.id for node in self.nodes]
        if ids != sorted(ids) or len(ids) != len(set(ids)):
            raise ValueError("Nodes must be unique and sorted by stable ID")
        if any(n.id != node_id(n.entity_type, n.source_id) or not n.name.strip() for n in self.nodes):
            raise ValueError("Invalid node contract")
        keys = [(e.source, e.relation, e.target) for e in self.edges]
        if keys != sorted(keys) or len(keys) != len(set(keys)):
            raise ValueError("Edges must be unique and sorted")
        known = set(ids)
        for edge in self.edges:
            if edge.relation not in RELATIONS or edge.source not in known or edge.target not in known:
                raise ValueError("Invalid edge relation or missing node reference")
            for value in (edge.weight, edge.confidence):
                if value is not None and (not math.isfinite(value) or not 0 <= value <= 1):
                    raise ValueError("Edge weight and confidence must be finite in [0, 1]")

    @property
    def index(self) -> dict[str, int]:
        return {node.id: i for i, node in enumerate(self.nodes)}

    def manifest(self) -> dict[str, Any]:
        self.validate()
        payload = self.to_dict()
        digest = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        return {"schema_version": self.schema_version, "sha256": digest,
                "node_count": len(self.nodes), "edge_count": len(self.edges)}

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": self.schema_version,
                "nodes": [asdict(n) for n in self.nodes], "edges": [asdict(e) for e in self.edges]}

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> GraphSnapshot:
        result = cls([Node(**n) for n in payload["nodes"]],
                     [Edge(**e) for e in payload["edges"]], payload["schema_version"])
        result.validate()
        return result

    def save(self, directory: Path) -> dict[str, Any]:
        self.validate()
        if directory.exists() and any(directory.iterdir()):
            raise FileExistsError("Use an empty, versioned graph snapshot directory")
        directory.mkdir(parents=True, exist_ok=True)
        manifest = self.manifest()
        for name, payload in (("graph.json", self.to_dict()), ("node_index.json", self.index),
                              ("quality.json", self.quality()), ("manifest.json", manifest)):
            (directory / name).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return manifest

    def quality(self) -> dict[str, Any]:
        self.validate()
        adjacency: dict[str, set[str]] = {n.id: set() for n in self.nodes}
        for edge in self.edges:
            adjacency[edge.source].add(edge.target)
            adjacency[edge.target].add(edge.source)
        unseen = set(adjacency)
        components = []
        while unseen:
            start = min(unseen)
            queue = deque([start])
            unseen.remove(start)
            size = 0
            while queue:
                size += 1
                for neighbor in sorted(adjacency[queue.popleft()] & unseen):
                    unseen.remove(neighbor)
                    queue.append(neighbor)
            components.append(size)
        degrees = [len(adjacency[n.id]) for n in self.nodes]
        destinations = [n for n in self.nodes if n.entity_type == "attraction"]
        return {
            "nodes": len(self.nodes), "edges": len(self.edges),
            "nodes_by_type": dict(sorted(Counter(n.entity_type for n in self.nodes).items())),
            "edges_by_relation": dict(sorted(Counter(e.relation for e in self.edges).items())),
            "average_degree": sum(degrees) / len(degrees) if degrees else 0,
            "degree_distribution": dict(sorted(Counter(degrees).items())),
            "connected_component_sizes": sorted(components, reverse=True),
            "isolated_node_ids": sorted(n for n, neighbors in adjacency.items() if not neighbors),
            "density_undirected": (sum(degrees) / (len(self.nodes) * (len(self.nodes) - 1))) if len(self.nodes) > 1 else 0,
            "highest_degree_nodes": sorted(adjacency, key=lambda n: (-len(adjacency[n]), n))[:10],
            "destination_count": len(destinations),
            "connected_destination_count": sum(bool(adjacency[n.id]) for n in destinations),
            "duplicate_nodes": 0, "duplicate_edges": 0, "missing_references": 0,
            "missing_descriptions": sum(not n.description for n in self.nodes),
        }

    def homogeneous_projection(self, *, excluded_types: frozenset[str] = frozenset()) -> list[tuple[int, int]]:
        """Symmetric, unweighted walk/message-passing projection; types remain in snapshot."""
        self.validate()
        allowed = {n.id for n in self.nodes if n.entity_type not in excluded_types}
        pairs = set()
        for edge in self.edges:
            if edge.source in allowed and edge.target in allowed:
                a, b = self.index[edge.source], self.index[edge.target]
                pairs.update(((a, b), (b, a)))
        return sorted(pairs)


def build_graph(*, attractions: Iterable[Any], categories: Iterable[Any], activities: Iterable[Any],
                districts: Iterable[Any], category_links: Iterable[Any], activity_links: Iterable[Any]) -> GraphSnapshot:
    """Build only relationships backed by active PostgreSQL rows.

    Input objects may be SQLAlchemy entities or test records with matching fields.
    Isolated active attractions are kept for semantic fallback.
    """
    nodes: dict[str, Node] = {}
    edges: dict[tuple[str, str, str], Edge] = {}
    active: dict[str, set[int]] = defaultdict(set)
    district_rows = [d for d in districts if d.is_active]
    for kind, rows in (("attraction", attractions), ("category", categories),
                       ("activity", activities), ("district", district_rows)):
        for row in rows:
            if not row.is_active:
                continue
            identity = node_id(kind, row.id)
            if identity in nodes:
                raise ValueError(f"Duplicate source entity: {identity}")
            active[kind].add(row.id)
            attributes = {}
            if kind == "attraction":
                attributes = {"district_id": row.district_id, "city": row.city,
                              "latitude": row.latitude, "longitude": row.longitude}
            if kind == "district":
                attributes = {"province": row.province}
            nodes[identity] = Node(identity, kind, str(row.id), row.name,
                                   getattr(row, "description", None), attributes,
                                   f"postgresql:{kind}s", _timestamp(getattr(row, "updated_at", None)))
    provinces: dict[str, str] = {}
    for province in sorted((d.province.strip() for d in district_rows if d.province and d.province.strip()),
                           key=lambda name: (name.casefold(), name)):
        provinces.setdefault(province.casefold(), province)
    for key, province in sorted(provinces.items()):
        identity = node_id("province", key)
        nodes[identity] = Node(identity, "province", key, province,
                               provenance="postgresql:districts.province")

    def add(source: str, relation: str, target: str, provenance: str,
            weight: float | None = None, confidence: float | None = None,
            updated_at: Any = None) -> None:
        if source not in nodes or target not in nodes:
            return
        key = source, relation, target
        if key in edges:
            raise ValueError(f"Duplicate relationship: {key}")
        edges[key] = Edge(source, target, relation, provenance, weight, confidence, _timestamp(updated_at))

    for row in category_links:
        if row.attraction_id in active["attraction"] and row.category_id in active["category"]:
            add(node_id("attraction", row.attraction_id), "HAS_CATEGORY", node_id("category", row.category_id),
                f"postgresql:attraction_categories:{row.id}", confidence=row.confidence_score,
                updated_at=getattr(row, "updated_at", None))
    for row in activity_links:
        if row.is_available and row.attraction_id in active["attraction"] and row.activity_id in active["activity"]:
            add(node_id("attraction", row.attraction_id), "HAS_ACTIVITY", node_id("activity", row.activity_id),
                f"postgresql:attraction_activities:{row.id}", weight=row.suitability_score,
                updated_at=getattr(row, "created_at", None))
    for node in list(nodes.values()):
        if node.entity_type == "attraction" and node.attributes["district_id"] in active["district"]:
            add(node.id, "LOCATED_IN", node_id("district", node.attributes["district_id"]),
                "postgresql:attractions.district_id")
    for district in district_rows:
        if district.province and district.province.strip():
            add(node_id("district", district.id), "BELONGS_TO",
                node_id("province", district.province.strip().casefold()), "postgresql:districts.province")
    graph = GraphSnapshot(sorted(nodes.values(), key=lambda n: n.id),
                          sorted(edges.values(), key=lambda e: (e.source, e.relation, e.target)))
    graph.validate()
    return graph
