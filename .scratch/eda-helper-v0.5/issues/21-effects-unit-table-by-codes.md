# 21: effects builds its Unit table from Unit numbers, once

Type: task
Status: open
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

- `eda_helper/units.py` (`unit_table_of`, `_unit_keys_of`, `_keyed_node_of`),
  `eda_helper/steps_effects.py` (`_units_of`, `_events_table_of`, `_unit_parts_of`).
- `tests/toolbox/test_units.py`: the Units in the same order, joined across datasets whose
  key levels differ in order; `tests/toolbox/test_steps_effects.py`: the scaling test's
  chunks and bound.
- `tests/toolbox/test_memory_budget.py`: its docstring's sentence naming effects' steps that
  hold the Unit table.

## Done when

- effects' scaling test holds every step under 256 bytes for each Unit more, or the
  maintainer has answered what is left; its numbers cited here.
- The byte check passes against the base: no output moved.

## Comments
