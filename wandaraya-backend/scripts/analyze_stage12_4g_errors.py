#!/usr/bin/env python3
"""Create a per-activity error report from the frozen combined evaluation."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/reports/stage12_4g_combined_validation.json"
OUTPUT = ROOT / "data/reports/stage12_4g_error_analysis.json"


def main() -> None:
    report = json.loads(SOURCE.read_text(encoding="utf-8"))
    groups = defaultdict(list)
    for row in report.get("query_results", []):
        groups[row.get("activity_type", "UNKNOWN")].append(row)

    activities = []
    for activity, rows in sorted(groups.items()):
        diffs = [float(row.get("ndcg5_difference", 0.0)) for row in rows]
        losses = [value for value in diffs if value < 0]
        activities.append({
            "activity_type": activity,
            "query_count": len(rows),
            "mean_ndcg5_difference": sum(diffs) / len(diffs) if diffs else 0.0,
            "negative_query_count": len(losses),
            "worst_ndcg5_difference": min(diffs) if diffs else 0.0,
            "positive_query_count": sum(value > 0 for value in diffs),
            "unchanged_query_count": sum(value == 0 for value in diffs),
        })

    result = {
        "source": str(SOURCE.relative_to(ROOT)),
        "decision": report.get("decision"),
        "production_model_approved": report.get("model_approved", False),
        "activities": sorted(activities, key=lambda item: item["mean_ndcg5_difference"]),
        "interpretation": {
            "use": "research_error_analysis_only",
            "production_reranking_changed": False,
            "next_actions": [
                "Review weak or unclassified attraction-activity mappings for the worst activities.",
                "Improve attraction-level climate coverage where district proxy is used.",
                "Recalibrate only on a new validation split; keep this combined result sealed.",
            ],
        },
    }
    OUTPUT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
