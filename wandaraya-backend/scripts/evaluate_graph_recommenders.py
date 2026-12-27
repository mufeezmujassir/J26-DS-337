"""Leakage-aware comparison of tourism graph recommendation models.

Validation is the default model-selection surface.  Test evaluation is sealed
behind an explicit flag and never tunes a fusion weight.  All methods rank the
same frozen, human-judged candidate universe.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import random
from statistics import fmean
from typing import Any, Mapping, Sequence

from app.graph_recommendation.graph import GraphSnapshot
from app.graph_recommendation.human_review import digest
from app.graph_recommendation.labels import PreferencePair, validate_pairs


METRIC_NAMES = ("pairwise_accuracy", "ndcg_at_5", "precision_at_5", "mrr")


@dataclass(frozen=True)
class Judgment:
    query_id: str
    attraction_id: str
    relevance: int | None
    split: str


def file_sha256(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def percentile(values: Sequence[float], probability: float) -> float:
    if not values:
        raise ValueError("Cannot calculate a percentile of an empty sample")
    ordered = sorted(float(value) for value in values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction


def bootstrap_query_confidence_intervals(
    per_query: Mapping[str, Mapping[str, float]], *, iterations: int, seed: int
) -> dict[str, dict[str, float]]:
    """Query-level percentile bootstrap; candidate rows are never resampled."""
    if iterations < 1:
        raise ValueError("bootstrap iterations must be positive")
    query_ids = sorted(per_query)
    if not query_ids:
        raise ValueError("No queries available for bootstrap")
    rng = random.Random(seed)
    samples = {metric: [] for metric in METRIC_NAMES}
    for _ in range(iterations):
        selected = [rng.choice(query_ids) for _ in query_ids]
        for metric in METRIC_NAMES:
            samples[metric].append(fmean(per_query[query_id][metric] for query_id in selected))
    return {
        metric: {
            "lower_95": percentile(values, 0.025),
            "upper_95": percentile(values, 0.975),
        }
        for metric, values in samples.items()
    }


def _stable_attraction_key(identifier: str) -> tuple[int, str]:
    raw = identifier.split(":", 1)[-1]
    try:
        return int(raw), identifier
    except ValueError:
        return 2**63 - 1, identifier


def rank_metrics(
    scores: Mapping[str, float],
    judgments: Sequence[Judgment],
    pairs: Sequence[PreferencePair],
    *,
    k: int = 5,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Calculate metrics over judged candidates; cannot-judge rows are reported but excluded."""
    if k < 1:
        raise ValueError("k must be positive")
    candidate_ids = {row.attraction_id for row in judgments}
    missing_scores = candidate_ids - set(scores)
    if missing_scores:
        raise ValueError(f"Missing scores for candidates: {sorted(missing_scores)[:5]}")
    judged = [row for row in judgments if row.relevance is not None]
    if not judged:
        raise ValueError("Query has no judged candidates")
    ranked = sorted(judged, key=lambda row: (-scores[row.attraction_id], _stable_attraction_key(row.attraction_id)))
    gains = [(2 ** int(row.relevance) - 1) for row in ranked[:k]]
    dcg = sum(gain / math.log2(index + 2) for index, gain in enumerate(gains))
    ideal = sorted((2 ** int(row.relevance) - 1 for row in judged), reverse=True)[:k]
    idcg = sum(gain / math.log2(index + 2) for index, gain in enumerate(ideal))
    relevant_top = sum(int(row.relevance) >= 2 for row in ranked[:k])
    first_relevant = next((index for index, row in enumerate(ranked, 1) if int(row.relevance) >= 2), None)

    pair_credit = 0.0
    for pair in pairs:
        positive = scores[pair.positive_destination_id]
        negative = scores[pair.negative_destination_id]
        pair_credit += 1.0 if positive > negative else (0.5 if positive == negative else 0.0)
    pairwise = pair_credit / len(pairs) if pairs else 0.0
    metrics = {
        "candidate_count": len(judgments),
        "judged_candidate_count": len(judged),
        "missing_judgment_count": len(judgments) - len(judged),
        "relevant_candidate_count": sum(int(row.relevance) >= 2 for row in judged),
        "pair_count": len(pairs),
        "pairwise_correct_credit": pair_credit,
        "pairwise_accuracy": pairwise,
        "ndcg_at_5": dcg / idcg if idcg else 0.0,
        "precision_at_5": relevant_top / k,
        "mrr": 1.0 / first_relevant if first_relevant else 0.0,
    }
    ranking = [
        {
            "rank": index,
            "attraction_id": row.attraction_id,
            "score": float(scores[row.attraction_id]),
            "relevance_0_to_3": row.relevance,
        }
        for index, row in enumerate(ranked, 1)
    ]
    return metrics, ranking


def normalize_scores(scores: Mapping[str, float]) -> dict[str, float]:
    values = list(scores.values())
    lower, upper = min(values), max(values)
    if not math.isfinite(lower) or not math.isfinite(upper):
        raise ValueError("Cannot normalize non-finite scores")
    if upper - lower <= 1e-12:
        return {identifier: 0.5 for identifier in scores}
    return {identifier: (value - lower) / (upper - lower) for identifier, value in scores.items()}


def equal_weight_fusion(
    semantic: Mapping[str, float], graph: Mapping[str, float]
) -> dict[str, float]:
    if set(semantic) != set(graph):
        raise ValueError("Fusion score universes differ")
    semantic_normalized = normalize_scores(semantic)
    graph_normalized = normalize_scores(graph)
    return {
        identifier: 0.5 * semantic_normalized[identifier] + 0.5 * graph_normalized[identifier]
        for identifier in semantic
    }


def load_judgments(path: Path) -> list[Judgment]:
    rows: list[Judgment] = []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        expected = {"query_id", "attraction_id", "relevance_0_to_3", "cannot_judge", "split"}
        if not expected.issubset(set(reader.fieldnames or [])):
            raise ValueError("Final judgments CSV has unexpected columns")
        for raw in reader:
            cannot_judge = raw["cannot_judge"].strip().casefold()
            if cannot_judge not in {"true", "false"}:
                raise ValueError("cannot_judge must be True or False")
            if cannot_judge == "true":
                if raw["relevance_0_to_3"].strip():
                    raise ValueError("Cannot-judge row contains a relevance grade")
                relevance = None
            else:
                relevance = int(raw["relevance_0_to_3"])
                if relevance not in {0, 1, 2, 3}:
                    raise ValueError("Relevance grade must be in 0..3")
            rows.append(Judgment(raw["query_id"], f"attraction:{raw['attraction_id']}", relevance, raw["split"]))
    if not rows or len({(row.query_id, row.attraction_id) for row in rows}) != len(rows):
        raise ValueError("Final judgments are empty or contain duplicate candidates")
    return rows


class GATScorer:
    def __init__(self, directory: Path, graph: GraphSnapshot):
        import numpy as np
        import torch
        from app.graph_recommendation.models import make_ranker

        mapping = load_json(directory / "node_index_mapping.json")
        if mapping != graph.index:
            raise ValueError(f"GAT node index does not match graph: {directory}")
        self.metrics = load_json(directory / "training_metrics.json")
        if self.metrics.get("graph_sha256") != graph.manifest()["sha256"]:
            raise ValueError(f"GAT graph digest does not match: {directory}")
        self.embeddings = np.load(directory / "graph_embeddings.npy", allow_pickle=False)
        if self.embeddings.shape != (len(graph.nodes), 128) or not np.isfinite(self.embeddings).all():
            raise ValueError(f"Invalid GAT embedding matrix: {directory}")
        checkpoint = torch.load(directory / "model.pt", map_location="cpu", weights_only=True)
        if set(checkpoint) != {"encoder", "ranker"}:
            raise ValueError(f"Unexpected GAT checkpoint keys: {directory}")
        self.ranker = make_ranker(dimension=self.embeddings.shape[1])
        self.ranker.load_state_dict(checkpoint["ranker"], strict=True)
        self.ranker.eval()
        self.index = graph.index
        self.directory = directory

    def score(self, preferences: Sequence[str], candidates: Sequence[str]) -> dict[str, float]:
        import torch

        if not preferences:
            raise ValueError("GAT query has no preference nodes")
        preference = self.embeddings[[self.index[item] for item in preferences]].mean(axis=0)
        preference_batch = torch.as_tensor(preference, dtype=torch.float32).repeat(len(candidates), 1)
        destination_batch = torch.as_tensor(
            self.embeddings[[self.index[item] for item in candidates]], dtype=torch.float32
        )
        with torch.no_grad():
            values = self.ranker(preference_batch, destination_batch).cpu().numpy().tolist()
        return {identifier: float(value) for identifier, value in zip(candidates, values)}


class QueryAwareGATScorer:
    """Load a query-aware checkpoint and score with runtime frozen query text."""
    def __init__(self, directory: Path, graph: GraphSnapshot,
                 semantic_vectors: Mapping[str, Sequence[float]]):
        import numpy as np
        import torch
        from app.graph_recommendation.models import make_query_aware_ranker

        mapping = load_json(directory / "node_index_mapping.json")
        if mapping != graph.index:
            raise ValueError(f"Query-aware GAT node index does not match graph: {directory}")
        self.metrics = load_json(directory / "training_metrics.json")
        if (self.metrics.get("graph_sha256") != graph.manifest()["sha256"]
                or self.metrics.get("experiment_type") != "query_aware_transductive_pairwise_bpr"):
            raise ValueError(f"Invalid query-aware GAT metrics: {directory}")
        config = load_json(directory / "training_config.json")
        if not str(config.get("model", "")).startswith("query_aware_"):
            raise ValueError(f"Invalid query-aware GAT configuration: {directory}")
        self.query_dimension = int(config["query_embedding_dimension"])
        self.query_model = str(config["query_embedding_model"])
        self.semantic_skip = config.get("architecture_version") == "query_aware_semantic_skip_v2"
        manifest_path = directory / "artifact_manifest.json"
        if self.semantic_skip:
            if not manifest_path.exists():
                raise ValueError(f"Query-aware v2 artifact manifest is missing: {directory}")
            artifact_manifest = load_json(manifest_path)
            if (artifact_manifest.get("graph_sha256") != graph.manifest()["sha256"]
                    or artifact_manifest.get("test_evaluated") is not False):
                raise ValueError(f"Invalid or test-opened query-aware artifact: {directory}")
            for name, expected in artifact_manifest.get("file_sha256", {}).items():
                if file_sha256(directory / name) != expected:
                    raise ValueError(f"Query-aware artifact digest mismatch: {name}")
        self.embeddings = np.load(directory / "graph_embeddings.npy", allow_pickle=False)
        if self.embeddings.shape != (len(graph.nodes), 128) or not np.isfinite(self.embeddings).all():
            raise ValueError(f"Invalid query-aware GAT embedding matrix: {directory}")
        query_index = load_json(directory / "query_index_mapping.json")
        query_embeddings = np.load(directory / "query_embeddings.npy", allow_pickle=False)
        if (query_embeddings.shape != (len(query_index), self.query_dimension)
                or sorted(query_index.values()) != list(range(len(query_index)))
                or not np.isfinite(query_embeddings).all()):
            raise ValueError(f"Invalid saved query embeddings: {directory}")
        checkpoint = torch.load(directory / "model.pt", map_location="cpu", weights_only=True)
        if set(checkpoint) != {"encoder", "ranker"}:
            raise ValueError(f"Unexpected query-aware checkpoint keys: {directory}")
        self.ranker = make_query_aware_ranker(
            graph_dimension=self.embeddings.shape[1], query_dimension=self.query_dimension,
            semantic_skip=self.semantic_skip,
        )
        self.ranker.load_state_dict(checkpoint["ranker"], strict=True)
        self.ranker.eval()
        self.index = graph.index
        self.semantic_vectors = semantic_vectors
        self.directory = directory

    def score(
        self, preferences: Sequence[str], query_vector: Sequence[float], candidates: Sequence[str]
    ) -> dict[str, float]:
        import numpy as np
        import torch

        if not preferences:
            raise ValueError("Query-aware GAT query has no preference nodes")
        query = np.asarray(query_vector, dtype=np.float32)
        if (query.shape != (self.query_dimension,) or not np.isfinite(query).all()
                or abs(float(np.linalg.norm(query)) - 1.0) > 1e-3):
            raise ValueError("Invalid query vector supplied to query-aware GAT")
        preference = self.embeddings[[self.index[item] for item in preferences]].mean(axis=0)
        preference_batch = torch.as_tensor(preference, dtype=torch.float32).repeat(len(candidates), 1)
        query_batch = torch.as_tensor(query, dtype=torch.float32).repeat(len(candidates), 1)
        destination_batch = torch.as_tensor(
            self.embeddings[[self.index[item] for item in candidates]], dtype=torch.float32
        )
        destination_semantic = None
        if self.semantic_skip:
            destination_semantic = torch.as_tensor(
                [self.semantic_vectors[item] for item in candidates], dtype=torch.float32
            )
        with torch.no_grad():
            values = self.ranker(
                preference_batch, query_batch, destination_batch, destination_semantic
            ).cpu().numpy().tolist()
        return {identifier: float(value) for identifier, value in zip(candidates, values)}


def _cosine_scores(matrix: Any, index: Mapping[str, int], preferences: Sequence[str], candidates: Sequence[str]) -> dict[str, float]:
    import numpy as np

    preference = np.asarray(matrix[[index[item] for item in preferences]], dtype=float).mean(axis=0)
    norm = float(np.linalg.norm(preference))
    if not math.isfinite(norm) or norm <= 0:
        raise ValueError("Preference vector has zero or invalid norm")
    preference /= norm
    result = {}
    for candidate in candidates:
        vector = np.asarray(matrix[index[candidate]], dtype=float)
        candidate_norm = float(np.linalg.norm(vector))
        if not math.isfinite(candidate_norm) or candidate_norm <= 0:
            raise ValueError(f"Candidate vector has zero or invalid norm: {candidate}")
        result[candidate] = float(preference @ (vector / candidate_norm))
    return result


def _taxonomy_scores(graph: GraphSnapshot, preferences: Sequence[str], candidates: Sequence[str]) -> dict[str, float]:
    neighbors: dict[str, set[str]] = defaultdict(set)
    for edge in graph.edges:
        neighbors[edge.source].add(edge.target)
        neighbors[edge.target].add(edge.source)
    return {
        candidate: sum(candidate in neighbors[preference] for preference in preferences) / len(preferences)
        for candidate in candidates
    }


def _validate_inputs(
    graph: GraphSnapshot,
    review_packet: Path,
    labels: Path,
    semantic_vectors_path: Path,
) -> tuple[dict[str, Any], list[Judgment], list[PreferencePair], dict[str, list[float]], dict[str, Any], dict[str, Any]]:
    graph_digest = graph.manifest()["sha256"]
    pool = load_json(review_packet / "pool_private.json")
    label_manifest = load_json(labels / "manifest.json")
    if pool.get("graph_sha256") != graph_digest or label_manifest.get("graph_sha256") != graph_digest:
        raise ValueError("Graph digest differs across review/label artifacts")
    if label_manifest.get("pool_sha256") != digest(pool):
        raise ValueError("Frozen review pool digest differs from label manifest")

    sources = load_json(review_packet / "sources_private.json")
    pool_keys = {(row["query_id"], str(row["attraction_id"])) for row in pool["rows"]}
    source_keys = {(row["query_id"], str(row["attraction_id"])) for row in sources}
    if source_keys != pool_keys or len(source_keys) != len(sources):
        raise ValueError("Frozen retrieval sources do not exactly cover the review pool")

    judgments = load_judgments(labels / "final_judgments.csv")
    judgment_keys = {(row.query_id, row.attraction_id.split(":", 1)[1]) for row in judgments}
    if judgment_keys != pool_keys:
        raise ValueError("Final judgments do not exactly cover the frozen review pool")

    raw_pairs = load_json(labels / "preference_pairs.json")
    pairs = [PreferencePair(**{**row, "preference_node_ids": tuple(row["preference_node_ids"])}) for row in raw_pairs]
    validate_pairs(graph, pairs)

    semantic_manifest = load_json(semantic_vectors_path.parent / "manifest.json")
    if semantic_manifest.get("graph_sha256") != graph_digest:
        raise ValueError("Semantic vectors were exported from a different graph")
    if semantic_manifest.get("semantic_vectors_sha256") != file_sha256(semantic_vectors_path):
        raise ValueError("Semantic vector file digest does not match its manifest")
    semantic_vectors = load_json(semantic_vectors_path)
    attraction_ids = {node.id for node in graph.nodes if node.entity_type == "attraction"}
    unknown_vector_ids = set(semantic_vectors) - set(graph.index)
    missing_attraction_ids = attraction_ids - set(semantic_vectors)
    if unknown_vector_ids or missing_attraction_ids:
        raise ValueError("Semantic vectors contain unknown nodes or do not cover every graph attraction")
    exclusion_path = labels / "no_positive_exclusions.json"
    exclusion_report = load_json(exclusion_path) if exclusion_path.exists() else {
        "excluded_from_pairwise_training": [],
        "retained_in_final_judgments": True,
        "retained_for_abstention_evaluation": True,
        "evidence_counts": {},
    }
    excluded = exclusion_report.get("excluded_from_pairwise_training")
    if not isinstance(excluded, list) or len(excluded) != len(set(excluded)):
        raise ValueError("Invalid no-positive exclusion report")
    if (exclusion_report.get("retained_in_final_judgments") is not True
            or exclusion_report.get("retained_for_abstention_evaluation") is not True):
        raise ValueError("No-positive judgments must remain available for abstention evaluation")
    if set(excluded) - set(pool["splits"]):
        raise ValueError("No-positive exclusion report contains unknown query IDs")
    pair_query_ids = {pair.query_id for pair in pairs}
    if set(excluded) & pair_query_ids:
        raise ValueError("Excluded no-positive query unexpectedly has training pairs")
    return pool, judgments, pairs, semantic_vectors, semantic_manifest, exclusion_report


def evaluate(args: argparse.Namespace) -> dict[str, Any]:
    if args.split == "test" and not args.allow_test_evaluation:
        raise ValueError("Test split is sealed; pass --allow-test-evaluation only after model selection is frozen")
    if args.output.exists():
        raise FileExistsError("Evaluation output already exists; use a new versioned path")

    graph = GraphSnapshot.from_dict(load_json(args.graph))
    pool, judgments, all_pairs, semantic_vectors, semantic_manifest, exclusion_report = _validate_inputs(
        graph, args.review_packet, args.labels, args.semantic_vectors
    )
    query_records = {row["query_id"]: row for row in pool["queries"]}
    excluded_all = set(exclusion_report["excluded_from_pairwise_training"])
    excluded_in_split = sorted(
        query_id for query_id in excluded_all if pool["splits"][query_id] == args.split
    )
    query_ids = sorted(
        query_id for query_id, split in pool["splits"].items()
        if split == args.split and query_id not in excluded_all
    )
    if not query_ids:
        raise ValueError(f"No queries assigned to split {args.split}")
    selected_judgments = [
        row for row in judgments if row.split == args.split and row.query_id not in excluded_all
    ]
    selected_pairs = [row for row in all_pairs if row.split == args.split]
    by_query_judgments: dict[str, list[Judgment]] = defaultdict(list)
    by_query_pairs: dict[str, list[PreferencePair]] = defaultdict(list)
    for row in selected_judgments:
        by_query_judgments[row.query_id].append(row)
    for row in selected_pairs:
        by_query_pairs[row.query_id].append(row)
    if set(by_query_judgments) != set(query_ids) or set(by_query_pairs) != set(query_ids):
        raise ValueError("Selected judgments/pairs do not cover every split query")

    import numpy as np
    node2vec_index = load_json(args.node2vec / "node_index_mapping.json")
    node2vec_metrics = load_json(args.node2vec / "training_metrics.json")
    if node2vec_index != graph.index or node2vec_metrics.get("graph_sha256") != graph.manifest()["sha256"]:
        raise ValueError("Node2Vec artifacts do not match the frozen graph")
    node2vec_embeddings = np.load(args.node2vec / "node2vec_embeddings.npy", allow_pickle=False)
    if node2vec_embeddings.shape != (len(graph.nodes), 128) or not np.isfinite(node2vec_embeddings).all():
        raise ValueError("Invalid Node2Vec embedding matrix")

    independent = GATScorer(args.independent_gat, graph)
    hybrid = GATScorer(args.hybrid_gat, graph)
    query_aware = (QueryAwareGATScorer(args.query_aware_gat, graph, semantic_vectors)
                   if args.query_aware_gat else None)
    graph_choice = min(
        (("independent_gat", independent), ("hybrid_gat", hybrid)),
        key=lambda item: float(item[1].metrics["best_validation_loss"]),
    )

    from app.knowledge_base.embeddings.embedding_service import AttractionEmbeddingService
    if AttractionEmbeddingService.MODEL_NAME != semantic_manifest.get("embedding_model"):
        raise ValueError("Configured query model differs from frozen attraction embedding model")
    if query_aware and query_aware.query_model != AttractionEmbeddingService.MODEL_NAME:
        raise ValueError("Query-aware checkpoint uses a different query embedding model")

    model_query_scores: dict[str, dict[str, dict[str, float]]] = defaultdict(dict)
    for query_id in query_ids:
        query = query_records[query_id]
        preferences = list(query["preference_node_ids"])
        candidates = sorted(
            (row.attraction_id for row in by_query_judgments[query_id]), key=_stable_attraction_key
        )
        query_vector = AttractionEmbeddingService.encode_query(query["query"]).vector
        if len(query_vector) != int(semantic_manifest["vector_dimension"]):
            raise ValueError(f"Unexpected query vector dimension for {query_id}")
        semantic = {
            candidate: float(np.dot(query_vector, semantic_vectors[candidate]))
            for candidate in candidates
        }
        model_query_scores["semantic"][query_id] = semantic
        model_query_scores["taxonomy_rule"][query_id] = _taxonomy_scores(graph, preferences, candidates)
        model_query_scores["node2vec"][query_id] = _cosine_scores(
            node2vec_embeddings, node2vec_index, preferences, candidates
        )
        model_query_scores["independent_gat"][query_id] = independent.score(preferences, candidates)
        model_query_scores["hybrid_gat"][query_id] = hybrid.score(preferences, candidates)
        if query_aware:
            model_query_scores["query_aware_gat"][query_id] = query_aware.score(
                preferences, query_vector, candidates
            )
        model_query_scores["semantic_graph_fusion"][query_id] = equal_weight_fusion(
            semantic, model_query_scores[graph_choice[0]][query_id]
        )

    model_reports: dict[str, Any] = {}
    for model_name, by_query_scores in model_query_scores.items():
        per_query = {}
        bootstrap_input = {}
        total_pair_credit = 0.0
        total_pairs = 0
        for query_id in query_ids:
            metrics, ranking = rank_metrics(
                by_query_scores[query_id], by_query_judgments[query_id], by_query_pairs[query_id]
            )
            total_pair_credit += metrics["pairwise_correct_credit"]
            total_pairs += metrics["pair_count"]
            bootstrap_input[query_id] = {name: float(metrics[name]) for name in METRIC_NAMES}
            public_metrics = {key: value for key, value in metrics.items() if key != "pairwise_correct_credit"}
            per_query[query_id] = {
                "query": query_records[query_id]["query"],
                "preference_node_ids": query_records[query_id]["preference_node_ids"],
                **public_metrics,
                "missing_judgment_attraction_ids": sorted(
                    (row.attraction_id for row in by_query_judgments[query_id] if row.relevance is None),
                    key=_stable_attraction_key,
                ),
                "ranked_judged_candidates": ranking,
            }
        aggregate = {name: fmean(row[name] for row in bootstrap_input.values()) for name in METRIC_NAMES}
        aggregate["micro_pairwise_accuracy"] = total_pair_credit / total_pairs
        aggregate["query_count"] = len(query_ids)
        aggregate["candidate_count"] = sum(row["candidate_count"] for row in per_query.values())
        aggregate["judged_candidate_count"] = sum(row["judged_candidate_count"] for row in per_query.values())
        aggregate["missing_judgment_count"] = sum(row["missing_judgment_count"] for row in per_query.values())
        aggregate["pair_count"] = total_pairs
        model_reports[model_name] = {
            "aggregate": aggregate,
            "bootstrap_95_ci": bootstrap_query_confidence_intervals(
                bootstrap_input, iterations=args.bootstrap_iterations, seed=args.bootstrap_seed
            ),
            "per_query": per_query,
        }

    warnings = []
    if len(query_ids) < 10:
        warnings.append(
            f"Only {len(query_ids)} query groups are in this split; query-level confidence intervals are unstable."
        )
    if args.split == "test":
        warnings.append("The sealed test split has been opened; do not use this result for further tuning.")
    warnings.append(
        "semantic_graph_fusion is an uncalibrated 0.5/0.5 per-query min-max fusion for comparison only."
    )
    warnings.append(
        "Metrics are judged-pool ranking metrics over semantic, Node2Vec, and background pooled candidates; "
        "they do not estimate full-corpus recall."
    )
    if excluded_in_split:
        warnings.append(
            f"{len(excluded_in_split)} human-reviewed no-positive queries are excluded from pairwise/ranking "
            "metrics and retained separately for abstention analysis."
        )
    abstention_queries = {}
    for query_id in excluded_in_split:
        rows = [row for row in judgments if row.query_id == query_id]
        abstention_queries[query_id] = {
            "query": query_records[query_id]["query"],
            "candidate_count": len(rows),
            "judged_negative_count": sum(
                row.relevance is not None and row.relevance <= 1 for row in rows
            ),
            "judged_positive_count": sum(
                row.relevance is not None and row.relevance >= 2 for row in rows
            ),
            "cannot_judge_count": sum(row.relevance is None for row in rows),
        }
    report = {
        "schema_version": "graph_recommender_evaluation_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "split": args.split,
        "test_split_opened": args.split == "test",
        "graph_sha256": graph.manifest()["sha256"],
        "label_manifest_sha256": file_sha256(args.labels / "manifest.json"),
        "final_judgments_sha256": file_sha256(args.labels / "final_judgments.csv"),
        "preference_pairs_sha256": file_sha256(args.labels / "preference_pairs.json"),
        "semantic_vectors_sha256": semantic_manifest["semantic_vectors_sha256"],
        "node2vec_embeddings_sha256": file_sha256(args.node2vec / "node2vec_embeddings.npy"),
        "independent_gat_model_sha256": file_sha256(args.independent_gat / "model.pt"),
        "hybrid_gat_model_sha256": file_sha256(args.hybrid_gat / "model.pt"),
        "query_aware_gat_model_sha256": (
            file_sha256(args.query_aware_gat / "model.pt") if args.query_aware_gat else None
        ),
        "fusion_graph_model": graph_choice[0],
        "fusion_policy": "equal_weight_per_query_minmax_v1",
        "relevance_threshold": 2,
        "gain": "2^relevance-1",
        "precision_denominator": 5,
        "bootstrap": {
            "unit": "query",
            "iterations": args.bootstrap_iterations,
            "seed": args.bootstrap_seed,
            "method": "percentile_95",
        },
        "warnings": warnings,
        "excluded_no_positive_queries_in_split": excluded_in_split,
        "abstention_queries": abstention_queries,
        "models": model_reports,
        "postgresql_writes_executed": False,
        "qdrant_writes_executed": False,
        "production_ranking_changed": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    summary = {
        "split": args.split,
        "test_split_opened": report["test_split_opened"],
        "fusion_graph_model": graph_choice[0],
        "warnings": warnings,
        "excluded_no_positive_queries_in_split": excluded_in_split,
        "models": {name: value["aggregate"] for name, value in model_reports.items()},
        "output": str(args.output),
    }
    return summary


def parser() -> argparse.ArgumentParser:
    value = argparse.ArgumentParser(description=__doc__)
    value.add_argument("--graph", type=Path, required=True)
    value.add_argument("--review-packet", type=Path, required=True)
    value.add_argument("--labels", type=Path, required=True)
    value.add_argument("--semantic-vectors", type=Path, required=True)
    value.add_argument("--node2vec", type=Path, required=True)
    value.add_argument("--independent-gat", type=Path, required=True)
    value.add_argument("--hybrid-gat", type=Path, required=True)
    value.add_argument("--query-aware-gat", type=Path,
                       help="Optional query-text-conditioned GAT checkpoint")
    value.add_argument("--split", choices=("validation", "test"), default="validation")
    value.add_argument("--allow-test-evaluation", action="store_true")
    value.add_argument("--bootstrap-iterations", type=int, default=2000)
    value.add_argument("--bootstrap-seed", type=int, default=20261213)
    value.add_argument("--output", type=Path, required=True)
    return value


def main() -> None:
    args = parser().parse_args()
    try:
        result = evaluate(args)
    except (FileExistsError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
