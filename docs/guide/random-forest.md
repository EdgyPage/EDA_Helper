# The size-capped random forest

Level: Black Belt
Kind: Method
Runs as: `suite_models: random_forest`, `suite_models.bend_check_of`
Source checked: yes

## What it is

A hundred decision trees, each grown on its own random draw of rows (and, for a Target of classes,
offered a random few Predictors at each split); the forest's prediction is the trees' mean, or
for classes the mean of the trees' chances of each class. Like gradient boosting it follows
bends and pairs of Predictors working together without being told, but it is built another way:
trees grown side by side, not one correcting the last. Here each tree is capped at 1,000 leaves
and grown on its own draw of 20,000 of the sample's rows, so its memory is the same at a million
rows as at ten thousand.

## When the Toolbox runs or proposes it

explore proposes it for any Target when, on the Validation part, gradient boosting's skill against
the baseline lies wholly above the explanatory model's (OLS, Logit, Poisson, the multinomial or
the ordered Logit), with the intervals apart. That is a reason to look for bends, or for Predictors
that work together, but the scores alone don't show either. The forest is built a different way
from gradient boosting: if its Validation scores also beat the explanatory model's, the gain doesn't
rest on gradient boosting alone. It is a Proposal citing the model checks' table; once a Decision accepts it, it
is fitted on the full and pruned lists on the stated, seeded sample of at most 200,000 Training
rows (the Run file's `suite.settings` changes it with `sample_rows`; see the entry on gradient
boosting), and scored on the Validation part beside the others.

Its settings, which the Run file's `suite.settings` may change under `"random_forest"`, are
`trees` 100 (from 10 to 500): more give steadier predictions, at memory and time that grow with
them, since every tree is held whole; `leaves` 1,000 (from 100 to 5,000), the most leaves a tree
grows: more follow finer detail, at more memory for every tree; and `rows_per_tree` 20,000 (from
5,000 to 100,000), the rows each tree is grown on: more give each tree more to learn from, at more
time, and fewer make the trees rougher. Its trees take about 16 bytes for each leaf of each tree,
for each class: about 1.6 MB at the defaults for a number Target. A value outside its range runs as
written, with a warning, and the Run plan warns when the forest would pass 600 MB or 1 GB.

## What it assumes, and how the Toolbox checks

- Nothing about the shape of the relation, which is why it is fitted.
- A category is read as its level codes, in their stored order, so one split can only group
  neighbouring codes: levels that act alike but sit apart in that order take more splits.
- Rows independent of each other; the scores' intervals resample whole Units.

## Its effect size, and how to read it

No coefficients. It is read by its Validation scores beside the other models: its median and
90th-percentile miss, or its AUC and calibration, and its skill against the baseline, each with its
interval at the run's confidence level.

## What it can't tell you

How a Predictor moves the Target: it has no coefficients, and its trees can't be read one by one.
Whether its shape holds on new data. Check on Confirmation if it stayed independent,
or use fresh observations if earlier findings there guided your choices.

## Going further

Each tree is grown on a draw with replacement of 20,000 rows, splitting at each step on the best
Predictor offered (every one for a number Target; for classes, a random few, as many as the square
root of their count: scikit-learn's defaults), best split first, until it has 1,000 leaves or
no split is left. Taking the mean of many trees that differ cancels much of each tree's own
noise. An uncapped forest grows each tree until its leaves hold a few rows, and is out of the
suite (see that entry).

## Sources

- Wikipedia, "Random forest", en.wikipedia.org/wiki/Random_forest: bagging (each tree on a draw
  of rows with replacement), random subsets of Predictors at each split, and the mean of the trees
  lowering the spread of the prediction.
- scikit-learn's documentation, "RandomForestRegressor",
  scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html: every
  Predictor offered at each split by default, the trees' mean, and the settings the cap uses,
  `max_leaf_nodes` (grown best split first) and `max_samples`.
- scikit-learn's documentation, "RandomForestClassifier",
  scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html: the
  square root of the Predictors' count offered at each split by default, and the chances as the
  mean of the trees' chances.
