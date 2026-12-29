import unittest

from app.graph_recommendation.graph import Edge, GraphSnapshot, Node
from app.graph_recommendation.labels import PreferencePair, validate_pairs


class LabelTests(unittest.TestCase):
    def setUp(self):
        self.graph = GraphSnapshot(
            [Node("activity:1", "activity", "1", "Walk"),
             Node("attraction:1", "attraction", "1", "A"),
             Node("attraction:2", "attraction", "2", "B")],
            [Edge("attraction:1", "activity:1", "HAS_ACTIVITY", "postgresql:test")],
        )

    def pair(self, query, split, **changes):
        fields = dict(query_id=query, split=split, preference_node_ids=("activity:1",),
                      positive_destination_id="attraction:1", negative_destination_id="attraction:2",
                      label_source="human_annotation")
        fields.update(changes)
        return PreferencePair(**fields)

    def test_valid_and_rejects_leakage(self):
        rows = [self.pair("q1", "train"), self.pair("q2", "validation"), self.pair("q3", "test")]
        self.assertEqual(len(validate_pairs(self.graph, rows)), 3)
        with self.assertRaisesRegex(ValueError, "leakage"):
            validate_pairs(self.graph, rows + [self.pair("q1", "test")])

    def test_rejects_synthetic_and_unknown(self):
        rows = [self.pair("q1", "train"), self.pair("q2", "validation"), self.pair("q3", "test")]
        for bad in (self.pair("q4", "train", label_source="synthetic"),
                    self.pair("q4", "train", positive_destination_id="attraction:999")):
            with self.assertRaises(ValueError):
                validate_pairs(self.graph, rows + [bad])


if __name__ == "__main__":
    unittest.main()
