# Tabular data augmentation: what helps, and when

Type: research
Status: open
Blocked by: -

## Question

Which data augmentation and selection techniques make tabular models better, for which models
and Targets, and at what cost to calibration and honesty? Survey: random over- and
under-sampling, SMOTE and its variants (Borderline, SMOTE-NC for mixed columns, ADASYN), class
and sample weights, noise injection and jitter, mixup for tables, Gaussian copula and other
synthetic-row generators, bagging, and feature selection (filter, wrapper, embedded, the Markov
blanket); for each, the evidence on when it helps a strong learner (gradient boosting, the GLMs)
against when it only helps a weak one, its effect on calibrated chances, the leakage traps (doing
it before the Split, or inside cross-validation folds wrongly), its cost at 1,000,000 rows by 40
columns, and whether the five libraries can do it (scikit-learn's `NearestNeighbors` for SMOTE,
say, since imbalanced-learn isn't one of them). Sources by the user's rule.
