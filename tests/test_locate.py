"""Transcript lookup must preserve the distinction between a hit and its meaning."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "skills" / "interview-evidence"


class LocateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.turn = dict(id="t1", speaker="Speaker-A", text="原话🙂周五没有发布。")
        self.check = dict(id="q1", speaker="Speaker-A", quote="发布")

    def invoke(self, source, checks):
        files = [self.root / "private-source.json", self.root / "private-quotes.json"]
        for value, path in zip([source, checks], files):
            path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
        original = [p.read_bytes() for p in files]
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/locate.py"), *files], capture_output=True
        )
        self.assertEqual(original, [p.read_bytes() for p in files])
        for token in ["Speaker-A", "发布", "private-source", "private-quotes", str(self.root)]:
            self.assertNotIn(token.encode(), result.stdout + result.stderr)
        return result

    def one(self, turns, check, status):
        result = self.invoke({"turns": turns}, {"checks": [check]})
        self.assertEqual(result.returncode, int(status != "located"))
        data = json.loads(result.stdout)
        self.assertEqual((data["located"], data["total"]), (int(status == "located"), 1))
        item, = data["items"]
        self.assertEqual((item["id"], item["status"]), (check["id"], status))
        if status != "located":
            self.assertEqual(set(item), {"id", "status"})
        return item

    def test_partial_match_inside_negation_has_unicode_offsets(self):
        item = self.one([self.turn], self.check, "located")
        self.assertFalse(item["whole_turn"])
        self.assertEqual((item["start"], item["end"]), (7, 9))
        self.assertEqual(self.turn["text"][item["start"]:item["end"]], self.check["quote"])

    def test_all_scope_constraints_must_match_the_same_turn(self):
        other = dict(self.turn, id="t2", speaker="B")
        self.one([self.turn, other], dict(self.check, turn_id="t2"), "mismatch")
        for turns in ([self.turn, other], [other, self.turn]):
            self.assertEqual(self.one(turns, self.check, "located")["turn_id"], "t1")

    def test_repeated_turns_and_overlapping_occurrences(self):
        self.one([self.turn, dict(self.turn, id="t2")], self.check, "ambiguous")
        self.one([dict(self.turn, text="aaa")], dict(self.check, quote="aa"), "ambiguous")

    def test_does_not_silently_normalize_or_join_quotes(self):
        turns = [dict(self.turn, text="One "), dict(self.turn, id="t2", text="two  more.")]
        for quote in ("one", "two more", "One two"):
            self.one(turns, dict(self.check, quote=quote), "absent")

    def test_rejects_invalid_inputs_without_partial_output(self):
        for source, checks in [
            ({"turns": [self.turn] * 2}, {"checks": [self.check]}),
            ({"turns": [self.turn]}, {"checks": [self.check] * 2}),
            ({"turns": [self.turn]}, {"checks": [self.check, dict(self.check, id="x", quote=" ")]}),
            ({"turns": [self.turn]}, {"checks": [dict(self.check, turn="t1")]}),
            ('{"turns": [], "turns": []}', {"checks": [self.check]}),
            ({"turns": [self.turn]}, {"checks": [dict(self.check, id="unsafe/path")]}),
        ]:
            result = self.invoke(source, checks)
            self.assertEqual((result.returncode, result.stdout), (2, b""))

    def test_packaged_quotes(self):
        def example(name):
            return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))
        result = self.invoke(example("turns.json"), example("quotes.json"))
        self.assertEqual(result.returncode, 1)
        data = json.loads(result.stdout)
        self.assertEqual((data["located"], data["total"]), (3, 6))
        self.assertEqual(
            [item["status"] for item in data["items"]],
            ["located", "absent", "mismatch", "ambiguous", "located", "located"],
        )
        self.assertFalse(data["items"][4]["whole_turn"])
        self.assertTrue(data["items"][5]["whole_turn"])
