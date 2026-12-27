import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from app.graph_recommendation.graph import Edge, GraphSnapshot, Node
from scripts.query_tourism_node2vec import query


class Node2VecQueryTests(unittest.TestCase):
    def setUp(self):
        self.graph = GraphSnapshot(
            [Node("activity:1", "activity", "1", "Isolated"),
             Node("activity:2", "activity", "2", "Connected"),
             Node("attraction:1", "attraction", "1", "Place")],
            [Edge("attraction:1", "activity:2", "HAS_ACTIVITY", "test")],
        )

    def artifacts(self, directory: Path):
        (directory / "node_index_mapping.json").write_text(json.dumps(self.graph.index), encoding="utf-8")
        (directory / "training_metrics.json").write_text(
            json.dumps({"graph_sha256": self.graph.manifest()["sha256"]}), encoding="utf-8"
        )
        matrix = np.zeros((3, 2), dtype=np.float32)
        matrix[self.graph.index["activity:2"]] = [1.0, 0.0]
        matrix[self.graph.index["attraction:1"]] = [1.0, 0.0]
        np.save(directory / "node2vec_embeddings.npy", matrix)

    def test_default_rejects_isolated_interest(self):
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.artifacts(directory)
            with self.assertRaisesRegex(ValueError, "no trained graph embedding"):
                query(self.graph, directory, ["Isolated"], 10)

    def test_packet_mode_records_unavailable_interest_without_fabricating_results(self):
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.artifacts(directory)
            result = query(self.graph, directory, ["Isolated"], 10, allow_untrained=True)
            self.assertEqual(result["results"], [])
            self.assertEqual(result["unavailable_interests"], [{"id": "activity:1", "name": "Isolated"}])

    def test_packet_mode_uses_only_available_part_of_mixed_interest(self):
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.artifacts(directory)
            result = query(
                self.graph, directory, ["Isolated", "Connected"], 10, allow_untrained=True
            )
            self.assertEqual(result["results"][0]["attraction_id"], 1)
            self.assertEqual(result["interests"], [{"id": "activity:2", "name": "Connected"}])
            self.assertEqual(result["unavailable_interests"], [{"id": "activity:1", "name": "Isolated"}])


if __name__ == "__main__":
    unittest.main()
