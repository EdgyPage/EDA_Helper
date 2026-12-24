# 83: Effects says where a Unit key is written two ways

Type: task
Status: resolved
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
- 2026-12-23, tests phase. `test_units.py` pins, through `units.unit_table_of`, the warning (each way of
  spelling, number against text, keys that differ or match, the keys in one dataset that would become one,
  each pair of Nodes) and the Nodes' table's column "Units shared with the Target's Node";
  `test_report_effects.py::test_units_whose_keys_are_written_two_ways_are_said_to_be_unmatched` pins the Units
  section and the table of rows dropped, through `graphs_and_units` and `publish`. The keys that would become
  one are counted as every key that shares its loose spelling with another (A-01, A01 and A_1 are 3). Scaling:
  `test_finding_keys_written_two_ways_scales_with_the_keys`, at 20,000 and 40,000 keys a Node, beside the
  file's two others.
- 2026-12-23, implement phase. `units.py` compares spellings on the distinct keys, only for two Nodes that
  each have a key the other lacks, so runs whose keys match read no key text. Choices: separators go before
  leading zeros, so `2024-001` matches `2024001` but not `2024-1`; the count is of Units matched, not of
  spellings; the Target's Node's own row counts all its Units as shared. The Nodes' table gets a second
  column, "Units written another way at the Target's Node", only where there are some: the Report's sentence
  reads it, since the step's record is made in `steps_effects.py`, outside Files. The guide doesn't say how
  Units match, so it is unchanged.
- 2026-12-23, review fixes. This replaces the implement note on separators and zeros: keys are read both
  ways, so `2024-001` matches `2024-1` and `2024001`, and each pair of Nodes takes the way that matches
  more. The text `"71.0"` now reads as 71, never 710. Keys are respelled in blocks and kept as hashes, and
  the Nodes' second column is there wherever any two Nodes' keys are written two ways (0 where the Target's
  Node isn't one of them), so the Report's heading names Unit keys then. `CHANGES.md` says "Unit keys", not
  the ticket's "ids" (`CONTEXT.md` avoids ID). Scaling, run by hand: 250,000 to 500,000 keys, 2.26 times as
  long, 287 bytes more a key at peak; 4 to 8 Nodes, 1.06 times as long.
  Declined, each with why:
  - `.str` on distinct keys: spelling can only be read from text, it is already on the distinct keys, and it
    runs only where two Nodes each lack a key the other has (about 5.5 s for 500,000 different keys).
  - `present` held for every Node: a byte a Unit, beside each Node's event codes already held; the test over
    Nodes bounds it.
  - `1.5` matching `15`: a point is a separator too (`2024.001` and `2024-001`), and this only warns.
  - Reusing `split._value_text`: it is private and takes one value at a time.
  - The column as the Report's flag, and as a second column: the step's record is made in
    `steps_effects.py`, outside Files. It appears only where keys are written two ways.
  - `steps_effects._with_reached_note` can still say "only for Units that reached the end" of Units that
    were unmatched: outside Files, left for the maintainer.
  - The byte check and the beginner reader are a later phase's.
- 2026-12-23, wording phase. The beginner reader's report is
  [reports/83-beginner-reader.md](../reports/83-beginner-reader.md). Fixed: the warning and the Units section
  say to prepare the changed dataset again and run effects on its new version, from one constant,
  `units.MAKE_KEYS_ALIKE` (stop 2); the warning's two sentences on keys within one dataset (4, and 5's
  wording); the Nodes' caption is split and explains the Target's Node's own row (6, 7); "more Units in
  common than as written" (8); "reached the end" in quotes in the new sentence (9); `CHANGES.md` says "the
  last Node" (10). Left for the user, as they change what a sentence claims or are outside Files: the
  estimate's own sentence in `effects_models.py` (3), the count in place of "some" and the doubled total
  (1), an example of keys that would become one (5), "counts as two" without an "if", the guide's "share
  that didn't", and the caption in `steps_effects.py`.
- 2026-12-24, finish phase. The [byte check](../../byte-check/d81eb66-77bdc78.md) finds 4 of 2,962 files
  that differ, all in effects: the Nodes' table's new column, "Units shared with the Target's Node", in its
  two CSV copies, and that table's caption in the Report and its library. No estimate moved. Under the map's
  gate this is a result change, so whether it changes the version is the user's.
