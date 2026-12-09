# Forecasting methods and the week Split

Type: task
Status: open
Blocked by: 02, G6

## What to build

D38 Q13 to Q16's methods, in `forecasting.py`, and the forecast's own Split:

- the weekly series: `sum`, `mean` or `count` of rows per week, one series per level of an
  optional Grouping column (top 7 plus "Other");
- the week Split in `split.py` (G6): the last h weeks Confirmation, the h before Validation,
  the rest Training, h 13 by default (4 to 52);
- seasonal naive; `ETSModel` (additive error; trend none, additive or damped, by AIC);
  `SARIMAX` (p and q up to 2, d up to 1, by AIC; yearly shape as up to 4 Fourier pairs with 2
  years); `STLForecast` with 2 years; the seasonal ones skipped with a warning under 2 years;
  the holiday table and recurring Periods as known future inputs;
- rolling-origin forecasts over Validation scored by MAE and MASE against seasonal naive; a
  method kept only where it beats seasonal naive; the kept one scored once on Confirmation,
  then refit on every week;
- 80% and 95% empirical intervals per week ahead from the rolling-origin errors, the model's
  own beside them; coverage on Confirmation; the sentence with "expected", never "will".

## Files

- eda_helper/forecasting.py
- eda_helper/split.py
- tests/toolbox/test_forecasting.py (new), tests/toolbox/test_split.py
- docs/guide/: seasonal-naive, ets, arima, stl, mase, rolling-origin (new)

## Implements

D38 Q13 to Q16; G6.

## Done when

- On a synthetic seasonal series, ETS or STL beats seasonal naive and the 80% intervals cover about 80% of held-out weeks; on white noise, seasonal naive is kept and the Report says so.
- Scaling along rows (series building is one pass) and along series.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

