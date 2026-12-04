# LDA: linear discriminant analysis

Level: Black Belt
Kind: Method
Runs as: `suite_models: lda`
Source checked: no

## What it is

A model of a Target of classes (yes/no, or categories) that pictures each class's rows as a bell
curve over the Predictors, every class with the same spread and the same relations between
Predictors, but each centred in its own place. A row's chance of each class comes from how close
it lies to each centre. The boundaries between classes are straight lines (flat planes with more
Predictors), as the Logit's are.

## When the Toolbox runs or proposes it

explore runs it only when the Run file's suite names it (`"add": ["lda"]`), for a yes/no, category
or ordered-category Target, beside the always-run models, never in place of one. It is fitted on
the stated, seeded sample of at most 200,000 Training rows; a category Predictor is read as one
0/1 column for each level after the first.

## What it assumes, and how the Toolbox checks

- Each class a bell curve over the Predictors: a 0/1 column is not one, so its chances can stray;
  its calibration curve on the Validation part shows how far.
- One shared spread for every class: QDA (see that entry) lets each class have its own.
- Every class with rows in the sample: a class with none is refused, with a warning proposing to
  merge it with a class like it.

## Its effect size, and how to read it

No coefficients with intervals. Read its Validation scores beside the Logit's and gradient
boosting's: AUC, calibration and skill against the baseline, each with its 95% interval.

## What it can't tell you

How much a Predictor moves a class's chance, the others held fixed, with an interval: the Logit
gives that. Where its bell-curve picture is far off, its chances are too.

## Going further

LDA puts a row in the class whose centre is nearest once distances are measured in the shared
spread's units (the Mahalanobis distance); with a shared spread, the boundary between two classes
is where the two distances are equal, a straight line. When its picture holds it needs fewer rows
than the Logit for the same accuracy; when it doesn't, the Logit, which assumes less, is safer.

## Sources

- Wikipedia, "Linear discriminant analysis": the model, its shared spread and straight boundaries.
- scikit-learn's documentation, "Linear and Quadratic Discriminant Analysis": the fit the Toolbox
  runs.
