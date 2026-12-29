import unittest

from app.graph_recommendation.features import build_features
from app.graph_recommendation.graph import Edge, GraphSnapshot, Node


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.graph = GraphSnapshot(
            [Node("activity:2", "activity", "2", "Walk"),
             Node("attraction:1", "attraction", "1", "Place")],
            [Edge("attraction:1", "activity:2", "HAS_ACTIVITY", "postgresql:test")],
        )

    def test_shapes_order_and_missingness(self):
        features = build_features(self.graph, {"attraction:1": [3, 4]}, dimension=2)
        self.assertEqual(features.node_ids, ["activity:2", "attraction:1"])
        self.assertEqual(features.semantic[1], [.6, .8])
        self.assertEqual(features.missing_semantic_ids, ["activity:2"])
        self.assertEqual(features.destination_mask, [False, True])
        self.assertEqual(features.edge_index, [(0, 1), (1, 0)])
        self.assertEqual(features.edge_type, [1, 1])
        self.assertEqual(len(features.structured[0]), 7)

    def test_rejects_invalid_vectors(self):
        for vectors in ({"other:3": [1, 2]}, {"attraction:1": [float("nan"), 1]},
                        {"attraction:1": [0, 0]}, {"attraction:1": [1]}):
            with self.subTest(vectors=vectors), self.assertRaises(ValueError):
                build_features(self.graph, vectors, dimension=2)


if __name__ == "__main__":
    unittest.main()
