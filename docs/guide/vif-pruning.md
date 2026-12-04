# Pruning Predictors by VIF

Level: Black Belt
Kind: Method
Runs as: `collinearity.pruning_proposals`
Source checked: yes

## What it is

A Proposal to drop Predictors that overlap so much that a model can hardly tell their effects
apart. The Predictor with the highest VIF of 10 or more is dropped, the VIFs are measured again
without it, and so on until every VIF is under 10; each dropped Predictor is then shown in the
Proposal of its group of overlapping Predictors, one Proposal per group. It answers "which of
these near-copies should the models keep?"

## When the Toolbox runs or proposes it

explore's collinearity step proposes it whenever a Predictor's VIF is 10 or more; the models
then fit both the full and the pruned set, scored side by side. Nothing is dropped until a
Decision accepts it, and the Predictor's Lineage (the record of every step that made or changed
it, which the Report cites) records the Decision either way.

## What it assumes, and how the Toolbox checks

It reads the Predictors alone, never a Target. Choosing by the Target ("keep the one that
predicts better", stepwise selection by p-values) makes noise look like findings unless the
later tests run on rows the choice never saw; a choice made without the Target avoids that. The
Toolbox never does stepwise selection. Your own Decision is yours: if you choose which member to
keep by looking at its association with the Target, the later tests on it lose that protection.

A group holds Predictors flagged over 5 that overlap with each other: two are in one group when,
on their own together, they would have VIFs over 5 (a correlation above about 0.89), or when
dropping one cuts the other's VIF to a fifth or less, as when one Predictor is the sum of others.
Your Decision may keep another member of a group: name it, and the next highest VIF is dropped
in its place. When your Decision keeps every member left over 10, the Proposal still shows their
VIFs and drops nothing. Overlapping Predictors are never pooled into one (a principal
component), since a pooled column means nothing in business terms.

## Its effect size, and how to read it

The Proposal gives each member's VIF before and after:

"price_usd, price_eur and list_price overlap with each other. Their VIFs, the number of times
that overlap multiplies the variance of each one's estimated effect, are price_usd 35.73,
price_eur 32.95, list_price 9.09. Proposed: drop price_usd, the highest VIF. That leaves
price_eur 8.15, list_price 8.14."

Both thresholds come from a common rule of thumb: 10 or more is taken as serious, over 5 is
flagged. The two left at 8 are still flagged: their intervals are wider than alone, but within
the rule, and the Proposal leaves them in. When two VIFs tie, the Predictor listed first in the
Run file goes.

## What it can't tell you

Which member matters to the business: the highest VIF is a rule, not a judgment, so keep the
member you can act on or measure best. Dropping a Predictor doesn't make the others' effects its
own: a kept near-copy carries the shared part, and a claim about it is about the pair.

## Going further

Overlap doesn't bias a model's estimates; it widens their intervals, and what a group adds
together is usually well estimated even when each member's isn't. So pruning is offered, not
forced, and the full model stays beside the pruned one.

## Sources

- Wikipedia, "Variance inflation factor", en.wikipedia.org/wiki/Variance_inflation_factor. The
  measure and the thresholds of 10 and 5.
- Wikipedia, "Ordinary least squares", en.wikipedia.org/wiki/Ordinary_least_squares. That least
  squares is unbiased with any overlap short of an exact one, and that overlap widens the
  standard errors.
- Wikipedia, "Freedman's paradox", en.wikipedia.org/wiki/Freedman%27s_paradox. That in choosing
  a model, Predictors with no relationship to the outcome can pass t-tests and the F-test, which
  is why the choice here never reads a Target.
- Wikipedia, "Stepwise regression", en.wikipedia.org/wiki/Stepwise_regression, "Criticism".
  That tests run on the same data the choice was made on are biased, and that the usual remedy
  is checking on independent data: why the Toolbox doesn't select that way.
- Wikipedia, "Multicollinearity", en.wikipedia.org/wiki/Multicollinearity, "Misuse". A view
  against pruning by VIF, which a reader should weigh: that dropping Predictors for a high VIF
  lacks a logical basis, and that it makes the later standard errors and p-values post hoc.
