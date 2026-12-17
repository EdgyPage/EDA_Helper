# Eta squared

Level: Black Belt
Kind: Idea
Runs as: an Idea
Source checked: yes

## What it is

The share of the Target's spread (its sum of squares) that lies between the groups' means rather
than within the groups: from 0, the groups' means are the same, to 1, every value is its group's
mean. It answers "how much of the variation in the Target goes with which group a row is in?"
for a Predictor with three or more levels. It counts the spread chance alone puts between
groups as if it went with the groups, which omega squared and the correlation ratio take
out.

## When the Toolbox runs or proposes it

The Toolbox reports no eta squared of its own. explore's test grid gives omega squared beside
Welch's ANOVA, and Describe's and Explore's correlation ratio is the square root of omega
squared. Omega squared is eta squared less what chance alone puts between groups; the
correlation ratio is its square root, and shows the square root of its interval. The interval
this entry sets out is the one omega squared shows.

## What it assumes, and how the Toolbox checks

The interval comes from the F distribution, the one the ANOVA's F-test uses, and leans on the
groups varying about alike (not checked for this measure) and on each group's mean being close
to normal. When omega squared or the correlation ratio shows it and a group has fewer than 30
rows, or is too skewed for its size by Cochran's rule (more than 25 times its squared skew in
rows, a rule made for means, borrowed here), the Toolbox uses the percentile bootstrap interval
instead, centred on the estimate (see "The bootstrap interval"), and says so. Both refuse
groups that hold no spread within them.

## Its effect size, and how to read it

A share from 0 to 1: eta squared 0.12 says 12% of the Target's variation goes with the
groups, in this sample. It is high where the groups are many and small: 60 groups of 12 rows
drawn from one normal, which differ by chance alone, give eta squared 0.062, and omega
squared 0. With 3,000 rows in five groups the two are near alike, 0.120 against 0.119.

## What it can't tell you

Which groups differ, or by how much in dollars: read the pairwise differences for that. A large
share can come from one odd group.

## Going further

`eta squared = SS between / SS total`. The interval (Steiger 2004) finds the two
noncentralities, lambda, under which the observed F would sit at the 97.5th and the 2.5th
percentile of a noncentral F distribution, and turns each into a share as `lambda / (lambda +
n)`, with n the rows. When the F-test's p-value is above 0.025 the interval starts at 0. It is
an interval for the population's share, which omega squared estimates, so omega squared shows
it. Steiger sets the method out for groups of equal size; the Toolbox uses it
whatever the groups' sizes.

## Sources

- Wikipedia, "Effect size", en.wikipedia.org/wiki/Effect_size, section "Eta-squared". The
  measure, `SS between / SS total`, and that it overstates the population's share, less so in
  larger samples.
- Wikipedia, "Correlation ratio", en.wikipedia.org/wiki/Correlation_ratio. Eta squared as the
  square of the correlation ratio: the groups' sum of squares over the total.
- Steiger, J. H. (2004). Beyond the F test: effect size confidence intervals and tests of close
  fit in the analysis of variance and contrast analysis. Psychological Methods, 9(2), 164-182.
  Freely readable from the author's site at www.statpower.net/Steiger%20Biblio/Steiger04.pdf,
  pages 168 to 170. The noncentral F interval, its lower limit at 0 when the F-test's p-value is
  above 0.025, and the share as `lambda / (lambda + n)` (equations 16 and 17).
- statsmodels' documentation of `anova_lm`,
  www.statsmodels.org/stable/generated/statsmodels.stats.anova.anova_lm.html. The sums of
  squares the Toolbox's own software checks compare it with.
