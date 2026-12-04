# Eta squared

Level: Black Belt
Kind: Method
Runs as: `effect_sizes.eta_squared`
Source checked: no

## What it is

The share of the Target's spread (its sum of squares) that lies between the groups' means rather
than within the groups: from 0, the groups' means are the same, to 1, every value is its group's
mean. It answers "how much of the variation in the Target goes with which group a row is in?"
for a Predictor with three or more levels.

## When the Toolbox runs or proposes it

explore's test grid gives it beside Welch's ANOVA, for a numeric Target against a category
Predictor, after the business-unit differences between the groups' means. It always runs.

## What it assumes, and how the Toolbox checks

Its interval comes from the F distribution, the one the ANOVA's F-test uses, and leans on the
groups varying about alike (not checked for this measure) and on each group's mean being close
to normal. When a group has fewer than 30 rows, or is too skewed for its size by Cochran's rule
(a rule made for means, borrowed here), the Toolbox uses the percentile bootstrap interval
instead and says so. It refuses groups that hold no spread within them.

## Its effect size, and how to read it

"Daily revenue differs between the five sites by as much as $40 (n = 3,000); the sites hold 12%
of its variation goes with the site (eta squared 0.12, 95% interval 0.10 to 0.14)." Read the
dollars first. Eta squared is a little high in small samples, since chance alone puts some
spread between groups; omega squared takes that out.

## What it can't tell you

Which groups differ, or by how much in dollars: read the pairwise differences for that. A large
share can come from one odd group.

## Going further

`eta squared = SS between / SS total`. The interval (Steiger 2004) finds the two
noncentralities, lambda, under which the observed F would sit at the 97.5th and the 2.5th
percentile of a noncentral F distribution, and turns each into a share as `lambda / (lambda +
n)`. When the F-test's p-value is above 0.025 the interval starts at 0. It is an interval for
the population's share, which omega squared estimates too, so both measures show the same
interval.

## Sources

- Cohen, J. (1988). Statistical Power Analysis for the Behavioral Sciences, 2nd ed., Erlbaum,
  ch. 8. The measure, as the square of the correlation ratio.
- Steiger, J. H. (2004). Beyond the F test: effect size confidence intervals and tests of close
  fit in the analysis of variance and contrast analysis. Psychological Methods, 9(2), 164-182.
  The interval.
- statsmodels' `anova_lm` sums of squares, which the Toolbox's own software checks compare it
  with.
