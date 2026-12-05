# Outliers and drift

Type: grilling
Status: resolved
Release: 0.3
Blocked by: 06

## Question

How does the Toolbox find unusual rows and shifting data? Settle multivariate outliers (isolation forest, Mahalanobis distance on a robust covariance) and what is done with them (shown, a Segment, or a row-selection option in the search, Q28); drift across years and across the Split's parts (a distance per column and over time) and adversarial validation (a model asked to tell Training from Confirmation); their cost at size; and their Report wording.

## Answer

Resolved 2026-12-05 by grilling (round 5, `.scratch/eda-helper-v0.2/round-5.md`, Q9 to Q12): the user answered "all as you said", so every recommendation is the decision.

### Q9 - Finding unusual rows

Isolation forest by default, Mahalanobis distance on a robust covariance when named.
scikit-learn's `IsolationForest` takes every Predictor (categories as codes) and fits 100 trees
of 256 rows each in seconds. It scores every Training row in chunks, O(n x 100 x log 256). The 1%
of rows with the highest scores are marked unusual. `MinCovDet` reads only number columns, is
fitted on a 200,000-row sample, and costs O(m·p²) per step.

### Q10 - What is done with them

Three things, never deleting them:
- **Shown:** the unusual rows described by how they differ from the rest, as describe's groups
  are ("price above 9,000 in 71% of them, against 2% elsewhere"). Their row numbers go in a Data
  packet table.
- **A Segment:** "unusual rows" joins explore's Segments, so the Report says whether the models
  miss them more.
- **Row selection:** fitting without them is offered as a variant in 23's search only when named,
  and the Model card and Report say so.

### Q11 - Drift: which measure, and over what

- **Measure:** one measure for every column, the population stability index (PSI). Number columns
  use Training's deciles as bins; categories use their levels. Its usual reading: under 0.1
  stable, 0.1 to 0.25 moderate, over 0.25 large.
- **Between parts:** Training against Validation, and Training against Confirmation, using
  Predictors only.
- **Between years:** each year against the first, when there is a date.
- **Shifts inside a year:** the Report points to a periods run, which finds when the shift
  happened. No new over-time method.
- **Cost:** one pass per column.

### Q12 - Adversarial validation, and whether it opens the Confirmation part

Gradient boosting, on 200,000 sampled rows, is asked to tell Training rows from Validation rows,
and Training rows from Confirmation rows. It reads Predictors only, never the Target.
- **The result:** an AUC near 0.5 means the parts look alike. Over 0.7, the Report names the 5
  Predictors that tell them apart most (by permutation importance).
- **Not an opening:** no Target or score is read, so it isn't counted as an opening of the
  Confirmation part. The Run summary records that it read the Confirmation part's Predictors.
