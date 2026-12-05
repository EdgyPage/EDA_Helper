# One way in the suite tables

Type: task
Status: resolved
Blocked by: 01, 02

## What to build

Every one-way row of ticket 02's table, applied to the five suite tables, with no change to
any result:

- records in the one spelling (G1), and a dict that is never written to or read from JSON
  made a record; a record that was filled after it was built is built once;
- `raise ValueError` only for a bug, `refuse` for anything a person can fix;
- every number in text a person reads (refusals, Proposals, captions, sentences) through
  `text.number_text` (research 02 counts about 80 format specs in these files);
- Unit codes only through `intervals.unit_codes_of` (`suite_models._codes_of` goes);
- Artifact ids only through `artifacts.artifact_id_of` (`suite_tests.py:1131` builds one by
  hand);
- the most common spelling for JSON, randomness and the rest, as the table says.

## Files

- `eda_helper/suite_tests.py`, `suite_models.py`, `suite_transforms.py`,
  `suite_distributions.py`, `suite_control_charts.py`
- `tests/toolbox/test_suite_tests.py`, `test_suite_models.py`, `test_suite_models_more.py`,
  `test_suite_transforms.py`, `test_suite_distributions.py`, `test_suite_control_charts.py`

## Implements

D03 Q9, Q10 and the rows it left to the most common spelling; D02's findings for these files.

## Done when

- Every Workflow's Report on the example is unchanged but for number formatting that
  `text.number_text` writes differently, each such change listed in the Comments.
- Wording a user reads changed (numbers in refusals and sentences): the beginner reader reads
  a sample of the changed messages.
- The Definition of done; nothing that ships names a planning record.

## Comments

**Seams tested (tdd), all red first.** Each of the five test files gains
`test_every_record_here_is_frozen_and_built_by_name` (every `@dataclass` of its module spelled
`frozen=True, kw_only=True`) and `test_no_number_here_is_written_by_a_format_spec` (an AST
walk of its module's f-strings: no format spec, but `suite_transforms`' `%Y-%m-%d` date
specs). Beside them, one sentence per module written as `number_text` writes it: a test's
caption (p-value and rows), a model check's reason (the bend check), the control charts' low
mean-count note, a skew left as it is; the ranking table's id is
`artifact_id_of("table:tests-ranked", "order value")`; a Pair's units and a number Unit key's
`ModelRows.units` are `intervals.unit_codes_of`'s numbering (keys out of order, with NaNs).
`test_each_opening_of_the_confirmation_part_is_counted_for_the_report` goes with the field it
tested (below). 17 tests added, 1 removed.

**What changed.**
- Records: every `@dataclass(kw_only=True)` in the five files is now
  `@dataclass(frozen=True, kw_only=True)`. Those filled after they were built are built once:
  `suite_tests.Pair` (`_set_values`, `_set_groups`, `_why_untestable` and `_set_units` become
  `pair_of` dispatching to `_two_columns_pair_of` or `_groups_pair_of`, with the reasons and
  the Unit reading as functions that return values, `_table_of` taking the two columns);
  `suite_models.FittedModel` of the shallow tree and of log-OLS (built with their tree, split
  pairs and coefficients rather than set after); `grid_of`'s `StepResult`, built once from
  its three lists. `ModelRows.confirmation_openings` is gone: nothing read it, as the runner
  counts openings itself in the run record (`run.py`'s `CONFIRMATION_STEP`), and with it the
  last write to a built record.
- Numbers: every format spec in text a person reads, about 90 of them, is now `number_text`
  (refusals, notes, captions, check reasons, Proposal reasons, test sentences, the tree's
  split and prediction labels, the "Yeo–Johnson λ" name). `suite_transforms._rows_counted`
  goes for `wording.count_of`. Seeds and dates stay as written: a seed is a sample's name,
  not a quantity (`_sample_text`'s docstring says so), and `%Y-%m-%d` is a date's form.
- Unit codes: `suite_models._codes_of` is gone; `model_rows_of` takes a category key's codes
  (or a number key's values) through `unit_codes_of`. `suite_tests.pair_of` does the same,
  `_unit_key_numbers_of` now only reading the key as pandas holds it, and
  `_repeated_units_notes` counts with `np.bincount` on those codes in place of a second
  `np.unique`.
- Ids: the ranking table's id is `artifact_id_of("table:tests-ranked", target)`.
- Strings: `_greyed_reason`'s `+` joining is an f-string.

**The example's Reports**, run before (at `8c3b198`) and after on the example Study, as
`test_end_to_end` walks it (prepare on orders and staffing, explore, periods, effects), and
compared word by word, Reports and Data packets. Every difference is a number written by
`number_text`, but the step run-time tables (timing):
- p-values: two figures become four, e-notation with a true minus: "p = 2e-30" is
  "2.001e−30", "0.00052" is "0.0005156", "0.67" is "0.6665" (explore's test sentences,
  disagreements, Brown-Forsythe notes, its test table and Data packet files);
- skews, Q–Q correlations, each λ and its interval: two or three decimals become four figures:
  "skew 0.84" is "0.8413", "λ is 0.06 (95% interval 0.05 to 0.07)" is "0.05713 (0.04522 to
  0.06905)", "Q–Q correlation to 1.000" is "0.9996", "skew to -0.10" is "−0.1021", "λ 0.00"
  is "λ 0", "Yeo–Johnson λ -0.69" is "−0.6921" (prepare's power-transform reasons and table);
- model checks: "skill against the baseline is 0.30 (95% interval 0.29 to 0.31)" is "0.3
  (0.2918 to 0.3078)"; the bend check's "0.10 (0.09 to 0.11)" is "0.0993 (0.08603 to
  0.1126)"; "9.9" is "9.868" (explore's checks tables and Report);
- the shallow tree's node predictions: "no (79%)" is "no (78.94%)";
- the smallest expected count: "1.5e+03" is "1,528".
No computed value, id or file name changed on the example.

**Left as they are, answered.**
- The per-test `test:` ids (`_artifact_id`) stay built from `cache.file_names_of`:
  `artifact_id_of` writes a name differently ("order value" is `order-value` there,
  `order_value` here), so moving them would change the id and Data packet file of every test
  whose column name holds a space or a symbol, which "no change to any result" rules out, and
  the standard's id row names `table:` and `graph:` ids only. Whether `test:` ids join that
  row is left for the user (Answer).
- The ranking table's id does move, and for such a name it changes: `tests-ranked-order-value`
  where it was `tests-ranked-order_value`. That is a fix: `steps_explore` and
  `report_explore` already look the table up by `artifact_id_of`, so for such a name they
  missed it. On the example (names with no space) the id is unchanged.
- A number Unit key's Units are now numbered in sorted order (`unit_codes_of`) where
  `_codes_of` numbered them in the order first seen (`pd.factorize`), so elastic net's
  GroupKFold folds and the Unit-resampled intervals can differ for a number key whose values
  first appear out of order. A category key's codes, the example's case and the one a Clean
  dataset gives for any key that isn't a measure, keep their order (a missing code, -1, is
  never a complete row), so its folds and draws are unchanged. In `suite_tests` the same
  move is order-preserving for both kinds, as a Pair's units only tell Units apart and pair
  them in sorted order.
- Table rows (`_checks_table_row`, the tree, transform and measured rows) stay dicts: each
  becomes a DataFrame and then an Artifact's JSON.
- `DISTRIBUTION_NOTE.format(test=...)` stays: a template filled in later, as the string row
  allows. `_rows_text` keeps its "1 row has" branch: `count_of` writes "1 row", and the verb
  still has to agree.
- `raise ValueError`: none in the five files. Each `refuse` names what a person changes, the
  Run file or a call's argument; the public functions (`residual_box_cox_lambda`'s design,
  the size `d2`, `d3` and `c4` are given) can be called from a notebook, so those are a
  person's to fix too.

**Code review** (fixed point `8c3b198`, `review-standards` and `review-spec` on sonnet).
- Standards: no hard finding. Answered: the `test:` ids and `_rows_text`'s "1 row has"
  (above); the seed written as it is in `suite_tests` as in `suite_transforms` (a label, as
  `_sample_text` says); the long argument lists of `_why_two_columns_untestable` and
  `_unit_reading_of`, the price of building `Pair` whole, kept as plain arguments.
- Spec, fixed: `suite_tests._unit_key_numbers_of` was a private Unit-code maker beside
  `unit_codes_of`; a Pair's units now go through `unit_codes_of` (new test), the helper only
  reading the key as codes, so ticket 64's point, that no Pair copies the key as text, still
  holds, and `_repeated_units_notes` drops its own `np.unique`, so a Pair sorts its key once
  as before. `grid_of`'s memory test (8 Predictors within 1.5 times 1, with a Unit key)
  passes. The Comments were empty at review; written now.
- Spec, answered: the ranking id's change for names with a space, a number key's Unit order,
  `raise ValueError` and `confirmation_openings` (above); the `Pair` and `FittedModel`
  rebuilds and `count_of` are what "a record that was filled after it was built is built
  once" and the one-way table ask, with no result changed (the suites and the Reports above).

**Beginner reader** (numbers in sentences changed):
[05-beginner-reader.md](../reports/05-beginner-reader.md). It found no claim beyond the
numbers and read "1,528" for "1.5e+03" and "λ 0" for "λ 0.00" as easier. Its stops are all
how `text.number_text` writes a number, so nothing changed here; they are left for the user
(Answer).

**For CHANGES.md.** Numbers in the suite's sentences (tests, model checks, transform reasons,
control charts' notes) are written the one way the rest of a Report writes them: four
significant figures, commas in whole numbers, a true minus sign. The ranking table of a
Target whose name holds a space or a symbol is now found by explore's Report.

**Suite.** `.venv/Scripts/python -m pytest -n 2`: 3112 passed, 1 skipped, 1 failed. The one
failure, `test_public_names.py::test_every_python_file_of_the_toolbox_is_imported_above`
("comparing.py"), fails the same way at `8c3b198` in a clean checkout: ticket 01 registered
`comparing.py`, which nothing imports yet, and its fix lies outside this ticket's files.
`--full` not run: no memory bound, run time or Report size moves (the Reports above are the
same size but for the longer numbers), and `grid_of`'s memory test passes.

## Answer

Every record in the five suite modules is `frozen=True, kw_only=True`, and `Pair`, two
`FittedModel`s and `grid_of`'s `StepResult` are built once. Every number a person reads goes
through `number_text`. Unit codes go only through `unit_codes_of`, with `_codes_of` gone, and
the ranking table's id goes through `artifact_id_of`. On the example, every Report and Data
packet is unchanged except for the numbers `number_text` writes, listed in Comments.

Left for the user:
- whether `test:` ids join the standard's id row, which would change the id of any test on a
  column whose name holds a space;
- whether a number a sentence invites the reader to type ("your Decision may use λ −0.6921")
  or a formula ("(x^−0.5 - 1) / −0.5") should be written with a hyphen-minus;
- whether p-values, skews and node shares want fewer figures than `number_text`'s four
  (the beginner reader's stops 3 to 6);
- a number Unit key's resamples now follow sorted order;
- the already-failing `comparing.py` import test.
