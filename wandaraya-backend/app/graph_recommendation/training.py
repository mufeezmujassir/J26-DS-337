"""Full-batch supervised GAT training with strict genuine-label and split gates."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path

from app.graph_recommendation.features import FeatureData
from app.graph_recommendation.graph import GraphSnapshot
from app.graph_recommendation.labels import PreferencePair, validate_pairs
from app.graph_recommendation.models import make_gat, make_ranker


@dataclass(frozen=True)
class GATTrainingConfig:
    learning_rate: float = 0.001
    weight_decay: float = 0.0001
    max_epochs: int = 200
    patience: int = 20
    dropout: float = 0.2
    seed: int = 42


def train_gat(graph: GraphSnapshot, features: FeatureData, pairs: list[PreferencePair],
              output: Path, *, structural_embeddings=None,
              config: GATTrainingConfig = GATTrainingConfig(), device: str = "auto",
              evaluate_test: bool = False) -> dict:
    """Train only against explicit pairwise judgments; seal test by default.

    This is a transductive experiment: all nodes are visible, but test labels
    never enter gradients or early stopping. Both variants use the same routine.
    """
    import copy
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
    encoder = make_gat(semantic_dim=data["semantic"].shape[1],
                       structured_dim=data["structured"].shape[1],
                       node2vec_dim=128 if structural is not None else None,
                       dropout=config.dropout).to(target)
    ranker = make_ranker().to(target)
    optimizer = torch.optim.Adam([*encoder.parameters(), *ranker.parameters()],
                                 lr=config.learning_rate, weight_decay=config.weight_decay)
    by_split = {split: [p for p in labels if p.split == split]
                for split in ("train", "validation", "test")}
    index = graph.index

    def loss_for(rows, embeddings):
        preference = torch.stack([embeddings[[index[n] for n in p.preference_node_ids]].mean(dim=0)
                                  for p in rows])
        positive = embeddings[[index[p.positive_destination_id] for p in rows]]
        negative = embeddings[[index[p.negative_destination_id] for p in rows]]
        positive_logit = ranker(preference, positive)
        negative_logit = ranker(preference, negative)
        weights = torch.tensor([p.confidence for p in rows], dtype=torch.float32, device=target)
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
            raise FloatingPointError("Non-finite GAT training loss")
        training_loss.backward()
        torch.nn.utils.clip_grad_norm_([*encoder.parameters(), *ranker.parameters()], 1.0)
        optimizer.step()
        encoder.eval()
        ranker.eval()
        with torch.no_grad():
            validation_loss = loss_for(by_split["validation"], encode()).item()
        if not np.isfinite(validation_loss):
            raise FloatingPointError("Non-finite GAT validation loss")
        history.append({"epoch": epoch + 1, "train_loss": training_loss.item(),
                        "validation_loss": validation_loss})
        if validation_loss < best_loss - 1e-8:
            best_loss = validation_loss
            best_state = (copy.deepcopy(encoder.state_dict()), copy.deepcopy(ranker.state_dict()))
            stale = 0
        else:
            stale += 1
            if stale >= config.patience:
                break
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
    (output / "node_index_mapping.json").write_text(json.dumps(graph.index, indent=2, sort_keys=True))
    (output / "training_config.json").write_text(json.dumps({**asdict(config), "device": target,
                                                               "model": "hybrid" if structural is not None else "independent_gat"}, indent=2))
    metrics = {"graph_sha256": graph.manifest()["sha256"], "train_pairs": len(by_split["train"]),
               "validation_pairs": len(by_split["validation"]), "test_pairs": len(by_split["test"]),
               "best_validation_loss": best_loss, "test_loss": test_loss,
               "test_evaluated": evaluate_test,
               "training_history": history, "experiment_type": "transductive_pairwise_bpr"}
    (output / "training_metrics.json").write_text(json.dumps(metrics, indent=2))
    return metrics
