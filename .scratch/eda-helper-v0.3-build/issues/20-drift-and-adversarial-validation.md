# Drift and adversarial validation

Type: task
Status: resolved
Blocked by: 14

Blocked by 14 for permutation importance's one function.

## What to build

D31 Q11 and Q12: how far the data shifts between parts and years, in `drift.py`.

- **One measure, PSI** (Q11), for every column: number columns on Training's deciles,
  categories on their levels; read as under 0.1 stable, 0.1 to 0.25 moderate, over 0.25 large;
  one pass per column.
- **Between parts**: Training against Validation, and Training against Confirmation,
  Predictors only. **Between years**: each year against the first, when there is a date.
  **Inside a year**: a sentence pointing to a periods run, which finds when a shift happened
  (reading R12).
- **Adversarial validation** (Q12): gradient boosting on 200,000 sampled rows asked to tell
  Training rows from Validation rows, and Training rows from Confirmation rows; Predictors
  only, never the Target. An AUC near 0.5 means the parts look alike; over 0.7, the 5
  Predictors that tell them apart most, by 14's permutation importance.
- **Not an opening** (Q12): no Target or score is read, so it is not an opening of the
  Confirmation part; it returns which parts' Predictors it read, for the Run summary (34).

## Files

- `eda_helper/drift.py`
- `tests/toolbox/test_drift.py` (new)
- `docs/guide/`: new entries for the population stability index and for adversarial
  validation

## Implements

D31 Q11, Q12.

## Done when

- PSI matches a worked value; a planted shifted column reads "large" and is named among the 5.
- The functions run on frames with no Target column.
- Scaling along rows and along columns; memory flat as columns double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

### Tests phase

- The module entry points under test are `psi_between_parts(columns, predictors, part)`,
  `psi_between_years(columns, predictors, dates)`, and
  `adversarial_validation_of(columns, predictors, part, seed=...)`. Columns are named
  Series, part codes follow the Split, and dates align by row. PSI tables expose
  `reference`, `comparison`, `predictor`, `psi`, and `reading`. The adversarial table
  exposes `reference`, `comparison`, `auc`, and the ranked `predictors`. Both part
  results expose `parts_read` with the canonical part names. The year result carries
  its periods sentence. The adversarial result exposes the stated `samples` by
  comparison part, each drawn from that part and Training together.
- The tests use worked PSI values on Training deciles and category levels, and compare
  two later years to the earliest year even when that year appears in the middle of the
  input. They exercise both shifted part comparisons, with chance-level AUC for the
  matching part and the planted Predictor first among the five for the shifted part.
  They run without outcomes and with a column reader that fails if it is asked for
  the Target or Confirmation score. The implementation review checks reuse of
  `understanding.permutation_importances_of`.
- The scaling tests time the real PSI calls at 250,000 and 500,000 rows and at 8 and 16
  Predictors. The flat-peak check traces those same PSI widths at 250,000 rows with
  the source columns prepared ahead of time. The adversarial timing grows each
  pair's population from 250,000 to 500,000 rows with a fixed 200,000-row sample and
  exercises real fits on similar parts. This timing covers the capped fit path. The
  shifted functional cases exercise the permutation path on smaller data.
- D31 leaves the treatment of empty bins and levels unstated, and names Training
  deciles without separately giving the numeric bin reference for year comparisons.
  The worked cases have positive counts in each compared bin or level. The
  year-reference test uses a category.
- Against the ticket 14 base, the focused serial `--full` run had 8 expected
  `AttributeError` failures at the three absent entry points. Ruff and
  `git diff --check` passed. The tests-only patch is frozen at
  `.pytest_cache/v03-tests-phase.diff`.

### Implementation

- PSI uses the earlier group as the reference: Training for part comparisons and the
  earliest dated year for year comparisons. Numeric bins use the reference's exact deciles
  with equal cuts merged; a constant reference has its own bin. Categories use their
  observed levels. Missing values are counted separately. A bin seen on only one side
  makes the mathematical PSI unbounded. The table carries a blank numeric result, the
  large reading, and the reason, so JSON holds null. No rows in a group makes the measure
  unavailable. A standalone probe exercised constant numbers, missingness, absent parts,
  numeric years and JSON output. For Split checks the caller marks excluded rows outside
  the three part codes.
- Adversarial validation samples each comparison pair independently through
  `cache.stated_sample`. It reserves about one fifth of each sampled part for scoring
  (at least one of each label), within the 200,000-row pair sample. The fit and scoring
  each need complete rows from both parts. The diagnostic holds out rows individually
  and uses only synthetic part labels and named Predictors. It uses the Model library's
  gradient boosting fit and predictor preparation, the shared AUC scoring function, and
  ticket 14's permutation importance only where held-out AUC exceeds 0.70. The table
  gives actual fit/score counts. The result preserves each comparison's stated sample
  and the Predictor parts it read.
- Run `.venv/Scripts/python -B -m pytest tests/toolbox/test_drift.py --full -n 0 -rP
  -p no:cacheprovider` for the fixed-workload checks. The final combined scoped run
  passed 666 checks including the Guide and repository gates. The frozen PSI row
  baseline is 250,000 rows at 8 Predictors. Doubling rows took 1.94×. At 250,000 rows,
  doubling 8 to 16 Predictors took 1.97× and passed the flat-peak test. A separate
  `tracemalloc` probe of the same fixtures, with source columns built beforehand,
  measured 15,434,607 and 15,433,068 bytes. Exact deciles prepare the numeric bins;
  the counting pass holds one Predictor at a time and stores only occupied group-bin
  pairs.
- The adversarial capped-work baseline is 250,000 eligible rows per pair and two
  Predictors with alike parts. Doubling the pair population took 1.27×, using two real
  gradient boosting fits and a fixed 200,000-row sample per pair. In a traced run each
  fit used 160,001 rows and scored 39,999; doubling the population changed traced peaks
  from 34,001,069 to 36,690,246 bytes including the sampled Predictor and fit designs.
  In a separate stable fixture at 60,000 rows per pair and the same seed, increasing
  width from 8 to 16 raised the traced peak from 18,834,036 to 30,309,236 bytes. The
  actual design grows with both the capped row count and encoded width. The fit-only
  timings did not request permutation ranks; smaller shifted fixtures exercise the rank
  path, which adds five shuffles per fitted Predictor on at most 20,000 held-out rows.

### Review fixes

- Fit failures now stay with the affected comparison and report why it could not fit.
  The other comparison still runs. The rare-part regression uses 14,000 Training,
  two Validation and 256 Confirmation rows. Before the fix, the library's internal
  holdout raised on the single minority row in the Validation pair's fit, and the
  Confirmation pair was never reached.
- A separate regression uses 140,000 Training and five Validation rows with seed 7.
  The full held-out AUC exceeds 0.99, but a uniform draw of 20,000 from the 28,001
  held-out rows omitted the one Validation row and ranked a constant above the planted
  shift. The updated importance draw keeps both parts: above the cap it uses seeded,
  proportional strata, with at least one row per part. It records the original held-out
  population, the positions relative to that population, the size, the method and seed
  in `importance_samples`. Ticket 14 scores the retained rows. The ranking excludes
  nonfinite drops and explains when no Predictor can be ranked. Full held-out AUC
  still uses the whole score set before the bounded importance draw.
- Part counts and the row selection mask are reused for PSI. Counting builds one combined
  group-bin vector per Predictor, and numeric binning avoids a full finite-values copy.
  For the adversarial fits, sampled categories drop unused levels before model
  preparation, and the temporary input mapping is released before fitting. A direct
  probe retained one sampled level from an original vocabulary of 50,000.
- Both new regressions were red before the fixes and pass with the 168 frozen test lines
  intact. The combined scoped `--full` and seven repository gates passed 668
  checks. The final focused repeat passed all 10, with PSI 1.88× as rows doubled and
  2.33× as Predictors doubled, and adversarial 1.44× as pair population doubled above
  the cap. In the final traced probe, PSI at 250,000 rows took 8,497,022 and 8,495,412
  bytes at 8 and 16 Predictors. Two-Predictor adversarial pair populations of 250,000
  and 500,000 took 33,785,620 and 36,481,549 traced bytes; each pair still sampled
  200,000 and fitted 160,001/scored 39,999. At 60,000 pair rows, 8 and 16 Predictors
  took 18,752,802 and 30,215,040 traced bytes. This width result includes the real
  boosting design and model work. PSI's flat peak covers preparation and counting one
  Predictor at a time.

### Beginner reader

The [beginner-reader report](../reports/20-beginner-reader.md) led to clearer sample
positions, blank numeric PSI readings, and unitless bounds. The Guide explains held-out
AUC and the Predictor ranking. The Guide and yearly result point to possible within-year
boundaries.

### Finish checks

The Guide and fast drift checks passed 463 tests, with three scaling tests deselected.
The final ordinary suite passed 6,427 tests with three skips for the local SciPy version
and Windows filesystem privileges. The frozen 168-line test prefix and patch hash matched.
Ruff and the staged diff check passed.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Compare Predictor distributions with the reference part or year using PSI | `drift.psi_between_parts` and `drift.psi_between_years` call `drift._stability_table`. |
| Fit and score each adversarial comparison of Split parts | `drift.adversarial_validation_of` calls the Model library, the shared AUC scorer and `understanding.permutation_importances_of`. |

### For CHANGES.md

- Added Predictor drift checks across Split parts and years, with a separate check of how
  well a model can tell the parts apart using only Predictors.
