# Mahalanobis distance on a robust covariance

Level: Black Belt
Kind: Method
Runs as: `outliers.unusual_rows_of`
Source checked: yes

## What it is

Mahalanobis distance measures how far a row lies from the middle of the data, allowing
for the ways its number Predictors usually vary together. For example, a package with
low weight and unusually high shipping cost can rank as unusual even if its weight and
cost each occur often. The robust fit limits how much unusual rows pull the estimated
middle or change the usual spread.

## When the Toolbox runs or proposes it

Call `outliers.unusual_rows_of` with `method="mahalanobis"` to use this method. A future
Workflow step will expose the method in the Run file. The Toolbox uses the number
Predictors and draws a seeded sample of up to 200,000 eligible Training
rows to fit the robust covariance. It scores all eligible Training rows in batches
and marks the top 1% by distance, rounded up. If distances tie at the cutoff, earlier
table positions take precedence. Marked rows stay in the data.

## What it assumes, and how the Toolbox checks

The distance works best when the number Predictors together form one main group with
a roughly oval spread. It needs a number Predictor and more complete rows in the fit
sample than number Predictors. The Toolbox leaves rows with a missing or nonfinite
number out of the ranking and counts those rows. The result gives a reason when
there is no ranking. The sample may have too few complete rows, or the covariance may
fail to separate the number Predictors, for example if two columns are duplicates or
one is constant. When number ranges differ widely, the Toolbox adjusts their units
using the Training sample and applies the same adjustment to the rows it scores.

## Its effect size, and how to read it

A larger distance means a more unusual combination of numbers. The Toolbox describes
the flagged Training rows in the Predictors' own units. The `unusual_rows_of` helper
returns zero-based positions in the table you pass. Workflow Data packets number rows
from 1 in the Clean dataset. For example, delivery time is above
about 10 days in 68% of the flagged orders, against 4% of the other scored Training
orders. The shares describe the found rows and the other rows in the same data.

## What it can't tell you

Several normal groups can make one group's rows look far from a single middle. The distance
can point to rows to inspect, and the described differences can help you start looking.

## Going further

The Toolbox uses scikit-learn's Minimum Covariance Determinant, which searches for a
subset whose covariance has a small determinant, a measure of its joint spread.
The largest squared distances identify the same rows as the largest distances.

## Sources

- scikit-learn's documentation, "MinCovDet",
  scikit-learn.org/stable/modules/generated/sklearn.covariance.MinCovDet.html:
  the intended shape of the data and the robust covariance estimator.
- scikit-learn's example, "Robust covariance estimation and Mahalanobis distances relevance",
  scikit-learn.org/stable/auto_examples/covariance/plot_mahalanobis_distances.html:
  the distance formula and how the robust estimate changes the scores when outliers are present.
