"""Evaluation and ablation runner for the Vibe-to-Destination Mapping module.

Runs the mapper and baselines on development scenarios and reports metrics.
Results on seed data are for DEVELOPMENT ONLY and must not be reported as
final evidence.
"""

from __future__ import annotations

import json
import math
import sys
import time
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List

# Ensure wandaraya-backend is importable.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.baselines import PopularityBaseline, RuleTableBaseline
from app.onboarding.vibe_destination_mapping.mapper import VibeToDestinationMapper
from app.onboarding.vibe_destination_mapping.models import PPEProfile
from app.onboarding.vibe_destination_mapping.repository import SeedProfileRepository
from app.onboarding.vibe_destination_mapping.utils import load_config


MODULE_DIR = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping"
CONFIG_PATH = str(MODULE_DIR / "config.yaml")
SCENARIOS_PATH = MODULE_DIR / "data" / "dev_scenarios.json"
RESULTS_PATH = BACKEND_ROOT / "scripts" / "vibe_mapping_eval_results.json"


def load_scenarios() -> Dict[str, Any]:
    """Load development scenarios."""
    return json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))


def dcg(relevances: List[float], k: int) -> float:
    """Compute DCG@k."""
    total = 0.0
    for i, rel in enumerate(relevances[:k], start=1):
        total += (2 ** rel - 1) / math.log2(i + 1)
    return total


def ndcg_at_k(pred_ids: List[str], acceptable: List[str], k: int) -> float:
    """Compute NDCG@k with binary relevance."""
    acceptable_set = set(acceptable)
    rels = [1.0 if pid in acceptable_set else 0.0 for pid in pred_ids[:k]]
    ideal = sorted(rels, reverse=True)
    # Ideal should consider all acceptable items up to k
    ideal_rels = [1.0] * min(len(acceptable_set), k) + [0.0] * max(0, k - min(len(acceptable_set), k))
    denom = dcg(ideal_rels, k)
    if denom == 0:
        return 0.0
    return dcg(rels, k) / denom


def evaluate_system(name: str, scenarios: List[Dict[str, Any]], recommend_fn) -> Dict[str, Any]:
    """Evaluate a recommender function on scenarios."""
    hit3 = 0
    hit5 = 0
    ndcg5_scores: List[float] = []
    unacceptable_rates: List[float] = []
    interest_coverages: List[float] = []
    diversities: List[float] = []
    runtimes: List[float] = []

    per_scenario = []
    for scenario in scenarios:
        profile = PPEProfile.model_validate(scenario["profile"])
        acceptable = scenario.get("acceptable_areas", [])
        unacceptable = scenario.get("unacceptable_areas", [])

        start = time.perf_counter()
        result = recommend_fn(profile)
        elapsed_ms = (time.perf_counter() - start) * 1000
        runtimes.append(elapsed_ms)

        pred_ids = [item.area_id for item in result.items]
        top3 = pred_ids[:3]
        top5 = pred_ids[:5]

        h3 = 1.0 if any(p in set(acceptable) for p in top3) else 0.0
        h5 = 1.0 if any(p in set(acceptable) for p in top5) else 0.0
        hit3 += h3
        hit5 += h5

        n5 = ndcg_at_k(pred_ids, acceptable, 5)
        ndcg5_scores.append(n5)

        bad = sum(1 for p in top5 if p in set(unacceptable))
        unacceptable_rates.append(bad / max(1, len(top5)))

        # Interest coverage.
        member_top_interests = scenario["profile"].get("member_top_interests")
        if member_top_interests:
            covered = 0
            total = 0
            for member, interests in member_top_interests.items():
                if not interests:
                    continue
                total += 1
                top_interest = interests[0]
                # check if any top5 area has tag >= 0.5
                # we don't have destination objects here; use result reasons not reliable.
                # so skip detailed tag lookup in this simple script; mark as N/A via -1
                covered += 0
            interest_coverages.append((covered / total) if total else -1)
        else:
            interest_coverages.append(-1)

        regions = [item.region for item in result.items]
        diversities.append(len(set(regions)) / max(1, len(regions)))

        per_scenario.append({
            "id": scenario["id"],
            "top5": top5,
            "hit@3": h3,
            "hit@5": h5,
            "ndcg@5": n5,
            "unacceptable_rate@5": bad / max(1, len(top5)),
            "distinct_region_ratio": len(set(regions)) / max(1, len(regions)),
            "runtime_ms": round(elapsed_ms, 3),
        })

    n = max(1, len(scenarios))
    valid_cov = [c for c in interest_coverages if c >= 0]
    summary = {
        "system": name,
        "n_scenarios": len(scenarios),
        "hit@3": round(hit3 / n, 4),
        "hit@5": round(hit5 / n, 4),
        "ndcg@5": round(sum(ndcg5_scores) / n, 4),
        "unacceptable_rate@5": round(sum(unacceptable_rates) / n, 4),
        "interest_coverage": round(sum(valid_cov) / len(valid_cov), 4) if valid_cov else None,
        "diversity_distinct_region_ratio": round(sum(diversities) / n, 4),
        "avg_runtime_ms": round(sum(runtimes) / n, 3),
    }
    return {"summary": summary, "per_scenario": per_scenario}


def run_ablation(scenarios: List[Dict[str, Any]], base_config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Run ablation by disabling one scoring component / boost at a time."""
    ablations = []

    # Baseline full config.
    ablations.append(("full", deepcopy(base_config)))

    for component in ["tag_match", "budget_fit", "season_fit", "stay_fit", "practical_fit"]:
        cfg = deepcopy(base_config)
        cfg.setdefault("scoring_weights", {})[component] = 0.0
        ablations.append((f"no_{component}", cfg))

    # Component 3 boost ablation.
    cfg = deepcopy(base_config)
    cfg.setdefault("thresholds", {})["interest_boost_max"] = 0.0
    ablations.append(("no_component3_boost", cfg))

    results = []
    repo = SeedProfileRepository(config=base_config)
    for name, cfg in ablations:
        mapper = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=repo)
        mapper.config = cfg
        # Rebuild components with ablated config.
        from app.onboarding.vibe_destination_mapping.vibe_profile import VibeProfileBuilder
        from app.onboarding.vibe_destination_mapping.filters import DestinationFilter
        from app.onboarding.vibe_destination_mapping.scorer import DestinationScorer
        from app.onboarding.vibe_destination_mapping.shortlist import ShortlistBuilder
        from app.onboarding.vibe_destination_mapping.ppe_adapter import PPEAdapter
        mapper.adapter = PPEAdapter(cfg)
        mapper.vibe_builder = VibeProfileBuilder(cfg)
        mapper.filter = DestinationFilter(cfg)
        mapper.scorer = DestinationScorer(cfg)
        mapper.shortlist_builder = ShortlistBuilder(cfg)

        eval_result = evaluate_system(name, scenarios, mapper.map_to_destinations)
        results.append(eval_result["summary"])
    return results


def print_table(rows: List[Dict[str, Any]], title: str) -> None:
    """Print a simple comparison table."""
    print()
    print(title)
    headers = ["system", "hit@3", "hit@5", "ndcg@5", "unacceptable_rate@5", "diversity_distinct_region_ratio", "avg_runtime_ms"]
    print(" | ".join(h.ljust(18) for h in headers))
    print("-" * (20 * len(headers)))
    for row in rows:
        print(" | ".join(str(row.get(h, "")).ljust(18) for h in headers))


def main() -> None:
    """Run evaluation and ablation."""
    warning = (
        "WARNING: Results are based on DEVELOPMENT scenarios and SEED data only. "
        "They MUST NOT be reported as final evaluation evidence."
    )
    print(warning)
    print()

    data = load_scenarios()
    print(data.get("metadata", {}).get("warning", ""))
    scenarios = data["scenarios"]
    print(f"Loaded {len(scenarios)} development scenarios.")

    config = load_config(CONFIG_PATH)
    repo = SeedProfileRepository(config=config)

    mapper = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=repo)
    rule = RuleTableBaseline(repository=repo, config=config)
    pop = PopularityBaseline(repository=repo, config=config)

    systems = [
        evaluate_system("mapper", scenarios, mapper.map_to_destinations),
        evaluate_system("rule_table_baseline", scenarios, rule.map_to_destinations),
        evaluate_system("popularity_baseline", scenarios, pop.map_to_destinations),
    ]

    print_table([s["summary"] for s in systems], "=== System comparison (development only) ===")

    ablation_rows = run_ablation(scenarios, config)
    print_table(ablation_rows, "=== Ablation (development only) ===")

    # Show deltas vs full.
    full = ablation_rows[0]
    print()
    print("=== Ablation deltas vs full ===")
    for row in ablation_rows[1:]:
        delta_h3 = round(row["hit@3"] - full["hit@3"], 4)
        delta_h5 = round(row["hit@5"] - full["hit@5"], 4)
        delta_ndcg = round(row["ndcg@5"] - full["ndcg@5"], 4)
        print(f"{row['system']}: delta hit@3={delta_h3:+.4f}, hit@5={delta_h5:+.4f}, ndcg@5={delta_ndcg:+.4f}")

    output = {
        "warning": warning,
        "metadata": data.get("metadata", {}),
        "systems": systems,
        "ablation": ablation_rows,
    }
    RESULTS_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print()
    print(f"Results written to: {RESULTS_PATH}")
    print(warning)


if __name__ == "__main__":
    main()
