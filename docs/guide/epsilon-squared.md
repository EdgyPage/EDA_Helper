# Epsilon squared (Kruskal-Wallis)

Level: Beyond
Kind: Method
Runs as: `effect_sizes.epsilon_squared`
Source checked: yes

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
within itself and the interval centred on the estimate (see "The bootstrap interval"). It
refuses groups whose values are all one value.

## Its effect size, and how to read it

"Order times differ between the four sites (medians 2.1 to 3.4 days, n = 800); 9% of the spread
in the ranks of order time goes with the site (epsilon squared 0.09, 95% interval 0.05 to
0.13)." Read the medians in days first. Like eta squared, it is not corrected for chance: where
the groups differ by chance alone it still reads above 0, about (k - 1) / (n - 1) with k groups
and n rows, since H's mean is then about k - 1, so it runs high with many small groups.

## What it can't tell you

Which groups differ, or by how much in the Target's units. Kruskal-Wallis compares whole
distributions, so the Toolbox words its result as a difference in distribution, never in
medians.

## Going further

`epsilon squared = H / ((n^2 - 1) / (n + 1))`, which is `H / (n - 1)`, with H the Kruskal-Wallis
statistic (Tomczak and Tomczak 2014). H is `n - 1` times the ranks' sum of squares between the
groups over their total sum of squares, so epsilon squared is that share itself. With ranks 1 to
3 in one group and 4 to 6 in the other, H = 27 / 7 and epsilon squared is 0.77.

## Sources

- Tomczak, M., & Tomczak, E. (2014). The need to report effect size estimates revisited. An
  overview of some recommended measures of effect size. Trends in Sport Sciences, 1(21), 19-25.
  Freely readable at tss.awf.poznan.pl/pdf-188960-110189?filename=The-need-to-report-effect.pdf,
  page 24. Epsilon squared for Kruskal-Wallis, `H / ((n^2 - 1) / (n + 1))`, from 0 to 1.
- Wikipedia, "Kruskal-Wallis test", en.wikipedia.org/wiki/Kruskal%E2%80%93Wallis_test. The test
  (Kruskal and Wallis 1952), H as `n - 1` times the ranks' sum of squares between the groups over
  their total, and that it compares whole distributions, reading as a test of medians only when
  the groups' shapes and spreads are alike.
