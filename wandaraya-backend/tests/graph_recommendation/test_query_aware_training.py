import unittest

from app.graph_recommendation.labels import PreferencePair
from app.graph_recommendation.query_aware_training import validate_query_vectors


def pair(query_id="q1"):
    return PreferencePair(
        query_id, ("activity:1",), "attraction:1", "attraction:2",
        "human_annotation", "train",
    )


class QueryAwareTrainingTests(unittest.TestCase):
    def test_query_vectors_require_exact_coverage(self):
        with self.assertRaisesRegex(ValueError, "coverage mismatch"):
            validate_query_vectors([pair()], {}, dimension=2)
        with self.assertRaisesRegex(ValueError, "coverage mismatch"):
            validate_query_vectors([pair()], {"q1": [1.0, 0.0], "q2": [1.0, 0.0]}, dimension=2)

    def test_query_vectors_require_finite_normalized_values(self):
        with self.assertRaisesRegex(ValueError, "not normalized"):
            validate_query_vectors([pair()], {"q1": [2.0, 0.0]}, dimension=2)
        with self.assertRaisesRegex(ValueError, "Invalid query vector"):
            validate_query_vectors([pair()], {"q1": [float("nan"), 0.0]}, dimension=2)
        self.assertEqual(
            validate_query_vectors([pair()], {"q1": [1.0, 0.0]}, dimension=2),
            {"q1": [1.0, 0.0]},
        )

    def test_semantic_skip_prefers_matching_destination_before_training(self):
        import torch
        from app.graph_recommendation.models import make_query_aware_ranker

        torch.manual_seed(7)
        ranker = make_query_aware_ranker(graph_dimension=4, query_dimension=3, semantic_skip=True)
        preference = torch.ones((2, 4))
        query = torch.tensor([[1.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
        destination = torch.ones((2, 4))
        semantic = torch.tensor([[1.0, 0.0, 0.0], [-1.0, 0.0, 0.0]])
        scores = ranker(preference, query, destination, semantic)
        self.assertGreater(scores[0].item(), scores[1].item())


if __name__ == "__main__":
    unittest.main()
