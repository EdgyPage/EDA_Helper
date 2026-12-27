# Ljung-Box test

Level: Black Belt
Kind: Method
Runs as: `forecasting.forecast_of`
Source checked: yes

## What it is

A test of whether a week's value in a series goes with the values of the weeks before it, at
any of the lags it reads. It adds up the squared
correlations of the series with itself at each lag, weighted for how many weeks each rests on.
A small p-value is evidence of a pattern a forecast can carry forward, though about 5 in 100 series
with none get one under 5% by chance. A large one says no such pattern was shown.

## When the Toolbox runs or proposes it

The forecast Workflow runs it on every measure's weekly series, on the weeks before
Confirmation, after the known inputs (such as holidays) are taken out. It reads a fifth as many
lags as there are weeks, and never more than 52, a year. Beside the known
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
autocorrelation at lag k over (n less k), for n weeks. Textbooks read it on a chi-square curve
with h degrees of freedom, which is close where the weeks are many and nothing was taken out of
them first. On the weeks a forecast has, that curve finds a pattern in noise too often, not 5 times
in 100. In the Toolbox's own trials, 20,000 made series of noise of each length, it found one in 7
of 100 at 78 weeks, 16 at 117, 13 at 156 and 11 at 260.

So the Toolbox makes its own yardstick. It draws 1,999 series of random noise as long as the
weeks, takes the same known inputs out of each, and works out the statistic of each. The p-value
is the share of them, with the real series counted in, whose statistic is at least as large as the
real one's, so it is never under 1 in 2,000, 0.0005, before the adjustment for two tests. The draws are seeded, so a run gives the same p-value
again. The noise follows the normal curve, so take a p-value close to 5% as rough where the weeks hold a few
extreme values. With at most a fifth as many lags as weeks, a pattern that repeats only after a
longer time goes unread here. The yearly one is in the known inputs, where the weeks cover two
years.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 6.4.4.8.1 Box-Ljung Test,
  www.itl.nist.gov/div898/handbook/pmc/section4/pmc4481.htm. Ljung and Box's (1978) statistic and
  its chi-square reading.
- Hyndman, R. J. and Athanasopoulos, G., Forecasting: Principles and Practice, 3rd edition,
  section 5.4, otexts.com/fpp3/diagnostics.html. The same statistic on as many degrees of freedom as
  lags, what a small p-value says, and the rule of thumb for how many lags to read.
- SciPy's documentation of `scipy.stats.monte_carlo_test`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.monte_carlo_test.html. Reading a statistic
  against the same statistic of many samples drawn where there is no pattern.
