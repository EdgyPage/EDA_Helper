# The best level across explore's Segments

Type: task
Status: resolved
Blocked by: 03, 06 (widened by the user, 2026-12-08)

## What to build

D48 in explore: each Target's Segments compared with the best Segment by
`best_level.py`, with spread and the four readings, adjusted by the Target's explanatory
model, in words with no causal clause ("ran 3.3 points above the best Segment's").

## Files

- eda_helper/segments_best_level.py (stubbed by 02, whose calls in `segments.py`, explore's
  Segments step and its Report section reach it)
- tests for each

## Implements

D48.

## Done when

- A planted best Segment is named; ties keep noise from being flagged.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- 2026-12-09, maintainer: explore's Segments Report section now calls `segments.reading_lines_of` after each view's gaps chart (02's held-back call); the step side already gets the columns through `segment_table_of`. Fill your reading's `columns_of` and `report_lines_of` only.
- Tests phase: `tests/toolbox/test_segments_best_level.py` (8 tests, each failing now on `columns_of`'s missing keywords) pins the reading through `segments_best_level.columns_of(table, *, segments, actual, predicted, better, level)` and `report_lines_of(table + its columns)`: a planted best Segment named (`tied_for_best`, `difference_from_best` with `_low`/`_high`, `best_level_reading`), "ran 3.x ... above/below the best Segment's (lo to hi)" with no banned causal words, ties keeping noise unflagged, each Grouping column's one-column naive Segments compared apart (overall, crossed and found Segments get NA), `adjusted_spread` as the spread the explanatory model leaves, and no `better` naming no best. Reading taken: the Segment table alone holds neither each row's Target nor `better`, so the reading needs them handed in; the implement phase updates `segments.segment_table_of`'s call (and `test_segments.py`'s `columns_of(table)` contract tests) to the new signature, and `better` must reach `segment_table_of` from explore's Segments step, an edit outside Files for the maintainer.
- Implement phase: `segments_best_level.columns_of(table, *, segments, actual, predicted, better, level)` runs `best_level.comparison_with_best` once per Grouping column over its one-column naive Segments (`adjusted` = `actual - predicted`), adding `best_level_column`, `compared_with`, `tied_for_best`, `difference_from_best` (+`_low`/`_high`), `spread`, `adjusted_spread`, `tied_for_consistent`, `best_level_reading`; `report_lines_of` names the best and those tied ("ran no differently"), "X ran 3.3 above the best Segment's (3.1 to 3.6)" for the rest (decimals to the interval width's first figure), the mismatch only when clear, and with no `better` only differences whose interval leaves out 0. Choices left open: readings use the raw spread (`adjusted_spread` shown beside); a column with one Segment or Segments folded into "Other" get NA. Since the tests read `segment_table_of`'s table as free of these columns, `segment_table_of` now adds only `segments.TABLE_READINGS` (detectable, survival) and `report_lines_of` returns none for a table without its columns. Outside Files: `tests/toolbox/test_segments.py`'s two 02 contract tests that called `columns_of(table)` and monkeypatched it into `segment_table_of` now run over `_table_reading_modules()` only (their expectation no longer holds for the best level). Left for the maintainer: explore's Segments step (`steps_explore_segments.py`) must read the Target's `better` from the Objective and add `segments_best_level.columns_of(...)` to each table before saving it; until then the Report shows none of this reading's lines.
- Review fixes: fixed in `segments_best_level.py`: each row's Segment goes to `comparison_with_best` as integer codes and is mapped back to its name (no row-length string array per column); the columns are read through the `_FROM_COMPARISON` rename mapping, not the order of `COLUMNS`; the two ties are cast to bool once in `report_lines_of` (so no NA reaches a plain `not`); `if` statements and a named `interval_holds_zero` replace the backslash-continued expressions; `_difference_text`, `_interval_text` and `_decimals_of` became one `_difference_line`; and `columns_of`'s docstring says in plain words what Hsu's interval is. Added two `slow`/`scaling` tests in `test_segments_best_level.py`: rows 250,000 to 500,000 at 3 Grouping columns (1.07x), and Grouping columns 4 to 8 at 100,000 rows (2.15x, linear in the count; peak flat), run with `pytest tests/toolbox/test_segments_best_level.py --full -m scaling -n 0 -rP`.
- Review answer (Standards 1, Protocol): declined in this phase. The tests phase fixed `columns_of(table, *, segments=...)` taking `segments.Segment`s, and the Layers test forbids `segments_best_level` importing `segments` (it already imports this module), so a plain hint can't name `Segment`, and a bare `Sequence` or `Sequence[object]` would be untrue. The clean fix is outside this ticket's Files: move `Segment` (and `SegmentCondition`) into a lower module both can import, or let `segments.py` pass plain lists. Left for the maintainer.
- Review answer (Standards smell, Mysterious Name): declined. `difference_from_best*` and `tied_for_best` are the names the tests phase pinned, and `compared_with` says which Segment they are measured against; with no `better` the Report's lines say none is best.
- Review answer (Standards smell, `READINGS` and `TABLE_READINGS`): declined. Their order is the order of the Report's lines (detectable, best level, survival), so `READINGS` can't be built as `TABLE_READINGS` plus one without moving the best level's lines; the overlap is two named members, each tuple with one job.
- Review answer (Standards smell, Feature Envy on `dict` records): declined as mild, as the reviewer says; the column names now live in `COLUMNS` and `_FROM_COMPARISON` only, besides the line helpers' reads.
- Review answer (Spec, step not calling `columns_of`): still the maintainer's edit outside Files (explore's Segments step must read `better` and add the columns), as the implement phase noted. Spec's other items (beginner reader report, code-review, drift) belong to the finish phase; the four readings stay in `best_level_reading` and the lines use the raw spread, the implement phase's stated choice.
- Wording: the [beginner reader report](../reports/17-beginner-reader.md) (its absolute worktree paths written repo-relative). Fixed in `segments_best_level.py`: a Segment that ran below gets its interval's ends turned positive, on the size's scale (stop 1); numbers keep at least one decimal, so a wide interval no longer rounds the size onto its end (stop 2); the opening is "site = north ran best" with no "By site," before a name that already holds the column (stop 4); a Segment tied for best "wasn't/weren't shown to run worse than it", the guide's wording, in the line and `report_lines_of`'s docstring, in place of "ran no differently from it"; with no `better` the reference is "one with as many rows as any", true on a tie (stop 6); `level` is "the confidence level `level` (such as 0.95, not a level of a column)" (stop 8); `adjusted_spread` names the Target's explanatory model (stop 10); the mismatch line reads "The best Segment by site, X, isn't the most consistent one, Y: the pair is worth investigating." (stop 12). Left for the user: a noun and the worse side after "the best Segment's" (stop 3; the tests phase pins "best Segment's (" ); the four readings and spreads in the Report's lines (stop 5); a best named where every Segment ties; `tied_for_best`/`difference_from_best` names with no `better` (stop 7); a warning naming Segments folded into "Other" (stop 11). Stop 9 and 13 left as they are (explained in place; 13 isn't user-facing, answered in review).
