"""Independent GAT, Node2Vec-conditioned GAT, and pairwise ranking head.

Torch and PyG are imported lazily so graph extraction does not load ML stacks.
"""
from __future__ import annotations


def make_gat(*, semantic_dim: int = 1024, structured_dim: int = 7,
             node2vec_dim: int | None = None, output_dim: int = 128,
             dropout: float = 0.2):
    import torch
    from torch import nn
    from torch.nn import functional as F
    from torch_geometric.nn import GATConv

    if output_dim < 1 or not 0 <= dropout < 1:
        raise ValueError("Invalid GAT output dimension or dropout")

    class TourismGAT(nn.Module):
        def __init__(self):
            super().__init__()
            self.semantic_project = nn.Linear(semantic_dim, 128)
            self.structured_project = nn.Linear(structured_dim, 64)
            self.structural_project = nn.Linear(node2vec_dim, 64) if node2vec_dim is not None else None
            fusion_input = 256 if self.structural_project is not None else 192
            self.fusion = nn.Linear(fusion_input, 128)
            self.conv1 = GATConv(128, 64, heads=4, concat=True, dropout=dropout, add_self_loops=True)
            self.conv2 = GATConv(256, output_dim, heads=1, concat=False, dropout=dropout,
                                 add_self_loops=True)
            self.dropout = dropout

        def forward(self, semantic, structured, edge_index, structural=None):
            parts = [F.relu(self.semantic_project(semantic)),
                     F.relu(self.structured_project(structured))]
            if self.structural_project is not None:
                if structural is None or structural.shape[0] != semantic.shape[0]:
                    raise ValueError("Node2Vec rows must align with graph node ordering")
                parts.insert(0, F.relu(self.structural_project(structural)))
            elif structural is not None:
                raise ValueError("Independent GAT must not receive Node2Vec features")
            x = F.relu(self.fusion(torch.cat(parts, dim=-1)))
            x = F.dropout(x, p=self.dropout, training=self.training)
            x = F.elu(self.conv1(x, edge_index))
            x = F.dropout(x, p=self.dropout, training=self.training)
            return F.normalize(self.conv2(x, edge_index), p=2, dim=-1)

    return TourismGAT()


def make_ranker(*, dimension: int = 128):
    from torch import nn
    from torch.nn import functional as F
    import torch

    class PairwiseRanker(nn.Module):
        def __init__(self):
            super().__init__()
            self.preference = nn.Sequential(nn.Linear(dimension, dimension), nn.ReLU(),
                                            nn.Linear(dimension, dimension))
            self.scorer = nn.Sequential(nn.Linear(4 * dimension, 256), nn.ReLU(),
                                        nn.Linear(256, 64), nn.ReLU(), nn.Linear(64, 1))

        def forward(self, preference, destination):
            p = F.normalize(self.preference(preference), p=2, dim=-1)
            d = F.normalize(destination, p=2, dim=-1)
            return self.scorer(torch.cat((p, d, (p - d).abs(), p * d), dim=-1)).squeeze(-1)

    return PairwiseRanker()


def bpr_loss(positive_logits, negative_logits):
    from torch.nn import functional as F
    return F.softplus(negative_logits - positive_logits).mean()
