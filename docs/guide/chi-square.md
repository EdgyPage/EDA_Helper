# Chi-square test

Level: Green Belt
Kind: Method
Runs as: `suite_tests: chi_square`
Source checked: yes

## What it is

The test of whether two category columns are related: it compares each cell of their table of
counts with the count it would hold if they were unrelated (its expected count), and asks
whether the gaps are larger than chance would make them. With a yes/no Target it asks whether
the share of yes differs between the Predictor's levels.

## When the Toolbox runs or proposes it

explore's test grid runs it on every yes/no Target against a Predictor with three or more
levels, and on every category Target against any category, yes/no or ordered Predictor, when
every expected count is 5 or more. When one is under 5, Fisher's exact test runs in place of
it, and its note says so. A level with no rows is left out of the table.

## What it assumes, and how the Toolbox checks

- **Rows independent of each other.**
- **Every expected count 5 or more.** Checked; where it fails, Fisher's exact test runs
  instead.

It runs without Yates' correction, so with a 2-by-2 table it matches the two-proportion z-test.

## Its effect size, and how to read it

For a yes/no Target, first, in percentage points (a share of 0.062 is 6.2 points; the Data
packet keeps the share): the largest gap
between two levels' shares of yes, the highest less the lowest, with Newcombe's interval widened for every pair of levels
(Bonferroni), since that pair was picked for its gap. Then, for every table, Cramér's V,
bias-corrected, from 0 to 1, with its bootstrap interval (see "Cramér's V"). "Late orders by
site: largest gap between two levels' shares of yes (south less east) 6.2 percentage points
(95% interval 2.0 to 10.4); Cramér's V 0.07 (0.04 to 0.10). The chi-square test: chi-square =
19.1, df = 2, p < 0.001, n = 3,400." A category Target has no units, so only V is given, and its
Predictors are ranked by V.

## What it can't tell you

Which cells differ most (read the table), or why the columns go together.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 7.4.5 How can we compare the results of
  classifying according to several categories?,
  www.itl.nist.gov/div898/handbook/prc/section4/prc45.htm. The test of independence, its
  expected counts and its degrees of freedom.
- SciPy's documentation of `scipy.stats.chi2_contingency`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.chi2_contingency.html. The function
  the Toolbox calls, Yates' correction, and the often quoted guideline of 5 in each cell.
- Wikipedia, "Pearson's chi-squared test",
  en.wikipedia.org/wiki/Pearson%27s_chi-squared_test. The statistic, the rule of 5 or more in
  each cell, and the 2-by-2 test's match with the z-test of two proportions.
- statsmodels' documentation of `statsmodels.stats.proportion.confint_proportions_2indep`,
  www.statsmodels.org/stable/generated/statsmodels.stats.proportion.confint_proportions_2indep.html.
  Newcombe's interval for the gap between two shares, which the Toolbox calls.
- Wikipedia, "Bonferroni correction", en.wikipedia.org/wiki/Bonferroni_correction. Widening an
  interval for every pair it could have been picked from.
