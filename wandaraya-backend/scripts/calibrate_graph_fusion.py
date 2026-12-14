"""Fit graph-score calibration on train and select fusion weight on validation.

The sealed test split is never loaded for scoring or selection.  Candidate-level
Platt scaling is fitted from train judgments; alpha is selected from a fixed
grid using validation NDCG@5 with a semantic pairwise-accuracy guard.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from statistics import fmean
from typing import Any, Mapping

from app.graph_recommendation.graph import GraphSnapshot
from scripts.evaluate_graph_recommenders import (
    GATScorer, Judgment, METRIC_NAMES, _stable_attraction_key, _validate_inputs,
    bootstrap_query_confidence_intervals, file_sha256, load_json, rank_metrics,
)


def semantic_probability(score: float) -> float:
    return max(0.0, min(1.0, (float(score) + 1.0) / 2.0))


def graph_probability(score: float, *, coefficient: float, intercept: float) -> float:
    import math

    value = coefficient * float(score) + intercept
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exp_value = math.exp(value)
    return exp_value / (1.0 + exp_value)


def fuse_scores(
    semantic: Mapping[str, float], graph: Mapping[str, float], *, alpha: float
) -> dict[str, float]:
    if not 0.0 <= alpha <= 1.0 or set(semantic) != set(graph):
        raise ValueError("Invalid fusion alpha or mismatched candidate universe")
    return {
        identifier: alpha * semantic[identifier] + (1.0 - alpha) * graph[identifier]
        for identifier in semantic
    }


def select_alpha(
    grid: list[dict[str, Any]], *, semantic_pairwise_accuracy: float, max_pairwise_drop: float
) -> dict[str, Any]:
    eligible = [
        row for row in grid
        if row["aggregate"]["pairwise_accuracy"]
        >= semantic_pairwise_accuracy - max_pairwise_drop - 1e-12
    ]
    if not eligible:
        raise ValueError("No fusion weight satisfies the semantic pairwise-accuracy guard")
    return max(
        eligible,
        key=lambda row: (
            row["aggregate"]["ndcg_at_5"],
            row["aggregate"]["pairwise_accuracy"],
            row["aggregate"]["mrr"],
            row["alpha"],
        ),
    )


def _aggregate(
    score_by_query: Mapping[str, Mapping[str, float]],
    judgments_by_query: Mapping[str, list[Judgment]],
    pairs_by_query: Mapping[str, list[Any]],
) -> tuple[dict[str, float], dict[str, dict[str, float]]]:
    per_query: dict[str, dict[str, float]] = {}
    pair_credit = 0.0
    pair_count = 0
    for query_id in sorted(score_by_query):
        metrics, _ = rank_metrics(
            score_by_query[query_id], judgments_by_query[query_id], pairs_by_query[query_id]
        )
        per_query[query_id] = {name: float(metrics[name]) for name in METRIC_NAMES}
        pair_credit += float(metrics["pairwise_correct_credit"])
        pair_count += int(metrics["pair_count"])
    aggregate = {name: fmean(row[name] for row in per_query.values()) for name in METRIC_NAMES}
    aggregate["micro_pairwise_accuracy"] = pair_credit / pair_count
    aggregate["query_count"] = len(per_query)
    aggregate["pair_count"] = pair_count
    return aggregate, per_query


def _scores_for_split(
    split: str,
    *,
    pool: dict[str, Any],
    judgments: list[Judgment],
    pairs: list[Any],
    excluded: set[str],
    semantic_vectors: Mapping[str, list[float]],
    graph_scorer: GATScorer,
) -> tuple[dict[str, dict[str, float]], dict[str, dict[str, float]],
           dict[str, list[Judgment]], dict[str, list[Any]]]:
    import numpy as np
    from app.knowledge_base.embeddings.embedding_service import AttractionEmbeddingService

    query_records = {row["query_id"]: row for row in pool["queries"]}
    query_ids = sorted(
        query_id for query_id, assigned in pool["splits"].items()
        if assigned == split and query_id not in excluded
    )
    judgments_by_query: dict[str, list[Judgment]] = defaultdict(list)
    pairs_by_query: dict[str, list[Any]] = defaultdict(list)
    for row in judgments:
        if row.query_id in query_ids:
            judgments_by_query[row.query_id].append(row)
    for pair in pairs:
        if pair.query_id in query_ids:
            pairs_by_query[pair.query_id].append(pair)
    if set(judgments_by_query) != set(query_ids) or set(pairs_by_query) != set(query_ids):
        raise ValueError(f"{split} judgments/pairs do not cover every balanced query")

    semantic_scores: dict[str, dict[str, float]] = {}
    graph_scores: dict[str, dict[str, float]] = {}
    for query_id in query_ids:
        query = query_records[query_id]
        candidates = sorted(
            (row.attraction_id for row in judgments_by_query[query_id]),
            key=_stable_attraction_key,
        )
        query_vector = AttractionEmbeddingService.encode_query(query["query"]).vector
        semantic_scores[query_id] = {
            candidate: float(np.dot(query_vector, semantic_vectors[candidate]))
            for candidate in candidates
        }
        graph_scores[query_id] = graph_scorer.score(query["preference_node_ids"], candidates)
    return semantic_scores, graph_scores, judgments_by_query, pairs_by_query


def calibrate(args: argparse.Namespace) -> dict[str, Any]:
    if args.output.exists() and any(args.output.iterdir()):
        raise FileExistsError("Use a new, empty calibration output directory")
    if args.alpha_step <= 0 or args.alpha_step > 1:
        raise ValueError("alpha_step must be in (0, 1]")
    if args.max_pairwise_drop < 0:
        raise ValueError("max_pairwise_drop cannot be negative")

    graph = GraphSnapshot.from_dict(load_json(args.graph))
    pool, judgments, pairs, semantic_vectors, semantic_manifest, exclusions = _validate_inputs(
        graph, args.review_packet, args.labels, args.semantic_vectors
    )
    excluded = set(exclusions["excluded_from_pairwise_training"])
    scorer = GATScorer(args.graph_model, graph)
    train_semantic, train_graph, train_judgments, _ = _scores_for_split(
        "train", pool=pool, judgments=judgments, pairs=pairs, excluded=excluded,
        semantic_vectors=semantic_vectors, graph_scorer=scorer,
    )
    validation_semantic, validation_graph, validation_judgments, validation_pairs = _scores_for_split(
        "validation", pool=pool, judgments=judgments, pairs=pairs, excluded=excluded,
        semantic_vectors=semantic_vectors, graph_scorer=scorer,
    )

    x, y = [], []
    for query_id, rows in train_judgments.items():
        for row in rows:
            if row.relevance is None:
                continue
            x.append([train_graph[query_id][row.attraction_id]])
            y.append(int(row.relevance >= 2))
    if not x or len(set(y)) != 2:
        raise ValueError("Train judgments need both relevant and irrelevant classes for calibration")
    from sklearn.linear_model import LogisticRegression

    platt = LogisticRegression(
        C=args.platt_c, class_weight="balanced", solver="lbfgs",
        max_iter=2000, random_state=args.seed,
    ).fit(x, y)
    coefficient = float(platt.coef_[0][0])
    intercept = float(platt.intercept_[0])

    semantic_probability_by_query = {
        query_id: {identifier: semantic_probability(score) for identifier, score in scores.items()}
        for query_id, scores in validation_semantic.items()
    }
    graph_probability_by_query = {
        query_id: {
            identifier: graph_probability(score, coefficient=coefficient, intercept=intercept)
            for identifier, score in scores.items()
        }
        for query_id, scores in validation_graph.items()
    }
    semantic_aggregate, semantic_per_query = _aggregate(
        semantic_probability_by_query, validation_judgments, validation_pairs
    )

    steps = round(1.0 / args.alpha_step)
    alphas = sorted(set([0.0, 1.0] + [round(index * args.alpha_step, 10) for index in range(steps + 1)]))
    grid = []
    per_query_by_alpha = {}
    for alpha in alphas:
        fused = {
            query_id: fuse_scores(
                semantic_probability_by_query[query_id], graph_probability_by_query[query_id], alpha=alpha
            )
            for query_id in semantic_probability_by_query
        }
        aggregate, per_query = _aggregate(fused, validation_judgments, validation_pairs)
        grid.append({"alpha": alpha, "graph_weight": 1.0 - alpha, "aggregate": aggregate})
        per_query_by_alpha[str(alpha)] = per_query
    selected = select_alpha(
        grid, semantic_pairwise_accuracy=semantic_aggregate["pairwise_accuracy"],
        max_pairwise_drop=args.max_pairwise_drop,
    )
    selected_per_query = per_query_by_alpha[str(selected["alpha"])]

    report = {
        "schema_version": "graph_fusion_validation_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "test_split_opened": False,
        "train_query_count": len(train_semantic),
        "validation_query_count": len(validation_semantic),
        "excluded_no_positive_query_count": len(excluded),
        "platt_training_candidates": len(y),
        "platt_positive_candidates": sum(y),
        "platt_negative_candidates": len(y) - sum(y),
        "semantic_baseline": semantic_aggregate,
        "semantic_bootstrap_95_ci": bootstrap_query_confidence_intervals(
            semantic_per_query, iterations=args.bootstrap_iterations, seed=args.seed
        ),
        "alpha_grid": grid,
        "selected": selected,
        "selected_bootstrap_95_ci": bootstrap_query_confidence_intervals(
            selected_per_query, iterations=args.bootstrap_iterations, seed=args.seed
        ),
        "selection_policy": {
            "primary": "maximize_macro_ndcg_at_5",
            "guard": "macro_pairwise_accuracy_not_below_semantic_minus_max_pairwise_drop",
            "max_pairwise_drop": args.max_pairwise_drop,
            "tie_breakers": ["pairwise_accuracy", "mrr", "larger_semantic_alpha"],
        },
        "warning": "Selection uses validation only; test remains sealed. Alpha 1.0 means semantic-only.",
    }
    calibration = {
        "schema_version": "semantic_graph_fusion_calibration_v1",
        "graph_sha256": graph.manifest()["sha256"],
        "label_manifest_sha256": file_sha256(args.labels / "manifest.json"),
        "semantic_vectors_sha256": semantic_manifest["semantic_vectors_sha256"],
        "graph_model_sha256": file_sha256(args.graph_model / "model.pt"),
        "graph_model_directory": str(args.graph_model),
        "platt": {
            "coefficient": coefficient,
            "intercept": intercept,
            "class_weight": "balanced",
            "C": args.platt_c,
            "fit_split": "train",
        },
        "semantic_alpha": selected["alpha"],
        "graph_alpha": selected["graph_weight"],
        "selection_split": "validation",
        "test_evaluated": False,
        "production_ranking_enabled": False,
    }
    args.output.mkdir(parents=True, exist_ok=True)
    calibration_bytes = (json.dumps(calibration, indent=2, sort_keys=True) + "\n").encode("utf-8")
    (args.output / "calibration.json").write_bytes(calibration_bytes)
    (args.output / "validation_report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "schema_version": "graph_fusion_calibration_manifest_v1",
        "calibration_sha256": sha256(calibration_bytes).hexdigest(),
        "validation_report_sha256": file_sha256(args.output / "validation_report.json"),
        "selected_semantic_alpha": selected["alpha"],
        "selected_graph_alpha": selected["graph_weight"],
        "test_evaluated": False,
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {
        "semantic_baseline": semantic_aggregate,
        "selected": selected,
        "platt": calibration["platt"],
        "test_evaluated": False,
        "output": str(args.output),
    }


def parser() -> argparse.ArgumentParser:
    value = argparse.ArgumentParser(description=__doc__)
    value.add_argument("--graph", type=Path, required=True)
    value.add_argument("--review-packet", type=Path, required=True)
    value.add_argument("--labels", type=Path, required=True)
    value.add_argument("--semantic-vectors", type=Path, required=True)
    value.add_argument("--graph-model", type=Path, required=True)
    value.add_argument("--alpha-step", type=float, default=0.05)
    value.add_argument("--max-pairwise-drop", type=float, default=0.0)
    value.add_argument("--platt-c", type=float, default=1.0)
    value.add_argument("--bootstrap-iterations", type=int, default=2000)
    value.add_argument("--seed", type=int, default=20261214)
    value.add_argument("--output", type=Path, required=True)
    return value


if __name__ == "__main__":
    args = parser().parse_args()
    try:
        result = calibrate(args)
    except (FileExistsError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    print(json.dumps(result, indent=2, sort_keys=True))
