# Iterative imputation

Level: Green Belt
Kind: Method
Runs as: `missing_data.fitted_search_fill`
Source checked: yes

## What it is

A way to fill a missing value in one number Predictor using the other number Predictors on
that row. It starts with the Training means. It then fits a regression for each Predictor in
turn and updates that Predictor's missing values using the latest values of the others. It
makes up to ten passes. For example, a fill for a missing delivery cost can vary with the
distance and weight of the shipment.

## When the Toolbox runs or proposes it

When explore uses the guided Search for fills, Search considers iterative imputation if the
work allowance in the Run file's `suite.budget` covers its stated cost and the Training data
supports the fit.
The Toolbox fits it on eligible Training rows. Above 200,000 eligible rows, it takes a random
sample of 200,000 without replacement using the run's seed. It uses number Predictors that have
at least one measured value in that sample. A Predictor missing throughout the Training
sample stays unfilled. The fitted regressions then fill rows in Validation, Confirmation and
new data. If a later row is missing every fitted Predictor, its missing values receive the
Training sample means for those fitted Predictors.

## What it assumes, and how the Toolbox checks

Other Predictors need to carry information about the missing values. The Search compares a
model using the fill with a model that drops incomplete rows. Both scores use the same
Validation rows where both models give a prediction and the Target was measured. The fill
can carry forward only if it lowers the loss on those rows. The Search counts additional
rows it could score with the fill separately.

## Its effect size, and how to read it

For the chosen loss, lower is better. Suppose dropping incomplete rows gives a largest
absolute error of 6 on two shared Validation rows. A mean fill lowers it to 5 and lets the
model score one more row. A median fill lets the model score two more rows but raises the
error to 7 on the shared rows, so the Search keeps the mean fill. The count of additional
scoreable rows is separate from the count of rows where the scored model used a fill.
For example, in "n = 196,400 rows (8,210 with a filled value)", 8,210 of the rows the model
scored had at least one value filled. A missing indicator, where fitted, marks the rows
where the Predictor was filled. The Clean dataset keeps its measured values and missing
entries.

## What it can't tell you

A filled value is an estimate. It can be poor when the available Predictors carry little
information about the missing value. For example, the true delivery cost could depend on
an unrecorded fee. The fill gives the model a value to use.

## Sources

- scikit-learn 1.5.2 documentation, "IterativeImputer",
  scikit-learn.org/1.5/modules/generated/sklearn.impute.IterativeImputer.html.
