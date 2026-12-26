# 15: The router, and what it must beat

Type: task
Status: open
Blocked by: 14

## What to build

[D12](../decisions.md#d12---a-router-names-the-model-and-that-model-is-loaded), [D14](../decisions.md#d14---what-a-routed-row-gets) and [D19](../decisions.md#d19---routing-can-be-turned-off-and-every-route-says-what-defines-it).

- **The router** is a saved map, readable without the Toolbox, from a row's values to a model's number. That model is loaded and used.
- A Segment is routed to its own model only where Validation shows it better there. Otherwise it goes to the all-rows model.
- A row whose store was never seen, is missing, or had too few rows goes to the all-rows model and is flagged.
- **Rivals:** the all-rows model, and one shared model whose slopes vary by Segment, held back towards shared ones. The Routed model
  is ranked beside them as one model.
- Its size is that of every Segment's model together, so a Routed model can't look small.
- The chosen one is checked on Confirmation once, over all rows and for each Segment.

## Files

A new module for the router, `steps_explore_model_leaderboards.py`, `steps_explore_confirmation.py`, `model_weights.py`, `model_cards.py`,
`predictions.py`, `replay_recipe.py`, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: every row gets exactly one model; each way to the all-rows model; a Segment whose own model is worse isn't routed to it.
- A script makes the whole Routed model again, and matches.

## Comments
