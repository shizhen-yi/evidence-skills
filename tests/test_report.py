import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).parents[1] / "skills" / "trace-weekly-report"
sys.path.insert(0, str(ROOT / "scripts"))
from trace_report import trace


class TraceWeeklyReportTests(unittest.TestCase):
    def test_matching_totals_and_explicit_growth(self):
        data = {
            "source_rows": [
                {"row_id": "A-1", "sales": 100, "returns": 10},
                {"row_id": "B-1", "sales": 50, "returns": 0},
            ],
            "reported": {
                "sales": 150,
                "returns": 10,
                "net_sales": 140,
                "previous_net": 100,
                "growth_pct": 40,
            },
        }
        result = trace(data)
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["summary"]["net_sales"], 140.0)

    def test_missing_value_is_review_and_row_is_named(self):
        data = {
            "source_rows": [{"row_id": "North-2", "sales": None, "returns": 2}],
            "reported": {"sales": 0, "returns": 2, "net_sales": -2},
        }
        result = trace(data)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["missing"], [{"row_id": "North-2", "field": "sales"}])

    def test_mismatch_returns_source_rows(self):
        data = {
            "source_rows": [
                {"row_id": "S-1", "sales": 20, "returns": 1},
                {"row_id": "S-2", "sales": 30, "returns": 2},
            ],
            "reported": {"sales": 51, "returns": 3, "net_sales": 48},
        }
        result = trace(data)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["discrepancies"][0]["row_ids"], ["S-1", "S-2"])

    def test_growth_needs_denominator(self):
        data = {
            "source_rows": [{"row_id": "A", "sales": 1, "returns": 0}],
            "reported": {"sales": 1, "returns": 0, "net_sales": 1, "growth_pct": 10},
        }
        result = trace(data)
        self.assertEqual(result["discrepancies"][0]["kind"], "missing_denominator")

    def test_previous_rows_override_unverified_report_base(self):
        data = {
            "source_rows": [{"row_id": "now", "sales": 281, "returns": 0}],
            "previous_rows": [
                {"row_id": "old-a", "sales": 140, "returns": 10},
                {"row_id": "old-b", "sales": 130, "returns": 10},
            ],
            "reported": {
                "sales": 281,
                "returns": 0,
                "net_sales": 281,
                "previous_net": 200,
                "growth_pct": 40.5,
            },
        }
        result = trace(data)
        self.assertEqual(result["computed_growth_pct"], 12.4)
        self.assertEqual(result["discrepancies"][0]["kind"], "previous_source_mismatch")
        self.assertEqual(result["discrepancies"][0]["row_ids"], ["old-a", "old-b"])

    def test_zero_base_is_review_even_without_growth_claim(self):
        data = {
            "source_rows": [{"row_id": "A", "sales": 1, "returns": 0}],
            "reported": {"sales": 1, "returns": 0, "net_sales": 1, "previous_net": 0},
        }
        result = trace(data)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["discrepancies"][0]["kind"], "zero_denominator")

    def test_duplicate_ids_and_alias_conflict_are_reviewed(self):
        data = {
            "source_rows": [
                {"row_id": "A", "sales": 2, "returns": 0},
                {"row_id": "A", "sales": 2, "returns": 0},
            ],
            "reported": {
                "sales": 4,
                "total_sales": 5,
                "returns": 0,
                "total_returns": 0,
                "net_sales": 4,
            },
        }
        result = trace(data)
        kinds = {item["kind"] for item in result["discrepancies"]}
        self.assertIn("duplicate_row_id", kinds)
        self.assertIn("conflicting_aliases", kinds)


if __name__ == "__main__":
    unittest.main()
