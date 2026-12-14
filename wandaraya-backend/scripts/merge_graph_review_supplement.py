"""Merge a frozen base review packet with one verified supplemental packet."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import shutil

from app.graph_recommendation.human_review import (
    ADJUDICATION_COLUMNS, REVIEW_COLUMNS, digest, disagreements, read_csv,
    validate_reviews, write_csv,
)


def merge(base: Path, supplement: Path, output: Path) -> dict:
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use a new, empty combined packet directory")
    base_pool = json.loads((base / "pool_private.json").read_text(encoding="utf-8"))
    supplement_pool = json.loads((supplement / "pool_private.json").read_text(encoding="utf-8"))
    base_manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    supplement_manifest = json.loads((supplement / "manifest.json").read_text(encoding="utf-8"))
    if base_manifest.get("pool_sha256") != digest(base_pool):
        raise ValueError("Base pool digest mismatch")
    if supplement_manifest.get("pool_sha256") != digest(supplement_pool):
        raise ValueError("Supplement pool digest mismatch")
    if (supplement_pool.get("graph_sha256") != base_pool.get("graph_sha256")
            or supplement_pool.get("base_pool_sha256") != digest(base_pool)):
        raise ValueError("Supplement does not bind to the base packet")
    base_queries = {row["query_id"]: row for row in base_pool["queries"]}
    for query in supplement_pool["queries"]:
        if query != base_queries.get(query["query_id"]):
            raise ValueError(f"Supplement query changed: {query['query_id']}")
        if supplement_pool["splits"].get(query["query_id"]) != base_pool["splits"].get(query["query_id"]):
            raise ValueError(f"Supplement split changed: {query['query_id']}")

    base_keys = {(row["query_id"], row["attraction_id"]) for row in base_pool["rows"]}
    supplement_keys = {(row["query_id"], row["attraction_id"]) for row in supplement_pool["rows"]}
    if base_keys & supplement_keys:
        raise ValueError("Supplement repeats previously reviewed candidates")
    if len(supplement_keys) != len(supplement_pool["rows"]):
        raise ValueError("Supplement contains duplicate candidates")

    base_validated = validate_reviews(base_pool, {
        "R1": base / "reviewer_R1.csv", "R2": base / "reviewer_R2.csv",
    })
    supplement_validated = validate_reviews(supplement_pool, {
        "R1": supplement / "reviewer_R1.csv", "R2": supplement / "reviewer_R2.csv",
    })
    combined_rows = sorted(
        [*base_pool["rows"], *supplement_pool["rows"]],
        key=lambda row: (row["query_id"], int(row["attraction_id"])),
    )
    combined_pool = {
        **base_pool,
        "schema_version": "graph_human_review_combined_v1",
        "rows": combined_rows,
        "supplements": [{
            "pool_sha256": digest(supplement_pool),
            "queries": len(supplement_pool["queries"]),
            "candidate_rows": len(supplement_pool["rows"]),
            "previous_candidates_excluded": True,
        }],
    }

    base_sources = json.loads((base / "sources_private.json").read_text(encoding="utf-8"))
    supplement_sources = json.loads((supplement / "sources_private.json").read_text(encoding="utf-8"))
    combined_sources = sorted(
        [*base_sources, *supplement_sources],
        key=lambda row: (row["query_id"], int(row["attraction_id"])),
    )
    if {(row["query_id"], row["attraction_id"]) for row in combined_sources} != {
            (row["query_id"], row["attraction_id"]) for row in combined_rows}:
        raise ValueError("Combined source provenance does not cover the combined pool")

    output.mkdir(parents=True, exist_ok=True)
    (output / "pool_private.json").write_text(
        json.dumps(combined_pool, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (output / "sources_private.json").write_text(
        json.dumps(combined_sources, indent=2) + "\n", encoding="utf-8"
    )
    for reviewer in ("R1", "R2"):
        rows = [
            *read_csv(base / f"reviewer_{reviewer}.csv", REVIEW_COLUMNS),
            *read_csv(supplement / f"reviewer_{reviewer}.csv", REVIEW_COLUMNS),
        ]
        rows.sort(key=lambda row: (row["query_id"], int(row["attraction_id"])))
        write_csv(output / f"reviewer_{reviewer}.csv", REVIEW_COLUMNS, rows)

    combined_validated = {
        reviewer: {**base_validated[reviewer], **supplement_validated[reviewer]}
        for reviewer in ("R1", "R2")
    }
    expected = disagreements(combined_validated)
    existing = [
        *read_csv(base / "adjudication.csv", ADJUDICATION_COLUMNS),
        *read_csv(supplement / "adjudication.csv", ADJUDICATION_COLUMNS),
    ]
    expected_evidence = {(row["query_id"], row["attraction_id"]): row for row in expected}
    if len(existing) != len(expected_evidence):
        raise ValueError("Combined adjudication row count does not match reviewer disagreements")
    for row in existing:
        key = row["query_id"], row["attraction_id"]
        if key not in expected_evidence:
            raise ValueError(f"Unexpected combined adjudication row: {key}")
        if any(str(row[column]) != str(expected_evidence[key][column])
               for column in ADJUDICATION_COLUMNS[:8]):
            raise ValueError(f"Combined adjudication evidence changed: {key}")
    existing.sort(key=lambda row: (row["query_id"], int(row["attraction_id"])))
    write_csv(output / "adjudication.csv", ADJUDICATION_COLUMNS, existing)

    if not (base / "attestation.json").exists():
        raise FileNotFoundError("Base attestation is required")
    shutil.copy2(base / "attestation.json", output / "attestation.json")
    shutil.copy2(base / "attestation.template.json", output / "attestation.template.json")
    manifest = {
        "graph_sha256": combined_pool["graph_sha256"],
        "base_pool_sha256": digest(base_pool),
        "supplement_pool_sha256": digest(supplement_pool),
        "pool_sha256": digest(combined_pool),
        "queries": len(combined_pool["queries"]),
        "candidate_rows": len(combined_rows),
        "split_query_counts": dict(sorted(Counter(combined_pool["splits"].values()).items())),
        "reviewer_files": ["reviewer_R1.csv", "reviewer_R2.csv"],
        "adjudication_rows": len(existing),
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--supplement", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(merge(args.base, args.supplement, args.output), indent=2))
