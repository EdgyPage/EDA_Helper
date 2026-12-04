# The linear SVM

Level: Black Belt
Kind: Method
Runs as: `suite_models: linear_svm`
Source checked: no

## What it is

A linear support vector machine: a model of a Target of classes that draws the straight boundary
(a flat plane with more Predictors) leaving the widest margin between the classes, judged mostly
by the rows near the boundary. It gives a side of the boundary, not a chance; the Toolbox turns
its distances from the boundary into chances by Platt's method, fitted on three folds of its
sample.

## When the Toolbox runs or proposes it

explore runs it only when the Run file's suite names it (`"add": ["linear_svm"]`), for a yes/no,
category or ordered-category Target, beside the always-run models, never in place of one. It is
fitted on the stated, seeded sample of at most 200,000 Training rows, each design column scaled to
the same spread; a category Predictor is read as one 0/1 column for each level after the first. A
Target of several classes gets one boundary per class against the rest.

## What it assumes, and how the Toolbox checks

- A straight boundary between the classes, as the Logit's: gradient boosting, beside it, shows
  whether a bent one does better.
- Every class with rows in the sample, or the fit is refused with a warning proposing to merge the
  class with one like it.
- A fit that stops before it settles gives scikit-learn's warning, shown with the model.

## Its effect size, and how to read it

No coefficients with intervals. Read its Validation scores beside the Logit's and gradient
boosting's: AUC, calibration and skill against the baseline, each with its 95% interval. Its
chances are calibrated afterwards, so read its calibration curve before its chances.

## What it can't tell you

How much a Predictor moves a class's chance, with an interval: the Logit says that, with the same
kind of boundary.

## Going further

The SVM minimizes the hinge loss, max(0, 1 − margin) per row, plus a penalty on the size of its
coefficients, so rows well inside their side of the boundary cost nothing. Platt's method fits a
logistic curve to its distances on folds it wasn't fitted on, giving chances. A kernel SVM bends
the boundary and is out of the suite (see that entry).

## Sources

- Wikipedia, "Support vector machine": the margin, the hinge loss and the linear case.
- Wikipedia, "Platt scaling": turning the distances into chances.
- scikit-learn's documentation, "LinearSVC" and "Probability calibration": the fit and its
  calibration.
