import unittest
import pandas as pd
from src.analytics import grade_for_score, diploma_classification, enrich_results

class TestPolytechnicAnalytics(unittest.TestCase):
    def test_nbte_grade_boundaries(self):
        expected = {75: ("A", 4.0), 74: ("AB", 3.5), 69: ("B", 3.25),
                    64: ("BC", 3.0), 59: ("C", 2.75), 54: ("CD", 2.5),
                    49: ("D", 2.25), 44: ("E", 2.0), 39: ("F", 0.0), 0: ("F", 0.0)}
        for score, result in expected.items():
            self.assertEqual(grade_for_score(score), result)
        self.assertEqual(grade_for_score(74.5), ("AB", 3.5))

    def test_invalid_score(self):
        with self.assertRaises(ValueError):
            grade_for_score(101)

    def test_classification(self):
        self.assertEqual(diploma_classification(3.70), "Distinction")
        self.assertEqual(diploma_classification(3.20), "Upper Credit")
        self.assertEqual(diploma_classification(2.70), "Lower Credit")
        self.assertEqual(diploma_classification(2.20), "Pass")
        self.assertEqual(diploma_classification(1.90), "Fail")

    def test_enrichment(self):
        df = pd.DataFrame([{"total_score": 61, "credit_units": 3}])
        out = enrich_results(df)
        self.assertEqual(out.iloc[0]["grade"], "BC")
        self.assertEqual(out.iloc[0]["grade_point"], 3.0)
        self.assertEqual(out.iloc[0]["quality_points"], 9.0)

if __name__ == "__main__":
    unittest.main()
