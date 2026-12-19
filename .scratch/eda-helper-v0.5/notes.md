# EDA Helper 0.5: notes to chart from

Findings set aside for 0.5, to fold into its map's Destination or Not yet specified when it is
charted. Each names where its evidence lives. Charted 2026-12-19: [the map](map.md) takes every
item here (its D17).

## Memory grows with rows in most steps (testing-build 17)

The user, 2026-12-14: "Note the failure for the upcoming .5 version. I thought I made a rule to
chunk data reads whenever possible so this requires examination and validates keeping the tests
around."

The rule is `docs/agents/standards.md`'s "Memory at size": the Toolbox stays within 1 GB (2 GB at
peak) at 1,000,000 rows by 40 columns, and Raw data streams through `read.raw_chunks`, with any
working batch bounded from its bytes per row and a memory budget. Testing-build 17's scaling tests
ran each Workflow's steps at two row counts, the larger twice, and found every step's peak roughly
doubling with its rows: the steps read whole columns of the Clean dataset, not chunks.

Bytes of peak memory for each row more, read from each step's `run-record.json` peak:

| Workflow | Over 256 bytes a row (left out of the tests' bound, as findings) | Under it |
|---|---|---|
| explore | `distributions` ~460, `models` ~325, `confirmation` ~315-370, `segments_and_leads` ~315-350 | `run_plan_proposal` 163, `clean_dataset_and_objective` 147, `predictors_against_targets` 204-231, `collinearity_and_pruning` 121, `unusual_rows_and_drift` 126 |
| describe | `weekly_charts` ~470 | `distributions` 126, `missingness` 122, `associations` 147, `collinearity` 129, `row_groups` 87, `confirmation` ~4 |
| effects | `graphs_and_units`, `graph_checks`, `graph_search`, `node_effects`, `confirmation`: ~500 a Unit (~260 an input row), holding the Unit table whole; `run_plan_proposal` ~230 a Unit | `adjustment_sets`, `robustness` (read no rows) |
| periods | none | `weekly_distances` ~228 (close to the bound), `found_periods`, `held_out_tests`, `period_column_proposal` ~60 |
| prepare | none | its chunked steps flat, its column readers (`data_quality`, `transform_proposals`, `split_proposal`, `clean_dataset_export`) under it: `test_steps_prepare.py::test_memory_stays_flat_as_the_rows_grow` |

At 1,000,000 rows the steps over 256 bytes a row project to about 300-470 MiB of peak each, on
top of the process's own, against the 1 GB budget. Two places the memory test's docstring named as
flat hold only a part of a step flat: `test_segments.py` and `test_outliers.py` test the core
routine, while the whole `segments_and_leads` and `unusual_rows_and_drift` steps grow.

The tests: `test_steps_explore.py`, `test_steps_describe.py`, `test_steps_effects.py` and
`test_steps_periods.py`, each one `scaling` test over its Workflow's steps (run with
`tools/run_tests.py scaling`; no CI job runs them, testing-build 18). Each holds its steps under
256 bytes a row more and names the steps over it as findings, so a 0.5 fix moves a step from the
findings into the bound.

For 0.5 to examine: why each step reads whole columns (a whole-column statistic, a sort, a model
fit's design matrix, the Unit table); which can stream or sample within the standard's rule; and
the memory test (`test_memory_budget.py`), whose Study shrank to about 7,500 orders on the premise
that chunking keeps memory flat, and which therefore can't bound these steps at size.

## Report Topics (from the Report consolidation, 2026-12-16)

- Shared wording: the shared Topics' renderers decide their sections, but each Workflow writes
  its own text. Moving the text into the renderers first needs the Workflows to share the steps
  they read (Describe's and Explore's preparation comparison, for one). It changes Reports.
- Diagnostics and Hypothesis testing: Explore and Experiment both publish them from unrelated
  steps, so they share a name, not evidence. Revisit if their evidence converges.
- Module size: `report.py` (1,086 lines) and `report_describe.py` (674) stay past the largest
  `report_explore_*` sibling after the Report consolidation's ticket 09; split each along its
  section dividers once the Report readability map has settled them.
- Reproducibility: a Model card's pickle (`priority-ordered_logit-full`) hashes differently on
  each run, because the pickled model holds scipy's unseeded global random state. Found by the
  Report consolidation's byte check, 2026-12-17.

## Explore's run time (the full prototype build, 2026-12-19)

The build named every model that isn't always run, on the example Study's Clean orders (50,183
rows, six Targets). Explore took 412.5 minutes; every other Workflow took 7 s to 2 minutes.
Three findings are filed as tickets in `.scratch/explore-performance/issues/`: kNN's
predictions for its Model cards (01), the models step fitting everything again after its
Decision is accepted (02), and the models step saying nothing for hours (03).

One more, not filed: `segments_and_leads` took 62 minutes (about 18 for order_value and for
priority, 15 for channel), and only about 6 of them were model fits and predictions. Where the
rest goes is unread. The build's `performance.md` and `part-times.json` hold the numbers
(`Prototype/full-build-2026-12-19/`, git-ignored).
