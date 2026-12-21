# 0.5 build: handoff

Read with the map (`map.md`), its decisions (`decisions.md`, D01 to D36) and
`docs/agents/working-rules.md`. The build resumed from the 2026-12-20 pause at `91da10e`.
The decisions below supersede the questions at that pause.

## The state

- **Research.** Tickets 05, 07, 14 to 18, 27 and 67 are resolved; their
  findings are in `research/`. The full report on model cost and stopping rules is
  `research/model-cost-and-search-stopping.md`. The [leakage audit](research/67-leakage.md)
  could not tell an early reading from an identical late one. Any Toolbox change is deferred.
- **Merged on dev:** 01 to 04, 08 to 11, 13, 19 to 23, 25, 26, 28, 50 and 63, and the user's
  decisions as tickets.
  The byte check (`tools/byte_check.py`) strips every per-run noise found so far; its records
  are in `.scratch/byte-check/`.
- **Dev was 82 commits ahead of its upstream at the pause.** Pushing is the user's.
  Before a push: the drift review over every commit it sends (`.claude/hooks/drift-reviewer.md`
  is the brief), then `tools/claude_usage.py` and the CI-history refresh, as AGENTS.md says.
- **The version is 0.5.0 (D30, the user's).** Ticket 63 raised `eda_helper/version.txt`,
  updated the Copilot headings and opened the 0.5.0 section in `CHANGES.md`.
- **Known local-only failure:** `tests/repo/test_review_output.py` fails while the git-ignored
  `Prototype/feedback` folder exists. The folder is the user's; leave it.
- **The Runtime profile.** The baseline is `runtime-history/2026-12-19-a559956`. A profile on
  04's code ran under heavy load, so it is kept as `research/profile-04-under-load` and is no
  baseline. The version's closing profile must be measured on an idle machine
  (`docs/runtime-growth.md`); `eda_helper/rates.json` is then regenerated from it with
  `runtime_growth --rates`. The post-26 profile at `058058f` is owed. After the tests
  stopped, two CPU checks averaged 57% and 75%. Wait for an idle window.

## Resumed work

- **28** merged in `eed7dd0`. A plain or searched fit predicting missing chances leaves a
  readable refusal and other models finish. An explicitly refused candidate loses its
  earlier score. [All 1,964 files matched](../byte-check/91da10e-38d109c.md).
- **21** merged in `a4544e1`. No Effects step exceeds 235.9 bytes per additional Unit.
  [All 1,964 files matched](../byte-check/91da10e-15fbfc9.md). The shared walk comparison
  checks each Report's own timing record, preserving the measured step times on a rebuild.
- **63** merged in `4bc0716`. Each Validation Leaderboard supplies up to five models
  for Segment tables. [All 111 differences](../byte-check/eed7dd0-26a45ca.md) are
  explained in [the ticket](issues/63-segment-tables-for-the-top-five.md). The example
  kept all five Leaderboards and all 21 retained tables byte for byte. Four related
  guide entries are listed in 66.
- **26** merged in `058058f`. Reuse a prediction across shuffles only for fits tested
  to keep the same bytes. Brute-force kNN with ties changed a point estimate. At eight
  classes and above, boosting and naive Bayes can change their probabilities with the
  batch. All three keep the old batches in these cases. [All 1,930 files matched](../byte-check/4bc0716-ba1004a.md).
- **67** finished on `research/67-leakage` at `8792635`. Only its findings and ticket
  came to dev. Never merge the research branch.

Open from 50: 66's Comments record a first-hand check of the three sources. Apply the
corrections to the shuffle test's guide and wording, then update the source status before
any export. The user reviews every changed sentence in 66.

## The order to build the rest

Each waits on what's named; never start two tickets that change the same file.

| Ticket | Waits on |
|---|---|
| 24 later steps read the kept fits | ready |
| 61 importance on 500 resamples | ready |
| 64 free rounds are free | ready |
| 66 the readers' wording stops and guide corrections | ready, after 24 releases `run.py` |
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
