"""Strict pairwise relevance records for later supervised graph experiments."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from app.graph_recommendation.graph import GraphSnapshot


REAL_SOURCES = {"human_annotation", "expert_annotation", "authorized_interaction"}
SPLITS = {"train", "validation", "test"}


@dataclass(frozen=True)
class PreferencePair:
    query_id: str
    preference_node_ids: tuple[str, ...]
    positive_destination_id: str
    negative_destination_id: str
    label_source: str
    split: str
    confidence: float = 1.0


def validate_pairs(graph: GraphSnapshot, pairs: Iterable[PreferencePair]) -> list[PreferencePair]:
    """Reject unknown entities, synthetic labels, and query leakage across splits."""
    graph.validate()
    types = {node.id: node.entity_type for node in graph.nodes}
    result = list(pairs)
    if not result:
        raise ValueError("No preference labels supplied")
    query_splits: dict[str, str] = {}
    seen: set[tuple[str, str, str]] = set()
    for pair in result:
        if pair.label_source not in REAL_SOURCES or pair.split not in SPLITS:
            raise ValueError("Unverified label source or split")
        if not pair.query_id.strip() or not 0 < pair.confidence <= 1:
            raise ValueError("Invalid query ID or confidence")
        if not pair.preference_node_ids or any(types.get(n) not in {"category", "activity"}
                                               for n in pair.preference_node_ids):
            raise ValueError("Preferences must map to verified category/activity nodes")
        if (types.get(pair.positive_destination_id) != "attraction"
                or types.get(pair.negative_destination_id) != "attraction"
                or pair.positive_destination_id == pair.negative_destination_id):
            raise ValueError("Invalid positive/negative attraction pair")
        previous = query_splits.setdefault(pair.query_id, pair.split)
        if previous != pair.split:
            raise ValueError("Query leakage across splits")
        key = pair.query_id, pair.positive_destination_id, pair.negative_destination_id
        if key in seen:
            raise ValueError("Duplicate training pair")
        seen.add(key)
    if not {"train", "validation", "test"}.issubset(set(query_splits.values())):
        raise ValueError("Separate train, validation and test query groups are required")
    return result
