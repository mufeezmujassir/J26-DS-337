import unittest
from app.graph_recommendation.graph import Edge, GraphSnapshot, Node
from scripts.prepare_grounded_graph_queries import analyze


class GroundedGraphQueryTests(unittest.TestCase):
    def test_filters_and_groups_district_variants(self):
        graph = GraphSnapshot(
            [Node("activity:1", "activity", "1", "Hiking"),
             Node("attraction:1", "attraction", "1", "Hill"),
             Node("district:1", "district", "1", "Kandy"),
             Node("district:2", "district", "2", "Galle")],
            [Edge("attraction:1", "activity:1", "HAS_ACTIVITY", "test"),
             Edge("attraction:1", "district:1", "LOCATED_IN", "test")],
        )
        rows = [
            {"query_id": "q1", "query": "I want hiking", "preference_node_ids": "activity:1"},
            {"query_id": "q2", "query": "I want hiking in Kandy District", "preference_node_ids": "activity:1"},
            {"query_id": "q3", "query": "I want hiking in Galle District", "preference_node_ids": "activity:1"},
        ]
        grounded, abstention, groups, counts = analyze(graph, rows)
        self.assertEqual([row["query_id"] for row in grounded], ["q1", "q2"])
        self.assertEqual([row["query_id"] for row in abstention], ["q3"])
        self.assertEqual(counts, {"q1": 1, "q2": 1, "q3": 0})
        self.assertEqual(groups[0]["query_family_id"], groups[1]["query_family_id"])


if __name__ == "__main__": unittest.main()
