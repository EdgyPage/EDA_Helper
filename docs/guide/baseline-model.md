# The baseline model

Level: Green Belt
Kind: Method
Runs as: `suite_models: baseline`
Source checked: yes

## What it is

The simplest prediction there is, which reads no Predictor at all. For a number Target it
predicts the Training part's median for every row. For a yes/no Target it gives every row the
same chance of a yes, the share of yes in the Training part; for a Target of several classes,
each class's share. Its most common class is what it would name for every row. For a Target of
kind time to event, it is one Kaplan-Meier curve over every Training Unit (see that entry): every
Unit gets the same risk, and the same share without the event at each horizon.

Every other model is measured against it. A model that can't beat the baseline on rows it wasn't
fitted on, by more than the interval's width, adds nothing those rows can show.

## When the Toolbox runs or proposes it

explore always fits it, for every Target, in its models step, beside the other always-run
models, and scores it on the Validation part with the rest. Each other model's skill against the
baseline (see that entry) compares the two on the same rows.

## What it assumes, and how the Toolbox checks

Nothing about the data's shape. The median is used for a number Target because the models are
judged by how far they miss, and the median is a value whose misses are smallest in total (with
an even number of rows, any value between the middle two does as well). It reads only complete
rows, as every model does, so it is fitted and scored on the same rows as the models it is set
against.

## Its effect size, and how to read it

It has none of its own; it is the yardstick. Its median error says how far a prediction with no
information misses: "with no Predictors, the median miss is 22 minutes (95% interval 20 to 24, n
= 4,100 Validation rows)". For a yes/no Target its AUC is 0.5 by design, since it ranks no row
above another, and for a time-to-event Target so is its Harrell's C (see Concordance), for the
same reason.

## What it can't tell you

Whether the Predictors matter in the business: a model can beat the baseline by a margin too
small to use. Read the skill against the baseline, and the misses in business units.

## Sources

- Wikipedia, "Median", en.wikipedia.org/wiki/Median: section "Optimality property", a sample
  median minimizes the mean of the absolute deviations.
- scikit-learn's user guide, "Dummy estimators" (section 3.4.8),
  scikit-learn.org/stable/modules/model_evaluation.html#dummy-estimators: a model that ignores
  the Predictors (the Training median, or each class's share) as a check other models are
  compared against.
