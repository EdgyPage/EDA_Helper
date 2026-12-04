# Epsilon squared (Kruskal-Wallis)

Level: Beyond
Kind: Method
Runs as: `effect_sizes.epsilon_squared`
Source checked: no

## What it is

The effect size of the Kruskal-Wallis test: the share of the spread of the values' ranks that
lies between the groups, from 0 to 1. Kruskal-Wallis ranks every value from smallest to largest
and asks whether some groups hold higher ranks than others; epsilon squared says how much
higher.

## When the Toolbox runs or proposes it

explore's test grid runs Kruskal-Wallis beside Welch's ANOVA for every numeric Target against a
category Predictor, as a check that a result doesn't rest on a few extreme values, and gives
epsilon squared with it.

## What it assumes, and how the Toolbox checks

Ranks need nothing of the values' shape, so skew and outliers don't trouble it. No analytic
interval exists, so its interval is always the percentile bootstrap's, each group resampled
within itself. It refuses groups whose values are all one value.

## Its effect size, and how to read it

"Order times differ between the four sites (medians 2.1 to 3.4 days, n = 800); 9% of the spread
in the ranks of order time goes with the site (epsilon squared 0.09, 95% interval 0.05 to
0.13)." Read the medians in days first.

## What it can't tell you

Which groups differ, or by how much in the Target's units. Kruskal-Wallis compares whole
distributions, so the Toolbox words its result as a difference in distribution, never in
medians.

## Going further

`epsilon squared = H / ((n^2 - 1) / (n + 1))`, which is `H / (n - 1)`, with H the Kruskal-Wallis
statistic (Kelley 1935; Tomczak and Tomczak 2014). With ranks 1 to 3 in one group and 4 to 6 in
the other, H = 27 / 7 and epsilon squared is 0.77.

## Sources

- Kelley, T. L. (1935). An unbiased correlation ratio measure. Proceedings of the National
  Academy of Sciences, 21(9), 554-559. The measure.
- Tomczak, M., & Tomczak, E. (2014). The need to report effect size estimates revisited. Trends
  in Sport Sciences, 1(21), 19-25. The form for Kruskal-Wallis.
- Kruskal, W. H., & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis.
  Journal of the American Statistical Association, 47(260), 583-621. The test.
