# 83: Effects says where a Unit key is written two ways

Type: task
Status: open
Blocked by: -

## What to build

The user, 2026-12-23 ([D39](../decisions.md#d39---five-faults-found-while-planning-06-are-mended-in-05)).
`units._event_codes_and_unit_count_of` matches Unit keys by exact value. `A-01` in one dataset and `a-1` in
another, or the number `1` and the text `"1"`, become two Units with no warning. The Unit then has a count of
0 and no value at that Node, and `report_effects._units_html` says that it "hadn't reached" the last Node,
which is false.

**Find it and say it. Never join the two unasked.**

- Compare the datasets' distinct keys as written, then again with case, spaces, separators and leading
  zeros set aside and numbers read as text. Where the second match finds more Units in common, warn: the
  two Nodes, how many keys, and one example of each spelling.
- Count too how many different keys *within* one dataset would become one, since those are the sign that
  the spellings really are different Units. Say it in the warning.
- Where such keys exist, the Report doesn't say that those Units hadn't reached a Node. It says that they
  weren't matched, and to make the keys alike in a cleaning script.
- Say in the Nodes' table, for each keyed Node, how many Units it shares with the Target's Node. A key that
  matches nothing is then seen without knowing why.
- No estimate changes. This is a warning, a column and a sentence.

## What was measured

Run on `unit_table_of` at `8b59d26` with small planted tables: half the Units read as never reaching the end,
with no warning. The edge table notes that no Unit has a time at both Nodes only when *none* match. It is in
`03-joining-nodes.md` under `.scratch/eda-helper-v0.6/research/`, on branch `plan/v0.6`.

## Files

- `eda_helper/units.py`, `eda_helper/report_effects.py`, `tests/toolbox/test_units.py`,
  `test_report_effects.py`, `docs/guide/total-effect-model.md` if it says how Units match, `CHANGES.md`.
- 84 and 85 edit `units.py` too: build the three one after another.

## Done when

- Tests: case, space, separator, leading zero and number against text are each found; keys that really
  differ (`A-1` and `A-11`) are not; keys that match exactly give no warning; the sentence is right in each.
- The check reads distinct keys, not events, and the Unit table's scaling tests pass within 21's bound.
- The byte check is the same but for the Nodes' table's new column.
- The beginner reader has read the warning, and its report is linked here.

`CHANGES.md` line:

- **Effects warns when ids don't match between datasets.** If the same Unit seems to be written two ways,
  such as A-01 and a-1, the Report says so. Before, it said that the Unit never reached the Node.

## Comments

- 2026-12-23, maintainer. The user said to build 82 to 86 in 0.5. Built beside 86: this ticket owns
  `units.py` and, in `report_effects.py`, the Nodes' table and the sentence on Units that hadn't
  reached the last Node. 86 owns the Segments' part of that file.
