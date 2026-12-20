"""Currency labels next to amounts must survive a proposed edit."""

import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/edit-with-voice/scripts/review_edit.py"
edit = runpy.run_path(str(SCRIPT))


class EditCurrencyTests(unittest.TestCase):
    def test_same_codes_and_numbers_can_still_change_the_fee(self):
        for a, b in [
            ("Setup USD 5, renewal EUR 20.", "Setup EUR 5, renewal USD 20."),
            ("押金 100 美元，月租 80 英镑。", "押金 100 英镑，月租 80 美元。"),
            ("Fee $10, tip 2.", "Fee 10, tip $2."),
            ("Do not pay GBP 15.", "Do not pay EUR 15."),
            ("USD 5 plus EUR 5", "EUR 5 plus USD 5"),
        ]:
            with self.subTest(original=a):
                self.assertEqual(edit["warning_codes"](a, b), ["currency-changed"])

    def test_country_qualified_dollar_and_attachment(self):
        for before, after in [
            ("USD $5", "CAD $5"), ("US$5", "AU$5"), ("5 dollars", "5 euros"),
            ("10USD 20", "10 USD20"),
        ]:
            self.assertEqual(edit["warning_codes"](before, after), ["currency-changed"])
        for before, after in [
            ("USD $5", "US$5"), ("EUR 5", "€5"), ("5 euros", "5 EUR"),
            ("10USD 20EUR", "10 USD, 20 EUR"), ("5 items, EUR 7", "EUR 7"),
        ]:
            self.assertNotIn("currency-changed", edit["warning_codes"](before, after))

    def test_missing_label_and_ambiguous_symbols(self):
        for other in ("€5", "5", "CAD 5", "USD 5", "¥5"):
            with self.subTest(other=other):
                self.assertEqual(edit["warning_codes"]("$5", other), ["currency-changed"])
                self.assertEqual(edit["warning_codes"](other, "$5"), ["currency-changed"])
        self.assertEqual(edit["warning_codes"]("¥5", "JPY 5"), ["currency-changed"])

    def test_formatting_and_known_names(self):
        for a, b in [
            ("USD 5", "5 usd"), ("EUR .5", "0.5 欧元"), ("５美元", "USD 5"),
            ("¥−2", "￥-2"), ("ＨＫＤ　５", "5 港币"),
            ("CNY 5", "人民币5"), ("15 GBP", "英镑 15"),
            ("5 CAD", "5 加元"), ("AUD 5", "5 澳元"),
        ]:
            with self.subTest(original=a):
                self.assertEqual(edit["warning_codes"](a, b), [])

    def test_other_warnings_still_apply(self):
        codes = edit["warning_codes"]("About USD 5.", "EUR 10.")
        self.assertCountEqual(codes, ["numbers-changed", "qualifiers-changed", "currency-changed"])
        self.assertEqual(edit["warning_codes"]("Fee USD 5.", "Fee USD 15."), ["numbers-changed"])

    def test_words_identifiers_and_unrelated_units(self):
        for a, b in [
            ("5 elements", "5 components"), ("5 元素", "5 个元素"),
            ("Paid in USD for 5 days", "Paid in EUR for 5 days"),
            ("USD is listed", "EUR is listed"), ("SKU_AUD5", "SKU_CAD5"),
            ("5USDollar", "5EURope"), ("USD 5%", "EUR 5%"),
        ]:
            with self.subTest(original=a):
                self.assertNotIn("currency-changed", edit["warning_codes"](a, b))

    def test_preview_uses_ids_and_accept_is_explicit(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "draft.txt")
            saved = Path(folder, "review.json")
            original = b"Fee USD 5.\r\n  Fee USD 5.\r\n"
            source.write_bytes(original)
            cmd = [sys.executable, "-I", str(SCRIPT), str(source)]
            data = json.loads(subprocess.check_output(cmd))
            data["items"][1]["replacement"] = "Fee EUR 5."
            saved.write_text(json.dumps(data), encoding="utf-8")
            cmd += ["--review", str(saved)]
            result = subprocess.run(cmd + ["--preview", "2"], capture_output=True)
            self.assertEqual((result.returncode, result.stderr), (1, b""))
            self.assertEqual(json.loads(result.stdout), {
                "items": [{"id": 2, "warnings": ["currency-changed"]}]
            })
            output = subprocess.run(cmd + ["--accept", "2"], capture_output=True)
            self.assertEqual(output.returncode, 0)
            self.assertIn(b"item 2: currency changed", output.stderr)
            self.assertEqual(output.stdout, b"Fee USD 5.\r\n  Fee EUR 5.\r\n")
            self.assertEqual(source.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
