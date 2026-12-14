"""Export and import only unfinished human adjudication decisions."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil

from app.graph_recommendation.human_review import ADJUDICATION_COLUMNS, _grade, digest, read_csv, write_csv


PENDING_COLUMNS = (*ADJUDICATION_COLUMNS[:8], "evidence_sha256", *ADJUDICATION_COLUMNS[8:])


def _evidence_hash(row: dict) -> str:
    return digest({column: row[column] for column in ADJUDICATION_COLUMNS[:8]})


def export_pending(packet: Path) -> dict:
    output = packet / "pending_adjudication.csv"
    if output.exists():
        raise FileExistsError(f"Pending adjudication form already exists: {output}")
    rows = read_csv(packet / "adjudication.csv", ADJUDICATION_COLUMNS)
    pending = [{**row, "evidence_sha256": _evidence_hash(row)}
               for row in rows if not row["adjudicator_id"].strip()]
    write_csv(output, PENDING_COLUMNS, pending)
    return {"pending_decisions": len(pending), "file": str(output)}


def import_pending(packet: Path) -> dict:
    path = packet / "adjudication.csv"
    backup = packet / "adjudication.before_pending_import.csv"
    if backup.exists():
        raise FileExistsError(f"Import already performed: {backup}")
    rows = read_csv(path, ADJUDICATION_COLUMNS)
    by_key = {(row["query_id"], row["attraction_id"]): row for row in rows}
    if len(by_key) != len(rows):
        raise ValueError("Duplicate adjudication rows")
    expected = {key for key, row in by_key.items() if not row["adjudicator_id"].strip()}
    pending_path = packet / "pending_adjudication.csv"
    pending = read_csv(pending_path, PENDING_COLUMNS)
    seen = set()
    for row in pending:
        key = row["query_id"], row["attraction_id"]
        if key not in expected or key in seen:
            raise ValueError(f"Unexpected or duplicate pending adjudication: {key}")
        seen.add(key)
        if row["evidence_sha256"] != _evidence_hash(by_key[key]):
            raise ValueError(f"Reviewer evidence hash changed: {key}")
        if not row["adjudicator_id"].strip():
            raise ValueError(f"Adjudicator ID missing: {key}")
        _grade(row["final_relevance_0_to_3"], row["final_cannot_judge"], row["reason"], key)
    if seen != expected:
        raise ValueError("Pending form does not cover every unfinished adjudication")
    shutil.copy2(path, backup)
    for row in pending:
        target = by_key[row["query_id"], row["attraction_id"]]
        for column in ADJUDICATION_COLUMNS[8:]:
            target[column] = row[column]
    temporary = path.with_suffix(".pending.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=ADJUDICATION_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)
    result = {"imported_decisions": len(pending),
              "pending_form_sha256": sha256(pending_path.read_bytes()).hexdigest(),
              "backup": str(backup)}
    (packet / "adjudication_pending_import_manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("export", "import"))
    parser.add_argument("--packet", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(export_pending(args.packet) if args.command == "export" else import_pending(args.packet), indent=2))
