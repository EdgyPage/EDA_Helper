# Omega squared

Level: Beyond
Kind: Method
Runs as: `effect_sizes.omega_squared`
Source checked: no

## What it is

Eta squared with a correction for the spread that chance alone puts between groups: the share of
the Target's variation that goes with the groups, estimated for the population rather than this
sample. It is a little smaller than eta squared. Where the groups' means differ less than chance
would make them, the correction would take it below 0, and the Toolbox gives 0 instead, as is
conventional.

## When the Toolbox runs or proposes it

explore's test grid gives it beside Welch's ANOVA, for a numeric Target against a category
Predictor, after the business-unit differences between the groups' means.

## What it assumes, and how the Toolbox checks

The same as eta squared: groups that vary about alike, and, for its analytic interval, each
group's mean close to normal. When a group has fewer than 30 rows, or is too skewed for its size
by Cochran's rule, the Toolbox uses the percentile bootstrap interval instead and says so.

## Its effect size, and how to read it

"11% of daily revenue's variation goes with the site (omega squared 0.11, 95% interval 0.10 to
0.14, n = 3,000)", given after the differences in dollars. The interval is the one eta squared
shows: it is for the population's share, which both measures estimate. A value of 0 reads as
"about none": the groups differ no more than chance would make them.

## What it can't tell you

Which groups differ, or by how much in the Target's units.

## Going further

`omega squared = (SS between - (k - 1) MS within) / (SS total + MS within)`, with k groups and
`MS within = SS within / (n - k)` (Hays 1963; Olejnik and Algina 2003). With groups 1 to 3, 4 to
6 and 7 to 9, SS between is 54 and SS within 6, so omega squared is 52 / 61 = 0.852 against eta
squared's 0.9. Its interval is Steiger's noncentral F interval for the population's share, the
one eta squared shows.

## Sources

- Hays, W. L. (1963). Statistics for Psychologists. Holt, Rinehart and Winston. The measure.
- Olejnik, S., & Algina, J. (2003). Generalized eta and omega squared statistics. Psychological
  Methods, 8(4), 434-447. The formula for a one-way design.
- Steiger, J. H. (2004). Psychological Methods, 9(2), 164-182. The interval.
