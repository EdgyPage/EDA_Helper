# Levene's test

Level: Black Belt
Kind: Method
Runs as: `suite_tests: levene`
Source checked: yes

## What it is

A test of whether two or more groups vary alike. It takes each value's distance from its
group's mean and runs a one-way ANOVA on those distances: groups whose values sit further from
their mean have the larger spread.

## When the Toolbox runs or proposes it

explore's test grid runs it beside Welch's t-test or Welch's ANOVA, on every number Target
against a Predictor with levels, whenever the rows aren't paired. It is a check of the spreads,
written in the Test ledger; it never picks which test of means runs, since Welch's tests run
whether the spreads differ or not. Brown-Forsythe's test runs beside it.

## What it assumes, and how the Toolbox checks

Rows independent of each other. Centred on the mean, it holds up less well for skewed groups
than its median-centred form, Brown-Forsythe's test, which NIST recommends; for skewed data read
that one. It is less upset by a departure from the normal distribution than Bartlett's test,
which the Toolbox doesn't run.

## Its effect size, and how to read it

It gives no effect size of its own: read the groups' standard deviations in the box plots, and
the F-test's ratio of standard deviations for two groups. "Revenue by site: Levene's test: W =
4.1, df = 2 and 1,197, p = 0.017."

## What it can't tell you

Which group varies more, or why. A large p-value is "not detected", not "the spreads are equal".

## Going further

W is the one-way ANOVA's F of the distances `|x - mean of its group|`, on `k - 1` and `n - k`
degrees of freedom. The Toolbox's own software checks hold W and p to SciPy's `levene` with
`center="mean"`.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.5.10 Levene Test for Equality of
  Variances, www.itl.nist.gov/div898/handbook/eda/section3/eda35a.htm. The test, its centring
  choices, the median-centred form as the one NIST recommends, and that it is less sensitive
  than Bartlett's to departures from normality.
- Wikipedia, "Levene's test", en.wikipedia.org/wiki/Levene%27s_test. The test as an ANOVA of
  distances from the group's centre, on k - 1 and N - k degrees of freedom.
- SciPy's documentation of `scipy.stats.levene`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.levene.html. The `center="mean"`
  setting the Toolbox calls, and the median for skewed data.
