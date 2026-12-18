# Two-proportion z-test

Level: Green Belt
Kind: Method
Runs as: `suite_tests: two_proportions`
Source checked: yes

## What it is

The test of whether two groups' shares of yes differ by more than chance, such as the share of
late orders on weekends and on weekdays. Under no gap the two groups share one rate, the pooled
share; the test measures the gap in standard errors of that pooled share.

## When the Toolbox runs or proposes it

explore's test grid runs it on every yes/no Target against a Predictor with two levels, when
every expected count of the 2-by-2 table is 5 or more. When one is under 5, Fisher's exact test
runs in place of it, and its note says so.

## What it assumes, and how the Toolbox checks

- **Rows independent of each other.**
- **Every expected count 5 or more**, the count each cell would hold if the Predictor and the
  Target were unrelated. Checked; where it fails, Fisher's exact test runs instead.

## Its effect size, and how to read it

The difference in shares of yes first, in percentage points (a share of 0.041 is 4.1 points;
the Data packet keeps the share), the second level less the first, with Newcombe's interval;
then the odds ratio with its exact interval.
"Late orders, weekend yes less no: difference in shares of yes 4.1 percentage points (95%
interval 1.2 to 7);
odds ratio 1.31 (1.08 to 1.59). The two-proportion z-test: z = 2.8, p = 0.005, n = 3,400."

## What it can't tell you

Why the shares differ, or that the Predictor makes orders late.

## Going further

`z = (p2 - p1) / sqrt(p(1 - p)(1/n1 + 1/n2))`, with `p` the pooled share. Its square is the
chi-square statistic of the 2-by-2 table without Yates' correction, so the two tests agree. The
Toolbox calls statsmodels' `proportions_ztest`, and its own software checks hold z to that
formula worked by hand.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 7.3.3 How can we determine whether two
  processes produce the same proportion of defectives?,
  www.itl.nist.gov/div898/handbook/prc/section3/prc33.htm. The pooled z-test, and Fisher's
  exact test for small samples.
- Wikipedia, "Two-proportion Z-test", en.wikipedia.org/wiki/Two-proportion_Z-test. The
  statistic, its match with the chi-square test of the 2-by-2 table, and exact tests for small
  counts (its own rule of thumb asks for more than 10 yes and 10 no in each group).
- SciPy's documentation of `scipy.stats.chi2_contingency`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.chi2_contingency.html. The often
  quoted guideline of an expected count of 5 in each cell, the rule the Toolbox checks.
- statsmodels' documentation of `statsmodels.stats.proportion.proportions_ztest`,
  www.statsmodels.org/stable/generated/statsmodels.stats.proportion.proportions_ztest.html. The
  function the Toolbox calls, and its same p-value as the chi-square test.
- statsmodels' documentation of `statsmodels.stats.proportion.confint_proportions_2indep`,
  www.statsmodels.org/stable/generated/statsmodels.stats.proportion.confint_proportions_2indep.html.
  Newcombe's interval for the difference in shares.
- SciPy's documentation of `scipy.stats.contingency.odds_ratio`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.contingency.odds_ratio.html, and of
  its `confidence_interval`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats._result_classes.OddsRatioResult.confidence_interval.html.
  The conditional odds ratio, and its exact interval.
