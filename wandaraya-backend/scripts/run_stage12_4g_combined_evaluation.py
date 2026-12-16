#!/usr/bin/env python3
"""Evaluate the frozen Stage 12.4G v1+v2 prospective packets together."""
from __future__ import annotations

import csv
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.climate.evaluation.prospective_evaluator import evaluate_verified_rows

PACKETS = [
    ("stage12_4g_prospective_review_v1", ROOT / "data/evaluation/stage12_4g"),
    ("stage12_4g_prospective_review_v2", ROOT / "data/evaluation/stage12_4g_v2"),
]
REPORT = ROOT / "data/reports/stage12_4g_combined_validation.json"


def dsn() -> str:
    return os.getenv("DATABASE_URL", "postgresql+psycopg://postgres:root@localhost:5432/wandaraya").replace("postgresql+psycopg://", "postgresql://")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    templates: dict[str, dict[str, dict[str, str]]] = {}
    for version, packet in PACKETS:
        templates[version] = {r["review_item_id"]: r for r in read_csv(packet / "prospective_reviewer_template.csv")}

    with psycopg.connect(dsn()) as conn:
        all_rows: list[dict] = []
        incomplete: list[str] = []
        missing_adjudication: list[str] = []
        for version, packet in PACKETS:
            submissions = conn.execute(
                "SELECT review_item_id, reviewer_id, label FROM climate_reviewer_label_submissions WHERE dataset_version=%s",
                (version,),
            ).fetchall()
            adjudications = dict(conn.execute(
                "SELECT review_item_id, label FROM climate_adjudicated_labels WHERE dataset_version=%s",
                (version,),
            ).fetchall())
            by_item: dict[str, list[tuple[str, str]]] = defaultdict(list)
            for item, reviewer, label in submissions:
                by_item[item].append((reviewer, label))
            for item, meta in templates[version].items():
                values = by_item.get(item, [])
                if len(values) != 2:
                    incomplete.append(f"{version}:{item}")
                    continue
                if values[0][1] == values[1][1]:
                    final = values[0][1]
                else:
                    if item not in adjudications:
                        missing_adjudication.append(f"{version}:{item}")
                        continue
                    final = adjudications[item]
                all_rows.append({**meta, "final_decision": final})

        if incomplete or missing_adjudication:
            result = {
                "status": "INCOMPLETE_REVIEW_PROVENANCE",
                "incomplete_items": incomplete,
                "missing_adjudications": missing_adjudication,
                "human_judgments": sum(
                    conn.execute("SELECT count(*) FROM climate_reviewer_label_submissions WHERE dataset_version=%s", (v,)).fetchone()[0]
                    for v, _ in PACKETS
                ),
                "model_approved": False,
            }
        else:
            scores: dict[tuple[int, int, int, str], tuple[float | None, float | None]] = {}
            for row in all_rows:
                key = (int(row["attraction_id"]), int(row["activity_type_id"]), int(row["calendar_month"]), row["review_dataset_version"])
                if key in scores:
                    continue
                score = conn.execute(
                    """SELECT p.climate_favorability_score, f.baseline_b_multivar_score
                       FROM climate_attraction_activity_seasonality p
                       JOIN climate_seasonality_features f
                         ON f.district_id=p.district_id AND f.dataset_version_id=3
                        AND f.month=p.month AND f.feature_version='12.4c_v1'
                       WHERE p.attraction_id=%s AND p.activity_type_id=%s AND p.month=%s AND p.is_active=true""",
                    key[:3],
                ).fetchone()
                scores[key] = score or (None, None)
            evaluated = []
            for row in all_rows:
                key = (int(row["attraction_id"]), int(row["activity_type_id"]), int(row["calendar_month"]), row["review_dataset_version"])
                candidate, baseline = scores[key]
                if candidate is None or baseline is None:
                    continue
                evaluated.append({**row, "evaluation_query_id": f"{key[0]}:{key[1]}", "candidate_score": candidate, "baseline_score": baseline, "geographic_evidence_level": row["climate_source_type"], "climate_source_identity": row.get("climate_source_identity", "")})
            result = evaluate_verified_rows(evaluated)
            result.update({"status": result.get("decision", "EVALUATED"), "packet_versions": [v for v, _ in PACKETS], "human_judgments": len(all_rows), "model_approved": result.get("decision") == "SUPPORTED_IMPROVEMENT"})

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
