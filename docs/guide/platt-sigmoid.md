# Platt's sigmoid

Level: Black Belt
Kind: Method
Runs as: `augmentation.out_of_fold_repair_of`
Source checked: yes

## What it is

A curve that turns a model's scores into chances. After resampling Training rows, a model
can learn class shares that differ from those of the actual process. The sigmoid can move
its chances closer to how often a class occurs among rows with those scores.

## When the Toolbox runs or proposes it

The Toolbox uses this repair after the rare-class sample, random oversampling, SMOTE or
SMOTE-NC. For each fold, it sets aside whole Training Units, resamples and fits on the
other Training Units, then scores the real rows in the Units it set aside. It uses those
out-of-fold scores to fit the sigmoid. Validation checks the repair on a separate part
of the data.

## What it assumes, and how the Toolbox checks

The curve needs at least two classes, at least two folds, and at least one Unit per fold.
If the fitting rows for any fold lack a class, the fold cannot be fit, or the resulting
scores cannot support a sigmoid, the Toolbox keeps the original chances and returns
the reason. Read the Calibration curve entry for how Validation checks the intercept
and slope.

## Its effect size, and how to read it

Read both Calibration curves on Validation. In a bin where the observed share of yes is
20%, moving the mean predicted chance from 40% to 22% brings that bin closer to the
observed share. Read the other bins and the intercept and slope intervals before using
the repair for a decision.

## What it can't tell you

Whether the same calibration will hold when the process or class shares change. A sigmoid
can also miss a more complicated pattern in how observed shares vary across scores.

## Going further

The Toolbox fits a logistic regression of the actual class on the log odds of the model's
out-of-fold chances. For several classes, it fits a curve for each class against the others
and scales the resulting chances to sum to one.

## Sources

- Niculescu-Mizil, A. and Caruana, R. (2005), “Predicting good probabilities with supervised
  learning”, ICML, cs.cornell.edu/~alexn/papers/calibration.icml05.crc.rev3.pdf. Describes
  sigmoid calibration and compares it with other calibrators.
- scikit-learn user guide, “Probability calibration”, scikit-learn.org/stable/modules/calibration.html.
  Explains calibrating on held-out data and normalizing chances for multiple classes.
