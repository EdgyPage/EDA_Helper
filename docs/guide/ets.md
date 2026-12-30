# ETS, exponential smoothing with its trend chosen by AIC

Level: Black Belt
Kind: Method
Runs as: `forecasting.forecast_of`
Source checked: yes

## What it is

ETS (error, trend, season) forecasts a weekly series from a level that is updated each week,
moving part of the way toward each new week's value, and, where it helps, a trend updated
the same way. The newest weeks weigh most and older weeks fade, by weights the fit chooses.
The Toolbox fits it with additive errors and no season of its own (STL gives ETS the
seasonal shape), and chooses among three trends by AIC: none, a straight trend, and a damped
trend that flattens over the weeks ahead.

## When the Toolbox runs or proposes it

The forecast Workflow fits it on every weekly series, on the Training weeks of the forecast's
own Split, beside seasonal naive, ARIMA and STL, and scores it by rolling-origin forecasts
over the Validation weeks. It is kept only where it beats seasonal naive there and the weeks
show a pattern to carry forward (the test is in
the seasonal naive entry).

## What it assumes, and how the Toolbox checks

That the weeks move by a level and a trend that change slowly, with misses that add to the
level rather than scale with it. The Toolbox doesn't test this ahead of the fit; the
Validation score shows whether it forecast well. A fit that doesn't converge is left out of
the AIC choice, and if no trend's fit converges, ETS is left out and the Report says so.

## Its effect size, and how to read it

Its Validation MAE in the measure's units, then MASE against seasonal naive: "ETS missed by
42 orders a week (MASE 0.71)". The forecast's 80% and 95% intervals come from its
rolling-origin misses, beside the model's own.

## What it can't tell you

Why the level moved, or where it goes past the weeks it forecasts. ETS without a season of
its own carries no yearly shape: on a seasonal series it forecasts a flat or trending line,
and STL is the method that adds the shape.

## Going further

With a damped trend, the level l and trend b update as l(t) = l(t - 1) + phi b(t - 1) +
alpha e(t) and b(t) = phi b(t - 1) + beta e(t), with e(t) the week's miss; the forecast h weeks
ahead adds (phi + phi^2 + ... + phi^h) b to the level. alpha, beta and phi are fitted by
maximum likelihood (statsmodels' `ETSModel`), and AIC charges each for the parameters it
adds, so a trend is chosen only where it improves the fit by more than that charge.

## Sources

- Hyndman, R. J. and Athanasopoulos, G., Forecasting: Principles and Practice, 3rd edition,
  section 8.5, otexts.com/fpp3/ets.html. The level and trend updates with additive errors, with no
  trend, a straight one and a damped one.
- The same book, section 8.2, otexts.com/fpp3/holt.html. The damped trend's forecast, and that it
  flattens over the weeks ahead.
- The same book, section 8.6, otexts.com/fpp3/ets-estimation.html. Fitting by maximum likelihood,
  and choosing among the models by AIC, which charges for each parameter.
- The same book, section 13.1, otexts.com/fpp3/weekly.html. Weekly data's yearly season taken out
  by STL, with an ETS that has no season for the rest.
- statsmodels' documentation of `ETSModel`,
  www.statsmodels.org/stable/generated/statsmodels.tsa.exponential_smoothing.ets.ETSModel.html. The
  additive error, the trend and its damping, and the maximum likelihood fit the Toolbox calls.
