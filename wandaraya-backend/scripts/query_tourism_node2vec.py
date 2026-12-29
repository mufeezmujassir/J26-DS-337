"""Inspect Node2Vec attraction retrieval from verified taxonomy interests.

Structural similarity is exploratory; this command does not measure relevance.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from app.graph_recommendation.graph import GraphSnapshot


def query(graph: GraphSnapshot, artifact_dir: Path, interests: list[str], limit: int,
          *, allow_untrained: bool = False) -> dict:
    graph.validate()
    if limit < 1 or not interests:
        raise ValueError("At least one interest and a positive limit are required")
    mapping = json.loads((artifact_dir / "node_index_mapping.json").read_text(encoding="utf-8"))
    metrics = json.loads((artifact_dir / "training_metrics.json").read_text(encoding="utf-8"))
    if mapping != graph.index or metrics["graph_sha256"] != graph.manifest()["sha256"]:
        raise ValueError("Node2Vec artifacts belong to another graph snapshot")
    embeddings = np.load(artifact_dir / "node2vec_embeddings.npy", allow_pickle=False)
    if embeddings.shape[0] != len(graph.nodes) or not np.isfinite(embeddings).all():
        raise ValueError("Invalid embedding matrix")
    taxonomy = {node.name.casefold(): node for node in graph.nodes
                if node.entity_type in {"activity", "category"}}
    selected = []
    unavailable = []
    for interest in interests:
        node = taxonomy.get(interest.strip().casefold())
        if node is None:
            raise ValueError(f"Unknown taxonomy interest: {interest}")
        vector = embeddings[mapping[node.id]]
        if np.linalg.norm(vector) == 0:
            if allow_untrained:
                unavailable.append(node)
                continue
            raise ValueError(f"Interest has no trained graph embedding: {node.name}")
        selected.append(node)
    if not selected:
        return {
            "interests": [],
            "unavailable_interests": [{"id": n.id, "name": n.name} for n in unavailable],
            "model": "node2vec_structural_only",
            "results": [],
        }
    preference = embeddings[[mapping[node.id] for node in selected]].mean(axis=0)
    preference /= np.linalg.norm(preference)
    direct = {edge.source: set() for edge in graph.edges}
    for edge in graph.edges:
        if edge.target in {n.id for n in selected} and edge.relation in {"HAS_ACTIVITY", "HAS_CATEGORY"}:
            direct.setdefault(edge.source, set()).add(edge.target)
    candidates = []
    for node in graph.nodes:
        if node.entity_type != "attraction":
            continue
        vector = embeddings[mapping[node.id]]
        if np.linalg.norm(vector) == 0:
            continue
        candidates.append({"attraction_id": int(node.source_id), "name": node.name,
                           "structural_cosine": round(float(vector @ preference), 6),
                           "direct_matching_interests": sorted(direct.get(node.id, set()))})
    candidates.sort(key=lambda row: (-row["structural_cosine"], row["attraction_id"]))
    return {"interests": [{"id": n.id, "name": n.name} for n in selected],
            "unavailable_interests": [{"id": n.id, "name": n.name} for n in unavailable],
            "model": "node2vec_structural_only", "results": candidates[:limit]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--interest", action="append", required=True,
                        help="Exact stored activity or category name; repeat for multiple interests")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--allow-untrained", action="store_true",
                        help="Report isolated interests and return only results from trained interests")
    args = parser.parse_args()
    graph = GraphSnapshot.from_dict(json.loads(args.graph.read_text(encoding="utf-8")))
    print(json.dumps(query(graph, args.artifacts, args.interest, args.limit,
                           allow_untrained=args.allow_untrained), indent=2))
