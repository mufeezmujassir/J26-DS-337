"""Query-text-conditioned GAT training with sealed test labels."""
from __future__ import annotations

import copy
from dataclasses import asdict
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Mapping, Sequence

from app.graph_recommendation.features import FeatureData
from app.graph_recommendation.graph import GraphSnapshot
from app.graph_recommendation.labels import PreferencePair, validate_pairs
from app.graph_recommendation.models import make_gat, make_query_aware_ranker
from app.graph_recommendation.training import GATTrainingConfig


def validate_query_vectors(
    pairs: Sequence[PreferencePair],
    query_vectors: Mapping[str, Sequence[float]],
    *,
    dimension: int,
) -> dict[str, list[float]]:
    """Require one finite, normalized frozen vector for every pair query."""
    if dimension < 1:
        raise ValueError("Query-vector dimension must be positive")
    required = {pair.query_id for pair in pairs}
    if set(query_vectors) != required:
        missing = sorted(required - set(query_vectors))
        extra = sorted(set(query_vectors) - required)
        raise ValueError(f"Query-vector coverage mismatch; missing={missing[:5]}, extra={extra[:5]}")
    validated = {}
    for query_id in sorted(required):
        vector = [float(value) for value in query_vectors[query_id]]
        if len(vector) != dimension or not all(math.isfinite(value) for value in vector):
            raise ValueError(f"Invalid query vector for {query_id}")
        norm = math.sqrt(sum(value * value for value in vector))
        if abs(norm - 1.0) > 1e-3:
            raise ValueError(f"Query vector is not normalized for {query_id}: {norm}")
        validated[query_id] = vector
    return validated


def train_query_aware_gat(
    graph: GraphSnapshot,
    features: FeatureData,
    pairs: list[PreferencePair],
    query_vectors: Mapping[str, Sequence[float]],
    output: Path,
    *,
    query_model: str,
    structural_embeddings=None,
    config: GATTrainingConfig = GATTrainingConfig(),
    device: str = "auto",
    evaluate_test: bool = False,
    input_bindings: Mapping[str, str] | None = None,
) -> dict:
    """Train with query text and preference nodes; test remains sealed by default."""
    import numpy as np
    import torch
    from torch.nn import functional as F

    labels = validate_pairs(graph, pairs)
    if features.node_ids != list(graph.index):
        raise ValueError("Feature rows do not match the graph snapshot")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use an empty, versioned output directory")
    if (config.learning_rate <= 0 or config.weight_decay < 0 or
            config.max_epochs < 1 or config.patience < 1 or
            not 0 <= config.dropout < 1):
        raise ValueError("Invalid training configuration")
    if not query_model.strip():
        raise ValueError("Frozen query embedding model is required")
    query_dimension = len(next(iter(query_vectors.values()))) if query_vectors else 0
    validated_queries = validate_query_vectors(labels, query_vectors, dimension=query_dimension)
    if structural_embeddings is not None:
        structural_embeddings = np.asarray(structural_embeddings)
        if structural_embeddings.shape != (len(graph.nodes), 128) or not np.isfinite(structural_embeddings).all():
            raise ValueError("Node2Vec embedding shape/values do not match the graph")

    target = "cuda" if device == "auto" and torch.cuda.is_available() else ("cpu" if device == "auto" else device)
    torch.manual_seed(config.seed)
    np.random.seed(config.seed)
    data = {name: value.to(target) for name, value in features.to_torch().items()}
    structural = (torch.as_tensor(structural_embeddings, dtype=torch.float32, device=target)
                  if structural_embeddings is not None else None)
    query_ids = sorted(validated_queries)
    query_index = {query_id: index for index, query_id in enumerate(query_ids)}
    query_matrix = np.asarray([validated_queries[query_id] for query_id in query_ids], dtype=np.float32)
    query_tensor = torch.as_tensor(query_matrix, dtype=torch.float32, device=target)

    encoder = make_gat(
        semantic_dim=data["semantic"].shape[1], structured_dim=data["structured"].shape[1],
        node2vec_dim=128 if structural is not None else None, dropout=config.dropout,
    ).to(target)
    ranker = make_query_aware_ranker(query_dimension=query_dimension, semantic_skip=True).to(target)
    optimizer = torch.optim.Adam(
        [*encoder.parameters(), *ranker.parameters()],
        lr=config.learning_rate, weight_decay=config.weight_decay,
    )
    by_split = {split: [pair for pair in labels if pair.split == split]
                for split in ("train", "validation", "test")}
    index = graph.index

    def loss_for(rows, embeddings):
        preference = torch.stack([
            embeddings[[index[node] for node in pair.preference_node_ids]].mean(dim=0)
            for pair in rows
        ])
        queries = query_tensor[[query_index[pair.query_id] for pair in rows]]
        positive = embeddings[[index[pair.positive_destination_id] for pair in rows]]
        negative = embeddings[[index[pair.negative_destination_id] for pair in rows]]
        positive_semantic = data["semantic"][[index[pair.positive_destination_id] for pair in rows]]
        negative_semantic = data["semantic"][[index[pair.negative_destination_id] for pair in rows]]
        positive_logit = ranker(preference, queries, positive, positive_semantic)
        negative_logit = ranker(preference, queries, negative, negative_semantic)
        weights = torch.tensor([pair.confidence for pair in rows], dtype=torch.float32, device=target)
        return (F.softplus(negative_logit - positive_logit) * weights).sum() / weights.sum()

    def encode():
        return encoder(data["semantic"], data["structured"], data["edge_index"], structural)

    history = []
    best_loss = float("inf")
    best_state = None
    stale = 0
    for epoch in range(config.max_epochs):
        encoder.train()
        ranker.train()
        optimizer.zero_grad()
        training_loss = loss_for(by_split["train"], encode())
        if not torch.isfinite(training_loss):
            raise FloatingPointError("Non-finite query-aware GAT training loss")
        training_loss.backward()
        torch.nn.utils.clip_grad_norm_([*encoder.parameters(), *ranker.parameters()], 1.0)
        optimizer.step()
        encoder.eval()
        ranker.eval()
        with torch.no_grad():
            validation_loss = loss_for(by_split["validation"], encode()).item()
        if not np.isfinite(validation_loss):
            raise FloatingPointError("Non-finite query-aware GAT validation loss")
        history.append({
            "epoch": epoch + 1,
            "train_loss": training_loss.item(),
            "validation_loss": validation_loss,
        })
        if validation_loss < best_loss - 1e-8:
            best_loss = validation_loss
            best_state = (copy.deepcopy(encoder.state_dict()), copy.deepcopy(ranker.state_dict()))
            stale = 0
        else:
            stale += 1
            if stale >= config.patience:
                break
    if best_state is None:
        raise RuntimeError("Query-aware GAT did not produce a checkpoint")
    encoder.load_state_dict(best_state[0])
    ranker.load_state_dict(best_state[1])
    encoder.eval()
    ranker.eval()
    with torch.no_grad():
        embeddings = encode()
        test_loss = loss_for(by_split["test"], embeddings).item() if evaluate_test else None

    output.mkdir(parents=True, exist_ok=True)
    torch.save({"encoder": encoder.state_dict(), "ranker": ranker.state_dict()}, output / "model.pt")
    np.save(output / "graph_embeddings.npy", embeddings.cpu().numpy())
    np.save(output / "query_embeddings.npy", query_matrix)
    (output / "node_index_mapping.json").write_text(json.dumps(graph.index, indent=2, sort_keys=True))
    (output / "query_index_mapping.json").write_text(json.dumps(query_index, indent=2, sort_keys=True))
    training_config = {
        **asdict(config), "device": target,
        "model": "query_aware_hybrid_gat" if structural is not None else "query_aware_independent_gat",
        "query_embedding_model": query_model,
        "query_embedding_dimension": query_dimension,
        "architecture_version": "query_aware_semantic_skip_v2",
    }
    (output / "training_config.json").write_text(json.dumps(training_config, indent=2, sort_keys=True))
    metrics = {
        "graph_sha256": graph.manifest()["sha256"],
        "train_pairs": len(by_split["train"]),
        "validation_pairs": len(by_split["validation"]),
        "test_pairs": len(by_split["test"]),
        "query_count": len(query_ids),
        "best_validation_loss": best_loss,
        "test_loss": test_loss,
        "test_evaluated": evaluate_test,
        "training_history": history,
        "experiment_type": "query_aware_transductive_pairwise_bpr",
    }
    (output / "training_metrics.json").write_text(json.dumps(metrics, indent=2))
    artifact_files = (
        "model.pt", "graph_embeddings.npy", "query_embeddings.npy",
        "node_index_mapping.json", "query_index_mapping.json",
        "training_config.json", "training_metrics.json",
    )
    artifact_manifest = {
        "schema_version": "query_aware_gat_artifact_v1",
        "graph_sha256": graph.manifest()["sha256"],
        "architecture_version": training_config["architecture_version"],
        "test_evaluated": evaluate_test,
        "input_bindings": dict(sorted((input_bindings or {}).items())),
        "file_sha256": {
            name: sha256((output / name).read_bytes()).hexdigest() for name in artifact_files
        },
    }
    (output / "artifact_manifest.json").write_text(
        json.dumps(artifact_manifest, indent=2, sort_keys=True) + "\n"
    )
    return metrics
