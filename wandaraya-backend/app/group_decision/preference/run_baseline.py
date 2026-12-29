"""CLI runner for Step 5b: TF-IDF preference category classification baseline.

Usage (from wandaraya-backend/):
    python -m preference.run_baseline
    python preference/run_baseline.py --config configs/config.yaml
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure wandaraya-backend root is on sys.path for direct script execution
BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.group_decision.preference.baseline import run_preference_baseline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run TF-IDF + Logistic Regression baseline for preference category classification."
    )
    parser.add_argument(
        "--config",
        type=str,
        default="configs/config.yaml",
        help="Path to YAML configuration file (default: configs/config.yaml).",
    )
    return parser.parse_args()


def print_summary_table(results: dict) -> None:
    """Print formatted test evaluation summary to stdout."""
    metrics = results.get("test_metrics", {})
    no_pref = results.get("no_preference_metrics", {})
    by_ct = results.get("by_conflict_type", {})

    print("\n" + "=" * 78)
    print("  WANDARAYA C3 - PREFERENCE CATEGORY TF-IDF BASELINE (TEST SPLIT)")
    print("=" * 78)
    print(f"  Random Seed                     : {results.get('seed')}")
    print(f"  Validation Tuned Threshold      : {results.get('threshold', 0.0):.4f}")
    print(f"  Validation Macro-F1             : {results.get('validation_macro_f1', 0.0):.4f}")
    print("-" * 78)
    print(f"  Test Subset Accuracy (Exact)    : {metrics.get('subset_accuracy', 0.0):.4f}")
    print(
        f"  Test Micro Precision / Recall   : "
        f"{metrics.get('micro_precision', 0.0):.4f} / {metrics.get('micro_recall', 0.0):.4f}"
    )
    print(f"  Test Micro-F1                   : {metrics.get('micro_f1', 0.0):.4f}")
    print(
        f"  Test Macro Precision / Recall   : "
        f"{metrics.get('macro_precision', 0.0):.4f} / {metrics.get('macro_recall', 0.0):.4f}"
    )
    print(f"  Test Macro-F1                   : {metrics.get('macro_f1', 0.0):.4f}")
    print(
        f"  Test Weighted Precision/Recall  : "
        f"{metrics.get('weighted_precision', 0.0):.4f} / {metrics.get('weighted_recall', 0.0):.4f}"
    )
    print(f"  Test Weighted-F1                : {metrics.get('weighted_f1', 0.0):.4f}")
    acc_str = f"{no_pref['accuracy']:.4f}" if no_pref.get("accuracy") is not None else "N/A"
    print(
        f"  No-Preference Correct Share     : {acc_str} "
        f"({no_pref.get('correct', 0)}/{no_pref.get('total', 0)}; "
        f"predicted no-pref: {no_pref.get('predicted_no_preference_total', 0)})"
    )
    print("=" * 78)

    per_class = metrics.get("per_class", {})
    if per_class:
        print(
            f"\n  {'Category':<18} | {'Precision':<10} | {'Recall':<10} | {'F1-Score':<10} | {'Support':<8}"
        )
        print("-" * 78)
        for cat, cm in per_class.items():
            print(
                f"  {cat:<18} | {cm['precision']:<10.4f} | {cm['recall']:<10.4f} | "
                f"{cm['f1']:<10.4f} | {cm['support']:<8}"
            )
        print("-" * 78)

    print("\n  Results by Conversation Conflict Type:")
    if by_ct:
        print(
            f"  {'Conflict Type':<22} | {'Msgs':>5} | {'SubsetAcc':>9} | {'Micro-F1':>8} | "
            f"{'Macro-F1':>8} | {'NoPrefAcc':>9}"
        )
        print("-" * 78)
        for ct_name, cm in by_ct.items():
            np_acc = cm.get("no_preference", {}).get("accuracy")
            np_str = f"{np_acc:.4f}" if np_acc is not None else "N/A"
            print(
                f"  {ct_name:<22} | {cm['support_messages']:>5} | {cm['subset_accuracy']:>9.4f} | "
                f"{cm['micro_f1']:>8.4f} | {cm['macro_f1']:>8.4f} | {np_str:>9}"
            )
        print("-" * 78)
    else:
        print(f"  {results.get('conflict_type_status', 'Not available.')}")
    print()


def main() -> None:
    args = parse_args()
    print(f"[*] Starting preference TF-IDF baseline with config: {args.config}")
    results = run_preference_baseline(config_path=args.config)
    print_summary_table(results)
    print("[SUCCESS] Preference category TF-IDF baseline run complete.")


if __name__ == "__main__":
    main()
