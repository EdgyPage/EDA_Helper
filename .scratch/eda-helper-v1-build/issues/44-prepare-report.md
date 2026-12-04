# prepare's Report

Type: task
Status: resolved
Blocked by: 23, 38, 40

## What to build

The Report function ticket 01 stubbed in `eda_helper/report_prepare.py`, built in ticket 38's
shell: one card per column, those needing a Decision first, each with its proposed against
decided type, parse failures with examples, missing values by marker, distinct count, the whole
distribution or top levels with "other" (ticket 23), and its Lineage so far; each Proposal inline
with its evidence and Decision; the Split's parts with their sizes per Segment, its match checks,
buffers' cost and the sentence on what the Confirmation score means; the Types form; rows dropped
at each step and why.

## Files

- `eda_helper/report_prepare.py`
- `tests/toolbox/test_report_prepare.py`

## Implements

v1-15 Q56 (one card per column, Decisions first, and its contents); v1-14 Q99 (Proposals
read-only with evidence, id and Decision); v1-14 Q88-Q91 and v1-26 (what the Split's part of the
Report says); v1-13 Q49 (always shown); v1-18 (the Article).

## Done when

- Tests hold, on a Report from ticket 40's steps over synthetic Raw data: `report_checks.py`
  passes; the cards needing a Decision come first; each failure example is escaped; the Split's
  sentence matches its shape.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The Report is what a user
  sees: the beginner reader reads it.

## Answer

Done, 2026-12-04, with `tdd` (the tests were red on the stub, then green). There are 24 tests in
`tests/toolbox/test_report_prepare.py`: most read the Report of one prepare run of the example
Study (`eh.example_study`, orders.zip, the Split by order_date, one combination, billing_date
decided by hand), written by the runner as a person runs it; two run small synthetic Raw data
of their own (a value built to break a page; a Split with no date).

- **`prepare_report(inputs)`** builds the page in ticket 38's shell, with five sections: the
  Raw data (each source's rows, `profile:raw-data` and each Cleaning script's table), one card
  per column, the Types form whole, the transforms, and the Split.
- **The cards** come in three groups: a Proposal still open (no Decision, or a stale one),
  then one that warns or refuses (`run.accept_all()` doesn't answer it), then the rest in the
  data's order, each needing group flagged. A card shows:
  - the proposed and decided type, with the value a "change" Decision set;
  - the rows NULL or empty, read as missing through each marker and present that didn't read,
    added up;
  - the values that didn't read, with their counts;
  - the distinct count (to the profile's cap) and the first different values;
  - a category's level counts, drawn with ticket 23's `level_counts_chart` from
    `profile:columns`: its 10 levels with the most rows, then the whole rest as Other, so the
    bars sum to the values present;
  - a number's skew and Q–Q line or a date's span;
  - each Proposal on the column, inline;
  - a link to its Lineage, or "Dropped".
- **The Split:** a lead-in, then the Confirmation sentence (cut from the Split Proposal's
  evidence; a ValueError if its wording moves), the paragraph on the parts and the left-out
  rows, the Proposal with the buffers' cost, and the coverage, checks and merges. A table over
  30 rows is collapsed, never cut.
- **Lineage:** every Clean dataset column, `part` and `split_left_out` among them, built as
  the runner builds `lineage.json`; a test holds the two equal.
- **Rows dropped:** reading and the export, each dropping none, and why.
- **Checks:** `report_checks.problems_in_report` passes, at 228 KB on the example Study
  (G9: under 5 MB); every failure example is escaped.
- **Beginner reader:** [report](../reports/44-beginner-reader.md).

## Comments

- **From build 38 (the Report shell, `fef9fa3`):** Lineage evidence from the prepare run's own packet shows as plain id text, since only this run's Artifacts are linked.

- **From build 40 (prepare steps, `3fc6145`):** the Report reads `profile:raw-data` (with `-<folder>` per Split folder), `table:cleaning-scripts`, `table:types-form`, `profile:columns`, `table:column-summary`, the transform tables and `table:split-coverage`, `-checks` and `-merges`.

**Readings this ticket took (confirm or correct).**
- **A number's or a date's whole distribution isn't drawn.** A Report computes nothing, and
  no prepare Artifact holds a histogram, so a number card shows its skew and Q–Q line
  (`table:power-transforms`) and a date card its span (`table:date-columns`). A test holds
  that distance_km's card has no graph. See 40 below.
- **"Needing a Decision first"** means a Proposal open or stale, then one that warns or
  refuses; a column whose Proposals were all accepted in bulk is not flagged.
- **A category's level chart** is drawn from `profile:columns`, the graph's data that file:
  `level_counts_chart` takes one code per row, so the counts are repeated into codes for it.
- **The Clean dataset's name** comes from the export's Study item, or, from a Checkpoint,
  from the newest `clean-*` folder whose Run file copy matches this run's.

**For other tickets.**
- **06 (lineage):** move the run's Lineage into one public function the runner and the Report
  both call. `report_prepare._run_lineage_of` follows `run._run_lineage_of` by hand; a test
  holds the two equal on the example.
- **23 (distribution graphs):** let `level_counts_chart` take counts per level, and the
  rows with no value, rather than a code per row. The Report repeats the profile's counts
  into an int32 array (4 bytes a row: 200 MB at 50 million rows), and rewrites the chart's
  caption with `dataclasses.replace`.
- **37 (runner):** a public path for a Run's folder; the tests reach `run._folder`.
- **38 (Report shell):**
  - In a prepare Report the Summary's paragraph on Primary, Exploratory and greyed claims
    comes before "This run makes no claim.", which is then said twice.
  - A reason ending in "." gets a second period.
  - The run-times caption says "for each Target" in a Report with none.
  - The Methods appendix reads "Source checked: no." and "Black Belt An Idea".
  - The Lineage table's "Predictor" heading covers `part` and `split_left_out`.
  - `links_of` needs the Clean dataset's columns before the links exist, so the Report reads
    the profile once on its own.
- **40 (prepare steps):**
  - Add a graph Artifact per number and date column, or histogram bins in `profile:columns`,
    so the Report can draw the whole distribution.
  - Give the Split's Confirmation sentence its own field (such as
    `change["confirmation_sentence"]`). The Report cuts it from the evidence at
    `AFTER_THE_SENTENCE`.
  - Give the Confirmation sentence a size, and don't repeat it as the evidence.
  - Wording the beginner reader stopped on:
    - "blocked_season";
    - "the balance rule", which doesn't say which check failed (split-checks doesn't mark the
      row);
    - "with 1 distinct values";
    - the Box–Cox Proposal's "it";
    - the power-transforms caption;
    - the seed printed with separators;
    - "standard_inside".
- **25 (Statistics guide):** the Split entry's figures come from one synthetic business with
  no count of trials, and "much worse" and "almost every" carry no size.
- **New file outside Files:** `.scratch/eda-helper-v1-build/reports/44-beginner-reader.md`,
  the report the Definition of done links.

**For the user.**
- Should prepare's steps emit graph data for number and date columns (40 above), so a card
  can draw the whole distribution, as v1-15 Q56 asks? Until then, the Report shows the skew
  and the date span.

**Code review** (2026-12-04, the change uncommitted; `review-standards` and `review-spec` on
Sonnet).

Standards axis, fixed:
- One `_sources_of` replaces the loop over sources that was written three times.
- `_is_dropped` uses `GOING_AHEAD`, as the steps do.
- `_order_of` checks `stale`.
- Three group lists replace the tuple sort.
- `_clean_dataset_name` no longer uses its loop as a `next`; it picks the newest match by
  version, as its docstring says.
- No backslash continuation.
- `_data_names` no longer shadows a name; it uses `append`, and its docstring says that empty
  names are left out.
- The date strings are escaped.
- `_table_row` is renamed `_row_for_column`.
- `_levels_not_drawn` is gone.
- The tests' lambdas are named helpers, and each `re.search(...).group()` asserts its match.
- A test holds the Report's Lineage equal to `lineage.json`.

Standards axis, answered and left:
- **`dict[str, object]` profiles:** the profile is JSON read back from the packet, and
  `_profiles` says so.
- **`run._folder` in tests:** this is a hand-on to 37.
- **`run_lineage_of`, the Confirmation sentence's cut, counts to codes and `links_of`:** these
  are hand-ons, above.

Spec axis, fixed:
- The supplier chart's Other bar is the whole tail: "Other (140 levels)", with the bars
  summing to 50,183 (test).
- The warned flag no longer says "asked for your reason".
- A test covers a stale Decision.
- The Confirmation sentence is tested to be one sentence.

Spec axis, answered:
- **Number and date distributions:** these are recorded above, with a hand-on to 40 and a
  question for the user.
- **Branches untested:**
  - the forward-by-whole-years and `hold_out_units` shapes of the sentence, which are
    `split.py`'s (ticket 12's tests);
  - a Cleaning script's table;
  - the per-folder Raw data;
  - the "no transform" line;
  - a "strip" link;
  - an ordinal's changed order.

  The honesty checks pass on both shapes this ticket runs. A test for each branch would need
  its own prepare run (about a minute each), so they are left untested and named here.
