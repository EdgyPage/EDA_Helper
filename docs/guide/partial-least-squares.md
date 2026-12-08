# Partial least squares (PLS)

Level: Black Belt
Kind: Method
Runs as: `reduction.reduction_folds_of`, `reduction.fit_reduction`
Source checked: yes

## What it is

PLS combines Predictors into scores that help describe variation in a number Target. For
example, it can combine staffing and distance into a score that varies with delivery time.
The Target guides the choice of directions when the Toolbox fits them. Scoring a new
delivery only needs its Predictor values.

## When the Toolbox runs or proposes it

A guided search that uses PLS can try it for a number Target such as delivery time. Count
Targets have their own model variants.

## What it assumes, and how the Toolbox checks

PLS needs complete fitting rows and variation that the Predictors share with the Target.
To score Training rows, each Unit stays together in a fold. For example, all deliveries
for one customer can be that customer's Unit. The directions used to score that Unit are
fitted using the other Units' Training rows, using the same Unit grouping as the Split.
A missing value, an infinite number or an unfamiliar category level in scored rows gives
missing component scores.

## Its effect size, and how to read it

A loading is a weight in the component score. For a number, multiply its standardized
value by its loading. For a category, multiply each weighted level indicator by its
loading and add those contributions. Compare prediction error in the Target's units on
Validation with the plain fit to see whether the new scores helped.

## What it can't tell you

How much delivery time would change if staffing changed. Loadings describe the construction
of the score. Use held-out predictions to assess accuracy.

## Going further

The first score maximizes covariance with the number Target among unit-length directions.
To find more scores, the fit removes the contribution of each previous score from both the
Predictors and the Target. The Toolbox does this using sums of products so it can work in
row batches. If the fit would exceed its memory limit, use fewer Predictors or Predictor
category levels, or leave PLS out.

## Sources

- scikit-learn, "Cross decomposition", sections 1.8.1 and 1.8.3,
  scikit-learn.org/stable/modules/cross_decomposition.html, describes the covariance
  criterion, the replay weights and the steps for PLS regression.
