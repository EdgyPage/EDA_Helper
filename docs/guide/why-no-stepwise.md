# Why the Toolbox never picks Predictors by stepwise p-values

Level: Black Belt
Kind: Idea
Runs as: an Idea
Source checked: yes

## What it is

Stepwise selection fits a model, drops (or adds) the Predictor with the weakest (or strongest)
p-value, and repeats until every Predictor left passes a threshold. It is quick, and the final
model's p-values and intervals look clean. They are not honest: the same data picked the
Predictors and then tested them, so each p-value left is too small, each interval too narrow,
and each kept coefficient biased. Run on fresh data, the model it picked often fits much worse
than it did on the data that picked it. The Toolbox never runs it.

## When the Toolbox runs or proposes it

Everywhere a model's Predictors are chosen. In its place:

- Predictors that overlap are pruned without looking at the Target, by VIF (see the VIF and
  pruning entries): a Proposal you decide, which adds no selection bias to the p-values, since
  the Target played no part in it;
- any choice that does look at the Target (which model, which transform of the Target) is made
  on the Training and Validation parts of the Split, and the chosen model is scored once on the
  Confirmation part, which played no part in choosing it;
- a model is never praised on the data it was chosen on: its headline score is the Validation
  or Confirmation part's.

## What it assumes, and how the Toolbox checks

That honest intervals matter more than a short model. The Toolbox holds it by its order of
steps: the Split is made in prepare before any Analysis, the Confirmation part is opened only
to confirm, and the Report counts each time it was opened and warns past one.

## Its effect size, and how to read it

None of its own. A model the Toolbox fits keeps every Predictor it was given, except those
pruned by a Decision, so its intervals are read as usual; a Predictor whose interval spans zero is
"not detected", not dropped.

## What it can't tell you

Which Predictors matter for prediction. That is a question for held-out scores: compare a
model with and without a group of Predictors on the Validation part.

## Going further

Picking among many models with the data, then testing the winner on the same data, is the
problem multiplicity adjustments face, in a form they can't fix: the number of models stepwise
looked at isn't known, and the choice depends on the data. Splitting the data is the one remedy
that also covers choices made by eye while exploring. Penalized fits such as the lasso shrink
coefficients in place of dropping them, but their p-values need the same care, so the Toolbox
leaves them out of explanation and keeps held-out scores for prediction.

## Sources

- Wikipedia, "Stepwise regression", en.wikipedia.org/wiki/Stepwise_regression: the method, and
  its criticisms: tests biased since they are based on the same data, a fit that looks better
  than it is, and a fit much better in the sample than on new data.
- Harrell, F. E., Regression Modeling Strategies, course notes, section 4.3 Variable Selection,
  freely readable on the author's site at hbiostat.org/rmsc/multivar.html: after stepwise
  selection the coefficients and R-squared are biased, standard errors and p-values too small,
  and the intervals no longer mean what they say.
- Smith, G. (2018). Step away from stepwise. Journal of Big Data, 5, 32. Freely readable from
  the author's college at scholarship.claremont.edu/pomona_fac_econ/13. Stepwise selection
  keeps chance relationships, more so with many candidate Predictors.
- Wikipedia, "Training, validation, and test data sets",
  en.wikipedia.org/wiki/Training,_validation,_and_test_data_sets: a model is tuned on a
  validation set and judged once on held-out data that played no part in choosing it.
