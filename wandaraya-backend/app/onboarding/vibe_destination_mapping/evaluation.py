"""Evaluation harness for Vibe-to-Destination Mapping (development only).

This module computes simple ranking metrics on developer-written scenarios.
It MUST NOT be used to claim final evaluation evidence when run on seed data
or dev scenarios.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence

from .models import DestinationShortlist, PPEProfile

SEED_DATA_WARNING = (
    "SEED DATA / DEV SCENARIOS ONLY - NOT FINAL EVIDENCE. "
    "Results are for development debugging and tuning only."
)


def _dcg(relevances: Sequence[float], k: int) -> float:
    total = 0.0
    for i, rel in enumerate(relevances[:k], start=1):
        total += (2 ** rel - 1) / math.log2(i + 1)
    return total


def ndcg_at_k(pred_ids: Sequence[str], acceptable: Sequence[str], k: int) -> float:
    acceptable_set = set(acceptable)
    rels = [1.0 if pid in acceptable_set else 0.0 for pid in pred_ids[:k]]
    ideal_rels = [1.0] * min(len(acceptable_set), k) + [0.0] * max(0, k - min(len(acceptable_set), k))
    denom = _dcg(ideal_rels, k)
    if denom == 0:
        return 0.0
    return _dcg(rels, k) / denom


def hit_at_k(pred_ids: Sequence[str], acceptable: Sequence[str], k: int) -> float:
    acceptable_set = set(acceptable)
    return 1.0 if any(pid in acceptable_set for pid in pred_ids[:k]) else 0.0


def unacceptable_rate_at_k(pred_ids: Sequence[str], unacceptable: Sequence[str], k: int) -> float:
    bad_set = set(unacceptable)
    top = list(pred_ids[:k])
    if not top:
        return 0.0
    return sum(1 for pid in top if pid in bad_set) / len(top)


def distinct_region_ratio(items: Sequence[Any]) -> float:
    regions = [getattr(item, "region", None) for item in items]
    regions = [r for r in regions if r]
    if not regions:
        return 0.0
    return len(set(regions)) / len(regions)


def load_dev_scenarios(path: str | Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


@dataclass
class ScenarioResult:
    scenario_id: str
    top_ids: List[str]
    hit3: float
    hit5: float
    ndcg5: float
    unacceptable_rate5: float
    distinct_region_ratio: float
    runtime_ms: float


class EvaluationHarness:
    """Run dev-scenario evaluation for mapper/baselines."""

    def __init__(self, scenarios: List[Dict[str, Any]]) -> None:
        self.scenarios = scenarios

    @classmethod
    def from_file(cls, path: str | Path) -> "EvaluationHarness":
        data = load_dev_scenarios(path)
        return cls(data.get("scenarios", []))

    def evaluate_system(
        self,
        name: str,
        recommend_fn: Callable[[PPEProfile], DestinationShortlist],
    ) -> Dict[str, Any]:
        per: List[Dict[str, Any]] = []
        hit3_total = hit5_total = 0.0
        ndcg5_total = 0.0
        bad_total = 0.0
        div_total = 0.0
        runtime_total = 0.0

        for scenario in self.scenarios:
            profile = PPEProfile.model_validate(scenario["profile"])
            acceptable = scenario.get("acceptable_areas", []) or []
            unacceptable = scenario.get("unacceptable_areas", []) or []

            start = time.perf_counter()
            result = recommend_fn(profile)
            runtime_ms = (time.perf_counter() - start) * 1000.0

            pred_ids = [item.area_id for item in result.items]
            h3 = hit_at_k(pred_ids, acceptable, 3)
            h5 = hit_at_k(pred_ids, acceptable, 5)
            n5 = ndcg_at_k(pred_ids, acceptable, 5)
            bad5 = unacceptable_rate_at_k(pred_ids, unacceptable, 5)
            div = distinct_region_ratio(result.items)

            hit3_total += h3
            hit5_total += h5
            ndcg5_total += n5
            bad_total += bad5
            div_total += div
            runtime_total += runtime_ms

            per.append({
                "id": scenario.get("id"),
                "top5": pred_ids[:5],
                "hit@3": h3,
                "hit@5": h5,
                "ndcg@5": n5,
                "unacceptable_rate@5": bad5,
                "distinct_region_ratio": div,
                "runtime_ms": round(runtime_ms, 3),
            })

        n = max(1, len(self.scenarios))
        summary = {
            "system": name,
            "n_scenarios": len(self.scenarios),
            "hit@3": round(hit3_total / n, 4),
            "hit@5": round(hit5_total / n, 4),
            "ndcg@5": round(ndcg5_total / n, 4),
            "unacceptable_rate@5": round(bad_total / n, 4),
            "diversity_distinct_region_ratio": round(div_total / n, 4),
            "avg_runtime_ms": round(runtime_total / n, 3),
        }
        return {"summary": summary, "per_scenario": per}

    def compare(self, systems: Dict[str, Callable[[PPEProfile], DestinationShortlist]]) -> Dict[str, Any]:
        results = [self.evaluate_system(name, fn) for name, fn in systems.items()]
        return {
            "warning": SEED_DATA_WARNING,
            "n_scenarios": len(self.scenarios),
            "systems": results,
            "summaries": [r["summary"] for r in results],
        }
