# One way in storage, charts, the Report shell and the Study

Type: task
Status: resolved
Blocked by: 01, 02

## What to build

Every one-way row of ticket 02's table, as ticket 05 lists them, applied to these files, and:

- **one table builder** (D03 Q10): the Test ledger (`report.py`) and the Study overview
  (`study.py`) are built by `page.data_table`, not by hand. If `data_table` lacks something
  they need, this ticket writes it in its Comments and ticket 10 (blocked by it) adds it, since
  04 owns `page.py` in this stage;
- **the row loops D04 Q3 fixes**: `read.py:299`'s `values.map(str.isspace)` and the two
  `iterrows` in `charts_findings.py`, each made a whole-column operation;
- `checkpoints.py`'s three `TypeError`s, `artifacts.py`'s eight and `lineage.py`'s three
  `ValueError`s read as refusals or bugs, as the table says; JSON written and read one way (the
  two private `_write_json`, `json.dump(handle)`);
- `charts_distributions`' private `px` and `_tick_text` and `column_types._percent` go to
  `text.number_text` where they write text a person reads.

`cleaning_template.py` is code a user copies and keeps "No abstraction to study first"; it is
left as it is.

## Files

- `eda_helper/artifacts.py`, `cache.py`, `checkpoints.py`, `clean_dataset.py`, `cleaning.py`,
  `column_types.py`, `lineage.py`, `read.py`, `charts_distributions.py`, `charts_findings.py`,
  `report.py`, `study.py`, `notebooks.py`, `example.py`, `guide.py`, `wording.py`,
  `workflows.py`
- each file's `tests/toolbox/test_<file>.py` (with `test_example_study.py`,
  `test_workflow_notebooks.py`)

## Implements

D03 Q9, Q10 and the rows it left to the most common spelling; D04 Q3 (the fixes); D02's
findings for these files.

## Done when

- `read.raw_chunks` keeps its scaling: a test doubles the rows (250,000 to 500,000) and holds
  the time to 2.5 times (`tests/toolbox/scaling.py`).
- As ticket 05: Reports unchanged but for number formatting, each change listed; the beginner
  reader reads a sample; the Definition of done; nothing that ships names a planning record.

## Comments

**Seams tested (tdd).** `read.raw_chunks`: 500,000 rows take at most 2.5 times as long as
250,000, times a shared runner's room (slow, passed with `--full`; the helper is local to
`test_read.py`, as ticket 03's `tests/toolbox/scaling.py` is written alongside this one and
can take it over). Each JSON file the Toolbox writes, through its public writer: a Checkpoint
(`save_checkpoint`), a test result's Data packet file, `lineage.json`, `profile.json` and
`columns.json` (`write_clean_dataset`), the cache's files, all one way: `ensure_ascii=False,
indent=1`, LF, read back by `json.loads`. Records frozen: the cache's three, `ColumnProfile`,
`Chart` and `Frame`, `ReportPage`. A graph's axis labels are `number_text`'s ("0", "1", never
"0.0"), and each says its own number exactly (below). A Checkpoint raises `ValueError` for each of the
three tables it can't save exactly (a column of an unsaveable dtype, labels on two levels, a
sample of text rows).

**What changed, by row.**
- *Records*: every dataclass in these files is `frozen=True, kw_only=True` (G1). The cache's
  `_Tally` and `column_types`' tallies were built by adding to them in place; each chunk now
  makes a new one (`_tally_with_chunk`, `_tally_with_strings`, `_counts_with`). The cache's
  `level_codes` dict still grows in place as levels are met, said in a comment; frozen holds
  the fields, not the dicts in them.
- *JSON*: both private `_write_json` (clean_dataset) are gone, with every `json.dump(handle)`;
  each file is written `write_text(json.dumps(v, ensure_ascii=False, indent=1),
  encoding="utf-8", newline="\n")` and read `json.loads(path.read_text(encoding="utf-8"))`.
  The Data packet's test files go from indent 2 with a closing newline to indent 1 without
  one; Checkpoints, unindented before, are indented (larger on disk for a large saved table,
  as the row asks). `notebooks.py` keeps Jupyter's own layout and closing newline, commented.
  `run.py`'s `_write_json` is ticket 03's file this stage.
- *Errors*: `checkpoints.py`'s three `TypeError`s are `ValueError`s; nothing catches them.
  `artifacts.py`'s eight and `lineage.py`'s three `ValueError`s stay: each is raised only on a
  malformed call from the Toolbox itself (an id that isn't one, a kind with no folder, a
  lineage missing its own fields), so each is a bug, never something a person can fix.
- *Strings*: `+` joins in artifacts, study, workflows and charts are f-strings; `.partial`
  names f-strings. `example.py` reads `paths.RAW_FOLDER`.
- *Row loops*: `read.py`'s `values.map(str.isspace)` is `np.strings.isspace` over each column
  whole (numpy's `StringDType`; numpy 2.1 is the floor); `charts_findings`' two `iterrows` are
  one `itertuples` (`_rows_and_units_texts`); `checkpoints._values_with_none` is
  `where(notna, None)`; `example.py`'s per-row comprehensions are `np.tile`, `Series.map(dict)`
  and `np.strings`, its files byte for byte as before.
- *Numbers*: every number a person reads in these files goes through `text.number_text`
  (`page.number_text` callers import it from `text`; `charts_distributions.MINUS` is
  `text.MINUS`). `_tick_text` and `_step_of` are gone. `px` stays: it writes SVG coordinates,
  never text a person reads (said in its docstring). `_percent` stays as the one place a
  Proposal's share is rounded down to a tenth (so 99.96% never reads 100%), written by
  `number_text`.

**Report changes, number formatting only.** Integers (every `n =`, count and row count) read
as before. What a user sees change:
- graph axis labels drop trailing zeros and no longer share one count of decimals: "0.0, 0.5,
  1.0" reads "0, 0.5, 1";
- a level's share and the Q-Q chart's percent: "50.0%" reads "50%" ("33.3%" as before);
- the Q-Q correlation to four significant figures: "0.9900" reads "0.99";
- the heatmap's values, rounded to two places, drop trailing zeros: "+0.40" reads "+0.4"; its
  key "0.00–0.14" reads "0–0.14";
- the size warning: "12.0 MiB" reads "12 MiB";
- a Proposal's share: "99.0% of its 1,000 values" reads "99% of its 1,000 values".
The Report's sentences are otherwise unchanged; the suite's expected Report texts all hold.

**Axis labels, after the beginner reader.** `number_text` writes numbers past 1,000 whole and
others to four significant figures, so with `_tick_text` gone a fine step was rounded away
(1000.5 to 1002 by halves read "1,000, 1,001, 1,002, 1,002"). `_label_step` now keeps the
labels' step no finer than `number_text` writes the largest label (at least 1 past 1,000, at
least the fourth significant figure below; a 2.5 step at that place becomes 5), for
`nice_range` and the axes' `_ticks_of` both. Left: a range narrower than that step (1000.1 to
1000.6) has no round number inside it, so its axis goes unlabelled, where every label would
read "1,000". A step-aware form of `number_text` would label it; that is `text.py`'s owner's
call.

**For ticket 10: what `page.data_table` lacks.** The Test ledger is still built by hand in
`report.py` (`_ledger_html`), as `data_table` can't make it: its cells are HTML (a guide link,
a Lineage link, the adjusted p's markup), not text to escape; a row carries a class
(`ledger-row numbers` for the n check); cells carry classes (`n`, `method`); the table carries
`class="ledger"`. `data_table` needs cells that may be given as HTML, a class per row, a class
per column, and a table class. The Study overview's table is no longer in `study.py`: ticket
01 moved it into `run.py` (ticket 03's this stage), and its Reads cell holds a `<br>`, so it
needs the HTML cells too. Ticket 09's test that only `page.py` writes `<table` fails on both
until ticket 10 converts them.

**For ticket 09.** `example.py`'s three format comprehensions over `rng` draws (`.1f`, `.2f`,
`$,.2f`, its messy CSV's text) are left: no whole-column formatter writes those, and they are
the example data's own text, not a number a person reads in a Report. `cache._codes` loops over
a column's distinct values (a row's worth for an identifier) and was left as the reviewer's.

**For CHANGES.md.** Graphs' axis labels, percents, the Q-Q correlation and the heatmap's values
are written as every other number in a Report is (no trailing zeros: "0.5, 1, 1.5", "50%",
"+0.4"), and an axis's labels are never rounded into each other. A Proposal writes "99%", not
"99.0%". The Data packet's test files and Checkpoints are indented one space; Checkpoints keep a
text column's missing values as null.

**Code review** (fixed point 8c3b198, `review-standards` and `review-spec` on sonnet).
- Standards, fixed: `_measure_value_text`'s docstring ("to two decimals" became "rounded to two
  decimals and written as any number is"); a redundant f-string in `_count_range_text`; the
  order id built in two named steps.
- Standards, answered: one `write_json` helper instead of the two-line write in each file —
  the row fixes the spelling and the ticket removes the private writers, so each file writes
  it; the two `number_text(round(100 * x, 1))%` are two charts' own percents, too small for a
  helper; the rebuilt `_Tally` fields and `_number_readings`' tuples follow from G1's frozen
  records; `_shift_with`, `_counts_with`, `failed_so_far` say what they hold read in place;
  `report._methods_html`'s `f"{opened}"` is one piece of one string; copying `by_value` happens
  once a chunk, bounded by distinct values.
- Spec, answered: the ledger and the overview, the `ValueError`s, `px` and `_percent`, the
  Data packet's bytes, and the scaling helper are each in the sections above. The tallies'
  rewrite is G1's frozen records; `column_types`' and the cache's tests hold their results
  unchanged. `StringDType` on an object column turns NaN and None into "nan" and "None",
  neither whitespace, and `isin(MISSING_VALUES)` reads the column as it was; `read`'s tests
  hold missing values. `_values_with_none` now writes None for the `str` dtype's NaN as well as
  `pd.NA` (valid JSON, read back as missing; it wrote a bare `NaN` before). Every
  `ReportPage(...)` call names its fields.

**Beginner reader** (graphs' and Proposals' numbers changed):
[07-beginner-reader.md](../reports/07-beginner-reader.md). Stop 1 (labels rounded into each
other) is fixed as above; stop 7 (`_p_text`'s "exactly") fixed. Stops 2 to 5 and 8 are
`number_text`'s own rule, left for the user: "1" for a correlation of 0.99996, "0.05" for
0.049996, "1.2e−05" with a true minus that a spreadsheet won't read as a number, "1000" with
no comma when 999.95 rounds up, and half-to-even rounding ("1,234.5" reads "1,234").

**Suites.** After the last edit, `-n 2`: 3111 passed, 1 skipped, 1 failed. The failure is
`test_public_names.py::test_every_python_file_of_the_toolbox_is_imported_above` on
`comparing.py`, the stub ticket 01 registered, which nothing imports yet; it fails the same way
at 8c3b198 (run in a throwaway worktree there), and neither file is this ticket's. The
scaling test (slow) passed alone with `--full`. No other `--full` run: the ticket changes no
memory, Report size or whole Workflow's run beyond the number formats above.

**Left for the user.** `number_text`'s rough edges above (stops 2 to 5, 8), the unlabelled
narrow axis, ticket 10's `data_table` additions before 09's `<table` test can pass, and
`comparing.py`'s failing import test (its owner's, this stage).

## Answer

These files now follow the one-way table: frozen keyword records, JSON written and read one
way (both private `_write_json` gone), f-strings for joins, `RAW_FOLDER` from `paths`, and
every number a person reads through `text.number_text`, with the graphs' labels stepped so
each says its own number. `read.py`'s `str.isspace` map, `charts_findings`' two `iterrows` and
`example.py`'s row comprehensions are whole-column operations, and `read.raw_chunks` keeps its
scaling (2.5 times for twice the rows). `checkpoints`' `TypeError`s are `ValueError`s;
`artifacts`' and `lineage`'s stay as bugs. The Test ledger stays hand-built until ticket 10
gives `page.data_table` HTML cells, row, column and table classes; the Study overview is in
`run.py`. Report changes, number formats only, are listed in Comments.
