# 15: The router, and what it must beat

Type: task
Status: open
Blocked by: 14, 31, 32

Design decisions · [D36](../decisions.md#d36---q1), [D38](../decisions.md#d38---q3), [D39](../decisions.md#d39---q4), [D40](../decisions.md#d40---q5), [D41](../decisions.md#d41---q6)

## What to build

**In the one search:** the last step. What the search grew and pruned is put together as one model set, and competes as one.

**Three sets are chosen, not one** ([D49](../decisions.md#d49---three-sets-readable-any-and-mixed)):

- **readable:** in every Segment, its best readable model;
- **any:** in every Segment, its best model that needn't be readable;
- **mixed:** in every Segment, the better of the two.

Each is ranked, frozen and checked on Confirmation as a set of its own, with the gaps between them and their intervals. A Segment's rule is in readable columns in all three. The one-model rival is
given in both kinds.

- **Readable** ([D51](../decisions.md#d51---round-2-how-far-upstream-which-models-are-readable-and-what-serves)): the linear, logistic and count regressions, quantile, Gamma, log and robust regression, elastic net, and one shallow tree. **Not readable:** gradient boosting, random forest, nearest neighbours, the support vector
  machines, LDA, QDA, naive Bayes, the Bayesian network, and anything built on principal components. One table in the Toolbox says which.
- **What serves:** the mixed set, unless its gain over the readable set is unsure, and then the readable set. A setting forces any of the three.
- **One set of Segments,** found once. Each set drops those it doesn't need, by the same pruning. 41 says if the kinds do clearly better with their own.
 The three use the same fits, so a third set costs no third search.

**Choose and freeze one complete model set.** Compare the local candidate with the serving ancestor on the same eligible Validation rows. The supported loser retains that ancestor, including below the first split. An unseen or missing split or inadequate support goes to the flagged all-row fallback. Rank the complete set against plain, best shared, conditional and partially pooled rivals with the same source information. Prefer simpler sets when improvement is uncertain under the rule measured in 32. Record the user override, paired uncertainty, stability, Training gap, support and total complexity. Freeze routing, objective, policy, fits and all-row comparator together.

[D12](../decisions.md#d12---a-router-names-the-model-and-that-model-is-loaded), [D14](../decisions.md#d14---what-a-routed-row-gets) and [D19](../decisions.md#d19---routing-can-be-turned-off-and-every-route-says-what-defines-it).

- **The router** is a saved map, readable without the Toolbox, from a row's values to a model's number. That model is loaded and used.
- A supported specialist replaces the serving ancestor only on a validated win. Otherwise keep that ancestor. At the first split the ancestor is the all-rows model.
- A row whose store was never seen, is missing, or had too few rows goes to the all-rows model and is flagged.
- **Rivals:** the all-rows model, and one shared model whose slopes vary by Segment, held back towards shared ones. The Routed model
  is ranked beside them as one model.
- Its size is that of every Segment's model together, so a Routed model can't look small.
- The chosen one is checked on Confirmation once, over all rows and for each Segment.

## Files

A new module for the router, `steps_explore_model_leaderboards.py`, `steps_explore_confirmation.py`, `model_weights.py`, `model_cards.py`,
`predictions.py`, `replay_recipe.py`, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Test a three-level path where a supported losing grandchild uses its parent, while an unsupported grandchild uses the root. Exercise equality, a winning specialist, an unchanged simpler set and a shared rival winning overall. Every scorable row has one serving fit inside its domain. Confirmation checks the frozen winner once with the declared comparisons. No later flag may change it.
- Tests: each scorable row gets exactly one model and a refused row has an explicit reason; each way to the all-rows model; a Segment whose own model is worse isn't routed to it.
- A script makes the whole Routed model again, and matches.

## Comments
