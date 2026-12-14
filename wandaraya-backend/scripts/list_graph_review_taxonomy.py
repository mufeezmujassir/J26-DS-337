"""List graph activity/category IDs usable in a human review query sheet."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.graph_recommendation.graph import GraphSnapshot


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--node2vec", type=Path, required=True)
    args = parser.parse_args()
    graph = GraphSnapshot.from_dict(json.loads(args.graph.read_text(encoding="utf-8")))
    mapping = json.loads((args.node2vec / "node_index_mapping.json").read_text(encoding="utf-8"))
    trained = set(json.loads((args.node2vec / "trained_node_indices.json").read_text(encoding="utf-8")))
    if mapping != graph.index:
        raise ValueError("Node2Vec mapping does not match graph snapshot")
    for node in graph.nodes:
        if node.entity_type in {"activity", "category"}:
            print(f"{node.id}\t{node.name}\t{'usable' if mapping[node.id] in trained else 'isolated'}")
