# Class balance, calibration repair and row selection

Type: task
Status: resolved
Blocked by: 01, 02, G2, G4, G7

## What to build

The augmentation and row-selection variants, in `augmentation.py`, touching the Training part
only (D01 Q27).

- **Balanced class weights** for a class Target whose smallest class is under 20%, corrected
  by the closed-form prior shift on the logit scale (D22, D23 Q20, Q22).
- **The rare-class sample**: where the 200,000-row cap binds and a class is rare, a sample
  that keeps every rare-class row and weights the rest (D22, D23 Q20).
- **Only when named** (G2) or overnight (G4): random oversampling, and SMOTE and SMOTE-NC for
  the weak learners, built on scikit-learn's `NearestNeighbors` (D22). D22's Out list is never
  built.
- **Inside the folds**: resampling is redone inside Unit-grouped folds, never before them
  (D22's guardrails).
- **Calibration repair** (D23 Q22): after any resampling other than class weights, Platt's
  sigmoid fitted on the Training part's out-of-fold predictions, never on Validation; checked
  on Validation by G7's rule, returning both curves for 10's chart.
- **Fitting with the Split's stratum weights** when `suite.fit_weights` is "stratum" (D23 Q22).
- **Row selection, only when named** (D23 Q20, D01 Q28): fitting without the unusual rows (D31
  Q10, 19) or named years (G2); what is left out is returned for the Report and the Model card.
- **Real rows only** (D23 Q22): what the module returns marks synthetic rows, so every n, test
  and interval counts real rows.

## Files

- `eda_helper/augmentation.py`
- `tests/toolbox/test_augmentation.py` (new)
- `docs/guide/`: new entries for class weights and the prior shift, the rare-class sample,
  SMOTE and SMOTE-NC, and Platt's sigmoid; `docs/guide/calibration-curve.md` (both curves)

## Implements

D22; D23 Q20, Q22; D01 Q27, Q28; D31 Q10 (fitting without the unusual rows).

## Done when

- The prior shift brings a planted model's mean chance back to the real prevalence.
- No synthetic row lands in a fold's held-out rows, and none is counted in an n.
- Platt's sigmoid never reads a Validation row.
- Scaling along rows; memory flat as rows double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
- **Tests phase:** `tests/toolbox/test_augmentation.py` exercises the class-balance choices,
  named Training row omissions, weighted/synthetic fit data, Training out-of-fold repair and
  the separate report of Validation calibration. The three named sampling methods get a
  three-fold fixture with repeated Units, known yes shares and Unit indicators that trace
  source Units even in interpolated rows. A separate Validation fixture compares intervals
  with correlated rows grouped as Units or treated as independent. The capped rare-sample
  scaling case uses two numeric Predictors and 10,000 fixed rare rows at 250,000 and 500,000
  input rows, excluding fixture allocation from both measurements. The stated quadratic SMOTE
  neighbor query has a different growth regime from this capped linear scan.
- The fixtures leave neighbor count, oversampling ratio, categorical vote ties and failure
  handling where the cap cannot include every rare row open. The fold count is supplied by
  the caller in the tests. D22's mixed-predictor method describes scaled categorical mismatch
  and category voting. D23 Q22 and this ticket call for Platt after non-class-weight
  resampling, including the rare sample, following the later decision.
- Red command: `.venv/Scripts/python -B -m pytest tests/toolbox/test_augmentation.py --full -n 0 -q -p no:cacheprovider --tb=line`.
  All 21 cases reached their missing augmentation interfaces at the base. The test diff is
  frozen in `.pytest_cache/v03-tests-phase.diff` in the builder's checkout.

- **Implement phase:** class weights and their prior shift, a capped rare-class sample,
  explicit Training row omissions, and Training-only stratum weights are available in
  `augmentation.py`. The fit result carries its real row positions, real count and added-row
  mask. Duplicates keep their source weights and interpolated rows use the interpolation
  fraction to mix source weights. The rare sample uses the shared 200,000-row cap and returns
  a reason if all rare rows and a sample of the other rows cannot fit within it.
- The maintainer approved adding an explicit oversampling policy to the two parametrized
  fixtures without changing their Training, held-out or added-row assertions. The fixture
  ratio is 0.5, with two neighbours and seeded random ties for mixed-category votes. Named
  oversampling has no default ratio, neighbour count or category vote tie rule. Those
  settings remain open for the search wiring. D22 names the distance, interpolation and
  voting methods. The caller provides the real Training fit scope for named augmentation.
- The caller supplies the fold count. Each Unit belongs to one holdout, each fit resamples
  its own Training rows, and a fold that cannot represent every class stops the repair
  with a warning. The model callback must keep generated rows out of any holdout it creates
  itself. Validation returns both curves, point estimates and the two whole-Unit intervals.
  The grouped-width fixture now gives each Unit both outcomes at each score to compare
  finite intervals. A separate regression covers the original fixture's non-estimable
  bootstrap draw and requires the check to be greyed with a reason.
- **Performance:** the focused command above now passes 22 cases. With two numeric Predictors,
  10,000 rare rows, the 200,000-row cap and input allocation outside the measurement, the
  run took 1.26x as long at 500,000 rows as at 250,000. The shared peak helper measured
  9.59 MiB and 9.83 MiB, respectively. This covers the capped sample's linear scan at a
  fixed width. SMOTE's neighbour search has quadratic time in the enlarged class's real
  rows, stores the selected neighbours, and uses bounded distance batches. Validation
  calibration holds one shared bootstrap batch at a time and takes a pass over its rows
  per solver iteration and Unit resample.
- **Review fixes:** the capped fit reserves a place for every other class after keeping
  all rare rows. It draws a seeded sample within each other class and applies that
  class's own sampling weight, multiplied by any Split stratum weight. A fit that
  cannot include every class skips with a reason. The grouped repair returns that
  reason when the cap makes a fold unfit, without asking the model to fit a partial class set.
- The grouped repair chooses capped fit positions before gathering Predictors, fits once
  per fold, and scores real holdout rows in batches sized from Predictor and chance bytes.
  The absolute cap preserves the implementation phase's behavior. The proportional
  path applies the full Training sample fraction to each fitting fold and rounds down.
  Both paths were checked before the user chose the default below.
- SMOTE queries the fitted neighbor search in batches sized by the enlarged class's
  rows, design width, and neighbor count. Category voting and interpolation use
  bounded working arrays. The seeded output and weights match at 64 bytes and 1 MiB
  requested working memory in the mixed-Predictor regression, including random ties.
  The budget estimates array work and permits at least one row. Brute-force distance work
  remains quadratic when the number of distinct sampled bases grows with the class.
- **Review performance check:** Python-traced peaks exclude prebuilt input, include fit
  output and omit native allocations that Python cannot trace. On three grouped folds
  with 20 rows per Unit, a 3,000-row cap, and a 256 KiB work budget, the absolute cap
  fit 3,000 rows per fold and the proportional cap fit 2,000. At 6,000 and 12,000 real
  rows with 40 Predictors, peak was 1.37 and 1.73 MiB for absolute and 1.03 and 1.40 MiB
  for proportional. At 12,000 rows with 80 Predictors the peaks were 2.65 and 2.01 MiB.
  The largest held-out batch dropped from 780 to 399 rows as width doubled. The scorer
  returned one Predictor as the yes chance, so these figures exclude model-fitter memory.
- With a 512 KiB budget for SMOTE-NC, half the Predictors categorical, a 0.5 sampling
  ratio, and 200 minority rows with five neighbors, measured peaks at 2,400 by 12,
  4,800 by 12, and 4,800 by 24 were 0.97, 1.46, and 2.10 MiB. The corresponding returned
  arrays occupy 0.33, 0.68, and 1.31 MiB. At 4,800 by 24 with 400 minority rows and ten
  neighbors, peak was 2.16 MiB and results occupied 1.26 MiB. Fit outputs, one-dimensional
  row and chance arrays, and the minority design still grow with their own dimensions.

- **Beginner reader:** the [report](../reports/11-beginner-reader.md) covers the guide entries,
  docstrings and warnings. The edits explain how to read the calibration check and its warnings,
  how folds separate fitting from scoring, how the prior shift uses class shares, and how to
  read the oversampling ratio and real row counts.
- **User decision, 2026-12-07:** scale the rare-class cap with each calibration fold's fitting
  size. When the full Training fit uses capped sampling, divide 200,000 by its real Training
  row count, multiply by the fold's real fitting row count, and round down. Keep the requirement
  to fit all rare rows and at least one row from every other class.
- **Cap-choice fix:** grouped rare-class repair now defaults to the proportional cap. With
  40 fitting rows out of 60 and a full cap of 25, the default and explicit proportional
  policy each fit 16 rows per fold. The explicit absolute policy fits 25. The tests also
  check that the repair warns before fitting when the cap cannot retain every rare row,
  or can retain the rare rows but cannot fit at least one row from each other class.
  The oversampling ratio, SMOTE neighbour count and SMOTE-NC category vote tie rule remain
  open for ticket 38's search wiring.
- **Cap-choice checks:** the new default and guard cases exposed two failures under the old
  default. All 30 augmentation tests passed with `--full -n 0 -q -p no:cacheprovider`.
  The canonical standards and one-way checks passed all 43 tests with the pytest cache
  disabled, including the whole-tree Ruff check.
- **Finish checks:** whole-tree Ruff, `git diff --check`, and the ordinary pytest suite with
  the default workers and `-p no:cacheprovider` passed. Three tests skipped for the SciPy
  floor and the Windows privilege for creating file aliases.

### Rows for the one-function table

| Choice | The one way | Who holds it |
|---|---|---|
| Fit a Training balance variant | `augmentation.training_fit_of`, with grouped scoring in `augmentation.out_of_fold_repair_of` for resampled fits. | Reviewer |
| Check calibration of repaired chances | `augmentation.validation_calibration_of`, reusing `suite_models.calibration_curve_of` for each curve and `intervals.unit_resampled_intervals_of` for whole-Unit intervals. | Reviewer |

### For CHANGES.md

- The model search can try class weights, the capped rare-class sample, and named Training
  row omissions. The augmentation methods mark every added row, and calibration evidence
  uses real rows only. The Statistics guide explains the balance variants and chance repairs.
