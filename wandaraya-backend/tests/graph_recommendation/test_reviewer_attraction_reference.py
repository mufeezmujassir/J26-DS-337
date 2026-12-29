import json
import unittest
from scripts.export_reviewer_attraction_reference import COLUMNS, public_row


class ReviewerAttractionReferenceTests(unittest.TestCase):
    def test_public_row_has_exact_safe_schema(self):
        row={"attraction_id":1,"name":"Hill","slug":"hill","description":"A hill",
             "district":"Kandy","province":"Central","city":None,"address":None,
             "latitude":7.2,"longitude":80.6,"categories":["Scenic"],"activities":["Hiking"],
             "activity_details":[{"activity":"Hiking"}],"price_level":None,"phone_number":None,
             "website_url":"https://example.test","opening_hours":{"monday":"08:00-17:00"},
             "vibe_tags":None,"experience_tags":["view"],"best_visit_months":["January"],
             "poya_sensitivity":None,"enriched_descriptions":[],"public_images":[]}
        result=public_row(row)
        self.assertEqual(tuple(result),COLUMNS)
        self.assertEqual(result["categories"],"Scenic")
        self.assertEqual(json.loads(result["opening_hours_json"])["monday"],"08:00-17:00")
        self.assertNotIn("rating",result); self.assertNotIn("review_count",result)


if __name__=="__main__": unittest.main()
