# Epsilon squared (Kruskal-Wallis), bias-corrected

Level: Beyond
Kind: Method
Runs as: `effect_sizes.epsilon_squared`
Source checked: yes

## What it is

The effect size of the Kruskal-Wallis test: the share of the spread of the values' ranks that
lies between the groups, less the share chance alone puts there, from 0 to 1. Kruskal-Wallis
ranks every value from smallest to largest and asks whether some groups hold higher ranks than
others; epsilon squared says how much higher.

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

"Order times differ between the four sites (medians 2.1 to 3.4 days, n = 800); beyond what
chance alone would put there, 9% of the spread in the ranks of order time goes with the site
(epsilon squared, bias-corrected, 0.09, 95% interval 0.05 to 0.13)." Read the medians in days
first. It is corrected for chance, as omega squared corrects eta squared: where the groups differ
by chance alone, H's mean is about k - 1 with k groups, so the uncorrected share H / (n - 1)
reads about (k - 1) / (n - 1) and runs high with many small groups. The Toolbox takes that
k - 1 out of H. An estimate that would fall below 0, because the groups differ less than chance
would make them, is 0.

## What it can't tell you

Which groups differ, or by how much in the Target's units. Kruskal-Wallis compares whole
distributions, so the Toolbox words its result as a difference in distribution, never in
medians.

## Going further

`epsilon squared = max(0, (H - k + 1) / (n - k))`, with H the Kruskal-Wallis statistic, k the
groups and n the rows: Tomczak and Tomczak's (2014) eta squared H. H is `n - 1` times the ranks'
sum of squares between the groups over their total sum of squares, so the uncorrected share is
`H / (n - 1)`, their epsilon squared. Taking out the k - 1 that chance puts in H is the same as
taking (k - 1) of the ranks' mean squares within the groups out of their sum of squares between,
the same kind of correction omega squared makes. Tomczak and Tomczak call the corrected share
eta squared H; the Toolbox keeps the name epsilon squared, which its Reports already used, and
marks it bias-corrected, as it marks the corrected eta. With ranks 1 to 3 in one group and 4 to
6 in the other, H = 27 / 7, so epsilon squared is (27 / 7 - 1) / (6 - 2) = 0.71, where
uncorrected it would be 0.77. Its interval is the bootstrap's centred on the estimate (see "The bootstrap interval").

## Sources

- Tomczak, M., & Tomczak, E. (2014). The need to report effect size estimates revisited. An
  overview of some recommended measures of effect size. Trends in Sport Sciences, 1(21), 19-25.
  Freely readable at tss.awf.poznan.pl/pdf-188960-110189?filename=The-need-to-report-effect.pdf,
  page 24. Epsilon squared for Kruskal-Wallis, `H / ((n^2 - 1) / (n + 1))`, from 0 to 1, and
  eta squared H, `(H - k + 1) / (n - k)`, from 0 to 1, citing Cohen, B. H. (2008), Explaining
  Psychological Statistics, 3rd ed.
- Wikipedia, "Kruskal-Wallis test", en.wikipedia.org/wiki/Kruskal%E2%80%93Wallis_test. The test
  (Kruskal and Wallis 1952), H as `n - 1` times the ranks' sum of squares between the groups over
  their total, and that it compares whole distributions, reading as a test of medians only when
  the groups' shapes and spreads are alike.
