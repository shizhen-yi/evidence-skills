#!/usr/bin/env python3
"""Offline review and selective, reversible application of edit suggestions."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

# A decimal point is content, while other sentence punctuation closes a span.
SENTENCE = re.compile(r"(?:[^.!?。！？\r\n]|(?<=\d)\.(?=\d))+[.!?。！？]?", re.UNICODE)
NUMBER = re.compile(r"(?<![0-9])\d+(?:[.,]\d+)?%?(?![0-9])")
CLAIM_WORDS = re.compile(
    r"\b(?:won|led|increased|reduced|built|launched|sold|grew)\b|(?:获得|负责|提升|降低|上线|增长|销售)",
    re.I,
)


def sentence_spans(text: str):
    spans = []
    for m in SENTENCE.finditer(text):
        raw = m.group(0)
        if raw.strip():
            spans.append(
                (
                    m.start() + len(raw) - len(raw.lstrip()),
                    m.start() + len(raw.rstrip()),
                    raw.strip(),
                )
            )
    return spans


def sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def review(text: str):
    rows = []
    for i, (start, end, sentence) in enumerate(sentence_spans(text), 1):
        flags = []
        if NUMBER.search(sentence):
            flags.append("number-needs-source")
        if CLAIM_WORDS.search(sentence):
            flags.append("achievement-or-claim-review")
        if "[" in sentence or "待补" in sentence:
            flags.append("open-placeholder")
        rows.append(
            {
                "id": i,
                "start": start,
                "end": end,
                "original": sentence,
                "sha256": sha(sentence),
                "suggested_action": "verify" if flags else "keep",
                "flags": flags,
                "replacement": None,
                "reason": None,
            }
        )
    return rows


def fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 2


def apply_review(text, data, ids):
    if not isinstance(data, dict) or data.get("source_sha256") != sha(text):
        raise ValueError("draft changed since review")
    edits = data.get("items")
    rows = review(text)
    if not isinstance(edits, list) or len(rows) != len(edits):
        raise ValueError("invalid item list")
    if not ids or not set(ids) <= set(range(1, len(rows) + 1)) or len(set(ids)) != len(ids):
        raise ValueError("select existing IDs once each")
    result, pos = [], 0
    for row, edit in zip(rows, edits):
        if not isinstance(edit, dict) or any(
            edit.get(k) != row[k] for k in ("id", "start", "end", "original", "sha256")
        ):
            raise ValueError("source span does not match review")
        if row["id"] not in ids:
            continue
        new = edit.get("replacement")
        if not isinstance(new, str):
            raise ValueError(f"missing replacement for {row['id']}")
        old = row["original"]
        if NUMBER.findall(new) != NUMBER.findall(old):
            print(f"item {row['id']}: numbers changed, check source", file=sys.stderr)
        if set(CLAIM_WORDS.findall(new)) - set(CLAIM_WORDS.findall(old)):
            print(f"item {row['id']}: check new claim wording", file=sys.stderr)
        result.extend([text[pos : row["start"]], new])
        pos = row["end"]
    return "".join(result) + text[pos:]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("--output", type=Path, help="create a new review JSON")
    p.add_argument("--review", type=Path, help="saved JSON with proposed replacements")
    p.add_argument("--accept", metavar="IDS", help="include only these IDs, e.g. 1,3")
    args = p.parse_args(argv)
    if (args.accept is None) != (args.review is None) or (args.output and args.review):
        return fail("use --review with --accept, or --output alone")
    try:
        text = args.input.read_bytes().decode("utf-8")
        if args.review:
            data = json.loads(args.review.read_text(encoding="utf-8"))
            ids = [int(k) for k in args.accept.split(",")]
            sys.stdout.buffer.write(apply_review(text, data, ids).encode("utf-8"))
        else:
            rows = review(text)
            result = dict(source_sha256=sha(text), sentence_count=len(rows), items=rows)
            encoded = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
            if args.output:
                with args.output.open("x", encoding="utf-8") as out:
                    out.write(encoded)
            else:
                print(encoded, end="")
    except OSError as exc:
        return fail(exc.strerror or "file error")
    except (ValueError, RecursionError) as exc:
        return fail(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
