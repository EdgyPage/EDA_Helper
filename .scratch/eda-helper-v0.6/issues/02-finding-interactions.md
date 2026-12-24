# 02: Finding interactions no main effect points to

Type: research
Label: wayfinder:research
Status: resolved
Blocked by: -
Findings: [02-finding-interactions](../research/02-finding-interactions.md), from `research/v06-02-finding-interactions` at `7464918`.

## Question

Which methods find an interaction between two Predictors, in one table, when neither shows an effect
alone, with false finds bounded, at this map's sizes and libraries?

- Weigh at least: interaction information with a shuffle test (0.5's own), FAST and GA2M, Friedman's H,
  paths in boosted trees, RuleFit, hierarchical lasso, and screening built for pairs in genetics.
- Say what weak and strong heredity assume, what evidence there is that real interactions obey them,
  and what dropping the rule costs in false finds as the number of pairs grows.
- Cover number, category and yes/no columns, Targets of several classes, and higher orders than two.
- Propose where the pairs found enter the search, so that they are scored on Validation like any other
  option, with the multiple testing counted. Give the cost at 50, 200 and 500 Predictors.

## Answer

Keep FAST, the pair ranking explore has, and stop asking for a main effect. FAST already scores every
pair, so dropping the rule costs no time, and the top 10 stays 10.

- The rule would have hidden 25 of 30 planted number pairs that FAST ranked in its top 10. With every
  pair allowed, the Validation test made 0 false keeps in 100 tables.
- Have FAST read an additive fit of only the Predictors with a main effect: 20 of 20 found at 200
  Predictors, against 12 of 20 as built. Tried after seeing the first results, so 06 confirms it.
- Add a scan of every pair against shuffled residuals as a second source. It ranked category pairs in
  the top 10 in 30 of 30 tables, against FAST's 10. Its false finds reach 0.18 where a Predictor also
  changes the spread of the misses, so its p is a screen's.
- **Don't propose pairs with 0.5's interaction information test.** Where two Predictors each have a
  plain, separate effect it reported an interaction in 200 of 200 tables. 0.5 uses it only for a
  Predictor with no effect of its own, where it mostly holds.
- **Validation is now the narrow place.** Given the right pair, today's test kept it in 4 of 30 tables
  at 1% of the variance and 23 of 30 at 3%. That is [10](10-how-much-proof.md)'s.

**A fault in today's rule**, rerun by the maintainer at `8b59d26`: it reads any interval that leaves out
0 as a main effect, the variance ratio's among them, whose "no difference" is 1. So pure noise passed
100 of 100 times for a number Predictor with a yes/no Target, and the other way round. Dropping the rule
removes it. Mending it alone would hide more pairs.
