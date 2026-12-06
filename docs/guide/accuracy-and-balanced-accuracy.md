# Accuracy and balanced accuracy

Level: Green Belt
Kind: Method
Runs as: `suite_models.class_statistics_of`
Source checked: yes

## What it is

Accuracy is the share of rows a model calls right, each row called its most likely class (see
the entry on the confusion matrix). Balanced accuracy is the mean, over the classes, of the
share of each class called right: each class's recall. For a yes/no Target it is the mean of
the share of yes rows called yes and the share of no rows called no.

The two differ most where one class is rare. If 95% of orders arrive on time, a model that calls
every order on time is 95% accurate and has found nothing; its balanced accuracy is 0.5, the
mean of 1 for on time and 0 for late. Balanced accuracy says whether a model calls every class
well, not only the common one.

## When the Toolbox runs or proposes it

explore gives both for every model of a yes/no Target or a Target of several classes, on the
Validation part and for the chosen models on the Confirmation part, beside the AUC,
calibration and skill against the baseline. They are the model's own measures over every
class, so for a Target of several classes each class's row of the scores repeats them.

## What it assumes, and how the Toolbox checks

That the most likely class is the call that matters (a chance of 0.5 or more is yes). Each has an
interval at the run's confidence level, made by resampling whole Units, every measure of a model
read from the same resamples. Each row is weighted by the Split's stratum weight
(`split_stratum_weight`), so both estimate the mix of strata in all the data. A class with no row in
a resample is left out of that resample's balanced accuracy.

## Its effect size, and how to read it

A share of rows from 0 to 1: "gradient boosting calls 0.81 of orders right (95% interval 0.79
to 0.83), with balanced accuracy 0.74 (0.71 to 0.77)". Set accuracy beside the share of the
commonest class, which a model that calls every row that class reaches without any Predictor;
the baseline's row of the scores shows it.

## What it can't tell you

Which classes the misses fall in (the confusion matrix and each class's precision and recall
show that), or how sure the model was (the AUC and log loss read its chances). A model chosen
for its accuracy on the Validation part scores high there by the choosing; its score on the
Confirmation part is the fair one.

## Sources

- scikit-learn's user guide, "Metrics and scoring", section "Accuracy score",
  scikit-learn.org/stable/modules/model_evaluation.html: accuracy as the fraction of correct
  predictions; and section "Balanced accuracy score": the mean of each class's recall, which
  avoids the inflated scores of an unbalanced Target, and for two classes the mean of
  sensitivity and specificity.
- scikit-learn's API reference, "sklearn.metrics.balanced_accuracy_score",
  scikit-learn.org/stable/modules/generated/sklearn.metrics.balanced_accuracy_score.html:
  defined as the mean of the recall of each class, citing Brodersen and others (2010).
