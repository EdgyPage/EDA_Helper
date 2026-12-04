# The energy distance between the Split's parts

Level: Beyond
Kind: Method
Runs as: `split.split_of`
Source checked: yes

## What it is

One number for how far apart two parts of the Split lie across all their number columns at
once. The standardized mean difference and the KS statistic look at one column at a time, so
they can miss parts that match column by column but differ in how the columns go together (big
orders far away in one part, big orders nearby in the other). The energy distance compares the
rows as points with every number column as one coordinate: 0 when the two parts are spread
alike, and larger the more they differ, in any way.

## When the Toolbox runs or proposes it

Whenever the Split is made, in prepare: once for the Training part against the Validation part,
and once against the Confirmation part, over every number column the Split checks (never a
Target). It always runs, on a stated, seeded sample of at most 5,000 rows from each part, and
changes nothing by itself. With no number column to check, it gives none.

## What it assumes, and how the Toolbox checks

Each column is standardized first (its mean taken away, divided by its standard deviation), so
a column in dollars doesn't outweigh one in days. Only rows with a value in every number column
count. The sample of 5,000 rows a part keeps the work small (the distances between every pair
of rows are measured) and is stated in the Report with its seed, as every sample is.

## Its effect size, and how to read it

It has no fixed scale: it grows with the number of columns and with how they differ. Read it by
comparison: the two held-out parts against each other ("Validation 0.004, Confirmation 0.021":
the Confirmation part lies further from the Training part), before and after a redraw, or a
Split made one way against one made another. A value near 0 beside small per-column checks says
the parts match; a larger one beside small per-column checks says they differ in how the
columns go together.

## What it can't tell you

Which columns differ, or how: look at the per-column checks and the parts' quantiles for that.
And, on a sample, a small value is measured with some noise of its own.

## Going further

With X and X' two rows drawn from one part, Y and Y' from the other, and |...| the straight-line
distance between two rows, the energy distance is 2 E|X - Y| - E|X - X'| - E|Y - Y'|: twice the
mean distance between the parts, less the mean distance within each. It is 0 only when the two
distributions are the same (Székely and Rizzo), which a difference in means alone can't promise.
Some write this quantity as D² and call its square root the energy distance; the Toolbox gives
D² itself.

## Sources

- Wikipedia, "Energy distance", en.wikipedia.org/wiki/Energy_distance. The formula
  `2 E|X - Y| - E|X - X'| - E|Y - Y'|` as D², with the energy distance its square root (Székely
  and Rizzo 2013), that it is 0 only when the two distributions are the same, its form for rows
  of several columns with the straight-line distance, and the two-sample statistic from the
  mean distances between and within the samples.
- SciPy's documentation of `scipy.spatial.distance.cdist`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.cdist.html. The distance
  between each pair of rows from two sets, straight-line by default, which the Toolbox calls.
