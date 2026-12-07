# Splines for a number Predictor

Level: Green Belt
Kind: Method
Runs as: `features.proposed_number_features`, `features.fit_features`, `features.apply_feature`
Source checked: yes

## What it is

A spline lets a model fit a smooth curve for a number Predictor. The Toolbox builds several
columns from the number. Each column describes how strongly one part of the curve contributes
at that value. A knot is a location where neighboring pieces of the curve join.

## When the Toolbox runs or proposes it

Score two versions of the explanatory model on the same Validation rows. One uses the
original number as a straight-line term. The other uses the columns from a four-knot
spline. Pass the improvement and its interval to `proposed_number_features`.
The helper suggests a spline when the improvement is positive and its interval lies
entirely above zero.

## What it assumes, and how the Toolbox checks

The knots are the smallest and largest observed Training values and the two quantiles a
third and two thirds of the way through the Training distribution. If any knots coincide,
the candidate is skipped. The Toolbox saves the knots and uses them again on Validation,
Confirmation and new rows. Values beyond the Training range take the curve's limit at the
nearest end. A missing value leaves all its spline columns missing.

## Its effect size, and how to read it

Read the curve or compare two model predictions. For example, with Training values 0, 1,
2 and 3, those values become the four knots. The model can learn a different slope from
0 to 1 than from 2 to 3 while keeping the curve smooth.

## What it can't tell you

Large bends where there were few Training measurements can be uncertain. The end behavior
outside the Training range comes from the saved transformation, so it offers no evidence
about the relationship in that range.

## Sources

- SciPy documentation, `scipy.interpolate.BSpline`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.BSpline.html. The knot vector
  and degree define the columns that the model combines to fit the curve.
