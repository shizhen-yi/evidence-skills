#!/usr/bin/env python3
"""Offline review and selective, reversible application of edit suggestions."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

# Keep ".5" with its sign and sentence, including after Chinese text.
# Preserve stops such as "Done.5 entries." and the offsets of the raw draft.
POINT = r"(?<![A-Za-z_.])\.(?=\d)"
SENTENCE = re.compile(rf"(?:[^.!?。！？\r\n]|{POINT})+[.!?。！？]?")
NUMBER = re.compile(
    rf"(?:[+\-−±]\s*)?(?:\d+(?:[.,]\d+)*|{POINT}\d+)(?:\s*(?:%|‰|per\s*cent\b))?",
    re.I,
)
# Recognize explicit labels only. Bare $ and ¥ have no implied country.
CURRENCIES = {
    "usd": ("usd", "us$", "美元", "美金", "us dollar", "us dollars"),
    "eur": ("eur", "欧元", "euro", "euros", "€"),
    "gbp": ("gbp", "英镑"), "jpy": ("jpy", "日元", "日圆"),
    "cny": ("cny", "rmb", "人民币"), "hkd": ("hkd", "hk$", "港元", "港币"),
    "cad": ("cad", "ca$", "c$", "加元"), "aud": ("aud", "au$", "a$", "澳元"),
    "$": ("dollar", "dollars"),
}
LABELS = {alias: code for code, names in CURRENCIES.items() for alias in names}
for code in ("usd", "cad", "aud", "hkd"):
    LABELS[code + " $"] = LABELS[code + "$"] = code
WORDS = "|".join(re.escape(x) for x in sorted(LABELS, key=len, reverse=True))
# Match only at the edges of the text between consecutive figures.
PREFIX = re.compile(rf"(?:(?<![a-z0-9_])(?:{WORDS})|[$€£¥]) ?\Z")
SUFFIX = re.compile(rf"^ ?(?:(?:{WORDS})(?![a-z0-9_])|[$€£¥])")


def currency_labels(gaps, numbers):
    """Keep the position of each label, including unlabelled figures."""
    labels = [[] for _ in numbers]
    for i, gap in enumerate(gaps):
        left = SUFFIX.match(gap) if i > 0 else None
        right = PREFIX.search(gap) if i < len(numbers) else None
        if left and right and left.end() > right.start():
            # One label between two figures. Prefer the attached side.
            # If equally close, keep both associations for manual review.
            if gap.startswith(" ") and not gap.endswith(" "):
                left = None
            elif gap.endswith(" ") and not gap.startswith(" "):
                right = None
        for pos, match in ((i - 1, left), (i, right)):
            if match and not numbers[pos].endswith(("%", "‰")):
                name = match.group().strip()
                labels[pos].append(LABELS.get(name, name))
    return labels



# Cues are deliberately limited. Preserve their order relative to numbers.
# Group a few common equivalents, without collapsing strict vs inclusive bounds.
CUE_GROUPS = {
    "approx": r"\b(?:about|around|roughly|approximately|approx|circa)\b|大约|大概|约莫|约|差不多|左右|大致|[~≈]",
    "almost": r"\b(?:nearly|almost)\b|接近|将近|几乎|近",
    "floor": r"\b(?:at least|no (?:less|fewer) than|not less than|a minimum of)\b|至少|最少|不低于|不少于|以上|>=|≥",
    "ceiling": r"\b(?:up to(?! now)|at most|no more than|not more than|a maximum of)\b|至多|最多|不超过|不多于|以下|以内|<=|≤",
    "less": r"\b(?:less than|fewer than|under|below)\b|低于|小于|不足|不到|<",
    "more": r"\b(?:more than|over|above)\b|超过|高于|大于|>",
    "current": r"\b(?:current|currently|at present|presently|now)\b|目前|当前|现在|现阶段",
    "to_date": r"\b(?:so far|to date|until now|up to now)\b|迄今为止|到目前为止|迄今|截至目前",
    "other": r"\b(?:estimate[sd]?|as of|may|might|could|possibly|probably|only|between|upwards of)\b|"
             r"估计|预计|估算|仅有|仅|截至|截止|暂时|可能|或许|[≲≳]",
}
CUE = re.compile("|".join(f"(?P<{key}>{value})" for key, value in CUE_GROUPS.items()))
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
        if NUMBER.search(normalize(sentence)):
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


def normalize(s: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def number_key(match):
    # Compare ".05" and "0.05" alike without rounding or dropping the sign.
    figure = match.group().replace(" ", "").replace("−", "-")
    figure = re.sub(r"percent$", "%", figure)
    return re.sub(r"^([+\-±]?)\.", r"\g<1>0.", figure)


def markers(sentence):
    text = normalize(sentence)
    numbers = [number_key(m) for m in NUMBER.finditer(text)]
    # Replace each figure with the same separator. Keep cues attached to
    # their interval so a hedge moved to the next figure can trigger review.
    gaps = NUMBER.split(text) if numbers else []
    cues = [
        [m.group() if m.lastgroup == "other" else m.lastgroup for m in CUE.finditer(part)]
        for part in gaps
    ]
    return numbers, cues, currency_labels(gaps, numbers)


WARNINGS = {
    "numbers-changed": "numbers changed, check source",
    "currency-changed": "currency changed, check each amount against the source",
    "qualifiers-changed": "check qualifiers around numbers",
    "new-claim-word": "check new claim wording",
}


def warning_codes(original, replacement):
    old, before, old_units = markers(original)
    new, after, new_units = markers(replacement)
    codes = []
    if old != new:
        codes.append("numbers-changed")
    if len(old) != len(new):
        # Adding a non-monetary figure need not trigger a second warning.
        old_units = [unit for unit in old_units if unit]
        new_units = [unit for unit in new_units if unit]
    if old_units != new_units:
        codes.append("currency-changed")
    if before != after and (any(before) or any(after)):
        codes.append("qualifiers-changed")
    if set(CLAIM_WORDS.findall(normalize(replacement))) - set(CLAIM_WORDS.findall(normalize(original))):
        codes.append("new-claim-word")
    return codes


def selected_edits(text, data, ids):
    if not isinstance(data, dict) or data.get("source_sha256") != sha(text):
        raise ValueError("draft changed since review")
    edits = data.get("items")
    rows = review(text)
    if not isinstance(edits, list) or len(rows) != len(edits):
        raise ValueError("review items do not match draft, generate a fresh review")
    if not ids or not set(ids) <= set(range(1, len(rows) + 1)) or len(set(ids)) != len(ids):
        raise ValueError("select existing IDs once each")
    selected = []
    for row, edit in zip(rows, edits):
        if not isinstance(edit, dict) or any(
            type(edit.get(k)) is not type(row[k]) or edit[k] != row[k] for k in ("id", "start", "end", "original", "sha256")
        ):
            raise ValueError("source span does not match review")
        if row["id"] not in ids:
            continue
        new = edit.get("replacement")
        if not isinstance(new, str):
            raise ValueError(f"missing replacement for {row['id']}")
        new.encode("utf-8")  # Reject unpaired surrogates even in preview.
        selected.append((row, new, warning_codes(row["original"], new)))
    return selected


def apply_review(text, data, ids):
    result, pos = [], 0
    for row, new, codes in selected_edits(text, data, ids):
        for code in codes:
            print(f"item {row['id']}: {WARNINGS[code]}", file=sys.stderr)
        result.extend([text[pos : row["start"]], new])
        pos = row["end"]
    return "".join(result) + text[pos:]


def reject_constant(_):
    raise ValueError("invalid constant in review")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key in review")
    return obj


def parse_ids(raw):
    if not re.fullmatch(r"\s*[0-9]+(?:\s*,\s*[0-9]+)*\s*", raw):
        raise ValueError("use comma-separated sentence IDs")
    return [int(k) for k in raw.split(",")]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("--output", type=Path, help="create a new review JSON")
    p.add_argument("--review", type=Path, help="saved JSON with proposed replacements")
    actions = p.add_mutually_exclusive_group()
    actions.add_argument("--preview", metavar="IDS", help="show only IDs and warning codes as JSON")
    actions.add_argument("--accept", metavar="IDS", help="include only these IDs, e.g. 1,3")
    args = p.parse_args(argv)
    if (args.accept is None and args.preview is None) != (args.review is None) or (args.output and args.review):
        return fail("use --review with --preview or --accept, or --output alone")
    try:
        text = args.input.read_bytes().decode("utf-8")
        if args.review:
            data = json.loads(
                args.review.read_text(encoding="utf-8"),
                object_pairs_hook=unique_object, parse_constant=reject_constant,
            )
            if args.preview is not None:
                selected = selected_edits(text, data, parse_ids(args.preview))
                items = [{"id": row["id"], "warnings": codes} for row, _, codes in selected]
                print(json.dumps({"items": items}))
                return int(any(item["warnings"] for item in items))
            ids = parse_ids(args.accept)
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
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        return fail("invalid UTF-8 or review JSON")
    except ValueError as exc:
        return fail(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
