# The missingness profile

Type: task
Status: resolved
Blocked by: 21, 24, 25

## What to build

D28 Q16:

- **In prepare:** beside the column table's missing counts, the 10 most common patterns of
  columns missing together, with row counts.
- **In explore, for each Predictor with 1% missing or more:** the Target's difference between
  rows where it is missing and rows where it isn't, with a Unit-resampled interval at the run's
  level: a mean difference for a number Target, a difference in rate for a yes/no Target. It
  goes in the Test ledger and counts in the run's multiple-testing family.
- **The sentence:** "Rows missing price are late 4.1 points more often (2.8 to 5.3)", worded as
  a finding about the data, never as cause.
- Little's MCAR test is out (none of the five libraries has it, and at a million rows it rejects
  every time); the guide entry says so.
- `missing_data.py` holds the profile's functions so `describe` (ticket 31) reuses them.

## Files

- `eda_helper/missing_data.py`, `eda_helper/steps_prepare.py`, `eda_helper/report_prepare.py`,
  `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`
- `docs/guide/missingness-and-the-target.md` (new)
- `tests/toolbox/test_missing_data.py` (new), `test_steps_prepare.py`, `test_report_prepare.py`,
  `test_steps_explore.py`, `test_report_explore.py`

## Implements

D28 Q16; D46 Q2 (the profile `describe` shows).

## Done when

- On the example with planted missing values, prepare shows the patterns and explore the
  finding, in the ledger and the family; both Reports pass `report_checks`.
- Scaling: the patterns doubling the rows; the finding doubling the rows and doubling the
  Predictors; each at most 2.5 times as long; memory flat as Predictors double (one Predictor
  held at a time).
- The sentences and guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `tests/toolbox/test_missing_data.py` (new) pins `missing_data`'s public seam: `missing_patterns(columns) -> DataFrame["columns missing", "rows"]` (top 10, complete rows left out, names joined ", " in column order), `missing_differences(columns, target, predictors, units, *, yes_no, seed, level) -> list[MissingDifference]` (fields `predictor, target, measure, estimate, interval, p_value, rows_missing, rows_present`; "mean difference", or "difference in rate" in points; only Predictors 1% missing or more; Unit-resampled at `level`), `missing_difference_sentence(difference, units="")`, the guide entry (read by `build_guide.entry_of`, naming Little's MCAR test), and the slow scaling and flat-memory tests; through the runner, `test_steps_prepare.py` (`table:missing-patterns` in the packet), `test_report_prepare.py` (the patterns in the "columns" section), `test_steps_explore.py` (ledger entries cited `artifact_id_of("test:missingness", target, predictor)` for `MISSINGNESS_FOUND`, their estimates, n, an exploratory claim each, and Benjamini-Hochberg over the Target's grid tests and findings together) and `test_report_explore.py` (the sentence in each Target's section, its estimate in the ledger). Note for the builder: `guide.html` isn't this ticket's to regenerate, so a Report link to `#guide-missingness-and-the-target` would fail `report_checks` until a ticket that regenerates it runs; the tests leave the claim's guide links unpinned.
- Implement phase: `missing_data.py` holds `missing_patterns` (one bit a row per column, ties with the earlier column missing first), `missing_differences` (per-Unit sums, one Predictor at a time, `intervals.unit_resampled_intervals_of`; the p-value is twice the smaller share of resamples on either side of 0, each count plus 1, so it agrees with the percentile interval) and `missing_difference_sentence`. prepare's patterns are an Artifact of `clean_dataset_export`, on the Clean dataset's rows and kept read columns, shown under "Each column". explore's findings skip category Targets. `_adjusted_as_one_family` runs Benjamini-Hochberg again over each Target's grid entries and findings, and rewrites the ranking table's adjusted p-values and caption to match. Until the guide page is rebuilt, the ledger row and claim link `unit-resampled-interval` (`steps_explore.MISSINGNESS_ENTRY`); whichever ticket regenerates `guide.html` should point it at `missingness-and-the-target`. The guide entry says `Source checked: no` because I did not read its sources first-hand, and the export refuses it until someone does. Refactors for later: `missing_data._target_values` repeats `steps_explore._numbers_of` and `associations._values_of`, and the Unit-key codes in `_missingness_of` repeat `suite_tests._unit_key_numbers_of`. I also rewrapped one line in `test_missing_data.py` for ruff. For CHANGES.md: prepare's Report shows the 10 most common patterns of columns missing together; explore adds each Target's difference where a Predictor is missing 1% or more, in the ledger and its Benjamini-Hochberg family.
- Review fixes: `missing_data.numbers_of` (public) replaces `missing_data._target_values` and `steps_explore._numbers_of`, which were the same function; steps_explore now calls it. The sums and counts travel as a frozen `_SidesByUnit` record, and the nested closure is now a module-level statistic, `_kept_differences`, whose docstring names its side effect. Its p-value counts the resamples, so the order of the batches doesn't change it. Renamed `found` (`patterns`, `differences`, `finding`) and `missing_everywhere` (`missing_on_any_row`). `missing_difference_sentence` sets its direction words in one plain `if`. The ranking's caption keeps the grid's own wording and adds a sentence, so a change to the grid's caption needs no edit here. `MISSINGNESS_CLAIM_ENTRIES` is folded into its one use, and the planning wording is gone from the constant's comment.
- Rows for the one-function table: | A column's values as floats, a missing value NaN, a category's (a yes/no's) as its codes | `missing_data.numbers_of` (28) |; | The most common patterns of columns missing together, with their rows | `missing_data.missing_patterns` (28, 31) |; | A Target's difference where each Predictor is missing, with its Unit-resampled interval and p-value | `missing_data.missing_differences` (28, 31) |; | One missingness finding as a sentence | `missing_data.missing_difference_sentence` (28, 31) |.
- Declined (review, Unit-key codes): `intervals.unit_codes_of` is already called, inside `missing_differences`. The repeat is the category-to-codes step of the private `suite_tests._unit_key_numbers_of`, and making that public is outside this ticket's Files. It is left for the maintainer, along with `associations._values_of`, `suite_tests._numbers_of` and `leakage._numbers_of_target`, which could call `missing_data.numbers_of`.
- Declined (review, `measure` as a string): the tests phase pins `measure` as the text "mean difference" or "difference in rate", and the Artifact and caption show that text, so it stays a string.
- Declined (review, Feature Envy): `_adjusted_as_one_family` still reads the ranking's "predictor" and "adjusted p-value" columns, because they are the table's schema. Its caption no longer restates the grid's wording.
- Declined (review, "Level: Black Belt"): 66 guide entries use Black Belt, it is one of the guide template's three levels, and the formula stays under "Going further".
- Open item: the ledger row and claim link `unit-resampled-interval` (`steps_explore.MISSINGNESS_ENTRY`), not `missingness-and-the-target`. A Report link to the new entry fails `report_checks` until `guide.html` is regenerated, which isn't this ticket's job. Whichever ticket regenerates it should set `MISSINGNESS_ENTRY = "missingness-and-the-target"`.
- Open item: the guide entry says `Source checked: no`, so the export refuses it until someone reads its sources first-hand.
- **Beginner reader** (opus, 2026-12-06): [28-beginner-reader.md](../reports/28-beginner-reader.md) (saved as given, with its two absolute paths written as `<user folder>` and `<scratchpad>`, since no tracked file holds one). Fixed in the wording phase: `missing_differences`' row Units are `row_units`, and `steps_explore`'s locals `row_units` and `target_units`, so `units` in `missing_data` means only the Target's units (stop 3); prepare's patterns caption says "under the set of every column it misses" (stop 4); explore's paragraph reads "on the rows missing a Predictor, against the rows that hold it, for each Predictor missing on 1% of its rows or more" (stop 5); the ranking caption says "The adjustment also counts ... where a Predictor is missing." (stop 6); `missing_difference_sentence`'s docstring turns the interval with the size and names the sentence it always appends (stop 7); the module docstring says memory holds a bit a row "beside the columns it is given, never a copy of them" (stop 9); `numbers_of` says its codes are meant for a yes/no column (stop 10); the guide entry glosses Units and the family, says "prepare gives an earlier look", and spells out the p-value in steps "at about the point where" the interval leaves 0 out, as the docstring now does too (stops 11 to 14). Left for the user: stops 1 (the guide link, the open item below), 2 (no p-value or verdict on the claim card), 8 (the ledger method name "missingness", which the pinned Artifact id `test:missingness` shares), 15 (no line where a Target has no Predictor missing on 1% or more), and the six sentences the reader says claim more than their numbers show.
