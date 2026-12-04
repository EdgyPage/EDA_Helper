# kNN: k nearest neighbours

Level: Black Belt
Kind: Method
Runs as: `suite_models: knn`
Source checked: no

## What it is

A model that keeps rows and, for a new row, finds the 25 kept rows nearest to it on the
Predictors: it predicts their mean Target, or each class's share among them. It learns no formula,
so it follows any shape the data has, and explains none of it.

## When the Toolbox runs or proposes it

explore runs it only when the Run file's suite names it (`"add": ["knn"]`), for a Target of any
type, beside the always-run models, never in place of one. It keeps its own stated, seeded sample
of at most 20,000 Training rows, since every prediction searches all the rows it keeps; the Report
states that sample's size, how many rows it was drawn from, and its seed.

## What it assumes, and how the Toolbox checks

- That nearness on the Predictors means likeness on the Target. Each design column is scaled to
  the same spread first, so no Predictor counts more for its units. A category is one 0/1 column
  for each level after the first, so its levels are not all equally far apart: the first level
  differs from any other in one column, two other levels differ in two, and scaling stretches a
  rare level's column most.
- Few Predictors: with many, every row is far from every other, and the nearest rows are hardly
  nearer than the rest. Gradient boosting copes far better.
- Rows independent of each other; the scores' intervals resample whole Units.

## Its effect size, and how to read it

No coefficients. Read its Validation scores beside the other models': median and 90th-percentile
miss, or AUC and calibration, and skill against the baseline, each with its 95% interval.

## What it can't tell you

How a Predictor moves the Target: it has no coefficients. Anything about rows unlike those it
kept.

## Going further

Distances are Euclidean on the scaled design. Finding the nearest rows reads every kept row for
each prediction unless a search tree can prune them, which works for a few Predictors only; the
Toolbox lets scikit-learn hold at most 64 MB of distances at once, in place of its 1 GB default.

## Sources

- Wikipedia, "K-nearest neighbors algorithm": the method, scaling, and the many-Predictors
  problem.
- scikit-learn's documentation, "Nearest Neighbors": the fit and the search the Toolbox runs.
