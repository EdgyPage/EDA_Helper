# Brown-Forsythe test

Level: Black Belt
Kind: Method
Runs as: `suite_tests: brown_forsythe`
Source checked: yes

## What it is

Levene's test of whether groups vary alike, centred on each group's median rather than its
mean: each value's distance from its group's median, then a one-way ANOVA on those distances.
Centring on the median keeps a long tail from passing for a larger spread, so it holds up for
skewed groups.

## When the Toolbox runs or proposes it

explore's test grid runs it beside Welch's t-test or Welch's ANOVA, on every number Target
against a Predictor with levels, whenever the rows aren't paired; its p-value is the one those
tests' notes quote, for example "Brown-Forsythe's test detected a difference in the groups'
spreads (p = 0.003), so Welch's t-test, which allows for one, runs as it always does." It never
picks which test of means runs. It is also the test of equal spreads beside the box plots per level.

## What it assumes, and how the Toolbox checks

Rows independent of each other. It holds up well for many shapes of each group's values,
skewed ones included, which is why NIST recommends it over Levene's mean-centred form; NIST also
finds Levene's test less sensitive than Bartlett's to departures from the normal distribution.

## Its effect size, and how to read it

It gives no effect size of its own: read the groups' standard deviations in the box plots, and
the F-test's ratio of standard deviations for two groups. "Revenue by site: Brown-Forsythe's
test: W = 3.7, df = 2 and 1,197, p = 0.025."

## What it can't tell you

Which group varies more, or why. A large p-value is "not detected", not "the spreads are equal".

## Going further

W is the one-way ANOVA's F of the distances `|x - median of its group|`, on `k - 1` and
`n - k` degrees of freedom. The Toolbox's own software checks hold W and p to SciPy's `levene`
with `center="median"`.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.5.10 Levene Test for Equality of
  Variances, www.itl.nist.gov/div898/handbook/eda/section3/eda35a.htm. The median-centred form
  as Brown and Forsythe's, why NIST recommends it, its degrees of freedom, and Levene's against
  Bartlett's.
- Wikipedia, "Brown-Forsythe test", en.wikipedia.org/wiki/Brown%E2%80%93Forsythe_test. The test
  and why the median makes it hold up for skewed data.
- SciPy's documentation of `scipy.stats.levene`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.levene.html. The `center="median"`
  setting the Toolbox calls, recommended for skewed data and named Brown-Forsythe's.
