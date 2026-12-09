# ARIMA, with the year's shape and holidays known ahead

Level: Beyond
Kind: Method
Runs as: `forecasting.forecast_of`
Source checked: no

## What it is

ARIMA forecasts a weekly series from its own recent weeks and recent misses. The Toolbox fits
it with calendar terms, known for the weeks ahead, beside them: where the series covers 2 years, 4 pairs of
sine and cosine waves of the year carry its yearly shape, and the holiday table's dates give
each week its count of holidays. Because the calendar terms are known ahead, where a holiday fell in
the Training weeks, the forecast for a coming holiday week rises or falls as the fit found past
holiday weeks did.

## When the Toolbox runs or proposes it

The forecast Workflow fits it on every weekly series, on the Training weeks of the
forecast's own Split, beside seasonal naive, ETS and STL. It searches the orders p and q up
to 2 and d up to 1 and keeps the fit with the lowest AIC, then scores it by rolling-origin
forecasts over the Validation weeks with those parameters held. It is kept only where it
beats seasonal naive there and the weeks show a pattern to carry forward
(the test is in the seasonal naive entry).

## What it assumes, and how the Toolbox checks

That what is left after the calendar terms follows its recent weeks in a steady way, once differenced
d times; that the calendar terms' pull is the same in every week. Orders whose fit doesn't converge
are left out of the AIC choice; if none converges, ARIMA is left out and the Report says so.
The holidays enter only if one falls in the Training weeks, as a fit can learn nothing from
a term it never saw. Under 2 years, the yearly waves are left out, with a warning.

## Its effect size, and how to read it

Its Validation MAE in the measure's units, then MASE against seasonal naive: "ARIMA missed
by 58 orders a week over the 13 Validation weeks (MASE 0.91)". The forecast's 80% and 95%
intervals come from its rolling-origin misses, beside the model's own.

## What it can't tell you

Why the weeks move. A holiday week's rise is what past holiday weeks did, not what a new kind
of holiday does, and the year's waves repeat the shape of the years seen, not a change in it.

## Going further

ARIMA(p, d, q) models the series differenced d times as p of its past values and q of its
past misses: with d = 1, the weekly change is forecast, so a level that wanders is carried.
With calendar terms, it is a regression on them whose leftover follows the ARIMA (statsmodels'
`SARIMAX`). The Fourier pairs sin(2 pi k t / 52.18) and cos(2 pi k t / 52.18), k = 1 to 4,
carry a smooth yearly shape in 8 parameters, where a seasonal ARIMA at a 52-week period would
need far more history. AIC between fits with different d compares likelihoods of differently
differenced series, so it is a rough guide there.

## Sources

- Hyndman and Athanasopoulos, Forecasting: Principles and Practice, 3rd edition, chapter 9
  and section 12.1, otexts.com/fpp3/arima.html and otexts.com/fpp3/weekly.html: ARIMA
  orders, regression with ARIMA errors, and Fourier terms for weekly data's yearly season.
- statsmodels, `statsmodels.tsa.statespace.sarimax.SARIMAX`,
  statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.html: the fit
  with calendar terms, its forecast standard error, and applying fitted parameters to new weeks.
