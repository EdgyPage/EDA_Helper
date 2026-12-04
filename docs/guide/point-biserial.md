# The point-biserial r

Level: Black Belt
Kind: Method
Runs as: `associations.point_biserial`
Source checked: yes

## What it is

Pearson's r between a yes/no column, counted as 0 for no and 1 for yes, and a number column,
from -1 to 1. It answers "do the rows marked yes tend to have higher (or lower) values of the
number, and how cleanly do the two sets of values separate?"

## When the Toolbox runs or proposes it

explore's association matrix gives it for every yes/no column against every number column among
the run's Targets and Predictors. It always runs, on the rows where both have a value.

## What it assumes, and how the Toolbox checks

It is Pearson's r, so its interval (Fisher's z) leans on the number being roughly normal within
each of yes and no; the Toolbox doesn't check this. It also depends on how the rows split
between yes and no: the same gap between the two groups' means gives a smaller r when yes is
rare. A column with one value in the rows both have has no r, and the matrix says so.

## Its effect size, and how to read it

"Returned orders were larger (point-biserial r 0.18, 95% interval 0.14 to 0.22,
n = 2,400)." For the gap in business units, read the test grid's difference in means between
yes and no, which explore gives with Welch's t-test.

## What it can't tell you

That the number makes the yes happen, or the other way. A rare yes keeps r small even when the gap
between the groups is large, so compare r only between columns with similar shares of yes.

## Going further

`r = (mean of yes - mean of no) / s × sqrt(p (1 - p))`, s the number's standard deviation over
all rows (divided by n, not n - 1) and p the share of yes: the gap between the means in standard
deviations, shrunk by how unevenly the rows split.

## Sources

- Wikipedia, "Point-biserial correlation coefficient",
  en.wikipedia.org/wiki/Point-biserial_correlation_coefficient. The measure, its formula with the
  standard deviation divided by n, that it equals Pearson's r with the yes/no column given two
  values, and that the further the split is from half and half, the narrower its range.
- SciPy's documentation of `scipy.stats.pointbiserialr`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pointbiserialr.html. The function the
  Toolbox's own software checks compare it with, which gives the same result as `pearsonr`.
