# The correlation ratio, eta

Level: Black Belt
Kind: Method
Runs as: `associations.correlation_ratio`
Source checked: yes

## What it is

How much of a number column's spread goes with which level of a category a row is in, from 0
(every level has the same mean) to 1 (every value is its level's mean, the number not varying
within any level). It is the square root of
eta squared, the share of the number's sum of squares that lies between the levels' means. It
answers "does knowing the category tell me much about the number?", the way Pearson's r does for
two numbers, but without needing the levels in any order.

## When the Toolbox runs or proposes it

explore's association matrix gives it for every category column against every number column
among the run's Targets and Predictors. It always runs, on the rows where both have a value. A
level with one row is left out, and the matrix's note says how many were.

## What it assumes, and how the Toolbox checks

Its interval is the square root of eta squared's (see that entry): from the F distribution, or
the percentile bootstrap when a level has under 30 rows or is too skewed for its size (Cochran's
rule, in that entry). That interval is for the population's share, so it can sit a little below
the sample's eta, and runs from 0 to 0 when the levels differ no more than chance would make
them. eta is a little high when there are many levels and few rows, since chance alone puts some
spread between levels. When the number doesn't vary within any level, eta would be 1 but no
interval can be made, so the matrix gives none and says why.

## Its effect size, and how to read it

"Daily revenue goes with the site (correlation ratio eta 0.35, 95% interval 0.32 to 0.38,
n = 3,000)": eta squared, 0.12, is the share of revenue's variation that goes with the site. For
which sites differ, and by how many dollars, read the test grid's differences between them.

## What it can't tell you

Which levels differ, or in which direction: eta has no sign. One odd level can make it large. It
isn't on the same scale as Pearson's r or Cramér's V, so don't rank it against them.

## Going further

`eta squared = SS between / SS total`, the R squared of a one-way ANOVA of the number on the
category. eta is asymmetric: it measures the number from the category, not the reverse.

## Sources

- Wikipedia, "Correlation ratio", en.wikipedia.org/wiki/Correlation_ratio. The measure, eta
  squared as the groups' sum of squares over the total, its range of 0 (no spread among the
  levels' means) to 1 (no spread within the levels).
- Wikipedia, "Effect size", en.wikipedia.org/wiki/Effect_size, section "Eta-squared". That eta
  squared overstates the population's share, less so in larger samples.
- The Statistics guide's eta squared entry, for the interval and its sources.
