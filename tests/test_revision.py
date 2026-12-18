"""Verify that accepted edits preserve everything outside their own spans."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills/edit-with-voice/scripts/review_edit.py"


class RevisionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name, "draft.txt")
        self.log = Path(tmp.name, "log.json")
        self.raw = "唉，还行。\r\n  唉，还行。\r\n可能省了9.75%，只跑了半轮。".encode()
        self.src.write_bytes(self.raw)
        self.cmd = [sys.executable, str(SCRIPT), str(self.src)]
        self.data = json.loads(subprocess.check_output(self.cmd))
        self.data["items"][1]["replacement"] = "唉，勉强还行。"

    def apply(self, ids="2"):
        self.log.write_text(json.dumps(self.data), encoding="utf-8")
        return subprocess.run(
            self.cmd + ["--review", str(self.log), "--accept", ids], capture_output=True
        )

    def test_only_second_occurrence_with_exact_line_endings(self):
        self.assertEqual(
            self.apply().stdout, self.raw.replace("  唉，还行".encode(), "  唉，勉强还行".encode())
        )
        self.assertEqual(self.src.read_bytes(), self.raw)

    def test_stale_unselected_text_invalidates_review(self):
        self.src.write_bytes(self.raw.replace(b"9.75", b"9.76"))
        result = self.apply()
        self.assertEqual((result.returncode, result.stdout), (2, b""))

    def test_unknown_ids_and_corrupt_span_are_refused(self):
        for ids in ("0", "7", "2,2", "3", "-1", ",2"):
            self.assertEqual(self.apply(ids).returncode, 2)
        self.data["items"][1]["start"] = 0
        self.assertEqual(self.apply().returncode, 2)

    def test_review_cannot_overwrite_the_input(self):
        result = subprocess.run(self.cmd + ["--output", str(self.src)], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.src.read_bytes(), self.raw)

    def test_new_number_warning_is_separate_from_text(self):
        self.data["items"][2]["replacement"] = "已省10%。"
        result = self.apply("3")
        self.assertIn(b"numbers changed", result.stderr)
        self.assertTrue(result.stdout.endswith("已省10%。".encode()))
