"""Validate saved Node2Vec rows against their graph and trained checkpoint."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from app.graph_recommendation.graph import GraphSnapshot


def validate(graph_path: Path, artifact_dir: Path) -> dict:
    graph = GraphSnapshot.from_dict(json.loads(graph_path.read_text(encoding="utf-8")))
    metrics = json.loads((artifact_dir / "training_metrics.json").read_text(encoding="utf-8"))
    config = json.loads((artifact_dir / "training_config.json").read_text(encoding="utf-8"))
    mapping = json.loads((artifact_dir / "node_index_mapping.json").read_text(encoding="utf-8"))
    trained = json.loads((artifact_dir / "trained_node_indices.json").read_text(encoding="utf-8"))
    embeddings = np.load(artifact_dir / "node2vec_embeddings.npy", allow_pickle=False)
    checkpoint = torch.load(artifact_dir / "node2vec_model.pt", map_location="cpu", weights_only=True)
    expected_trained = sorted({index for pair in graph.homogeneous_projection() for index in pair})
    if metrics["graph_sha256"] != graph.manifest()["sha256"] or mapping != graph.index:
        raise ValueError("Graph digest or node mapping does not match the artifact")
    if trained != expected_trained:
        raise ValueError("Trained node indices do not match the graph projection")
    if embeddings.shape != (len(graph.nodes), config["embedding_dim"]):
        raise ValueError("Embedding matrix has the wrong shape")
    if not np.isfinite(embeddings).all():
        raise ValueError("Embedding matrix contains non-finite values")
    isolated = sorted(set(range(len(graph.nodes))) - set(trained))
    if not np.allclose(embeddings[isolated], 0, atol=1e-7):
        raise ValueError("Isolated node rows must be zero")
    if not np.allclose(np.linalg.norm(embeddings[trained], axis=1), 1, atol=1e-5):
        raise ValueError("Trained node rows are not L2 normalized")
    weights = checkpoint["embedding.weight"].detach().cpu().numpy()
    if weights.shape != (len(trained), config["embedding_dim"]):
        raise ValueError("Checkpoint has the wrong embedding shape")
    normalized_weights = weights / np.linalg.norm(weights, axis=1, keepdims=True)
    if not np.allclose(embeddings[trained], normalized_weights, atol=1e-6):
        raise ValueError("Saved embeddings do not match checkpoint weights")
    return {
        "graph_sha256": metrics["graph_sha256"],
        "shape": list(embeddings.shape),
        "trained_nodes": len(trained),
        "isolated_zero_rows": len(isolated),
        "checkpoint_matches_embeddings": True,
        "all_finite": True,
        "trained_rows_l2_normalized": True,
        "first_epoch_loss": metrics["training_loss_by_epoch"][0],
        "last_epoch_loss": metrics["training_loss_by_epoch"][-1],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(validate(args.graph, args.artifacts), indent=2))
