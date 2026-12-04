# Pearson's r

Level: Green Belt
Kind: Method
Runs as: `associations.pearson`
Source checked: yes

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

- Wikipedia, "Pearson correlation coefficient",
  en.wikipedia.org/wiki/Pearson_correlation_coefficient. The measure and its range, r squared as
  the share a straight line accounts for, that outliers can mislead it, that it sees only a
  straight-line pattern and says nothing of the slope, and its interval by Fisher's
  transformation with a standard error of `1 / sqrt(n - 3)`.
- Wikipedia, "Fisher transformation", en.wikipedia.org/wiki/Fisher_transformation. `atanh(r)`,
  close to normal with a standard deviation of `1 / sqrt(n - 3)` when the two columns are
  bivariate normal, which gives the interval `tanh(atanh(r) ± 1.96 / sqrt(n - 3))`.
- SciPy's documentation of `scipy.stats.pearsonr`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pearsonr.html. The function the
  Toolbox calls for r and its interval, by Fisher's transformation by default, and r undefined
  for a column that holds one value.
