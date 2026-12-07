# The leaderboard and each family's best

Level: Green Belt
Kind: Method
Runs as: `segments.leaderboard_of`
Source checked: yes

## What it is

A ranking of every model explore compared for a Target, best first, so no model vanishes behind
the one chosen. Each model is listed at its slot with its Validation score, the interval around
that score, and its family, the kind of model it is (boosted trees, forests, linear models,
neighbours and so on). Beside the ranking sits each family's best model, wherever it ranks, so
a whole family that does well is never hidden by one winner from another family.

## When the Toolbox runs or proposes it

explore always ranks one, in its models step, for each Target: for a number Target, or a yes/no
one, a single leaderboard; for a Target of several classes, one for each class against the rest.
The Report shows the top 10 slots, or as many as the Run file's `suite.leaderboard` names (from
5 to 50 with no warning; outside that, the Run file warns); the Data packet table holds every
model. A model a Decision adds joins the
ranking when the models step runs again.

The order is the one the best model is chosen by. For a number Target, the smallest median
miss comes first, and a tie goes to the smaller 90th-percentile miss. For a yes/no Target, the
largest AUC comes first, then the calibration nearest 0 (the share of yes less the mean
chance). A tie on both goes to the model named
first.

## What it assumes, and how the Toolbox checks

That the Validation part's rows are like the rows the model will meet. Every model is scored
on the same Validation rows, each interval resampling whole Units, so the scores can be set
side by side.

Two marks say what the ranking can't:

- **Tied with the winner.** A model whose interval overlaps the winner's is marked so. When the
  top 6 are tied, the Report says "the top 6 are within each other's intervals; the Validation
  part can't rank them": any of them could come first on other rows.
- **A lone winner.** When the winner is the only one of its family in the top slots and another
  family holds most of them, the Report says so plainly, for example "the boosted trees family
  holds slots 2 to 9; the winner, a kNN, is the only one of its family in the top 10, and may
  be tuned to these rows". One model that beats a whole family by a little is more likely to
  have fit these rows by chance than the family is.

The Confirmation part, rows no choice has seen, then checks the winner and the best of each
other family in the top slots, once, all on the same resamples, each marked "Checked on
Confirmation". The winner stays the one chosen on the Validation part: the Confirmation part
shows how each holds up, never picks again.

## Its effect size, and how to read it

Each slot's score in the Target's own units: "the winner's median miss is 10 minutes (95%
interval 9 to 11, n = 4,100 Validation rows); the boosted trees' best misses by 10.2 minutes (9.4
to 11.0)". Read the intervals before the slots: two models whose intervals overlap are not
shown apart by these rows, whatever their slots say.

## What it can't tell you

Which model is truly best: the ranking was made on the Validation part, which also chose the
winner, so the winner's own score there flatters it. Read the Confirmation part's scores for a
fair one. Nor does a family's best say the family's other models are as good: each slot is one
model.

## Sources

- Hastie, Tibshirani and Friedman, "The Elements of Statistical Learning", 2nd edition, sections
  7.2 and 7.4: a model's error on the rows used to choose it is optimistic, so rows kept apart from
  the choosing score the chosen model.
- Cawley and Talbot (2010), "On over-fitting in model selection and subsequent selection bias in
  performance evaluation", Journal of Machine Learning Research 11: choosing among many tuned
  models on one validation set can pick one that fits that set by chance.
