# Beginner reader: build ticket 04

Run on the uncommitted change against `8c3b198` (`git diff 8c3b198 -- eda_helper/run_plan.py`),
on the newest Opus, over what a user sees that the ticket changes: the Run plan's counts and
shares, now written through `wording.count_of` and `text.number_text`, and every sentence of
`eda_helper/rules.json`, read whole (moved there from `run_file.py`, `graph.py`, `run_plan.py`
and the Dashboard's script; their wording unchanged). It ran no Workflow. Advisory only: the
user decides what changes. Its report, then what changed in answer.

It found the counts an improvement: "(1 row)", "1,234 levels", "and 3 more", "100 rows, 5
Units" all read cleanly. Several stops below were there before the ticket; a person meets
them all the same.

## Stops

### `run_plan.py`

1. **`each_of_its_values`**, "each of its {levels} values", takes its number from
   `number_text`, not `count_of`, so a number column with one level would read "each of its 1
   values". **A moment.** Helps: `count_of(levels, "value")`.
2. **The largest-level warning** rounds to one decimal and drops a trailing ".0": a share of
   95.04% reads "holds 95% of the rows ... the other groups together hold under 5%", which look
   as if they disagree. **A reread.** Helps: "over 95%", or one decimal kept there.
3. **`_identifier_refusal`**, "at least 95% different": it had to work out that 95% of the
   values are distinct. **A reread.** Helps: "at least 95% of them distinct".
4. **`_floors_warning`** (unchanged): "several Units" just after "5 Units" read like a second,
   looser rule. **A reread.**

### `rules.json`, `run_plan`

5. **`identifier_name`**, "type it categorical in prepare", beside `tagged`'s "is tagged
   category": two words for one idea, at the moment the person must act. **A reread.** Helps:
   one clause tying prepare's type to the Run file's `columns.kinds`.
6. **`tagged` with `period_refused`**: nothing ties "tagged" to the `columns.kinds` key to
   edit. **A moment.** Helps: "is tagged number in columns.kinds".

### `rules.json`, `graph`

7. **`column_not_held` with `as_recorded_before`**: "names "x" as recorded before those
   columns": "those columns" points at nothing in the sentence. **Stuck.** Helps: "recorded
   before the Node's exposures".
8. **`as_exposure`**, "a column whose influence on the Target to estimate": the grammar breaks
   off. **A reread.** Helps: "is estimated".
9. **`each_of` with the file's parts**: "each of A Node's exposures must be text": a capital
   mid-sentence; `must_be_true_or_false` starts lower-case while its sisters start with a
   capitalised part. **A moment.**

### `rules.json`, `run_file`

10. **`not_part_of_it` / `not_parts_of_it`**, "isn't part of it": "it" is the label. **A
    moment.** Helps: "isn't a key of {label}".
11. **`stratified_random`**, one 60-word refusal, read as correct. **One reread.**

Most costly: 7, then 5, then 2. Nothing it read claims more than its numbers show.

## What changed in answer

Nothing yet: the ticket moved the sentences without rewording them, and the reader only
advises. Every stop is left for the user to decide; 1 and 2 are the two the ticket's own
change touches (the counts moved to `count_of` and `number_text`), 5 to 10 are wordings the
ticket carried over unchanged.
