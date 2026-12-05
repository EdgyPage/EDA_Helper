# Missing data and imputation

Type: grilling
Status: open
Release: 0.2
Blocked by: 06, 23

## Question

v1 fits on complete rows only and imputes nothing. How does 0.2 treat missing values? Settle the missingness profile (per column, the patterns across columns, and whether being missing relates to the Target, which is a finding in itself), the imputation options (median or mode, a missing indicator beside the filled value, iterative imputation through scikit-learn), that each is fitted inside Training's folds and kept only where it beats dropping rows on Validation (a variant in the guided search), how the Report counts imputed values (never as observed), and how Lineage and the Model card record them.

## Comments

- 2026-12-05, from ticket 27's Answer (the user): "give options for data replacement eg mean,
  median, mode for numbers and NA/missing for string categories". So the fills a person may
  choose per column are settled: the mean, the median or the mode for a number, and missing as
  its own level for a category, each beside a missing indicator and fitted on Training rows
  only. This ticket still settles the default fill, iterative imputation, keeping a fill only
  where it beats dropping rows, the missingness profile, and how the Report, Lineage and the
  Model card count filled values.
