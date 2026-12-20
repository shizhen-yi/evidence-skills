"""Locate interview excerpts inside their own answers. No external services."""

import argparse
import json
import re
import sys
from pathlib import Path

OWNERS = {
    "own-work": "individual",
    "team-result": "team",
    "metric": "unknown",
    "context": "unknown",
    "hypothesis": "unknown",
}
# Keep lowercase modal "may" separate from the month "May". A cue invites
# a follow-up about the whole sentence, even if the excerpt cuts it off.
CONDITIONAL = re.compile(
    r"(?i:\b(?:would|could|might|if|plan to)\b)"
    r"|\bmay\b"
    r"|如果|假如|计划|打算|(?<!尽)可能(?!性|的)|或许|预计|将会|我会"
)
PROMPTS = {
    "duplicate": (
        "Does this repeated ID refer to a different answer?",
        "重复题号是否对应不同回答？",
    ),
    "missing": (
        "Which exact words in this answer support the claim?",
        "这条主张能对应到回答中的哪句原话？",
    ),
    "ambiguous": (
        "Which occurrence did you mean? Include more context.",
        "引文重复出现，请多引几个字区分上下文。",
    ),
    "hypothesis": (
        "What has happened so far, and what remains a plan?",
        "哪一步已完成，哪一步仍是设想？",
    ),
    "metric": (
        "What was measured, over which period and against what baseline?",
        "数字的口径、时间范围和基准是什么？",
    ),
    "team-result": ("Which step did you personally handle?", "其中你具体负责哪一步？"),
}


def review(doc, lang="en"):
    if not isinstance(doc, dict) or not isinstance(doc.get("items"), list) or not doc["items"]:
        raise ValueError("expected a non-empty items array")
    rows, followups, quotes = [], [], []
    reserved = set()
    for it in doc["items"]:
        if not isinstance(it, dict) or not isinstance(it.get("id"), str) or not it["id"].strip():
            raise ValueError("each answer needs a nonempty string id")
        reserved.add(it["id"].strip())

    used = set()
    for item in doc["items"]:
        if not isinstance(item.get("answer"), str) or not item["answer"].strip():
            raise ValueError("expected nonempty answer text")
        answer = item["answer"]
        base = qid = item["id"].strip()
        queries = []
        if qid in used:
            suffix = 2
            while f"{base}#{suffix}" in reserved | used:
                suffix += 1
            qid = f"{base}#{suffix}"
            queries.append("duplicate")
        used.add(qid)
        quotes.append({"id": qid, "answer": answer})
        evidence = item.get("evidence", [])
        if not isinstance(evidence, list):
            raise ValueError("evidence must be an array")
        for ev in evidence or [{"kind": "context", "text": ""}]:
            if (
                not isinstance(ev, dict)
                or not isinstance(ev.get("text"), str)
                or not isinstance(ev.get("kind"), str)
                or ev["kind"] not in OWNERS
            ):
                raise ValueError("each excerpt needs text and a known kind")
            text, kind = ev["text"], ev["kind"]
            start = answer.find(text) if text.strip() else -1
            span = None
            if start < 0:
                status = "missing"
            elif answer.find(text, start + 1) >= 0:
                status = "ambiguous"
            else:
                span = [start, start + len(text)]
                # Keep the whole sentence in view, even if the excerpt omits "would".
                before = re.split(r"[。！？.!?\n]", answer[:start])[-1]
                after = re.split(r"[。！？.!?\n]", answer[span[1] :])[0]
                conditional = kind == "hypothesis" or CONDITIONAL.search(before + text + after)
                status = "hypothesis" if conditional else "located"
            owner = OWNERS[kind] if status == "located" else "unknown"
            rows.append(
                {
                    "id": qid,
                    "kind": kind,
                    "evidence": text,
                    "span": span,
                    "status": status,
                    "owner": owner,
                }
            )
            if status != "located":
                queries.append(status)
            if kind in ("metric", "team-result"):
                queries.append(kind)
        for key in dict.fromkeys(queries):
            followups.append({"id": qid, "reason": key, "question": PROMPTS[key][lang == "zh"]})
    return {
        "originals": quotes,
        "claims": rows,
        "followups": followups,
        "notice": (
            "引文命中只说明原话出现过。归属标签来自输入，仍需核对语境。"
            if lang == "zh"
            else "Offsets locate text. Supplied labels do not verify ownership or truth."
        ),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("--lang", choices=["en", "zh"], default="en")
    args = p.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        print(json.dumps(review(data, args.lang), ensure_ascii=False, indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
