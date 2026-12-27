# 14: Segments found by the data

Type: task
Status: open
Blocked by: 09, 13

## What to build

04's procedure, as `routing: "auto"` ([D13](../decisions.md#d13---the-users-own-categories-and-a-route-that-lets-the-data-speak), [D21](../decisions.md#d21---splits-nest)).

- Segments found on Training by how the Target responds, on any column known before the outcome, made ones such as "weekend" included.
- Splits nest. Each proves itself on Validation, on the rows it has left, before the full search runs inside it (D15).
- Each Segment's rule is a short list of conditions in plain words, kept in the register and the Run log, with its rows and its top
  Predictors ([D31](../decisions.md#d31---everything-todays-toolbox-cant-say-gets-a-way-to-be-said)).
- Where nothing proves itself there is one model for all rows, and the Report says what was tried.

- **From 04:** a small store is placed in a Segment only with about 8 rows or more, since at 4 rows placing looked harmful. The procedure as measured had no such
  floor, so measure it here on fresh seeds.
- **A bend inside one kind of store** got a part too many in 17 of 40 tables. Try running 03's search again inside each part before splitting it further.
- Splits hidden behind a number, or a category of three levels or more, aren't looked for. The Report says so.

## Files

A new module beside `segments.py`, `steps_explore_search.py`, `run_log/actions.py`, `replay_functions.py`, `replay_recipe.py`,
`tools/toolbox_registry.py`, tests, the guide, `CHANGES.md`.

## Done when

- 01's tables of store kinds and weekends: how often they are found is here, and no more than 5% of tables with nothing planted are split.
- Scripts make a flat and a nested split again. The scaling tests for the step pass.

## Comments
