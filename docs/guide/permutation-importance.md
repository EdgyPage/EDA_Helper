# Permutation importance

Level: Black Belt
Kind: Method
Runs as: `understanding.permutation_importances_of`
Source checked: yes

## What it is

Permutation importance measures how much a fitted model leans on a Predictor. The Toolbox
scores the model, shuffles one Predictor's values across the same rows, and scores it again.
Shuffling keeps the Predictor's values but breaks their original pairing with the Target and
other Predictors. A worse score after shuffling is evidence that the model uses that
Predictor. This applies to fitted formulas as well as to models such as gradient boosting.

## When the Toolbox runs or proposes it

If a plain fit gives missing chances on Validation, its Model card explains why
it has no importance estimates. A search candidate refused for missing chances
drops out of the search. The method measures the models in the leaderboard slots the
Report shows, and those the search's rounds needed to choose Predictors. Any other
model's card says that it wasn't measured, and why. For each fit it measures, it reads a seeded sample of
up to 20,000 complete Validation rows and measures each Predictor five times. It shuffles a
category's whole column, so all the terms made from that category move together. It also
shuffles each collinear cluster as a group. A cluster is a
set of Predictors that carry overlapping information. The same shuffle moves every member,
preserving the combinations of values inside the cluster.

## What it assumes, and how the Toolbox checks

The Validation rows represent the cases the model will predict. The Toolbox measures the
original and shuffled predictions on those same rows. The interval uses 500 resamples
of whole Units at every confidence level. It compares the scores on the same Units
in each resample. At 99.9% each limit lies between the two most extreme draws at its
end. A single draw can move a limit across zero, so read a limit near zero cautiously.
The estimate and interval describe this fitted model and the five shuffles.

## Its effect size, and how to read it

Importance is the mean drop in the main score across the five shuffles. For a number
Target, that means the increase in median miss, measured in the Target's units. For yes/no
it means the decrease in AUC, the model's ability to rank yes cases above no cases. For a
Target of several classes it means the increase in log loss, which rises when the model puts
too little probability on the true class.

For example, shuffling delivery distance might raise the median miss by 1.8 days, with an
interval of 1.2 to 2.4 days. The model leans on delivery distance. If shuffling two overlapping
Predictors together hurts the score more than shuffling either alone, the model leans on
them as a group. It may be able to use one Predictor when the other is shuffled. An interval
that includes zero leaves uncertainty about whether that shuffle hurt the score.

## What it can't tell you

The result describes how a fitted model uses its inputs. A Predictor may stand in for
something the data did not record. Changing that Predictor in the world can have a different
effect. To see how the model's predicted value changes as a number Predictor varies, read
the model curve.

## Going further

Shuffling can create combinations that rarely occur, such as a short delivery distance with
the travel time of a long route. Read the collinearity findings alongside the importance table
when Predictors overlap.

## Sources

- Fisher, A., Rudin, C., & Dominici, F. (2019). All Models are Wrong, but Many are Useful.
  Journal of Machine Learning Research, 20(177), 1–81. Section 3 connects changes in loss
  after switching inputs to permutation importance.
