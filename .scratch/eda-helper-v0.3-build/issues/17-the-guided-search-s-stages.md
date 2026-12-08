# The guided search's stages

Type: task
Status: resolved
Blocked by: 01, 02, 05

Blocked by 05 for `checkpoints.py`.

## What to build

D25 Q1 to Q3 and Q6: the one engine behind `suite.search`, in `search.py`. It warns and never
refuses.

- **The stages, in order** (Q2), each reading the columns the one before it chose: missing
  values, rote features, interactions, Predictors, class balance, then models and settings,
  which it hands to the halving (23). The caller (38) gives each stage its options, so the
  engine imports no feature module.
- **The stand-ins** (Q3): straight-line models (the GLMs, the SVMs, kNN, naive Bayes, LDA and
  QDA; reading R11) use the Target type's explanatory model (OLS, Logit, multinomial Logit,
  ordered Logit or Poisson); trees (trees, forests, boosting) use histogram gradient boosting
  with 100 trees of depth 6. Each stage is scored on a 50,000-row Training sample against the
  full Validation part, with an interval; each stand-in picks its family's choice, the two may
  differ, and the choice is frozen.
- **The runner-up check** (Q3): afterwards the 3 best models check the runner-up of stages 3
  and 4 once with themselves (2 fits each); a change is kept only if its interval leaves out 0.
- **`suite.pin`** (Q1): a pinned model skips every stage.
- **Checkpoints inside the step** (Q6): each stage's options, scores and choice are a
  Checkpoint, matched by fingerprint as v1's steps are; a stopped search resumes at the first
  unfinished stage, keeping every fit already made; a changed Run file entry starts again from
  the first stage it feeds; the time already spent is kept for the budget (36). The runner is
  unchanged: the step reads its own stage Checkpoints.

## Files

- `eda_helper/search.py`, `eda_helper/checkpoints.py` (Checkpoints inside a step)
- `tests/toolbox/test_search.py` (new), `tests/toolbox/test_checkpoints.py`
- `docs/guide/guided-search.md` (new)

## Implements

D25 Q1, Q2, Q3, Q6; D01 Q31.

## Done when

- On planted stages, each stand-in picks the planted best option, and a later stage reads the
  earlier choice.
- Stopped after stage 3 and resumed, the search gives the same result without refitting stages
  1 to 3; a changed entry restarts at the stage it feeds.
- A pinned model is fitted once, at its pinned choices.
- Scaling along options and along rows; memory flat as options double.
- The guide entry: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
- **Tests phase.** `tests/toolbox/test_search.py` exercises `search.run_search` with synthetic
  callbacks and existing portable Checkpoints. The caller supplies each model's library family,
  stage options, the Training and Validation row positions, and callbacks for stage scoring,
  halving, pinned fitting and the runner-up fits. A smaller stage score wins. The paired interval
  measures improvement, so a runner-up is kept when the lower endpoint is strictly above zero.
  Unchanged stage fingerprints keep completed fits after an interruption before or within stage 4.
  An input edit starts at its own stage even when its option IDs stay the same. The named
  controlled search baseline times one stage with both stand-ins and no disk writes, at Training
  sizes 250,000 and 500,000 with 83,333 and 166,666 full Validation rows. The fit counts and
  Training caps are checked separately, and a second check grows options from eight to sixteen.

- **Implementation.** The Models step's Checkpoints keep each Target's search in its own
  scope. A stage saves each fit's score, interval and elapsed seconds as the fit returns,
  then saves its options, trials, choices and total elapsed seconds when the stage finishes.
  Pinned fits and runner-up fits also save their results and elapsed seconds. Halving owns
  its rung Checkpoints. Wiring supplies the distinct Target scope, the fingerprint of shared
  inputs, and the JSON values specific to each stage. It also supplies the fit callbacks,
  including how each option changes the columns and how to score a fit. Fit callbacks can
  return no score, which warns and leaves that option out of selection.
- **Performance reproduction.** Run `.venv/Scripts/python -B -m pytest --full -n 0 -rP
  tests/toolbox/test_search.py`. In the controlled search baseline, eight options across two
  stand-ins take 16 fits at either row count. The Training sample is 50,000 rows per fit.
  Each fit reads the full Validation part, 83,333 rows at the smaller input and 166,666 at
  the larger one. Sixteen options take 32 fits at the smaller row count, with the same row
  counts per fit. The baseline reads the row arrays without fitting models, resampling
  intervals or writing Checkpoints. The array inputs are built before measuring the search.
  The scoped full run with the standards checks passed 67 tests and measured 1.50× runtime
  growth across the row sizes and 1.60× across the option counts. With the same baseline,
  `tracemalloc` showed about 2.29 MiB at 250,000 Training rows with either option count,
  and 4.20 MiB at 500,000 Training rows with eight options. That allocation includes the
  shared Training sample draw and the small result records.
- **Review fixes.** Edits to a stage with no search options still invalidate later stages.
  A runner-up callback receives its own dictionaries for choices and settings, so a failed or
  rejected fit leaves the current candidate intact. One Checkpoint routine now reads or times
  and writes each fit, with each caller responsible for the fields it saves. Runner-up selection
  keeps one best position per model, ordered by the furthest rung reached and then loss, with
  the halving order breaking exact ties. The appended tests keep the tests-phase cases intact.
  They cover both regressions, an interruption during the runner-up checks and another during
  pinned fitting, and an accepted interaction carrying forward into the Predictor check.
- **Checkpoint write baseline.** The scoped search tests count the real Checkpoint writes for one
  stage with two stand-ins, 100 Training rows and 33 Validation rows. Eight options write 16 fit
  Checkpoints and one stage summary, for 34 files totaling 9,956 bytes. Sixteen options double
  the fits and write one stage summary, for 66 files totaling 19,494 bytes. Replaying either run
  writes zero files. The byte totals vary slightly with the stored elapsed times.
- **Runner-up selection baseline.** Four fixed models share 1,024 and then 2,048 candidates,
  prepared before timing. The single interactions stage has two options and takes four stand-in
  fits. Both sizes run three runner-up checks. Runtime grew 1.23× and peak traced allocations
  went from 17,528 to 26,840 bytes, including the returned list with one reference per candidate.
  The baseline uses synthetic fits and no Checkpoint writes. In the same scoped full run with
  repository guards, all 267 tests passed. The original row and option baselines measured 1.44×
  and 1.18× runtime growth respectively, with traced allocation totals of about 2.29 MiB at
  250,000 Training rows for either option count and 4.20 MiB at 500,000 rows with eight options.
- **Beginner reader.** See the [reader report](../reports/17-beginner-reader.md). The Guide
  distinguishes the two Validation intervals, describes selection across halving rounds,
  explains which edits restart a search, and identifies the step's future Workflow use.
- **Finish checks.** The ordinary suite passed 6,380 tests with three environment skips.
  A serial scoped `--full` run passed 543 Search, Checkpoint, Guide, and one-way checks.
  On the controlled workloads above, doubling row counts took 1.38× as long, doubling
  options took 1.33×, and doubling prepared candidates took 1.50×. The Checkpoint replay
  wrote no files. The original 371 tests-phase lines were unchanged. Ruff and
  `git diff --check` passed.

### Rows for the one-function table

| Choice | The one way |
| --- | --- |
| The Guided search's stages and runner-up checks | `search.run_search` |
| A Checkpoint for work inside a step | `checkpoints.write_nested_checkpoint` and `checkpoints.nested_result` |

### For CHANGES.md

The guided search carries the best choices for each stand-in through fills, rote features,
interactions, Predictors and class balance before it compares model settings. Completed fits
are saved as the search goes, so an interrupted run can resume within a stage.
