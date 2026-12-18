import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "edit-with-voice" / "scripts" / "review_edit.py"


class ReviewEditTests(unittest.TestCase):
    def run_script(self, text):
        with tempfile.TemporaryDirectory() as d:
            src, out = Path(d) / "draft.txt", Path(d) / "review.json"
            src.write_text(text, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(src), "--output", str(out)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(out.read_text(encoding="utf-8"))

    def test_chinese_decimal_newline_and_duplicate_are_preserved(self):
        data = self.run_script("我只记得大约 12.5%。\n我只记得大约 12.5%。\n下一行还没核对！")
        self.assertEqual(data["sentence_count"], 3)
        self.assertEqual(
            [x["original"] for x in data["items"]],
            ["我只记得大约 12.5%。", "我只记得大约 12.5%。", "下一行还没核对！"],
        )
        self.assertTrue(all("number-needs-source" in x["flags"] for x in data["items"][:2]))

    def test_selective_accept_is_reversible_and_preserves_newline(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src, out = d / "draft.txt", d / "review.json"
            original = "我负责 12 个页面。\n我还在确认时间。\n"
            src.write_text(original, encoding="utf-8")
            subprocess.check_call([sys.executable, str(SCRIPT), str(src), "--output", str(out)])
            data = json.loads(out.read_text(encoding="utf-8"))
            data["items"][0]["replacement"] = "我协助整理 12 个页面。"
            out.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            applied = subprocess.run(
                [sys.executable, str(SCRIPT), str(src), "--review", str(out), "--accept", "1"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(applied.returncode, 0, applied.stderr)
            self.assertEqual(applied.stdout, "我协助整理 12 个页面。\n我还在确认时间。\n")
            self.assertEqual(src.read_text(encoding="utf-8"), original)

    def test_output_is_exclusive(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src, out = d / "draft.txt", d / "review.json"
            src.write_text("一句。", encoding="utf-8")
            out.write_text("keep", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(src), "--output", str(out)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertEqual(out.read_text(), "keep")

    def test_keeps_voice_and_hashes_sentences(self):
        data = self.run_script("我先把桌面清空，再写两行。今天有点慢，但还在做。")
        self.assertEqual(data["sentence_count"], 2)
        self.assertEqual([x["suggested_action"] for x in data["items"]], ["keep", "keep"])
        self.assertEqual(len(data["items"][0]["sha256"]), 64)

    def test_marks_claim_and_number_without_rewriting(self):
        data = self.run_script("我负责了 12 个页面，转化率增长 20%。")
        item = data["items"][0]
        self.assertEqual(item["suggested_action"], "verify")
        self.assertIn("number-needs-source", item["flags"])
        self.assertIn("achievement-or-claim-review", item["flags"])
        self.assertIsNone(item["replacement"])

    def test_invalid_input_has_nonzero_exit(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "/definitely/missing.txt"], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
