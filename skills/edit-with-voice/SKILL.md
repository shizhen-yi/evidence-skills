---
name: edit-with-voice
description: Review and revise a supplied draft while preserving the author's voice, marking unsupported details, and keeping a reversible change log. Use for self-written articles, notes, and application answers when faithful editing matters. 保留原文口吻、逐句改稿。
metadata:
  version: "1.0.0"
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

## Try a reversible edit

From the skill directory, use a UTF-8 text draft. The bilingual sample has four spans.

```sh
python3 scripts/review_edit.py examples/fictional-bilingual-draft.txt --output review.json
```

In the new JSON, set the second item's `replacement` to `"大概少了 12.5% 的返工，样本我还没跑完。"` and record a reason. Use an empty string only for a deliberate cut. The file contains the draft itself. Keep it private.

```sh
python3 scripts/review_edit.py examples/fictional-bilingual-draft.txt --review review.json --accept 2
```

The result goes to stdout. Keep the original separate. Never redirect back to the input. Each run starts from the original. To undo edit 4 after `--accept 2,4`, run again with `--accept 2`. Use the original to undo all edits. The helper checks the full source hash and every original span, preserves surrounding whitespace, and refuses to overwrite review files. Offsets count Unicode characters. Sentence splitting is approximate, especially with abbreviations. Check boundaries before editing. Warnings on stderr cover number changes and a small list of claim words. They cannot catch lost nuance.

**中文示例**　“可能省了 12.5%，样本还没跑完。” 改成“节省了 12.5%”会删掉试验条件。即使数字完全相同，也应保留原句的分寸。
