# 01: Where explore's search departs from AutoML's best practice

Type: research
Label: wayfinder:research
Status: claimed
Blocked by: -
Findings: branch `research/v06-01-automl-best-practice`, file `research/01-automl-best-practice.md` beside this map.

## Question

Explore's search was worked out from first principles. Set beside AutoML's published practice, where
does it have gaps, where does a rule of thumb decide what the data could, and what is worth changing?

- Read the search as built on current `dev`: the Target gate, the Predictor lists, rounds, halving,
  the budget, the choice of a list and of a model, the runner-up check and Confirmation.
- Compare with the primary sources of at least AutoGluon, auto-sklearn, H2O AutoML, FLAML and TPOT, and
  with the benchmark papers. Cover: one Validation part against repeated or nested cross-validation;
  ensembles and stacking; the winner's curse in the choice; warm starts and portfolios; feature
  generation inside or outside the search; early stopping; and small data.
- **How much proof should a better-scoring option need before it is used?** 0.5's 56 and 81 meet this
  for a Family's list. Say what each system does and what theory supports.
- List every fixed threshold in the search, and say which could be measured on the Study instead.
- For each gap: the evidence, the change proposed, what it costs in fits and memory under this map's
  limits, and how to test it on planted data. Rank them. Say where explore is already sound.
