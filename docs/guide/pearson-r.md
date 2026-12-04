# Pearson's r

Level: Green Belt
Kind: Method
Runs as: `associations.pearson`
Source checked: no

## What it is

How closely two number columns follow a straight line together, from -1 (one falls exactly as
the other rises) through 0 (no straight-line pattern) to 1 (they rise together exactly). It
answers "when one of these is higher, is the other higher or lower, and how steadily?"

## When the Toolbox runs or proposes it

explore's association matrix gives it for every pair of number columns among the run's Targets
and Predictors, beside Spearman's rho. It always runs. The matrix reads only the rows where both
columns have a value, and states how many rows each measure used.

## What it assumes, and how the Toolbox checks

Its interval (Fisher's z) leans on the two columns being roughly normal together; the Toolbox
doesn't check this, so read Spearman's rho beside it, which doesn't lean on it. A few extreme
values can move r a long way. A column that holds one value in the rows both columns have has
no r, and the matrix says so instead of giving a number. It needs at least 4 such rows.

## Its effect size, and how to read it

r is itself the effect size. "Days a delivery takes and the distance travelled go together
(Pearson's r 0.42, 95% interval 0.37 to 0.47, n = 1,200)." Its square, 0.18, is the share of one
column's spread a straight line through the other accounts for. For the size of the change in
business units, read the models' slopes.

## What it can't tell you

That one makes the other change: both may follow a third thing. A pattern that bends (rises, then
falls) can give an r near 0. r says how steady the line is, not how steep: a tiny slope can have
an r near 1.

## Sources

- Wikipedia, "Pearson correlation coefficient": the measure, and its interval by Fisher's
  transformation.
- Wikipedia, "Fisher transformation": the interval, `tanh(atanh(r) ± 1.96 / sqrt(n - 3))`.
- SciPy's documentation of `scipy.stats.pearsonr`, which the Toolbox calls for r and its
  interval.
