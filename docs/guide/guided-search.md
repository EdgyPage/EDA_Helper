# Guided search

Level: Green Belt
Kind: Method
Runs as: `search.run_search`
Source checked: yes

## What it is

The guided search compares ways to fit a model. It works through missing-value fills, Predictors made
by standard transformations such as the month from a date, a flag where a number is zero or above its
median, a category made of a few flags, interactions, the list of Predictors, class balance and each
model's preparation in that order. Each stage starts with the columns and choices from the stages
before it. The last stage compares models and their settings. It uses successive halving, which fits
promising candidates again on larger Training samples.

## When the Toolbox runs or proposes it

The explore Workflow runs the search where `suite.search` is `"default"`.
Set it to `"off"` for the plain fit. A model listed in `suite.pin` is fitted once
with its pinned choices and skips the search stages.

The search can start with a check, the Target gate, which only warns. Each round after it only
removes. `suite.rounds` says which of these run:

- `"off"`: none. Every Target is searched, and every model is ranked.
- `"gate"`: the Target gate alone, which drops no model. kNN still has no rank where its own check
  finds no evidence (see "kNN: k nearest neighbours"). The gate checks whether two simple models show
  evidence of predicting a Target. Where they don't, the Report warns that the evidence was weak,
  and the search runs anyway (see "Target gate").
- `"one"`, the default: the gate, then one search. A model is then dropped unless its best
  fit is shown to beat the baseline: the whole paired interval of its gain on Validation
  must be above 0, in the measure given below. A dropped model keeps
  its score but has no rank, no importance intervals and no Segment tables.
- `"shrink"`: all of that, then shorter lists. A Predictor leaves every list where no screen kept it
  and no kept model was shown to need it: no importance interval of theirs lies above 0 for it. The
  search then runs again on what is left, up to 3 cycles in all. A fit that read a removed Predictor
  has no rank. It can make up to 3 times the fits. Choose this when a shorter list matters more to
  you than the time.

`suite.routing` says whether parts of the rows get a search of their own:

- The name of a category column, such as `"site"`: one search on every row, whose models read that
  column, and one on the rows of each of its categories, whose models read no other row and not that
  column. What a search learns, such as fills, power transforms and bins, it learns from its own
  Training rows.
- `"off"`: one search, of every row.
- `"auto"`, the default: the same as `"off"` for now, since the search doesn't yet look for such
  parts by itself.

With a column named:

- **Rows a category needs:** at least 400 Training rows and one Validation row that hold the
  Target. For a yes/no Target, at least 40 of those Training rows and one of those Validation
  rows must have the rarer outcome. The run log says why any other category has no search.
- **What you get:** a Model card and a Replay script for each category's leading model. The table
  `table:category-searches-<Target>` puts its loss beside that of the all-rows model, the one
  the search on every row ends with, on the same Validation rows.
- **What the run doesn't choose:** between a category's model and the all-rows model. The
  all-rows model serves every row with a category it learned, and Segments and Confirmation read that one alone.
- **What it costs:** the Run plan's table `table:run-plan-category-searches` says, for Grouping
  columns only.
- **A time until an event** has no search, so its rows aren't split.

These aren't the halving rounds, in which successive halving fits promising candidates again
on larger samples.

What a model is judged by depends on the Target:

- **A number:** the mean absolute miss, which the scores table calls the mean absolute error. The
  leaderboard ranks by the median miss, so the two can differ. A model that helps only on the rows
  the baseline misses by most can lower the mean and leave the median alone. So the baseline can
  rank first even where a model was kept.
- **A yes/no:** AUC, which the leaderboard ranks by too. The baseline's AUC is 0.5. A fit of noise
  can land on either side of it, and each fit compared is one more chance to land well above. So
  with 5 fits compared in a run at 95%, each has a 99% interval: the 5% is shared among the 5. With
  one fit, the interval stays at 95%.
- **Several classes:** log loss over every class. Each class's leaderboard ranks by AUC, so there
  every fit of a kept model must be shown to beat the baseline by log loss to have a rank.

Only a yes/no Target's intervals allow for the number of fits. A fit of noise moves its predictions
away from the baseline's for no reason. That usually makes the mean absolute miss or the log loss
worse, so noise rarely passes on those. AUC reads only the order of the rows, so noise passes on it
more often. We tried this on made-up data where nothing predicted the Target. With no allowance, a
model ranked first for 5 of 510 number Targets, none of 510 Targets of three classes and 115 of 810
yes/no Targets. With the allowance, it was 29 of 810 yes/no Targets. So a model can still pass by
luck: check its score on Confirmation.

A model whose best fit predicts the same as the baseline for every row has a gain of 0 and is
dropped. AUC reads only the order a model puts the rows in, so a yes/no model can rank rows well and
still predict poor chances. Where the chosen model's log loss on Validation is no better than the
baseline's, the Report warns beside the leaderboard, on the model's Model card and in "What explore
left out". It gives both log losses, so you can tell a near tie from a large gap. Use such a model
to put rows in order, and don't read its chances as probabilities (see "Log loss"). The warning is
given at every level of `suite.rounds`. At `"gate"` and `"off"`, where no model is compared with the
baseline, it adds that the order wasn't tested either.

No Predictor leaves the Report. Its part "What explore left out" gives each one the chosen model
leaves out a class, with the evidence: noise, redundant (see "Redundant Predictor"),
interaction-only (see "Interaction information") or uncertain.

The search saves each fit of a stage, a runner-up check or a pinned model in a
Checkpoint. After an interruption, it keeps those fits and restarts at the first
unfinished one, even within a stage. Successive halving's fits are not saved, so a
resumed search compares the models and their settings again. A change to a
stage's options or a Run file setting it reads starts the search again at that stage.
Changing the data or a setting shared by all stages starts it from the beginning.

## What it assumes, and how the Toolbox checks

Two stand-ins compare how to prepare the columns before the last stage fits the models under
consideration: one for tree models and one for the rest. For tree models, it is histogram gradient
boosting with 100 trees of maximum depth 6. For the others, it is the explanatory model for the
Target type, such as OLS for a number Target or Poisson for a count. Both use the same sample of up
to 50,000 Training rows and all Validation rows. To try the flags beside the columns, they read every
Training row instead. Each stand-in picks options for its own group of models. Two
choices are the exceptions. Each Family, such as the linear models or the forests, chooses its
Predictor list from its own models' fits, and each model that has a preparation to choose picks it
by its own fits (see the next section).

## Its effect size, and how to read it

A scored option has a Validation loss and an interval for that loss. A smaller loss
means better predictions by the measure used for the Target. The flags, the Predictor list and
the preparation need more: another option replaces today's only where a paired interval shows it
better. In every other stage, the smaller estimate wins even when the intervals overlap. For
example, if the tree stand-in has losses of 0.82 with the median fill and 0.91 with
the mean fill, the search carries the median fill forward for tree models. The search
warns and skips an option it cannot score. If none can be scored, the stage adds no
choice for that stand-in.

The zero flags stage asks whether zero is a case of its own, such as no orders at all, which a
straight line through the other values misses. `on` gives a model a flag beside each number column
that has at least 20 zeros and 20 other values in Training: `orders_is_zero` is 1 where `orders` is
zero, and 0 elsewhere, also where `orders` is missing. The number itself stays. No flag is made for a
column of two values, or where the dataset holds the same flag already. `off`, the numbers alone,
stays unless a paired interval shows `on` better.

The median flags stage, `median_flags`, asks the same of the middle of a number: does the Target step
up or down there, which a straight line misses? `on` adds a flag beside each number column that has at
least 20 Training rows above its median and 20 others, such as `orders_above_median`, which is 1 where
`orders` is above its median on the Training rows and 0 elsewhere. A value equal to the median counts
as not above it. Every later row, new ones too, is compared with that same Training median. Where
`orders` is missing the flag is 0, and `orders_was_missing`, the mark of a filled value, tells such a
row from one that isn't above the median. As at zero, no flag is made that the dataset holds already.
The number stays beside its flag, since a flag alone throws away how far above the median a value is:
in a test where the Target rose in a straight line, a median flag alone caught 74% of what the number
itself did.

The flags together stage, `flags_together`, looks for two or three flags that count only together. For
example, a rush order and a gift order may each cost the usual amount, and an order that is both may
cost much more. The flags are the yes/no columns and each number above its median. On every Training
row, the search takes the residuals: what is left of the Target once what each Predictor says of it
alone is taken out. It asks which pairs of flags, and which threes of the first 40 yes/no columns,
those residuals follow. It weighs hundreds or thousands of sets, so one can look clear by luck. A set
is offered only where the chance of one as clear, with nothing there, is at most 3% after allowing for
every set it weighed. `on` then adds one category with a level for each way the flags meet. Here,
unlike in a median flag, a missing value is a side of its own. A number in the set is weighed cut at
its median, and the cut is then moved to where the set says most. A value equal to the cut counts as
not above it. The columns themselves stay, so where a model has a formula, add a row's coefficient for
the category to those of its columns, and read none of them alone. `off` stays unless a paired interval
shows `on` better. It looks only where the Target is a number or yes/no, and doesn't look for more than
three flags, or for threes with a number among them.

The predictors stage chooses the list of Predictors, and asks for more evidence. It
tries these lists, each under the name the Report uses:

- `full`: every Predictor offered. When `"shrink"` searches again, it is every Predictor
  still in the lists.
- `pruned`: those your pruning Decisions keep (see "Pruning Predictors by VIF").
- `elastic_net`: those an elastic net keeps, for a number Target only (see "Elastic net").
- `grid`: those whose one-Predictor test in the test grid has an adjusted p-value of
  0.05 or less (see "The Benjamini-Hochberg adjustment").
- `mutual_information`: those that tell something about the Target when read alone,
  by a curve as well as a straight line (see "Mutual information").
- `relief`: those that differ more between two similar rows when their Target values
  differ than when they are the same (see "ReliefF").
- `stability`: those a lasso keeps choosing on random halves of the rows (see "Stability
  selection").
- `mean`, `lowest`, `highest`, `count` and `time_since_last`: `full`, and one kind of summary of
  the rows of each linked dataset that has several to read for one of the Target's Training rows
  (see "Columns read from linked datasets"). A run with no such dataset has none of these.

`suite.pin` can also name `blanket`, the Markov blanket the Run plan found for the Target
(see "Markov blanket"). No stage tries it: only a pinned model reads it.

The `grid`, `mutual_information`, `relief` and `stability` lists come from screens. VIF pruning,
with its cutoff of 10, then drops the Predictors of each that repeat others. A list that keeps
nothing isn't tried. Where two lists give a stand-in the same Predictors, it is fitted on them once,
and the Report names both. A stand-in that turned off the Predictors made by standard
transformations, such as a category's frequency, reads every list without them, `full` too, and the
Report's table says so. A list of Predictors made that way alone then has nothing left to try, and
the Report says that too. Below the table, a line opens to each list's Predictors.

The search scores every list, then compares the one with the smallest loss with the full list. The
two are scored on the same Validation rows, and the paired interval is for the difference between
their losses, not for either loss. The search keeps every Predictor unless the whole paired interval
for the reduction in loss is above 0. For example, a pruned list that lowers the loss by 0.03 with
an interval from -0.01 to 0.07 was not shown better, so the search keeps every Predictor. With an
interval from 0.01 to 0.05 it takes the pruned list. If the two cannot be compared, the search takes
the smallest loss and warns. The Report says which list each stand-in kept and why. A plain fit
still competes on the leaderboard with its own score, so a list the search didn't keep can rank
first there. The list the search kept serves only the stand-in's later stages. The best of several
lists looks better than it is on the Validation rows that chose it, so read the Confirmation score
as the check.

Then each Family takes one list for all its models, by the same rule. The search compares two fits:
the Family's best on every Predictor and its best on any other list. The two can be of different
models in the Family. These are fits it already has: its models' plain fits and, where one of its
models is a stand-in, that stand-in's fits on each list. A Family with no fit on another list keeps
every Predictor. With more than 50,000 Training rows, a stand-in's fits read a sample and the plain
fits read every row, which favours the full list. A model pinned to a list in `suite.pin` keeps it.
The leaderboard's column "family's list" shows each Family's list.

The neighbours Family's one model makes that comparison itself. k-nearest neighbours compares the
lists by its own Validation scores, with the same rule, `reduced` among them where its design has
more than 15 columns. The `reduced` list is every Predictor, read through a few principal components
in place of the columns (see "Principal component analysis (PCA)" and "kNN: k nearest neighbours").
The Report shows how many components, and shows this comparison in a table of its own.

Then seven models each choose their own preparation, which is how the model reads its number
columns: OLS, Logit, the median regression, elastic net, the linear SVM, the linear SVR and kNN.
There are two:

- `as_is`: each number column as it is. A model that scales its columns then scales each by its mean
  and spread, as it does with no search. Those are elastic net, the linear SVM, the linear SVR and
  kNN.
- `straightened`: each skewed number column, whose skew is beyond 1 or -1, goes through a power
  first, such as a log, which draws in its long tail. The models that scale do so after that.

The power is Box–Cox where every Training value is above zero and Yeo–Johnson elsewhere, at the
setting that fits every Training value best (see "Box–Cox" and "Yeo–Johnson"). A column no power can
be fitted to stays as it is, and the run log gives the reason. So does a column prepare transformed,
where you offer both. Elastic net's folds,
which choose its penalty, all share that one power, learned on the Training rows without the Target,
as they share its scaling. Only a column of the Clean dataset is straightened, never a 0/1 number or
a Predictor explore made.

The rule is the one for Predictor lists: `as_is` stays unless the whole paired interval for the
reduction in loss is above zero. Where the two can't be compared, it stays too. Both fits read every
Training row the model can use. The rule asks for an interval because taking the smaller loss did
harm: in 84 made-up Studies of ordinary straight lines, it made the search's predictions worse by
0.16 points on average, each point 1% of the baseline's own loss (95% interval 0.02 to 0.33).

A tree has no such choice. A single tree or boosted trees split a column at the same rows either
way: on 3 made-up Studies for each model, straightening changed none of their predictions. A forest
splits at almost the same rows: there it moved predictions by 0.01 to 0.08 of their spread, from
where a split falls between two values. The remaining models haven't been measured with it.

After successive halving, the search takes one candidate per model that still
has an eligible score. A refusal for missing chances rules out that candidate
even if it scored earlier. A model may have no candidate left. The search orders
the remaining candidates by the furthest round reached, then by the lowest
Validation loss within that round.
Validation rows can differ across rounds. For up to three models, the search tries
the runner-up for interactions, the option that came second at that stage. Each comparison
measures the reduction in loss on the same Validation rows as the current choice.
A reduction of 0.04 with an interval from 0.01 to 0.07 keeps the runner-up. An interval
from -0.01 to 0.09 includes zero, so the current choice stays.

## What it can't tell you

Trying many options can flatter the winner's score on Validation. Use the score
from the separate Confirmation part to judge how the chosen model may do on new
rows. The search checks each option after earlier choices have been made, so it
can miss a combination that would work well if tried together.
The budget (`suite.budget`) sets how much the search tries, not when it stops: "The search
budget" explains it. Elapsed time depends on the computer and the work each fit takes.

## Sources

- scikit-learn user guide, "Cross-validation: evaluating estimator performance",
  scikit-learn.org/stable/modules/cross_validation.html. See the introduction on
  choosing settings on Validation and reserving data for a final evaluation.
- scikit-learn user guide, "Ensembles", scikit-learn.org/stable/modules/ensemble.html.
  See "Histogram-Based Gradient Boosting" for the tree depth setting.
