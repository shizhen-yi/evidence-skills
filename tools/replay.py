"""Run each shipped example from an isolated copy. No installation required."""

import json
import subprocess
import sys
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

SKILLS = Path(__file__).resolve().parents[1] / "skills"


def run(name, command, sample, *args):
    return subprocess.check_output(
        [
            sys.executable,
            "-I",
            str(Path(name, "scripts", command + ".py")),
            str(Path(name, "examples", sample)),
            *args,
        ]
    )


def check(folder):
    week = folder / "trace-weekly-report"
    report = json.loads(run(week, "trace_report", "wrong-base.json"))
    assert report["status"] == "review" and report["summary"]["net_sales"] == 281
    assert report["baseline"] == 250 and report["computed_growth_pct"] == 12.4
    assert report["discrepancies"][0]["reported"] == 200
    assert report["discrepancies"][1]["reported"] == 40.5
    print("Weekly report    Net 281  |  prior 200 -> 250  |  growth 40.5% -> 12.4%")

    mixed = json.loads(run(week, "trace_report", "mixed-currency.json"))
    assert mixed["status"] == "review"
    assert mixed["discrepancies"] == [
        {"metric": "currency", "kind": "currency_mixed", "row_ids": ["L1", "L2"]}
    ]
    for key in ("summary", "baseline", "baseline_source", "computed_growth_pct"):
        assert mixed[key] is None
    print("Currency labels  L1 and L2 disagree  |  totals and growth withheld")

    damaged = subprocess.run(
        [sys.executable, "-I", "scripts/trace_report.py", "examples/damaged-amount.json"],
        cwd=week, capture_output=True, text=True,
    )
    assert damaged.returncode == 2 and not damaged.stdout
    assert "source_rows[1].sales" in damaged.stderr
    print("Damaged amount   Check L2 sales  |  exit 2, no totals")

    talk = folder / "interview-evidence"
    records = json.loads(run(talk, "review", "demo.json"))
    assert [r["status"] for r in records["claims"]] == [
        "located",
        "located",
        "missing",
        "hypothesis",
    ]
    assert [r["owner"] for r in records["claims"]][:2] == ["individual", "team"]
    print("Interview        I made a triage sheet  |  team spotted duplicates sooner  |  no metric")

    pair = json.loads(run(talk, "review", "may.json"))
    assert [(r["id"], r["status"], r["owner"]) for r in pair["claims"]] == [
        ("en-1", "located", "individual"), ("en-2", "hypothesis", "unknown"),
        ("zh-1", "located", "individual"), ("zh-2", "hypothesis", "unknown"),
    ]
    print("Interview        ship in May  |  did vs may  |  check the full sentence")

    edit = folder / "edit-with-voice"
    preview = subprocess.run(
        [sys.executable, "-I", "scripts/review_edit.py", "examples/one-dot.txt",
         "--review", "examples/one-dot.json", "--preview", "1,2"],
        cwd=edit, capture_output=True,
    )
    assert preview.returncode == 1 and not preview.stderr
    assert json.loads(preview.stdout)["items"] == [
        {"id": i, "warnings": ["numbers-changed"]} for i in (1, 2)
    ]
    print("One dot          5% -> .5%  |  review both edits")
    swap = subprocess.run(
        [sys.executable, "-I", "scripts/review_edit.py", "examples/currency-swap.txt",
         "--review", "examples/currency-swap.json", "--preview", "1,2"],
        cwd=edit, capture_output=True,
    )
    assert swap.returncode == 1 and not swap.stderr
    assert json.loads(swap.stdout)["items"] == [
        {"id": i, "warnings": ["currency-changed"]} for i in (1, 2)
    ]
    print("Currency swap    Same figures, different currencies  |  review both edits")
    sample = "fictional-bilingual-draft.txt"
    src = edit / "examples" / sample
    original = src.read_bytes()
    audit = json.loads(run(edit, "review_edit", sample))
    assert [i["id"] for i in audit["items"] if "number-needs-source" in i["flags"]] == [2, 4]
    approved = "大概少了 12.5% 的返工，样本我还没跑完。"
    row = audit["items"][1]
    row["replacement"] = approved
    audit["items"][3]["replacement"] = "It cut rework by 20%."
    path = folder / "review.json"
    path.write_text(json.dumps(audit), encoding="utf-8")
    out = run(edit, "review_edit", sample, "--review", str(path), "--accept", "2")
    assert out == original.replace(row["original"].encode(), approved.encode())
    assert src.read_bytes() == original
    print("Draft            Applied #2 only  |  skipped #4  |  original unchanged")


if __name__ == "__main__":
    with TemporaryDirectory() as name:
        check(copytree(SKILLS, Path(name, "skills")))
