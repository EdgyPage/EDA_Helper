# 21: effects builds its Unit table from Unit numbers, once

Type: task
Status: resolved
Blocked by: 20

## What to build

From [07's findings](../research/07-memory-at-size.md). Pure fixes: every output stays the
same, held by the byte check ([D08](../decisions.md#d08---the-byte-check-is-the-gate)).

- **Why it grows.** Every effects step after the Run plan builds the Unit table again
  (`steps_effects._units_of`, `units.unit_table_of`), one row per Unit, and each grows about
  507 bytes for each Unit more (4,000 to 16,000 orders; `node_effects` 562-579), twice the
  bound. Where it goes, at 16,000 Units (`research/07/peak_probe.py`):
  - each keyed Node's key read as text: its levels file decoded (92 bytes a Unit, two keyed
    Nodes), the Categorical's Index, then `opened[unit_key].astype(object)` in
    `_events_table_of`, a Python object per event;
  - the Nodes joined by that text: `_unit_keys_of`' `pd.Index(...).unique()` and
    `_keyed_node_of`'s `get_indexer` (33), and `_unit_parts_of`' `groupby` on the text key;
  - each Node's events table (54, `steps_effects.py:1056`);
  - the table built, then filtered, then renamed: `pd.DataFrame(parts.columns).set_axis(
    unit_keys)` and `table[outcomes.followed]` (`units.py:253-254`, 48 + 45), then
    `built.table.rename(columns=names)` in `_units_of` (50).
  The Unit table is whole by nature: each estimate's model reads every Node's columns side by
  side, joined across datasets by Unit. It can't stream through `read.raw_chunks`, and a
  stated sample of Units would move every estimate (a result change, D07). This ticket keeps
  it whole and smaller.
- **The change.**
  - Read each keyed Node's key with 20's reader. Join the Nodes by key with each dataset's
    levels matched once per level, not once per event: a shared number for each key, each
    dataset's codes mapped through its levels' shared numbers, the text let go after. The
    Units keep today's order, the order the Nodes first name them in, Node by Node
    (`_unit_keys_of`), so every later step's rows and resamples are the same.
  - The Unit table's index is its row number, not the key's text; anything that reads the
    key's text back (a warning, an Artifact) reads it for the Units it names only.
  - The Split's part per Unit as a small number while it is worked out, text only where an
    Artifact shows it.
  - Build the table once: the followed Units chosen before the columns become a DataFrame,
    and the graph's names given as it is built, not by a copying `rename`.
- **The test's chunks.** effects' scaling test never shrinks `streamed_fits.CHUNK_VALUES`, so
  at 16,000 Units `node_effects`' total-effect fit holds its whole design in one chunk
  (`streamed_fits.py:618-633`, 3 x 49 bytes a Unit), where a large run streams it. Shrink the
  chunks as explore's `small_chunks()` does.
- **The Run plan.** `run_plan_proposal` (about 230 bytes a Unit more, the key's text in
  `run_plan._opened_dataset`) is fixed by 20, which counts Units from the codes.
- **The tests' bound.** Take the steps off `HOLDS_THE_UNIT_TABLE` in
  `test_memory_stays_flat_as_the_rows_grow`, and hold them to the bound every Workflow's steps
  that read whole columns are held to: under 256 bytes for each Unit more
  (`scaling.bytes_a_row_more`, as describe's and explore's tests read it). If the Unit table
  stays over, bring its number to the maintainer before keeping a step on the list.

## Files

- `eda_helper/units.py` (`unit_table_of`, `_unit_keys_of`, `_keyed_node_of`, `_unit_parts_of`),
  `eda_helper/steps_effects.py` (`_units_of`, `_events_table_of`, `_effects_of`).
- `eda_helper/clean_dataset.py` and `tests/toolbox/test_clean_dataset.py` for reading
  a Unit key's codes and levels once, including a measure key with no levels file.
- `tests/toolbox/test_units.py`: the Units in the same order, joined across datasets whose
  key levels differ in order; `tests/toolbox/test_steps_effects.py`: the scaling test's
  chunks and bound.
- `tests/toolbox/test_memory_budget.py`: its docstring's sentence naming effects' steps that
  hold the Unit table.
- `tests/toolbox/end_to_end.py` and `test_end_to_end_effects.py` for the stale
  comparison of first-run and later Run plan timing estimates found in the slow walk.
  Preserve the rate-source assertion and every result comparison.

## Done when

- effects' scaling test holds every step under 256 bytes for each Unit more, or the
  maintainer has answered what is left; its numbers cited here.
- The byte check passes against the base: no output moved.

## Comments

- Tests phase at `91da10e`. Run the four tests below by node id with `-m pytest -n 0 -rP`. In `test_units.py`, `test_units_keep_first_seen_order_across_nodes_with_different_key_levels` and `test_a_follow_up_window_counts_only_outcomes_inside_it` find the right values from `unit_table_of` but fail on text keys instead of consecutive row numbers, including after a middle Unit drops out. In `test_steps_effects.py`, `test_the_split_follows_the_last_delivery_or_the_order_if_no_delivery` passes on the base and preserves the Validation and effect counts in the `node_effects` and `confirmation` Artifacts. `test_memory_stays_flat_as_the_rows_grow` runs 4,000 Units once and 16,000 twice with 2,000 values per chunk in `streamed_fits` and `graph_data`. It fails the under-256 limit at 506.8 bytes per additional Unit for `graphs_and_units`, `graph_checks`, `graph_search` and `confirmation`, and 489.3 for `node_effects`. The Run plan measured 235.9, `adjustment_sets` and `robustness` 0.0. Update the memory budget docstring when the bound passes.
- Implementation. The reader matches each dataset's used levels in first-event order and maps the events by code. The Split uses the last event at each Node, missing times last, with the Target's Node taking priority even for a row left out. Only followed Units enter the graph-named table. Models copy only their measurements, days, Targets and Segment columns. The four tests above and four Unit key reader tests passed. At the same sizes, repeats and chunk settings, bytes per additional Unit were 235.9 for `run_plan_proposal`, 227.2 each for `graphs_and_units`, `graph_checks` and `confirmation`, 218.5 for `graph_search`, 209.7 for `node_effects`, and 0.0 each for `adjustment_sets` and `robustness`.
- Suite, round 1. The Report memory check peaked at 5.7 MiB for 6 histograms and 13.5 MiB for 12 over 200,000 rows in `near`. Both isolated runs passed (`-m pytest -n 0 tests/toolbox/test_report.py::test_drawing_twice_the_requests_holds_one_graph_s_columns_at_a_time`). `report._request_columns` opens one measure and the Split per request. The measure returns before the changed code in `clean_dataset._series_of`. For the categorical Split, `_levels_of` calls the same `read_levels` as before for its three levels. Neither the Unit key reader nor the effects Unit table runs here. The peak increase remains unexplained. Code and test limits are unchanged.

### Standards

1. The events table reads only the measurements, time and Split columns. An attached Unit key
   used only to identify Units opens once. The test below caught two reads of the orders key.
2. Each dataset contributes its used levels once, in first-event order. One factorization of
   their concatenation replaces repeated matching and copying of all earlier keys. Expected
   work is linear in events and levels, including repeats of a level in different datasets.
   With 8,192 Units and 16,384 events at one Node, doubling disjoint datasets from 8 to 16
   took 1.79 times as long. The two peaks from `scaling.check_peak_flat` were 938,454 and
   946,753 bytes. The check also verified the last values in first-event order across files.
3. The new reader has a row below.
4. `_event_codes_and_unit_count_of` names both results. The in-memory categorical path uses
   `clean_dataset.unit_numbers_in_code_order_of` for event codes.

### Spec

- (a) `test_an_attached_column_also_chosen_as_unit_key_reads_its_levels_once` passed with
  one levels read per dataset. An attached key needed for a Target or time stays available.
- (c) Matching by object value keeps a date separate from its spelling and joins 0 and 1
  with False and True. Three of four cases failed before the fix. Both dataset orders now
  pass for both pairs, with missing keys left out. The tests-phase checks are unchanged.

Run `-m pytest -n 0 --full -rP` with the two new node IDs in `tests/toolbox/test_units.py`
(`test_unit_keys_match_by_value_across_types_in_either_order` and
`test_joining_disjoint_datasets_scales_with_their_count`), the new test in
`tests/toolbox/test_steps_effects.py` named under (a), and the four tests from the tests
phase. All passed. At the same 4,000 and 16,000 Units, repeats and chunk sizes, bytes per
additional Unit were 235.9 for `run_plan_proposal`, 227.2 each for `graphs_and_units`,
`graph_checks` and `confirmation`, 218.5 for `graph_search`, 192.2 for `node_effects`, and 0.0
each for `adjustment_sets` and `robustness`.

### Beginner reader

The [beginner reader's report](../reports/21-beginner-reader.md) identified three places to
clarify. The docstrings now give the Split codes in event order, explain how Unit key values
match across datasets and show how to look up a Proposal column's name on the graph.

### Suite, round 2

Wrapped the two 97-character docstring lines in `clean_dataset.read_unit_key_levels` and
`units.NodeEvents` without changing the wording. The only failing check in `standard`,
`tests/repo/test_standard.py::test_ruff_passes_with_the_standard_s_rules`, passed on rerun
with `-n 0 -p no:cacheprovider`.

### Suite, round 3

Run `-m pytest --full -n 0 -p no:cacheprovider` on
`tests/toolbox/test_end_to_end_effects.py::test_a_run_stopped_inside_a_step_carries_on_and_writes_the_same_report`.
It failed both in the slow walk and alone. The saved Reports first differed in the Run
plan's estimate. Both said under a minute. The first used the reference machine and the
second used the first run's rates. The old comparison missed both forms, the measured
times in How this run ran and the Run summary's preview.

The test now checks both sources in the Report and Data packet and still checks the
earlier run's name. Each run's displayed times are checked against its own Run summary.
The comparison keeps the planned operations, shares and projected work. Rebuilding the
same run also compares its times. To check sensitivity, change the first `3.711` to
`3.710` in memory in the resumed Report before comparing. That change to the effect on
`late`, changing `340,680` operations to `340,681`, and changing the projected work each
failed the comparison alone. The unmodified Reports matched. The node passed on rerun
and Ruff passed on all changed Python files.

### Maintainer verification of the comparison

Both Effects rebuilds caught another difference after the comparison was tightened.
Writing the first Report built five or six Topics. Rebuilding the same Report reused
those Topics, so it built zero. The publication time and byte counts also changed.
Check the displayed sizes and durations against the files and publication record with
`report_checks.checked_generation_metrics`. Leave out just the paragraph for that
publication on a rebuild. Keep the actual step times and the Run plan. For two separate
runs the step times differ too, as checked above.

### Rows for the one-function table

| A Unit key's event codes and levels for matching across datasets | `clean_dataset.read_unit_key_levels` (0.5's 21) |

## Answer

Effects now matches Unit keys by value across datasets, keeps the first-seen Unit order
and builds the graph's table once for the followed Units. The
[byte check](../../byte-check/91da10e-15fbfc9.md) passed for `15fbfc9` against `91da10e`. All 1,964 files
across the seven Workflows matched after removal of per-run noise.

Every step stayed below 256 bytes per additional Unit. With 4,000 Units once, 16,000
twice and 2,000 values per chunk, the largest increase was 235.9 for the Run plan.
Growth fell from 506.8 to 227.2 for `graphs_and_units`, `graph_checks` and
`confirmation`. It fell from 506.8 to 218.5 for `graph_search`
and from 489.3 to 192.2 for `node_effects`. It stayed at 0.0 for `adjustment_sets`
and `robustness`. The scaling and focused Unit key, Split and ordering checks passed.

- `near` had 8,059 passes and six skips. The nightly-only export test hit a Git shell
  permission error and the Report memory check exceeded its bound. Both passed separately.
- `standard` had 10,133 passes and seven skips. Its one failure, Ruff, passed after
  the docstring lines were wrapped.
- The nearby slow tests and effects walk had 30 passes and one skip. The failed resume
  comparison and both Report rebuilds passed together after `8b63674` and `8ca8d57`.
