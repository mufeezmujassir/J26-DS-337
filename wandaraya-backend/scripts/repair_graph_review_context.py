"""Restore frozen description text after spreadsheet CSV encoding damage.

Reviewer grades, cannot_judge values, and reasons are copied without edits.
The original completed CSVs are backed up before any replacement.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import shutil

from app.graph_recommendation.human_review import REVIEW_COLUMNS, digest, read_csv


def repair(packet: Path) -> dict:
    pool = json.loads((packet / "pool_private.json").read_text(encoding="utf-8"))
    manifest = json.loads((packet / "manifest.json").read_text(encoding="utf-8"))
    if digest(pool) != manifest["pool_sha256"]:
        raise ValueError("Frozen pool does not match its manifest")
    expected = {(row["query_id"], row["attraction_id"]): row for row in pool["rows"]}
    planned = {}
    for reviewer in ("R1", "R2"):
        path = packet / f"reviewer_{reviewer}.csv"
        backup = packet / f"reviewer_{reviewer}.before_context_repair.csv"
        if backup.exists():
            raise FileExistsError(f"Backup already exists: {backup}")
        rows = read_csv(path, REVIEW_COLUMNS)
        if len(rows) != len(expected):
            raise ValueError(f"Reviewer {reviewer} row count changed")
        seen = set()
        changed = 0
        for row in rows:
            key = row["query_id"], row["attraction_id"]
            if row["reviewer_id"] != reviewer or key not in expected or key in seen:
                raise ValueError(f"Unexpected or repeated reviewer row: {key}")
            seen.add(key)
            for column in REVIEW_COLUMNS[1:10]:
                if column != "description" and row[column] != expected[key][column]:
                    raise ValueError(f"Non-description frozen field changed for {key}: {column}")
            if row["description"] != expected[key]["description"]:
                row["description"] = expected[key]["description"]
                changed += 1
        planned[reviewer] = (path, backup, rows, changed)
    result = {}
    for reviewer, (path, backup, rows, changed) in planned.items():
        shutil.copy2(path, backup)
        temporary = path.with_suffix(".repair.tmp")
        with temporary.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=REVIEW_COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        temporary.replace(path)
        result[reviewer] = {"restored_descriptions": changed, "backup": str(backup)}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(repair(args.packet), indent=2))
