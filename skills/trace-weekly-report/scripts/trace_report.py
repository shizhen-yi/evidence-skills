"""Reconcile a weekly report with current and previous rows. Standard library only."""

import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation


CURRENCY_RE = re.compile(r"[A-Za-z]{3}")


def number(value, field):
    if value is None or value == "":
        return None
    # Decimal silently drops even consecutive underscores in strings.
    if isinstance(value, str) and "_" in value:
        raise ValueError(f"{field} contains an underscore. Check the original amount.")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field} must be numeric")
    if not result.is_finite() or result.copy_abs() > 10**9 or result.as_tuple().exponent < -2:
        raise ValueError(f"{field} requires a finite amount up to 1 billion, max 2 decimals")
    return result


def identifier(value, path):
    if isinstance(value, bool) or not isinstance(value, (str, int)) or not str(value).strip():
        raise ValueError(f"{path} must be a nonempty string or integer")
    return str(value).strip()


def currency_code(value):
    if isinstance(value, str) and CURRENCY_RE.fullmatch(value):
        return value.upper()
    return None


def currency_review(document, ids, prior_ids):
    """Check optional labels after period() has validated row objects and IDs."""
    reported = document["reported"]
    periods = (
        ("row_ids", document["source_rows"], ids),
        ("previous_row_ids", document.get("previous_rows", []), prior_ids),
    )
    if "currency" not in reported and not any(
        "currency" in row for _, rows, _ in periods for row in rows
    ):
        return []

    issues = []
    period_codes = []
    for field, rows, row_ids in periods:
        missing, invalid, codes = [], [], set()
        for rid, row in zip(row_ids, rows):
            if "currency" not in row:
                missing.append(rid)
                continue
            code = currency_code(row["currency"])
            if code is None:
                invalid.append(rid)
            else:
                codes.add(code)
        for kind, affected in (("currency_missing", missing), ("currency_invalid", invalid)):
            if affected:
                issues.append(dict(metric="currency", kind=kind, **{field: affected}))
        if len(codes) > 1:
            issues.append(dict(metric="currency", kind="currency_mixed", **{field: row_ids}))
        elif codes and not missing and not invalid:
            period_codes.append(next(iter(codes)))

    evidence = dict(metric="currency", row_ids=ids, previous_row_ids=prior_ids)
    if len(set(period_codes)) > 1:
        issues.append(dict(kind="currency_cross_period", **evidence))
    if "currency" in reported:
        label = currency_code(reported["currency"])
        if label is None:
            issues.append(dict(kind="currency_invalid", **evidence))
        elif any(label != code for code in period_codes):
            issues.append(dict(kind="currency_mismatch", **evidence))
    return issues


def period(rows, key, issues, missing):
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{key} must be a non-empty list")
    totals = dict.fromkeys(("sales", "returns", "net_sales"), Decimal(0))
    ids, codes = [], {}
    seen = set()
    initial = len(issues), len(missing)
    for i, row in enumerate(rows):
        path = f"{key}[{i}]"
        if not isinstance(row, dict):
            raise ValueError(f"{path} needs a row object")
        rid = identifier(row.get("row_id"), path + ".row_id")
        ids.append(rid)
        if rid in seen:
            issues.append(dict(metric=key, kind="duplicate_row_id", row_ids=[rid]))
        seen.add(rid)
        if "source_code" in row:
            code = identifier(row["source_code"], path + ".source_code")
            codes.setdefault(code, []).append(rid)
        sales = number(row.get("sales"), path + ".sales")
        returns = number(row.get("returns"), path + ".returns")
        for field, value in (("sales", sales), ("returns", returns)):
            if value is None:
                missing.append({"row_id": rid, "field": field})
        if None in (sales, returns):
            issues.append(dict(metric=key, kind="incomplete_row", row_ids=[rid]))
        elif sales < 0 or returns < 0:
            issues.append(dict(metric=key, kind="negative_amount", row_ids=[rid]))
        else:
            totals["sales"] += sales
            totals["returns"] += returns
            totals["net_sales"] += sales - returns
    for code, group in codes.items():
        if len(group) > 1:
            issues.append(
                dict(metric=key, kind="duplicate_source_code", source_code=code, row_ids=group)
            )
    # A partial subtotal must never pass as a complete period.
    if initial != (len(issues), len(missing)):
        return None, ids
    return totals, ids


def trace(document):
    if not isinstance(document, dict) or not isinstance(document.get("reported"), dict):
        raise ValueError("expected an object with reported values")
    reported = document["reported"]
    issues, missing, limits = [], [], []
    totals, ids = period(document.get("source_rows"), "source_rows", issues, missing)
    prior_issues, prior_missing = [], []
    prior = None
    prior_ids = []
    if "previous_rows" in document:
        prior, prior_ids = period(
            document["previous_rows"], "previous_rows", prior_issues, prior_missing
        )
    currency_issues = currency_review(document, ids, prior_ids)
    if currency_issues:
        issues.extend(currency_issues)
        limits.append("Check the currency labels on all rows before combining amounts. No conversion is performed.")
        totals = prior = None

    amounts = (
        ("sales", "total_sales"),
        ("returns", "total_returns"),
        ("net_sales", "net_sales"),
    )
    # An unrecognized claim (for example, a misspelled optional growth field)
    # would otherwise be silently ignored even when status is "matched".
    known = {key for pair in amounts for key in pair} | {"currency", "previous_net", "growth_pct"}
    unknown = reported.keys() - known
    if unknown:
        issues.append(dict(metric="reported", kind="unrecognized_fields", count=len(unknown)))
        limits.append(
            "Check the keys in reported. Only total_sales (or sales), total_returns (or returns), "
            "net_sales, previous_net, growth_pct and currency are recognized. Keep metadata outside reported."
        )
    for metric, key in amounts:
        claim = number(reported.get(key, reported.get(metric)), "reported." + key)
        if key in reported and metric in reported and key != metric:
            if claim != number(reported[metric], "reported." + metric):
                issues.append(dict(metric=metric, kind="conflicting_aliases", fields=[key, metric]))
        if claim is None:
            issues.append(dict(metric=metric, kind="missing_report_value", row_ids=ids))
        elif totals and claim != totals[metric]:
            issues.append(
                dict(
                    metric=metric,
                    kind="value_mismatch",
                    reported=float(claim),
                    source=float(totals[metric]),
                    row_ids=ids,
                )
            )

    base = number(reported.get("previous_net"), "reported.previous_net")
    growth = number(reported.get("growth_pct"), "reported.growth_pct")
    if "previous_rows" in document:
        issues.extend(prior_issues)
        missing.extend(prior_missing)
        if prior and base is not None and base != prior["net_sales"]:
            issues.append(
                dict(
                    metric="previous_net",
                    kind="previous_source_mismatch",
                    reported=float(base),
                    source=float(prior["net_sales"]),
                    row_ids=prior_ids,
                )
            )
        base = prior["net_sales"] if prior else None
    elif base is not None and not currency_issues:
        limits.append("No prior rows. Growth arithmetic uses the unverified reported baseline.")

    rate = None
    if currency_issues:
        base = None
    elif base is None and growth is not None:
        issues.append(dict(metric="growth_pct", kind="missing_denominator", row_ids=prior_ids))
    elif base is not None and base <= 0:
        kind = "zero_denominator" if base == 0 else "negative_denominator"
        issues.append(dict(metric="growth_pct", kind=kind, row_ids=prior_ids))
    elif base is not None and totals:
        rate = ((totals["net_sales"] - base) * 100 / base).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        if growth is not None and rate != growth:
            issues.append(
                dict(
                    metric="growth_pct",
                    kind="value_mismatch",
                    reported=float(growth),
                    source=float(rate),
                    row_ids=ids,
                    previous_row_ids=prior_ids,
                )
            )
    return {
        "status": "review" if issues else "matched",
        "summary": {key: float(val) for key, val in totals.items()} if totals else None,
        "baseline": float(base) if base is not None else None,
        "baseline_source": "previous_rows"
        if prior_ids and not currency_issues
        else "reported"
        if base is not None
        else None,
        "computed_growth_pct": float(rate) if rate is not None else None,
        "missing": missing,
        "discrepancies": issues,
        "verification_limits": limits,
        "row_count": len(ids),
    }


def distinct_keys(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("duplicate JSON key")
    return result


def main(argv):
    if len(argv) != 2:
        print("usage: trace_report.py INPUT.json", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as fh:
            result = trace(json.load(fh, parse_float=Decimal, object_pairs_hook=distinct_keys))
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, RecursionError, ArithmeticError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
