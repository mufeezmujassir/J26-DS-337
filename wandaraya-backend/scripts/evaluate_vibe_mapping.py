"""Evaluation and ablation runner for the Vibe-to-Destination Mapping module.

Runs the mapper and baselines on development scenarios and reports metrics.
Results on seed data are for DEVELOPMENT ONLY and must not be reported as
final evidence.
"""

from __future__ import annotations

import json
import sys
import time
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List

# Ensure wandaraya-backend is importable.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.baselines import (
    PopularityBaseline,
    RandomBaseline,
    RuleTableBaseline,
    TagOnlyBaseline,
)
from app.onboarding.vibe_destination_mapping.evaluation import EvaluationHarness, SEED_DATA_WARNING
from app.onboarding.vibe_destination_mapping.mapper import VibeToDestinationMapper
from app.onboarding.vibe_destination_mapping.repository import SeedProfileRepository
from app.onboarding.vibe_destination_mapping.utils import load_config

MODULE_DIR = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping"
CONFIG_PATH = str(MODULE_DIR / "config.yaml")
SCENARIOS_PATH = MODULE_DIR / "data" / "dev_scenarios.json"
RESULTS_PATH = BACKEND_ROOT / "scripts" / "vibe_mapping_eval_results.json"


def run_ablation(scenarios: List[Dict[str, Any]], base_config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Run ablation by disabling one scoring component / boost at a time."""
    ablations = [("full", deepcopy(base_config))]
    for component in ["tag_match", "budget_fit", "season_fit", "stay_fit", "practical_fit"]:
        cfg = deepcopy(base_config)
        cfg.setdefault("scoring_weights", {})[component] = 0.0
        ablations.append((f"no_{component}", cfg))

    cfg = deepcopy(base_config)
    cfg.setdefault("thresholds", {})["interest_boost_max"] = 0.0
    ablations.append(("no_component3_boost", cfg))

    results = []
    repo = SeedProfileRepository(config=base_config)
    harness = EvaluationHarness(scenarios)
    for name, cfg in ablations:
        mapper = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=repo)
        mapper.config = cfg
        from app.onboarding.vibe_destination_mapping.filters import DestinationFilter
        from app.onboarding.vibe_destination_mapping.ppe_adapter import PPEAdapter
        from app.onboarding.vibe_destination_mapping.scorer import DestinationScorer
        from app.onboarding.vibe_destination_mapping.shortlist import ShortlistBuilder
        from app.onboarding.vibe_destination_mapping.vibe_profile import VibeProfileBuilder

        mapper.adapter = PPEAdapter(cfg)
        mapper.vibe_builder = VibeProfileBuilder(cfg)
        mapper.filter = DestinationFilter(cfg)
        mapper.scorer = DestinationScorer(cfg)
        mapper.shortlist_builder = ShortlistBuilder(cfg)
        results.append(harness.evaluate_system(name, mapper.map_to_destinations)["summary"])
    return results


def print_table(rows: List[Dict[str, Any]], title: str) -> None:
    print()
    print(title)
    headers = ["system", "hit@3", "hit@5", "ndcg@5", "unacceptable_rate@5", "diversity_distinct_region_ratio", "avg_runtime_ms"]
    print(" | ".join(h.ljust(28) for h in headers))
    print("-" * (30 * len(headers)))
    for row in rows:
        print(" | ".join(str(row.get(h, "")).ljust(28) for h in headers))


def main() -> None:
    data = json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))
    scenarios = data["scenarios"]
    print(SEED_DATA_WARNING)
    print(data.get("metadata", {}).get("warning", ""))
    print(f"Loaded {len(scenarios)} development scenarios.")

    config = load_config(CONFIG_PATH)
    repo = SeedProfileRepository(config=config)
    harness = EvaluationHarness(scenarios)

    systems = {
        "mapper": VibeToDestinationMapper(config_path=CONFIG_PATH, repository=repo).map_to_destinations,
        "rule_table_baseline": RuleTableBaseline(repository=repo, config=config).map_to_destinations,
        "popularity_baseline": PopularityBaseline(repository=repo, config=config).map_to_destinations,
        "random_baseline_seed42": RandomBaseline(repository=repo, config=config, seed=42).map_to_destinations,
        "tag_only_baseline": TagOnlyBaseline(repository=repo, config=config).map_to_destinations,
    }
    comparison = harness.compare(systems)
    print_table(comparison["summaries"], "=== System comparison (development only) ===")

    ablation_rows = run_ablation(scenarios, config)
    print_table(ablation_rows, "=== Ablation (development only) ===")

    full = ablation_rows[0]
    print()
    print("=== Ablation deltas vs full ===")
    for row in ablation_rows[1:]:
        print(
            f"{row['system']}: delta hit@3={row['hit@3'] - full['hit@3']:+.4f}, "
            f"hit@5={row['hit@5'] - full['hit@5']:+.4f}, ndcg@5={row['ndcg@5'] - full['ndcg@5']:+.4f}"
        )

    output = {
        "warning": SEED_DATA_WARNING,
        "metadata": data.get("metadata", {}),
        "systems": comparison["systems"],
        "summaries": comparison["summaries"],
        "ablation": ablation_rows,
    }
    RESULTS_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print()
    print(f"Results written to: {RESULTS_PATH}")
    print(SEED_DATA_WARNING)


if __name__ == "__main__":
    main()
