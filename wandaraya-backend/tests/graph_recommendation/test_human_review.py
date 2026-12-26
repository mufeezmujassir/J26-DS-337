import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.graph_recommendation.graph import Edge, GraphSnapshot, Node
from app.graph_recommendation.human_review import (
    REVIEW_COLUMNS, assign_grouped_splits, assign_splits, disagreements, finalize, parse_queries,
    review_context, validate_reviews, write_csv,
)
from scripts.pending_graph_review import PENDING_COLUMNS, export_pending, import_pending


class HumanReviewTests(unittest.TestCase):
    def setUp(self):
        self.graph = GraphSnapshot(
            [Node("activity:1", "activity", "1", "Hiking"),
             Node("attraction:1", "attraction", "1", "Hill"),
             Node("attraction:2", "attraction", "2", "Museum")],
            [Edge("attraction:1", "activity:1", "HAS_ACTIVITY", "test")],
        )
        self.queries = parse_queries([
            {"query_id": f"q{i}", "query": f"Looking for hiking site {i}",
             "preference_node_ids": "activity:1"}
            for i in range(3)
        ], self.graph)
        self.pool = {"queries": self.queries, "splits": assign_splits(self.queries, 42),
                     "rows": [review_context(self.graph, query, attraction_id)
                              for query in self.queries for attraction_id in (1, 2)]}

    def reviewer_files(self, folder: Path, *, missing=False, changed=False, disagreement=False):
        paths = {}
        for reviewer in ("R1", "R2"):
            rows = []
            for source in self.pool["rows"]:
                row = {"reviewer_id": reviewer, **source,
                       "relevance_0_to_3": "3" if source["attraction_id"] == "1" else "0",
                       "cannot_judge": "no", "reason": "Independent test review"}
                if disagreement and reviewer == "R2" and source["query_id"] == "q0" and source["attraction_id"] == "1":
                    row["relevance_0_to_3"] = "2"
                rows.append(row)
            if missing and reviewer == "R2":
                rows[0]["relevance_0_to_3"] = ""
            if changed and reviewer == "R2":
                rows[0]["attraction_name"] = "Changed"
            path = folder / f"reviewer_{reviewer}.csv"
            write_csv(path, REVIEW_COLUMNS, rows)
            paths[reviewer] = path
        return paths

    def test_query_split_and_pair_export(self):
        self.assertEqual(set(self.pool["splits"].values()), {"train", "validation", "test"})
        with TemporaryDirectory() as tmp:
            validated = validate_reviews(self.pool, self.reviewer_files(Path(tmp), disagreement=True))
            pending = disagreements(validated)
            self.assertEqual(len(pending), 1)
            attestation = {"R1": "person-one", "R2": "person-two", "adjudicator_id": "person-three",
                           "human_review_confirmed": True, "synthetic_labels_used": False}
            with self.assertRaisesRegex(ValueError, "lack adjudication"):
                finalize(self.graph, self.pool, validated, [], attestation)
            with self.assertRaisesRegex(ValueError, "blank adjudicator_id"):
                finalize(self.graph, self.pool, validated, pending, attestation)
            pending[0].update(final_relevance_0_to_3="3", final_cannot_judge="no",
                              adjudicator_id="person-three", reason="Reviewed both source notes")
            judgments, pairs = finalize(self.graph, self.pool, validated, pending, attestation)
            self.assertEqual(len(judgments), 6)
            self.assertEqual(len(pairs), 3)
            self.assertEqual({row["split"] for row in pairs}, {"train", "validation", "test"})
            self.assertTrue(all(row["label_source"] == "human_annotation" for row in pairs))

    def test_grouped_split_is_deterministic_and_prevents_family_leakage(self):
        queries = [{"query_id": f"q{i}"} for i in range(12)]
        families = {f"q{i}": f"family-{i // 2}" for i in range(12)}
        first = assign_grouped_splits(queries, families, 42)
        second = assign_grouped_splits(queries, families, 42)
        self.assertEqual(first, second)
        self.assertEqual(set(first.values()), {"train", "validation", "test"})
        for family in set(families.values()):
            self.assertEqual(
                len({first[query_id] for query_id, value in families.items() if value == family}), 1
            )
        with self.assertRaisesRegex(ValueError, "exactly cover"):
            assign_grouped_splits(queries, {"q0": "family-0"}, 42)

    def test_incomplete_and_changed_review_rejected(self):
        for changes in ({"missing": True}, {"changed": True}):
            with TemporaryDirectory() as tmp, self.assertRaises(ValueError):
                validate_reviews(self.pool, self.reviewer_files(Path(tmp), **changes))

    def test_attestation_required(self):
        with TemporaryDirectory() as tmp:
            validated = validate_reviews(self.pool, self.reviewer_files(Path(tmp)))
            with self.assertRaisesRegex(ValueError, "attestation"):
                finalize(self.graph, self.pool, validated, [], {"human_review_confirmed": False})

    def test_pending_forms_import_only_human_fields(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            original = {}
            for reviewer in ("R1", "R2"):
                rows = [{"reviewer_id": reviewer, **source,
                         "relevance_0_to_3": "3" if i == 0 else "",
                         "cannot_judge": "no" if i == 0 else "",
                         "reason": "Original human test note" if i == 0 else ""}
                        for i, source in enumerate(self.pool["rows"][:2])]
                original[reviewer] = rows
                write_csv(folder / f"reviewer_{reviewer}.csv", REVIEW_COLUMNS, rows)
            result = export_pending(folder)
            self.assertEqual(result["R1"]["pending_rows"], 1)
            with self.assertRaises(ValueError):
                import_pending(folder)
            for reviewer in ("R1", "R2"):
                path = folder / f"pending_{reviewer}.csv"
                with path.open(encoding="utf-8", newline="") as handle:
                    rows = list(csv.DictReader(handle))
                rows[0].update(relevance_0_to_3="0", cannot_judge="no", reason="New human test note")
                with path.open("w", encoding="utf-8", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=PENDING_COLUMNS)
                    writer.writeheader()
                    writer.writerows(rows)
            result = import_pending(folder)
            self.assertEqual(result["R2"]["imported_rows"], 1)
            for reviewer in ("R1", "R2"):
                with (folder / f"reviewer_{reviewer}.csv").open(encoding="utf-8", newline="") as handle:
                    rows = list(csv.DictReader(handle))
                self.assertEqual(rows[0]["relevance_0_to_3"], "3")
                self.assertEqual(rows[1]["relevance_0_to_3"], "0")
                self.assertEqual(rows[1]["query"], original[reviewer][1]["query"])

    def test_explicit_no_positive_policy_retains_judgments_but_skips_pairs(self):
        graph = GraphSnapshot(
            [Node("activity:1", "activity", "1", "Walk"),
             Node("attraction:1", "attraction", "1", "Positive"),
             Node("attraction:2", "attraction", "2", "Negative")],
            [Edge("attraction:1", "activity:1", "HAS_ACTIVITY", "test")],
        )
        queries = [{"query_id": f"q{i}", "query": f"Query {i}",
                    "preference_node_ids": ["activity:1"]} for i in range(6)]
        splits = {"q0": "train", "q1": "train", "q2": "validation",
                  "q3": "validation", "q4": "test", "q5": "test"}
        pool = {"queries": queries, "splits": splits,
                "rows": [review_context(graph, query, attraction_id)
                         for query in queries for attraction_id in (1, 2)]}
        validated = {"R1": {}, "R2": {}}
        for query in queries:
            for attraction_id in ("1", "2"):
                grade = 0 if query["query_id"] == "q0" else (3 if attraction_id == "1" else 0)
                key = query["query_id"], attraction_id
                validated["R1"][key] = {"grade": grade, "reason": "Human decision"}
                validated["R2"][key] = {"grade": grade, "reason": "Human decision"}
        attestation = {"R1": "one", "R2": "two", "adjudicator_id": "three",
                       "human_review_confirmed": True, "synthetic_labels_used": False}
        with self.assertRaisesRegex(ValueError, "lacking a judged positive"):
            finalize(graph, pool, validated, [], attestation)
        judgments, pairs = finalize(
            graph, pool, validated, [], attestation,
            excluded_no_positive_query_ids=frozenset({"q0"}),
        )
        self.assertEqual(len(judgments), 12)
        self.assertEqual(len(pairs), 5)
        self.assertNotIn("q0", {row["query_id"] for row in pairs})
        with self.assertRaisesRegex(ValueError, "may exclude only"):
            finalize(graph, pool, validated, [], attestation,
                     excluded_no_positive_query_ids=frozenset({"q1"}))


if __name__ == "__main__":
    unittest.main()
