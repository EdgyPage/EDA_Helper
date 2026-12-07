# Every 0.3 registry row, and a stub of each new file

Type: task
Status: resolved
Blocked by: v02b-47, G6

0.2's build must be finished first (the map's "When it starts").

## What to build

Every Toolbox file 0.3 adds, registered once so no later ticket touches the registry, as 0.2's
01 did.

- **The rows**, in `tools/toolbox_registry.py`'s `FILES`, each in its layer in `LAYERS`
  (reading R1), under a comment naming the 0.3 build map, each row's comment naming the
  ticket(s) that write it.
- **A stub of each new file**: a module docstring naming its one job, nothing that names a
  ticket (reading R9), and the constants its Answer fixes, each with a comment saying what it
  is (reading R4):
  - `features.py`: the date parts (month, quarter, week of year, weekend, hour); clipping at
    the 1st and 99th percentiles (D27 Q2, Q3). The 1% missing indicator is v1's constant, read,
    not copied.
  - `encodings.py`: target encoding past 50 levels, and from 10 in the search (D23 Q20, D27
    Q4).
  - `group_features.py`: rolling windows of 7 and 28 days (D27 Q7).
  - `augmentation.py`: a rare class under 20% (D23 Q20).
  - `reduction.py`: a VIF over 10, 90% of variance, 100 terms (D23 Q20).
  - `graphical_models.py`: the 200,000-row sample, 5 folds, edges under 0.02 hidden (D21 Q8).
  - `bayesian_network.py`: the 10,000-Unit "what if" sample (D21 Q7).
  - `interactions.py`: the 200,000-row screen sample, 16 bins, 15 levels and one for the rest,
    rules of at most 2 conditions, 10 rules, the top 10 (25 overnight, at most 50, a memory
    warning past 25), 9 levels for slopes, 15 combinations (D26 Q1 to Q5).
  - `search.py`: the 50,000-row stage sample; the tree stand-in's 100 trees of depth 6; 3
    models checking the runner-ups; 60 fits by default and 600 overnight on a first run;
    overnight as 8 hours (D25 Q3, Q5).
  - `halving.py`: rungs of 25,000, 75,000 and 200,000 rows; the best third kept; a
    50,000-row Validation sample per rung (D25 Q4).
  - `outliers.py`: 100 trees of 256 rows; the top 1% unusual; the 200,000-row robust
    covariance sample (D31 Q9).
  - `drift.py`: deciles as bins; readings at 0.1 and 0.25; the 200,000-row adversarial
    sample; an AUC over 0.7; 5 Predictors named (D31 Q11, Q12).
  - `understanding.py`: 20,000 rows and 5 repeats; 20 points from the 5th to the 95th
    percentile on 2,000 rows; 50 ICE lines; the top 5 Predictors; learning-curve sizes of
    12,500, 25,000, 50,000, 100,000 and 200,000 rows (D32 Q13 to Q15).
  - `conformal.py`: 90% coverage, from 0.8 to 0.99; 500 Validation rows for a level's own
    quantile (D33 Q17).
  - G6's module for error costs: the Validation chances' 1st to 99th percentiles (D34 Q20).
    Its resamples follow the confidence level through `intervals` (reading R10), so no
    resample constant is added.
  - `charts_models.py` (L3): no constants.

## Files

- `tools/toolbox_registry.py`, `tests/repo/test_toolbox_registry.py`
- `eda_helper/features.py`, `encodings.py`, `group_features.py`, `augmentation.py`,
  `reduction.py`, `graphical_models.py`, `bayesian_network.py`, `interactions.py`,
  `search.py`, `halving.py`, `outliers.py`, `drift.py`, `understanding.py`, `conformal.py`,
  G6's module (`error_costs.py` as recommended), `charts_models.py` (all new, stubs)

## Implements

D01 Q2 (the layer rule, kept); the files D21, D22, D23, D24, D25, D26, D27, D31, D32, D33 and
D34 need; the constants D21 Q7, Q8, D23 Q20, D25 Q3 to Q5, D26 Q1 to Q5, D27 Q2 to Q7, D31 Q9
to Q12, D32 Q13 to Q15, D33 Q17 and D34 Q20 fix.

## Done when

- The registry tests pass: the folder holds exactly the registered files; every Python file is
  in one layer; no upward import and no cycle.
- No stub names a ticket; each constant's comment names what it is.
- Nothing a user sees changes (no beginner reader).
- The Definition of done.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
- Tests phase: the public registry tables must put the 15 analysis modules in L2 and the model chart module in L3, with all 16 files registered. The focused suite had one expected failure because the rows are missing. The existing tests still check the disk inventory, layer uniqueness, upward imports and cycles.
- Implementation phase: registered all 16 stubs with their decided constants. The guided
  search keeps the 60-fit fallback for a first run without timing evidence and has no
  named longer budget. Its allowance may include the 25-interaction branch. The isolation
  forest uses 100 trees of 256 rows. The existing missing-indicator threshold stays in
  Prepare until the feature wiring can share it without an upward import. The existing
  Model card importance stays live until the ticket that switches to the new function.
- Standards review: the group-feature docstring calls its outputs rolling-window Predictors,
  and the model curve's line limit is named `INDIVIDUAL_PREDICTION_LINES`.
- Spec review: the drift docstring covers drift across years and compares Training with
  Validation and Confirmation. The isolation forest keeps 100 trees of 256 rows, as D31 Q9
  and this ticket specify. Map reading R4 uses 200 trees as an example.
- Suite fix: added the 16 registered stubs and the already-registered `runtime_growth` to the
  import inventory in `tests/toolbox/test_public_names.py` so it also passes in isolation.
- Finish checks: the default suite reached 100% with no test failures displayed, then exited
  with a cache permission error during pytest teardown. With the cache provider disabled, the
  same suite finished with 5,489 passed, 1 skipped and 1 failure. The unchanged quadratic
  timing canary in `test_scaling.py` measured 1.98x against its 2.5x bound. It passed in isolation
  at 3.87x. The integrated stage's `--full` run is the next whole-suite check.
