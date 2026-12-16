# The Describe memory regression

Type: task
Status: open
Blocked by: 06

## What to build

Before the Report build, `steps_describe`'s `collinearity` and `associations` counted a
category's levels from the column index (`cache.read_levels`, held as `_CleanDataset.levels`).
Now they load each category column on the selected rows and call `.nunique()` before deciding to
drop it (`steps_describe.py` diff lines `148` and `192`), so a category past `MOST_LEVELS` is
loaded whole and thrown away. `_number_graph_fit` (`steps_explore_dataset.py:~106`) holds a
full-length array per Predictor at once.

First decide whether the count must be over the rows in scope (Training-only Describe can see
fewer levels than the index holds). If the index count serves, restore it; if not, count levels
by streaming the selected rows, never loading a column whole to count it. Build
`_number_graph_fit`'s arrays one Predictor at a time or on the selected positions.
`standards.md` "Memory at size": hold only what is read later.

## Files

- `eda_helper/steps_describe.py`, `steps_explore_dataset.py`, `cache.py` if a reader is needed
- `tests/toolbox/test_steps_describe.py`, the scaling tests for these steps

## Done when

- The Answer says which count is right and why.
- `.venv/Scripts/python tools/run_tests.py scaling` for Describe and Explore's dataset step, with
  peaks against testing-build ticket 17's figures; the memory test (WSL) passes.

## Answer

## Comments
