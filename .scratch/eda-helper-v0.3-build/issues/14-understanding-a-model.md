# Understanding a model: the methods

Type: task
Status: open
Blocked by: 01, 02

## What to build

D32 Q13 to Q15 in `understanding.py`: what a model leans on, how its prediction moves, and
whether more rows would help. Each claim is about the model, never the world.

- **Permutation importance** (Q13), the one function for it: for every fitted model, the
  closed-form ones too, on a 20,000-row Validation sample with 5 repeats; each Predictor
  permuted as a whole column (all of a category's terms together), never one term; each
  collinear cluster (from `collinearity`) also permuted together; the drop in the model's main
  score with a Unit-resampled interval; "together they matter; alone each looks small" where a
  cluster shows it; worded "the model leans on X", never "X drives the Target". 22 moves 0.2's
  Model card importance (v02b-38) onto it.
- **Model curve data** (Q14), as 02's record: the model's average prediction over 20 points
  from the Predictor's 5th to 95th percentile on a 2,000-row sample, and 50 ICE lines.
- **Learning curves** (Q15): a model refitted at 12,500, 25,000, 50,000, 100,000 and 200,000
  Training rows, each scored on Validation with its interval, and the sentence reading the last
  step: "doubling from 100,000 to 200,000 rows improved the median miss by 0.3 days (0.1 to
  0.5): more data may still help", or "no measurable gain from more rows" when its interval
  crosses zero.

## Files

- `eda_helper/understanding.py`
- `tests/toolbox/test_understanding.py` (new)
- `docs/guide/permutation-importance.md` (rewritten to D32 Q13); new entries for partial
  dependence and ICE (the model curve) and for learning curves

## Implements

D32 Q13, Q14, Q15.

## Done when

- A planted Predictor the model ignores scores near 0; two planted collinear Predictors show
  the cluster sentence.
- A category's terms are permuted together (a test counts the permuted columns).
- The learning curve's two sentences each come from a planted case.
- Scaling along Predictors and along rows; memory flat as Predictors double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
