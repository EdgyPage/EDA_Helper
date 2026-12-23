# The linear SVM

Level: Black Belt
Kind: Method
Runs as: `suite_models: linear_svm`
Source checked: yes

## What it is

A linear support vector machine: a model of a Target of classes that draws the straight boundary
(a flat plane with more Predictors) leaving the widest margin between the classes, judged mostly
by the rows near the boundary. It gives a side of the boundary, not a chance; the Toolbox turns
its distances from the boundary into chances by Platt's method, fitted on three folds of its
sample.

## When the Toolbox runs or proposes it

explore runs it only when the Run file's suite names it (`"add": ["linear_svm"]`), for a yes/no,
category or ordered-category Target, beside the always-run models, never in place of one. It is
fitted on the stated, seeded sample of at most 200,000 Training rows (the Run file's
`suite.settings` changes it with `sample_rows`; see the entry on gradient boosting), each design
column scaled to the same spread; a category Predictor is read as one 0/1 column for each level
after the first. A Target of several classes gets one boundary per class against the rest.

Its one setting, which the Run file's `suite.settings` may change under `"linear_svm"`, is `C` 1
(from 0.01 to 100), how much the misses weigh against keeping the coefficients small: a larger C
follows the Training rows more closely, and a smaller one keeps the coefficients small and the
fit steadier. A value outside its range runs as written, with a warning; the Report names
it when it is changed.

## What it assumes, and how the Toolbox checks

- A straight boundary between the classes, as the Logit's: gradient boosting, beside it, shows
  whether a bent one does better.
- Every class with rows in the sample, or the fit is refused with a warning proposing to merge the
  class with one like it.
- A fit stops when it converges, which means more passes over the rows would barely change it.
  The Model card calls these passes iterations. A fit that reaches the limit of 1,000,000 passes
  first gives scikit-learn's warning, shown with the model, and its Model card says it stopped
  without converging. The card names each of the three folds whose fit stopped there.

## Its effect size, and how to read it

No coefficients with intervals. Read its Validation scores beside the Logit's and gradient
boosting's: AUC, calibration and skill against the baseline, each with its interval at the run's
confidence level. Its chances are calibrated afterwards, so read its calibration curve before its
chances.

## What it can't tell you

How much a Predictor moves a class's chance, with an interval: the Logit says that, with the same
kind of boundary.

## Going further

The SVM minimizes the hinge loss, max(0, 1 − margin) per row, plus a penalty on the size of its
coefficients, so rows well inside their side of the boundary cost nothing. scikit-learn's
LinearSVC, which the Toolbox runs, squares the hinge loss by default, which still leaves those
rows at nothing. Platt's method fits a logistic curve to its distances on the fold it wasn't
fitted on, giving chances: three SVMs, each fitted on two folds and calibrated on the third,
whose chances are taken as their mean. A kernel SVM bends the boundary and is out of the suite
(see that entry).

## Sources

- Wikipedia, "Support vector machine", en.wikipedia.org/wiki/Support_vector_machine: sections
  "Linear SVM" and "Soft-margin", the widest margin set by the rows nearest the boundary, and the
  hinge loss plus a penalty on the coefficients' size.
- Wikipedia, "Platt scaling", en.wikipedia.org/wiki/Platt_scaling: a logistic curve
  1 / (1 + exp(A·f(x) + B)) fitted to the SVM's distances, on held-out rows to avoid bias.
- scikit-learn's API reference, "sklearn.svm.LinearSVC",
  scikit-learn.org/stable/modules/generated/sklearn.svm.LinearSVC.html: the squared hinge loss
  by default, one boundary per class against the rest, and no chances of its own.
- scikit-learn's API reference, "sklearn.calibration.CalibratedClassifierCV",
  scikit-learn.org/stable/modules/generated/sklearn.calibration.CalibratedClassifierCV.html:
  the sigmoid (Platt's) method by default, each fold's model fitted on the others and calibrated
  on it, the chances taken as their mean, and one class against the rest for several classes.
- scikit-learn's user guide, "Probability calibration",
  scikit-learn.org/stable/modules/calibration.html: calibrating a model's scores into chances.
