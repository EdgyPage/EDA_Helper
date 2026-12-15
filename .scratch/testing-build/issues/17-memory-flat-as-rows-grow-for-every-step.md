# Memory flat as rows grow, for every step

Type: task
Status: open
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

## Comments
