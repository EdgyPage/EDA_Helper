# Quantile fits made once

Type: task
Status: resolved
Blocked by: 13

## What to build

D09 Q2: each quantile regression model is fitted once, in explore's models step, and its
coefficients reused by the Segment and Confirmation steps, which only predict from it (today
`QuantReg.fit` is refitted in three of explore's steps, about 3,000 s at 1,000,000 rows by 40
columns, research 08). Reusing it changes no result. The smaller 50,000-row sample is not
taken here: ticket 23 takes it only if explore is still over its budget (D09 Q2, G9).

## Files

- `eda_helper/suite_models.py`, `eda_helper/steps_explore.py`
- `tests/toolbox/test_suite_models.py`, `test_steps_explore.py`

## Implements

D09 Q2, Q7.

## Done when

- Explore's Report on the example is unchanged, and `QuantReg.fit` runs once per quantile
  model per Target (a test counts the calls).
- The scaling test (D09 Q7): explore's quantile path doubling the rows (250,000 to 500,000),
  and doubling the Predictors, each at most 2.5 times as long; and the fitted model kept without
  its data (`remove_data`), its memory flat as Predictors double ("Memory at size").
- Nothing a user sees changes; the Definition of done.

## Comments

**Built** (2026-12-05). Each quantile regression is fitted once, in explore's models step;
the Segments and Confirmation steps rebuild it from the `table:coefficients-...` Artifact the
models step already writes (`steps_explore._quantile_coefficients_of`), passed to
`suite_models.fitted_models_of(rows, added, quantile_coefficients)`, which rebuilds each quantile
row from its table (`_quantile_model_of`) instead of fitting it, and leaves out one with no table
(its fit failed in step 6, which gave the warning; a refit would fail again). No new data is
written: the table already holds every coefficient, at full precision in memory and in a
Checkpoint. A quantile `FittedModel`'s `estimator` is now the array of its coefficients, from
the fit and from the table alike, and `predict_quantile` reads it; the fit's results object is
let go entirely, where it was kept after `remove_data`. That is the Done when's "kept without its
data", one step further: what is kept is the coefficients table, nothing of the sample.
`suite_models.QUANTILE_ROWS` names the two rows, also replacing `_measured_rows_of`'s literal
tuple. Every other model is still fitted again in the later steps, as before: the ticket is the
quantile fits.

**Seams tested (tdd).** `fitted_models_of` given the quantile tables fits no quantile model
(`QuantReg.fit` counted, zero calls), keeps the same models in the same order, each with the same
predictions (`np.array_equal`), sample and rows read; a missing table leaves its model out with
no fit. Explore's steps, on the example run of `test_steps_explore.py`: re-running the models
step calls `QuantReg.fit` four times, at 0.5 and 0.9 on the full and pruned lists of
order_value, the one number Target; re-running the Segments and Confirmation steps calls it
zero times and makes the run's Artifacts again, every table exactly equal. The scaling tests
(slow): the quantile path (both models fitted, then predicting the Validation and Confirmation
parts) from 250,000 to 500,000 rows (measured 1.9 s to 2.2 s) and from 4 to 8 Predictors (1.9 s
to 2.9 s), each within 2.5 times through `scaling.check_time_scales`. Memory at size: a kept
quantile model's memory, measured after its fit (what stays held, not the fit's peak, which
grows with the design), at 8 Predictors at most `scaling.FLAT_PEAK_GROWTH` times that at 4.
`scaling.check_peak_flat` measures a peak, so the test measures what is held with its own
`tracemalloc` lines.

**The Report on the example.** Explore run on the example Study (two Targets, order_value and
late, site the Grouping column, 20 resamples) at 6cbe49e and with this change: `report.html` and
every Data packet file are byte for byte the same but the step run-times table and its row in
the Report. explore took 163 s and 161 s: on the example's 50,000 rows the quantile fits read a
sample of about 30,000 rows, so the saving is small there; at a million rows by 40 columns it
is two of the three fits of each quantile model (research 08's 3,000 s, about 2,000 s saved).

**Suites** (on 6cbe49e with this change): `pytest -n 4` passed in 9 min 3 s, and `pytest --full
-n 4` passed in 13 min 39 s, 1 skipped (SciPy's own Games-Howell below 1.16) in each, with three
other builders on the machine; the memory test's whole-run peaks are left to CI's Linux runs.

**Code review** (fixed point 6cbe49e; `review-standards` and `review-spec` on sonnet).
- Standards, fixed: `_quantile_model_from` renamed `_quantile_model_of` ("Names"); the table's
  row order is said (the design's, `_terms_of`); the no-table case has a comment and the
  docstring says it gives no warning; `_rows_and_fits_of`'s sentence made plainer.
- Standards, answered: `QUANTILE_ROWS` is a module constant, not a Toolbox public name (the
  public names are `eda_helper`'s own); no other literal of the two names is left but each row's
  own `ModelRow` and fit. Keeping both fitting and rebuilding in `fitted_models_of` (mild
  Divergent Change) left as is, as the reviewer advised.
- Spec, answered: `remove_data` is not called because nothing of the results is kept (above);
  the memory test measures what is held after the fit, not a peak (above); the zero-warning
  missing table matches the later steps, which never read the fit warnings (only the models
  step writes `table:model-warnings`).

**Beginner reader:** [report](../reports/15-beginner-reader.md). All eight stops were wording,
fixed before the commit.

**For CHANGES.md:** explore's Segments and Confirmation steps no longer fit the quantile
regressions again; they predict from the models step's fit, which gives the same Report sooner.

**Rows for the one-function table:** none.
