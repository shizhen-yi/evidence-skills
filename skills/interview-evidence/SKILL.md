---
name: interview-evidence
description: Review a candidate's own interview answers against their transcript, distinguish individual work from team results, and ask for missing evidence before polishing an answer. 面试复盘、追问与回答改写。
metadata:
  version: "1.0.0"
---

# Interview evidence

Work in the speaker's language. Start with their supplied answers, with one stable ID per question. If the speaker gives no transcript, request the relevant excerpt. For private data, a short redacted passage is usually enough.

1. Split each answer into small claims. Quote the exact words for each, keeping the subject, negatives, baseline and any conditional phrasing. Tag excerpts `own-work`, `team-result`, `metric`, `hypothesis` or `context`. Record missing support explicitly. A question or an interviewer’s example is not the speaker's answer.
2. Check excerpts against their own answers. With structured inputs, run the helper below. Resolve repeated quotes with a longer excerpt. Read the surrounding sentence even on an exact match. For “I didn't lead the trial”, locating “lead the trial” does not show leadership.
3. Show the speaker the source ID, excerpt and what it permits them to say. Ask the highest-value unanswered question first, such as what they personally changed or which period a number covers. Skip prompts the transcript already answers.
4. Offer a speakable first-person revision. Keep team outcomes with the team, plans in the future and uncertain effects qualified. Keep unverified improvements out of the draft and in a separate follow-up. Avoid scoring the person.

## Check the excerpts

From this directory, try the [fictional interview](examples/demo.json). Use `--lang zh` for Chinese follow-ups.

```sh
python3 scripts/review.py examples/demo.json
```

Supply `items` with string `id` and `answer`, and an optional `evidence` list of `kind` and `text`. Use an empty text for a missing metric. The helper reports exact matches as zero-based, end-exclusive Unicode spans within the original answer. It marks repeated or missing text and flags some English and Chinese conditionals. The supplied labels and keyword hints still need interpretation. The agent writes the revision.

**示例**　“我做了分诊表，团队更早发现了重复工单。” 可保留这两件事。追问“更早是怎么比较的？” 在拿到证据前，不给个人补上效率提升百分比。
