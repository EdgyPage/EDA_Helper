# Permutation importance

Level: Black Belt
Kind: Method
Runs as: `suite_models.permutation_importances_of`
Source checked: yes

## What it is

A measure of how much a fitted model leans on each of its Predictors, for a model whose Model
card writes out no formula, such as gradient boosting or kNN. Take rows the model was never
fitted on, measure how far its predictions miss, then shuffle one Predictor's values among those
rows and measure again. Shuffling keeps the Predictor's own spread but breaks its link to the
Target and to the other Predictors, so the model can no longer use what it knew of it. The more
the misses grow, the more the model leans on that Predictor. Each Predictor is shuffled in turn,
the others left as they are.

## When the Toolbox runs or proposes it

explore's models step measures it for every fitted model whose card writes out neither a formula
(OLS, Logit, Poisson, quantile regression, the Gamma and negative binomial models, log-OLS) nor
rules (the shallow tree), robust regression, elastic net and the ordered and multinomial Logits
among them, and writes it on the model's Model card: the card's section in the Report and its
JSON copy in the Data packet. It reads a stated sample of at most 20,000 of the Validation
part's complete rows, drawn with the run's seed, and every one of them where the Validation part
holds fewer; the card says how many it read, out of how many. It never reads the Confirmation
part.

## What it assumes, and how the Toolbox checks

That the rows it reads are rows the model wasn't fitted on: on its own Training rows a model that
has learned the noise looks to lean on a Predictor more than it would on new rows. The Toolbox
reads the Validation part only.

That one shuffle is enough to read. Each Predictor is shuffled once, by the run's seed, so the
same run gives the same table; on thousands of rows one shuffle moves the misses by much more
than chance does for a Predictor the model uses, but a Predictor whose importance is near 0
may come out slightly below 0.

That the Predictors are not near copies of each other. Where two Predictors carry the same
information, shuffling one leaves the model the other, so each can look unimportant though the
pair matters. The collinearity part of the Report, its VIFs and condition indices, shows which
Predictors overlap.

## Its effect size, and how to read it

The rise in the model's loss when the Predictor is shuffled, in the loss's own units: for a
number Target the mean absolute miss, in the Target's units; for a yes/no Target or a Target
of classes, the log loss. For example: "shuffling distance_km raises gradient boosting's mean
absolute miss by 1.8 days (n = 20,000 of 240,000 Validation rows)": with distance_km's link
to the Target broken, the model misses by 1.8 days more on a typical row. A value near 0 says
the model barely uses the Predictor; it can be slightly below 0 by chance.

## What it can't tell you

Whether a Predictor changes the Target. It says what the model uses to predict, which may be a
stand-in for something else the data doesn't hold. Nor does it say in which direction the
Predictor moves the prediction, or by how much for a given change in it: a formula's
coefficients say that, which is why a card that writes out its formula shows them instead.

## Going further

Breiman introduced it for random forests, measured on each tree's left-out rows; the Toolbox
reads a held-out part, as Fisher, Rudin and Dominici's model reliance does. Shuffling a
Predictor asks the model about rows that may never occur together, such as a short distance
with a long delivery route, where its predictions rest on few or no rows, and the importance
includes those predictions.
A Predictor's importance also depends on the rest of the list: dropping its near copy from the
list can raise it.

## Sources

- Breiman, L. (2001). Random Forests. Machine Learning, 45(1), 5–32. Section 10: a
  Predictor's importance as the rise in the misses when its values are shuffled.
- Fisher, A., Rudin, C., & Dominici, F. (2019). All Models are Wrong, but Many are Useful.
  Journal of Machine Learning Research, 20(177), 1–81. Model reliance: the same measure on
  held-out rows after breaking a Predictor's association with the others.
- Molnar, C. (2022). Interpretable Machine Learning (2nd ed.). Section 8.5: permutation importance,
  on held-out rows, and its limits with Predictors that overlap.
