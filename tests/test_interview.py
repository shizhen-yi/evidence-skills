import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills" / "interview-evidence" / "scripts" / "review.py"


class PublicSkillSmokeTests(unittest.TestCase):
    def test_fictional_case_keeps_team_boundary(self):
        doc = {
            "items": [
                {
                    "id": "q1",
                    "answer": "Built it; team shipped it.",
                    "evidence": [
                        {"text": "Built it", "kind": "own-work"},
                        {"text": "team shipped it", "kind": "team-result"},
                    ],
                }
            ]
        }
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "case.json"
            p.write_text(json.dumps(doc), encoding="utf-8")
            out = subprocess.check_output([sys.executable, str(SCRIPT), str(p)], text=True)
        data = json.loads(out)
        self.assertEqual([x["owner"] for x in data["claims"]], ["individual", "team"])
        self.assertTrue(data["followups"])

    def test_unmatched_quote_is_missing_and_duplicate_id_is_safe(self):
        doc = {
            "items": [
                {
                    "id": "q1",
                    "answer": "I helped.",
                    "evidence": [{"text": "I led", "kind": "own-work"}],
                },
                {
                    "id": "q1",
                    "answer": "I would test it.",
                    "evidence": [{"text": "I would test it.", "kind": "context"}],
                },
            ]
        }
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "case.json"
            p.write_text(json.dumps(doc), encoding="utf-8")
            data = json.loads(
                subprocess.check_output([sys.executable, str(SCRIPT), str(p)], text=True)
            )
        self.assertEqual(data["claims"][0]["status"], "missing")
        self.assertEqual(data["claims"][1]["id"], "q1#2")
        self.assertEqual(data["claims"][1]["status"], "hypothesis")


if __name__ == "__main__":
    unittest.main()
