import json
import subprocess
import sys
import unittest
from pathlib import Path

WEEK = Path(__file__).resolve().parents[1] / "skills" / "trace-weekly-report"
sys.path.insert(0, str(WEEK / "scripts"))
from trace_report import trace


class AmountTests(unittest.TestCase):
    def setUp(self):
        self.doc = {
            "source_rows": [{"row_id": "L_1", "sales": 25, "returns": 13}],
            "previous_rows": [{"row_id": "W_1", "sales": 30, "returns": 14}],
            "reported": {"total_sales": 25, "total_returns": 13, "net_sales": 12,
                         "growth_pct": -25, "previous_net": 16},
        }

    def test_unreadable_amount_does_not_produce_a_cli_summary(self):
        result = subprocess.run(
            [sys.executable, "-I", "scripts/trace_report.py", "examples/damaged-amount.json"],
            cwd=WEEK, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("source_rows[1].sales", result.stderr)
        self.assertIn("underscore", result.stderr)
        self.assertNotIn("1__2", result.stderr)

    def test_bad_source_amounts_point_to_the_exact_row(self):
        for period in ("previous_rows", "source_rows"):
            for field in ("sales", "returns"):
                for damaged in ("_12", "12_", "1_2", "12._0", "1.2e_1", "1__2"):
                    with self.subTest(period=period, field=field, value=damaged):
                        row = self.doc[period][0]
                        original = row[field]
                        row[field] = damaged
                        with self.assertRaises(ValueError) as error:
                            trace(self.doc)
                        self.assertIn(f"{period}[0].{field}", str(error.exception))
                        row[field] = original

    def test_bad_draft_claims_include_aliases_and_denominator(self):
        for field, damaged in (
            ("total_sales", "2_5"), ("total_returns", "1_3"), ("net_sales", "12_"),
            ("sales", "_25"), ("returns", "13_"), ("growth_pct", "-2__5"),
            ("previous_net", "1__6"),
        ):
            with self.subTest(field=field):
                doc = dict(self.doc, reported=dict(self.doc["reported"], **{field: damaged}))
                with self.assertRaises(ValueError) as error:
                    trace(doc)
                self.assertIn(f"reported.{field}", str(error.exception))

    def test_decimal_strings_and_negative_growth_keep_their_meaning(self):
        self.doc["source_rows"][0].update(sales="25.00", returns="13.00")
        self.doc["reported"].update(growth_pct="-25.00", previous_net="16.00")
        report = trace(self.doc)
        self.assertEqual(report["status"], "matched")
        self.assertEqual(report["computed_growth_pct"], -25)

    def test_recheck_only_after_confirming_the_value(self):
        data = json.loads((WEEK / "examples" / "damaged-amount.json").read_text())
        data["source_rows"][1]["sales"] = "12.00"
        self.assertEqual(trace(data)["status"], "matched")
        data["source_rows"][1]["sales"] = "12.10"
        self.assertEqual(trace(data)["status"], "review")

    def test_unrecognized_claim_cannot_pass_as_verified(self):
        del self.doc["reported"]["growth_pct"]
        self.doc["reported"].update(percent_change=60, private_reference="hidden")
        result = trace(self.doc)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["computed_growth_pct"], -25)
        self.assertEqual(result["discrepancies"], [
            {"metric": "reported", "kind": "unrecognized_fields", "count": 2}
        ])
        self.assertIn("growth_pct", result["verification_limits"][0])
        self.assertNotIn("private_reference", json.dumps(result))
        self.assertNotIn("hidden", json.dumps(result))

    def test_report_check_leaves_source_metadata_and_legacy_fields_alone(self):
        self.doc["source_rows"][0]["store"] = "Branch_2"
        claim = self.doc["reported"]
        claim["sales"] = claim.pop("total_sales")
        claim["returns"] = claim.pop("total_returns")
        self.doc["report_date"] = "2026-12-20"
        self.assertEqual(trace(self.doc)["status"], "matched")
