"""Create a blinded supplemental candidate packet for all-negative queries.

The base packet is never modified.  Deeper semantic/Node2Vec retrieval and
direct taxonomy links are pooled, previously reviewed candidates are excluded,
and any shortfall is filled reproducibly from the remaining graph attractions.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random

from app.graph_recommendation.graph import GraphSnapshot
from app.graph_recommendation.human_review import REVIEW_COLUMNS, digest, review_context, write_csv
from scripts.query_tourism_node2vec import query as node2vec_query


def prepare(
    graph_path: Path,
    node2vec_dir: Path,
    base_packet: Path,
    output: Path,
    query_ids: list[str],
    *,
    retrieval_limit: int,
    per_source: int,
    direct_limit: int,
    target_minimum: int,
    seed: int,
) -> dict:
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use a new, empty supplemental packet directory")
    if min(retrieval_limit, per_source, direct_limit, target_minimum) < 1:
        raise ValueError("Supplement candidate limits must be positive")
    if retrieval_limit < per_source:
        raise ValueError("retrieval_limit must be at least per_source")
    if not query_ids or len(query_ids) != len(set(query_ids)):
        raise ValueError("Supply unique query IDs")

    graph = GraphSnapshot.from_dict(json.loads(graph_path.read_text(encoding="utf-8")))
    base_pool = json.loads((base_packet / "pool_private.json").read_text(encoding="utf-8"))
    base_manifest = json.loads((base_packet / "manifest.json").read_text(encoding="utf-8"))
    if base_pool.get("graph_sha256") != graph.manifest()["sha256"]:
        raise ValueError("Base packet belongs to another graph")
    if base_manifest.get("pool_sha256") != digest(base_pool):
        raise ValueError("Base packet digest mismatch")

    query_by_id = {row["query_id"]: row for row in base_pool["queries"]}
    missing_queries = sorted(set(query_ids) - set(query_by_id))
    if missing_queries:
        raise ValueError(f"Supplement query IDs are absent from base packet: {missing_queries}")
    base_candidates: dict[str, set[int]] = {query_id: set() for query_id in query_ids}
    for row in base_pool["rows"]:
        if row["query_id"] in base_candidates:
            base_candidates[row["query_id"]].add(int(row["attraction_id"]))

    by_id = {node.id: node for node in graph.nodes}
    destination_ids = sorted(int(node.source_id) for node in graph.nodes if node.entity_type == "attraction")
    direct_by_preference: dict[str, set[int]] = {}
    for query_id in query_ids:
        direct = set()
        preferences = set(query_by_id[query_id]["preference_node_ids"])
        for edge in graph.edges:
            if edge.target in preferences and edge.relation in {"HAS_ACTIVITY", "HAS_CATEGORY"}:
                direct.add(int(by_id[edge.source].source_id))
        direct_by_preference[query_id] = direct

    from app.knowledge_base.embeddings.embedding_service import AttractionEmbeddingService
    from app.knowledge_base.retrieval.semantic_retriever import SemanticAttractionRetriever

    retriever = SemanticAttractionRetriever()
    rows = []
    sources = []
    diagnostics = {}
    for query_id in query_ids:
        item = query_by_id[query_id]
        previous = base_candidates[query_id]
        interest_names = [by_id[node_id].name for node_id in item["preference_node_ids"]]
        structural_response = node2vec_query(
            graph, node2vec_dir, interest_names, retrieval_limit, allow_untrained=True
        )
        structural_all = [row["attraction_id"] for row in structural_response["results"]]

        embedding = AttractionEmbeddingService.encode_query(item["query"])
        response = retriever.client.query_points(
            collection_name=retriever.collection_name,
            query=embedding.vector,
            limit=retrieval_limit,
            with_payload=True,
        )
        semantic_all = []
        for point in response.points:
            payload_id = (point.payload or {}).get("attraction_id")
            if payload_id is None or int(point.id) != int(payload_id):
                raise ValueError(f"Qdrant identity mismatch for {query_id}")
            attraction_id = int(payload_id)
            if attraction_id not in destination_ids:
                raise ValueError(f"Qdrant candidate absent from graph: {attraction_id}")
            semantic_all.append(attraction_id)

        semantic_new = [identifier for identifier in semantic_all if identifier not in previous][:per_source]
        structural_new = [identifier for identifier in structural_all if identifier not in previous][:per_source]
        direct_new = sorted(direct_by_preference[query_id] - previous)[:direct_limit]
        selected = set(semantic_new) | set(structural_new) | set(direct_new)
        remaining = [
            identifier for identifier in destination_ids
            if identifier not in previous and identifier not in selected
        ]
        shortfall = max(0, target_minimum - len(selected))
        rng = random.Random(seed ^ int(sha256(query_id.encode()).hexdigest()[:8], 16))
        background = rng.sample(remaining, min(shortfall, len(remaining)))
        selected.update(background)
        if not selected:
            raise ValueError(f"No new supplemental candidates available for {query_id}")

        for attraction_id in sorted(selected):
            rows.append(review_context(graph, item, attraction_id))
            sources.append({
                "query_id": query_id,
                "attraction_id": str(attraction_id),
                "semantic_rank": semantic_all.index(attraction_id) + 1 if attraction_id in semantic_all else None,
                "node2vec_rank": structural_all.index(attraction_id) + 1 if attraction_id in structural_all else None,
                "direct_taxonomy_match": attraction_id in direct_by_preference[query_id],
                "background_sample": attraction_id in background,
            })
        diagnostics[query_id] = {
            "base_candidates_excluded": len(previous),
            "semantic_candidates_added": len(set(semantic_new) & selected),
            "node2vec_candidates_added": len(set(structural_new) & selected),
            "direct_candidates_added": len(set(direct_new) & selected),
            "background_candidates_added": len(background),
            "unique_candidates_added": len(selected),
            "untrained_preference_node_ids": [
                row["id"] for row in structural_response["unavailable_interests"]
            ],
        }

    splits = {query_id: base_pool["splits"][query_id] for query_id in query_ids}
    pool = {
        "schema_version": "graph_human_review_supplement_v1",
        "graph_sha256": graph.manifest()["sha256"],
        "base_packet": str(base_packet),
        "base_pool_sha256": digest(base_pool),
        "candidate_policy": {
            "retrieval_limit": retrieval_limit,
            "per_source": per_source,
            "direct_limit": direct_limit,
            "target_minimum": target_minimum,
            "previous_candidates_excluded": True,
            "background_seed": seed,
        },
        "queries": [query_by_id[query_id] for query_id in query_ids],
        "splits": splits,
        "rows": rows,
        "diagnostics": diagnostics,
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "pool_private.json").write_text(
        json.dumps(pool, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (output / "sources_private.json").write_text(
        json.dumps(sources, indent=2) + "\n", encoding="utf-8"
    )
    for reviewer_id in ("R1", "R2"):
        shuffled = list(rows)
        random.Random(seed + (1 if reviewer_id == "R1" else 2)).shuffle(shuffled)
        write_csv(
            output / f"reviewer_{reviewer_id}.csv",
            REVIEW_COLUMNS,
            [{"reviewer_id": reviewer_id, **row, "relevance_0_to_3": "",
              "cannot_judge": "", "reason": ""} for row in shuffled],
        )
    (output / "attestation.template.json").write_text(json.dumps({
        "R1": "", "R2": "", "adjudicator_id": "",
        "human_review_confirmed": False, "synthetic_labels_used": None,
    }, indent=2) + "\n", encoding="utf-8")
    manifest = {
        "graph_sha256": pool["graph_sha256"],
        "base_pool_sha256": pool["base_pool_sha256"],
        "pool_sha256": digest(pool),
        "queries": len(query_ids),
        "candidate_rows": len(rows),
        "split_query_counts": dict(sorted(Counter(splits.values()).items())),
        "reviewer_files": ["reviewer_R1.csv", "reviewer_R2.csv"],
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def parser() -> argparse.ArgumentParser:
    value = argparse.ArgumentParser(description=__doc__)
    value.add_argument("--graph", type=Path, required=True)
    value.add_argument("--node2vec", type=Path, required=True)
    value.add_argument("--base-packet", type=Path, required=True)
    value.add_argument("--output", type=Path, required=True)
    value.add_argument("--query-id", action="append", required=True)
    value.add_argument("--retrieval-limit", type=int, default=50)
    value.add_argument("--per-source", type=int, default=20)
    value.add_argument("--direct-limit", type=int, default=15)
    value.add_argument("--target-minimum", type=int, default=40)
    value.add_argument("--seed", type=int, default=20261213)
    return value


if __name__ == "__main__":
    args = parser().parse_args()
    print(json.dumps(prepare(
        args.graph, args.node2vec, args.base_packet, args.output, args.query_id,
        retrieval_limit=args.retrieval_limit, per_source=args.per_source,
        direct_limit=args.direct_limit, target_minimum=args.target_minimum, seed=args.seed,
    ), indent=2))
