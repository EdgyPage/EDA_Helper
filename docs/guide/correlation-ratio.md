# The correlation ratio, eta

Level: Black Belt
Kind: Method
Runs as: `associations.correlation_ratio`
Source checked: yes

## What it is

How much of a number column's spread goes with which level of a category a row is in, from 0
(the levels' means differ no more than chance would make them) to 1 (every value is its level's
mean, the number not varying within any level). It is the square root of omega squared: eta
squared, the share of the number's sum of squares that lies between the levels' means, less what
chance alone puts there, the way Cramér's V is corrected for chance. It answers "does knowing
the category tell me much about the number?", the way Pearson's r does for two numbers, but
without needing the levels in any order.

## When the Toolbox runs or proposes it

describe's and explore's association matrices give it for every category column against every
number column, explore's among the run's Targets and Predictors. It always runs, on the rows
where both have a value. A level with one row is left out, and the matrix's note says how many
were.

## What it assumes, and how the Toolbox checks

Its interval is the square root of omega squared's (see that entry): from the F distribution,
or the percentile bootstrap centred on the estimate when a level has under 30 rows or is too
skewed for its size (Cochran's rule, in the eta squared entry). Both are for the population's
share, which omega squared estimates. Uncorrected, eta is high when there are many levels and
few rows each, since chance alone puts spread between their means: 150 suppliers over 20,000
rows give an uncorrected eta near 0.09 to any number at all, enough to rank among the strongest
pairs. When the number doesn't vary within any level, eta would be 1 but no interval can be
made, so the matrix gives none and says why.

## Its effect size, and how to read it

"Daily revenue goes with the site (correlation ratio eta, bias-corrected, 0.35, 95% interval
0.32 to 0.38, n = 3,000)": its square, 0.12, is the share of revenue's variation that goes with
the site beyond chance. For which sites differ, and by how many dollars, read the test grid's
differences between them.

## What it can't tell you

Which levels differ, or in which direction: eta has no sign. One odd level can make it large. It
isn't on the same scale as Pearson's r or Cramér's V, so don't rank it against them.

## Going further

`eta squared = SS between / SS total`, the R squared of a one-way ANOVA of the number on the
category; the Toolbox's eta is the square root of `omega squared = (SS between - (k - 1) MS
within) / (SS total + MS within)`, with k levels (see the omega squared entry), 0 where that
would fall below 0: an eta of 0 means the levels' means differ no more than chance alone
would make them. eta is asymmetric: it measures the number from the category, not the
reverse.

## Sources

- Wikipedia, "Correlation ratio", en.wikipedia.org/wiki/Correlation_ratio. The measure, eta
  squared as the groups' sum of squares over the total, its range of 0 (no spread among the
  levels' means) to 1 (no spread within the levels).
- Wikipedia, "Effect size", en.wikipedia.org/wiki/Effect_size, section "Eta-squared". That eta
  squared overstates the population's share, less so in larger samples.
- The Statistics guide's omega squared entry, for the correction and its sources, and its eta
  squared entry, for the interval and its sources.
