# Cluster means for overlapping Predictors

Level: Green Belt
Kind: Method
Runs as: `reduction.fit_reduction`
Source checked: yes

## What it is

A cluster mean gives a group of overlapping number Predictors one score per row. First put
each member in Training standard deviation units, then take their mean. A group of
temperature and pressure becomes `mean(temperature, pressure)`. A group of temperature,
pressure and delivery site keeps all three original columns. Predictors that stay separate
keep their original values and units.

## When the Toolbox runs or proposes it

A guided search that uses cluster means can try them for any model when a Training
variance inflation factor (VIF) is over 10. VIF measures how much a Predictor overlaps
with the other Predictors. A Training collinearity group becomes a mean when it has at
least two Predictors and all are numeric. Groups containing a category and groups of one
keep their original columns. A search can compare the variant with the plain fit on
Validation when the variant has at least one mean.

## What it assumes, and how the Toolbox checks

Each member of a group that becomes a mean needs a finite value in every fitting row. A
missing or infinite member value in a later row gives a missing score for that group.
Each Predictor belongs to at most one group. A group is most interpretable when its members
tend to rise together. Members that move in opposite directions can cancel in the mean.

## Its effect size, and how to read it

The score has no business unit. Suppose a row is one Training standard deviation above
the mean temperature and two above the mean pressure. Its score is 1.5. The loading is the
weight on a member's standardized value. In this two-member group each weight is one-half.

## What it can't tell you

The group score alone cannot show the separate relationship of temperature or pressure with
the Target. A plain model that reports an estimate for each Predictor can provide those
separate estimates.

## Sources

- scikit-learn, `FeatureAgglomeration`, scikit-learn.org/stable/modules/generated/sklearn.cluster.FeatureAgglomeration.html,
  describes the mean as the pooling function for a group.
