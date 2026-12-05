# One way in the statistics modules

Type: task
Status: resolved
Blocked by: 01, 02

## What to build

Every one-way row of ticket 02's table, as ticket 05 lists them, applied to the statistics
modules, with no change to any result. Here also: the private number formatters
`segments._number_text` and `effects_models._rounded_text` go to `text.number_text` where
they write text a person reads; `split._unit_codes_of` goes to `intervals.unit_codes_of`; the
`period_search` and `period_tests` dataclasses take the one spelling.

## Files

- `eda_helper/associations.py`, `collinearity.py`, `effect_sizes.py`, `effects_models.py`,
  `graph_data.py`, `intervals.py`, `leads.py`, `period_search.py`, `period_tests.py`,
  `segments.py`, `split.py`, `streamed_fits.py`, `units.py`
- each file's `tests/toolbox/test_<file>.py`

## Implements

D03 Q9, Q10 and the rows it left to the most common spelling; D02's findings for these files.

## Done when

- As ticket 05: Reports unchanged but for number formatting, each change listed; the beginner
  reader reads a sample of changed messages; the Definition of done; nothing that ships names
  a planning record.

## Comments

**Seams tested (tdd).** Each of the twelve test files of a module with records gained
`test_every_record_here_is_frozen_and_built_by_name`, which reads every dataclass of its module
and checks it is frozen and keyword-only. `test_period_search` names the two that are not, and
why (below). Three tests hold the number rule at a public seam: a Segment's name
(`"−1.235 ≤ balance < "`, `"≤ balance ≤ 98,765"`), a graph link's strength in words ("strength
0.1235 (95% interval 0.0001234 to 0.2) given nothing else, on 1,234 Units of the Training part"),
and a refused p-value in `intervals` ("and −0.1235 isn't"). Each was red against 8c3b198.
The existing tests that pinned the old formats now expect the new ones: percents without a
trailing zero, `number_text` p-values, split's limits as `1e−09`. `test_units`' six field
assignments became `dataclasses.replace`.

**What changed, by row.**
- *Records.* Every dataclass in the thirteen files is `@dataclass(frozen=True, kw_only=True)`,
  with two exceptions given below. Records that were filled after being built are now built
  once:
  - `collinearity._first_pass` keeps local sums and builds its `_FirstPass` at the end.
  - `effects_models._node_effect_of` picks the model and the sensitivity measure first, then
    builds the effect. The p-value adjustment returns adjusted copies
    (`_with_adjusted_p_values`, `_effect_adjusted`).
  - `graph_data._search_rounds` keeps locals and returns `_Rounds`, and `_test_pair` returns
    its count of tests. `_record_of` uses `replace`.
  - `segments._narrowed_range`, split's `_hold_out_long_lived_units`, and period_tests' four
    tests build through `replace`. `period_tests` uses `from dataclasses import dataclass,
    replace`.
- *Numbers in text.* Every number a person reads in these files is written by
  `text.number_text`: counts, thresholds, limits, small constants, years of history, durations
  and refusals' figures. Percents are written as `number_text(round(100 * x))%` (was `.0%`) or
  `number_text(round(100 * x, 1))%` (was `.1%`). `segments._number_text` is gone. A VIF is
  rounded to two places, then written by `number_text`, so the guide's quoted VIF still
  matches.
- *Unit codes.* `split._unit_codes_of` is gone. `_unit_keys_of` gives the key codes (each
  missing row its own key), and `intervals.unit_codes_of` codes them. The codes are the same.
- *Strings.* The Proposal id `"prune:" + ...`, `_drop_order`'s join and split's
  `sentence + "."` are f-strings.
- *Errors, Artifact ids.* Nothing to change. No `raise ValueError` here is a fixable input:
  every person-fixable case already calls `refuse`. `units` uses its one constant Artifact id.

**Reports, before and after.** The seven practice Reports were built at 8c3b198 and after, with
the same seeds, and their visible text compared word by word. Every estimate, count and
decision is unchanged. The differences are in number formatting only, plus the cost table's
step timings, which vary from run to run:
- Causal graph link (effects): "the strength 0.741 (95% interval 0.732 to 0.749)" became
  "0.7408 (95% interval 0.7323 to 0.749)". Four significant figures, where it was three
  decimals.
- Robustness value (effects): "at least 17.0% of what the model leaves unexplained" became
  "17%".
- VIFs (explore): "distance_km 108.16" became "108.2". `travel_minutes 57.42` is unchanged.
- Segment names (explore): "25.4 ≤ distance_km ≤ 119" became "≤ 118.8". "fuel_cost about 2.71"
  became "2.705", and "10.5" became "10.47", because `segments._number_text` wrote three
  figures and `number_text` writes four.
- Periods: "p = 0.350" became "p = 0.35", and "0.240" became "0.24".

Not exercised by the practice Reports, but held by the tests:
- a true minus everywhere, exponents included (`1e−09`);
- 1,000 or more rounded to a whole number with commas, so "1234.5 hours" now reads "1,235
  hours";
- split's percents, written to one decimal without a trailing zero.

**For CHANGES.md:** numbers in the statistics modules' sentences now follow the Report's one
rule: four significant figures, a true minus, commas from 1,000. This changes some Segment
names, VIFs and graph strengths by a figure.

**Kept as it was, and why.**
- `period_search.PeriodSearch` and `TimelinePeriods` are `@dataclass(kw_only=True)`, not
  frozen. `steps_periods._with_unique_stems` does `search.column_stem += ...`, which is ticket
  08's file. `test_charts_findings.py:749` sets `periods.fragile`, which is ticket 07's test.
  Each can be frozen once those lines build through `replace`. The frozen test names the pair,
  so it fails the day they are frozen and its exception is dropped.
- `effects_models._rounded_text` stays. `number_text` would drop a trailing zero and cap the
  figures, which turns "0.60 (95% CI 0.38 to 0.82)" into "0.6 (95% CI 0.38 to 0.82)".
  `test_steps_effects.py` (ticket 08's) pins the fixed-decimal form. This is the "where they
  write text a person reads" case the ticket names, so it is left for the user.
- `units._UnitTableParts` is frozen, but `unit_table_of`'s helpers append to its lists and
  dicts. It is an accumulator for one function's run, never a record handed on, and rebuilding
  it once would mean returning parts from each of five helpers.
- Seeds and week numbers ("weeks 3 to 9") are labels, not quantities, and are written as
  they are.

**Suites.** At 8c3b198, `tests/toolbox/test_public_names.py::
test_every_python_file_of_the_toolbox_is_imported_above` already fails: the 0.2 stub modules,
such as `comparing.py`, are imported by nothing yet. That failure is not this ticket's and is
unchanged. The thirteen touched test files, together with `test_steps_effects`,
`test_steps_periods` and `test_charts_findings`, pass. End to end with `--full`: 31 passed.
Fast suite after the last code edit (`-n 2`): 3111 passed, 1 skipped, 1 failed (that `test_public_names` test; 15
tests more than at 8c3b198).
ruff is clean.

**Code review** (fixed point 8c3b198, `review-standards` and `review-spec` on sonnet).
- Standards, fixed:
  - the small constants still written raw (`FEWEST_ROWS`, `FEWEST_DAYS`, `FEWEST_SPARE_ROWS`,
    `FEWEST_FOR_A_BLOCK_LENGTH`, `FEWEST_WEEKS_FOR_DAY_GROUPS`, `RECURRING_WEEKS_APART`, the
    largest set tested, the years seen) now go through `number_text`;
  - the VIF docstring now says it rounds to two places and then writes the number as every
    number is written;
  - `_with_adjusted_p_value`, one letter from `_with_adjusted_p_values`, is renamed
    `_effect_adjusted`;
  - a stale continuation indent in `period_tests` is fixed.
- Standards, answered:
  - `PeriodSearch` and `TimelinePeriods` are not frozen, as above.
  - `_test_pair` taking `linked` and `weakest` loosely follows from freezing `_Rounds`.
  - The repeated `number_text(round(100 * x, 1))%` would collapse into a `text.percent_text`.
    That would be a new public name in `text.py`, outside these files, so it is left for the
    user.
- Spec, fixed: the raw constants, as under Standards.
- Spec, answered:
  - the two unfrozen period records, `_rounded_text` and `_UnitTableParts`, as above;
  - the line in `test_charts_findings.py` that the reviewer couldn't find is line 749;
  - the minutes and hours from 1,000 up now read as whole numbers with commas, which is the
    one rule.

**Beginner reader** (sample of changed messages):
[06-beginner-reader.md](../reports/06-beginner-reader.md). No stop needed a change in these
files:
- Stop 1, 0.729 beside 0.7408 in one sentence: the first strength is written at
  `steps_effects.py:1031` with `:.3f` (ticket 08's file), so the mix ends when 08 lands.
- Stops 2 and 7, four figures where three would do: these are the one rule.
- Stop 6, dropping the trailing zero: nothing is lost.
- Stops 3 and 4 are wording, unchanged here. Split's share gap is a fraction beside two
  percents, and `1e−09` is a limit only tests set.
- Stop 5 is a bug in `text.number_text`, outside these files: 999.96 writes "1000" with no
  comma, because the `.4g` branch rounds past 1,000.

**Left for the user.**
- `text.number_text` at the 1,000 boundary (stop 5).
- Whether `_rounded_text`'s fixed decimals become a `number_text` option or a `text` helper.
- A `text.percent_text`.
- Freezing `PeriodSearch` and `TimelinePeriods` once 08 and 07 stop setting their fields.
- Split's share gap written in percentage points (stop 3).
- The pre-existing `test_public_names` failure.

## Answer

The thirteen statistics modules now take the one way. Every record is frozen and built by
name, except `PeriodSearch` and `TimelinePeriods`, which other tickets' files still change.
Every number a person reads goes through `text.number_text`, and Unit codes go through
`intervals.unit_codes_of`. Records filled after they were built are now built once, with
`replace`. `segments._number_text` and `split._unit_codes_of` are gone. `_rounded_text` stays
for its fixed decimals.

The practice Reports are unchanged but for number formatting:
- four figures in graph strengths, Segment names and VIFs;
- no trailing zero in percents and p-values.

Each change is listed in Comments, with the reader's report and what is left for the user.
