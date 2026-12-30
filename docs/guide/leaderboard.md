# The leaderboard and each family's best

Level: Green Belt
Kind: Method
Runs as: `segments.leaderboard_of`
Source checked: yes

## What it is

A ranking of the models Explore could score for a Target, best first.
Each ranked model is listed at its slot with its Validation score, the interval around
that score, and its family, the kind of model it is (boosted trees, forests, linear models,
neighbours and so on). Beside the ranking sits each family's best model, wherever it ranks, so
a whole family that does well is never hidden by one winner from another family.
If a plain fit gives missing chances on Validation, the Report explains the refusal
above the ranked table. The Data packet lists that fit below the ranked fits with
the reason and no slot or score.

## When the Toolbox runs or proposes it

explore always ranks one, in its models step, for each Target: for a number Target, or a yes/no
one, a single leaderboard; for a Target of several classes, one for each class against the rest.
The Report shows the top 10 slots, or as many as the Run file's `suite.leaderboard` names (from
5 to 50 with no warning; outside that, the Run file warns); the Data packet table holds every
model. A model a Decision adds joins the ranking if it scores when the models step runs again.
Each row gives the model's number in the run beside its full name. The number is only the order the
fits began in, so a higher one isn't better. The Data packet's
`model-register.csv` lists every model the run tried by its number, those with no rank among them.

With the Run file's `suite.search` at "default", the board ranks two kinds of model together.
Each model's **plain fit** is that model fitted on the Run file's choices and the Proposals you
accepted, as with the search "off"; its `fit` column says "plain fit". The guided search's
**candidates**, marked "search", are the same models with choices the search made on the
Validation part; each candidate is a Variant of its model's plain fit. Each candidate's row
gives its choice at each stage of the search, one column each: the rote column, the columns
the plain fit made from its Predictors, such as a category's counts (on or off);
`interactions` (0, or the top 10 or the top 25 the interaction screen kept and you didn't
reject); `Predictor list`, the list it reads (`full` for every one offered, `pruned` for the
pruned list, or another list's name, see "Guided search"); and, for a Target with a class
under 20% of the rows, `class balance` (none, or the oversampling `suite.add` names; "smote"
runs as SMOTE-NC when the list holds a category). Its `missing values` are filled as the plain
fit's are. The search then tries each model's settings by successive halving within the Run
file's `suite.budget`. The board doesn't show those settings, so a candidate whose stage
columns match its plain fit's can still score differently. A candidate's name ends in
"(searched N)" where its Predictor list is new: N numbers that list, which other models may
share, as "(full)" or "(pruned)" names a list. A model pinned with `suite.pin` skips the
stages and is fitted at its pinned choices. A pinned choice the search can't fit, such as a
reduction, an encoding or a class balance the stage doesn't offer, keeps the plain fit's
choice there, with a warning.

The column "family's list" names the one Predictor list the search gave each Family, and a
sentence below the board names the fits that decided it. Every candidate of the Family reads
that list unless the Run file pins it to another. A plain fit keeps its own list. The column is
blank for a Family the search chose no list for.

Four columns read each model beside its size. `Predictors` counts the Predictors the fit reads: an
interaction counts as the ones it is made from, a missing indicator as the Predictor it marks, and a
Predictor the fit gave no weight still counts. `size group` puts that count in one of five groups:
1-2, 3-4, 5-8, 9-16 or 17+. `best model with fewer Predictors` names the best ranked model of any
kind that reads strictly fewer Predictors, or says none used fewer, and the column after it gives
that model's score. The baseline reads none, so it has no group and is never that model. Below the
board, one table gives the best model of each size group, with its Validation loss minus the best
model's and the paired interval. The tie mark below compares two models' separate intervals. A
paired interval is for the difference itself, on the same resamples, so the two can disagree, and
the paired one answers whether the models differ more directly. Another table gives each searched
model's smallest list that scores about as well as its best (see "The one-standard-error rule: a
model's smallest list"). None of these changes the ranking or the pick.

The order is the one the best model is chosen by. For a number Target, the smallest median
miss comes first, and a tie goes to the smaller 90th-percentile miss. For a yes/no Target, the
largest AUC comes first, then the calibration nearest 0 (the share of yes less the mean
chance). A tie on both goes to the model named
first.

## What it assumes, and how the Toolbox checks

That the Validation part's rows are like the rows the model will meet. Ranked models are scored
on the same Validation rows, each interval resampling whole Units, so the scores can be set
side by side.

Two marks say what the ranking can't:

- **Tied with the winner.** A model whose interval overlaps the winner's is marked so. When the top
  6 are tied, the Report says "In the top 6, each model's interval overlaps the winner's; the
  Validation part can't rank them". That means only that the intervals overlap: a tied model's score
  can still lie outside the winner's interval, and overlap doesn't show the models are equally good.
- **A lone winner.** When the winner is the only one of its family in the top slots and another
  family holds most of them, the Report says so plainly, for example "the boosted trees family
  holds slots 2 to 9; the winner, a kNN, is the only one of its family in the top 10, and may
  be tuned to these rows". One model that beats a whole family by a little is more likely to
  have fit these rows by chance than the family is.

The Confirmation part, rows no choice has seen, then checks the winner and the best of each
other family in the top slots, once, all on the same resamples, each marked "Checked on
Confirmation". The winner stays the one chosen on the Validation part: the Confirmation part
shows how each holds up, never picks again.

The best plain fit is checked on the Confirmation part too, wherever it ranks. The winner and the
plain fit are scored there on the same resamples, so their difference has a paired interval. When a
search candidate wins and that interval includes 0, the Report says "the search's gain wasn't
confirmed: no difference was shown between the two on the Confirmation part". These rows then don't
show which is better: the search could still have made a gain or a loss, as large as either end of
the interval. With an interval from −0.3 to 0.8 minutes, that is a loss of up to 0.3 minutes or a
gain of up to 0.8. The plain fit is the simpler one to explain. The coefficients the Report shows
always come from the plain fit. For a Target of several classes the Report gives no gain.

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
