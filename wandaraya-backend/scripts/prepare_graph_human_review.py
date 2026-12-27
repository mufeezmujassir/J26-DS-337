"""Freeze queries/candidates and create two score-blind human review CSVs."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random

from app.graph_recommendation.graph import GraphSnapshot
from app.graph_recommendation.human_review import (
    QUERY_COLUMNS, REVIEW_COLUMNS, assign_grouped_splits, assign_splits, digest, parse_queries,
    read_csv, review_context, write_csv,
)
from scripts.query_tourism_node2vec import query as node2vec_query


def prepare(graph_path: Path, node2vec_dir: Path, queries_path: Path, output: Path,
            *, per_model: int, background: int, seed: int,
            family_block_size: int | None = None, query_groups_path: Path | None = None,
            direct_matches: int = 0) -> dict:
    if per_model < 1 or background < 1:
        raise ValueError("Use at least one candidate per model and one background candidate")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use a new, empty review packet directory")
    graph = GraphSnapshot.from_dict(json.loads(graph_path.read_text(encoding="utf-8")))
    raw_queries = read_csv(queries_path, QUERY_COLUMNS)
    queries = parse_queries(raw_queries, graph)
    if direct_matches < 0:
        raise ValueError("direct_matches cannot be negative")
    if family_block_size is not None and query_groups_path is not None:
        raise ValueError("Use either family_block_size or query_groups, not both")
    family_by_query = None
    if query_groups_path is not None:
        group_rows = read_csv(query_groups_path, ("query_id", "query_family_id"))
        family_by_query = {row["query_id"].strip(): row["query_family_id"].strip() for row in group_rows}
        if len(family_by_query) != len(group_rows):
            raise ValueError("Duplicate query IDs in query-family mapping")
        splits = assign_grouped_splits(queries, family_by_query, seed)
    elif family_block_size is not None:
        if family_block_size < 1 or len(raw_queries) % family_block_size:
            raise ValueError("family_block_size must evenly divide the input query rows")
        family_by_query = {
            row["query_id"].strip(): f"family_{index // family_block_size + 1:04d}"
            for index, row in enumerate(raw_queries)
        }
        splits = assign_grouped_splits(queries, family_by_query, seed)
    else:
        splits = assign_splits(queries, seed)
    by_id = {n.id: n for n in graph.nodes}
    neighbors = {node.id: set() for node in graph.nodes}
    for edge in graph.edges:
        neighbors[edge.source].add(edge.target)
    district_ids = {
        node.name.casefold(): node.id for node in graph.nodes if node.entity_type == "district"
    }
    destination_ids = sorted(int(n.source_id) for n in graph.nodes if n.entity_type == "attraction")

    # Import the existing retrieval stack only for packet preparation. Later
    # review validation and pair export work without a live Qdrant service.
    from app.knowledge_base.embeddings.embedding_service import AttractionEmbeddingService
    from app.knowledge_base.retrieval.semantic_retriever import SemanticAttractionRetriever
    retriever = SemanticAttractionRetriever()
    rows = []
    sources = []
    structural_availability = {}
    for item in queries:
        interests = [by_id[node_id].name for node_id in item["preference_node_ids"]]
        structural_response = node2vec_query(
            graph, node2vec_dir, interests, per_model, allow_untrained=True
        )
        structural = structural_response["results"]
        embedding = AttractionEmbeddingService.encode_query(item["query"])
        response = retriever.client.query_points(
            collection_name=retriever.collection_name, query=embedding.vector,
            limit=per_model, with_payload=True,
        )
        semantic_ids = []
        for point in response.points:
            payload_id = (point.payload or {}).get("attraction_id")
            if payload_id is None or int(point.id) != int(payload_id):
                raise ValueError(f"Qdrant point/payload ID mismatch for query {item['query_id']}")
            if int(payload_id) not in destination_ids:
                raise ValueError(f"Qdrant candidate absent from frozen graph: {payload_id}")
            semantic_ids.append(int(payload_id))
        if len(semantic_ids) < per_model:
            raise ValueError(f"Qdrant returned too few candidates for {item['query_id']}")
        structural_ids = [result["attraction_id"] for result in structural]
        structural_shortfall = per_model - len(structural_ids)
        structural_availability[item["query_id"]] = {
            "trained_preference_node_ids": [row["id"] for row in structural_response["interests"]],
            "untrained_preference_node_ids": [row["id"] for row in structural_response["unavailable_interests"]],
            "node2vec_candidates": len(structural_ids),
            "shortfall_filled_by_reproducible_background": structural_shortfall,
        }
        named_districts = [
            identifier for name, identifier in district_ids.items()
            if f" in {name} district" in item["query"].casefold()
        ]
        preferences = set(item["preference_node_ids"])
        direct_pool = [
            int(by_id[node_id].source_id) for node_id in neighbors
            if by_id[node_id].entity_type == "attraction"
            and preferences.issubset(neighbors[node_id])
            and (not named_districts or named_districts[0] in neighbors[node_id])
        ]
        direct_rng = random.Random(seed ^ int(sha256((item["query_id"] + ":direct").encode()).hexdigest()[:8], 16))
        direct_ids = direct_rng.sample(direct_pool, min(direct_matches, len(direct_pool)))
        selected = set(structural_ids) | set(semantic_ids) | set(direct_ids)
        remaining = [identifier for identifier in destination_ids if identifier not in selected]
        rng = random.Random(seed ^ int(sha256(item["query_id"].encode()).hexdigest()[:8], 16))
        background_ids = rng.sample(remaining, min(background + structural_shortfall, len(remaining)))
        shortfall_ids = set(background_ids[background:])
        selected.update(background_ids)
        for attraction_id in sorted(selected):
            rows.append(review_context(graph, item, attraction_id))
            sources.append({"query_id": item["query_id"], "attraction_id": str(attraction_id),
                            "node2vec_rank": structural_ids.index(attraction_id) + 1 if attraction_id in structural_ids else None,
                            "semantic_rank": semantic_ids.index(attraction_id) + 1 if attraction_id in semantic_ids else None,
                            "background_sample": attraction_id in background_ids,
                            "direct_taxonomy_match": attraction_id in direct_ids,
                            "node2vec_shortfall_sample": attraction_id in shortfall_ids})
    pool = {"schema_version": "graph_human_review_v1", "graph_sha256": graph.manifest()["sha256"],
            "node2vec_embeddings_sha256": sha256((node2vec_dir / "node2vec_embeddings.npy").read_bytes()).hexdigest(),
            "queries_sha256": sha256(queries_path.read_bytes()).hexdigest(),
            "semantic_model": AttractionEmbeddingService.MODEL_NAME,
            "qdrant_collection": retriever.collection_name, "seed": seed,
            "per_model": per_model, "background_per_query": background,
            "node2vec_shortfall_policy": "fill_with_reproducible_background_without_structural_score",
            "direct_taxonomy_matches_per_query": direct_matches,
            "split_policy": ("random_query_family_group_v1" if family_by_query
                             else "random_query_id_v1"),
            "query_family_by_query": family_by_query,
            "node2vec_availability_by_query": structural_availability,
            "queries": queries, "splits": splits, "rows": rows}
    output.mkdir(parents=True, exist_ok=True)
    (output / "pool_private.json").write_text(json.dumps(pool, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output / "sources_private.json").write_text(json.dumps(sources, indent=2) + "\n", encoding="utf-8")
    for reviewer_id in ("R1", "R2"):
        shuffled = list(rows)
        random.Random(seed + (1 if reviewer_id == "R1" else 2)).shuffle(shuffled)
        write_csv(output / f"reviewer_{reviewer_id}.csv", REVIEW_COLUMNS,
                  [{"reviewer_id": reviewer_id, **row, "relevance_0_to_3": "",
                    "cannot_judge": "", "reason": ""} for row in shuffled])
    (output / "attestation.template.json").write_text(json.dumps({
        "R1": "", "R2": "", "adjudicator_id": "",
        "human_review_confirmed": False, "synthetic_labels_used": None,
    }, indent=2) + "\n", encoding="utf-8")
    split_family_counts = None
    if family_by_query:
        split_family_counts = dict(sorted(Counter(
            splits[next(query_id for query_id, value in family_by_query.items() if value == family)]
            for family in set(family_by_query.values())
        ).items()))
    manifest = {"graph_sha256": pool["graph_sha256"], "pool_sha256": digest(pool),
                "queries": len(queries), "candidate_rows": len(rows),
                "split_query_counts": dict(sorted(Counter(splits.values()).items())),
                "split_policy": pool["split_policy"],
                "query_families": len(set(family_by_query.values())) if family_by_query else None,
                "split_family_counts": split_family_counts,
                "reviewer_files": ["reviewer_R1.csv", "reviewer_R2.csv"]}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--node2vec", type=Path, required=True)
    parser.add_argument("--queries", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--per-model", type=int, default=10)
    parser.add_argument("--background", type=int, default=5)
    parser.add_argument("--seed", type=int, default=20261205)
    parser.add_argument("--family-block-size", type=int,
                        help="Keep each consecutive block of this many input rows in one split")
    parser.add_argument("--query-groups", type=Path,
                        help="CSV query_id,query_family_id mapping for leakage-safe grouped splits")
    parser.add_argument("--direct-matches", type=int, default=0,
                        help="Add up to this many exact taxonomy/district matches per query")
    args = parser.parse_args()
    print(json.dumps(prepare(args.graph, args.node2vec, args.queries, args.output,
                             per_model=args.per_model, background=args.background, seed=args.seed,
                             family_block_size=args.family_block_size,
                             query_groups_path=args.query_groups,
                             direct_matches=args.direct_matches), indent=2))
