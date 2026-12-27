# Seasonal naive, the same week a year before

Level: Green Belt
Kind: Method
Runs as: `forecasting.forecast_of`
Source checked: yes

## What it is

Seasonal naive forecasts each coming week as the same week a year before: the forecast for
the week of 6 January is what happened in the week 52 weeks earlier. It fits nothing. It is
the reference every forecasting method in the Toolbox is measured against: a method kept in
its place had a lower MAE than last year's weeks on the Validation weeks, the one stretch
of weeks measured.

## When the Toolbox runs or proposes it

The forecast Workflow runs it on every weekly series, beside ETS, ARIMA and STL, and scores
them all the same way: rolling-origin forecasts over the Validation weeks of the forecast's
own Split. Another method is kept only where its MAE over those weeks is lower than seasonal
naive's and the weeks show a pattern to carry forward. Otherwise seasonal naive is kept, and
the Report says why.

The weeks show a pattern to carry forward where either of two tests finds one at 5%, each
p-value multiplied by the number of tests run (Bonferroni): an F test of whether the
calendar terms (the year's waves and the holidays) explain some of the weeks, where there
are any, and a Ljung-Box test of whether the weeks left after them still follow each other,
at lags up to a year. Both read the weeks before Confirmation. A p-value at or above 5% means no
evidence of a pattern was found, not that there is none.

The 5% is rough. The textbook advises at most a fifth as many lags as weeks, and a year of lags is
more than that on a series under 5 years. In the Toolbox's own trials on made-up weeks with no
pattern, the tests found one 10 to 16 times in 100, not 5. So a pattern found is a weak sign, and
the lower MAE on the Validation weeks is the other half of the rule.

## What it assumes, and how the Toolbox checks

That this year's weeks follow last year's, level and shape. It needs at least a year of weeks
before the first week it forecasts, so the Toolbox refuses a series without a year to fit on
before its two held-out parts. A year is 52.18 weeks, not 52, so its weeks drift by a day a
year against the calendar; a holiday that moves between weeks is better carried by the
holiday table, which ARIMA reads.

## Its effect size, and how to read it

Its own MAE, in the measure's units, is the yardstick for the others: "Seasonal naive missed
by 100 orders a week over the Validation weeks; ARIMA by 58." MASE divides every method's
MAE by the same number, seasonal naive's misses over the weeks before Confirmation, so a
method beats seasonal naive where its MASE is below seasonal naive's own, which need not
be 1.

## What it can't tell you

Why the weeks moved. Seasonal naive repeats last year's surprises as well as its pattern: a
one-off week last year comes back as a one-off forecast this year.

## Sources

- Hyndman, R. J. and Athanasopoulos, G., Forecasting: Principles and Practice, 3rd edition,
  section 5.2, otexts.com/fpp3/simple-methods.html: the seasonal naive method, each forecast
  the last value from the same season, and its use as the method to beat.
- The same book, section 5.4, otexts.com/fpp3/diagnostics.html: the Ljung-Box test of whether
  values still follow each other, and its advice on how many lags to read.
- The same book, section 13.1, otexts.com/fpp3/weekly.html: 52.18 weeks in a year, and holidays
  that move between weeks as inputs to ARIMA.
- Wikipedia, "F-test", en.wikipedia.org/wiki/F-test: the F test of whether added terms explain
  more than the mean alone.
- Wikipedia, "Bonferroni correction", en.wikipedia.org/wiki/Bonferroni_correction: each p-value
  times the number of tests.
