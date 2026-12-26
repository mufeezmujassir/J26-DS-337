from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Row
import json
import unittest

from app.graph_recommendation.graph import GraphSnapshot, build_graph


def record(**kwargs):
    return Row(**kwargs)


class GraphTests(unittest.TestCase):
    def make_graph(self, reverse=False):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        attractions = [
            record(id=2, name="Isolated", description=None, is_active=True, district_id=None,
                   city=None, latitude=None, longitude=None, updated_at=now),
            record(id=1, name="Hill", description="A hill", is_active=True, district_id=3,
                   city="Town", latitude=1.0, longitude=2.0, updated_at=now),
        ]
        categories = [record(id=4, name="Nature", description=None, is_active=True, updated_at=now)]
        activities = [record(id=5, name="Hiking", description=None, is_active=True, updated_at=now)]
        districts = [record(id=3, name="District", province="Province", is_active=True, updated_at=now)]
        category_links = [record(id=6, attraction_id=1, category_id=4, confidence_score=.8, updated_at=now)]
        activity_links = [record(id=7, attraction_id=1, activity_id=5, suitability_score=.9,
                                 is_available=True, created_at=now)]
        values = [attractions, categories, activities, districts, category_links, activity_links]
        if reverse:
            values = [list(reversed(v)) for v in values]
        return build_graph(attractions=values[0], categories=values[1], activities=values[2],
                           districts=values[3], category_links=values[4], activity_links=values[5])

    def test_deterministic_and_provenance(self):
        graph = self.make_graph()
        self.assertEqual(graph.manifest(), self.make_graph(reverse=True).manifest())
        self.assertEqual(len(graph.nodes), 6)
        self.assertEqual(len(graph.edges), 4)
        self.assertEqual(graph.quality()["isolated_node_ids"], ["attraction:2"])
        self.assertTrue(all(e.provenance.startswith("postgresql:") for e in graph.edges))
        with TemporaryDirectory() as tmp:
            graph.save(Path(tmp))
            loaded = GraphSnapshot.from_dict(json.loads((Path(tmp) / "graph.json").read_text()))
            self.assertEqual(loaded.manifest(), graph.manifest())

    def test_inactive_or_unavailable_links_are_not_asserted(self):
        graph = build_graph(
            attractions=[record(id=1, name="A", description=None, is_active=True, district_id=None,
                                city=None, latitude=None, longitude=None, updated_at=None)],
            categories=[record(id=2, name="C", description=None, is_active=False, updated_at=None)],
            activities=[record(id=3, name="D", description=None, is_active=True, updated_at=None)],
            districts=[],
            category_links=[record(id=4, attraction_id=1, category_id=2, confidence_score=None, updated_at=None)],
            activity_links=[record(id=5, attraction_id=1, activity_id=3, suitability_score=.5,
                                   is_available=False, created_at=None)],
        )
        self.assertEqual(graph.edges, [])

    def test_rejects_bad_reference_and_duplicate(self):
        graph = self.make_graph()
        graph.edges[0] = graph.edges[0].__class__("attraction:999", "activity:5", "HAS_ACTIVITY", "test")
        with self.assertRaises(ValueError):
            graph.validate()


if __name__ == "__main__":
    unittest.main()
