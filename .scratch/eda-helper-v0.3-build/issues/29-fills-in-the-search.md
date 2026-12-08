# Fills in the search, and iterative imputation

Type: task
Status: resolved
Blocked by: 03, G4

## What to build

D28's 0.3 part, in `missing_data.py`: fills as the search's stage-1 options.

- **Each fill choice as an option** (D28 Q13, Q14, D23 Q20, D25 Q2): the mean, the median or
  the mode for a number, missing as its own level for a category, each beside its missing
  indicator, kept only where it beats dropping rows on Validation.
- **Iterative imputation** (D28 Q17): an option only overnight (G4), on the 200,000-row
  sample, through scikit-learn's `IterativeImputer` behind its `enable_iterative_imputer`
  import at the floor version; `KNNImputer` stays out.
- **Counted as filled, never as observed** (D28 Q15), as 0.2's fills are (v02b-35).

## Files

- `eda_helper/missing_data.py`
- `tests/toolbox/test_missing_data.py`
- `docs/guide/filling-missing-values.md`, `docs/guide/iterative-imputation.md` (new)

## Implements

D28 Q13, Q15, Q17; D23 Q20; D25 Q2 (stage 1).

## Done when

- On a planted case, a fill that beats dropping rows is offered as kept, and one that doesn't
  is not.
- Iterative imputation runs at the floor and newest scikit-learn (CI's jobs).
- Scaling along rows and along columns; memory flat as columns double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
- **Tests phase.** `test_missing_data.py` checks the choices from `fill_choices`, Training-only fitting, replay and filled-row counts from `fitted_search_fill`, and strict improvement on paired Validation positions from `compare_fill_choices` using the caller's loss. Iterative fitting must extrapolate from Training and stop at 200,000 rows. The simple fill fit is timed as Training rows and Predictors double, with its working-memory peak checked at twice the Predictors.

- **Implementation.** The caller supplies eligible Training rows and, for the comparison, predictions indexed by unique positions of real Validation rows with observed Targets. `fill_choices` receives the caller's allowance decision. Fixed-number fills reuse the Training statistics from `fitted_fill`. Iterative replay uses the fitted numeric columns in order, with Training sample means when all those Predictors are missing on a replay row. A regression appended after the frozen tests compares that row alone and in a mixed batch. A numeric column with no observed Training sample values stays as measured.
- **Verification.** `.venv/Scripts/python -B -m pytest -p no:cacheprovider -n 0 --full tests/toolbox/test_missing_data.py -rP` passed all 47 tests on scikit-learn 1.5.2. In the synthetic mean-fill fit, time grew 2.01× from 250,000 to 500,000 rows at four Predictors and 1.97× from four to eight Predictors at 250,000 rows. The working-memory check passed at four and eight Predictors. The actual iterative estimator fitted 200,000 of 200,100 eligible synthetic Training rows with two Predictors in 0.115 seconds and 26.72 MiB traced after import. Replay agreed at batch sizes one and three. These measurements cover the listed synthetic workloads. The newest scikit-learn runtime check belongs to CI.
- **For CHANGES.md.** The guided Search compares fills against dropping rows on shared Validation rows and shows the extra rows each fill covers. Iterative imputation joins when the allowance covers its stated cost.
- **Rows for the one-function table.** Use `missing_data.fill_choices` to list supported Search fills, `missing_data.fitted_search_fill` to fit and replay one choice, and `missing_data.compare_fill_choices` to compare choices against dropping rows on paired Validation rows.
- **Review fixes.** A selected fixed-number fill retains Training statistics for complete number Predictors. It can fill future rows in those columns, with coverage recorded and no constant indicator in the fitted model. The comparison accepts indexed class-probability tables and sends all class columns on the same paired positions to the caller's loss. Iterative fitting selects the sampled positions before converting numbers. Replay sizes its default batch by the fitted width and free memory.
- **Review fix verification.** The scoped full run passed all 50 tests at scikit-learn 1.5.2. One earlier run alongside other checks missed the existing missingness finding's 2.50× scaling bound by 0.01×. It passed at 2.22× on the isolated run. The simple fill's scaling was 1.95× by rows and 2.06× by width on that run. With the cached newest pins, all 44 non-scaling tests passed at scikit-learn 1.9.1, including the actual 200,000-row fit. The six repository guard files passed all 667 tests. Ruff and the frozen test-prefix check passed.
- **Iterative width check.** With scikit-learn 1.5.2, the actual estimator used 200,000 of 200,100 eligible synthetic Training rows at both four and eight numeric Predictors. Inputs were allocated before measuring. Fit time was 0.308 and 1.051 seconds. Traced fit peaks of 50.38 and 100.76 MiB include the dense Training fit, whose peak grows with width. Replay on 250,000 rows took 0.093 and 0.241 seconds with batches of 20,164 and 10,082 rows. Replay peak was 18.78 and 34.07 MiB, of which the retained output arrays alone took 15.50 and 30.76 MiB. In a separate measurement of one actual batch at each width, the matrix and transform peaked at 2.64 and 2.67 MiB, including 0.62 MiB of transformed values at both widths. These widths measure the replay scratch budget independently of the output size.
- **Handoff to ticket 38.** Pass each stand-in's scoreable real Validation positions to `compare_fill_choices`, as a Series or a DataFrame with one probability column per class. Keep the loss callback on the caller's observed Targets at those positions. When wiring the fitted fills through `suite_models._after_fills_of` and `predictions._category_of` plus its numeric replay, share the scalar substitution and filled-row bookkeeping with `missing_data._apply_fixed_fill` and `_mark_fill`. Keep the existing wrappers' type checks, Training-fitted indicator policy, category coding, and prediction uncertainty text. Ticket 15 owns the active edits in those wrappers.
- **[Beginner reader](../reports/29-beginner-reader.md).** The guides distinguish manual fixed fills from fills considered by guided Search, shared Validation losses from additional scoreable rows and filled counts, and rows missing all fitted Predictors from Predictors missing throughout the Training sample. They explain when an indicator is present and when an estimate can differ by row. Ticket 38 owns Workflow integration.
- **Finish checks.** The Standards and Spec reviews led to the fixes above. After the reader edits, 511 focused Guide and missing-data tests and 6,535 ordinary repository tests passed. The ordinary suite skipped the floor SciPy Games-Howell check and two Windows alias tests that require a privilege. The first 638 lines of the tests file still match the frozen tests-phase Git blob `64fd278`. Ruff and `git diff --check` passed. The stage sweep and hosted CI are checked on dev.
