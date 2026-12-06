# R², the share of the Target's spread explained

Level: Green Belt
Kind: Method
Runs as: `suite_models.number_statistics_of`
Source checked: yes

## What it is

The share of a number Target's spread a model's predictions explain: 1 less the summed
squared misses over the summed squared distances of the actual values from their mean. 1 is no
miss at all; 0 is no better than predicting the mean of the rows scored for every row. A Green
Belt meets R² in regression on the rows the line was fitted to, where it can't fall below 0.
Here it is measured on rows the model never saw, so it can: a model worse than the mean of
these rows scores below 0.

## When the Toolbox runs or proposes it

explore gives it for every model of a number Target, on the Validation part and for the chosen
models on the Confirmation part, beside the median and 90th-percentile miss, the mean absolute
error and the root mean squared error.

## What it assumes, and how the Toolbox checks

Nothing about the misses' shape; but it weighs misses squared, so a few large misses move it a great
deal, and the medians lead the scores for that reason (see the entry on mean absolute error and root
mean squared error). It has an interval at the run's confidence level, made by resampling whole
Units, from the same resamples as the model's other measures, and each row is weighted by the
Split's stratum weight (`split_stratum_weight`), as is the mean it compares against.

## Its effect size, and how to read it

A share with no unit: "OLS explains 0.62 of order value's spread on the Validation part (95%
interval 0.58 to 0.66)". Read it beside a miss in the Target's units: a high R² on a Target
that spreads widely can leave misses too large to use.

## What it can't tell you

Why the Target moves as it does: R² measures how well a model predicts, nothing more. Nor is it
the skill against the baseline, which sets the model against the Training part's median with
misses not squared, the same yardstick on every part.

## Sources

- Wikipedia, "Coefficient of determination", en.wikipedia.org/wiki/Coefficient_of_determination:
  section "Definitions", R² = 1 − SS_res / SS_tot; lead, the share of the spread predictable
  from what explains it, and negative values where the predictions weren't fitted to those
  rows.
- scikit-learn's user guide, "Metrics and scoring", section "R² score, the coefficient of
  determination", scikit-learn.org/stable/modules/model_evaluation.html: the formula, a best
  score of 1, and scores below 0.
