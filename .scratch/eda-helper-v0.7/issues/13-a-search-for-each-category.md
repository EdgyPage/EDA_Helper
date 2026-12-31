# 13: A search for each category the user names

Type: task
Status: open
Blocked by: 04, 12, 30, 32, 42

Design decisions · [D38](../decisions.md#d38---q3), [D39](../decisions.md#d39---q4), [D41](../decisions.md#d41---q6)

## What to build

**In the one search:** the split the user names. It is made at the first branch without asking the residuals, and each child then runs the same search.

**Revise category searches.** One shared Split. For a named column fit the all-rows model with indicators and each supported level without that column. Learn every transform locally, retain losing fits and record too-few and absent Validation cases. Distinguish automatic, disabled and named routing. Verify off by byte comparison. Serial production and separate measurement jobs must agree. The transfer’s raw all-rows baseline omits category indicators.

[D18](../decisions.md#d18---n1-searches-as-segments-of-one-run-provisional), [D19](../decisions.md#d19---routing-can-be-turned-off-and-every-route-says-what-defines-it) and the `routing` setting of [D26](../decisions.md#d26---the-routing-setting).

- `routing` is `"auto"`, `"off"` or a column's name. Until 14, `"auto"` acts as `"off"` and says so.
- For a named column of n categories: one search on all rows with the column one-hot encoded, and one on each category's rows
  without it. Every supported fit is numbered and shown, including losing candidates.
- A category with fewer rows than 04's limit gets no search, and is named as using the all-rows model.
- Transforms, ratios and breaks are learned within each Segment's own Training rows.
- Each Segment's search is a job of its own that reads nothing another wrote, run one after another in the Toolbox
  ([D32](../decisions.md#d32---measurements-run-side-by-side-on-dev-alone)).
- The one Split serves all. No Segment draws its own.

## Files

`run_file.py`, `run_plan.py`, `workflows.py`, `steps_explore_models.py`, `steps_explore_search.py`, `run_log/actions.py`, `dashboard.py`,
`replay_recipe.py`, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- A named split column is available to the all-row rival as indicators. Log a known but unsupported level separately from missing or unseen inputs. Reproduce each local menu and its evaluation population.
- Tests: n + 1 searches; a small category; a category missing from Validation; `"off"` gives the run it gives today, by the byte check.
- A script makes one Segment's model again, and matches.

## Comments
- 2026-12-30, by [D66](../decisions.md#d66---each-level-reads-only-its-own-rows-and-must-prove-more): 12's `segments.RowIndex.rows_of` finds a nested rule from the whole dataset's columns. Give it the parent's rows to cut from, so a branch reads no row its parent doesn't have. 14 uses the same call.
- 2026-12-30, from 12: no run asks `segments.RowIndex` yet. Hand steps the run's folder, and give each branch its rows from it. `run_plan`'s table of category searches counts every category with a Training row: leave out those under your fewest rows, and change its words where a run now makes these searches.
- 2026-12-30, maintainer, before the tests phase, **what is ready.** `branch.Branch` holds a branch's rows, columns and models, and `steps_explore_search.search_branch` searches one. `segments.RowIndex` gives a category's rows (12), `steps_explore_model_rows.comparison_rows_of` the rows two models are both judged on, and the log's `branch_opened`, `option_chosen` with `opens`, and `set_frozen` hold the tree (30).
  - *Fewest rows:* 400 Training rows for a category's own search, by 04, and at least 40 of the rarer outcome for a yes/no Target, by 41. A smaller one is a `branch_opened` row with `not_searched`, and the all-rows model serves it. Name both limits once, since 14 reads them too.
  - *Rows come from the parent:* give `RowIndex.rows_of` the parent's rows to cut from (D66). Test that the children of a split never share a row, and hold none their parent lacks.
  - *A branch needs a name of its own:* `Branch.identifier` always ends in `branch-1`, and has to count.
  - *Memory:* one branch's columns and fits are let go before the next begins. The work computer has 1 GB.
  - `"auto"` acts as `"off"` until 14, and says so. With `"off"`, a run is today's: the byte check is mine to run after.
  - *Built beside this one:* 06 and 31. Keep edits in `replay_recipe.py`, `run_file.py` and `dashboard.py` small and in your own functions.
