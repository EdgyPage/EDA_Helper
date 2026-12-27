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

The forecast Workflow fits it on every weekly series, on the Training weeks of the forecast's own
Split, beside seasonal naive, ETS and STL. A test first chooses d, how many times to difference
the weeks (read each as its change from the week before): 0 or 1 (see Going further). It
then searches the orders p and q up to 2 at that d and keeps the fit with the lowest AIC, then
scores it by rolling-origin forecasts over the Validation weeks with those parameters held. It is
kept only where it beats seasonal naive there and the weeks show a pattern to carry forward (the
test is in the seasonal naive entry).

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

The AICs of fits with different d can't be compared, since differencing changes the values the fit
is scored on. So d is chosen first, by the KPSS test (named for Kwiatkowski, Phillips, Schmidt and
Shin) on the weeks left once the calendar terms are taken out. Its null hypothesis is a steady
level, one the weeks keep coming back to. A p-value under 5% is read as a level that wanders, with
none to come back to: d is then 1, and otherwise 0.

The test is wrong now and then. In the Toolbox's own trials, on made series of 65 to 234 weeks, it
differenced some whose level was steady: 5 to 7 in 100 where the weeks were noise around it, and 13
to 21 in 100 where each week also kept half of the last one's distance from it. Of the series whose
level wanders, it left 1 to 7 in 100 undifferenced.

What a wrong d costs is mixed. We fitted 60 made series of each kind on 78 weeks and on 143, once
with each d, and forecast the next 13 weeks. Differencing a steady level cost little: the misses were
at most 2% larger, but for 78 weeks that each kept half of the last one's distance, 8% larger (95%
interval 1% to 19%). Not differencing a level that wanders cost 7% on 78 weeks (1% smaller to 16%
larger, so it may be chance). On 143 weeks the misses were twice as large (55% to 156% larger), and
2 of the 60 forecasts, left out of that figure, ran away to absurd numbers. The Validation weeks
are there to catch such a fit.

ARIMA is fitted on the weeks less their mean, over their standard deviation, so the same weeks in
other units give the same model. AIC only picks which ARIMA is tried. Whether ARIMA is kept rests on
its Validation misses.

## Sources

- Hyndman, R. J. and Athanasopoulos, G., Forecasting: Principles and Practice, 3rd edition,
  section 9.5, otexts.com/fpp3/non-seasonal-arima.html. What p, d and q count.
- The same book, section 9.1, otexts.com/fpp3/stationarity.html. The KPSS test to choose d, and
  that a p-value under 0.05 suggests differencing.
- The code of `ndiffs` in R's forecast package,
  raw.githubusercontent.com/robjhyndman/forecast/master/R/unitRoot.R. How many lags the KPSS test
  reads, 3 times the square root of the weeks over 13, rounded down.
- Forecasting: Principles and Practice, section 9.6, otexts.com/fpp3/arima-estimation.html. Choosing
  p and q by an information criterion such as AIC, and why it can't choose d.
- The same book, chapter 10, otexts.com/fpp3/regarima.html. A regression whose leftover follows
  an ARIMA, and forecasting with calendar terms known ahead.
- The same book, section 10.5, otexts.com/fpp3/dhr.html. Sine and cosine pairs for a long season,
  that they hold the shape fixed, and that a seasonal ARIMA suits shorter seasons.
- The same book, section 13.1, otexts.com/fpp3/weekly.html. The 52.18 weeks in a year, and the
  sine and cosine pairs on weekly data.
- statsmodels' documentation of `SARIMAX`,
  www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.html. The
  orders, and that with outside terms it fits a regression whose leftover follows the ARIMA.
