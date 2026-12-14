"""Train Node2Vec from a validated graph snapshot. No synthetic data is used."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.graph_recommendation.graph import GraphSnapshot
from app.graph_recommendation.node2vec import Node2VecConfig, train_node2vec


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    args = parser.parse_args()
    graph = GraphSnapshot.from_dict(json.loads(args.graph.read_text(encoding="utf-8")))
    config = Node2VecConfig(**json.loads(args.config.read_text(encoding="utf-8"))) if args.config else Node2VecConfig()
    print(json.dumps(train_node2vec(graph, args.output, config, device=args.device), indent=2))
