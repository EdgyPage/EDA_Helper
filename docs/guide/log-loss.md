# Log loss

Level: Black Belt
Kind: Method
Runs as: `suite_models.class_statistics_of`
Source checked: yes

## What it is

A measure of how well a model's chances fit what happened, read from the chances themselves
rather than from the class each row is called. For each row, take the chance the model gave
the class that really happened, and its logarithm; log loss is minus the mean of those logs,
so it is never below 0. A model
that gave the actual class a chance of 1 every time scores 0; the lower, the better. A model
that is confident and wrong is charged heavily: a chance of 0.01 for what happened costs 4.6,
where a chance of 0.5 costs 0.69.

## When the Toolbox runs or proposes it

explore gives it for every model of a yes/no Target or a Target of several classes, on the
Validation part and for the chosen models on the Confirmation part. It is the model's own
measure over every class, so for a Target of several classes each class's row repeats it.

## What it assumes, and how the Toolbox checks

That the chances are meant to be read as chances. Each chance is held a hair from 0 and 1 (by a
float's machine precision, as scikit-learn does), so a chance of exactly 0 for what happened gives a
large loss, not an endless one. It has an interval at the run's confidence level, made by resampling
whole Units, from the same resamples as the model's other measures, and each row is weighted by the
Split's stratum weight (`split_stratum_weight`).

## Its effect size, and how to read it

A positive number with no unit, lower being better, read against the baseline's on the same
rows: "logit's log loss is 0.48 (95% interval 0.46 to 0.50), against the baseline's 0.62".
The baseline gives every row each class's share, so a model above it does worse than knowing
the shares alone.

## What it can't tell you

How many rows are called right; a model can have a low log loss and still call a rare class
poorly at 0.5. One very confident miss can move it a great deal, so read it beside the
calibration curve, which shows where the chances run too high or too low.

## Going further

For a yes/no Target, log loss = −(1/n) Σ [yᵢ log pᵢ + (1 − yᵢ) log(1 − pᵢ)], with y 1 for a yes
and p the chance of a yes; for several classes, −(1/n) Σ log pᵢ,ₖ with k the row's actual
class. It is the negative log-likelihood of the model's chances, the quantity a Logit's fit
makes as small as it can on the Training part, here measured on rows the model never saw.
The Brier score behind the skill against the baseline squares each miss of chance instead of
taking its logarithm, so it charges a confident miss far less.

## Sources

- scikit-learn's API reference, "sklearn.metrics.log_loss",
  scikit-learn.org/stable/modules/generated/sklearn.metrics.log_loss.html: the negative
  log-likelihood of a model's chances, as the mean loss per row, and chances clipped to
  [eps, 1 − eps], eps the machine precision of their type.
- scikit-learn's user guide, "Metrics and scoring", section "Log loss",
  scikit-learn.org/stable/modules/model_evaluation.html: the log loss per row as the negative
  log-likelihood of the model given the true class, for two classes and for several.
