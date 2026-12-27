"""Blinded relevance review contracts and strict human-label export.

No function in this module assigns a relevance grade or infers a negative.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import random

from app.graph_recommendation.graph import GraphSnapshot
from app.graph_recommendation.labels import PreferencePair, validate_pairs


QUERY_COLUMNS = ("query_id", "query", "preference_node_ids")
REVIEW_COLUMNS = ("reviewer_id", "query_id", "query", "preference_node_ids",
                  "attraction_id", "attraction_name", "district", "categories",
                  "activities", "description", "relevance_0_to_3", "cannot_judge", "reason")
ADJUDICATION_COLUMNS = ("query_id", "attraction_id", "r1_grade", "r1_cannot_judge",
                        "r1_reason", "r2_grade", "r2_cannot_judge", "r2_reason",
                        "final_relevance_0_to_3", "final_cannot_judge", "adjudicator_id", "reason")


def read_csv(path: Path, expected_columns: tuple[str, ...] | None = None) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError(f"Missing or duplicate CSV header: {path}")
        if expected_columns is not None and tuple(reader.fieldnames) != expected_columns:
            raise ValueError(f"Unexpected CSV header in {path}: expected {','.join(expected_columns)}")
        rows = list(reader)
        if any(None in row for row in rows):
            raise ValueError(f"CSV row has more fields than its header: {path}")
        return rows


def write_csv(path: Path, columns: tuple[str, ...], rows: list[dict]) -> None:
    if path.exists():
        raise FileExistsError(f"Output already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def canonical_json(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def digest(value) -> str:
    return sha256(canonical_json(value)).hexdigest()


def parse_queries(rows: list[dict[str, str]], graph: GraphSnapshot) -> list[dict]:
    graph.validate()
    if len(rows) < 3:
        raise ValueError("Provide at least three distinct queries, one per split; 30+ is preferable for research")
    types = {n.id: n.entity_type for n in graph.nodes}
    seen = set()
    parsed = []
    for row in rows:
        query_id, query = row.get("query_id", "").strip(), row.get("query", "").strip()
        ids = tuple(dict.fromkeys(value.strip() for value in row.get("preference_node_ids", "").split("|") if value.strip()))
        if not query_id or query_id in seen or len(query) < 8:
            raise ValueError(f"Missing/duplicate query ID or short query: {query_id}")
        if not ids or any(types.get(node) not in {"activity", "category"} for node in ids):
            raise ValueError(f"Query {query_id} has unknown or non-taxonomy preference node IDs")
        seen.add(query_id)
        parsed.append({"query_id": query_id, "query": query, "preference_node_ids": list(ids)})
    return sorted(parsed, key=lambda row: row["query_id"])


def assign_splits(queries: list[dict], seed: int) -> dict[str, str]:
    ids = sorted(row["query_id"] for row in queries)
    random.Random(seed).shuffle(ids)
    n = len(ids)
    train_count = max(1, round(n * .70))
    validation_count = max(1, round(n * .15))
    if train_count + validation_count >= n:
        train_count = n - 2
        validation_count = 1
    return {query_id: ("train" if i < train_count else "validation" if i < train_count + validation_count else "test")
            for i, query_id in enumerate(ids)}


def assign_grouped_splits(
    queries: list[dict], family_by_query: dict[str, str], seed: int
) -> dict[str, str]:
    """Assign complete related-query families to one deterministic random split."""
    query_ids = {row["query_id"] for row in queries}
    if set(family_by_query) != query_ids:
        raise ValueError("Query-family mapping must exactly cover the query set")
    if any(not str(family).strip() for family in family_by_query.values()):
        raise ValueError("Query-family IDs cannot be blank")
    family_ids = sorted(set(family_by_query.values()))
    if len(family_ids) < 3:
        raise ValueError("Grouped splitting requires at least three query families")
    family_queries = [{"query_id": family} for family in family_ids]
    family_splits = assign_splits(family_queries, seed)
    splits = {query_id: family_splits[family_by_query[query_id]] for query_id in query_ids}
    for family in family_ids:
        assigned = {splits[query_id] for query_id, value in family_by_query.items() if value == family}
        if len(assigned) != 1:
            raise RuntimeError(f"Query family leaked across splits: {family}")
    return splits


def review_context(graph: GraphSnapshot, query: dict, attraction_id: int) -> dict[str, str]:
    by_id = {node.id: node for node in graph.nodes}
    node = by_id.get(f"attraction:{attraction_id}")
    if node is None:
        raise ValueError(f"Candidate attraction is absent from graph: {attraction_id}")
    targets = defaultdict(list)
    for edge in graph.edges:
        if edge.source == node.id and edge.relation in {"HAS_CATEGORY", "HAS_ACTIVITY", "LOCATED_IN"}:
            targets[edge.relation].append(by_id[edge.target].name)
    return {
        "query_id": query["query_id"], "query": query["query"],
        "preference_node_ids": "|".join(query["preference_node_ids"]),
        "attraction_id": str(attraction_id), "attraction_name": node.name,
        "district": " | ".join(sorted(targets["LOCATED_IN"])),
        "categories": " | ".join(sorted(targets["HAS_CATEGORY"])),
        "activities": " | ".join(sorted(targets["HAS_ACTIVITY"])),
        "description": (node.description or "")[:600],
    }


def _grade(value: str, cannot_judge: str, reason: str, key: tuple[str, str]) -> int | None:
    flag = cannot_judge.strip().lower()
    if flag not in {"yes", "no"} or len(reason.strip()) < 8:
        raise ValueError(f"Incomplete review/cannot_judge/reason for {key}")
    if flag == "yes":
        if value.strip():
            raise ValueError(f"Cannot-judge row must not have a grade: {key}")
        return None
    if value.strip() not in {"0", "1", "2", "3"}:
        raise ValueError(f"Grade must be 0, 1, 2, or 3 for {key}")
    return int(value.strip())


def validate_reviews(pool: dict, review_files: dict[str, Path]) -> dict[str, dict[tuple[str, str], dict]]:
    """Require exact frozen coverage and unchanged context in both reviewer CSVs."""
    expected = {(row["query_id"], row["attraction_id"]): row for row in pool["rows"]}
    validated = {}
    for reviewer_id in ("R1", "R2"):
        rows = read_csv(review_files[reviewer_id], REVIEW_COLUMNS)
        if not rows:
            raise ValueError(f"Reviewer {reviewer_id} CSV has no rows")
        by_key = {}
        incomplete = []
        for row in rows:
            key = row.get("query_id", ""), row.get("attraction_id", "")
            if key not in expected or key in by_key or row.get("reviewer_id") != reviewer_id:
                raise ValueError(f"Unexpected/duplicate/reassigned reviewer row: {key}")
            if any(row.get(column, "") != expected[key][column] for column in REVIEW_COLUMNS[1:10]):
                raise ValueError(f"Frozen candidate context was changed: {key}")
            try:
                grade = _grade(row.get("relevance_0_to_3", ""), row.get("cannot_judge", ""),
                               row.get("reason", ""), key)
            except ValueError:
                incomplete.append(key)
                by_key[key] = None
                continue
            by_key[key] = {"grade": grade, "reason": row["reason"].strip()}
        if set(by_key) != set(expected):
            raise ValueError(f"Reviewer {reviewer_id} did not cover the complete frozen pool")
        if incomplete:
            counts = dict(sorted(Counter(query_id for query_id, _ in incomplete).items()))
            raise ValueError(f"Reviewer {reviewer_id} has {len(incomplete)} incomplete review rows "
                             f"by query: {counts}; fill grade or cannot_judge and a reason")
        validated[reviewer_id] = by_key
    return validated


def disagreements(validated: dict) -> list[dict]:
    rows = []
    for key in sorted(validated["R1"]):
        r1, r2 = validated["R1"][key], validated["R2"][key]
        if r1["grade"] == r2["grade"]:
            continue
        rows.append({
            "query_id": key[0], "attraction_id": key[1],
            "r1_grade": "" if r1["grade"] is None else r1["grade"],
            "r1_cannot_judge": "yes" if r1["grade"] is None else "no", "r1_reason": r1["reason"],
            "r2_grade": "" if r2["grade"] is None else r2["grade"],
            "r2_cannot_judge": "yes" if r2["grade"] is None else "no", "r2_reason": r2["reason"],
            "final_relevance_0_to_3": "", "final_cannot_judge": "", "adjudicator_id": "", "reason": "",
        })
    return rows


def finalize(graph: GraphSnapshot, pool: dict, validated: dict, adjudications: list[dict],
             attestation: dict, *, excluded_no_positive_query_ids: frozenset[str] = frozenset()
             ) -> tuple[list[dict], list[dict]]:
    """Accept only human attestation and completed disagreement decisions."""
    if attestation.get("human_review_confirmed") is not True or attestation.get("synthetic_labels_used") is not False:
        raise ValueError("Human review attestation is incomplete")
    identity_keys = ("R1", "R2", "adjudicator_id")
    people = [str(attestation.get(name) or "").strip() for name in identity_keys]
    missing = [name for name, person in zip(identity_keys, people) if not person]
    if missing:
        raise ValueError(f"Attestation is missing identity fields: {', '.join(missing)}")
    if len(set(people)) != 3:
        raise ValueError("R1, R2 and adjudicator_id must identify three distinct people")
    expected = {(r["query_id"], r["attraction_id"]): r for r in disagreements(validated)}
    blank_adjudicator_ids = sum(not str(row.get("adjudicator_id") or "").strip()
                                for row in adjudications)
    if blank_adjudicator_ids:
        raise ValueError(f"Adjudication incomplete: {blank_adjudicator_ids}/{len(adjudications)} rows "
                         "have a blank adjudicator_id; fill each final decision, identity and reason")
    decisions = {}
    for row in adjudications:
        key = row.get("query_id", ""), row.get("attraction_id", "")
        if key not in expected or key in decisions:
            raise ValueError(f"Unexpected/duplicate adjudication: {key}")
        if row.get("adjudicator_id", "").strip() != people[2]:
            raise ValueError(f"Adjudicator identity mismatch for {key}: CSV must use the "
                             "same ID as attestation.json")
        for column in ADJUDICATION_COLUMNS[:8]:
            if str(row.get(column, "")) != str(expected[key].get(column, "")):
                raise ValueError(f"Original reviews changed in adjudication: {key}")
        decisions[key] = _grade(row.get("final_relevance_0_to_3", ""), row.get("final_cannot_judge", ""),
                                row.get("reason", ""), key)
    if set(decisions) != set(expected):
        raise ValueError("Some disagreements lack adjudication")
    queries = {row["query_id"]: row for row in pool["queries"]}
    final_rows = []
    for key in sorted(validated["R1"]):
        r1, r2 = validated["R1"][key], validated["R2"][key]
        grade = r1["grade"] if r1["grade"] == r2["grade"] else decisions[key]
        final_rows.append({"query_id": key[0], "attraction_id": key[1],
                           "relevance_0_to_3": grade, "cannot_judge": grade is None,
                           "resolution": "agreement" if r1["grade"] == r2["grade"] else "adjudicated",
                           "split": pool["splits"][key[0]]})
    grouped = defaultdict(lambda: {"positive": [], "negative": []})
    for row in final_rows:
        if row["relevance_0_to_3"] is None:
            continue
        bucket = "positive" if row["relevance_0_to_3"] >= 2 else "negative"
        grouped[row["query_id"]][bucket].append(row["attraction_id"])
    unknown_exclusions = excluded_no_positive_query_ids - set(queries)
    if unknown_exclusions:
        raise ValueError(f"No-positive policy contains unknown queries: {sorted(unknown_exclusions)}")
    invalid_exclusions = [
        query_id for query_id in sorted(excluded_no_positive_query_ids)
        if grouped[query_id]["positive"] or not grouped[query_id]["negative"]
    ]
    if invalid_exclusions:
        raise ValueError(
            "No-positive policy may exclude only queries with zero positives and at least one negative: "
            + ", ".join(invalid_exclusions)
        )
    unbalanced = [
        f"{query_id} ({len(grouped[query_id]['positive'])} positive, "
        f"{len(grouped[query_id]['negative'])} negative, "
        f"{sum(row['query_id'] == query_id and row['cannot_judge'] for row in final_rows)} cannot_judge)"
        for query_id in sorted(queries)
        if query_id not in excluded_no_positive_query_ids
        and (not grouped[query_id]["positive"] or not grouped[query_id]["negative"])
    ]
    if unbalanced:
        raise ValueError("Queries lacking a judged positive or negative: " + "; ".join(unbalanced))
    pairs = []
    for query_id in sorted(queries):
        if query_id in excluded_no_positive_query_ids:
            continue
        positive, negative = grouped[query_id]["positive"], grouped[query_id]["negative"]
        for pos in sorted(positive, key=int):
            for neg in sorted(negative, key=int):
                pairs.append(PreferencePair(query_id=query_id,
                                            preference_node_ids=tuple(queries[query_id]["preference_node_ids"]),
                                            positive_destination_id=f"attraction:{pos}",
                                            negative_destination_id=f"attraction:{neg}",
                                            label_source="human_annotation",
                                            split=pool["splits"][query_id]))
    validate_pairs(graph, pairs)
    return final_rows, [dict(query_id=p.query_id, preference_node_ids=list(p.preference_node_ids),
                             positive_destination_id=p.positive_destination_id,
                             negative_destination_id=p.negative_destination_id,
                             label_source=p.label_source, split=p.split, confidence=p.confidence)
                        for p in pairs]
