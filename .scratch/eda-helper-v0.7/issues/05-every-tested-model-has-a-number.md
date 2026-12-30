# 05: Every tested model has a number

Type: task
Status: open
Blocked by: 40, 52

Design decisions · [D36](../decisions.md#d36---q1), [D37](../decisions.md#d37---q2)

## What to build

**In the one search:** every fit at every branch of [the one search](../map.md#the-one-search) takes its number from one counter, in the order the fits begin.

**Fit identity, parentage and resume.** Issue Run, Set, Branch and Decision IDs separately from the run-local fit number, action ordinal and legacy Model card identifier. Keep D25 numbering at fit start through halving, sampling, helpers, failed fits and final fits. Cache hits reference the original. A proposal can end without a fit. Reuse a fit in multiple sets. Derive the register from the Run log. Store fitting membership or a deterministic sample recipe, seed, settings, domain and fingerprint. Preserve prior names, scripts and weights.

[D25](../decisions.md#d25---every-tested-model-has-a-number-and-a-register-holds-its-full-name). First of the new behaviour, since every later ticket names models. 40 leaves one place where a fit begins, and the number is given there.

- Every fit the search tries gets a number when it begins: the plain fits, each stage's comparisons, each round of the halving
  and the final fits. A run that stops and goes on gives the numbers one sitting would have.
- **The register** is a table in the packet, made from the Run log: the number, the full name in plain words, the Target, model,
  settings, Predictors, Segment rule (all rows until 13), the rows it was fitted on, its scores, whether it was kept, and a hash
  of what was fitted.
- The Report, the leaderboards, Model cards, scripts and weights' files use the number, with the full name beside it wherever a
  person reads. `Model identifier` in `CONTEXT.md` changes with it.
- A run saved before keeps its names, and its weights and scripts still open.

Today `model_cards.model_id_of` names a fit by its Target and row, such as `order_value-ols-full`, and the Run log's
`model_fitted` rows come from Model cards, so most of the search's fits have no name of their own (read at `6647edf2`).

## Files

`model_cards.py`, `run_log/`, `steps_explore_run_log.py`, `steps_explore_run_log_search.py`, the search's modules, `model_weights.py`,
`replay_recipe.py`, `replay_script.py`, the Report's explore pages, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Compare interrupted and continuous runs. Match identical fitting contexts across runs while distinguishing changed samples, settings or domains. Test failures, pre-fit refusals, cache hits and two sets sharing a fit. Measure bytes per attempt and register growth.
- Tests: every fit made has one number and one register row; a resumed run numbers alike; the same model in two runs has the same
  hash and a changed setting has another; an older run opens.
- The register's size and the time it adds on the example Study are here.

## Comments

- 2026-12-30, maintainer, before the tests phase, **what 40 and 52 left ready.**
  - Every fit of the models step begins in `suite_models.fit_with_warnings`, the search's by `model_cards.fitted_on_list`: number it there or right above it, and nowhere else. Fits outside the search (time-to-event, quantile ends, learning curves, Confirmation's refits) aren't tried by it. Give each a number or say why it has none.
  - `moves.Record` holds what the search offered, fitted, read back and chose, in order. A "read" entry is a cache hit, and names the first fit's number.
  - A fit is counted when it begins, so one that fails has a number too, with its reason and no score.
  - 40 found that two branches of one Target save a model's fit in the same file, the later replacing the earlier. File names by number mend it.
  - The Set and Branch IDs have a place in the register now, with one Branch and no set. 13 to 15 fill them. The three searches (D52) and the top fives (D59) name their answers by these numbers.
  - Old packets keep their names and open. `follow_model` and the links in a Report find a model by either.
