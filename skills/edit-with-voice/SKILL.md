---
name: edit-with-voice
description: Review and revise a supplied draft while preserving the author's voice, marking unsupported details, and keeping a reversible change log. Use for self-written articles, notes, and application answers when faithful editing matters. 保留原文口吻、逐句改稿。
metadata:
  version: "1.3.0"
---

# Edit with voice

Use this skill when the author wants clearer writing without losing their habitual wording, perspective, or uncertainty. Leave locked quotations intact.

## Workflow

1. Read the complete draft and infer the reader from context. Ask only if the answer would change a material edit.
2. Split the draft into sentences. For each sentence, label the edit as `keep`, `clarify`, `cut`, or `verify`.
3. Preserve concrete first-person details, hedges, colloquialisms, and deliberate rhythm unless the author asks for a different register. Do not invent events, metrics, credentials, or motives.
4. For each `clarify` or `cut`, record the original sentence, replacement or reason, and confidence. A reviewer must be able to restore the original from the record.
5. Produce three sections: `Edited draft`, `Change log`, and `Open questions`. Keep unverifiable claims in `Open questions` instead of silently strengthening them.
6. Before delivery, compare the edited draft with the original. Check that every changed sentence has a log entry and that no new proper noun, number, date, or achievement appeared without an explicit source.

## Voice cues

- Keep first-person ownership and ordinary spoken connectors when they sound intentional.
- Replace vague repetition only when the replacement uses words already supported by the draft.
- Mark missing context with `[待补事实]` or `[fact to verify]` rather than guessing.
- Check changes to uncertainty separately. “About 12.5% so far” and “12.5%” can share all digits yet make different claims.

## Preview before accepting

From this directory with Python 3.9+, try a fictional edit that drops “about” and “大约”. The percentage stays the same.

```sh
python3 scripts/review_edit.py examples/fictional-bilingual-draft.txt --review examples/proposed.json --preview 2,4
```

Both sentences return `qualifiers-changed`. Exit 1 means review the wording. Keep both originals here. The sample run is unfinished.

- Preview reads the same source and review as `--accept`. It prints only selected IDs and warning codes as JSON, in source order. Exit 0 means no listed change was detected. Exit 2 means invalid input or a file error.
- `numbers-changed` compares digits, signs and common percentage forms. `qualifiers-changed` compares common estimates, bounds and time cues around figures. Some equivalents like “roughly” and “about” share a group. `new-claim-word` checks a small vocabulary.
- Read each sentence against its source even with exit 0. Negation, unrecognized currencies, ownership, missing context and many time changes can escape these checks. The helper does not verify facts.
- Confirm the specific replacements with the author before applying. If the review changes, preview again. `--accept` prints warnings to stderr but still applies those edits. It does not require a preview or remember earlier approvals.

**中文**　预检第 2 和第 4 句，都会提示 `qualifiers-changed`。短句删掉了“大约”，原稿还说样本没跑完。保留原句，或者先找作者确认。退出码 1 表示需要复核，0 也可能漏掉语义变化，2 表示输入或文件有问题。

## Which amount is in euros?

Compare the fictional deposit and balance. The two drafts use the same codes and the same figures. The proposed edit swaps the currencies.

```sh
python3 scripts/review_edit.py examples/currency-swap.txt --review examples/currency-swap.json --preview 1,2
```

Both sentences return `currency-changed` with exit code 1. Check the invoice before accepting either edit. The warning does not block an explicit `--accept`.

- Compare labels next to amounts in reading order. `5 USD`, `USD 5` and `5 美元` agree. `€5` and `5 EUR` agree. A bare `$` or `¥` does not identify a country.
- Supported codes include USD, EUR, CNY, GBP, JPY, HKD, CAD and AUD. The [alias list](scripts/review_edit.py) includes common Chinese names. Other currencies, distant labels, ranges and labels between two figures need a human check. Percentage figures are skipped. Nothing is converted.
- Put only the replacement for the selected sentence in each item. Pasting two sentences into one item also keeps the untouched second sentence.

**中文**　两版都有 40 和 90，也都有美元和欧元。建议稿把订金和尾款的币种对调了。请逐笔对照原单。脚本不换算汇率，也不会把单独的 `¥` 当作特定国家的货币。每一项修改只填对应句子。

## Check the decimal point

One dot turns `5%` into `.5%`. In this fictional edit the proposed fee is one tenth of the original. Compare both language versions from this directory.

```sh
python3 scripts/review_edit.py examples/one-dot.txt --review examples/one-dot.json --preview 1,2
```

Both IDs return `numbers-changed` and exit code 1. Check the source before accepting either change. The helper treats `.5%`, `0.5%` and `0.5 percent` alike. It preserves the distinction between `±`, `+` and `−`. Precision, grouping and range notation can still trigger a warning.

**中文**　原稿写 5%，建议稿写 .5%，费率只剩原来的十分之一。两句都会触发数字变动提醒。脚本无法替你判断哪个数字属实。

If a saved review split a decimal into two sentences, the old IDs no longer match. Create a new review from the unchanged draft and recheck each selection. Keep the previous file until you have reconciled your edits.

## Try a reversible edit

From the skill directory, use a UTF-8 text draft. The bilingual sample has four spans.

```sh
python3 scripts/review_edit.py examples/fictional-bilingual-draft.txt --output review.json
```

In the new JSON, set the second item's `replacement` to `"大概少了 12.5% 的返工，样本我还没跑完。"` and record a reason. Use an empty string only for a deliberate cut. The file contains the draft itself. Keep it private.

```sh
python3 scripts/review_edit.py examples/fictional-bilingual-draft.txt --review review.json --accept 2
```

The result goes to stdout. Keep the original separate. Never redirect back to the input. Each run starts from the original. To undo edit 4 after `--accept 2,4`, run again with `--accept 2`. Use the original to undo all edits. The helper checks the full source hash and every original span, preserves surrounding whitespace, and refuses to overwrite review files. Offsets count Unicode characters. Sentence splitting is approximate, especially with abbreviations. Check boundaries before editing. Never interpret silence as approval.

**中文示例**　“可能省了 12.5%，样本还没跑完。” 改成“节省了 12.5%”会删掉试验条件。即使数字完全相同，也应保留原句的分寸。
