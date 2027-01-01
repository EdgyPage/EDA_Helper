# 15: The router, and what it must beat

Type: task
Status: open
Blocked by: 14, 31, 32, 51, 53, 58, 61

Design decisions · [D36](../decisions.md#d36---q1), [D38](../decisions.md#d38---q3), [D39](../decisions.md#d39---q4), [D40](../decisions.md#d40---q5), [D41](../decisions.md#d41---q6)

## What to build

**In the one search:** the last step. What the search grew and pruned is put together as one model set, and competes as one.

**There are three sets, one from each search** ([D52](../decisions.md#d52---three-searches-by-which-models-each-may-use)):

- **readable:** only readable models were searched;
- **black-box:** only models that aren't readable;
- **both:** either kind, so each Segment takes the better.

Each search finds its own Segments, and what makes a Segment is said in readable columns in all three. Each set is ranked, frozen and checked on Confirmation as one of its own.
The three are compared on the same rows, with the gaps between them and their intervals.

**Each search gives a ranked top five** ([D59](../decisions.md#d59---a-ranked-top-five-from-each-search)): the five best readable answers, the five best black-box ones, and the five best of both.

- **An entry is a complete answer:** one model for all rows, or a set with its Segments and the model of each. The two kinds are ranked in one list, by the same score on the same Validation rows.
- **The five are different answers.** Two that differ in their settings alone, or that predict nearly the same for every row, are one entry, by its best, and the entry says how many it stands for. How near is near is measured here and written down.
- The first is the search's winner by 32's rule. Where a simpler answer wins though another scored better, the list says so in place of looking out of order.
- Each has its number, full name, Segments, size, scores with their intervals, its gap to the first and the signal it recovered (45).
- **Each family's best stays beside the lists, wherever it ranks,** as today, so that no family hides behind the winner (`family_best`). A family is readable or black-box, so it stands beside its own search's list. A set is no family: its models are named with theirs.
- **And each family's top five** (D59): the family's best is shown, and opens to its five best different models, by the same rule for near copies. They are fits the search has made and scored, so nothing is fitted for this. Each has its number, scores, size and signal recovered, and a script when asked for (18). Only a family's best is
  checked on Confirmation with the lists. The others say that they weren't, and why.
- `suite.leaderboard` says how many. It is 10 today, and 5 becomes the default. A search with fewer different answers shows those it has.
- **All five of each are checked on Confirmation once,** and each is shown beside its Validation score. The winner was fixed before, and no result there changes the order or the pick. The intervals allow for how many are checked.

- **Readable** ([D51](../decisions.md#d51---round-2-how-far-upstream-which-models-are-readable-and-what-serves)): the linear, logistic and count regressions, quantile, Gamma, log and robust regression, elastic net, and one shallow tree. **Black-box:** gradient boosting, random forest, nearest neighbours, the support vector
  machines, LDA, QDA, naive Bayes, the Bayesian network, and anything built on principal components. One table in the Toolbox says which.
- **What serves:** the set from both kinds, unless its gain over the readable set is unsure, and then the readable set. A setting forces any of the three.
- Each set's one-model rival is of its own kind.

**Choose and freeze one complete model set.** Compare the local candidate with the serving ancestor on the same eligible Validation rows. The supported loser retains that ancestor, including below the first split. An unseen or missing split or inadequate support goes to the flagged all-row fallback. Rank the complete set against plain, best shared, conditional and partially pooled rivals with the same source information. Prefer simpler sets when improvement is uncertain under the rule measured in 32: held-back slopes replace the one model, and the set replaces both only on a gain in log likelihood: over 1 standard error for the slopes, with at least 40 yeses, over 0.5 for the set, and over 1.645 for a black-box answer in place of a readable one ([D58](../decisions.md#d58---recursion-pays-a-little-and-the-search-fails-on-wide-real-data), after [D55](../decisions.md#d55---when-one-model-replaces-another)). Today's ranking (AUC, median error) is reported and doesn't choose. Record the user override, paired uncertainty, stability, Training gap, support and total complexity. Freeze routing, objective, policy, fits and all-row comparator together.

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
- Tests for the lists: three of five each; a family of one model, and one of twenty; near copies made one; fewer than five; a single model above a set and below one; a winner that isn't the best score; a better Confirmation score that changes nothing.

## Comments

- 2026-12-30, by [D60](../decisions.md#d60---at-least-as-good-as-codexs-on-the-same-data): before this is done, run the Toolbox's search on a part of Codex's tables beside its loop. A group where ours is behind is a finding here, and not left for 19.
- 2026-12-30, by [D62](../decisions.md#d62---how-a-branch-finds-its-own-columns): at the end the one model must beat the average by over 1 standard error on the rows Training left out, or the average stands in its place. The plain reference is a ridge on every column. Whatever is served must beat the average on Validation, or nothing is said to be found. The other bars stay as above.
- 2026-12-30, from 30: a Target of several classes has a pick for each class, and its one set takes only the first leaderboard's. Add the other sets as more `set_frozen` rows.
- 2026-12-31, by [D76](../decisions.md#d76---the-search-is-built-from-53s) and [D77](../decisions.md#d77---what-judges-a-small-table): the proof is 1.28 (53). The rival without the column leaned on most is kept beside the answer and named in the Report, and doesn't replace it yet. What judges is 59's. No rule serves the better of two searches.
- 2026-12-31, by the user's decision in [D78](../decisions.md#d78---power-is-asked-once-at-the-final-check), the power rule is at the final check only: it is asked once, where the served model is chosen: against the average, on by default, with one switch. Where it stops a model, the Report says the rows are too few and about how many it would take. The level is 80%.
- 2027-01-01: 58 is done. Its [Answer](58-power-as-a-stop-condition.md#answer) holds the steps for this ticket, the option's proposed name (`suite.enough_rows`), the Report's sentence and the tests.
- 2027-01-01, from the research session, by the user's word there ("Make it a ticket, add it to the map near the front"): **[61](61-enough-rows-and-the-split-as-settings.md) builds the power question ahead of this ticket:** its two settings, the formula's one function, the Run log's row and the Report's sentence. What is left here is to keep the question where the served model is chosen: at each call where the average is what stands, and for what is served at the very end (step 1 of 58's Answer). Nothing else of it is built here.
