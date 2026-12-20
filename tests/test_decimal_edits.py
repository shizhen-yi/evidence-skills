"""Protect decimal points and signs across review, preview and application."""

import runpy
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "skills/edit-with-voice/scripts/review_edit.py"
edit = runpy.run_path(str(SCRIPT))


class DecimalEditTests(unittest.TestCase):
    def test_an_extra_point_changes_the_amount_in_either_direction(self):
        for first, second in [("5%", ".5%"), (".06", "06"), ("3‰", ".3‰")]:
            for old, new in [(first, second), (second, first)]:
                with self.subTest(old=old, new=new):
                    self.assertEqual(edit["warning_codes"](old, new), ["numbers-changed"])

    def test_signs_matter_even_without_a_leading_zero(self):
        for other in ("−.5%", "+.5%", "±.5%", "±5%"):
            with self.subTest(other=other):
                self.assertEqual(edit["warning_codes"]("5%", other), ["numbers-changed"])
        self.assertEqual(edit["warning_codes"]("±.5", "+.5"), ["numbers-changed"])

    def test_equivalent_spellings_and_qualifiers(self):
        for old, new in [
            ("−.05%", "-0.05%"), ("± .50", "±0.50"),
            ("约．５％", "大约0.5%"), ("about .5 per cent", "roughly 0.5 per cent"),
        ]:
            with self.subTest(old=old):
                self.assertEqual(edit["warning_codes"](old, new), [])
        self.assertEqual(edit["warning_codes"]("at least .5%", "0.5%"), ["qualifiers-changed"])

    def test_percent_word_and_sign(self):
        for unit in ("percent", "per cent", "PERCENT"):
            self.assertEqual(edit["warning_codes"]("0.5%", ".5 " + unit), [])
            self.assertEqual(edit["warning_codes"]("5‰", "5 " + unit), ["numbers-changed"])
        self.assertEqual(edit["warning_codes"]("5 percentiles", "5%"), ["numbers-changed"])

    def test_keep_the_point_and_the_original_offsets(self):
        text = ".5% is small.\r\n  变化为−.5%。 另外.75%。"
        rows = edit["review"](text)
        self.assertEqual([r["original"] for r in rows], [".5% is small.", "变化为−.5%。", "另外.75%。"])
        for row in rows:
            self.assertIn("number-needs-source", row["flags"])
            self.assertEqual(text[row["start"]:row["end"]], row["original"])
        rows[1]["replacement"] = "变化为−0.5%。"
        data = {"source_sha256": edit["sha"](text), "items": rows}
        self.assertEqual(edit["apply_review"](text, data, [2]), text.replace("−.5", "−0.5"))

    def test_real_sentence_stops_and_list_markers(self):
        text = "Done.5 entries.\n1. Check v1.2.3.\n完成。5 个。"
        self.assertEqual([row["original"] for row in edit["review"](text)],
                         ["Done.", "5 entries.", "1.", "Check v1.2.3.", "完成。", "5 个。"])

    def test_old_split_cannot_silently_select_a_different_sentence(self):
        text = "Fee .5%. Next."
        rows = []
        for i, (start, end) in enumerate([(0, 5), (5, 8), (9, 14)], 1):
            part = text[start:end]
            rows.append(dict(id=i, start=start, end=end, original=part,
                             sha256=edit["sha"](part), replacement="changed"))
        with self.assertRaises(ValueError):
            edit["apply_review"](text, {"source_sha256": edit["sha"](text), "items": rows}, [2])


if __name__ == "__main__":
    unittest.main()
