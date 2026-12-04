# The always-run models

Type: task
Status: open
Blocked by: 10, 11

## What to build

`eda_helper/suite_models.py`, the models table (ADR 0001), its rows and functions of one shape
for the tier run on every Target:

- the baseline: mean or median for a numeric Target, majority class otherwise;
- the explanatory GLM-family model by Target type: OLS with HC3 (numeric), Logit with rare
  levels pooled into "Other" (yes/no), MNLogit up to about six classes (multi-class),
  OrderedModel without a constant (ordinal), Poisson (count), streamed through ticket 10 where it
  can, else on the seeded 200,000-row sample;
- HistGradientBoosting (Poisson loss for counts);
- a shallow readable tree, whose pairs of split columns are reported as combination candidates;
- for a numeric Target, quantile regression at the median and the 90th percentile.

Every model is scored on the Validation part with the Segment measures (median and
90th-percentile error, or AUC and calibration within the Segment, never accuracy alone) and its
skill against the baseline; the chosen models, best overall and best per Segment, are scored
once on the Confirmation part. Full and pruned fits are both shown, never picked by p-value. A
failed diagnostic gives a warning and a proposed alternative, never a silent switch. Missing
values: complete cases with their counts. Rare categories pooled into "Other" with a change
record.

## Files

- `eda_helper/suite_models.py` (the table and the always-run rows)
- `tests/toolbox/test_suite_models.py`
- `docs/guide/` one entry per row

## Implements

v1-17 Q80 (the always tier), Q83 (scored on the Validation part, skill against the baseline,
full and pruned, chosen models confirmed once), Q85 (tree pairs as candidates), and Accept B
(stream or a seeded 200,000-row sample; rare categories pooled with Lineage; calibration curves;
a failed diagnostic warns and proposes; complete cases with counts); v1-09 (the shortlist per
Target type; statsmodels explains, scikit-learn predicts; version traps); v1-25 Q75 (ranking
measures); v1-13 (a model never praised on the data it was chosen on).

## Done when

- Tests hold each model on synthetic data of its Target type against a direct library fit, the
  Validation scores, that the Confirmation part is read once, and that a 1M-row numeric Target
  fits within the memory budget.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries and warning
  wording are what a user sees: the beginner reader reads them.

## Comments

- **From build 28 (Segments, `b70409c`):** call `segments.error_measures_of(actual, predicted, units, seed, yes_no=...)` for each model's overall Validation scores; rows and Units aren't in its dict.
