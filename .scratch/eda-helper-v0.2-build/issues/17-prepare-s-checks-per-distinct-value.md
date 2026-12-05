# prepare's checks once per distinct value

Type: task
Status: resolved
Blocked by: 10, 13

## What to build

D09 Q5: prepare's string checks run on each column's distinct values, and the results map
back by the codes, so a column of a million rows and 3,000 levels does 3,000 checks (today about
40 million Python calls per string method, `column_types.py`, 412 s at size, research 08).
Where a column has nearly as many levels as rows (an id), the checks run on a 200,000-row
sample, as types are proposed from one already, and the Types form says so.

## Files

- `eda_helper/column_types.py`, `eda_helper/steps_prepare.py`, `eda_helper/report_prepare.py`
  (the Types form's sentence)
- `tests/toolbox/test_column_types.py`, `test_steps_prepare.py`, `test_report_prepare.py`

## Implements

D09 Q5, Q7; D02's row loops (`column_types.py:328-414`).

## Done when

- Every type Proposal on the example, and on a synthetic id column, is unchanged.
- Scaling tests (D09 Q7): profiling doubling the rows (250,000 to 500,000), and doubling the
  distinct values, each at most 2.5 times as long.
- The Types form's sentence is what a user sees: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

**Built** (2026-12-05). `column_profiles` now counts each column's distinct values as the
chunks come (`value_counts(sort=False)`, so first-seen order), and checks them once, after the
last chunk, each weighted by its count: the old per-chunk tally's body is
`_tally_with_values`, given distinct values and counts in place of every string. NULL, empty
and whitespace-only are found whole-column (numpy `StringDType` with `np.strings.strip` and
`upper`), with no Python call per value. A column holds at most `MOST_LEVELS_HELD` (20,000)
distinct values; past that it is checked on its first rows only, up to its `SAMPLE_VALUES`
(200,000)th value present. The cut is by row, splitting a chunk after the row that holds that
value, so the rows checked are the same whatever the chunk size. A column that passes 20,000
only after those rows takes a snapshot tally from its counts at that row. The new field
`ColumnProfile.rows_checked` holds how many rows were checked; `rows` stays every row read, and
`rows_checked = missing + markers + parsed + failed`. `rows_checked` is in `profile.json`, the
Types form and the column summary; `missing_share` and the was_missing Proposal are now out of
`rows_checked`. Time zones are counted in first-seen order (`groupby(sort=False)`), where they
were sorted within each chunk.

Why the first rows, not a random 200,000: the pass is one streaming read and doesn't know the
row count until it ends, and a spread-out sample would hold up to 200,000 strings per column
through the whole read. The ticket's "as types are proposed from one already" has no type
sample to share: the 200,000-row sample in the code is the transforms' seeded random one
(`cache.stated_sample`), drawn from the column cache after types are decided. Left for the user,
below.

**Seams tested (tdd).** Each distinct value checked once (301 checks for 30 chunks of the same
300 levels); checking once gives the same profile as the old per-chunk path
(`MOST_LEVELS_HELD = 0`) on all nine types and the messy columns; the example's Proposals equal
the old path's; a sampled numeric column (2,300 of 6,409 rows, its evidence and the Types form
sentence); no sentence where every row is checked; the cut at the same row for chunks of 300,
1,700 and 5,000; a column empty at first; a column that passes the cap after its rows checked; a
sampled category and missing markers say so; an identifier's Proposals the same from its first
rows as from every row (order_id, reference, customer_id); the was_missing evidence and column
summary of a sampled column; the Report's Types form and card. Slow: doubling rows (250,000 to
500,000) and doubling levels (3,000 to 6,000) each at most 2.5 times as long.

Done-when checks, by script against the 6cbe49e module: every Proposal identical on the
example's orders and both staffing files, and on synthetic data of 150,000 rows.

**Times.** Profiling 7 columns in chunks of 10,000: at 6cbe49e 5.70 s at 250,000 rows and 13.73
s at 500,000; now 4.44 s and 6.13 s, and 5.90 s at 500,000 rows with 6,000 levels. `pytest -n
4`: 10 min 10 s (other builders sharing the machine). `pytest --full -n 4`: passed, 1 skipped (SciPy's own Games-Howell below 1.16), in 10 min
31 s; the memory test's whole-run peaks are left to CI's Linux runs, as on every Windows run.

**Code review** (fixed point 6cbe49e; `review-standards` and `review-spec` on sonnet).
- Standards, fixed: `_read_piece`'s defaults restructured; `_no_levels` renamed
  `_no_value_counted`; `_ColumnRead`'s docstring rewritten; the double `sample != ""` check in
  `_was_missing_proposals` made one; `int()` casts in `_sampled_sentence`; the two sentences'
  shared words made one function, `_first_rows_words`.
- Standards, answered: `sample_sentence(column, rows_checked, rows)` takes ints, not a
  `ColumnProfile`, because `report_prepare` holds profiles as `profile.json` dicts. The name
  `MOST_LEVELS_HELD` stays: "level" is the module's word for a distinct value (`top_levels`),
  and no glossary word competes. `_read_piece`'s branches are each one case of the cut (inside
  the rows checked, after them, or past the cap), each tested. `CHANGES.md` is 47's; the notes
  are below.
- Spec, fixed: `rows_checked` added to the Types form (the form "says so" in its own table, not
  only in the Report's sentence).
- Spec, answered: the cap is absolute (20,000), not a share of rows, because it bounds memory
  and the row count isn't known until the read ends. First rows, not random: above. `np.strings`
  needs numpy 2.0 or later; the floor is 2.1.3 and CI's minimum job runs it. `rows_checked`'s
  reach into the column summary and was_missing is what keeps their shares honest, not scope
  creep.

**Beginner reader:** [../reports/17-beginner-reader.md](../reports/17-beginner-reader.md).
Fixed: "sample" dropped for "only its first N of M rows were checked ... the top of the data
rather than a random sample" (stops 2, 3 and claim 3); "distinct" throughout the new words (4);
"Every count here" now "The counts that follow are of those rows", and the sentence says a later
value that doesn't read becomes missing, recorded in the Lineage (5, claim 2); the Types form's
sentence says "its line in this form describes those rows" (3); both captions say "how many
rows were checked" and "missing, of the rows checked" (7, 9); the module docstring defines
"checked" and names measurements as the common case, and drops "saves nothing" (10, claim 5);
`ColumnProfile` says every other field, the distinct counts included, is of the rows checked
(11); the sentence now opens every sampled column's type evidence but an identifier's, and its
missing-marker evidence (12, claim 1). Answered: stop 1, "value present" (the sample's unit) and
"values" (present and not a marker) are the module's two existing words, and the marker count
is beside them; stop 6, each Proposal is read alone in the Decisions table and by Copilot, so
each says it; claim 4, the was_missing evidence opens with the sentence. For the user: stop 8.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| Why a column's counts are of its first rows only, in a sentence | `column_types.sample_sentence` (17) |
| The Types form's sentence naming the columns checked on their first rows | `column_types.sampled_columns_sentence` (17) |

**For CHANGES.md (47).** prepare checks each distinct value once, so profiling a million rows
takes a fraction of its time; a column with more than 20,000 distinct values is checked on its
first rows only, up to its 200,000th value present, and its card, Proposals and the Types form
say so. New `rows_checked` in `profile.json`, the Types form and the column summary; the column
summary's `missing_share` and the was_missing Proposal are of the rows checked. Time zones are
listed in the order first seen.

**Files outside Files:** none.

**Left for the user.**
1. First rows against random: a file sorted by date or site gives a first-rows check one period
   or site. Random would need a second read or 200,000 held strings per column.
2. The 20,000 cap (memory against how many columns are checked on every row; most measurements
   to two decimals pass it in a big file).
3. Stop 8: add `rows` (or a yes/no column) to the Types form, so a pasted form shows which
   columns were cut short without the Report's sentence.
