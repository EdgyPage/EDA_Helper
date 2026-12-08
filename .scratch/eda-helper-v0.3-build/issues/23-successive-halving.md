# Successive halving

Type: task
Status: resolved
Blocked by: 17, G20

## What to build

D25 Q4, as Q5's answer changed it: the search's stage 6, in `halving.py`, the Toolbox's own,
not scikit-learn's.

- **The candidates**: every model the run may fit, each at points of its settings' vetted
  ranges (v02b-32), drawn as G20 settles.
- **The rungs**: every candidate fitted on 25,000 Training rows; the best third go on to
  75,000 rows; the best third of those to 200,000 (the cap). Each rung is scored on a
  50,000-row Validation sample, the last on the full Validation part.
- **The budget guides, never blocks** (Q4, Q5): a candidate whose fit at 200,000 rows would
  take more than the budget has left is fitted, with a warning naming it; it is not dropped.
- **Checkpoints** (Q6): each rung is a Checkpoint (17's); a stopped halving resumes at the
  unfinished rung, keeping every fit already made.
- **Every candidate** returned as 02's record, for the leaderboard (38).

## Files

- `eda_helper/halving.py`
- `tests/toolbox/test_halving.py` (new)
- `docs/guide/successive-halving.md` (new)

## Implements

D25 Q4, Q5, Q6.

## Done when

- On planted candidates, the planted best reaches the last rung; each rung keeps a third.
- Stopped mid-rung and resumed, no finished fit is made again.
- An over-budget candidate is fitted with its warning.
- Scaling along candidates and along rows; memory flat as candidates double.
- The guide entry: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
- **G20 decision** (user, 2026-12-07). Include one default configuration for every eligible model. Draw as many additional unique candidates within the vetted ranges as the first-rung allowance covers. Use seeded random draws, on a log scale when a numeric range has positive bounds and its upper bound is at least ten times its lower bound. Draw on the ordinary vetted scale for other ranges.
- Tests phase through `halving.candidates_of` and `halving.run_halving`. The planner receives model families, frozen choices and each first-rung fit's stated cost. Tests cover defaults, budget admission, valid and distinct settings, seeded draws, and the scale at the tenfold boundary and at a zero lower bound. The runner receives `HalvingCandidate` descriptions, Training and Validation row positions, optional Unit codes indexed by row position, and fit and stated-cost callbacks. Tests hold whole-Unit nested samples, matched Validation losses and intervals, survivor records, final-rung overrun warnings, and replay and invalidation with the on-disk Models Checkpoint. Work counts exercise 125,000 to 250,000 Training rows and 9 to 18 candidates. Timed and peak checks use the same ranges with no solver or Checkpoint I/O.
- **Implementation.** The first-round plan reserves the default fits and gives each unpinned
  model a turn drawing affordable, distinct settings. The stated costs are nondecreasing in
  each numeric setting. The planner finds the affordable range for each dimension given
  its choices so far, draws from it on the vetted scale, and excludes exhausted values.
  The caller can supply vetted numeric bounds derived from Training. When the caller has
  no numerical bounds for a data-dependent setting, that setting keeps its default.
  Each round shares its Training and Validation rows across fits. The lowest losses advance,
  with a third rounded up and ties resolved by order of entry. A failed score warns and the
  candidate keeps its last scored round, if any. Each fit saves its result and operation
  charge under its round's Checkpoint. A completed round also saves its counts and total
  charge. Replaying a fit uses the saved charge and keeps the same remaining allowance.
  The Checkpoints cover the candidate, row positions, Unit codes, seed and caller-supplied
  fit inputs, while a change to the allowance keeps completed fits. A shared row fingerprint
  now serves the stage and halving Checkpoints.
- **Performance reproduction.** Run `.venv/Scripts/python -B -m pytest --full -n 0 -rP
  tests/toolbox/test_halving.py`. With nine candidates, increasing Training from 125,000 to
  250,000 rows and Validation from 62,500 to 125,000 keeps 13 fits. The final Training sample
  grows from 125,000 to 200,000. At the larger row counts, doubling the candidates from nine
  to eighteen doubles the 9/3/1 fit counts to 18/6/2. All other sample sizes stay fixed. The
  input arrays, with two rows per Unit, are built before measuring. The controlled callback
  reads the row arrays and computes square-root means. Five-run medians at the three sizes
  were 24.96, 52.17 and 59.34 ms. Traced peaks were 6.63, 13.25 and 13.25 MB.
  A second measurement used four numeric columns, one BLAS thread and
  `numpy.linalg.lstsq` with squared Validation errors and their minimum and maximum.
  It gave 80.69, 122.90 and 204.29 ms, with peaks of 8.71, 16.21 and 16.21 MB.
  Both measurements omit Checkpoint I/O and interval resampling. The stable peak along
  candidate count reflects that each fit lets go of its working arrays.
- **Checkpoint writes.** With 48 Training and 18 Validation rows, nine and eighteen
  candidates save 13 and 26 fit Checkpoints, plus three round summaries each. The portable
  Checkpoint writer uses two files per result, for 32 and 58 files totaling 5,020 and 9,130
  bytes. An unchanged replay writes no files. The original 357 tests-phase lines match
  the frozen diff. The additional tests cover affordable variants below a costly default,
  reuse of saved charges without calling the cost function again, and a Unit larger than
  the first round's row limit.
- **Review fixes.** The draw uses each setting's original scale within its affordable limits,
  including a range where only one legal value fits. A Unit skipped in one round can join
  at a later limit. When Units have the same size, taking a prefix of the seeded Unit order
  fills each cap. Each fit receives shared row arrays marked read-only, and the caller's
  arrays keep their original flags. Unscored fits warn with the configuration, round and
  charged operations. Their Checkpoints keep this evidence without adding a score to the
  leaderboard. A failed cost calculation leaves zero operations in the allowance.
  The stage runner and halving share the Models Checkpoint adapter. Halving without Unit
  keys and the learning-curve method share the nested row draw.
- **Review measurements.** With Validation fixed at 60,000 and nine candidates, increasing
  Training from 250,000 to 500,000 keeps all 13 fit sizes fixed. The scaling check measures
  preparation at one and ten rows per Unit. For the planner alone, a linear SVM with a
  unit cost per candidate gives 512 and 1,024 unique settings and uses 1,534 and 3,070
  cost calls. The traced peaks were 0.20 and 0.36 MB, including the returned candidates.
  Median planner times were 6.22 and 17.99 ms during the scoped test run. The larger
  measurements can vary with other work on the computer. The expanded portable Checkpoint
  records use 7,224 and 13,357 bytes for 32 and 58 files in the earlier persistence workload.
  Unchanged replay still writes zero files.
- **Scoped verification after review.** The serial full run passed 661 tests across halving,
  search, Checkpoints, understanding, the Guide and repository guards. For the original
  halving workloads, the measured growth was 1.97 times for rows and 1.07 times for
  candidates. At fixed Validation size and fixed fit counts, growth was 1.79 times for
  one row per Unit and 2.23 times for ten rows per Unit. Ruff and `git diff --check`
  passed, and the 357 frozen tests-phase lines still match.
- **Beginner reader.** The [report](../reports/23-beginner-reader.md) reviewed the Guide
  and public result wording. The Guide now explains what time and operations measure,
  which costs are charged on resume, how nested samples can repeat, and where to find
  scores and warnings. The delivery example names median absolute error.
- **Finish checks.** The ordinary suite passed 6,469 tests with three environment skips.
  The focused Halving and Guide run passed 484 tests, and the final Guide run passed
  456 tests. Ruff and `git diff --check` passed. The test-phase patch still has its
  recorded SHA-256, and all 357 original lines match the finished test file.

### Rows for the one-function table

| Choice | The one way |
| --- | --- |
| Plan the guided search's first-round model settings | `halving.candidates_of` |
| Compare model settings on successively larger Training samples | `halving.run_halving` |
| Fingerprint row positions or Unit codes | `checkpoints.rows_fingerprint` |
| Read and write a Target's nested Models Checkpoints | `checkpoints.ModelsCheckpoints` |
| Seed a row order whose prefixes give nested samples | `cache.nested_sample_positions` |

### For CHANGES.md

The guided search compares default and sampled model settings on Validation. Promising
candidates get larger Training samples. An interrupted search reuses completed fits and
their stated costs.
