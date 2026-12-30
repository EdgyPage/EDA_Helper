# The one-standard-error rule: a model's smallest list

Level: Green Belt
Kind: Method
Runs as: `steps_explore_model_sizes._smallest_lists_of`
Source checked: yes

## What it is

A way to ask how few Predictors would do. A model's Validation score comes from a limited
number of rows, so a small difference between two scores can be chance. The standard error
says how far a score tends to move by chance alone. The rule takes the best score, allows one
standard error of slack, and finds the shortest Predictor list whose score is still inside it.
The Report calls that list the model's smallest list and shows it beside the model's best.

## When the Toolbox runs or proposes it

explore works it out for each Target the guided search ran on, for each model it searched. It
compares the Predictor lists the model was already scored on, and it makes no fit to do so.
A model scored on one list only has that list as both its best and its smallest.

The smallest list is never the pick. The leaderboard, the models Checked on Confirmation and every
other choice stay as they are without it. In the Toolbox's own trials, on 160 made-up samples, how
often a smallest list did as well on the Confirmation part differed between the models, on few samples
each. Where it was shorter than the best list, it scored more than one standard error worse about 1
time in 4 for gradient boosting (14 of 55) and 1 in 3 for k-nearest neighbours (11 of 31). The
logistic model's (Logit's) was shorter only 10 times. It held in all 10, too few to show that it
always would. A model not named here isn't shown to be safer.

## What it assumes, and how the Toolbox checks

- **Lists scored on the same rows.** Every list is scored on all the Validation rows. The
  Toolbox reads one standard error from the best list's interval, which resamples whole Units:
  a 95% interval is about 3.92 standard errors wide, so its width divided by 3.92 is one.
- **Fits made in like ways.** Two lists' fits can differ in more than the list, such as a model
  setting the search chose. With more than 50,000 Training rows, some lists were fitted on a
  sample and others on every row, which can favour the full list. The table's caption says so.

## Its effect size, and how to read it

The table gives each list's count of Predictors and its Validation loss, where smaller is better,
the best loss plus one standard error, which the smallest list's loss must not pass, and the
smallest list's loss minus the best list's with a paired interval. Paired means both lists are
scored on the same resamples, so the interval is for the difference itself. For example, OLS misses
by a median of 10.0 minutes on its best list of 21 Predictors, and one standard error is 0.4
minutes. Its list of 5 misses by 10.3 minutes, inside 10.4, so it is the smallest list. The
difference is 0.3 minutes (95% interval -0.1 to 0.7, n = 4,100 Validation rows): 16 fewer Predictors
to collect, for a miss that may be up to 0.7 minutes longer.

The leaderboard groups models by size too: 1-2, 3-4, 5-8, 9-16 and 17 or more Predictors. The
best model of each group has its own paired interval against the best model overall. That one
compares different models. The smallest list compares one model with itself.

## What it can't tell you

That the shorter list is as good. Within one standard error means these rows don't separate the two
lists clearly, and the shorter one can still be worse on new rows. Nor does it say the Predictors it
leaves out have no relation with the Target: one may repeat another that stayed. To use a smallest
list, copy the table's last column into `suite.pin` in a new run and read that run's Confirmation
score. The best and smallest lists can share a name and differ in count, such as `full` with 35
Predictors and `full` with 8. The search's other choices make that difference: a fit can leave out
the columns the Toolbox made from the Predictors, and one with interactions can add the Predictors
they are made from. The last column names those choices too, since a pin that leaves one out takes
the plain fit's choice.

## Going further

Breiman and others proposed the rule for choosing how far to prune a tree: take the simplest
tree within one standard error of the best. It favours a simple model where scores are close.
There the standard error comes from cross-validation, which scores the model on several parts of
the rows in turn. Here it comes from resampling the one Validation part. A later study found that
the rule's pick often predicts a little worse than the best score's.
The Toolbox reports the list and leaves the choice of model to the Validation score.

## Sources

- Therneau, T. M., & Atkinson, E. J. An Introduction to Recursive Partitioning Using the RPART
  Routines, cran.r-project.org/web/packages/rpart/vignettes/longintro.pdf, section 4.2: the
  1-SE rule, which takes the simplest model whose error is within one standard error of the
  smallest.
- Chen, Y., & Yang, Y. (2021). The One Standard Error Rule for Model Selection: Does It Work?
  Stats, 4(4), 868-892. Freely readable at www.mdpi.com/2571-905X/4/4/51. The rule's origin in
  Breiman and others' work on trees, and that it often predicts no better than the best score's
  model, or worse.
- Cochrane Handbook for Systematic Reviews of Interventions, chapter 6, section 6.3.1,
  www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-06: a standard error
  as a 95% interval's width divided by 3.92.
