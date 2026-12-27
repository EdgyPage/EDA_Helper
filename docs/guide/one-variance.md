# Chi-square test of one standard deviation

Level: Black Belt
Kind: Method
Runs as: `suite_tests: one_variance`
Source checked: yes

## What it is

The test of whether a measure's standard deviation differs from a standard one you name, such
as a fill weight's spread against the 2 grams a specification allows. It reads the sample's
variance against the standard's on the chi-square distribution.

## When the Toolbox runs or proposes it

Only when the Run file names it, with the column and the standard deviation: a standard comes
from the business, never from the data. It doesn't run by default.

## What it assumes, and how the Toolbox checks

Rows independent, and the values following a normal distribution. It leans on that last one
heavily: how far it goes wrong depends on how heavy the values' tails are (their kurtosis), even
with many rows, and no check here shows it: read the measure's distribution fits and Q-Q plot
before trusting it. A column that holds one value repeated has no spread, so the test gives no
p-value and no interval.

## Its effect size, and how to read it

The standard deviation less the standard, in the measure's units, then the ratio of the two,
each with its chi-square interval. "Fill weight against a 2-gram standard: standard deviation
less the standard 0.4 grams (95% interval 0.2 to 0.6); ratio 1.20 (1.11 to 1.30), n = 300. The
chi-square test of one standard deviation: chi-square = 430, df = 299, p < 0.001."

## What it can't tell you

Why the spread differs from the standard.

## Going further

`T = (n - 1) s^2 / sigma0^2` on `n - 1` degrees of freedom; the two-sided p-value is twice the
smaller tail, and the interval for the standard deviation runs from `sqrt((n - 1) s^2 /
chi2(0.975))` to `sqrt((n - 1) s^2 / chi2(0.025))`. SciPy has no such test, so the Toolbox
writes it on SciPy's chi-square distribution.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.5.8 Chi-Square Test for the Variance,
  www.itl.nist.gov/div898/handbook/eda/section3/eda358.htm. The statistic, its degrees of
  freedom, its two-sided test and its interval.
- Coeurjolly, J.-F., Drouilhet, R., Lafaye de Micheaux, P., & Robineau, J.-F. (2009).
  asympTest: an R package for performing parametric statistical tests and confidence intervals
  based on the central limit theorem. Freely readable at arxiv.org/abs/0902.0506. That the
  classical tests of a variance hold up, even in large samples, only as far as the data's
  kurtosis allows.
- SciPy's documentation of `scipy.stats.chi2`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.chi2.html. The distribution the
  Toolbox reads.
