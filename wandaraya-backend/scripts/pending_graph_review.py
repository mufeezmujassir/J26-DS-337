"""Make compact human-review forms for unfinished rows and import completed grades."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil

from app.graph_recommendation.human_review import REVIEW_COLUMNS, _grade, digest, read_csv, write_csv


PENDING_COLUMNS = (
    "reviewer_id", "query_id", "query", "attraction_id", "attraction_name", "district",
    "categories", "activities", "description", "context_sha256",
    "relevance_0_to_3", "cannot_judge", "reason",
)


def _context_digest(row: dict) -> str:
    return digest({column: row[column] for column in REVIEW_COLUMNS[1:10]})


def _incomplete(row: dict) -> bool:
    try:
        _grade(row["relevance_0_to_3"], row["cannot_judge"], row["reason"],
               (row["query_id"], row["attraction_id"]))
        return False
    except ValueError:
        return True


def _review_rows(packet: Path, reviewer: str) -> list[dict]:
    return read_csv(packet / f"reviewer_{reviewer}.csv", REVIEW_COLUMNS)


def export_pending(packet: Path) -> dict:
    results = {}
    for reviewer in ("R1", "R2"):
        output = packet / f"pending_{reviewer}.csv"
        if output.exists():
            raise FileExistsError(f"Pending form already exists: {output}")
    for reviewer in ("R1", "R2"):
        rows = [row for row in _review_rows(packet, reviewer) if _incomplete(row)]
        output_rows = [{"reviewer_id": reviewer, "query_id": row["query_id"],
                        "query": row["query"], "attraction_id": row["attraction_id"],
                        "attraction_name": row["attraction_name"], "district": row["district"],
                        "categories": row["categories"], "activities": row["activities"],
                        "description": row["description"], "context_sha256": _context_digest(row),
                        "relevance_0_to_3": row["relevance_0_to_3"],
                        "cannot_judge": row["cannot_judge"], "reason": row["reason"]}
                       for row in rows]
        path = packet / f"pending_{reviewer}.csv"
        write_csv(path, PENDING_COLUMNS, output_rows)
        results[reviewer] = {"pending_rows": len(rows), "file": str(path)}
    return results


def import_pending(packet: Path) -> dict:
    planned = {}
    for reviewer in ("R1", "R2"):
        path = packet / f"reviewer_{reviewer}.csv"
        backup = packet / f"reviewer_{reviewer}.before_pending_import.csv"
        if backup.exists():
            raise FileExistsError(f"Import already performed: {backup}")
        rows = _review_rows(packet, reviewer)
        by_key = {(r["query_id"], r["attraction_id"]): r for r in rows}
        if len(by_key) != len(rows):
            raise ValueError(f"Duplicate main reviewer rows for {reviewer}")
        expected = {key for key, row in by_key.items() if _incomplete(row)}
        pending = read_csv(packet / f"pending_{reviewer}.csv", PENDING_COLUMNS)
        seen = set()
        for row in pending:
            key = row["query_id"], row["attraction_id"]
            if row["reviewer_id"] != reviewer or key not in expected or key in seen:
                raise ValueError(f"Unexpected/duplicate pending row for {reviewer}: {key}")
            seen.add(key)
            if row["context_sha256"] != _context_digest(by_key[key]):
                raise ValueError(f"Frozen context hash changed for {reviewer}: {key}")
            _grade(row["relevance_0_to_3"], row["cannot_judge"], row["reason"], key)
        if seen != expected:
            raise ValueError(f"Pending form for {reviewer} does not cover all unfinished rows")
        planned[reviewer] = (path, backup, rows, pending, by_key)
    result = {}
    for reviewer, (path, backup, rows, pending, by_key) in planned.items():
        shutil.copy2(path, backup)
        for row in pending:
            target = by_key[row["query_id"], row["attraction_id"]]
            for column in REVIEW_COLUMNS[10:]:
                target[column] = row[column]
        temporary = path.with_suffix(".pending.tmp")
        with temporary.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=REVIEW_COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        temporary.replace(path)
        result[reviewer] = {"imported_rows": len(pending),
                            "pending_form_sha256": sha256((packet / f"pending_{reviewer}.csv").read_bytes()).hexdigest(),
                            "backup": str(backup)}
    (packet / "pending_import_manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("export", "import"))
    parser.add_argument("--packet", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(export_pending(args.packet) if args.command == "export" else import_pending(args.packet), indent=2))
