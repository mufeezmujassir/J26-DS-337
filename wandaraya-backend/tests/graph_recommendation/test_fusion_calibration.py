import unittest

from scripts.calibrate_graph_fusion import (
    fuse_scores, graph_probability, select_alpha, semantic_probability,
)


class FusionCalibrationTests(unittest.TestCase):
    def test_probabilities_and_fusion_are_bounded(self):
        self.assertEqual(semantic_probability(-2), 0.0)
        self.assertEqual(semantic_probability(2), 1.0)
        self.assertAlmostEqual(graph_probability(0.0, coefficient=1.0, intercept=0.0), 0.5)
        fused = fuse_scores({"a": 1.0, "b": 0.0}, {"a": 0.0, "b": 1.0}, alpha=0.75)
        self.assertEqual(fused, {"a": 0.75, "b": 0.25})

    def test_selection_enforces_pairwise_guard_and_prefers_semantic_on_tie(self):
        grid = [
            {"alpha": 0.5, "aggregate": {"ndcg_at_5": 0.9, "pairwise_accuracy": 0.7, "mrr": 0.9}},
            {"alpha": 0.9, "aggregate": {"ndcg_at_5": 0.8, "pairwise_accuracy": 0.86, "mrr": 0.8}},
            {"alpha": 1.0, "aggregate": {"ndcg_at_5": 0.8, "pairwise_accuracy": 0.86, "mrr": 0.8}},
        ]
        selected = select_alpha(grid, semantic_pairwise_accuracy=0.86, max_pairwise_drop=0.0)
        self.assertEqual(selected["alpha"], 1.0)


if __name__ == "__main__":
    unittest.main()
