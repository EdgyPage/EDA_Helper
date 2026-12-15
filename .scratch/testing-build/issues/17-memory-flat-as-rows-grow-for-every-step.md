# Memory flat as rows grow, for every step

Type: task
Status: resolved
Blocked by: none

Note: ticket 18 takes the scaling tests off CI; these tests run on request.

## What to build

The memory test (`tests/toolbox/test_memory_budget.py`) runs a smaller Study since 2026-12-14,
on the user's word: "If the memory is stable with the auto chunking, there really isn't a reason
to do a full million rows. Change the test." That holds only where a scaling test shows a step's
peak memory flat as its rows grow. The memory test's builder found steps with none (the user,
2026-12-14: "Follow up on those tests now."):

- explore: `distributions`, `predictors_against_targets`, `collinearity_and_pruning`,
  `confirmation`, `run_plan_proposal`, `clean_dataset_and_objective`, and in `models` the yes/no
  suite, the interaction screen and the search (flat along candidates only today);
- periods: `weekly_distances`, `found_periods`, `held_out_tests`, `period_column_proposal`;
- effects: `graphs_and_units`, `graph_checks`, `graph_search`, `adjustment_sets`,
  `node_effects`, `robustness`, `confirmation`;
- describe: `distributions`, `missingness`, `associations`, `collinearity`, `row_groups`,
  `weekly_charts`, `confirmation`.

Each gets a `scaling` test holding its peak memory flat as its rows double, the way
`tests/toolbox/test_steps_prepare.py::test_memory_stays_flat_as_the_rows_grow` does (small chunks
so both sizes read in many; the larger size run twice, each step keeping its smaller peak), with
the shared helpers in `tests/toolbox/scaling.py` and `tests/toolbox/performance.md`'s rules. One
test per Workflow over its steps, where the steps share a run, beats one per step.

A step whose memory grows with its rows is a finding for the user, not a test to loosen: record
it in Comments with its numbers, and leave the Toolbox as it is.

## Files

- the Workflow's step tests in `tests/toolbox/` (one test per Workflow)
- `tests/toolbox/test_memory_budget.py`'s docstring, naming the new tests
- `tests/file_seconds.json` through `tools/run_tests.py measure`

## Done when

- Every step above is named by a test holding its memory flat as rows grow, or its growth is a
  finding in Comments.
- The push's slowest shard stays within its 15-minute guard (`run_tests.py plan`).

## Answer

Each Workflow has one `scaling` test over its steps' peaks, read from the Run's
`run-record.json`, at a smaller size and twice at a larger (each step keeping its smaller peak,
`scaling.keep_smaller_peaks`), run with `tools/run_tests.py scaling` (no CI job runs them,
ticket 18, so `tests/file_seconds.json` and the push's shards are unchanged):

- `tests/toolbox/test_steps_explore.py::test_each_step_s_memory_grows_by_a_few_column_copies_as_the_rows_double`
  (20,000 to 40,000 rows, small chunks): holds `run_plan_proposal`,
  `clean_dataset_and_objective`, `predictors_against_targets`, `collinearity_and_pruning` and
  `unusual_rows_and_drift` under 256 bytes a row more; names `distributions`, `models`,
  `confirmation` and `segments_and_leads` as findings.
- `tests/toolbox/test_steps_describe.py::test_each_step_s_memory_grows_only_by_a_few_copies_of_its_columns_as_the_rows_grow`
  (10,000 to 40,000 rows): holds `distributions`, `missingness`, `associations`,
  `collinearity`, `row_groups`, `unusual_rows_and_drift` and `confirmation` under 256 bytes a
  row more; names `weekly_charts` as a finding.
- `tests/toolbox/test_steps_effects.py::test_memory_stays_flat_as_the_rows_grow` (4,000 to
  16,000 orders): holds `adjustment_sets` and `robustness`, which read no rows, flat (at most
  1.5 times the smaller peak plus 1 MiB, prepare's bound for a chunked step); names the steps
  holding the Unit table (`run_plan_proposal`, `graphs_and_units`, `graph_checks`,
  `graph_search`, `node_effects`, `confirmation`) as findings.
- `tests/toolbox/test_steps_periods.py::test_each_step_s_memory_stays_flat_but_for_its_columns_as_the_rows_double`
  (17,472 to 34,944 rows, the same 104 weeks): holds `weekly_distances`, `found_periods`,
  `held_out_tests` and `period_column_proposal` under 256 bytes a row more.

The 256 bytes a row (`scaling.COLUMN_COPIES_BYTES`) is prepare's bound for a step that reads
whole typed columns: a few copies of the columns it reads. Only prepare's chunked steps stay
flat (`test_steps_prepare.py::test_memory_stays_flat_as_the_rows_grow`, which holds its column
readers to the same 256 bytes). Every step of the other Workflows that reads rows grows with
them, since it reads whole columns of the Clean dataset, not chunks. The
findings, in bytes of peak for each row more: explore's `distributions` ~460, `models` ~325,
`confirmation` ~315-370, `segments_and_leads` ~315-350; describe's `weekly_charts` ~470;
effects' Unit-table steps ~500 a Unit (~260 an input row), `run_plan_proposal` ~230 a Unit;
periods' `weekly_distances` ~228, near the bound. At 1,000,000 rows the fast-growing steps
project to about 300-470 MiB of peak each. `test_segments.py` and `test_outliers.py` hold only
the core routine flat, not the whole step. The findings, the full table and what 0.5 should
examine are in `.scratch/eda-helper-v0.5/notes.md`; `tests/toolbox/test_memory_budget.py`'s
docstring now says its smaller Study measures this Study's peaks, not the work computer's at
size. The Toolbox is unchanged.

## Comments

- Decision (the user, 2026-12-14): "Note the failure for the upcoming .5 version. I thought I
  made a rule to chunk data reads whenever possible so this requires examination and validates
  keeping the tests around." The growth is recorded for 0.5 in
  `.scratch/eda-helper-v0.5/notes.md`, the tests stay (run on request, `run_tests.py scaling`),
  and the Toolbox is left as it is.
- Closing: the four builders' rows-grow loops and bytes-a-row bound folded into
  `tests/toolbox/scaling.py` (`keep_smaller_peaks`, `bytes_a_row_more`, `COLUMN_COPIES_BYTES`),
  prepare's test with them. explore's test now also holds `unusual_rows_and_drift` (121 bytes a
  row) and names `segments_and_leads` (315-351) as a finding; describe's holds
  `unusual_rows_and_drift`, since the outliers' test holds only its scoring.
  `test_memory_budget.py`'s docstring names the four tests and drops its claim that chunking
  holds every step flat.
