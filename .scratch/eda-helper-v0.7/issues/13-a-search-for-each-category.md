# 13: A search for each category the user names

Type: task
Status: open
Blocked by: 04, 12

## What to build

[D18](../decisions.md#d18---n1-searches-as-segments-of-one-run-provisional), [D19](../decisions.md#d19---routing-can-be-turned-off-and-every-route-says-what-defines-it) and the `routing` setting of [D26](../decisions.md#d26---the-routing-setting).

- `routing` is `"auto"`, `"off"` or a column's name. Until 14, `"auto"` acts as `"off"` and says so.
- For a named column of n categories: one search on all rows with the column one-hot encoded, and one on each category's rows
  without it. Every model is fitted, numbered and shown, better or not.
- A category with fewer rows than 04's limit gets no search, and is named as using the all-rows model.
- Transforms, ratios and breaks are learned within each Segment's own Training rows.
- Each Segment's search is a job of its own that reads nothing another wrote, run one after another in the Toolbox
  ([D32](../decisions.md#d32---measurements-run-side-by-side-on-dev-alone)).
- The one Split serves all. No Segment draws its own.

## Files

`run_file.py`, `run_plan.py`, `workflows.py`, `steps_explore_models.py`, `steps_explore_search.py`, `run_log/actions.py`, `dashboard.py`,
`replay_recipe.py`, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: n + 1 searches; a small category; a category missing from Validation; `"off"` gives the run it gives today, by the byte check.
- A script makes one Segment's model again, and matches.

## Comments
