---
name: interview-evidence
description: Review a candidate's own interview answers against their transcript, distinguish individual work from team results, and ask for missing evidence before polishing an answer. Locate a proposed quotation by speaker and turn before citing it. 面试复盘、访谈引语定位、追问与回答改写。
metadata:
  version: "1.1.1"
---

# Interview evidence

Work in the speaker's language. Start with their supplied answers, with one stable ID per question. If the speaker gives no transcript, request the relevant excerpt. For private data, a short redacted passage is usually enough.

1. Split each answer into small claims. Quote the exact words for each, keeping the subject, negatives, baseline and any conditional phrasing. Tag excerpts `own-work`, `team-result`, `metric`, `hypothesis` or `context`. Record missing support explicitly. A question or an interviewer’s example is not the speaker's answer.
2. Check excerpts against their own answers. With structured inputs, run the helper below. Resolve repeated quotes with a longer excerpt. Read the surrounding sentence even on an exact match. For “I didn't lead the trial”, locating “lead the trial” does not show leadership.
3. Show the speaker the source ID, excerpt and what it permits them to say. Ask the highest-value unanswered question first, such as what they personally changed or which period a number covers. Skip prompts the transcript already answers.
4. Offer a speakable first-person revision. Keep team outcomes with the team, plans in the future and uncertain effects qualified. Keep unverified improvements out of the draft and in a separate follow-up. Avoid scoring the person.

## Check the transcript separately

A quote can match a draft that was wrong to begin with. When a transcript is available, use it as a separate source. Keep the proposed quotes unchanged, including suspected mistakes. Use redacted copies and non-sensitive IDs. Do not reconstruct missing turns from a summary.

```sh
python3 scripts/locate.py examples/turns.json examples/quotes.json
```

The fictional run exits 1. Three of six proposed quotes have a unique location.

| ID | Result | What to do |
| --- | --- | --- |
| Q1 | `located` in T01 | Read the turn. Ari made the checklist. |
| Q2 | `absent` | Leave this quote unverified. Removing “not” reversed what Ari said. |
| Q3 | `mismatch` | Lee did not say the quoted line in this transcript. Recheck attribution. |
| Q4 | `ambiguous` | Two people used the same words. Ask which speaker was meant. |
| Q5 | `located` inside T04 | Read the full turn. “We did not ship the patch.” Reject an affirmative reading. |
| Q6 | `located` in T05 | Keep “might” and “next week”. This is a possibility. |

Open every cited turn and read the surrounding exchange. Confirm the speaker, negatives, time and conditions. A whole turn can also be hypothetical. Report how many quotes were located, and list context concerns separately. For unresolved passages use `[UNVERIFIED]` and keep them out of stakeholder quotes. Do not silently modify the quote to get a match.

- Use UTF-8 JSON. [Transcript](examples/turns.json) contains `turns` with `id`, `speaker` and `text`. [Proposals](examples/quotes.json) contains `checks` with `id`, `quote` and optional `speaker` and `turn_id`. Keep each ID unique in its own file. Use 1–64 ASCII letters, digits, underscores or hyphens, with periods allowed after the first character. Labels are case sensitive.
- Matching is literal within a turn, including punctuation, spaces and capitalization. Filters must all agree. A match elsewhere with none in scope gives `mismatch`. Multiple occurrences in scope give `ambiguous`. No matches anywhere gives `absent`. A paraphrase, typo or transcription difference can all cause a miss.
- Output contains counts, IDs, statuses and zero-based Unicode character offsets with an exclusive end. Slice the original turn with `text[start:end]`. `whole_turn` is a length and position check. Transcript text, quote text and speaker names stay out of the result. IDs you choose are visible.
- Exit 0 means each quote has one location, 1 means some need locating, 2 means invalid input or a file error. This script reads local files and makes no model calls.

**中文**　Q5 可以定位到 T04 的第 11 到第 25 个字符（从 0 计，右端不含）。回读整句才会看到 “not”。Q6 也能命中，但只是下周的可能计划。把定位数和可引用的判断分开记录。未找到、说话人对不上或重复出现时，保留待核标记，请勿悄悄改写成能匹配的句子。

## Check excerpts inside an answer

Use this earlier pass for the answer itself. It has no independent transcript input.

From this directory, try the [fictional interview](examples/demo.json). Use `--lang zh` for Chinese follow-ups.

```sh
python3 scripts/review.py examples/demo.json
```

Supply `items` with string `id` and `answer`, and an optional `evidence` list of `kind` and `text`. Use an empty text for a missing metric. The helper reports exact matches as zero-based, end-exclusive Unicode spans within the original answer. It marks repeated or missing text and flags some English and Chinese conditionals. The supplied labels and keyword hints still need interpretation. The agent writes the revision.

**示例**　“我做了分诊表，团队更早发现了重复工单。” 可保留这两件事。追问“更早是怎么比较的？” 在拿到证据前，不给个人补上效率提升百分比。

### Does “ship in May” describe a result?

Run this pair in the Skill directory. Both excerpts have the same words.

```sh
python3 scripts/review.py examples/may.json
```

In “I **did** ship in May”, the helper locates the excerpt. In “I **may** ship in May”, it flags `hypothesis` and leaves ownership `unknown`. Read the sentence before crediting a result. This cue uses lowercase `may`. Capitalized `May` can be a month or name. Spelling and context can defeat a word check.

**中文**　两条原话都能找到“五月上线”。“我可能在五月上线”仍需追问实际进度。脚本会检查引文所在句中的“可能”“或许”“预计”等提示词。它保留原文位置，遇到这些提示时先把归属记为待核实。用 `--lang zh` 查看中文追问。
