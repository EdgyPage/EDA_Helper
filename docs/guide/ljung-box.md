# Ljung-Box test

Level: Black Belt
Kind: Method
Runs as: `forecasting.forecast_of`
Source checked: no

## What it is

A test of whether a week's value in a series goes with the values of the weeks before it, at
any of the lags it reads. It adds up the squared
correlations of the series with itself at each lag, weighted for how many weeks each rests on.
A small p-value says the weeks hold a pattern a forecast can carry forward; a large one says no
such pattern was shown.

## When the Toolbox runs or proposes it

The forecast Workflow runs it on every measure's weekly series, on the weeks before
Confirmation, after the known inputs (such as holidays) are taken out. It reads lags up to a
year (52 weeks), or up to one less than half the weeks where there are fewer. Beside the known
inputs' F test, it decides whether the weeks show a pattern to carry forward: with no pattern,
seasonal naive is kept.

## What it assumes, and how the Toolbox checks

- **Weeks in order, one value each.** The forecast reads weekly totals in date order, so this
  holds by construction.
- **Two tests read at once.** The Ljung-Box test and the known inputs' F test are read
  together, the smaller p-value multiplied by the tests run (Bonferroni's adjustment), so
  reading two doesn't make a pattern easier to find.
- **Enough weeks.** With few weeks it has little power: a real pattern may go unshown. A
  series that doesn't vary at all isn't tested.

## Its effect size, and how to read it

None: it gives a p-value only. The Report says "The test for a pattern to carry forward beyond
the weeks' level didn't show one (p = 0.41, by Ljung-Box's test of whether the weeks follow one
another and, where they cover two years, a test of the year's shape)". A p-value at or above 5%,
a bar fixed whatever the Confidence level, means no pattern was shown, not that none exists.

## What it can't tell you

Which lag holds the pattern, or how strong it is. Nor whether a pattern will last: it reads the
weeks already seen.

## Going further

The statistic is n (n + 2) times the sum, over lags k from 1 to h, of the squared
autocorrelation at lag k over (n less k), for n weeks. Where the weeks hold no pattern it
follows a chi-square distribution on h degrees of freedom, which gives the p-value.
statsmodels' `acorr_ljungbox` computes it.

## Sources

- Ljung, G. M. and Box, G. E. P. (1978), "On a Measure of Lack of Fit in Time Series Models",
  Biometrika 65(2), pages 297 to 303: the statistic and its chi-square reading.
- statsmodels' documentation of `statsmodels.stats.diagnostic.acorr_ljungbox`.
