# STL, the yearly shape taken out before forecasting

Level: Black Belt
Kind: Method
Runs as: `forecasting.forecast_of`
Source checked: no

## What it is

STL (seasonal and trend decomposition using loess) splits a weekly series into a yearly
shape, a slowly moving trend and what is left, each by local smoothing. The Toolbox
forecasts the series with the yearly shape taken out, by ETS with a damped trend, then adds
the shape back, each coming week getting the shape of its week of the year.

## When the Toolbox runs or proposes it

The forecast Workflow fits it on every weekly series whose Training weeks (of the
forecast's own Split) cover 2 years, beside seasonal naive, ETS and ARIMA, and scores it by
rolling-origin forecasts over the Validation weeks. With under 2 years of Training weeks it is
left out, with a warning: a yearly shape seen once can't be told from that year's one-offs. It is kept only
where it beats seasonal naive and the weeks show a pattern to carry forward
(the test is in the seasonal naive entry).

## What it assumes, and how the Toolbox checks

That the yearly shape adds to the level, the same size in a busy year as a quiet one, and
changes only slowly. The Toolbox doesn't test this ahead of the fit; the Validation score
shows whether it forecast well. The decomposition reads the weeks it is given, so it is
done again from each origin; where its fit fails there, STL is left out and the Report says
so.

## Its effect size, and how to read it

Its Validation MAE in the measure's units, then MASE against seasonal naive: "STL missed by
61 orders a week (MASE 0.65)". The forecast's 80% and 95% intervals come from its
rolling-origin misses, beside the model's own.

## What it can't tell you

Whether the yearly shape comes from the season or from something that came at the same time
each year, such as an annual promotion; and how a year unlike the ones seen goes.

## Going further

STL smooths each week of the year across years for the shape and the shape-free series
across weeks for the trend, with loess, a weighted local regression. statsmodels'
`STLForecast` decomposes at a 52-week period, forecasts the shape-free series with the model
given (here `ETSModel`) and adds the last year's shape. The model's own interval covers only
the shape-free forecast; the empirical interval, from the rolling-origin misses, covers the
whole.

## Sources

- Cleveland, R. B., Cleveland, W. S., McRae, J. E. and Terpenning, I. (1990), "STL: a
  seasonal-trend decomposition procedure based on loess", Journal of Official Statistics
  6(1): the decomposition.
- Hyndman and Athanasopoulos, Forecasting: Principles and Practice, 3rd edition, sections
  3.6 and 5.7, otexts.com/fpp3/stl.html and otexts.com/fpp3/forecasting-decomposition.html:
  STL, and forecasting the seasonally adjusted series and adding the season back.
- statsmodels, `statsmodels.tsa.forecasting.stl.STLForecast`,
  statsmodels.org/stable/generated/statsmodels.tsa.forecasting.stl.STLForecast.html.
