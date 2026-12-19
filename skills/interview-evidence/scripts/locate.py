#!/usr/bin/env python3
"""Locate proposed quotes in a separate, speaker-labelled transcript."""

import argparse
import json
import re
import sys
from pathlib import Path


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def label(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("expected a nonempty label without surrounding spaces")
    value.encode("utf-8")
    return value


def identifier(value):
    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,63}", label(value)):
        raise ValueError("use short, non-sensitive IDs")
    return value


def records(path, key, required, optional=()):
    data = json.loads(path.read_bytes().decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) != {key}:
        raise ValueError("unexpected document")
    rows = data[key]
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a nonempty array")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not required <= row.keys() <= required.union(optional):
            raise ValueError("missing or unexpected field")
        item_id = identifier(row["id"])
        if item_id in seen:
            raise ValueError("duplicate ID")
        seen.add(item_id)
        if "speaker" in row:
            label(row["speaker"])
        if "turn_id" in row:
            identifier(row["turn_id"])
        text = row["text" if key == "turns" else "quote"]
        if not isinstance(text, str) or not text.strip():
            raise ValueError("expected nonempty text")
        text.encode("utf-8")
    return rows


def locate(turns, check):
    """A single match identifies a passage, never its meaning."""
    quote = check["quote"]
    result = {"id": check["id"], "status": "absent"}
    match = None
    for turn in turns:
        text = turn["text"]
        start = text.find(quote)
        if start < 0:
            continue
        if check.get("speaker", turn["speaker"]) != turn["speaker"] or (
            check.get("turn_id", turn["id"]) != turn["id"]
        ):
            result["status"] = "mismatch"
            continue
        # Repeated hits, including overlapping ones, need a longer excerpt.
        if match is not None or text.find(quote, start + 1) != -1:
            return {"id": check["id"], "status": "ambiguous"}
        end = start + len(quote)
        match = {
            "id": check["id"],
            "status": "located",
            "turn_id": turn["id"],
            "start": start,
            "end": end,
            "whole_turn": start == 0 and end == len(text),
        }
    return match or result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path, help="JSON with a turns array")
    parser.add_argument("quotes", type=Path, help="JSON with a checks array")
    args = parser.parse_args(argv)
    try:
        turns = records(args.transcript, "turns", {"id", "speaker", "text"})
        checks = records(args.quotes, "checks", {"id", "quote"}, {"speaker", "turn_id"})
    except (OSError, ValueError, RecursionError):
        print("Cannot read inputs. Check UTF-8, JSON fields and unique IDs.", file=sys.stderr)
        return 2
    items = [locate(turns, check) for check in checks]
    found = sum(item["status"] == "located" for item in items)
    print(json.dumps({"located": found, "total": len(items), "items": items}, indent=2))
    return 0 if found == len(items) else 1


if __name__ == "__main__":
    sys.exit(main())
