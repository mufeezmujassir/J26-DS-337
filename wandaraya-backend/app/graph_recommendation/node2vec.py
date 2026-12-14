"""Offline Node2Vec training on a documented homogeneous graph projection."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path

from app.graph_recommendation.graph import GraphSnapshot


@dataclass(frozen=True)
class Node2VecConfig:
    embedding_dim: int = 128
    walk_length: int = 40
    context_size: int = 5
    walks_per_node: int = 10
    p: float = 1.0
    q: float = 1.0
    num_negative_samples: int = 5
    batch_size: int = 128
    learning_rate: float = 0.01
    epochs: int = 30
    seed: int = 42


def train_node2vec(graph: GraphSnapshot, output: Path, config: Node2VecConfig = Node2VecConfig(),
                   *, device: str = "auto") -> dict:
    import numpy as np
    import torch
    from torch_geometric.nn import Node2Vec

    graph.validate()
    if len(graph.nodes) < 2 or not graph.edges:
        raise ValueError("Node2Vec requires a nonempty connected graph projection")
    if config.walk_length < config.context_size or config.context_size < 2 or config.epochs < 1:
        raise ValueError("Invalid walk/context/epoch configuration")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use an empty, versioned output directory")
    torch.manual_seed(config.seed)
    np.random.seed(config.seed)
    target = "cuda" if device == "auto" and torch.cuda.is_available() else ("cpu" if device == "auto" else device)
    pairs = graph.homogeneous_projection()
    connected = sorted({i for pair in pairs for i in pair})
    compact = {original: i for i, original in enumerate(connected)}
    edge_index = torch.tensor([(compact[a], compact[b]) for a, b in pairs],
                              dtype=torch.long).T.contiguous()
    try:
        model = Node2Vec(
            edge_index, embedding_dim=config.embedding_dim, walk_length=config.walk_length,
            context_size=config.context_size, walks_per_node=config.walks_per_node,
            p=config.p, q=config.q, num_negative_samples=config.num_negative_samples,
            num_nodes=len(connected), sparse=True,
        ).to(target)
    except ImportError as exc:
        raise RuntimeError("Install a PyG random-walk extension matching this exact Torch/CUDA build. "
                           "Biased walks (p or q != 1) require torch-cluster.") from exc
    loader = model.loader(batch_size=config.batch_size, shuffle=True, num_workers=0)
    optimizer = torch.optim.SparseAdam(model.parameters(), lr=config.learning_rate)
    losses = []
    for _ in range(config.epochs):
        model.train()
        total, count = 0.0, 0
        for positive, negative in loader:
            optimizer.zero_grad()
            loss = model.loss(positive.to(target), negative.to(target))
            if not torch.isfinite(loss):
                raise FloatingPointError("Node2Vec training loss is non-finite")
            loss.backward()
            optimizer.step()
            total += loss.item() * positive.size(0)
            count += positive.size(0)
        losses.append(total / count)
    model.eval()
    with torch.no_grad():
        connected_embeddings = torch.nn.functional.normalize(model().detach().cpu(), p=2, dim=-1).numpy()
    embeddings = np.zeros((len(graph.nodes), config.embedding_dim), dtype=np.float32)
    embeddings[connected] = connected_embeddings
    if not np.isfinite(embeddings).all() or embeddings.shape != (len(graph.nodes), config.embedding_dim):
        raise FloatingPointError("Invalid Node2Vec embedding artifact")
    output.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), output / "node2vec_model.pt")
    np.save(output / "node2vec_embeddings.npy", embeddings)
    (output / "node_index_mapping.json").write_text(json.dumps(graph.index, indent=2, sort_keys=True))
    (output / "trained_node_indices.json").write_text(json.dumps(connected))
    (output / "training_config.json").write_text(json.dumps({**asdict(config), "device": target}, indent=2))
    metrics = {"training_loss_by_epoch": losses, "graph_sha256": graph.manifest()["sha256"],
               "torch_version": torch.__version__, "projection": "symmetric_unweighted_all_types",
               "isolated_nodes_without_embedding": len(graph.nodes) - len(connected)}
    (output / "training_metrics.json").write_text(json.dumps(metrics, indent=2))
    return metrics
