# Probabilistic graphical models

Type: grilling
Status: resolved
Release: 0.3
Blocked by: 06

## Question

How do the graphical models settled in [The 0.2 themes](01-the-0.2-themes.md) (Q25) work? Settle,
for the Markov blanket: where it shows (explore per Target, effects beside the graph), how the
drawn graph's blanket and the one found from the data are compared and worded, the effect-size
thresholds, and how a child of the Target is flagged as possible leakage. For the Bayesian
network: its Model library row (Target types, cost, guide entry, Model card), how a number Node
is modelled (a regression on its parents, or binned counts), how it predicts the Target from its
blanket, and what "what if" questions it may answer inside "if the drawn graph is right". For the
Gaussian graphical model: which columns, the penalty's choice, how it is drawn and what its edges
may claim. And the "out" rows' refusals.

## Answer

Resolved 2026-12-05 by grilling (round 5, `.scratch/eda-helper-v0.2/round-5.md`, Q5 to Q8): the user answered "all as you said", so every recommendation is the decision.

### Q5 - The Markov blanket: where, how compared, how flagged

IAMB runs on the existing `partial_correlation` and threshold, over the cross-product table, on
Training, and each member is measured again on Validation.
- **explore:** per Target, a table of the Target's blanket found from the data, with each
  member's strength and interval.
- **effects:** the same table beside the drawn graph's blanket (parents, children and the
  children's other parents), with three lists: in both, only in the graph, only in the data.
  Worded "the data and the drawn graph agree on 5 of 7; the data finds a link the graph lacks
  between X and the Target (0.06, 0.05 to 0.07)".
- **A found child of the Target:** gets a leakage warning and a Proposal to leave it out (the
  drawn child is already refused, by 29).
- **Selection:** the blanket becomes a Predictor list beside "full" and "pruned" in 23's search.

### Q6 - The Bayesian network's Model library row

- **Target types:** all five. It runs when named, and in effects once a graph exists.
- **Its fit:** each Node's columns are fitted on the columns of its parent Nodes with what the
  Toolbox already has: OLS for a number, Logit for yes/no, Poisson for a count, and the
  multinomial or ordered Logit on the 200,000-row sample.
- **Prediction:** the Target is predicted by its own regression on its parents. Inference from
  children needs sampling or a junction tree, and is out for 0.3.
- **Cost:** the sum of its Nodes' stated costs.
- **Model card:** each Node's formula, so it can be rebuilt.
- **Guide entry:** "Bayesian network on the drawn graph".

### Q7 - "What if" questions

One kind only: "if Node X were set to x for every Unit, the Target's mean (or rate) would be y",
worded inside "If the drawn graph is right". It is answered by passing a 10,000-Unit sample down
the graph, Node by Node, each Unit drawing from its fitted regression, with a Unit-resampled
interval.
- A value of x outside the range Training saw gets a warning, and the answer is greyed.
- It is asked in the Run file as `effects.what_if: [{"node": "staffing", "value": 12}]`.
- Questions about a single Unit ("what would this order have done") are out.

### Q8 - The Gaussian graphical model, and the out rows

- **Columns:** explore's number columns (and describe's), on normal scores so skew doesn't matter.
- **The fit:** scikit-learn's `GraphicalLassoCV` on a 200,000-row Training sample, with the
  penalty chosen by its 5-fold cross-validation grouped by Unit.
- **The drawing:** the Causal graph's layout code, undirected edges only, each edge's width
  showing its partial correlation, edges under the 0.02 threshold hidden.
- **What an edge may claim:** "related once every other number column is adjusted for", never a
  direction or a cause.
- **The out rows** (energy-based models, HMMs, general Markov random fields): naming one in
  `suite.only` warns with its reason and is skipped, since the run can go on without it. The
  Report lists what was skipped, and the guide's Model library page shows the reasons.
