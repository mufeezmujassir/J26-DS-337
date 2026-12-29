"""Separate graph-supported review queries from no-match abstention queries."""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re

from app.graph_recommendation.graph import GraphSnapshot
from app.graph_recommendation.human_review import QUERY_COLUMNS, parse_queries, read_csv, write_csv


GROUP_COLUMNS = ("query_id", "query_family_id")


def analyze(graph: GraphSnapshot, raw_queries: list[dict[str, str]]):
    queries = parse_queries(raw_queries, graph)
    by_id = {row["query_id"]: row for row in raw_queries}
    neighbors = defaultdict(set)
    for edge in graph.edges:
        neighbors[edge.source].add(edge.target)
    attractions = [node.id for node in graph.nodes if node.entity_type == "attraction"]
    districts = {
        node.name.casefold(): node.id for node in graph.nodes if node.entity_type == "district"
    }
    grounded, abstention, groups, counts = [], [], [], {}
    for query in queries:
        text_value = query["query"]
        lowered = text_value.casefold()
        district_ids = [
            identifier for name, identifier in districts.items()
            if f" in {name} district" in lowered
        ]
        if len(district_ids) > 1:
            raise ValueError(f"Query names multiple districts: {query['query_id']}")
        preferences = set(query["preference_node_ids"])
        matches = [
            attraction for attraction in attractions
            if preferences.issubset(neighbors[attraction])
            and (not district_ids or district_ids[0] in neighbors[attraction])
        ]
        counts[query["query_id"]] = len(matches)
        source = by_id[query["query_id"]]
        (grounded if matches else abstention).append(source)
        family_text = lowered
        for district_name in districts:
            family_text = family_text.replace(f" in {district_name} district", "")
        family_text = re.sub(r"[^a-z0-9]+", " ", family_text).strip()
        family_id = "family_" + sha256(family_text.encode("utf-8")).hexdigest()[:12]
        groups.append({"query_id": query["query_id"], "query_family_id": family_id})
    grounded_ids = {row["query_id"] for row in grounded}
    grounded_groups = [row for row in groups if row["query_id"] in grounded_ids]
    return grounded, abstention, grounded_groups, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--queries", type=Path, required=True)
    parser.add_argument("--grounded-output", type=Path, required=True)
    parser.add_argument("--abstention-output", type=Path, required=True)
    parser.add_argument("--groups-output", type=Path, required=True)
    parser.add_argument("--report-output", type=Path, required=True)
    args = parser.parse_args()
    outputs = (args.grounded_output, args.abstention_output, args.groups_output, args.report_output)
    if any(path.exists() for path in outputs):
        raise SystemExit("Output already exists; use new versioned paths")
    graph = GraphSnapshot.from_dict(json.loads(args.graph.read_text(encoding="utf-8")))
    raw = read_csv(args.queries, QUERY_COLUMNS)
    grounded, abstention, groups, counts = analyze(graph, raw)
    write_csv(args.grounded_output, QUERY_COLUMNS, grounded)
    write_csv(args.abstention_output, QUERY_COLUMNS, abstention)
    write_csv(args.groups_output, GROUP_COLUMNS, groups)
    family_count = len({row["query_family_id"] for row in groups})
    distribution = defaultdict(int)
    for count in counts.values():
        distribution["zero" if count == 0 else "one" if count == 1 else "two_to_five" if count <= 5 else "six_plus"] += 1
    report = {
        "schema_version": "grounded_graph_query_filter_v1",
        "graph_sha256": graph.manifest()["sha256"],
        "source_queries_sha256": sha256(args.queries.read_bytes()).hexdigest(),
        "source_query_count": len(raw),
        "grounded_query_count": len(grounded),
        "abstention_query_count": len(abstention),
        "grounded_family_count": family_count,
        "direct_match_count_distribution": dict(sorted(distribution.items())),
        "policy": "all taxonomy preferences plus named district must match one frozen graph attraction",
    }
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
