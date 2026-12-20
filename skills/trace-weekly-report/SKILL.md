---
name: trace-weekly-report
description: Reconcile a weekly store report with its row-level source data, exposing missing values, totals, percentage denominators, and the exact rows behind each discrepancy. Use with user-provided or fictional records, without connecting to a business system. 门店周报、净额和增幅复核。
metadata:
  version: "1.2.0"
  short-description: Trace weekly-report numbers to source rows
---

# Trace a weekly report

Use this skill when a report needs an auditable bridge from summary numbers back to store and day rows. Keep the source rows and the claimed report values separate. Treat an absent value as missing, never as zero.

## Workflow

1. Confirm the reporting period, metric, unit, and percentage denominator.
2. Run `scripts/trace_report.py` against a small JSON document containing `source_rows` and `reported` values.
3. If the command exits 2, stop. Use the field path to check the source and rerun with a confirmed value. Never strip characters just to make the total match.
4. Read `summary`, `missing`, and `discrepancies` together. A matching total can still hide a row-level mismatch.
5. Report relevant row identifiers when available and mark the report for human review when inputs are incomplete.

The helper is deterministic and uses only Python's standard library. It checks `sales` and `returns`, computes net sales as `sales - returns`, and compares the report's `total_sales`, `total_returns`, `net_sales`, and optional `growth_pct`. For percentages, provide `previous_rows` when possible. Those rows override a conflicting `reported.previous_net` claim and identify the evidence behind the correction. Without them, the output includes a `verification_limits` note. A zero or missing denominator never produces a guessed percentage.

## Reproduce a false headline

From the skill directory, run the [fictional report](examples/wrong-base.json).

```sh
python3 scripts/trace_report.py examples/wrong-base.json
```

Sales 300 less returns 19 leaves 281. The draft used 200 as its base. Prior net amounts of 130 and 120 imply a base of 250 and growth of 12.4%. Ask whether both periods cover comparable stores and days before sending a correction.

**中文示例**　“这周净销售额 281，增长 40.5%。” 先查上期明细。若两期口径相同，可改为“净销售额从 250 增至 281，增长 12.4%”。保留上期两行编号供复查。

## Check the input before trusting the total

Run `python3 scripts/trace_report.py examples/damaged-amount.json`. The [second row](examples/damaged-amount.json) says `"1__2"`. Removing the underscores would make the draft total of 92 look correct. The checker instead identifies `source_rows[1].sales`, exits 2 and emits no summary. This also applies to returns, previous amounts and reported figures, including growth.

金额里出现下划线时，回查原始单据。脚本会给出字段位置，以退出码 2 停止计算。样例里的 `source_rows[1].sales` 指第二行 L2 的销售额。

## Prepare the rows

Use `total_sales`, `total_returns` and `net_sales` in `reported`. The shorter `sales` and `returns` also work. Optional fields are `previous_net`, `growth_pct` and `currency`. Since 1.2.0, any other key inside `reported` triggers `review` with `unrecognized_fields`. The checker counts these fields without copying the unknown names or values. Confirm the mapping before renaming any column. Keep extra metadata outside `reported`.

`reported` 中遇到无法识别的字段，脚本返回 `review`。例如 `growthPercent` 不会自动映射到 `growth_pct`。请先核对列名和单位，再重跑。

一旦任意明细或汇总提供 `currency`，本期与上期的每条明细都要提供一致的三位英文字母代号。`reported.currency` 可以省略。脚本不换汇，也不能发现所有明细都贴错了同一个标签。

- If any `currency` field is present, include one on each line of `source_rows` and `previous_rows`. An optional `reported.currency` must agree. Use three ASCII letters, compared without regard to case. Missing, invalid or conflicting labels withhold the totals, baseline and growth. See [a mixed-currency example](examples/mixed-currency.json). The helper cannot validate a currency against a registry, convert amounts or detect an incorrect label shared by every row.
- With no currency fields, only arithmetic is checked. Confirm the unit with the data owner.
- Supply one currency and a consistent reporting window per period. Exclude subtotal rows. Keep the original `row_id` for each line. If assigning new IDs, carry any original unique line key as `source_code`. Repeats of either within a period require review. A store identifier shared across days belongs in `store`.
- Supply nonnegative sales and returns separately. Returns can include earlier purchases. Values accept up to two decimal places and magnitude 1 billion. Growth uses percent units rounded half up to two decimals. Supply `growth_pct` only for a growth claim.
- `matched` describes arithmetic under the given inputs. Inspect `verification_limits`. Without prior rows, any supplied baseline remains unverified. Missing or duplicated lines withhold the affected total, and a nonpositive baseline withholds growth. Verify the reporting coverage, export completeness and actual currency separately.
- Exit 0 means the check ran. Read `status` to distinguish `review` from `matched`. Invalid input exits 2.
