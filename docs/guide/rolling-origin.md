# Rolling-origin forecasts, scoring a forecast on the weeks it didn't see

Level: Black Belt
Kind: Method
Runs as: `forecasting.forecast_of`
Source checked: yes

## What it is

A forecast is judged on weeks it didn't see. The forecast Workflow cuts its own Split of the
weekly series: the last h weeks (13 by default, 4 to 52) are the Confirmation part, the h
before them the Validation part, the rest Training. Each method is fitted on Training. Then,
from each Validation week in turn, the origin, it forecasts every Validation week still to
come from the weeks before the origin, its fitted parameters held. A method is scored on all
those forecasts together, so its score covers forecasts 1 week ahead through h weeks ahead.

## When the Toolbox runs or proposes it

On every weekly series the forecast Workflow forecasts. The scores over Validation choose
the kept method; the kept method is then fitted again on Training and Validation and scored
once on Confirmation, and fitted again on every week to forecast forward. The forecast
ignores the Clean dataset's Split and cuts its own, since a forecast is judged on its last
weeks.

## What it assumes, and how the Toolbox checks

That the coming weeks behave as the Validation weeks did. Nothing can check this ahead of
time; the one Confirmation score is the check after the choice. The rolling-origin misses
also set the empirical intervals. Each miss is divided by the method's own standard error
for that forecast, its sign dropped. The ratio that 80% of those fall under (and the one 95%
fall under) is the multiple: each forward week's interval reaches that many of its own
standard errors either side of its forecast. The model's own interval, which assumes the
fitted model is right, stands beside it; where they differ, the empirical one is what the
held-out misses showed.

## Its effect size, and how to read it

The Validation MAE and MASE of each method choose it; the Confirmation MAE, MASE and the
count of held-out weeks inside the 80% interval report it: "Scored once on the 13
Confirmation weeks, ARIMA had an MAE of 73 (MASE 1.14), and 9 of 13 held-out weeks fell
inside the 80% interval."

## What it can't tell you

How the method does in a year unlike the held-out weeks. With h weeks in each part, the
scores rest on a few months; a coverage of 9 of 13 weeks is itself uncertain by a few weeks
either way.

## Going further

Forecasts from one origin miss together, as each week's miss carries the last's, so the
misses aren't independent, and the 13 Confirmation weeks count as fewer than 13 separate
checks. Pooling the misses over weeks ahead by the method's own standard error is what lets
h(h + 1)/2 forecasts, 91 at 13 weeks, set an interval for every week ahead, where a week h
ahead has one forecast of its own.

The parameters are held from origin to origin, which keeps the run short. Fitting them again at
each origin is the other choice, and the one Tashman recommends for a single series. The Toolbox
fits the kept method again only before Confirmation and before the forward forecast.

## Sources

- Hyndman and Athanasopoulos, Forecasting: Principles and Practice, 3rd edition, section
  5.10, otexts.com/fpp3/tscv.html: time series cross-validation, forecasts from a rolling
  origin, each from the weeks before it, scored one or more weeks ahead.
- Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: an analysis and review.
  International Journal of Forecasting, 16(4), 437-450. Its abstract, at
  iaorifors.com/paper/33593: rolling against fixed origins, and keeping a method's fitted
  parameters against fitting them again, which it recommends. Holding them, and the intervals set
  from the misses, are the Toolbox's choices.
