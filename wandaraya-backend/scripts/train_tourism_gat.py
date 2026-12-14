"""Train independent or hybrid GAT from a real graph and real pairwise labels."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.graph_recommendation.features import build_features
from app.graph_recommendation.graph import GraphSnapshot
from app.graph_recommendation.labels import PreferencePair
from app.graph_recommendation.training import GATTrainingConfig, train_gat


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--vectors", type=Path, required=True,
                        help="JSON object: stable node ID to frozen semantic vector")
    parser.add_argument("--labels", type=Path, required=True, help="JSON array of verified PreferencePair records")
    parser.add_argument("--node2vec", type=Path, help=".npy embeddings; omit for independent GAT")
    parser.add_argument("--node2vec-index", type=Path, help="Mapping from the same Node2Vec run")
    parser.add_argument("--node2vec-metrics", type=Path, help="Training metrics from the same Node2Vec run")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--seed", type=int, default=42,
                        help="Random seed for Torch and NumPy (default: 42)")
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--weight-decay", type=float, default=0.0001)
    parser.add_argument("--max-epochs", type=int, default=200)
    parser.add_argument("--patience", type=int, default=20)
    parser.add_argument("--dropout", type=float, default=0.2)
    parser.add_argument("--evaluate-test", action="store_true",
                        help="Use only for the final selected configuration; test labels stay sealed by default")
    args = parser.parse_args()
    graph = GraphSnapshot.from_dict(json.loads(args.graph.read_text(encoding="utf-8")))
    features = build_features(graph, json.loads(args.vectors.read_text(encoding="utf-8")))
    labels = [PreferencePair(**{**row, "preference_node_ids": tuple(row["preference_node_ids"])})
              for row in json.loads(args.labels.read_text(encoding="utf-8"))]
    structural = None
    if args.node2vec:
        if not args.node2vec_index or not args.node2vec_metrics:
            parser.error("--node2vec-index and --node2vec-metrics are required with --node2vec")
        if json.loads(args.node2vec_index.read_text(encoding="utf-8")) != graph.index:
            raise ValueError("Node2Vec node index does not match graph snapshot")
        if json.loads(args.node2vec_metrics.read_text(encoding="utf-8"))["graph_sha256"] != graph.manifest()["sha256"]:
            raise ValueError("Node2Vec graph digest does not match graph snapshot")
        import numpy as np
        structural = np.load(args.node2vec, allow_pickle=False)
    config = GATTrainingConfig(
        learning_rate=args.learning_rate,
        weight_decay=args.weight_decay,
        max_epochs=args.max_epochs,
        patience=args.patience,
        dropout=args.dropout,
        seed=args.seed,
    )
    print(json.dumps(train_gat(graph, features, labels, args.output,
                               structural_embeddings=structural,
                               config=config, device=args.device,
                               evaluate_test=args.evaluate_test), indent=2))
