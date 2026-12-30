# Gaussian graphical model

Level: Beyond
Kind: Method
Runs as: `graphical_models.gaussian_graphical_model_of`
Source checked: yes

## What it is

An undirected graph of relationships fitted from number columns. An edge shows an estimated
association after adjusting for every other number column in the model. For example, a link
between delivery delay and daily order volume may disappear after accounting for staffing.

## When the Toolbox runs or proposes it

The method fits a graph for the number columns supplied to it. It draws a seeded sample of
up to 200,000 Training rows and returns one edge for each pair that reaches the display
threshold. The sample size counts rows drawn. The fit's row count is how many of those rows
have a finite value in every supplied number column.

## What it assumes, and how the Toolbox checks

- The fit uses sampled rows with a finite value in each number column. It leaves out
  columns that have the same value on every complete row.
- Where a column and its own transform, such as its log, are both offered, explore fits one of
  the two and the Report says which. Their ranks say the same thing, so fitting both would split
  each relationship between them.
- It ranks the values within each remaining column and maps those ranks to the normal
  scale. Equal values share the mean of their ranks. This reduces the influence of skewed
  scales.
- The model divides the complete sampled rows into five groups, keeping all rows from one
  Unit, such as one order, together. For each fold, it fits on four groups and scores
  candidate penalties on the group held aside. This needs at least five Units and two
  varying number columns. If one held-aside group contains all of a column's variation,
  the other four groups cannot estimate that column's relationships. The method reports
  why it skipped the graph when any fold has this problem or the chosen penalty cannot
  be scored on all five folds.

## Its effect size, and how to read it

An edge carries a signed partial correlation from −1 to 1. A value of −0.31 between
staffing and delay means higher staffing ranks tend to go with lower delay ranks once
the other fitted number columns are adjusted for. Edge width follows the absolute value
of the partial correlation. Edges with absolute values below 0.02 are hidden.

## What it can't tell you

Read an edge as a conditional association. A quantity absent from the fitted columns
can account for a visible link. The fit favors fewer edges, so its penalty and the
display threshold can hide relationships.

## Going further

The graphical lasso estimates a precision matrix, the inverse of a covariance matrix.
The penalty pushes some off-diagonal entries to zero. Scikit-learn's `GraphicalLassoCV`
scores candidate penalties across the five folds and refits the chosen penalty on all
the complete sampled rows. A pair's partial correlation is the negative of its precision
entry divided by the square root of the product of the two diagonal entries.

## Sources

- Friedman, J., Hastie, T., and Tibshirani, R. (2008). Sparse inverse covariance estimation
  with the graphical lasso. Biostatistics, 9(3), 432–441
  (pmc.ncbi.nlm.nih.gov/articles/PMC3019769/). The penalty and the sparse precision matrix.
- Scikit-learn, GraphicalLassoCV, version 1.5.2. The penalty search and refit
  (scikit-learn.org/1.5/modules/generated/sklearn.covariance.GraphicalLassoCV.html).
- The partial correlation with binned adjustment entry in this guide. The rank-to-normal
  conversion used here without the bins.
