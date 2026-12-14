"""Check independent reviews, create adjudication form, export judged training pairs."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from app.graph_recommendation.graph import GraphSnapshot
from app.graph_recommendation.human_review import (
    ADJUDICATION_COLUMNS, digest, disagreements, finalize, read_csv,
    validate_reviews, write_csv,
)


def load_packet(packet_dir: Path, graph_path: Path):
    graph = GraphSnapshot.from_dict(json.loads(graph_path.read_text(encoding="utf-8")))
    pool = json.loads((packet_dir / "pool_private.json").read_text(encoding="utf-8"))
    manifest = json.loads((packet_dir / "manifest.json").read_text(encoding="utf-8"))
    if pool["graph_sha256"] != graph.manifest()["sha256"] or manifest["pool_sha256"] != digest(pool):
        raise ValueError("Frozen review pool or graph snapshot was modified")
    validated = validate_reviews(pool, {
        "R1": packet_dir / "reviewer_R1.csv", "R2": packet_dir / "reviewer_R2.csv",
    })
    return graph, pool, validated


def check(packet_dir: Path, graph_path: Path) -> dict:
    _, pool, validated = load_packet(packet_dir, graph_path)
    pending = disagreements(validated)
    write_csv(packet_dir / "adjudication.csv", ADJUDICATION_COLUMNS, pending)
    return {"reviewed_pairs_per_reviewer": len(pool["rows"]),
            "disagreements_requiring_adjudication": len(pending),
            "adjudication_file": str(packet_dir / "adjudication.csv")}


def export(packet_dir: Path, graph_path: Path, attestation_path: Path, output: Path,
           no_positive_policy_path: Path | None = None) -> dict:
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use a new, empty output directory")
    graph, pool, validated = load_packet(packet_dir, graph_path)
    attestation = json.loads(attestation_path.read_text(encoding="utf-8"))
    adjudication_path = packet_dir / "adjudication.csv"
    if not adjudication_path.exists():
        raise FileNotFoundError("Run the check command and complete adjudication.csv first")
    excluded_query_ids: frozenset[str] = frozenset()
    policy = None
    if no_positive_policy_path is not None:
        policy = json.loads(no_positive_policy_path.read_text(encoding="utf-8"))
        if policy.get("schema_version") != "graph_no_positive_policy_v1":
            raise ValueError("Unexpected no-positive policy schema")
        if (policy.get("graph_sha256") != graph.manifest()["sha256"]
                or policy.get("pool_sha256") != digest(pool)):
            raise ValueError("No-positive policy does not bind to this graph and review pool")
        raw_ids = policy.get("excluded_query_ids")
        if not isinstance(raw_ids, list) or not raw_ids or len(raw_ids) != len(set(raw_ids)):
            raise ValueError("No-positive policy must contain unique excluded query IDs")
        if policy.get("retain_for_abstention_evaluation") is not True:
            raise ValueError("No-positive judgments must be retained for abstention evaluation")
        excluded_query_ids = frozenset(str(item) for item in raw_ids)
    final_rows, pairs = finalize(
        graph, pool, validated, read_csv(adjudication_path, ADJUDICATION_COLUMNS), attestation,
        excluded_no_positive_query_ids=excluded_query_ids,
    )
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "final_judgments.csv",
              ("query_id", "attraction_id", "relevance_0_to_3", "cannot_judge", "resolution", "split"),
              final_rows)
    (output / "preference_pairs.json").write_text(json.dumps(pairs, indent=2) + "\n", encoding="utf-8")
    grouped = {query_id: {"positive": 0, "negative": 0, "cannot_judge": 0}
               for query_id in excluded_query_ids}
    for row in final_rows:
        if row["query_id"] not in grouped:
            continue
        if row["cannot_judge"]:
            grouped[row["query_id"]]["cannot_judge"] += 1
        elif row["relevance_0_to_3"] >= 2:
            grouped[row["query_id"]]["positive"] += 1
        else:
            grouped[row["query_id"]]["negative"] += 1
    exclusion_report = {
        "schema_version": "graph_no_positive_exclusions_v1",
        "policy_sha256": sha256(no_positive_policy_path.read_bytes()).hexdigest()
        if no_positive_policy_path else None,
        "reason": "no positive candidate after base and targeted supplemental independent human review",
        "excluded_from_pairwise_training": sorted(excluded_query_ids),
        "retained_in_final_judgments": True,
        "retained_for_abstention_evaluation": True,
        "evidence_counts": dict(sorted(grouped.items())),
    }
    (output / "no_positive_exclusions.json").write_text(
        json.dumps(exclusion_report, indent=2) + "\n", encoding="utf-8"
    )
    balanced_queries = set(pool["splits"]) - excluded_query_ids
    summary = {"graph_sha256": graph.manifest()["sha256"],
               "pool_sha256": digest(pool),
               "reviewer_R1_sha256": sha256((packet_dir / "reviewer_R1.csv").read_bytes()).hexdigest(),
               "reviewer_R2_sha256": sha256((packet_dir / "reviewer_R2.csv").read_bytes()).hexdigest(),
               "adjudication_sha256": sha256(adjudication_path.read_bytes()).hexdigest(),
               "attestation_sha256": sha256(attestation_path.read_bytes()).hexdigest(),
               "judgments": len(final_rows), "unjudged": sum(row["cannot_judge"] for row in final_rows),
               "adjudicated": sum(row["resolution"] == "adjudicated" for row in final_rows),
               "training_pairs": len(pairs),
               "no_positive_queries_excluded": len(excluded_query_ids),
               "excluded_query_ids": sorted(excluded_query_ids),
               "pair_counts_by_split": dict(sorted(Counter(row["split"] for row in pairs).items())),
               "query_counts_by_split": dict(sorted(Counter(pool["splits"].values()).items())),
               "balanced_query_counts_by_split": dict(sorted(Counter(
                   pool["splits"][query_id] for query_id in balanced_queries
               ).items()))}
    (output / "manifest.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check_parser = sub.add_parser("check", help="Validate R1/R2 and create disagreement form")
    export_parser = sub.add_parser("export", help="Validate decisions and export real training pairs")
    for command_parser in (check_parser, export_parser):
        command_parser.add_argument("--packet", type=Path, required=True)
        command_parser.add_argument("--graph", type=Path, required=True)
    export_parser.add_argument("--attestation", type=Path, required=True)
    export_parser.add_argument("--output", type=Path, required=True)
    export_parser.add_argument("--no-positive-policy", type=Path)
    args = parser.parse_args()
    result = (check(args.packet, args.graph) if args.command == "check" else
              export(args.packet, args.graph, args.attestation, args.output, args.no_positive_policy))
    print(json.dumps(result, indent=2))
