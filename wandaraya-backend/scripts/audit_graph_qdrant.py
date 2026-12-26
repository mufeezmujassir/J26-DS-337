"""Audit graph attraction IDs against the configured Qdrant collection (read-only)."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from app.graph_recommendation.graph import GraphSnapshot
from app.knowledge_base.retrieval.semantic_retriever import SemanticAttractionRetriever


def audit(graph: GraphSnapshot) -> dict:
    retriever = SemanticAttractionRetriever()
    info = retriever.client.get_collection(retriever.collection_name)
    config = info.config.params.vectors
    if isinstance(config, dict):
        raise ValueError("Named vector collection requires an explicit semantic vector name")
    expected = {int(n.source_id) for n in graph.nodes if n.entity_type == "attraction"}
    observed = set()
    models = Counter()
    mismatched_payload_ids = []
    offset = None
    while True:
        points, offset = retriever.client.scroll(
            retriever.collection_name, limit=256, offset=offset,
            with_payload=True, with_vectors=False,
        )
        for point in points:
            identifier = int(point.id)
            observed.add(identifier)
            payload = point.payload or {}
            if payload.get("attraction_id") != identifier:
                mismatched_payload_ids.append(identifier)
            models[str(payload.get("embedding_model") or "MISSING")] += 1
        if offset is None:
            break
    return {
        "collection": retriever.collection_name,
        "vector_dimension": config.size,
        "distance": str(config.distance),
        "graph_attractions": len(expected),
        "qdrant_points": len(observed),
        "missing_graph_attraction_ids": sorted(expected - observed),
        "extra_qdrant_point_ids": sorted(observed - expected),
        "payload_id_mismatches": sorted(mismatched_payload_ids),
        "embedding_models": dict(sorted(models.items())),
        "graph_sha256": graph.manifest()["sha256"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    graph = GraphSnapshot.from_dict(json.loads(args.graph.read_text(encoding="utf-8")))
    result = audit(graph)
    if args.output.exists():
        raise FileExistsError("Audit output already exists")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key != "embedding_models"}, sort_keys=True))
