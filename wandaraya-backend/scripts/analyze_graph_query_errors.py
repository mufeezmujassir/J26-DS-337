"""Analyze validation-only graph ranking gains, regressions, and disagreements."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import random
from statistics import fmean
from typing import Any, Mapping, Sequence

from scripts.evaluate_graph_recommenders import METRIC_NAMES, percentile


COMPARISON_MODELS = ("hybrid_gat", "query_aware_gat")


def file_sha256(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def ranking_disagreement(
    baseline: Sequence[Mapping[str, Any]], target: Sequence[Mapping[str, Any]], *, k: int = 5
) -> dict[str, float | int]:
    """Compare two complete rankings using top-k overlap and Kendall discordance."""
    if k < 1:
        raise ValueError("k must be positive")
    baseline_ids = [str(row["attraction_id"]) for row in baseline]
    target_ids = [str(row["attraction_id"]) for row in target]
    if len(baseline_ids) != len(set(baseline_ids)) or set(baseline_ids) != set(target_ids):
        raise ValueError("Rankings must contain the same unique candidate IDs")
    target_rank = {identifier: rank for rank, identifier in enumerate(target_ids)}
    discordant = 0
    total_pairs = len(baseline_ids) * (len(baseline_ids) - 1) // 2
    for left in range(len(baseline_ids)):
        for right in range(left + 1, len(baseline_ids)):
            if target_rank[baseline_ids[left]] > target_rank[baseline_ids[right]]:
                discordant += 1
    baseline_top = set(baseline_ids[:k])
    target_top = set(target_ids[:k])
    overlap = len(baseline_top & target_top)
    return {
        "top_k": k,
        "top_k_overlap_count": overlap,
        "top_k_overlap_fraction": overlap / k,
        "top_k_jaccard": len(baseline_top & target_top) / len(baseline_top | target_top),
        "mean_absolute_rank_shift": fmean(
            abs(index - target_rank[identifier]) for index, identifier in enumerate(baseline_ids)
        ) if baseline_ids else 0.0,
        "kendall_discordant_pairs": discordant,
        "kendall_disagreement_rate": discordant / total_pairs if total_pairs else 0.0,
    }


def classify_delta(delta: Mapping[str, float], *, epsilon: float = 1e-12) -> str:
    values = [float(delta[name]) for name in METRIC_NAMES]
    if all(abs(value) <= epsilon for value in values):
        return "tied"
    if all(value >= -epsilon for value in values) and any(value > epsilon for value in values):
        return "improved"
    if all(value <= epsilon for value in values) and any(value < -epsilon for value in values):
        return "regressed"
    return "mixed"


def paired_bootstrap_intervals(
    per_query_delta: Mapping[str, Mapping[str, float]], *, iterations: int, seed: int
) -> dict[str, dict[str, float]]:
    """Paired query-level bootstrap of target-minus-semantic metric deltas."""
    if iterations < 1 or not per_query_delta:
        raise ValueError("Bootstrap needs positive iterations and at least one query")
    query_ids = sorted(per_query_delta)
    rng = random.Random(seed)
    samples = {metric: [] for metric in METRIC_NAMES}
    for _ in range(iterations):
        selected = [rng.choice(query_ids) for _ in query_ids]
        for metric in METRIC_NAMES:
            samples[metric].append(fmean(per_query_delta[query_id][metric] for query_id in selected))
    return {
        metric: {
            "mean_delta": fmean(per_query_delta[query_id][metric] for query_id in query_ids),
            "lower_95": percentile(values, 0.025),
            "upper_95": percentile(values, 0.975),
        }
        for metric, values in samples.items()
    }


def _validated_queries(report: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    if report.get("split") != "validation" or report.get("test_split_opened") is not False:
        raise ValueError("Error analysis accepts only a validation report with sealed test data")
    models = report.get("models", {})
    required = {"semantic", *COMPARISON_MODELS}
    if not required.issubset(models):
        raise ValueError(f"Evaluation report is missing models: {sorted(required - set(models))}")
    semantic = models["semantic"].get("per_query", {})
    if not semantic:
        raise ValueError("Semantic report has no per-query results")
    comparisons = {}
    for model in COMPARISON_MODELS:
        rows = models[model].get("per_query", {})
        if set(rows) != set(semantic):
            raise ValueError(f"Query universe differs for {model}")
        comparisons[model] = rows
    return semantic, comparisons


def analyze(report: Mapping[str, Any], *, iterations: int, seed: int) -> dict[str, Any]:
    semantic, comparisons = _validated_queries(report)
    per_query: dict[str, Any] = {}
    delta_by_model: dict[str, dict[str, dict[str, float]]] = {
        model: {} for model in COMPARISON_MODELS
    }
    for query_id in sorted(semantic):
        baseline = semantic[query_id]
        query_result = {
            "query": baseline["query"],
            "preference_node_ids": baseline["preference_node_ids"],
            "candidate_count": baseline["candidate_count"],
            "relevant_candidate_count": baseline["relevant_candidate_count"],
            "semantic_metrics": {name: float(baseline[name]) for name in METRIC_NAMES},
            "comparisons": {},
        }
        baseline_ranking = baseline["ranked_judged_candidates"]
        baseline_relevance = {
            row["attraction_id"]: row["relevance_0_to_3"] for row in baseline_ranking
        }
        for model, model_queries in comparisons.items():
            target = model_queries[query_id]
            target_ranking = target["ranked_judged_candidates"]
            target_relevance = {
                row["attraction_id"]: row["relevance_0_to_3"] for row in target_ranking
            }
            if (target["query"] != baseline["query"]
                    or target["preference_node_ids"] != baseline["preference_node_ids"]
                    or target_relevance != baseline_relevance):
                raise ValueError(f"Frozen query or judgments differ for {model}/{query_id}")
            delta = {name: float(target[name]) - float(baseline[name]) for name in METRIC_NAMES}
            delta_by_model[model][query_id] = delta
            disagreement = ranking_disagreement(baseline_ranking, target_ranking)
            query_result["comparisons"][model] = {
                "metrics": {name: float(target[name]) for name in METRIC_NAMES},
                "delta_vs_semantic": delta,
                "outcome": classify_delta(delta),
                "ranking_disagreement": disagreement,
                "target_top_5": [row["attraction_id"] for row in target_ranking[:5]],
                "semantic_top_5": [row["attraction_id"] for row in baseline_ranking[:5]],
            }
        per_query[query_id] = query_result

    model_summaries = {}
    failure_patterns = {}
    for model in COMPARISON_MODELS:
        outcomes = {name: 0 for name in ("improved", "tied", "regressed", "mixed")}
        patterns = {
            "pairwise_up_ndcg_down": [],
            "ndcg_up_pairwise_down": [],
            "high_top5_churn_with_regression": [],
            "exact_semantic_ranking": [],
        }
        for query_id, row in per_query.items():
            comparison = row["comparisons"][model]
            outcomes[comparison["outcome"]] += 1
            delta = comparison["delta_vs_semantic"]
            disagreement = comparison["ranking_disagreement"]
            if delta["pairwise_accuracy"] > 0 and delta["ndcg_at_5"] < 0:
                patterns["pairwise_up_ndcg_down"].append(query_id)
            if delta["ndcg_at_5"] > 0 and delta["pairwise_accuracy"] < 0:
                patterns["ndcg_up_pairwise_down"].append(query_id)
            if (comparison["outcome"] in {"regressed", "mixed"}
                    and disagreement["top_k_overlap_fraction"] < 0.6):
                patterns["high_top5_churn_with_regression"].append(query_id)
            if disagreement["kendall_disagreement_rate"] == 0:
                patterns["exact_semantic_ranking"].append(query_id)
        intervals = paired_bootstrap_intervals(
            delta_by_model[model], iterations=iterations, seed=seed
        )
        routing_supported = (
            intervals["ndcg_at_5"]["lower_95"] > 0
            and intervals["pairwise_accuracy"]["lower_95"] >= 0
            and outcomes["regressed"] == 0
            and outcomes["mixed"] == 0
        )
        model_summaries[model] = {
            "query_count": len(per_query),
            "outcome_counts": outcomes,
            "paired_bootstrap_95_ci": intervals,
            "routing_supported_on_current_validation": routing_supported,
        }
        failure_patterns[model] = {
            name: {"count": len(query_ids), "query_ids": query_ids}
            for name, query_ids in patterns.items()
        }

    return {
        "schema_version": "graph_query_error_analysis_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_split": "validation",
        "test_split_opened": False,
        "query_count": len(per_query),
        "comparison_models": list(COMPARISON_MODELS),
        "bootstrap": {"unit": "query", "iterations": iterations, "seed": seed,
                      "method": "paired_percentile_95"},
        "model_summaries": model_summaries,
        "failure_patterns": failure_patterns,
        "per_query": per_query,
        "decision": {
            "production_graph_routing_enabled": False,
            "rule": "Require positive NDCG lower confidence bound, nonnegative pairwise lower bound, and no regressed or mixed validation queries.",
            "warning": "Discovered query subsets are hypotheses and require new query-disjoint validation; do not route by memorized validation query IDs.",
        },
    }


def write_csv(analysis: Mapping[str, Any], path: Path) -> None:
    fields = [
        "query_id", "model", "query", "preference_node_ids", "candidate_count",
        "relevant_candidate_count", "outcome", "pairwise_accuracy_delta", "ndcg_at_5_delta",
        "precision_at_5_delta", "mrr_delta", "top_5_overlap_fraction",
        "kendall_disagreement_rate", "mean_absolute_rank_shift",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for query_id, row in analysis["per_query"].items():
            for model in analysis["comparison_models"]:
                comparison = row["comparisons"][model]
                delta = comparison["delta_vs_semantic"]
                disagreement = comparison["ranking_disagreement"]
                writer.writerow({
                    "query_id": query_id,
                    "model": model,
                    "query": row["query"],
                    "preference_node_ids": "|".join(row["preference_node_ids"]),
                    "candidate_count": row["candidate_count"],
                    "relevant_candidate_count": row["relevant_candidate_count"],
                    "outcome": comparison["outcome"],
                    "pairwise_accuracy_delta": delta["pairwise_accuracy"],
                    "ndcg_at_5_delta": delta["ndcg_at_5"],
                    "precision_at_5_delta": delta["precision_at_5"],
                    "mrr_delta": delta["mrr"],
                    "top_5_overlap_fraction": disagreement["top_k_overlap_fraction"],
                    "kendall_disagreement_rate": disagreement["kendall_disagreement_rate"],
                    "mean_absolute_rank_shift": disagreement["mean_absolute_rank_shift"],
                })


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluation-report", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-csv", type=Path, required=True)
    parser.add_argument("--bootstrap-iterations", type=int, default=10000)
    parser.add_argument("--bootstrap-seed", type=int, default=20261214)
    args = parser.parse_args()
    if args.output_json.exists() or args.output_csv.exists():
        raise SystemExit("Output already exists; use new versioned paths")
    report = json.loads(args.evaluation_report.read_text(encoding="utf-8"))
    try:
        result = analyze(report, iterations=args.bootstrap_iterations, seed=args.bootstrap_seed)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    result["source_report_sha256"] = file_sha256(args.evaluation_report)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_csv(result, args.output_csv)
    print(json.dumps({
        "query_count": result["query_count"],
        "model_summaries": result["model_summaries"],
        "failure_patterns": result["failure_patterns"],
        "test_split_opened": False,
        "output_json": str(args.output_json),
        "output_csv": str(args.output_csv),
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
