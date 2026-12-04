# Spearman's rho

Level: Black Belt
Kind: Method
Runs as: `associations.spearman`
Source checked: yes

## What it is

Pearson's r of the two columns' ranks: how steadily one column rises (or falls) as the other
rises, whether or not along a straight line, from -1 to 1. It answers "when one is higher, is
the other usually higher too?" An ordered category, such as small, medium and large, is read by
its levels' order.

## When the Toolbox runs or proposes it

explore's association matrix gives it for every pair of number columns, beside Pearson's r, and
for an ordered category against a number, a yes/no column or another ordered category. It always
runs, on the rows where both columns have a value.

## What it assumes, and how the Toolbox checks

Only that the columns' order means something. Extreme values move it little, since only their
rank counts. Its interval is Fisher's z, as Pearson's r's is, but a little wider (a variance of
1.06 / (n - 3) in place of 1 / (n - 3)), an approximation: an ordered category with few levels
has many ties, which the Toolbox doesn't correct for, so read its interval as rough there. A
column that holds one value in the rows both columns have has no rho, and the matrix says so.

## Its effect size, and how to read it

rho is itself the effect size. "Deliveries that travel farther tend to take longer (Spearman's
rho 0.38, 95% interval 0.33 to 0.43, n = 1,200)." When rho's interval lies above Pearson's r's,
look at the scatter: the two may rise together along a curve, or a few extreme values may pull r
down.

## What it can't tell you

That one makes the other change, or by how much one changes per unit of the other. A pattern that
rises and then falls can give a rho near 0.

## Going further

The ranks replace each value by its place in order, ties sharing the mean of their places.
Fisher's z, `atanh(rho)`, is close to normal with a variance of about 1.06 / (n - 3) (Fieller,
Hartley and Pearson, 1957, as Wikipedia's article gives it for testing rho against zero), a
little wider than Pearson's 1 / (n - 3); the Toolbox uses the same variance for the interval,
`tanh(atanh(rho) ± 1.96 sqrt(1.06 / (n - 3)))`.

## Sources

- Wikipedia, "Spearman's rank correlation coefficient",
  en.wikipedia.org/wiki/Spearman%27s_rank_correlation_coefficient. The measure as Pearson's r of
  the ranks, ties given the mean of their places, that extreme values move it less than r, and,
  in its section on testing rho against zero, Fisher's z with the 1.06 factor:
  `z = sqrt((n - 3) / 1.06) atanh(rho)`.
- SciPy's documentation of `scipy.stats.spearmanr`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html. The function the
  Toolbox calls for rho, from -1 to 1, and undefined for a column that holds one value.
