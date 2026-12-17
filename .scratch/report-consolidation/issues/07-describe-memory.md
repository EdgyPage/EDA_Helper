# The Describe memory regression

Type: task
Status: resolved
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

The count over the rows in scope is right: collinearity's design is built on the selected rows, so a category's design columns are the levels those rows hold, and `MOST_LEVELS` bounds that design, not the index; the levels table and `k` read the same rows (8c76ab2 moved Describe to them on purpose). The index count would drop a category whose Training rows hold few enough levels. So levels are counted by streaming the selected rows' codes (`cache.count_levels`, `SLICE_ROWS` codes at a time into one flag per level), never loading the column.

## Comments
- Tests phase: `test_steps_describe.py::test_collinearity_leaves_out_a_category_of_too_many_levels_without_opening_it` and `::test_associations_counts_its_widest_category_without_opening_a_column_to_count_it` spy on `steps_describe.open_clean_dataset` (helper `columns_opened`; `write_numbers` gains `wide_levels` and `step`) through the public steps; every level sits in every part, so either count the Answer picks passes. `test_steps_explore.py::test_the_number_graph_holds_each_column_on_the_training_rows_alone` spies on `steps_explore_dataset.gaussian_graphical_model_of` through `clean_dataset_and_objective` and wants each array Training-long (pass the Training positions re-indexed, e.g. `training=arange`, `unit_codes=units[training]`); `test_steps_explore_blanket.py::test_explore_keeps_blanket_evidence_after_a_decision_moves_the_target` asserts the original positions and full Unit codes and will need its expectation updated. The scaling runs are for the implementation phase.
- Implement phase: added `cache.count_levels(folder, column, rows)` (streams the selected rows' codes `SLICE_ROWS` at a time into a flag per level); `collinearity` counts before it opens a category and skips one past `MOST_LEVELS`, `associations` takes `k` from it; `_number_graph_fit` passes each column Training-long with `training=arange` and `unit_codes=units[training]`, so no whole-length array is built. Fixed two slips in the tests phase's describe tests (400 rows gave `wide` only 20 levels, now `20 * (MOST_LEVELS + 5)` rows; the VIF table's column is `predictor`, not `column`); their assertions are unchanged. Outside Files: `test_steps_explore_blanket.py::test_explore_keeps_blanket_evidence_after_a_decision_moves_the_target` now expects Training-numbered positions and Training-long Unit codes. Scaling: `tools/run_tests.py scaling tests/toolbox/test_steps_describe.py tests/toolbox/test_steps_explore.py::test_each_step_s_memory_grows_by_a_few_column_copies_as_the_rows_double` passed (8 tests); peaks not yet set against testing-build 17's figures, and the WSL memory test not run.
- Review fixes: Standards 1-2 (`count_levels` beside `rows_per_level`): kept in `cache`, since `cache` can't import `charts_distributions` and `count_levels` reads codes at chosen positions where `rows_per_level` tallies a run in hand; its docstring now says so, and it tallies with the same `+1`/slot-0 rule (`np.bincount`) so missing codes are handled one way. Left undone, outside Files: a row in `docs/agents/standards.md`'s task table for "the levels a category holds on given rows" naming `cache.count_levels`, or moving `rows_per_level` into `cache` (touches `charts_distributions.py`, `charts_quality.py`) so one function serves both. Standards 3: `collinearity`'s test split into two `continue`s. Standards 4: declined, the triple predates this ticket. Standards 5, for a follow-up: `gaussian_graphical_model_of`'s `training` positions are now only `arange` from `_number_graph_fit`; whether it still needs them is for its own ticket. Spec (a): the peaks against testing-build 17's figures and the WSL memory test are the finish phase's to run (a WSL run isn't available to this phase); the ticket stays open until they are.
- Finish: the suite and the slow tests near the change passed. Spec (a) stands as answered only in part: the scaling tests (which hold testing-build 17's bounds) passed, but no step's peak was set numerically against 17's figures and the WSL memory test was not run here; both are left for the user or the nightly to confirm.
- Maintainer, 2026-12-16: the scaling tests passed, but the memory test (WSL) wasn't run and
  the peaks weren't set beside testing-build 17's. Both happen at the consolidation's close:
  the memory test runs in the nightly after the push, and the scaling run's peaks go in this
  Answer then.
