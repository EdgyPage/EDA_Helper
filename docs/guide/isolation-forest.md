# Isolation forest

Level: Black Belt
Kind: Method
Runs as: `outliers.unusual_rows_of`
Source checked: yes

## What it is

An isolation forest looks for rows whose Predictor values rarely occur together. It makes
many trees that divide rows at randomly chosen Predictor values. A row that separates from
the others after fewer divisions across those trees gets a higher unusualness score.

## When the Toolbox runs or proposes it

Call `outliers.unusual_rows_of` to use this method by default. It fits 100 trees.
When more than 256 Training rows are eligible, each tree draws 256 without replacement
using its own seed. Different trees can draw some of the same rows. With 256 or fewer
eligible rows, each tree uses them all. The Toolbox scores all eligible Training rows in
batches and shows the highest-scoring 1%, rounded up. If scores tie at the cutoff, earlier
table positions take precedence. Marked rows stay in the data.

## What it assumes, and how the Toolbox checks

The method needs at least one Predictor and two Training rows with usable values in every
Predictor. The Toolbox leaves rows with missing values or numbers outside the scorer's
finite range out of the ranking and counts those rows. It represents each category level
with its saved number from the Clean dataset. These numbers affect which levels fall on
either side of a random split, including for categories whose levels have no natural order.

## Its effect size, and how to read it

The `unusual_rows_of` helper returns zero-based positions in the table you pass. Workflow
Data packets number rows from 1 in the Clean dataset. The Toolbox describes the flagged
Training rows in the Predictors' own units. For example, the order price is above about $9,000 in
71% of the flagged orders,
against 2% of the other scored Training orders. The shares describe the rows the forest
found. They come from the same data used to find those rows.

## What it can't tell you

The ranking tells you what to inspect. The top share reflects the cutoff the Toolbox
uses even in data with no underlying errors. A flagged order could be a legitimate order.

## Going further

Each tree reports its path length for a row, with an adjustment for rows that finish
together in the same leaf. The forest takes the mean of those adjusted path lengths
across the trees. A short mean path gives a high score. Drawing a fresh sample for each tree
lets the Toolbox fit without building a matrix of every eligible row at once.

## Sources

- scikit-learn's documentation, "IsolationForest",
  scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html:
  random splits, sample size, adjusted path lengths and the direction of its score.
