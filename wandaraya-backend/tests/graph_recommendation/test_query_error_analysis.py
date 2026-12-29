import unittest

from scripts.analyze_graph_query_errors import (
    classify_delta, paired_bootstrap_intervals, ranking_disagreement,
)


class QueryErrorAnalysisTests(unittest.TestCase):
    def test_ranking_disagreement(self):
        baseline = [{"attraction_id": value} for value in ("a", "b", "c", "d", "e")]
        target = [{"attraction_id": value} for value in ("a", "c", "b", "e", "d")]
        result = ranking_disagreement(baseline, target, k=3)
        self.assertEqual(result["top_k_overlap_count"], 3)
        self.assertEqual(result["kendall_discordant_pairs"], 2)
        self.assertAlmostEqual(result["kendall_disagreement_rate"], 0.2)

    def test_classification_is_conservative(self):
        names = ("pairwise_accuracy", "ndcg_at_5", "precision_at_5", "mrr")
        self.assertEqual(classify_delta({name: 0.0 for name in names}), "tied")
        self.assertEqual(classify_delta({name: 0.1 for name in names}), "improved")
        self.assertEqual(classify_delta({name: -0.1 for name in names}), "regressed")
        self.assertEqual(classify_delta({**{name: 0.0 for name in names}, "mrr": -0.1,
                                         "ndcg_at_5": 0.1}), "mixed")

    def test_paired_bootstrap_is_deterministic(self):
        metrics = ("pairwise_accuracy", "ndcg_at_5", "precision_at_5", "mrr")
        rows = {
            "q1": {metric: 0.1 for metric in metrics},
            "q2": {metric: -0.1 for metric in metrics},
        }
        first = paired_bootstrap_intervals(rows, iterations=100, seed=7)
        second = paired_bootstrap_intervals(rows, iterations=100, seed=7)
        self.assertEqual(first, second)
        self.assertAlmostEqual(first["ndcg_at_5"]["mean_delta"], 0.0)


if __name__ == "__main__":
    unittest.main()
