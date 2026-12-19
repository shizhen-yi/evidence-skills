import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).parents[1] / "skills" / "trace-weekly-report"
sys.path.insert(0, str(ROOT / "scripts"))
from trace_report import trace


def rows(currency=None, previous=False):
    row = {"row_id": "old" if previous else "now", "sales": 100, "returns": 0}
    if currency is not None:
        row["currency"] = currency
    return [row]


class CurrencyReviewTests(unittest.TestCase):
    def base(self):
        return {"source_rows": rows(), "reported": {"sales": 100, "returns": 0, "net_sales": 100}}

    def test_absent_currency_preserves_original_output(self):
        result = trace(self.base())
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["summary"]["net_sales"], 100.0)
        self.assertEqual(result["discrepancies"], [])

    def test_uniform_currency_normalizes_and_matches_report(self):
        data = self.base()
        data["source_rows"][0]["currency"] = "usd"
        data["reported"]["currency"] = "USD"
        result = trace(data)
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["summary"]["net_sales"], 100.0)

    def test_partial_rows_hide_totals_and_name_missing_row(self):
        data = self.base()
        data["source_rows"].append({"row_id": "missing", "sales": 20, "returns": 0})
        data["source_rows"][0]["currency"] = "USD"
        result = trace(data)
        self.assertEqual(result["status"], "review")
        self.assertIsNone(result["summary"])
        self.assertIsNone(result["baseline"])
        self.assertIn("currency_missing", [x["kind"] for x in result["discrepancies"]])
        self.assertIn("missing", next(x for x in result["discrepancies"] if x["kind"] == "currency_missing")["row_ids"])

    def test_invalid_currency_does_not_echo_code_and_hides_growth(self):
        data = self.base()
        data["source_rows"][0]["currency"] = "USDX"
        data["reported"].update(previous_net=50, growth_pct=100)
        result = trace(data)
        self.assertEqual(result["status"], "review")
        self.assertIsNone(result["summary"])
        self.assertIsNone(result["baseline"])
        self.assertIsNone(result["computed_growth_pct"])
        self.assertNotIn("USDX", repr(result))

    def test_mixed_currency_hides_arithmetic(self):
        data = self.base()
        data["source_rows"].append({"row_id": "eur", "currency": "EUR", "sales": 20, "returns": 0})
        data["source_rows"][0]["currency"] = "USD"
        result = trace(data)
        self.assertEqual(result["status"], "review")
        self.assertIsNone(result["summary"])
        self.assertIn("currency_mixed", [x["kind"] for x in result["discrepancies"]])

    def test_cross_period_and_report_conflict_name_both_periods(self):
        data = self.base()
        data["source_rows"][0]["currency"] = "USD"
        data["previous_rows"] = rows("EUR", previous=True)
        data["reported"]["currency"] = "GBP"
        result = trace(data)
        self.assertEqual(result["status"], "review")
        self.assertIsNone(result["summary"])
        self.assertIsNone(result["baseline"])
        kinds = [x["kind"] for x in result["discrepancies"]]
        self.assertIn("currency_cross_period", kinds)
        self.assertIn("currency_mismatch", kinds)
        conflict = next(x for x in result["discrepancies"] if x["kind"] == "currency_cross_period")
        self.assertEqual(conflict["row_ids"], ["now"])
        self.assertEqual(conflict["previous_row_ids"], ["old"])

    def test_only_reported_currency_is_missing_detail(self):
        data = self.base()
        data["reported"]["currency"] = "USD"
        result = trace(data)
        self.assertEqual(result["status"], "review")
        self.assertIsNone(result["summary"])
        self.assertIn("currency_missing", [x["kind"] for x in result["discrepancies"]])

    def test_mixed_prior_period_withholds_all_totals_and_aliases(self):
        data = self.base()
        data["source_rows"] = rows("USD")
        data["previous_rows"] = rows("USD", True)
        data["previous_rows"].append(
            {"row_id": "prior2", "currency": "EUR", "sales": 1, "returns": 0}
        )
        data["reported"].update(previous_net=90, growth_pct=11.11)
        result = trace(data)
        for field in ("baseline", "baseline_source", "computed_growth_pct", "summary"):
            self.assertIsNone(result[field], field)
        self.assertEqual(len(result["discrepancies"]), 1)
        issue = result["discrepancies"][0]
        self.assertEqual(issue["kind"], "currency_mixed")
        self.assertEqual(issue["previous_row_ids"], ["old", "prior2"])
        self.assertFalse(any("uses the unverified" in x for x in result["verification_limits"]))

    def test_invalid_report_label_and_duplicate_rows_are_both_visible(self):
        data = self.base()
        data["source_rows"] = rows("USD") * 2
        data["reported"].update(currency="private-tag", previous_net=100, growth_pct=0)
        result = trace(data)
        kinds = {x["kind"] for x in result["discrepancies"]}
        self.assertTrue({"currency_invalid", "duplicate_row_id"}.issubset(kinds))
        self.assertNotIn("private-tag", repr(result))
        self.assertIsNone(result["baseline_source"])

    def test_one_matching_label_does_not_hide_a_row_conflict(self):
        data = self.base()
        data["source_rows"] = rows("USD")
        data["previous_rows"] = rows("EUR", True)
        data["reported"]["currency"] = "usd"
        result = trace(data)
        kinds = {x["kind"] for x in result["discrepancies"]}
        self.assertEqual(kinds, {"currency_mismatch", "currency_cross_period"})

    def test_currency_code_must_be_ascii_letters(self):
        for value in ("US1", "US", "US D", "美元", "uſd", "USD\n", None, True, [], {}):
            data = self.base()
            data["source_rows"][0]["currency"] = value
            result = trace(data)
            self.assertEqual(result["status"], "review", value)
            self.assertIn("currency_invalid", [x["kind"] for x in result["discrepancies"]])


if __name__ == "__main__":
    unittest.main()
