"""Preserve prior human adjudications for unchanged review rows in a new packet."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil

from app.graph_recommendation.human_review import ADJUDICATION_COLUMNS, digest, read_csv


def carry(source: Path, target: Path) -> dict:
    source_pool = json.loads((source / "pool_private.json").read_text(encoding="utf-8"))
    target_pool = json.loads((target / "pool_private.json").read_text(encoding="utf-8"))
    for folder, pool in ((source, source_pool), (target, target_pool)):
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        if manifest["pool_sha256"] != digest(pool):
            raise ValueError(f"Frozen pool changed: {folder}")
    if source_pool["graph_sha256"] != target_pool["graph_sha256"]:
        raise ValueError("Graph snapshot changed")
    source_context = {(row["query_id"], row["attraction_id"]): row for row in source_pool["rows"]}
    target_context = {(row["query_id"], row["attraction_id"]): row for row in target_pool["rows"]}
    source_path, target_path = source / "adjudication.csv", target / "adjudication.csv"
    backup = target / "adjudication.before_carry_forward.csv"
    manifest_path = target / "adjudication_carry_forward_manifest.json"
    if backup.exists() or manifest_path.exists():
        raise FileExistsError("Adjudication carry-forward has already been recorded")
    prior = {(row["query_id"], row["attraction_id"]): row
             for row in read_csv(source_path, ADJUDICATION_COLUMNS)}
    current = read_csv(target_path, ADJUDICATION_COLUMNS)
    changed = 0
    for row in current:
        key = row["query_id"], row["attraction_id"]
        old = prior.get(key)
        if old is None or source_context.get(key) != target_context.get(key):
            continue
        if any(row[column] != old[column] for column in ADJUDICATION_COLUMNS[:8]):
            raise ValueError(f"Reviewer evidence changed for prior adjudication: {key}")
        if any(row[column].strip() for column in ADJUDICATION_COLUMNS[8:]):
            raise ValueError(f"Target decision is already filled: {key}")
        if old["final_cannot_judge"].lower() not in {"yes", "no"} or not old["adjudicator_id"].strip() or not old["reason"].strip():
            raise ValueError(f"Source adjudication incomplete: {key}")
        for column in ADJUDICATION_COLUMNS[8:]:
            row[column] = old[column]
        changed += 1
    shutil.copy2(target_path, backup)
    temporary = target_path.with_suffix(".carry.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=ADJUDICATION_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(current)
    temporary.replace(target_path)
    result = {"source_pool_sha256": digest(source_pool),
              "target_pool_sha256": digest(target_pool),
              "source_adjudication_sha256": sha256(source_path.read_bytes()).hexdigest(),
              "carried_decisions": changed,
              "remaining_blank_decisions": sum(not row["adjudicator_id"].strip() for row in current)}
    manifest_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(carry(args.source, args.target), indent=2))
