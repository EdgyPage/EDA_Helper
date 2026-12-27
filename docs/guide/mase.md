# MASE, a forecast's error against seasonal naive's

Level: Black Belt
Kind: Method
Runs as: `forecasting.forecast_of`
Source checked: yes

## What it is

MASE, the mean absolute scaled error, is a forecasting method's MAE (the mean of its misses,
each taken without its sign) divided by seasonal naive's MAE over the weeks before the
Confirmation part. It answers: how big are this method's misses, set against those of
forecasting each week as the same week a year before? A MASE of 0.6 means the method's
misses were 60% the size of seasonal naive's misses over those earlier weeks. Every method
of a series is divided by that same number, so seasonal naive's own MASE on the Validation
weeks need not be 1: compare each method's MASE with seasonal naive's, not with 1.

## When the Toolbox runs or proposes it

The forecast Workflow gives every method's MASE over the Validation weeks, beside its MAE,
and the kept method's MASE once more on the Confirmation weeks. It always runs.

## What it assumes, and how the Toolbox checks

That seasonal naive missed at all within the weeks it is scaled by. Where the weeks repeat
each year exactly, seasonal naive's misses are zero and MASE has nothing to divide by: the
Toolbox then gives MASE as no value and reads the MAE alone.

## Its effect size, and how to read it

MAE first, in the measure's units, then MASE: "ARIMA missed by 58 orders a week over the 13
Validation weeks (MASE 0.91)". Because MASE has no units, it can be set beside the MASE of
another series, such as another site's orders, where the MAEs can't be.

## What it can't tell you

Whether a method's misses are small enough to plan with: a MASE of 0.5 on a series seasonal
naive forecasts badly can still leave misses too wide for the decision. It also says nothing
of the direction of the misses: a method that forecasts too high every week can score well.

## Going further

MASE = MAE / Q, with Q the mean of |y(t) - y(t - 52)| over the weeks before Confirmation.
Scaling by a method fitted to nothing, rather than by the values themselves as a percentage
error does, keeps MASE defined when a week's value is zero and keeps a week's miss weighed
the same whether that week was high or low. The textbook form takes Q from the Training weeks
alone. The Toolbox takes it from Training and Validation, so one Q serves both held-out parts,
and its MASE can differ a little from another tool's.

## Sources

- Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy.
  International Journal of Forecasting, 22(4), 679-688. Freely readable at
  robjhyndman.com/papers/mase.pdf. Section 3: MASE, an error scaled by the naive forecast's MAE
  within the weeks fitted on. Section 2.2: percentage errors have no value where an actual value
  is zero.
- Hyndman and Athanasopoulos, Forecasting: Principles and Practice, 3rd edition, section 5.8,
  otexts.com/fpp3/accuracy.html: the seasonal form, scaled by seasonal naive's MAE on the
  training data, and comparing series in different units. Scaling by every week before
  Confirmation, the Validation weeks included, is the Toolbox's choice.
