# QDA: quadratic discriminant analysis

Level: Black Belt
Kind: Method
Runs as: `suite_models: qda`
Source checked: yes

## What it is

LDA (see that entry) with one change: each class has its own spread and its own relations between
Predictors, not one shared by all. A row's chance of each class comes from how close it lies to
each class's centre, measured in that class's own spread, so the boundaries between classes curve.

## When the Toolbox runs or proposes it

explore runs it only when the Run file's suite names it (`"add": ["qda"]`), for a yes/no, category
or ordered-category Target, beside the always-run models, never in place of one. It is fitted on
the stated, seeded sample of at most 200,000 Training rows; a category Predictor is read as one
0/1 column for each level after the first.

## What it assumes, and how the Toolbox checks

- Each class a bell curve over the Predictors, as LDA's: a 0/1 column is not one, and its
  calibration curve on the Validation part shows how far its chances stray.
- Enough rows in every class to measure its own spread: a class with few rows, or a 0/1 column
  that never changes within a class, makes its spread unmeasurable, and scikit-learn's warning is
  shown with a proposal to merge the class with one like it, or to name LDA in the suite.
- Every class with rows in the sample, or the fit is refused.

## Its effect size, and how to read it

No coefficients. Read its Validation scores beside LDA's, the explanatory model's and gradient
boosting's: AUC, calibration and skill against the baseline, each with its interval at the run's
confidence level.

## What it can't tell you

How much a Predictor moves a class's chance with an interval. A curved boundary that fits the
Training part may not hold: the Validation scores say whether it does.

## Going further

With each class's own spread, the distance to each centre is a quadratic in the Predictors, so the
boundary where two classes' chances are equal curves. It learns a spread table per class where
LDA learns one shared by all, so each table rests on that class's rows alone; discriminant
analysis asks that the smallest class hold more rows than there are Predictors.

## Sources

- Wikipedia, "Quadratic classifier", en.wikipedia.org/wiki/Quadratic_classifier: QDA drops LDA's
  shared spread, and the boundary between classes is a quadratic surface.
- Wikipedia, "Linear discriminant analysis", en.wikipedia.org/wiki/Linear_discriminant_analysis:
  the smallest class must hold more rows than there are Predictors.
- scikit-learn's documentation, "Linear and Quadratic Discriminant Analysis",
  scikit-learn.org/stable/modules/lda_qda.html: each class a bell curve with its own spread, the
  chance of a class from the distance to its centre in that spread, and the fit the Toolbox runs.
