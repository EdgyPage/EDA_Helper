# 05: Every tested model has a number

Type: task
Status: open
Blocked by: -

Starts once 0.6 is merged.

## What to build

[D25](../decisions.md#d25---every-tested-model-has-a-number-and-a-register-holds-its-full-name). First in the build, since every later ticket names models.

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

- Tests: every fit made has one number and one register row; a resumed run numbers alike; the same model in two runs has the same
  hash and a changed setting has another; an older run opens.
- The register's size and the time it adds on the example Study are here.

## Comments
