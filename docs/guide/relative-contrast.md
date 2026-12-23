# Relative contrast

Level: Black Belt
Kind: Method
Runs as: `reduction.fit_neighbour_space`
Source checked: no

## What it is

How much farther a row's farthest row is than its nearest, as a multiple of the nearest distance.
It asks whether "the nearest rows" means anything in this data. Near 0, every row is about as far
away as any other, so the nearest are hardly more alike than the rest.

## When the Toolbox runs or proposes it

The explore Workflow measures it each time it fits k-nearest neighbours (kNN), on the scaled
columns that model reads. Where kNN reads principal components in place of the columns, it is
measured again on those. The Model card gives both.

## What it assumes, and how the Toolbox checks

It is the median over 200 Training rows, each compared with every row of a seeded sample of at most
5,000 of the Training rows the model keeps, with any that class balancing added. Repeated rows are
counted once. Where all the rows are alike there is no distance to compare, and the card shows no
contrast.

## Its effect size, and how to read it

The multiple itself. A relative contrast of 4 says a row's farthest row is five times as far away
as its nearest: the nearest distance, and four times that again. A larger contrast on the
components than on the columns says the components make the nearest rows stand out more.

## What it can't tell you

Whether kNN predicts well. No limit on it refuses the model, and the Validation scores decide. It
grows with the number of rows, so don't compare it between samples of different sizes.

## Going further

As columns that vary on their own are added, every distance grows and the differences between them
matter less, so the contrast shrinks toward 0. Columns that repeat each other don't do this: the
intrinsic dimension counts, not the number of columns.

## Sources

- Beyer, Goldstein, Ramakrishnan and Shaft (1999), "When Is 'Nearest Neighbor' Meaningful?", ICDT,
  LNCS 1540, pages 217 to 235, doi:10.1007/3-540-49257-7_15: the farthest distance approaching the
  nearest as the columns grow.
