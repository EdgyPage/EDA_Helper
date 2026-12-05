# Missing data and imputation

Type: grilling
Status: open
Release: 0.2
Blocked by: 06, 23

## Question

v1 fits on complete rows only and imputes nothing. How does 0.2 treat missing values? Settle the missingness profile (per column, the patterns across columns, and whether being missing relates to the Target, which is a finding in itself), the imputation options (median or mode, a missing indicator beside the filled value, iterative imputation through scikit-learn), that each is fitted inside Training's folds and kept only where it beats dropping rows on Validation (a variant in the guided search), how the Report counts imputed values (never as observed), and how Lineage and the Model card record them.
