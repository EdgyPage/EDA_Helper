# F-test of two variances

Level: Green Belt
Kind: Method
Runs as: `suite_tests: f_two_variances`
Source checked: yes

## What it is

The classic test of whether two groups vary alike: the ratio of their variances, the second
group's over the first's, read on the F distribution. A ratio near 1 says they vary alike; far
from 1, one varies more.

## When the Toolbox runs or proposes it

explore's test grid runs it beside Welch's t-test, on every number Target against a Predictor
with two levels, whenever the rows aren't paired. It is a check of the spreads, written in the
Test ledger, and it never picks which test of means runs. Levene's and Brown-Forsythe's tests
run beside it.

## What it assumes, and how the Toolbox checks

Rows independent, and each group's values following a normal distribution. It leans on that
last one heavily: a long tail can make two groups that vary alike look different. No check here
shows it, so its note says so, and Brown-Forsythe's test, which doesn't lean on it, sits beside
it. A group whose values are all one number has no spread, and no ratio is taken.

## Its effect size, and how to read it

The ratio of the two standard deviations, the second's over the first's, with its interval at the
run's confidence level from the F distribution. "Revenue, weekend over weekday: ratio of standard
deviations 1.32 (95% interval 1.21 to 1.44). The F-test of two variances: F = 1.74, df = 349
and 849, p = 1.6e-10."

## What it can't tell you

Why one group varies more. A large p-value is "not detected", not "the spreads are equal".

## Going further

`F = s2^2 / s1^2` on `n2 - 1` and `n1 - 1` degrees of freedom; the two-sided p-value is twice
the smaller tail. The interval for the ratio of variances is `F / F(0.975)` to `F / F(0.025)`,
and the Toolbox gives its square root, the ratio of standard deviations. SciPy has no such test,
so the Toolbox writes it on SciPy's F distribution.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.5.9 F-Test for Equality of Two
  Variances, www.itl.nist.gov/div898/handbook/eda/section3/eda359.htm. The statistic, its
  degrees of freedom, and its two-sided test.
- Wikipedia, "F-test of equality of variances",
  en.wikipedia.org/wiki/F-test_of_equality_of_variances. That it is extremely sensitive to
  departures from the normal distribution.
- NIST Dataplot Reference Manual, "Ratio of Standard Deviations Confidence Limits",
  www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/ratio_sd.htm. The interval for the
  ratio of variances from the F distribution, its square root for the ratio of standard
  deviations, and its sensitivity to departures from the normal distribution.
- SciPy's documentation of `scipy.stats.f`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.f.html. The distribution the Toolbox
  reads.
