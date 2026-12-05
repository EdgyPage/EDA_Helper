# Understanding a model

Type: grilling
Status: resolved
Release: 0.3
Blocked by: 06

## Question

How does the Report explain what each model learned? Settle permutation importance (on Validation, with intervals, for every model), partial dependence and ICE curves (for the top Predictors, drawn through the Graph menu), learning curves (score against rows used, so the Report can say whether more data would help), their cost at size, and how each claim stays within what the method shows (association in the model, not cause).

## Answer

Resolved 2026-12-05 by grilling (round 5, `.scratch/eda-helper-v0.2/round-5.md`, Q13 to Q15): the user answered "all as you said", so every recommendation is the decision.

### Q13 - Permutation importance

Computed for every fitted model, the closed-form ones too, on a 20,000-row Validation sample with
5 repeats.
- **What is permuted:** each Predictor as a whole column (all of a category's terms together),
  never one term.
- **What is measured:** the drop in the model's main score, with a Unit-resampled interval.
- **Collinear Predictors:** a cluster of them (from `collinearity`) is also permuted together. The
  Report says "together they matter; alone each looks small" where that happens.
- **Cost:** Predictors x 5 x one prediction of 20,000 rows, per model.
- **Wording:** "the model leans on X", never "X drives the Target".

### Q14 - Partial dependence and ICE

A new Graph menu kind, "model curve" (model x Predictor). Each curve shows:
- the model's average prediction over 20 points, from the Predictor's 5th to 95th percentile, on
  a 2,000-row sample;
- 50 ICE lines, faint, behind it.

It is drawn by default for each Target's best model and its top 5 Predictors by importance, and
any other is drawn by a Graph request. Its caption says it shows the model, not the world, and
that Predictors which move together make the curve less trustworthy.

### Q15 - Learning curves

Gradient boosting and the explanatory model are refitted at 12,500, 25,000, 50,000, 100,000 and
200,000 Training rows (the cap), each scored on Validation with its interval. That's 5 more fits
each, shown in the Run plan's estimate. The Report reads the last step:
- "doubling from 100,000 to 200,000 rows improved the median miss by 0.3 days (0.1 to 0.5): more
  data may still help";
- or, when the interval crosses zero, "no measurable gain from more rows".

Other models get a curve only when named.
