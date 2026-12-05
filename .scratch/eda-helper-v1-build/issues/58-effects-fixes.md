# Effects fixes (fix wave 3)

Type: task
Status: open
Blocked by: -

## What to build

From 0.2 ticket 19's Answer (`.scratch/eda-helper-v0.2/issues/19-the-v1-whiteboard-review.md`), which the user decided on 2026-12-05:

- Q4: the strong-chain fix in `graph_data.py`: each control column's normal score joins its
  10-bin adjustment, so x and y given m read independent in a strong x -> m -> y chain (build
  15 measured 0.055 before, 0.0006 to 0.0013 after). The guide entry for the check says so.
- Q11: effects' Confirmation part says, per estimate, whether it held up there, on the same
  contrast as Training (`node_effects_of`'s earlier contrast).
- Q12: an estimate for a Node with no drawn path to the Target is worded as a check of the
  graph, not as an effect, in the Report and its claims.

## Files

- `eda_helper/graph_data.py`, `effects_models.py`, `steps_effects.py`, `report_effects.py`,
  `graph.py` if needed
- their guide entries in `docs/guide/` and their tests in `tests/toolbox/`

`eda_helper/guide.html` is generated: whichever ticket changes a guide entry rebuilds it just
before committing and commits it, so the last commit holds every entry.

## Implements

The user's whiteboard review (0.2 ticket 19), and everything `CLAUDE.md` and the v1 map's Notes
hold.

## Done when

- Each decision above holds, with a test written first (the `tdd` skill) wherever behaviour
  changes.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, and its findings are fixed or
  answered here.
- Anything a user sees that changed has had the beginner reader, its report linked here.

## Comments
