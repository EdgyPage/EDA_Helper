# Conformal prediction intervals

Type: task
Status: open
Blocked by: 01, 02, G10, G11

## What to build

D33 Q16 to Q18's methods, in `conformal.py`: an honest prediction interval for every model.

- **Calibrated on the Validation part's errors** (Q16).
- **A number Target** (Q17): the prediction plus or minus the coverage quantile of Validation's
  absolute errors; a skewed Target uses CQR as G11 settles, so the interval can be lopsided.
- **A class Target** (Q17): a prediction set holding every class whose chance is at least the
  threshold found on Validation for the coverage.
- **Mondrian by Grouping column** (Q17): one quantile per level with at least 500 Validation
  rows; smaller levels use the pooled quantile and say so; a row with levels in several
  Grouping columns as G10 settles.
- **The level** is `suite.coverage` (0.9 by default), not the confidence level (D49 left
  conformal coverage alone).
- **The coverage check** (Q18), for 35 to run on Confirmation: the coverage achieved per
  Segment with its interval, "covered 88.7% (88.3 to 89.1) against 90% promised"; a warning for
  any Segment under the promise by more than its interval allows; with a time-blocked Split,
  the warning says the data may have drifted (D31).
- **A level never seen** gets the pooled interval and an `uncertain_because` reason (Q18).

## Files

- `eda_helper/conformal.py`
- `tests/toolbox/test_conformal.py` (new)
- `docs/guide/`: new entries for conformal prediction intervals (with CQR and Mondrian) and
  prediction sets

## Implements

D33 Q16, Q17, Q18; G10, G11.

## Done when

- On synthetic data with known noise, intervals cover about 90% of fresh rows, and a skewed
  Target's are lopsided.
- A level with fewer than 500 Validation rows takes the pooled quantile and says so.
- Scaling along rows and along levels; memory flat as levels double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
