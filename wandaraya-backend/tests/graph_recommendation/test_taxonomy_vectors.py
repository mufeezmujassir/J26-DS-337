import unittest

from app.graph_recommendation.graph import Node
from scripts.build_graph_taxonomy_vectors import taxonomy_document, validate_vector


class TaxonomyVectorTests(unittest.TestCase):
    def test_document_is_deterministic_and_includes_verified_context(self):
        node = Node("district:1", "district", "1", "Kandy", "Hill district",
                    {"province": "Central"})
        self.assertEqual(
            taxonomy_document(node),
            "Tourism district: Kandy\nDescription: Hill district\nProvince: Central\nCountry: Sri Lanka",
        )

    def test_vector_validation(self):
        self.assertEqual(validate_vector([1.0, 0.0], dimension=2), [1.0, 0.0])
        for vector in ([1.0], [0.0, 0.0], [float("nan"), 0.0], [2.0, 0.0]):
            with self.subTest(vector=vector), self.assertRaises(ValueError):
                validate_vector(vector, dimension=2)


if __name__ == "__main__":
    unittest.main()
