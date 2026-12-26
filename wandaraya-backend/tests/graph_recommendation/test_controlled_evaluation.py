from argparse import Namespace
from pathlib import Path
import unittest

from app.graph_recommendation.labels import PreferencePair
from scripts.evaluate_graph_recommenders import (
    Judgment,
    bootstrap_query_confidence_intervals,
    equal_weight_fusion,
    evaluate,
    rank_metrics,
)


class ControlledEvaluationTests(unittest.TestCase):
    def test_ranking_and_pairwise_metrics(self):
        judgments = [
            Judgment("q1", "attraction:1", 3, "validation"),
            Judgment("q1", "attraction:2", 2, "validation"),
            Judgment("q1", "attraction:3", 0, "validation"),
            Judgment("q1", "attraction:4", None, "validation"),
            Judgment("q1", "attraction:5", 1, "validation"),
            Judgment("q1", "attraction:6", 0, "validation"),
        ]
        pairs = [PreferencePair("q1", ("activity:1",), "attraction:1", "attraction:3",
                                "human_annotation", "validation")]
        scores = {f"attraction:{i}": float(7 - i) for i in range(1, 7)}
        metrics, ranking = rank_metrics(scores, judgments, pairs)

        self.assertEqual(metrics["pairwise_accuracy"], 1.0)
        self.assertEqual(metrics["precision_at_5"], 0.4)
        self.assertEqual(metrics["mrr"], 1.0)
        self.assertEqual(metrics["missing_judgment_count"], 1)
        self.assertEqual([row["attraction_id"] for row in ranking],
                         ["attraction:1", "attraction:2", "attraction:3", "attraction:5", "attraction:6"])

    def test_pairwise_tie_receives_half_credit(self):
        judgments = [Judgment("q1", "attraction:1", 3, "validation"),
                     Judgment("q1", "attraction:2", 0, "validation")]
        pair = PreferencePair("q1", ("activity:1",), "attraction:1", "attraction:2",
                              "human_annotation", "validation")
        metrics, _ = rank_metrics({"attraction:1": 1.0, "attraction:2": 1.0}, judgments, [pair])
        self.assertEqual(metrics["pairwise_accuracy"], 0.5)

    def test_equal_weight_fusion_normalizes_both_inputs(self):
        fused = equal_weight_fusion({"a": -1.0, "b": 1.0}, {"a": 10.0, "b": 0.0})
        self.assertEqual(fused, {"a": 0.5, "b": 0.5})

    def test_query_bootstrap_is_deterministic(self):
        values = {
            "q1": {name: 0.0 for name in ("pairwise_accuracy", "ndcg_at_5", "precision_at_5", "mrr")},
            "q2": {name: 1.0 for name in ("pairwise_accuracy", "ndcg_at_5", "precision_at_5", "mrr")},
        }
        first = bootstrap_query_confidence_intervals(values, iterations=100, seed=7)
        second = bootstrap_query_confidence_intervals(values, iterations=100, seed=7)
        self.assertEqual(first, second)
        self.assertLessEqual(first["ndcg_at_5"]["lower_95"], first["ndcg_at_5"]["upper_95"])

    def test_test_split_is_sealed_by_default(self):
        with self.assertRaisesRegex(ValueError, "Test split is sealed"):
            evaluate(Namespace(split="test", allow_test_evaluation=False, output=Path("unused")))


if __name__ == "__main__":
    unittest.main()
