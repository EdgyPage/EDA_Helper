# The search budget

Level: Green Belt
Kind: Method
Runs as: `search.allowance_of`
Source checked: yes

## What it is

The search budget says how much work the guided search plans to do, in minutes: set
`suite.budget` in the Run file to a number of minutes, such as `"90 minutes"`, and the Run
plan shows it with its hours beside it, "90 minutes (1.5 hours)". With no budget given, the
search plans for 20 minutes. The budget guides how much the search tries. It never stops or
skips work: a search that takes longer still runs every stage to the end, then warns.

## When the Toolbox runs or proposes it

The explore Workflow reads the budget whenever `suite.search` is `"default"`. Before anything runs,
the Run plan shows the Search plan: one row for each stage of the search, with its options and its
fits, then one for successive halving over the models. Each row has its relative cost, its share of
the search's work, never a clock time. Above the table, it says how many fits the budget reads as.
The stages make the same fits whatever the budget, at most the number shown, since lists that come
out the same are fitted once. Successive halving tries as many settings of the models as the budget
leaves, and at least each model's default. A setting that makes a fit cost more than the model's
default counts as more than one fit, so a budget of 60 fits can plan fewer; a cheaper one counts as
less. K-nearest neighbours compares the Predictor lists itself, and those few fits are not taken off
the budget. A later round that reads the same rows as an earlier one needs no new fit, so the budget
counts none for it. With up to 25,000 Training rows that is every round after the first, except that
the last still counts where there are more than 50,000 Validation rows.

The search reads the minutes as a number of fits: 60 for the default 20 minutes, and more in
proportion, so 120 for 40 minutes. It reads them the same way in every run, so the same rows and
settings try the same candidates on a fast computer and a slow one. Each Target's search has the
whole budget, so two Targets can take twice as long as one.

The Search plan, shown before the run, counts the fits it expects in the same way, whatever has run
before. The search can make more or fewer: where two Predictor lists come out the same or one is
empty, where class balancing adds rows, where k-nearest neighbours fails its own check, or where a
model can't be fitted.

After a run of this Workflow has finished in the Study, the plan also says how long its work should
take, to the nearest minute, or to the nearest hour from an hour up. It is a rough figure, read from
that one run's measured speed: seconds per operation, the seconds a step took divided by the
operations its stated cost counts (the stated cost is the Toolbox's own formula for a step's work).
The plan sets it beside the minutes you asked for over all the Targets searched: with 20 minutes and
3 Targets, that is 60 minutes. Where one time is more than twice the other, the plan says so and
names the setting to change.

Where the Run file names a Grouping column, a second table says what it would cost to search each of
its categories separately, in addition to the search on all rows: how many searches that makes, how
many times the work of the one search on all rows they take together, and, once a run has finished,
how long they should take. explore makes these searches only for
the column that `suite.routing` names. For any other, this is only a cost to know. Each
stage of a search reads at most 50,000 Training rows. On a large dataset, one category's search can
therefore take as long as the search on all rows, and 12 categories can add up to 12 times that
search, on top of it. Each search would have the whole budget.

If the plan expects far more time, the setting depends on where the work is. Where the stages before
halving hold more than half of it, a smaller budget wouldn't shorten them: set `suite.search` to
`"off"`, or pin every model in `suite.pin`. (The plan doesn't read `suite.pin`, so it goes on
counting a pinned model as searched.) Where halving holds more, give a smaller `suite.budget`. The
search then tries fewer settings, which doesn't promise the time. If halving already tries only each
model's default, a smaller budget changes nothing, so name fewer models in `suite.only`.

If the plan expects far less, give a larger `suite.budget`. If none of the models has a setting to
vary, such as ordinary least squares, a larger budget changes nothing either, so add a model that
has settings, such as `gradient_boosting`, to `suite.add`.

## What it assumes, and how the Toolbox checks

It assumes that 60 fits take about 20 minutes. More rows, slower models or a busier computer take
longer. The search counts the seconds its fits actually take. Where they pass the budget, the run's
messages and the Report's Model selection give a warning, and the search goes on to the end. A
search that stopped and carried on later counts the time its saved fits took in the first
sitting too.

## Its effect size, and how to read it

Set what the search cost beside what it bought. The Run summary gives the time: a line for each
stage of the search, and one for successive halving as a whole. Model selection gives the rest: the
stages and the halving rounds, and how the best Validation score fell as more scores were asked for.
There, compare the search's winner with the plain fit, which takes every default. For example, a
Validation loss of 0.31 for the winner against 0.42 for the plain fit is what the time bought. A
smaller loss means better predictions by the measure used for the Target (the Statistics guide's
"Successive halving" entry gives an example).

## What it can't tell you

The budget is a plan, not a promise of when the run ends: the time depends on the computer and
on the work each fit takes. A larger budget lets the search try more, which can flatter the
winner's score on Validation further. Judge the chosen model by its score on the separate
Confirmation part.

## Sources

- Li, L., Jamieson, K., DeSalvo, G., Rostamizadeh, A., & Talwalkar, A. (2018). Hyperband: a
  novel bandit-based approach to hyperparameter optimization. Journal of Machine Learning
  Research, 18(185), 1-52, jmlr.org/papers/v18/16-558.html. A fixed budget of work spread over
  candidate settings, more of it on the promising ones.
- scikit-learn user guide, "Tuning the hyper-parameters of an estimator",
  scikit-learn.org/stable/modules/grid_search.html, the section on successive halving: many
  candidates start on few rows, and each round keeps the best of them and gives those more rows.
  The 60 fits, the 20 minutes and a budget that never stops the search are Toolbox choices.
