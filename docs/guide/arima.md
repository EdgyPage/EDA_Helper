# ARIMA, with the year's shape and holidays known ahead

Level: Beyond
Kind: Method
Runs as: `forecasting.forecast_of`
Source checked: yes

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
carry a smooth yearly shape in 8 parameters; a seasonal ARIMA is made for shorter seasons, such
as 12 months. The waves assume the yearly shape stays the same from year to year.

The AICs of fits with different d can't properly be compared, since differencing changes the
values the fit is scored on. The Toolbox compares them all the same, so read its d as a rough
choice: a series with a steady level may be differenced once, and the choice can change with the
measure's units. AIC only picks which ARIMA is tried. Whether ARIMA is kept rests on its
Validation misses.

## Sources

- Hyndman, R. J. and Athanasopoulos, G., Forecasting: Principles and Practice, 3rd edition,
  section 9.5, otexts.com/fpp3/non-seasonal-arima.html. What p, d and q count.
- The same book, section 9.6, otexts.com/fpp3/arima-estimation.html. Choosing p and q by an
  information criterion such as AIC, and why it can't choose d.
- The same book, chapter 10, otexts.com/fpp3/regarima.html. A regression whose leftover follows
  an ARIMA, and forecasting with calendar terms known ahead.
- The same book, section 10.5, otexts.com/fpp3/dhr.html. Sine and cosine pairs for a long season,
  that they hold the shape fixed, and that a seasonal ARIMA suits shorter seasons.
- The same book, section 13.1, otexts.com/fpp3/weekly.html. The 52.18 weeks in a year, and the
  sine and cosine pairs on weekly data.
- statsmodels' documentation of `SARIMAX`,
  www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.html. The
  orders, and that with outside terms it fits a regression whose leftover follows the ARIMA.
