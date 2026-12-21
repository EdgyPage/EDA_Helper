# 0.5 build: handoff

Where the 0.5 build stands, for the next agent (any model). Read with the map
(`map.md`), its decisions (`decisions.md`, D01 to D30) and `docs/agents/working-rules.md`.
Written 2026-12-20 when the build paused for a usage limit.

## The state

- **Research is done.** Every research ticket (05, 07, 14 to 18, 27) is resolved; their
  findings are in `research/`. The full report on model cost and stopping rules is
  `research/model-cost-and-search-stopping.md`.
- **Merged on dev:** 01 to 04, 08 to 11, 13, 19, 22, 23, and the user's decisions as tickets.
  The byte check (`tools/byte_check.py`) strips every per-run noise found so far; its records
  are in `.scratch/byte-check/`.
- **Dev is ahead of its upstream by about 70 commits, none pushed.** Pushing is the user's.
  Before a push: the drift review over every commit it sends (`.claude/hooks/drift-reviewer.md`
  is the brief), then `tools/claude_usage.py` and the CI-history refresh, as AGENTS.md says.
- **The version is 0.5.0 (D30, the user's).** The first result-changing ticket to merge raises
  `eda_helper/version.txt` and opens `CHANGES.md`'s 0.5.0 section. None has merged yet.
- **Known local-only failure:** `tests/repo/test_review_output.py` fails while the git-ignored
  `Prototype/feedback` folder exists. The folder is the user's; leave it.
- **The Runtime profile.** The baseline is `runtime-history/2026-12-19-a559956`. A profile on
  04's code ran under heavy load, so it is kept as `research/profile-04-under-load` and is no
  baseline. The version's closing profile must be measured on an idle machine
  (`docs/runtime-growth.md`); `eda_helper/rates.json` is then regenerated from it with
  `runtime_growth --rates`.

## In flight when the build paused

Each has a worktree under `.claude/worktrees/` on branch `build/v05-NN`. If a branch has its
ticket's commit with `Status: resolved`, run its byte check against dev (`tools/byte_check.py
check <dev's tip>` from the worktree, or from dev after merging), merge it with `--no-ff`, and
record the result in the ticket. If not, resume it from the phase its ticket's Comments reach.

- **20** (explore's Unit keys as codes): its last whole suite was running.
- **25** (resampled AUC in whole numbers): implemented, in its tests.
- **50** (the shuffle-test module): implemented, in its tests.
- **28** (a candidate with missing chances): its first build is set aside on `build/v05-28`
  (a `wip` commit). Its scope was widened (see its Comments); rebuild it after 20 merges,
  since both change `steps_explore_models.py` and `suite_models.py`.

## The order to build the rest

Each waits on what's named; never start two tickets that change the same file.

| Ticket | Waits on |
|---|---|
| 28 missing chances (rebuild), 24 later steps read the kept fits, 21 effects' Unit table | 20 |
| 26 importance predicts each row once, 63 Segment tables for the top 5 | 25 |
| 61 importance on 500 resamples | 26 |
| 64 free rounds are free, 66 the readers' wording stops | 28 |
| 35 the kernel SVM's columns capped, then 36 its memory bound | — |
| 65 convergence is the stop | 28, 35 |
| 60 lists by the paired interval | ready (D28) |
| 52 screens as options, then 55 models by Predictor count | 50, 60 |
| 30 kNN's reduction: rewrite first (its Comments), then 54 kNN's refusal | 50 |
| 62 importance where it's read | 61, and 53's classes |
| 51 the Target gate, 53 the rounds and the record, 56 a list per model | the user's decisions below |
| 12 splitting the report modules | its `## Files` to write |

66 ends with the user reviewing a before-and-after table of every changed sentence.

## Waiting on the user

From 27's findings (`research/27-noise-funnel.md`), the maintainer's recommendation in each:

1. **A Predictor list per model family (56, D27's last clause).** Never worse on Confirmation in
   160 samples, better in 7; no extra fits inside the rounds. Recommended: yes.
2. **The rounds' default level (53):** `off`, `gate`, `one` or `shrink`. `one` scores best and
   keeps the most Leads. Recommended: `one`.
3. **What a refused Target shows (51):** "no relation found" alone, or with the baseline and the
   gate's two stand-ins beside it. Recommended: with the evidence.
4. **Leakage** (design ticket 29's tract 7): a Predictor that predicts the Target too well to be
   true. Unresearched. Recommended: a research ticket now, built later.

Then design ticket 29: its tracts 2, 3 and 5 are settled by 18's and 27's numbers (its
Comments); what's left (per-model lists, how the Report shows the three questions of
relevance, leakage) is a grilling session with the user.

## How the build ran

Claude Code ran each ticket through `.claude/workflows/phased-build.js` (tests, implement,
suite and fixes, the two-axis review, the beginner reader, finish), each phase a fresh
builder. AGENTS.md's "Building and reviewing in Codex" gives the same order for Codex. A
ticket's builders change only its `## Files`; anything outside goes to its Comments for the
maintainer, who adds it to Files or answers it before resuming.
