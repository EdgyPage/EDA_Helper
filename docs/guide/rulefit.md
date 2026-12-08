# RuleFit

Level: Beyond
Kind: Method
Runs as: `interactions.screen_of`
Source checked: yes

## What it is

RuleFit takes conditions learned by trees and turns them into columns. A rule like
"more than six items and the north site" is one on rows that meet both conditions and
zero on other rows. A model fits all of these columns together and shrinks their
coefficients. The smallest contributions can shrink all the way to zero.

## When the Toolbox runs or proposes it

The interaction screen reads rules from the gradient boosting trees already fitted for
Explore. A path follows one or two successive branch conditions, so a rule can use a
single Predictor. The screen fits rule coefficients on the same Training sample as FAST.
Up to ten rules with nonzero coefficients join the interaction candidates.

## What it assumes, and how the Toolbox checks

- **A rule needs rows on both sides.** Rules that match every sampled row or no sampled
  rows are left out of the rule fit.
- **The fitted branches define who matches.** Each rule uses the tree's cuts, its category
  groups, and the branch it gives missing values.
- **Several rules can match the same rows.** The model fits them together, so one rule
  can lose weight when another picks out much the same group.

## Its effect size, and how to read it

The Toolbox ranks a rule by the size of its coefficient times the standard deviation of
its zero-or-one column. This gives more weight to rules that cover a useful share of rows
when their coefficients are similar. The rank is based on Training. A rule can still add
little on Validation.

## What it can't tell you

A rule describes a group of rows. It gives no causal explanation for why those rows have
different outcomes. The screen may miss groups that need more than two conditions or that
the fitted trees did not split on.

## Going further

The fit minimizes squared misses plus a penalty on the sum of the absolute coefficients.
The penalty is one hundredth of the smallest penalty that would make every rule coefficient
zero. The fit updates the coefficients one at a time. It stops when the largest update
is at most one thousandth of the largest absolute coefficient or after 100 passes. It
warns when it reaches that limit.

The fit stores some rule indicators to reuse on each pass. When that storage is full,
it works out the remaining indicators again as it reaches them. Every pass still uses
all the rules in the same order.

## Sources

- Friedman, J. H., and Popescu, B. E. (2008). Predictive learning via rule ensembles.
  Annals of Applied Statistics, 2(3), 916–954. DOI 10.1214/07-AOAS148. Sections 2 and 6
  describe turning tree paths into rules, penalizing the coefficients, and scoring their
  importance.
