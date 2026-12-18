# One-proportion test

Level: Green Belt
Kind: Method
Runs as: `suite_tests: one_proportion`
Source checked: yes

## What it is

The test of whether a yes/no column's share of yes differs from a standard share you name, such
as a late-order rate against a 5% service target. The Toolbox uses the exact binomial test, which
counts the chance of each number of yes under the standard share, so it holds for any number of
rows.

## When the Toolbox runs or proposes it

Only when the Run file names it, with the column and the standard share: a standard comes from
the business, never from the data. It doesn't run by default.

## What it assumes, and how the Toolbox checks

Rows independent of each other, each with the same chance of yes. Not checked: rows of one Unit,
or of one busy week, may move together.

## Its effect size, and how to read it

The share of yes less the standard, in percentage points, with the exact (Clopper-Pearson)
interval. "Late orders against the 5% standard: share of yes less the standard 1.4 points (95%
interval 0.6 to 2.3), n = 3,400. The one-proportion test: 218 yes, p < 0.001."

## What it can't tell you

Why the share differs from the standard, or whether the standard is the right one.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 7.2.4 Does the proportion of defectives meet
  requirements?, www.itl.nist.gov/div898/handbook/prc/section2/prc24.htm. The test of one
  proportion against a standard, there by the normal approximation, valid only for large N.
- Wikipedia, "Binomial test", en.wikipedia.org/wiki/Binomial_test. The exact test, and its
  two-sided p-value from the outcomes no more likely than the one seen.
- SciPy's documentation of `scipy.stats.binomtest`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html, and of its
  `proportion_ci`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats._result_classes.BinomTestResult.proportion_ci.html.
  The function the Toolbox calls, and its exact (Clopper-Pearson) interval, the default.
