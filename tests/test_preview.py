"""CLI contract for checking a selection without disclosing or applying it."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "skills" / "edit-with-voice"
SCRIPT = ROOT / "scripts" / "review_edit.py"


class PreviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name) / "draft.txt"
        self.log = Path(tmp.name) / "proposed.json"
        self.src.write_bytes("目前至多 -２.５％。\r\n  Around 4 so far.\nA draft.".encode())
        self.cmd = [sys.executable, str(SCRIPT), str(self.src)]
        self.data = json.loads(subprocess.check_output(self.cmd))
        self.replace("目前至多 +2.5%。", "Just 4.", "A shorter draft.")

    def replace(self, *edits):
        for row, edit in zip(self.data["items"], edits):
            row["replacement"] = edit

    def preview(self, ids, raw=None, extra=()):
        self.log.write_text(raw or json.dumps(self.data), encoding="utf-8")
        saved = [p.read_bytes() for p in (self.src, self.log)]
        result = subprocess.run(
            self.cmd + ["--review", str(self.log), "--preview", ids, *extra],
            capture_output=True,
        )
        self.assertEqual([p.read_bytes() for p in (self.src, self.log)], saved)
        return result

    def test_returns_only_selected_ids_and_warning_codes_in_source_order(self):
        result = self.preview("2,1")
        self.assertEqual((result.returncode, result.stderr), (1, b""))
        self.assertEqual(json.loads(result.stdout), {"items": [
            {"id": 1, "warnings": ["numbers-changed"]},
            {"id": 2, "warnings": ["qualifiers-changed"]},
        ]})

    def test_changes_outside_selection_are_not_reported(self):
        result = self.preview("3")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {"items": [{"id": 3, "warnings": []}]})

    def test_same_unsigned_percent_lost_upper_bound(self):
        self.replace("目前 -2.5%。")
        result = self.preview("1")
        self.assertEqual(json.loads(result.stdout)["items"][0]["warnings"], ["qualifiers-changed"])

    def test_cut_and_new_claim_remain_reviewable(self):
        self.replace("", "Around 4 so far.", "I led the pilot.")
        result = self.preview("1,3")
        first, last = json.loads(result.stdout)["items"]
        self.assertIn("numbers-changed", first["warnings"])
        self.assertEqual(last["warnings"], ["new-claim-word"])

    def test_missing_replacement_and_corrupt_unselected_span_fail_closed(self):
        self.replace(None)
        self.assertEqual(self.preview("1").returncode, 2)
        self.data["items"][0]["id"] = True
        result = self.preview("3")
        self.assertEqual((result.returncode, result.stdout), (2, b""))

    def test_duplicate_keys_and_ambiguous_actions(self):
        raw = json.dumps(self.data).replace('"id": 1', '"id": 2, "id": 1')
        self.assertEqual(self.preview("1", raw).returncode, 2)
        for option in ("--accept", "--output"):
            result = self.preview("2", extra=(option, str(self.src)))
            self.assertEqual((result.returncode, result.stdout), (2, b""))

    def test_bad_inputs_do_not_echo_source_or_selection(self):
        for result in (self.preview("private42"), self.preview("2", "{private42}")):
            self.assertEqual((result.returncode, result.stdout), (2, b""))
            self.assertNotIn(b"private42", result.stderr)
            self.assertNotIn(str(self.src).encode(), result.stderr)

    def test_packaged_bilingual_preview(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "examples/fictional-bilingual-draft.txt",
             "--review", "examples/proposed.json", "--preview", "2,4"],
            cwd=ROOT, capture_output=True,
        )
        self.assertEqual((result.returncode, result.stderr), (1, b""))
        self.assertEqual(json.loads(result.stdout)["items"], [
            {"id": i, "warnings": ["qualifiers-changed"]} for i in (2, 4)
        ])


    def test_common_equivalents_preserve_the_bound(self):
        self.replace("当前不超过 −2.5%。", "Roughly 4 to date.")
        self.assertEqual(self.preview("1,2").returncode, 0)

    def test_inclusive_bound_is_different_from_strict_bound(self):
        self.replace("目前低于 -2.5%。")
        self.assertEqual(self.preview("1").returncode, 1)
