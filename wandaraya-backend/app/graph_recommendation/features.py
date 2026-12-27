"""Validated, stable model inputs from a graph snapshot and frozen semantic vectors."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping, Sequence

from app.graph_recommendation.graph import GraphSnapshot


NODE_TYPE_ORDER = ("activity", "attraction", "category", "district", "province")
RELATION_ORDER = ("BELONGS_TO", "HAS_ACTIVITY", "HAS_CATEGORY", "LOCATED_IN")


@dataclass(frozen=True)
class FeatureData:
    node_ids: list[str]
    semantic: list[list[float]]
    structured: list[list[float]]
    edge_index: list[tuple[int, int]]
    edge_type: list[int]
    node_type: list[int]
    destination_mask: list[bool]
    missing_semantic_ids: list[str]

    def to_torch(self):
        """Convert only in an offline training environment with PyTorch installed."""
        import torch
        edge_index = torch.tensor(self.edge_index, dtype=torch.long).T.contiguous()
        if not self.edge_index:
            edge_index = torch.empty((2, 0), dtype=torch.long)
        return {
            "semantic": torch.tensor(self.semantic, dtype=torch.float32),
            "structured": torch.tensor(self.structured, dtype=torch.float32),
            "edge_index": edge_index,
            "edge_type": torch.tensor(self.edge_type, dtype=torch.long),
            "node_type": torch.tensor(self.node_type, dtype=torch.long),
            "destination_mask": torch.tensor(self.destination_mask, dtype=torch.bool),
        }


def build_features(graph: GraphSnapshot, semantic_vectors: Mapping[str, Sequence[float]],
                   *, dimension: int = 1024) -> FeatureData:
    """Accept only vectors explicitly keyed by stable graph IDs.

    Missing vectors receive zeros and a missingness bit. A caller must decide
    whether that coverage is sufficient for its experiment before training.
    """
    graph.validate()
    if dimension < 1:
        raise ValueError("Semantic dimension must be positive")
    unknown = set(semantic_vectors) - set(graph.index)
    if unknown:
        raise ValueError(f"Vectors for unknown graph nodes: {sorted(unknown)[:5]}")
    semantic, structured, missing = [], [], []
    degree = [0] * len(graph.nodes)
    for source, _ in graph.homogeneous_projection():
        degree[source] += 1
    for i, node in enumerate(graph.nodes):
        raw = semantic_vectors.get(node.id)
        if raw is None:
            semantic.append([0.0] * dimension)
            missing.append(node.id)
        else:
            vector = [float(x) for x in raw]
            if len(vector) != dimension or not all(math.isfinite(x) for x in vector):
                raise ValueError(f"Invalid semantic vector for {node.id}")
            norm = math.sqrt(sum(x * x for x in vector))
            if norm <= 0:
                raise ValueError(f"Zero semantic vector for {node.id}")
            semantic.append([x / norm for x in vector])
        # Type one-hot, semantic missingness, and bounded structural degree.
        # No target labels, review scores, or future interactions enter X.
        structured.append([float(node.entity_type == kind) for kind in NODE_TYPE_ORDER]
                          + [float(raw is None), math.log1p(degree[i])])
    edges = graph.homogeneous_projection()
    relation_by_pair = {}
    for edge in graph.edges:
        a, b = graph.index[edge.source], graph.index[edge.target]
        relation_by_pair[a, b] = relation_by_pair[b, a] = RELATION_ORDER.index(edge.relation)
    return FeatureData(
        node_ids=[n.id for n in graph.nodes], semantic=semantic, structured=structured,
        edge_index=edges, edge_type=[relation_by_pair[pair] for pair in edges],
        node_type=[NODE_TYPE_ORDER.index(n.entity_type) for n in graph.nodes],
        destination_mask=[n.entity_type == "attraction" for n in graph.nodes],
        missing_semantic_ids=missing,
    )
