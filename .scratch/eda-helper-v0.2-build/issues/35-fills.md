# Fills for missing values

Type: task
Status: open
Blocked by: 28, 32

## What to build

D28 Q13 to Q15 and its Comments:

- **The default** (D28 Q13): missing as its own level for every category Predictor; a number
  Predictor filled only when named.
- **`columns.fills`** (D28 Q14, Comments; ticket 11's key): the mean, the median or the mode for
  a number, missing as a level for a category, each beside a missing indicator
  (`price_was_missing`), fitted after the Split on Training rows only, so the Clean dataset
  stays as measured; applied only to model fitting and prediction. The test grid, effect sizes,
  distributions, collinearity and the effects models read observed values only (effects states
  its dropped count). A fill change reruns from the models step.
- **The Proposal** (D28 Q13): when complete rows would drop more than 10% of the Training part,
  explore proposes the median fill with its indicator for the columns that cause the loss,
  ranked by rows each one costs.
- **Counting** (D28 Q15): every n a model's score states reads "n = 196,400 rows (8,210 with a
  filled value)"; a filled value is never counted as observed; each filled Predictor gets a
  Lineage entry ("filled with the Training median 12.4 where missing (34,100 rows);
  price_was_missing marks them"). (The Model card and `predict` replay the fill: 38, 44.)

## Files

- `eda_helper/missing_data.py`, `eda_helper/suite_models.py`, `eda_helper/steps_explore.py`,
  `eda_helper/report_explore.py`
- `docs/guide/filling-missing-values.md` (new)
- `tests/toolbox/test_missing_data.py`, `test_suite_models.py`, `test_steps_explore.py`,
  `test_report_explore.py`

## Implements

D28 Q13, Q14, Q15 and its Comments (from D27's Answer).

## Done when

- A fill is fitted on Training rows only (a test with different Validation values), and the
  Clean dataset is unchanged.
- On the example with planted missing values, the Proposal shows past 10%, the n and Lineage
  wording show, and the Report passes `report_checks`.
- Scaling: building a model's rows with fills doubling the rows, and doubling the filled
  Predictors, each at most 2.5 times as long; memory flat as filled Predictors double.
- The Proposal, wording and guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
