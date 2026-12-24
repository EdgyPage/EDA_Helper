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

To turn minutes into work, the Toolbox uses seconds per operation: the seconds a step took
divided by the operations its stated cost counts (the stated cost is the Toolbox's own
formula for a step's work). The
Search plan reads it from this Workflow's latest finished run in the Study. On a first run,
with no finished run to read, the plan reads the default budget as 60 fits instead, and a
larger budget as more fits in proportion: 40 minutes as 120 fits. The Search plan says which
way it read the budget. The 60 fits are a fallback, not a measure, so a later run's plan,
read at the measured speed, can make more fits or fewer than a first run's for the same
budget. The budget is then split over the search's stages by each stage's
share of the stated operations.

## What it assumes, and how the Toolbox checks

It assumes the work runs at about the same seconds per operation as the run it was measured
on. A busier computer, or fits whose work the stated cost counts less well, take longer. The
search counts the seconds its fits actually take. Where they pass the budget, the run's
messages and the Report's Run summary give a warning, and the search goes on to the end. A
search that stopped and carried on later counts the time its saved fits took in the first
sitting too.

## Its effect size, and how to read it

The Run summary shows what the search cost beside what it bought. It gives the fits made and
the minutes they took against the budget. It then gives the Validation loss of the plain fit,
which takes every default, and of the best candidate. For example, "The search made 48 fits
in 4.0 minutes, against a budget of 10 minutes. It bought a Validation loss of 0.31 for the
best candidate, against 0.42 for the plain fit." A smaller loss means better predictions by
the measure used for the Target (the Statistics guide's "Successive halving" entry gives an
example). One line for each stage and each round of successive halving, "rung 1", "rung 2"
and on, shows where the time went.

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
