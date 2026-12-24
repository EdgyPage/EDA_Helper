# The search budget

Level: Green Belt
Kind: Method
Runs as: `search.allowance_of`
Source checked: no

## What it is

The search budget says how much work the guided search plans to do, in minutes: set
`suite.budget` in the Run file to a number of minutes, such as `"90 minutes"`, and the Run
plan shows it with its hours beside it, "90 minutes (1.5 hours)". With no budget given, the
search plans for 20 minutes. The budget guides how much the search tries. It never stops or
skips work: a search that takes longer still runs every stage to the end, then warns.

## When the Toolbox runs or proposes it

The explore Workflow reads the budget whenever `suite.search` is `"default"`. Before anything
runs, the Run plan shows the Search plan: one row for each stage of the search, with its
options and its fits, then one for successive halving over the models. Each row has its
relative cost, its share of the search's work, never a clock time. The stages make
the same fits whatever the budget, at most the number shown, since lists that come out the same are
fitted once. Successive halving tries as many settings of the models as the budget leaves, and at
least each model's default. A later round that reads the same rows as an earlier one needs no
new fit, so the budget counts none for it. With up to 25,000 Training rows that is every round
after the first, except that the last still counts where there are more than 50,000 Validation
rows.

The search reads the minutes as a number of fits: 60 for the default 20 minutes, and more in
proportion, so 120 for 40 minutes. It reads them the same way in every run, so the same rows and
settings try the same candidates on a fast computer and a slow one.

The Search plan, shown before the run, reads the budget the same way on a first run. After a run of
this Workflow has finished in the Study, the plan uses its measured speed instead: seconds per
operation, the seconds a step took divided by the operations its stated cost counts (the stated cost
is the Toolbox's own formula for a step's work). The Search plan says which way it read the budget.
The search itself still counts fits, so it can make more fits or fewer than such a plan says.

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
  Research, 18(185), 1-52. Spending a fixed budget of work over candidate settings, more of it
  on the promising ones.
- scikit-learn user guide, "Tuning the hyper-parameters of an estimator",
  scikit-learn.org/stable/modules/grid_search.html. See "Searching for optimal parameters with
  successive halving" for a budget of resources split over rounds.
