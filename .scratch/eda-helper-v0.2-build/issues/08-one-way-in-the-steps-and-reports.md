# One way in the steps and Workflow Reports

Type: task
Status: resolved
Blocked by: 01, 02

## What to build

Every one-way row of ticket 02's table, as ticket 05 lists them, applied to the four steps
modules and the four Workflow Reports, and:

- the two `iterrows` in `steps_effects.py` and `steps_periods.py` made whole-table operations
  (D04 Q3);
- `steps_periods`' hand-built Artifact ids (`f"table:grid-..."` and four more) through
  `artifacts.artifact_id_of`;
- these files' dicts: a dict that holds a Run file section, Artifact data or a Checkpoint is
  JSON and stays a dict; one built as a record and never written as JSON becomes a record in
  the one spelling (research 02 counts 124 `dict[str, object]` hints here, most of them JSON).

## Files

- `eda_helper/steps_prepare.py`, `steps_explore.py`, `steps_periods.py`, `steps_effects.py`,
  `report_prepare.py`, `report_explore.py`, `report_periods.py`, `report_effects.py`
- each file's `tests/toolbox/test_<file>.py`

## Implements

D03 Q9, Q10 and the rows it left to the most common spelling; D04 Q3 (the fixes); D02's
findings for these files.

## Done when

- As ticket 05: Reports unchanged but for number formatting, each change listed; the beginner
  reader reads a sample of changed sentences; the Definition of done; nothing that ships names
  a planning record.

## Comments

**Seams tested (tdd).** Each seam below is a test, written to fail first.

- `test_steps_periods.py` holds two parametrized tests over the eight modules:
  - `..._each_record_..._is_frozen_and_built_by_keyword`;
  - `..._write_numbers_ids_and_text_one_way`, an AST read that finds:
    - a format spec in an f-string (a date's `%Y-%m-%d` excepted);
    - an id made by hand (an f-string opening `table:`, `graph:`, `test:` or `check:`);
    - text joined with `+`.

  On the eight files at `8c3b198` the AST read finds 147 hits; after this ticket, none.
- Then one test per behaviour moved off a row loop or a dict:
  - `steps_periods`:
    - two searches named alike take their date columns, and the searches given are left as
      they were (`_with_unique_stems` builds new searches with `replace`);
    - a Lead's misses are written by `number_text` ("1,235", "0.1235");
    - the test ledger entry of each ranked group reads its row. That was the `iterrows`,
      now a `.loc` with `to_dict("records")`.
  - `steps_effects`:
    - each earlier estimate is read as a row, the last one for a key kept. That was the
      other `iterrows`.
    - a graph's check id is `check:causal-graph-12`, and node effects' id goes through
      `artifact_id_of`.
  - `steps_explore`:
    - the declared family is made from the grid's result, which is left as it was;
    - a miss is written in the Target's units by `number_text`;
    - each part's score details are named from one table, `SCORE_DETAIL_IDS`.
  - `steps_prepare`:
    - a Batch's Artifact id is `artifact_id_of`'s ("(2024)" gives `test:raw-profile-2024`);
    - a was_missing Proposal writes its counts and share by `number_text`.
  - The Reports:
    - prepare's card writes its skew by `number_text`;
    - explore's "what it read" writes years and rows by `number_text`;
    - periods reads a week beyond the limits from its flags by the rule's whole name, with
      no row loop.

**What changed, by row of the one-way table.**
- **Records.** Each private record is `@dataclass(frozen=True, kw_only=True)`:
  - `steps_periods`' `_Dataset` and `_Misses`;
  - `steps_effects`' `_Read` and `_Units`;
  - `steps_explore`'s `_View` and `_PartRows`;
  - `report_explore`'s `_View` and `report_effects`' `_Read`.

  Two are new:
  - `steps_prepare._SourceRead` replaces the `noted` dict of rows and columns, which was
    never written as JSON;
  - `steps_explore.ScoreDetailIds` replaces the prefix by which explore's step and Report
    each built the score-detail ids.

  Where these files wrote to a record of `records.py`, `period_search` or `period_tests`,
  they now build a new one with `replace` or extend its list. Ticket 03 freezes the first,
  and ticket 06 the other two. That covers `obj.list += ...`, `proposal.x = ...` and
  `_holm_column`, which wrote a column into the grid's table and is now `_with_holm`, which
  returns a copy.
- **Dicts that stay dicts.** I read the 124 `dict[str, object]` hints. These stay dicts,
  since each is JSON or a row of an Artifact's data:
  - a Run file section;
  - an Artifact's data, and a summary or dated row read from one (`EarlierEstimates`
    names node effects' rows, which are such rows);
  - a Checkpoint row;
  - a Proposal's `value`.

  `noted` was the one dict built as a record and never written. The other changes are
  `_Read` and `_Units`, which were already dataclasses and are now frozen.
- **Ids.** Every Artifact id these files build goes through `artifacts.artifact_id_of`:
  - `steps_periods`' grid, recurring test, day groups, Segment and control-chart ids;
  - `report_periods`' 21 ids;
  - prepare's per-Batch ids;
  - prepare's Report figure ids;
  - effects' node-effects, confirmation, graph and check ids.

  A graph version's ids share two prefixes, `steps_effects.GRAPH_CHECK_ID` and
  `DRAWN_GRAPH_ID` ("check:causal-graph", "graph:causal-graph"). Each id is
  `artifact_id_of(prefix, the version's number)`, the number being what follows
  `GRAPH_VERSION_STEM`.
- **Fixed names.** `report_periods` takes `LINEAGE_FILE` from `paths`.
- **Numbers.** Every number a person reads goes through `text.number_text`; see the list
  below.
- **Text.** Every join of text by `+` is an f-string, or a `"\n".join`.
- **Row loops.** The two `iterrows` are gone. These comprehensions over a column are now
  whole-column operations:
  - `report_explore`'s unranked Segments;
  - the `_data_names` of explore and periods;
  - `report_effects`' units.

  `report_periods._beyond_the_limits` was a comprehension over the flagged column. It is
  now `str.contains` on the rule's whole name, between spaces or the ends.

**Report changes: number formatting only.** I ran the end-to-end Workflows at `8c3b198` and
after, and diffed each of the five Reports by its shown text. Besides run times and memory
in the run-times table, every line that changed is a number written by `number_text`:

- **Shares** now take 4 significant figures where they took `.0%` or `.1%`:
  - the Split's held-out share, "29%" to "29.24% of the Training part's rows";
  - a was_missing share, "1.9%" to "1.935%";
  - effects' drop-out share, "0.0%" to "0%" and "5.0%" to "4.97%";
  - an edge's against-time share.
- **Statistics** now take 4 significant figures where they took `.2f`, `.3f`, `.3g`, `.1f`
  or `,.2f`:
  - prepare's skew and Q–Q correlation, "0.87" to "0.8712" and "0.952" to "0.9524";
  - effects' edge strength and interval, "0.729, 95% CI 0.722 to 0.735" to "0.7288, 95% CI
    0.7222 to 0.7353", and the threshold;
  - a Lead's misses, "396.80 … 206.64" to "396.8 … 206.6";
  - explore's miss in the Target's units, "912 … 199" to "911.7 … 198.7";
  - explore's Confirmation claims, "median error 95.2 (95% interval 94.1 to 96.3)" to
    "95.24 (94.09 to 96.33)";
  - the named-test claim;
  - years of history, "2.0 years" to "2.001 years".
- **The fits' parameters and skew.** `.4g` becomes `number_text`. The digits are the same
  below 1,000, but a minus is now the true minus ("-0.101" to "−0.1009"), and 1,000 or more
  is written whole ("size 1.252e+07" to "size 12,520,006").
- **Counts** gain commas:
  - the Types form's distinct-count band, "1000 or more" to "1,000 or more";
  - periods' weeks beyond the limits.
- **Ids are unchanged, but for one edge.** A Batch name made only of characters
  `id_name_of` strips used to leave `test:raw-profile-`. It now gives `test:raw-profile`,
  since `artifact_id_of` skips the empty part. No Batch name in the repo is like this.
- The percent band columns (`5%` … `95%`) are unchanged.

No other wording changed. The end-to-end report checks pass on the after run.

**Code review (fixed point `8c3b198`).** Both axes ran as `review-standards` and
`review-spec` on Sonnet.

- **Fixed:**
  - Two helpers built a graph version's id, each with its own prefix spelled out. I first
    made them one public `graph_version_id_of` in `steps_effects`. That failed
    `test_workflows`, which holds that a steps file defines no public function but its
    steps. A Report imports only constants from its steps file, never a function. So the
    prefixes are now the constants `GRAPH_CHECK_ID` and `DRAWN_GRAPH_ID`. They are written
    as plain strings, since the one-way test refuses an f-string that opens with `check:`,
    even in a constant. Each module keeps a one-line private helper that calls
    `artifact_id_of(prefix, number)`: `steps_effects._graph_check_id_of`, and
    `report_effects._graph_version_id_of`.
  - `_with_unique_stems` was a comprehension holding a conditional `replace`. It is now a
    loop.
  - The score-detail ids were a dict of dicts. They are now the `ScoreDetailIds` record.
- **Answered:**
  - *An f-string spanning a call* (`f"…" f"{number_text(x)}…"`): these are parts of one
    implicitly concatenated f-string, the spelling that replaces `+`.
  - *`StepResult` isn't frozen*: it is `records.py`'s, which is ticket 03's. This ticket
    only stopped writing to it in place.
  - *`EarlierEstimates` is a dict*: its rows are an Artifact's data rows, which are JSON.
  - *`period_search.id_name_of_parts`, and derived graph ids
    (`.replace("table:", "graph:", 1)`)*: the first is not this ticket's file. The second
    derives an id from an id already built by `artifact_id_of`. Both are left for
    ticket 09's one-way tests to rule on.
  - *Prefix strings such as `table:control-chart-…-` aren't built by `artifact_id_of`*:
    they are prefixes the Report matches ids against, not ids.
  - *The Spec axis asked that the dict classification, the extra changes and the id edge
    case be recorded*: they are recorded above. The frozen records, `replace`, `.extend`,
    the f-strings, `LINEAGE_FILE`, `SCORE_DETAIL_IDS` and `_beyond_the_limits` are each a
    row of ticket 02's table, as ticket 05 lists them.
  - *The graph ids depend on `VERSION_PATTERN`*: `graph_version_id_of` strips
    `GRAPH_VERSION_STEM`, the same constant `next_version_name` is given. Its comment
    names `graph.VERSION_PATTERN`, which a version must match before it is read.

**Freeze check.** This was a temporary pytest plugin, not committed. It forces every
dataclass of `records.py`, `period_search` and `period_tests` frozen, as tickets 03 and 06
will, and ran the eight test files.

- In this ticket's files it found four writes in place, all in tests:
  - two in `test_report_prepare.py` (`inputs.run_file = ...`);
  - two in `test_report_explore.py` (`openings.data = ...`, `proposal.warn = ...` and a
    ledger `+=`).

  All four are now built with `dataclasses.replace`.
- The rest it found is in other tickets' files:
  - `run.py:747`, a ledger `+=`;
  - `suite_tests.py:1165`, an artifacts `+=`;
  - `period_search.py:537`;
  - `period_tests.py:605`;
  - `cleaning.py:66`.

  Those errors stop many fixtures before they reach this ticket's code, so the stage's
  merged run, with ticket 03, is the full check.

**Beginner reader.** It read fifteen pairs of changed sentences on the newest Opus. The
report is at [08-beginner-reader.md](../reports/08-beginner-reader.md).

- Its costliest stops were a sentence that shows one number at two precisions: "skew is
  0.8712 … Its skew, 0.87, is within ±1", and "0.8797 … goes from 0.880". In each, the
  second number is written by a module that isn't this ticket's:
  - `suite_transforms.py` is ticket 05's;
  - `graph_data.py` (effects' Validation strength) is ticket 06's.

  Those tickets move them onto `number_text`, so the stage's merged Reports should be read
  for this.
- The rest are `number_text`'s own rule, left for the user:
  - an interval's ends at three and four decimals ("0.608 to 0.6308");
  - "2.001 years of history";
  - "size 12,520,006" for a fitted parameter that is effectively endless;
  - "1.11e−15" for a skill that is really 0;
  - "1.935%" beside "1% or more".

**Suites.** `pytest -n 2` after the last edit: 1 failed, 3125 passed, 1 skipped.

- **The one failure** is `test_public_names.py`'s
  `test_every_python_file_of_the_toolbox_is_imported_above`, on `eda_helper/comparing.py`, a docstring-only file that nothing imports. It came with
  ticket 01's merge (`f654de9`), and the same test fails on the `8c3b198` tree, so it
  isn't this ticket's. It is for the stage's merge fix.
- **The eight files' own tests** pass with `-p no:randomly -n 4`.
- **The end-to-end report check** (`test_end_to_end.py -k
  test_each_report_passes_every_report_check --full`) passes at `8c3b198` and after. Those
  two runs are the Reports diffed above.

`--full` wasn't run whole. The ticket changes no memory, run time or step, and a Report's
size changes only by a few characters per number.

**Left for the user.**
- Whether `number_text`'s rule should change for any of the beginner reader's points:
  - years of history;
  - trailing zeros at an interval's ends;
  - a fitted parameter of 1,000 or more;
  - a float's leftover near 0.

  The rule is `text.py`'s, which is ticket 02's decision, so this ticket left it unchanged.
- **For ticket 09:**
  - `+=` that builds HTML or sentences was kept, since the table has no row for it;
  - comprehensions remain over a summary table's column of a few rows:
    - periods' spikes `points`;
    - the holm dict in `_as_declared`;
    - `dict.fromkeys(every_unit["artifact_id"])`;
  - the `steps_effects._segments_of` loop;
  - `period_search.id_name_of_parts`;
  - the derived graph ids.

## Answer

Every one-way row of ticket 02's table, as ticket 05 lists them, holds in the four steps
modules and the four Workflow Reports:

- private records are frozen, with keyword-only fields, and nothing writes to a record in
  place;
- the one dict that was a record, prepare's `noted`, is the `_SourceRead` record; every
  other dict holds JSON or an Artifact's rows;
- every Artifact id goes through `artifact_id_of`, including `steps_periods`' hand-made ids;
- every number a person reads goes through `number_text`;
- text is joined by f-strings;
- the two `iterrows`, and the comprehensions over a column, are whole-table operations.

A parametrized AST test holds the numbers, ids and joins for all eight files, and another
holds the records. The Reports changed only in number formatting, each change listed above,
and the beginner reader read a sample. Nothing that ships names a planning record.
