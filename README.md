# Evidence Skills

**The weekly report says net sales grew 40.5%. The total is right. Where did the extra growth come from?**

[Try the examples →](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/) · [中文说明](README.zh-CN.md) · [Run locally](#run-the-examples)

![Net sales were 281. The draft used 200 for the prior week. The two rows add up to 250, so growth is 12.4%.](docs/report-en.svg)

Three independent Agent Skills for reviewing work before you send it. Each pairs short instructions with a local Python helper and a fictional example. You decide whether the evidence supports the wording.

## Choose one

Unzip a single download into its own folder, or [use it with an agent](#use-a-skill-with-an-agent).

**[Trace a weekly report](skills/trace-weekly-report/SKILL.md)** · [Download ZIP](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/trace-weekly-report.zip)<br>
Recalculate totals from both periods. If the same transaction ID appears twice in one period, the helper lists the affected rows and withholds the rate. Check that the stores and dates are comparable. [Would you accept 92?](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/#amount)

> Check this week's draft against both exports. Show me the rows that would change the headline.

**[Review an interview](skills/interview-evidence/SKILL.md)** · [Download ZIP](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/interview-evidence.zip)<br>
“I made a triage sheet” and “the team found duplicates sooner” are separate claims. Locate the exact excerpts, keep plans in the future and ask for the missing measure.

> Help me rehearse this answer. Separate my work from the team's result and ask one follow-up.

**[Edit with voice](skills/edit-with-voice/SKILL.md)** · [Download ZIP](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/edit-with-voice.zip)<br>
“About 12.5% so far” can become “12.5%” without changing a digit. Select edits by sentence ID and rebuild from the unchanged original. The percentage is fictional. Check the qualifier yourself.

> Tighten this draft. Keep my uncertainty and give me the original for each sentence you change.

### Did the patch ship?

[Read the interview turn](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/#quote). In the unzipped interview Skill folder, run this with Python 3.9+.

```sh
python3 scripts/locate.py examples/turns.json examples/quotes.json
```

Expect 3 of 6 quotes located and exit 1 for the unresolved three. Q5 finds “ship the patch” inside T04. Read the full turn before citing it. “We did **not** ship the patch.” Q6 is a plan. [Inspect each result and try your own files](skills/interview-evidence/SKILL.md#check-the-transcript-separately).

### What changed between “did” and “may”?

[Compare two interview answers](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/#may). Both contain “ship in May”. Only one speaker describes a shipment that happened. From the unzipped interview Skill, try the English and Chinese pairs.

```sh
python3 scripts/review.py examples/may.json
```

Look at `en-2` and `zh-2`. The helper finds the words and flags a possible plan. Ask what shipped before giving credit. [How the cue works](skills/interview-evidence/SKILL.md#does-ship-in-may-describe-a-result)

### Which payment is in euros?

[Check the proposed edit](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/#currency). The source says **Deposit USD 40, balance EUR 90.** The edit says **Deposit EUR 40, balance USD 90.** Checking a list of numbers or a set of currencies misses the swap.

Run the preview from the unzipped `edit-with-voice` folder.

```sh
python3 scripts/review_edit.py examples/currency-swap.txt --review examples/currency-swap.json --preview 1,2
```

Both lines flag `currency-changed`. The script compares labels beside each figure. It leaves the invoice check and the decision to you. A bare `$` does not establish USD. [See coverage and limits](skills/edit-with-voice/SKILL.md#which-amount-is-in-euros).

### One dot, a tenfold difference

[Compare the fee in both drafts](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/#decimal). The original says `5%`. The proposed edit says `.5%`. On a fictional invoice of $1,000, that takes the fee from $50 to $5. Run the preview from the unzipped `edit-with-voice` folder.

```sh
python3 scripts/review_edit.py examples/one-dot.txt --review examples/one-dot.json --preview 1,2
```

Both lines return `numbers-changed` with exit code 1. A change from `.5%` to `0.5%` keeps the same value. The helper leaves the decision to you. If a saved review split a decimal, regenerate it from the original and recheck your sentence IDs.

### Try an edit that goes too far

[Read the two versions online](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/#edit). With Python 3.9+, run just the last line in the unzipped Skill folder. For a Codex project install, start in an empty project with Node.js, Git and Python 3.9+.

```sh
DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 npx skills@1.11.0 add shizhen-yi/evidence-skills --skill edit-with-voice --project --agent codex --copy
cd .agents/skills/edit-with-voice
python3 scripts/review_edit.py examples/fictional-bilingual-draft.txt --review examples/proposed.json --preview 2,4
```

Expect `qualifiers-changed` on sentences 2 and 4 and exit code 1. The draft stays untouched. Switching to `--accept 2` prints the draft with just edit 2 applied, even if a warning appears. Here I would keep both originals. The sample run is unfinished, and a script cannot judge whether a claim is justified. [Select or undo edits](skills/edit-with-voice/SKILL.md#try-a-reversible-edit).

The command pins the installer and fetches the current Skill. Inspect the prompts before confirming. Installation writes `skills-lock.json` and may overwrite a same-name Skill. Keep real review files private. They include the draft.

Two limits to watch for. Changing “in week 3” to “ended in week 3” can slip through. Spelling a number out (5 → five) can trigger a warning.

## Run the examples

With Python 3.9+ and Git, run these commands in a new working directory.

```sh
git clone https://github.com/shizhen-yi/evidence-skills.git
cd evidence-skills
python3 tools/replay.py
python3 -m unittest discover -s tests
```

After download, the helpers run offline with the standard library. They need no API key or model. Replay copies the three Skills into a temporary directory, runs their scripts and checks the results.

```text
Weekly report    Net 281  |  prior 200 -> 250  |  growth 40.5% -> 12.4%
Currency labels  L1 and L2 disagree  |  totals and growth withheld
Damaged amount   Check L2 sales  |  exit 2, no totals
Interview        I made a triage sheet  |  team spotted duplicates sooner  |  no metric
Draft            Applied #2 only  |  skipped #4  |  original unchanged
```

To inspect the weekly report, run this from the repository root.

```sh
cd skills/trace-weekly-report
python3 scripts/trace_report.py examples/wrong-base.json
```

The [input](skills/trace-weekly-report/examples/wrong-base.json) subtracts returns of 19 from sales of 300. The prior rows net 130 and 120. The checker reports `review` and names both rows. With only a claimed baseline it can check arithmetic, but cannot confirm the baseline itself.

### Would you sign off on USD 100?

[Try the second report](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/#total) or run the [two-row example](skills/trace-weekly-report/examples/mixed-currency.json) from the same Skill directory.

```sh
python3 scripts/trace_report.py examples/mixed-currency.json
```

L1 records USD 80. L2 records EUR 20. The draft adds them to USD 100 and claims 25% growth. Look for `review` and `currency_mixed`. Both row IDs appear. Totals, the baseline and growth stay blank until you reconcile the currencies.

The helper compares labels without converting money. With no labels at all, it checks arithmetic only. [See the input rules](skills/trace-weekly-report/SKILL.md#prepare-the-rows).

### Would you accept a total of 92?

The first row says `80`. The second says `"1__2"`. Delete the underscores and the numbers add up to the draft total. What did the store actually sell?

From `skills/trace-weekly-report`, run the [two-row example](skills/trace-weekly-report/examples/damaged-amount.json).

```sh
python3 scripts/trace_report.py examples/damaged-amount.json
```

Expect exit code 2. The error points to `source_rows[1].sales` on L2. Check the original record before rerunning. The script leaves the total blank.

In 1.2.0, extra fields inside `reported` also flag the draft for review. For example, `growthPercent` could use a different unit than `growth_pct`. Confirm the mapping and keep metadata outside `reported`.

## Use a Skill with an agent

Copy one complete folder from [skills](skills) into your agent's Skill directory, or unpack one ZIP into a new folder named after the Skill. Keep `SKILL.md` at the top of that folder. For Codex, an example path is `~/.codex/skills/trace-weekly-report/SKILL.md`. Keep existing installations separate. Start a new session and try `$trace-weekly-report` with the fictional JSON first.

The agent interprets the source and writes the response. Review the instructions and your agent’s data settings before using private material. The helpers read only the inputs you supply. Review logs can contain the full original text.

[MIT license](LICENSE) · [ZIP checksums](docs/SHA256SUMS.txt) · Packages built with [Skillpack](https://github.com/shizhen-yi/skillpack).
