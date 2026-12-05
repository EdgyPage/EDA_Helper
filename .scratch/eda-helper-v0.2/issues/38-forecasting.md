# Forecasting

Type: grilling
Status: resolved
Release: 0.4
Blocked by: 06

## Question

How does the Toolbox forecast a weekly series? Settle where it lives (beside periods, or its own Workflow), the methods (exponential smoothing and ARIMA through statsmodels, with the Periods found as known effects), how it is judged (a held-out last stretch of time, against a seasonal naive baseline), its intervals, and its Report wording.

## Answer

Resolved 2026-12-05 by grilling (round 6, `.scratch/eda-helper-v0.2/round-6.md`, Q13 to Q16): the user answered "all as you said", so every recommendation is the decision.

### Q13 - Where it lives

Its own Workflow, `forecast`. It reads a Clean dataset, a date column, one or more measures, and
how each week is made (`sum`, `mean` or `count` of rows). An optional Grouping column makes one
series per level, top 7 plus "Other", as the Graph menu does. periods stays Target-blind and
unchanged.

### Q14 - The methods

Four, each fitted to every series:
- **seasonal naive:** the same week last year, or the last week with under 2 years;
- **ETS:** `ETSModel`, with additive error, trend none, additive or damped, chosen by AIC;
- **ARIMA:** `SARIMAX` with no seasonal part, p and q up to 2 and d up to 1 chosen by AIC, with
  yearly shape as Fourier terms (up to 4 pairs) once there are 2 years;
- **STL then ETS:** `STLForecast`, with 2 years or more.

A season of 52 inside SARIMA or ETS is out: slow and unstable on weekly data. Known future inputs
are the person's holiday table (27) and recurring Periods only, since a one-off Period's future
isn't known. With under 2 years, the seasonal methods are skipped, with a warning.

### Q15 - How a forecast is judged

The Workflow's own Split, forward in time: the last h weeks are the Confirmation part, the h
before them the Validation part, and the rest the Training part (h, the horizon, defaults to 13
weeks, 4 to 52). Methods are compared on Validation by rolling-origin forecasts, scored by MAE in
the measure's units and MASE against seasonal naive. A method is kept only where it beats
seasonal naive on Validation, else seasonal naive is the forecast and the Report says so. The
kept one is scored once on Confirmation, then refit on every week to forecast forward.

### Q16 - Intervals and wording

80% and 95% intervals per week ahead, from the rolling-origin errors at each horizon (an
empirical interval that needs no model's assumptions), with the model's own interval beside it.
Coverage is checked on Confirmation: "11 of 13 held-out weeks fell inside the 80% interval." The
wording is "If the weekly pattern of the last 3 years continues, orders in the week of 3 March
are expected between 4,100 and 5,300 (80%)." Never "will". Guide entries for seasonal naive, ETS,
ARIMA, STL, MASE and rolling-origin evaluation.
