# Learning curves

Level: Black Belt
Kind: Method
Runs as: `understanding.learning_curve_of`
Source checked: yes

## What it is

A learning curve shows how the same kind of model scores as it is fitted on more Training
rows. Each fit uses the same Predictors and settings, and reuses the fill values and pooled
categories chosen from the full Training part. The Toolbox scores every point on the same
complete Validation rows.

## When the Toolbox runs or proposes it

The explore Report shows learning curves for gradient boosting and the explanatory model.
For another model, add `learning_curve:<model>` to `suite.add` in the Run file.

The method tries preset sizes of 12,500, 25,000, 50,000, 100,000 and 200,000 Training rows
that the Training part is large enough to supply. For example, with 13,000 Training rows,
the curve tries 12,500.
The samples offered for fitting grow by adding rows, so each contains the preceding sample.
A known Training limit ends the curve at that size. Some models may sample fewer rows than
they were offered. If that happens, the curve gives the number actually used and ends with a
warning. A fit that fails at one size gets a warning and the Toolbox can still try the
remaining sizes.

## What it assumes, and how the Toolbox checks

The Training samples and Validation rows should represent the cases of interest. Suppose
each order is a Unit with several rows. When the Toolbox resamples orders from Validation,
it keeps each order's rows together and scores both of the final two fits on the same
drawn orders. This gives a score difference for each draw. Each plotted interval shows
uncertainty in one score. The paired interval shows uncertainty in the difference between
the two scores.

## Its effect size, and how to read it

A number Target's score is the median miss in the Target's units. The score is AUC for a
yes/no Target and log loss for a Target of several classes. Lower median miss and log loss
are better. Higher AUC is better. For example, doubling from
100,000 to 200,000 rows might improve the median miss by 0.3 days, with an interval of 0.1
to 0.5 days. More data may still help. If the interval includes zero, the Toolbox reads
the last comparison as “no measurable gain from more rows” and gives the two measured sizes,
the score and the interval. The interval can still include gains that would matter to your
study. Comparing scores requires at least two Training sizes that produced a Validation score.

## What it can't tell you

The curve measures how this kind of model scored over the Training sizes tried. A flat
last step can reflect an uncertain comparison or a model that has learned about as much as
it can from these Predictors. Even when the last fit scores better, the size of the next
gain is uncertain, especially if future rows come from a different mix of cases.

## Going further

Two kinds of model can score similarly at one Training size and differ at another. Compare
their curves at the same Training sizes and on the same Validation cases.

## Sources

- Perlich, C., Provost, F., & Simonoff, J. S. (2003). Tree Induction vs. Logistic Regression:
  A Learning-Curve Analysis. Journal of Machine Learning Research, 4, 211–255. Uses changes
  in Training size to study predictive scores across model families.
