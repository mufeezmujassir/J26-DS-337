import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from app.graph_recommendation.graph import GraphSnapshot, Node
from scripts.export_graph_semantic_vectors import collect_verified_vectors, export_vectors


class FakeQdrantClient:
    def __init__(self, points, *, dimension=2):
        self.points = points
        self.dimension = dimension

    def get_collection(self, *, collection_name):
        return SimpleNamespace(
            config=SimpleNamespace(params=SimpleNamespace(vectors=SimpleNamespace(size=self.dimension)))
        )

    def scroll(self, **kwargs):
        return self.points, None


def point(identifier, vector, *, payload_id=None, model="test-model"):
    return SimpleNamespace(
        id=identifier,
        vector=vector,
        payload={"attraction_id": identifier if payload_id is None else payload_id,
                 "embedding_model": model},
    )


class VectorExportTests(unittest.TestCase):
    def setUp(self):
        self.graph = GraphSnapshot(
            [Node("attraction:1", "attraction", "1", "One"),
             Node("attraction:2", "attraction", "2", "Two"),
             Node("category:7", "category", "7", "Culture")],
            [],
        )
        self.valid_points = [point(1, [1.0, 0.0]), point(2, [0.0, 1.0])]

    def test_exports_stable_ids_and_integrity_manifest(self):
        client = FakeQdrantClient(self.valid_points)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "vectors-v1"
            manifest = export_vectors(
                client,
                self.graph,
                collection="staging",
                output=output,
                qdrant_url="http://qdrant:6333",
                expected_model="test-model",
                expected_dimension=2,
            )
            vector_bytes = (output / "semantic_vectors.json").read_bytes()
            vectors = json.loads(vector_bytes)
            stored_manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))

            self.assertEqual(list(vectors), ["attraction:1", "attraction:2"])
            self.assertEqual(manifest, stored_manifest)
            self.assertEqual(manifest["point_count"], 2)
            self.assertEqual(manifest["semantic_vectors_sha256"], hashlib.sha256(vector_bytes).hexdigest())
            self.assertEqual(manifest["missing_attraction_ids"], [])
            self.assertEqual(manifest["rejected_points"], [])
            self.assertFalse(manifest["qdrant_writes_executed"])

    def test_rejects_incomplete_or_unexpected_coverage(self):
        cases = [
            [self.valid_points[0]],
            [*self.valid_points, point(3, [1.0, 0.0])],
        ]
        for points in cases:
            with self.subTest(points=[item.id for item in points]), self.assertRaises(ValueError):
                collect_verified_vectors(
                    FakeQdrantClient(points), self.graph, collection="staging",
                    expected_model="test-model", expected_dimension=2,
                )

    def test_rejects_identity_model_dimension_finite_and_norm_errors(self):
        bad_points = [
            point(1, [1.0, 0.0], payload_id=2),
            point(1, [1.0, 0.0], model="other-model"),
            point(1, [1.0]),
            point(1, [float("nan"), 0.0]),
            point(1, [2.0, 0.0]),
        ]
        for bad in bad_points:
            with self.subTest(point=bad), self.assertRaises(ValueError):
                collect_verified_vectors(
                    FakeQdrantClient([bad, self.valid_points[1]]), self.graph,
                    collection="staging", expected_model="test-model", expected_dimension=2,
                )

    def test_refuses_nonempty_output_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "vectors-v1"
            output.mkdir()
            (output / "existing.txt").write_text("keep", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                export_vectors(
                    FakeQdrantClient(self.valid_points), self.graph, collection="staging",
                    output=output, qdrant_url="http://qdrant:6333",
                    expected_model="test-model", expected_dimension=2,
                )


if __name__ == "__main__":
    unittest.main()
