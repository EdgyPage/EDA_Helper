# Mean absolute error and root mean squared error

Level: Green Belt
Kind: Method
Runs as: `suite_models.number_statistics_of`
Source checked: yes

## What it is

Two ways to sum up how far a model's predictions of a number Target miss, in the Target's own
units. The mean absolute error (MAE) is the mean of how far each prediction misses. The root
mean squared error (RMSE) squares each miss, takes the mean, and takes its square root, which
brings it back to the Target's units. Squaring weighs a large miss more than a small one, so
RMSE is never below MAE, and the further it lies above, the more a few large misses dominate.

## When the Toolbox runs or proposes it

explore gives both for every model of a number Target, on the Validation part and for the
chosen models on the Confirmation part, beside the median and 90th-percentile miss, the bias
and the skill. The Report leads with the medians, and these sit beside them.

Why the medians lead: most business measures are skewed, and a mean is pulled toward a few
large misses (see the entry on why a skewed measure is summed up by its median). The median
miss says how far a typical row is missed, and the 90th-percentile miss how far a bad one is;
MAE and RMSE are given too because many readers and tools compare models by them.

## What it assumes, and how the Toolbox checks

Nothing about the misses' shape: both are plain means. Each has an interval at the run's confidence
level resampling whole Units, from the same resamples as the model's other measures, and each row is
weighted by the Split's stratum weight (`split_stratum_weight`), so both estimate the mix of strata
in all the data.

## Its effect size, and how to read it

In the Target's units: "OLS misses order value by a median of $18 (95% interval $17 to $19),
with MAE $26 ($25 to $27) and RMSE $41 ($38 to $44)". MAE well above the median miss, or RMSE
well above MAE, says a few rows are missed by far more than most; the error distribution shows
where.

## What it can't tell you

Where the misses fall or which way: a model can predict too low for large orders and too high
for small ones with a modest MAE. The bias, the error distribution and the Segments say that.
A model chosen on the Validation part scores well there by the choosing; its score on the
Confirmation part is the fair one.

## Sources

- Wikipedia, "Mean absolute error", en.wikipedia.org/wiki/Mean_absolute_error: lead, the MAE as
  the arithmetic mean of the absolute errors.
- Wikipedia, "Root mean square deviation", en.wikipedia.org/wiki/Root_mean_square_deviation:
  section "RMSD of a sample", the square root of the mean of the squared errors, in which larger
  errors have a disproportionately large effect, so it is sensitive to outliers.
- scikit-learn's user guide, "Metrics and scoring", sections "Mean absolute error" and "Mean
  squared error", scikit-learn.org/stable/modules/model_evaluation.html: the two formulas, and
  the square root of the mean squared error called the root mean squared error.
