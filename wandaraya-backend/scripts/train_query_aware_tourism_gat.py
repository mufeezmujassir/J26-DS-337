"""Train a query-text-conditioned tourism GAT from frozen review artifacts."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from app.graph_recommendation.features import build_features
from app.graph_recommendation.graph import GraphSnapshot
from app.graph_recommendation.query_aware_training import train_query_aware_gat
from app.graph_recommendation.training import GATTrainingConfig
from scripts.evaluate_graph_recommenders import _validate_inputs, file_sha256, load_json


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--review-packet", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--semantic-vectors", type=Path, required=True)
    parser.add_argument("--node2vec", type=Path)
    parser.add_argument("--node2vec-index", type=Path)
    parser.add_argument("--node2vec-metrics", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--weight-decay", type=float, default=0.0001)
    parser.add_argument("--max-epochs", type=int, default=200)
    parser.add_argument("--patience", type=int, default=20)
    parser.add_argument("--dropout", type=float, default=0.2)
    parser.add_argument("--evaluate-test", action="store_true",
                        help="Use only once for a frozen final configuration")
    args = parser.parse_args()

    graph = GraphSnapshot.from_dict(load_json(args.graph))
    pool, _, pairs, semantic_vectors, semantic_manifest, _ = _validate_inputs(
        graph, args.review_packet, args.labels, args.semantic_vectors
    )
    features = build_features(graph, semantic_vectors, dimension=int(semantic_manifest["vector_dimension"]))
    query_records = {row["query_id"]: row for row in pool["queries"]}
    pair_query_ids = sorted({pair.query_id for pair in pairs})
    if set(pair_query_ids) - set(query_records):
        raise ValueError("Preference pairs contain queries absent from the frozen review pool")
    for pair in pairs:
        frozen = tuple(query_records[pair.query_id]["preference_node_ids"])
        if pair.preference_node_ids != frozen:
            raise ValueError(f"Frozen preference nodes differ for {pair.query_id}")

    from app.knowledge_base.embeddings.embedding_service import AttractionEmbeddingService
    if AttractionEmbeddingService.MODEL_NAME != semantic_manifest.get("embedding_model"):
        raise ValueError("Configured query model differs from frozen semantic-vector model")
    query_vectors = {}
    for query_id in pair_query_ids:
        vector = AttractionEmbeddingService.encode_query(query_records[query_id]["query"]).vector
        if len(vector) != int(semantic_manifest["vector_dimension"]):
            raise ValueError(f"Unexpected query-vector dimension for {query_id}")
        norm = math.sqrt(sum(float(value) ** 2 for value in vector))
        if abs(norm - 1.0) > 1e-3:
            raise ValueError(f"Query embedding is not normalized for {query_id}: {norm}")
        query_vectors[query_id] = vector

    structural = None
    if args.node2vec:
        if not args.node2vec_index or not args.node2vec_metrics:
            parser.error("--node2vec-index and --node2vec-metrics are required with --node2vec")
        if load_json(args.node2vec_index) != graph.index:
            raise ValueError("Node2Vec node index does not match graph snapshot")
        if load_json(args.node2vec_metrics).get("graph_sha256") != graph.manifest()["sha256"]:
            raise ValueError("Node2Vec graph digest does not match graph snapshot")
        import numpy as np
        structural = np.load(args.node2vec, allow_pickle=False)

    config = GATTrainingConfig(
        learning_rate=args.learning_rate, weight_decay=args.weight_decay,
        max_epochs=args.max_epochs, patience=args.patience,
        dropout=args.dropout, seed=args.seed,
    )
    result = train_query_aware_gat(
        graph, features, pairs, query_vectors, args.output,
        query_model=AttractionEmbeddingService.MODEL_NAME,
        structural_embeddings=structural, config=config,
        device=args.device, evaluate_test=args.evaluate_test,
        input_bindings={
            "graph": file_sha256(args.graph),
            "review_pool": file_sha256(args.review_packet / "pool_private.json"),
            "label_manifest": file_sha256(args.labels / "manifest.json"),
            "preference_pairs": file_sha256(args.labels / "preference_pairs.json"),
            "semantic_vectors": file_sha256(args.semantic_vectors),
            **({"node2vec": file_sha256(args.node2vec)} if args.node2vec else {}),
        },
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
