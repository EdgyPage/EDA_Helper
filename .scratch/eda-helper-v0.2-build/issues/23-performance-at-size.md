# Performance at size: the budget and CI

Type: task
Status: resolved
Blocked by: 15, 16, 17, 18, 19, G9

## What to build

- **The budget** (D09 Q1): measured with research 08's method (`research/08-profiling-at-size`)
  at 1,000,000 rows by 40 columns: explore under 30 minutes at the default 2,000 resamples, and
  every other Workflow under 10, on this machine; each step's time, memory peak and Report size
  recorded in the Comments. If explore is over, D09 Q2's 50,000-row sample for quantile fits,
  and then G9's answer.
- **CI** (D09 Q7, Q8): the scaling tests run on all four CI jobs, with a budget of 30 minutes a
  job; the memory test's three runs after prepare already run at once (reading R9: `1568b94`),
  checked here; if a job still passes 30 minutes, the scaling tests move to one job.

## Files

- `.github/workflows/dev.yml`
- `tests/toolbox/test_memory_budget.py` (only what D09 Q8 still needs)
- `eda_helper/suite_models.py` and `tests/toolbox/test_suite_models.py` (only if D09 Q2's
  sample is taken)
- `eda_helper/associations.py`, `effect_sizes.py` and `steps_describe.py` for the measured
  association and rank work, with `test_associations.py`, `test_effect_sizes.py` and
  `test_steps_describe.py` under `tests/toolbox/`
- `eda_helper/rules.json`, generated `eda_helper/dashboard.html`, `eda_helper/run_summary.py`,
  and `eda_helper/report.py` for the explanation of how work estimates scale,
  and `tests/toolbox/test_costs.py` and `test_run_summary.py` for work estimates
- `eda_helper/run.py`, `workflows.py`, `missing_data.py`, `steps_explore.py`, and the Proposal
  prefix in `suite_models.py`, with `tests/toolbox/test_run.py` and `test_workflows.py`, for
  preserving the completed default Models checkpoint when an optional choice is declined
- `tests/conftest.py`, `tests/toolbox/test_end_to_end.py` and `test_workflow_growth.py`,
  `docs/runtime-growth.md`, and `reports/54-runtime-profile.md` for separately measuring
  optional Models work. The build map records the user's G9 decision.

## Implements

D09 Q1, Q2 (the fallback), Q7, Q8.

## Done when

- The measured times are in the Comments, each Workflow within its budget, or G9's answer
  followed.
- All four CI jobs pass within 30 minutes each, their times in the Comments.
- If the quantile sample was taken, the Report says the sample (the Model card follows in 38).
- The Definition of done.

## Comments

- From 13: `tests/toolbox/test_end_to_end.py`'s `associations` RESAMPLES patch is gone, since `associations` no longer holds RESAMPLES; the `intervals.RESAMPLES` patch alone sets every bootstrap's count (`intervals.resamples_of`).
- From 14: `tests/toolbox/test_end_to_end.py`'s `STEP_TIMES_FILE` now reads
  `packet/table/run-summary.csv`, since the Run summary Artifact (`table:run-summary`) replaced
  `table:step-run-times` (agreed with the coordinator). Its `step`, `seconds` and
  `memory_peak_mib` columns are kept, and so are `run-record.json`'s `step_times` key and its
  `memory_peak_mib` field, which `test_memory_budget.py` reads.
- Tests phase: `tests/toolbox/test_memory_budget.py` adds `test_ci_gives_each_job_its_thirty_minute_budget` (dev.yml's `timeout-minutes`, against `JOB_MINUTES = 30`; fails today, since dev.yml sets none), and, on the `million` fixture through `FreshRun`'s new `started`/`ended` (`in_a_fresh_python`), `test_the_runs_after_prepare_run_at_once` (R9 checked: the three runs overlap) and `test_every_run_of_the_file_fits_within_a_ci_job`. The file is left out on Windows (conftest's `PEAK_READABLE`), so these run on CI's Linux jobs only; the dev.yml check was run here by import and fails as it should. No quantile-sample test is written: it depends on the measurement; if the sample is taken, its tests go in `tests/toolbox/test_suite_models.py`.
- Implement phase: `.github/workflows/dev.yml` gives its one job (all four matrix runs) `timeout-minutes: 30`, with a header line saying why; the scaling tests stay on all four jobs (D09 Q8's first choice). `test_ci_gives_each_job_its_thirty_minute_budget` now passes (run by import, as the file is left out on Windows), and `tests/repo` passes. Not done here: the 1,000,000-row by 40-column measurement of each Workflow (D09 Q1) and the four CI jobs' times, which need a measuring run on this machine and a CI push; so whether D09 Q2's quantile sample is taken is still open, and `eda_helper/suite_models.py` is untouched.
- Review fixes: the dev.yml check's message now names the timeouts found (`dev.yml's timeout-minutes are [...], not [30]`), and the overlap test names `last_to_start` and `first_to_end`. Declined or left: (Standards 1, 2) moving the dev.yml check beside `tests/repo/test_requirements.py`'s `WORKFLOW`/`workflow_text()` as a `workflow_timeouts()` helper, so one reader holds dev.yml and the check runs on Windows too, is right but edits a file outside this ticket's Files: left for the maintainer; until then `JOB_MINUTES` is the one 30 on the test side. (Standards 4) `started`/`ended` stay bare floats: two uses, a `span` helper when a third comes. (Spec a) the 1,000,000-by-40 measurement of each Workflow, so whether D09 Q2's sample is taken, and the four CI jobs' times are still open: a run of explore passes the build tool's 10-minute command limit, and the CI times need a push; they need a measuring session. (Spec c) `test_every_run_of_the_file_fits_within_a_ci_job` bounds only this file's runs, which is what its name says; the job's whole time is guarded by `timeout-minutes: 30`.
- Fix phase: `tests/toolbox/test_end_to_end.py::test_a_run_stopped_inside_a_step_carries_on_and_writes_the_same_report` fails from ticket 18 (eb4dbf8, in this ticket's base 2cd2cf4), not from this ticket, which touches no Toolbox code: the resumed effects run finds the `estimated` fixture's finished run in the Study, so its Run plan gives a time range where the first run gave only shares. The fix, `comparable_text_of` also taking out the Run plan's time estimate (and `table:run-plan-estimate`), which differ by design from run to run, is in a file outside this ticket's Files and not a routine edit: left for the maintainer.
- Finish phase: `pytest -n 4 --full` failed 2. (1) The end-to-end resume test above, from ticket 18, still left for the maintainer. (2) `tests/toolbox/test_run.py::test_the_run_summary_and_each_checkpoint_name_no_host_user_path_system_or_time_zone` is flaky on Windows, not from this ticket: `identifying_texts_in` counts `platform.release()`, which is `11` on Windows 11, and the Run summary's seconds or memory figures can hold `11` by chance; it passes when rerun alone. Its fix (match whole fields, or leave out a bare-number release) is in a file outside this ticket's Files: left for the maintainer. Not committed.

**Maintainer** (2026-12-05): the CI budget and its checks are merged ahead of the
measurements, so 26 can start: this ticket's code touched no file 26 owns, and
`suite_models.py` changes here only if explore is over its budget (then it lands on top of 26).
The two failures the suite phase found were outside this ticket and are fixed on dev (8e67772).
Still to do before this ticket closes: the 1,000,000-row measurement of each Workflow and the
four CI jobs' times.
- Maintainer, CI's times: at 892f25b the floor jobs took 25 minutes and the newest libraries' jobs passed 30 and were stopped (at d5591b6 those failed on pandas 3 in 22 and 29 minutes, fixed in 55ad3f0). As Q7 settles, the scaling tests (41, marked `scaling`) now run on one job, Python 3.13 at the floor; the other three run `--full -m "not scaling"`. The SVM scaling tests, about four minutes of fits on two capped samples of one size, now double within their caps (fc67e79). Their times after the next push go here.
- Maintainer, CI's times at 36422e5 (the first run with `--durations=20`): Python 3.12 at the
  floor 21 minutes (pytest 20.6), 3.13 at the floor 26.5, 3.12 newest 25.4; 3.13 newest reached
  98% at 15 minutes and was stopped at 30. The memory test's `million` fixture is the long pole
  on every job: 922 s at 3.12 floor, 1,062 s at 3.13 floor, 1,090 s at 3.12 newest, so 15 to 18
  minutes of one worker while the other workers finish the rest by about minute 16. The next
  slowest are 190 s fixtures (explore's example runs). Both floor jobs also failed
  `test_the_approximate_kernel_svm_matches_scikit_learn_on_its_own_sample[numeric]` and
  `[categorical]` on Linux alone (relative difference 0.1% and 2% against rtol 1e-7): liblinear
  stops at a slightly different point when the arithmetic differs by its last bits. The
  tolerance is set to the solver's in the test, after 35 (which owns `test_suite_models.py`)
  merges. Whether the memory test, as the scaling tests, moves to one job is for the user.
- Maintainer (2026-12-06): the user agreed the memory test runs on one job, as the scaling tests do. `test_memory_budget.py` carries `pytestmark = pytest.mark.memory`; dev.yml runs it on Python 3.13 at the floor, and the other three jobs run `-m "not scaling and not memory"`.

### Measurement at size

- Measured on Windows against `791cd45`, from the widened synthetic Study in
  `test_memory_budget.py`. The orders have 1,000,899 rows and 40 Raw data columns.
  The baseline prepare and explore runs start in fresh Python processes. All measurements
  use the default 2,000 resamples. Some runs overlap the dev tests or another benchmark,
  so their elapsed times give local context for work and growth estimates.
  Peak figures below are each step's traced allocations. Wall times include repeat work
  across sittings and Report writing.
- Prepare of orders took 186.78 seconds and wrote a 927,592-byte Report. Seconds and MiB in
  the final step records were Raw data profile (74.575, 21.1), Cleaning scripts (0, 0),
  type Proposals (0.005, 0.1), column Proposals (0.003, 0.1), data quality (2.875, 177.8),
  transform Proposals (24.340, 38.6), Split Proposal (0.926, 198.4), and Clean dataset export
  (7.848, 370.4).
- Prepare of staffing took 28.03 seconds and wrote a 165,797-byte Report. Seconds and MiB
  were Raw data profile (11.828, 35.5), Cleaning scripts (0, 0), type Proposals (0.001, 0),
  column Proposals (0.001, 0), data quality (0.854, 176.9), transform Proposals (1.849, 38.3),
  Split Proposal (0.813, 190.7), and Clean dataset export (2.484, 207.0).
- The explore run at the 200,000-row default hit the harness's 3,600-second stop while it was
  building Segments and Leads. It had produced no Report. Its completed work in seconds
  and traced MiB was Run plan (4.177, 139.2), dataset and Objective for order value (1.863,
  112.3) and lateness (1.858, 112.3), distributions (23.435, 639.4) and (17.402, 571.8),
  Predictor tests (702.142, 441.3) and (540.334, 386.9), pruning (3.786, 223.5), and
  models for both Targets (573.186, 238.7). The harness's scratch checkout was removed at
  timeout. The capped run is measuring on a separate copy of those same prepared data.
- Periods on the capped build and the same prepared Study took 368.90 seconds and wrote
  a 3,557,857-byte Report. Seconds and traced MiB were Run plan (3.609, 134.8), dated
  Clean dataset (269.502, 193.8), weekly distances (21.335, 219.8), found Periods
  (12.069, 57.5), held-out tests (50.228, 57.6), and Period column Proposal (10.056, 57.2).
- Effects on that Study took 65.70 seconds and wrote a 227,808-byte Report. Seconds and
  traced MiB were Run plan (4.514, 233.9), graphs and Units by Target (7.667, 806.6)
  and (0.001, 0.0), graph checks (8.235, 806.5), graph search (10.105, 806.6), adjustment
  sets (0.004, 0.0) and (0, 0.0), Node effects (9.649, 806.6) and (8.566, 806.6),
  robustness (0.004, 0.0), and Confirmation (7.723, 806.5) and (7.908, 806.6).
- Describe took 809.70 seconds and wrote a 1,302,670-byte Report. Seconds and traced MiB
  were distributions (35.738, 79.2), missingness (2.809, 117.2), associations
  (755.601, 88.1), collinearity (6.884, 225.3), row groups (5.247, 444.0), weekly charts
  (0.028, 0.1), and Confirmation (1.938, 20.7). The wide condition-index table also
  raised a pandas fragmentation warning in this measurement. Commit `ceeffbb` fixes the
  table construction as a separate refactor and adds a 110-Predictor regression.
- The current CI matrix splits the checks at the library floor. Python 3.12 runs the
  million-row memory test and Python 3.13 runs the scaling tests. Both newest-library jobs
  omit those marks. Four completed CI job timings are still needed.

### Scaling analysis

- For performance work from here on, report the work as rows, model terms, Predictor
  counts, and resamples grow. Compare measured growth with the expected complexity and
  state any sampling limits before extrapolating. Use elapsed times as supporting evidence.
- Raw input reads each file in chunks sized by its sampled row width and available memory.
  At fixed width it parses work proportional to total rows. If a chunk holds `B` rows, there
  are about `N/B` chunks and each holds `B` rows' worth of input. Prediction should use the
  same reader so a change in file width or the available memory changes that boundary.
- The recorded quantile cost is `O(I m q² + I q³ + m q²)` for `I` reweighting
  iterations on `m` sampled Training rows and `q` encoded terms. Lowering the cap from
  200,000 to 50,000 quarters the row-dependent terms once both caps bind, at fixed
  `I` and `q`. Doubling `q` multiplies the row-dependent terms by four and the
  cubic term by eight. Rows beyond the cap still add work to reading, preparing, and
  scoring data. This change bounds the fit and its design matrix.
- The benchmark's run record estimated quantile fits with the generic sample size
  of 200,000 rows. Its quantile Model cards recorded 50,000. The cost rule now uses
  the smaller of the Training rows, the requested sample and the quantile cap.
  A completed fit reports its observed sample size in the Run summary. The Dashboard
  estimates from the same rule data. The focused checks passed (697 tests), including
  both quantile fits at and below the cap. The two review axes found no issues.
  The final dev suite passed (5,307 passed and one skipped).
  The [beginner reader](../reports/23-beginner-reader.md) noted that a Dashboard explanation
  of the plateau could save a guide lookup.
- The isolated quantile fit-and-score fixture, with four measures and no category
  expansion, took medians of 0.842, 0.991, and 0.840 seconds at 250,000, 500,000,
  and 1,000,000 rows. The fit stays capped at 50,000 Training rows, while predictions
  still grow with the held-out rows. At 250,000 rows, doubling the measures from
  4 to 8 to 16 took 0.764, 1.524, and 3.005 seconds, about 2× at each doubling
  on this fixture. Those ratios cover the whole fit-and-score path. They do not
  bound the solver's growth for wider encoded designs with more iterations.
- The Predictor tests already used 1,242.476 seconds for two Targets, and the quantile cap
  leaves that work alone. Resampling-driven tests repeat over each Target–Predictor pair,
  with work that grows with the number of resamples and the rows or Units processed in each.
  Increasing rows or Predictor count can therefore push the whole run past its budget even
  with bounded quantile fits.
- Describe enumerates up to `p(p-1)/2` pairs for `p` eligible columns. Doubling width
  nearly quadruples pair evaluations at fixed row count and case mix. At this width,
  associations accounted for about 93% of the observed elapsed time. Consolidating the
  condition-index table removes the fragmentation warning with the same values and
  avoids incremental pandas inserts. It leaves Describe's pair count as it was.
- The two review axes confirmed the cap and sample reuse. The above-cap test now also
  compares coefficients to a direct fit on the reported sample. The guide sources
  describe the cap, with regeneration owned by the release check.
  [Beginner reader](../reports/23-beginner-reader.md) read the changed wording, and the
  three wording stops were fixed.
- The repository, suite model, and Model card checks passed in the isolated worktree
  with `--full` (1,343 passed and one expected failure). This includes both quantile
  scaling tests. The complete dev suite and CI results are separate checks.
- Dev's full run passed 5,374 checks, with one skipped and one expected failure. Three
  timing-only checks exceeded their ratio in the concurrent run (drawing a box plot,
  building model rows with fills, and fitting linear SVR at twice the width). All three
  passed in the isolated rerun. Their thresholds are recorded in the test suite.
- In the capped explore run, the two Predictor test pieces had already taken 1,825.146
  seconds before models started. The models piece took 586.308 seconds and peaked at
  213.0 MiB in traced allocations. The 200,000-row baseline recorded 573.186 seconds and
  238.7 MiB. Both runs overlapped other work at some point, and the models piece includes
  other fits and scoring. The timings alone cannot isolate the cap's effect.
  CI evidence is pending.
- The capped run wrote four quantile Model cards for order value (median and 90th
  percentile, each on the full and pruned Predictors). Each records 50,000 sampled
  rows from 353,210 eligible Training rows, with the same recorded seed and method.
- When the capped run continued through Decisions, the models piece ran again. The new
  completed record lists 1,597.398 seconds and 370.7 MiB. The cap bounds the quantile
  sample for each fit. It does not bound how many other fits the accepted Decisions add
  or how often the models step runs.
- The capped run still exceeded the 30-minute budget. It was stopped during
  Segments and Leads, before it wrote a finished Report. The final completed records before
  that step show the Run plan (5.982 seconds, 139.2 MiB), dataset and Objective
  (3.024, 112.3) and (3.648, 112.3), distributions (38.160, 639.4) and
  (25.804, 571.8), Predictor tests (1,132.982, 441.3) and (692.164, 386.9), and
  collinearity and pruning (4.650, 223.5), followed by the models record above.

### Explore follow-up under G9

- Dev CI run `47836478231` measured commit `e45f081`. The Python 3.12 library-floor
  job passed in 28 min 49 s, including the Linux memory check. Python 3.13 at the floor
  failed in 12 min 41 s because the dual SVR timing check unexpectedly passed under a strict
  expected-failure marker. The newest-library jobs failed in 20 min 26 s on Python 3.12 and
  20 min 10 s on Python 3.13. Both reached the same pandas warning when the prediction
  test supplied a category absent from the Training data. The 30-minute matrix gate
  requires another run with the fixes.
- The repair runs the ordinary timing assertion on CI. Locally it treats only a linear
  SVR timing result above the local bound as expected. The prediction repair applies the
  saved vocabulary after pooling and fills. Both focused regressions and the repository
  tree check passed locally.

- The user kept the 30-minute requirement. A synthetic numeric Segment exercised the
  existing interval kernel with three rows per Unit and unchanged statistics. At 100
  resamples, growing from 4,000 to 8,000 to 16,000 rows moved 1.2, 2.4 and 4.8 million
  row-weight cells through the three quantile calls. At 16,000 rows, doubling to 200
  resamples processed 9.6 million cells. Median elapsed ratios for these doublings were
  1.97×, 2.22× and 2.00×. The widest individual quantile batch stayed within 1,048,576
  row-weight cells. The count describes one intermediate array in the larger process.
- At the measured Explore run's largest 184,337-row Validation part and 2,000 resamples,
  a numeric model's overall row alone would process about 1.11 billion row-weight cells
  through those three quantile calls. Each Segment adds work proportional to its own rows,
  including rows shared by different Segments. Every compared model needs its own table.
  The instrumented kernel measures this part of the cost. A whole-run forecast needs work
  measurements across the other steps too.
- Two candidates preserve the analysis defaults. Reuse each statistic's stable sort order
  across its resample batches, and investigate reusing verified saved fits in later Explore
  steps that currently refit models. Compare the same predictions and interval endpoints
  before measuring the whole Workflow again. Reusing the sorts leaves the row-weight scans
  in place. Reusing fits leaves the Predictor tests and Segment scoring in place.
- A local sort-reuse prototype reproduced all five intervals exactly on
  tied synthetic values at 16,000 and 64,000 rows with 200 resamples each. It removed the
  per-batch sorts by doing three stable sorts per Segment and model. The measured speedup
  was about 1.00× and 1.15× respectively, including the three sorts. The prototype ran in
  an isolated harness. The remaining row-weight work still scales with rows times resamples.

### Hosted workload and growth

- The first bundled sweep on `0d1d6a5` passed both newest-library jobs and the
  Python 3.13 minimum-library scaling job. The Python 3.12 minimum-library job
  was cancelled at its 30-minute runner limit. Its memory result is unverified.
- The user asked to reduce the hosted workload and validate growth independently.
  The Linux Workflow memory fixture now uses roughly 500,000 rows and retains its
  40-column workload, workflow settings, memory ceilings and Report checks. The
  narrow row and count sweeps still include 250,000 to 500,000 rows where applicable.
  The absolute memory ceilings are measured at the new fixture size. A direct
  million-row stress measurement is still available through the same fixture builder.
  Some Training fits may now fall below their 200,000-row sample cap. The focused
  streamed-fit tests still cover the capped path.
- The seeded generator produced 250,467, 500,785 and 1,000,899 orders at the three
  checked scales, each with the same 4,386 site-days. The hosted Raw fixture has
  exactly 40 columns.
- The CI job still has a 30-minute runner limit. The memory fixture no longer makes
  a second assertion on elapsed time for its combined subprocesses. The reduced
  CI fixture is independent of the million-row product measurements under G9.
- The scaling helper records measured ratios and the active bounds. A local
  serial run of the seven Segment scaling checks passed. Period construction grew
  1.94 times when rows doubled, 1.05 times when levels doubled, and 2.05 times when
  Period columns doubled. The minimum-library scaling job shows these ratios in
  pytest's passing output, with its own shared-runner allowance.

- The 500,785-row hosted fixture in run `47861953354` still hit the Linux runner limit.
  The other three jobs passed, including the scaling job. The isolated local scaling run
  passed 68 tests and recorded one expected failure. Stage 17 can proceed under the user's
  growth-first direction. The final hosted memory fixture uses 250,467 Raw rows at the
  same 40-column width and the same ceilings. The separate tests retain their row-doubling
  range. The final sweep will verify the Linux peak memory check.

### Describe follow-up

- Tests phase: `test_categorical_pair_bootstraps_run_only_on_the_reported_sample` exercises the Describe associations step on the example Study, checks the full-Training ranks and seeded sampled intervals, and fails because it bootstraps 40 extra tables before ranking the five displayed categorical pairs.
- Implement phase: Describe ranks the full-Training pair estimates, then computes intervals for
  up to 30 selected pairs on the same seeded sample, capped at 200,000 Training rows. A pair of
  numeric columns may get two intervals. This removes the resampling multiplier from the
  ranking pass. Cramér's V resamples table cells, and eta resamples rows when its interval
  requires a bootstrap. The ranking still evaluates up to `p(p-1)/2` pairs for `p` columns.
  A pair that ranks values or sorts them into groups takes up to `O(N log N)` point work for
  `N` Training rows. Peak memory is `O(N + p² + c1*c2)` for one live pair and the results
  table, where `c1` and `c2` count the category levels in a dense contingency table.
- Review fixes: Documented the estimates-only return values for the association measures and
  eta squared. Added a focused regression in `tests/toolbox/test_associations.py` for a small,
  skewed pair with a singleton level. It checks that skipping the eta bootstrap preserves
  the point fields and that requesting a numeric confidence level still computes the interval.

### Describe at the default size

- The estimate-first association candidate completed a synthetic Study with 1,000,899 Raw
  orders by 40 columns and 2,000 resamples. The Clean data included 69 columns after
  prepare. The seven measured steps took 374.938 seconds, with a 2,841,739-byte Report and
  a maximum traced step peak of 444.0 MiB. The run satisfies the 10-minute Describe budget.
- Associations used 183.535 seconds and 87.9 MiB. They ranked all eligible pairs from 52
  columns and 657,354 Training rows, then computed intervals for 30 pairs at up to 200,000
  sampled rows. The earlier associations measurement was 755.601 seconds and 88.1 MiB.
  The earlier run had no weekly chart output; the new run includes 68 weeks, so the
  whole-run times and Report sizes describe different chart workloads.
- This replaces interval work over all eligible pairs with interval work over the selected
  pairs. The point-estimate pass still scales with the number of eligible pairs and their
  row counts. Bootstrap work scales with the selected count, the capped rows and resamples.
  Parity checks compare returned estimates and intervals on finite, tied and missing data.

- The reduced-resample verification profile in ticket 54 exposed a separate estimate defect:
  the shared Run summary could use 2,000 resamples in its cost formula even when the
  Workflow ran at another configured confidence. The Run plan and recorded summaries now
  take the count from the same confidence-to-resamples function as the analysis. A step's
  explicit count still takes precedence. The focused Run summary and registry checks passed,
  including 99% confidence and the 20-resample verification setting.

### Winner checks work in ticket 53

- Ranking stability in the current 53 candidate retains two ranking values for each
  mapped model and Unit draw from the scoring that was already required. Ranking work
  grows with mapped models times resamples. The original fit and Unit draw stream supply
  both values for a newly scored run. Older checkpoints can replay a missing rank series.
- Lead intervals reuse the same seeded Unit sample and batch the bins within a working
  bound. The replay work grows with resamples times both the number of distinct Units
  per batch and the sum of the Units in each bin. Overlapping Segments count in each bin
  they belong to. At 159,208 distinct Confirmation Units and 2,000 draws, one replay can
  generate 318,416,000 sampled Units before bin calculations. Storage holds one bounded
  batch at a time. Growth in the bin and model counts is checked
  separately from the wall time of a full Explore.

### Explore with rank reuse and the normal resample count

- The 1,000,899-row, 40-Raw-column Study ran with 2,000 resamples and the approved
  50,000-row quantile fit cap. The Predictor pieces took 341.236 and 464.065 seconds
  (805.301 total, 0.44 times the earlier 1,825.146-second combined observation).
  The earlier measurement overlapped other work. Paired rank and Predictor-grid checks
  verified the same seeded endpoints and ledgers before this whole-run measurement.
- The completed steps before Models recorded Run plan 4.288 seconds (139.2 MiB traced),
  inputs 1.809 and 1.868 seconds (112.3 MiB each), distributions 23.580 and 17.098
  seconds (639.4 and 571.8 MiB), and collinearity 4.191 seconds (223.4 MiB).
  The Predictor pieces peaked at 441.3 and 386.9 MiB.
- The first Models pass finished in 372.476 seconds at 213.0 MiB. The benchmark accepted
  six additional model proposals and two fill Decisions. A second Models pass was
  still running at the 30-minute limit. It left no completed Report, Segments or
  Confirmation measurement. The attempted second pass used the rest of the budget, about
  566 seconds, without completing. That is a lower bound for the added-model and fill
  workload on this fixture, about 1.5 times the first Models pass on its own. A completed
  estimate needs a separate measurement for the accepted models and fills.
- The user set G9's budget scope to the default model sweep on 2026-12-07. Accepted
  model additions and fills are estimated separately. On a copy of the existing benchmark
  Study, all eight optional Proposals were rejected. The fingerprint checks confirm that
  rejecting an optional model or fill preserves the Models checkpoint, while accepting a
  fill changes that checkpoint. The copied run retains its completed default Models pass
  and all earlier steps. The earlier run used 1,234 seconds through Models. The continuation
  reached the remaining limit of 566 seconds while Segments and Leads was still running,
  with no completed Segments checkpoint or Report. Confirmation was not reached. The
  default sweep exceeds the 30-minute budget with the approved quantile cap. This is a
  checkpoint-resumed lower bound, with unchanged model and resample defaults.

### Growth checks and review

- At 32 resamples, the many-group rank interval grew 2.11 times from 250,000 to 500,000
  rows. Doubling from 32 to 64 resamples at 250,000 rows took 1.87 times as long and stayed
  within the flat-peak bound. Reusing order removes the sort from each draw. The value counts
  and midranks still take a pass over the rows and distinct values on every draw.
- The Describe pairs step with numeric and categorical columns grew 1.35 times from 250,000
  to 500,000 rows, with the interval sample cap binding at both sizes. Doubling the number
  of candidate pairs from three to six at a fixed row count took 2.05 times as long and
  stayed within the flat-peak bound. These checks use 32 resamples to measure growth of the
  same work; the million-row measurements use the default 2,000.
- Standards and Spec reviews found the confidence reader, retained-pair sort and bootstrap
  buffers, repeated Proposal prefixes, missing mixed-pair and rank growth checks, and scope
  documentation. The active confidence and shared Proposal prefixes now feed the actual
  operations and estimates, the cost includes the sort and buffers, and the new growth
  checks passed. The remaining hosted memory result belongs to the planned final CI sweep.
- The [beginner reader](../reports/23-beginner-reader.md) read the real million-row Describe
  Report, its notebook, the cost wording and the profiling guide. The guide now explains how
  to compare matched Explore measurements and the Report describes what its work counts can
  tell a reader about growth. The release check carries the older Describe wording findings.
- The pre-commit pytest suite passed with 5,380 tests and one SciPy-floor skip. The focused
  checks after the final Run summary wording change passed 36 tests.

### Matched runtime profiles

- Both serial profiles passed at `f776ee6`, with the same 40 Raw columns, seeds, package
  versions and 20 resamples. Each size was observed once. The default sweep baseline is the
  six runs at 12,548 Raw rows, about 128 seconds on the measurement machine. The additions run
  accepted four optional models and two fill choices at each size and wrote 24 Model cards
  where the default run wrote 16.

  | Raw rows | Default sweep / baseline | Explore with additions / default Explore | Stated Explore operations with additions / default Explore |
  | ---: | ---: | ---: | ---: |
  | 6,327 | 0.94× | 1.56× | 2.63× |
  | 12,548 | 1.00× | 1.47× | 2.56× |
  | 25,068 | 1.15× | 1.57× | 2.56× |

- The stated operation counts use each Step's cost formula. The elapsed ratios include
  reruns after the Model and fill Decisions. The smaller workloads use different fit routes
  and one hundredth of the normal resample count. Keep their ratios with those workload
  conditions when citing them. The 2,000-resample results at size remain lower bounds.
- The two local profiles are `eda-runtime-default-f776ee6-20.json` (SHA-256
  `daef3fba641bdb736700fa73e30a08ec5cd10bf632beb1ec3aa311779e62399f`) and
  `eda-runtime-additions-f776ee6-20.json` (SHA-256
  `ede38d0def9d09549227c7b9f55a604c548290823438b6f5ac7fea194e8b9a30`).

### Newest-library compatibility

- Both newest-library jobs in [the final sweep at `f776ee6`](https://github.com/EdgyPage/EDA_Helper/actions/runs/47904299545)
  failed at the same Kruskal-Wallis call. SciPy 1.18.1 fails when given numeric object arrays.
  Epsilon squared now encodes their observed ranks once as native numbers and preserves the
  ties, group boundaries and NaN positions. The ordinary numeric-array path is unchanged.
- The regression checks cover large integers beyond float precision and missing positions.
  All 56 local floor effect-size checks and 180 checks with the exact newest-library pins
  passed. The Standards and Spec follow-up reviews confirmed the conversion and seeded draws.
- The Python 3.12 minimum-library job was canceled at its 30-minute runner limit with the
  250,000-row hosted memory fixture. The retry uses about 100,000 rows with the same 40 Raw
  columns, Workflow steps and settings, and 1 GiB per-Step and 2 GiB process ceilings.
  The 250,000-to-500,000-row growth checks and the separate million-row stress results still
  supply evidence at those larger sizes.

### Passing dev matrix

- All four jobs passed on `ac293f4` in [run 47911170414](https://github.com/EdgyPage/EDA_Helper/actions/runs/47911170414).
  Runner observations were 14m 12s for Python 3.12 at the library floor, 20m 12s for Python
  3.12 with newest libraries, 17m 37s for Python 3.13 at the floor, and 20m 39s for Python
  3.13 with newest libraries. The local floor suite passed 5,457 tests with one expected skip.
- The Linux memory job passed with 100,326 orders and 40 Raw columns. It includes all five
  Workflows across six runs, including Prepare for orders and staffing. Its 1 GiB traced
  allocation and 2 GiB resident memory checks apply to that hosted fixture.
- On the [Linux scaling job](https://github.com/EdgyPage/EDA_Helper/actions/runs/47911170414/job/146948713619),
  the rank interval took 2.21 times as long when rows doubled from 250,000 to 500,000 and
  1.80 times as long when resamples doubled from 32 to 64. Mixed Describe pairs took 1.32
  times as long for the same row doubling with the interval sample cap binding at both
  sizes, and 2.16 times as long when candidate pairs doubled from three to six.
- G9's at-size record remains the observed lower bound. At 2,000 resamples, the default
  Explore sweep reached 30 minutes during Segments and Leads before Confirmation. The
  paired reduced-resample profiles record the separate cost of accepting additions.

### For CHANGES.md

- Describe calculates intervals only for the strongest associations it shows with intervals.
  Explore reuses the observed value order for seeded rank resamples and keeps the Models
  checkpoint when optional model and fill Proposals are declined. Run summaries use the
  run's resample count in their work estimates.
