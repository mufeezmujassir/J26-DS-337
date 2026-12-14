"""Reuse real reviewer entries only when frozen query and attraction context match."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil

from app.graph_recommendation.human_review import REVIEW_COLUMNS, digest, read_csv, validate_reviews


def load_pool(folder: Path) -> dict:
    pool = json.loads((folder / "pool_private.json").read_text(encoding="utf-8"))
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if digest(pool) != manifest["pool_sha256"]:
        raise ValueError(f"Frozen pool has changed: {folder}")
    return pool


def carry(source: Path, target: Path) -> dict:
    source_pool, target_pool = load_pool(source), load_pool(target)
    if source_pool["graph_sha256"] != target_pool["graph_sha256"]:
        raise ValueError("Graph snapshot changed between review packets")
    source_reviews = validate_reviews(source_pool, {
        reviewer: source / f"reviewer_{reviewer}.csv" for reviewer in ("R1", "R2")
    })
    source_context = {(row["query_id"], row["attraction_id"]): row for row in source_pool["rows"]}
    target_context = {(row["query_id"], row["attraction_id"]): row for row in target_pool["rows"]}
    eligible = {key for key, row in target_context.items() if source_context.get(key) == row}
    if not eligible:
        raise ValueError("No unchanged query/attraction rows to carry forward")
    if (target / "carry_forward_manifest.json").exists():
        raise FileExistsError("Carry-forward has already been recorded")
    planned = {}
    for reviewer in ("R1", "R2"):
        path = target / f"reviewer_{reviewer}.csv"
        backup = target / f"reviewer_{reviewer}.before_carry_forward.csv"
        if backup.exists():
            raise FileExistsError(f"Backup already exists: {backup}")
        rows = read_csv(path, REVIEW_COLUMNS)
        if len(rows) != len(target_context):
            raise ValueError(f"Target {reviewer} row count changed")
        seen = set()
        for row in rows:
            key = row["query_id"], row["attraction_id"]
            if key not in target_context or key in seen or row["reviewer_id"] != reviewer:
                raise ValueError(f"Unexpected target review row: {key}")
            seen.add(key)
            if any(row[column] != target_context[key][column] for column in REVIEW_COLUMNS[1:10]):
                raise ValueError(f"Target frozen context changed: {key}")
            if any(row[column].strip() for column in REVIEW_COLUMNS[10:]):
                raise ValueError(f"Target review field is already filled: {key}")
            if key in eligible:
                source_grade = source_reviews[reviewer][key]["grade"]
                row["relevance_0_to_3"] = "" if source_grade is None else str(source_grade)
                row["cannot_judge"] = "yes" if source_grade is None else "no"
                row["reason"] = source_reviews[reviewer][key]["reason"]
        if seen != set(target_context):
            raise ValueError(f"Target {reviewer} does not cover frozen pool")
        planned[reviewer] = (path, backup, rows)
    for path, backup, rows in planned.values():
        shutil.copy2(path, backup)
        temporary = path.with_suffix(".carry.tmp")
        with temporary.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=REVIEW_COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        temporary.replace(path)
    result = {
        "source_pool_sha256": digest(source_pool),
        "target_pool_sha256": digest(target_pool),
        "source_reviewer_sha256": {
            reviewer: sha256((source / f"reviewer_{reviewer}.csv").read_bytes()).hexdigest()
            for reviewer in ("R1", "R2")
        },
        "carried_rows_per_reviewer": len(eligible),
        "remaining_blank_rows_per_reviewer": len(target_context) - len(eligible),
        "carried_query_ids": sorted({key[0] for key in eligible}),
        "new_review_query_ids": sorted({key[0] for key in target_context if key not in eligible}),
    }
    (target / "carry_forward_manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(carry(args.source, args.target), indent=2))
