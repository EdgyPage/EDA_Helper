# Performance at size: the budget and CI

Type: task
Status: open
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
