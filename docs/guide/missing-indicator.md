# Number missing indicator

Level: Green Belt
Kind: Method
Runs as: `features.fit_features`, `features.apply_feature`
Source checked: yes

## What it is

A Predictor beside a number column, with 1 where its number is missing and 0 where its
number is present.

## When the Toolbox runs or proposes it

The Toolbox adds the indicator by default when more than 1% of Training rows lack a value
and some Training rows have one. The indicator preserves the information
that a value was missing when a model also uses a fill.

## What it assumes, and how the Toolbox checks

Only Training rows count toward the threshold. Apply the same decision to Validation,
Confirmation and new rows, checking whether each row's number is missing at prediction time.
A value removed after the outcome is known can leak information through the indicator.

## Its effect size, and how to read it

The indicator itself has no effect size. If 4 of 200 Training rows lack a price, the missing
share is 2% and the Toolbox adds an indicator. A later row with no price receives 1.

## What it can't tell you

The indicator cannot recover a missing value or explain why a field was left blank. To
check how missingness relates to the Target, see Missingness and the Target.

## Sources

- scikit-learn's user guide, "Imputation of missing values",
  scikit-learn.org/stable/modules/impute.html. A missing indicator tracks where a Predictor
  was missing, including when the model uses a fill.
