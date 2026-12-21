# 0.5 build: handoff

Read with the map (`map.md`), its decisions (`decisions.md`, D01 to D36) and
`docs/agents/working-rules.md`. The build resumed from the 2026-12-20 pause at `91da10e`.
The decisions below supersede the questions at that pause.

## The state

- **Research.** Tickets 05, 07, 14 to 18, 27 and 67 are resolved; their
  findings are in `research/`. The full report on model cost and stopping rules is
  `research/model-cost-and-search-stopping.md`. The [leakage audit](research/67-leakage.md)
  could not tell an early reading from an identical late one. Any Toolbox change is deferred.
- **Merged on dev:** 01 to 04, 08 to 11, 13, 19, 20, 22, 23, 25 and 50, and the user's
  decisions as tickets.
  The byte check (`tools/byte_check.py`) strips every per-run noise found so far; its records
  are in `.scratch/byte-check/`.
- **Dev was 82 commits ahead of its upstream at the pause.** Pushing is the user's.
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

## Resumed work

- **28** on `build/v05-28`. The branch has the widened Comments, the first build and the
  merge of dev at `91da10e`. Regressions now cover plain and searched fits. A fit predicting
  missing chances must leave a readable refusal and let other models finish.
- **21** on `codex/v05-21` takes up the memory cost of Effects' Unit table.
- **67** finished on `research/67-leakage` at `8792635`. Only its findings and ticket
  came to dev. Never merge the research branch.

Open from 50: 66's Comments record a first-hand check of the three sources. Apply the
corrections to the shuffle test's guide and wording, then update the source status before
any export. The user reviews every changed sentence in 66.

## The order to build the rest

Each waits on what's named; never start two tickets that change the same file.

| Ticket | Waits on |
|---|---|
| 28 missing chances (rebuild), 24 later steps read the kept fits, 21 effects' Unit table | ready |
| 26 importance predicts each row once, 63 Segment tables for the top 5 | ready |
| 61 importance on 500 resamples | 26 |
| 64 free rounds are free, 66 the readers' wording stops | 28 |
| 35 the kernel SVM's columns capped, then 36 its memory bound | — |
| 65 convergence is the stop | 28, 35 |
| 60 lists by the paired interval | ready (D28) |
| 52 screens as options, then 55 models by Predictor count | 52 after 60, 55 after 53 |
| 30 kNN's reduction as a competing list, then 54 kNN's refusal | 60 |
| 62 importance where it's read | 61, and 53's classes |
| 51 the Target gate, 53 the rounds and the record, 56 a list per Family | 51 ready, 53 after 51 and 52, 56 after 53 and 60 |
| 12 splitting the report modules | ready, coordinate with other Report edits |

66 ends with the user reviewing a before-and-after table of every changed sentence.

## Decisions at resumption

Design ticket 29 is resolved. See D31 to D36. Default to one cycle, show the gate's
scores and shuffle evidence, and give a linked table per Target in Model selection.
Every unpinned model in a Family shares one Predictor list, even if individual models
prefer different lists. Compare the best fit on each list with the best full-list fit.
Keep full on a tie. The user reviews 66's wording and any later leakage implementation.

## How the build ran

Claude Code ran each ticket through `.claude/workflows/phased-build.js` (tests, implement,
suite and fixes, the two-axis review, the beginner reader, finish), each phase a fresh
builder. AGENTS.md's "Building and reviewing in Codex" gives the same order for Codex. A
ticket's builders change only its `## Files`; anything outside goes to its Comments for the
maintainer, who adds it to Files or answers it before resuming.
