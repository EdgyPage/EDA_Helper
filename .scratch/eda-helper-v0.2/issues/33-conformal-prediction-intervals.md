# Conformal prediction intervals

Type: grilling
Status: resolved
Release: 0.3
Blocked by: 20

## Question

How does every model's prediction carry an honest interval? Settle split conformal intervals from held-out errors (for number Targets; sets for classes), the calibration rows they use and how that interacts with the Split's parts, Segment-aware (Mondrian) intervals, the coverage check on Confirmation, and how they show in the prediction table of ticket 20 and the Report.

## Answer

Resolved 2026-12-05 by grilling (round 5, `.scratch/eda-helper-v0.2/round-5.md`, Q16 to Q18): the user answered "all as you said", so every recommendation is the decision.

### Q16 - Which rows calibrate the intervals

The Validation part's errors. The model never trained on Validation, and with 200,000 rows,
choosing among 20 models on them barely moves a quantile. The Confirmation coverage check (Q18)
is the honest test. A slice carved from Training costs Training rows, and cross-conformal refits
cost 5 to 10 refits per model.

### Q17 - Number Targets, classes, Segments and the level

- **Number Target:** the interval is the prediction ± the 90% quantile of Validation's absolute
  errors. For a skewed Target, it uses Validation errors from the two quantile regressions (CQR),
  so the interval can be lopsided.
- **Class Target:** a prediction set holds every class whose chance is at least the threshold
  found on Validation for 90% coverage.
- **Segments (Mondrian):** one quantile per level of each Grouping column with at least 500
  Validation rows; smaller levels use the pooled quantile and say so.
- **The level:** 90% by default, set as `suite.coverage: 0.8` to `0.99`. A value outside that
  warns.

### Q18 - Where they show, and the coverage check

Conformal intervals become the prediction table's one interval for every model. They are
prediction intervals, not a coefficient's confidence interval, and the column headers say so.
- **Classes:** they get a `prediction_set` column.
- **New rows in an unseen level:** they get the pooled interval, and `uncertain_because` says so.
- **The coverage check:** on the Confirmation part (the same single opening as the scores), the
  Report states the coverage achieved per Segment: "covered 88.7% (88.3 to 89.1) against 90%
  promised". Any Segment under the promise by more than its interval allows gets a warning; with
  a time-blocked Split, the warning says the data may have drifted (31).
