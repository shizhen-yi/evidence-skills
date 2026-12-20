"""Independent boundary regressions for the weekly report and interview helpers."""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "skills" / "trace-weekly-report" / "scripts"))
from trace_report import trace

INTERVIEW = ROOT / "skills" / "interview-evidence" / "scripts" / "review.py"
TRACE_CLI = ROOT / "skills" / "trace-weekly-report" / "scripts" / "trace_report.py"

import importlib.util

spec = importlib.util.spec_from_file_location("interview_review", INTERVIEW)
interview_review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(interview_review)


class TraceReportRegressions(unittest.TestCase):
    def test_decimal_cents_are_added_without_binary_rounding(self):
        result = trace(
            {
                "source_rows": [
                    {"row_id": "A-1", "source_code": "N1", "sales": "0.30", "returns": "0.10"}
                ],
                "previous_rows": [
                    {"row_id": "P-1", "source_code": "N1", "sales": "0.20", "returns": "0.10"}
                ],
                "reported": {
                    "total_sales": "0.30",
                    "total_returns": "0.10",
                    "net_sales": "0.20",
                    "previous_net": "0.10",
                    "growth_pct": "100.00",
                },
            }
        )
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["summary"]["net_sales"], 0.2)
        self.assertEqual(result["computed_growth_pct"], 100.0)

    def test_source_code_duplicates_are_checked_within_each_period(self):
        result = trace(
            {
                "source_rows": [
                    {"row_id": "C-1", "source_code": "same", "sales": 4, "returns": 0},
                    {"row_id": "C-2", "source_code": "same", "sales": 5, "returns": 0},
                ],
                "previous_rows": [
                    {"row_id": "P-1", "source_code": "same", "sales": 3, "returns": 0}
                ],
                "reported": {"sales": 9, "returns": 0, "net_sales": 9, "previous_net": 3},
            }
        )
        issues = [x for x in result["discrepancies"] if x["kind"] == "duplicate_source_code"]
        self.assertEqual(issues[0]["row_ids"], ["C-1", "C-2"])
        self.assertEqual(result["baseline_source"], "previous_rows")

    def test_row_id_collision_is_period_local(self):
        result = trace(
            {
                "source_rows": [{"row_id": "same", "sales": 8, "returns": 1}],
                "previous_rows": [{"row_id": "same", "sales": 7, "returns": 1}],
                "reported": {"sales": 8, "returns": 1, "net_sales": 7, "previous_net": 6},
            }
        )
        self.assertFalse(any(x["kind"] == "duplicate_row_id" for x in result["discrepancies"]))
        self.assertEqual(result["baseline_source"], "previous_rows")

    def test_empty_source_is_a_clear_value_error(self):
        with self.assertRaisesRegex(ValueError, r"non.?empty list"):
            trace({"source_rows": [], "reported": {}})

    def test_negative_amount_is_review_and_does_not_make_a_total(self):
        result = trace(
            {
                "source_rows": [{"row_id": "bad-1", "sales": -1, "returns": 0}],
                "reported": {"sales": -1, "returns": 0, "net_sales": -1},
            }
        )
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["summary"], None)
        self.assertEqual(result["discrepancies"][0]["kind"], "negative_amount")

    def test_cli_rejects_duplicate_json_keys_without_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "duplicate.json"
            path.write_text(
                '{"source_rows": [], "source_rows": [], "reported": {}}', encoding="utf-8"
            )
            run = subprocess.run(
                [sys.executable, str(TRACE_CLI), str(path)], text=True, capture_output=True
            )
        self.assertEqual(run.returncode, 2)
        self.assertIn("duplicate JSON key", run.stderr)
        self.assertNotIn("Traceback", run.stderr)


class InterviewEvidenceRegressions(unittest.TestCase):
    def test_duplicate_question_ids_skip_existing_suffix(self):
        result = interview_review.review(
            {
                "items": [
                    {
                        "id": "Q1",
                        "answer": "I shipped it.",
                        "evidence": [{"kind": "own-work", "text": "shipped"}],
                    },
                    {
                        "id": "Q1",
                        "answer": "I reviewed it.",
                        "evidence": [{"kind": "own-work", "text": "reviewed"}],
                    },
                    {
                        "id": "Q1#2",
                        "answer": "I tested it.",
                        "evidence": [{"kind": "own-work", "text": "tested"}],
                    },
                ]
            }
        )
        self.assertEqual([x["id"] for x in result["originals"]], ["Q1", "Q1#3", "Q1#2"])

    def test_repeated_excerpt_is_ambiguous_and_gets_followup(self):
        result = interview_review.review(
            {
                "items": [
                    {
                        "id": "Q2",
                        "answer": "I fixed it. Then I fixed it.",
                        "evidence": [{"kind": "own-work", "text": "fixed it"}],
                    }
                ]
            },
            "zh",
        )
        self.assertEqual(result["claims"][0]["status"], "ambiguous")
        self.assertEqual(result["followups"][0]["reason"], "ambiguous")
        self.assertIn("重复", result["followups"][0]["question"])

    def test_fragment_hit_has_offsets_but_does_not_claim_truth(self):
        result = interview_review.review(
            {
                "items": [
                    {
                        "id": "Q3",
                        "answer": "We rebuilt the demo.",
                        "evidence": [{"kind": "own-work", "text": "built"}],
                    }
                ]
            }
        )
        self.assertEqual(result["claims"][0]["status"], "located")
        self.assertEqual(result["claims"][0]["span"], [5, 10])
        self.assertIn("do not verify", result["notice"])

    def test_plan_kind_and_plan_language_are_kept_as_hypothesis(self):
        result = interview_review.review(
            {
                "items": [
                    {
                        "id": "Q4",
                        "answer": "We plan to ship Friday.",
                        "evidence": [{"kind": "hypothesis", "text": "ship Friday"}],
                    }
                ]
            }
        )
        self.assertEqual(result["claims"][0]["status"], "hypothesis")
        self.assertEqual(result["claims"][0]["owner"], "unknown")
        self.assertEqual(result["followups"][0]["reason"], "hypothesis")

    def test_uncertainty_can_sit_outside_the_selected_words(self):
        pairs = [
            ("I did ship in May.", "ship in May", False),
            ("I may ship in May.", "ship in May", True),
            ("I may not ship Friday.", "ship Friday", True),
            ("I wrote the May report.", "May report", False),
            ("May 12 was launch day.", "launch day", False),
            ("I shipped. I may roll back.", "I shipped", False),
            ("我可能在五月上线。", "五月上线", True),
            ("预计周五发布。", "周五发布", True),
            ("我或许周五发布。", "周五发布", True),
            ("我尽可能缩短了时间。", "缩短了时间", False),
            ("我列出了所有可能性。", "列出了所有可能性", False),
            ("我列出了所有可能的方案。", "列出了所有可能的方案", False),
        ]
        for answer, excerpt, uncertain in pairs:
            with self.subTest(answer=answer):
                item = {"id": "q", "answer": answer, "evidence": [{"kind": "own-work", "text": excerpt}]}
                result = interview_review.review({"items": [item]})
                row = result["claims"][0]
                self.assertEqual(row["status"], "hypothesis" if uncertain else "located")
                self.assertEqual(row["owner"], "unknown" if uncertain else "individual")
                self.assertEqual(answer[slice(*row["span"])], excerpt)

    def test_empty_evidence_uses_missing_context_prompt(self):
        result = interview_review.review(
            {"items": [{"id": "Q5", "answer": "I helped the team.", "evidence": []}]}
        )
        self.assertEqual(result["claims"][0]["status"], "missing")
        self.assertEqual(result["followups"][0]["reason"], "missing")

    def test_cli_empty_items_returns_2_without_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "empty.json"
            path.write_text(json.dumps({"items": []}), encoding="utf-8")
            run = subprocess.run(
                [sys.executable, str(INTERVIEW), str(path)], text=True, capture_output=True
            )
        self.assertEqual(run.returncode, 2)
        self.assertIn("non-empty items", run.stderr)
        self.assertNotIn("Traceback", run.stderr)


if __name__ == "__main__":
    unittest.main()
