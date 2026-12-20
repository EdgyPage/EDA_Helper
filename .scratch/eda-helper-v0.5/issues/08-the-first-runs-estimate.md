# 08: A first run's estimate

Type: task
Status: open
Blocked by: 02, 03, 04

## What to build

[D16](../decisions.md#d16---a-first-runs-estimate). The Run plan's time estimate
(`run_plan.py`, `run_summary.estimate_text`, `table:run-plan-estimate`) reads only the
Study's earlier finished runs, so a first run gets "can't estimate yet": the full build's
explore, seven hours long, stated no time.

- **Shipped rates.** A rate for each method, in seconds per million Operations, taken from
  02's committed Runtime profile, in one file the Toolbox ships (listed in
  `tools/toolbox_registry.py`; beside `rules.json`'s stated costs, or in it). The profile's
  tool writes the file, so a new baseline updates it in one step.
- **The estimate.** With no earlier finished runs, the Run plan multiplies each method's
  stated Operations by its shipped rate and says so: "about 3 hours on the reference machine
  (1 to 6)". Its range comes from the spread of the profile's rates. Once the Study has
  finished runs, their rates replace the shipped ones, as today.
- **Nothing about the computer.** The rates name no machine; the file says only that they
  were measured on the reference machine at a commit. The Run summary's rule (`CONTEXT.md`)
  holds.
- The models step's estimate counts the pass after its Decision as 04 leaves it.

## Files

- `eda_helper/run_plan.py` and `eda_helper/run_summary.py` (the estimate and its text),
  `eda_helper/rules.json` or a new shipped rates file beside it,
  `eda_helper/runtime_growth.py` (the profile's tool writes the rates), and
  `tools/toolbox_registry.py` only for a new shipped file.
- `tests/toolbox/test_run_plan.py`, `test_run_summary.py`, `test_runtime_growth.py`,
  `tests/repo/test_toolbox_registry.py` only as the registry needs.
- `tools/test_registry.py`, `CONTEXT.md` and `docs/runtime-growth.md` as the maintainer's answers say.
- This ticket.

## Done when

- A first explore walk's Run plan states a time with its range, read from the shipped rates;
  a walk with an earlier finished run reads that run's rates, as now.
- The full build's every-model explore, estimated from the shipped rates, lands within the
  stated range of 02's measured time; the Answer gives both.
- The byte check passes but for the Run plan's estimate table and its sentence, this
  ticket's change, listed in the Answer.

## Comments

- Tests phase: `test_runtime_growth.py`'s shipped-rates tests (`test_the_tool_writes_each_step_s_seconds_per_million_operations`, `test_the_rates_say_only_the_reference_machine_and_the_commit`, `test_the_shipped_rates_are_what_the_tool_writes_from_the_latest_profile`) pin the seam `python -m eda_helper.runtime_growth PROFILE.json --rates RATES.json`, writing `eda_helper/rates.json` as `{"rates": {workflow: {step: {"low", "median", "high"}}}, ...}` in seconds per million Operations over the profile's runs (a piece with no operations left out), naming only "reference machine" and the commit; `test_run_plan.py`'s `test_a_first_run_s_plan_states_a_time_from_the_shipped_rates`, `test_a_first_run_s_summary_says_its_plan_estimated_on_the_reference_machine` and `test_a_finished_run_of_another_workflow_leaves_the_shipped_rates` (replacing the two no-finished-run tests, whose "no minutes" the ticket makes wrong) pin the Run plan's table, Proposal and `run_summary.estimate_text` ("about X on the reference machine (a to b)"), and `test_after_three_runs...` now checks a Study's runs replace them; `test_run_summary.py::test_an_estimate_of_hours_reads_in_hours` pins the example's hours. Not pinned: whether the 3x "can't estimate yet" rule applies to shipped rates (the ticket's "(1 to 6)" suggests not), the models step's post-Decision pass, and the Answer's measured comparison.
- Implement phase: `runtime_growth --rates` (`shipped_rates`) writes `eda_helper/rates.json` from `runtime-history/2026-12-19-a559956.json` (a new shipped file, listed in `tools/toolbox_registry.py`); `run_summary.shipped_rates` reads it, and the Run plan uses it when the Study has no finished run of the Workflow, marking the estimate table's new `rates_from` column ("the reference machine" or "this Study's finished runs"), which `estimate_text` reads to add "on the reference machine". Choices left open: the 3x "can't estimate yet" rule doesn't apply to shipped rates (their range is the reference machine's own spread, stated however wide, as the ticket's "(1 to 6)"); `_time_text` now reads in hours from an hour up, in every Run summary sentence; the models step's post-Decision pass is whatever the profile's pieces counted, with no extra handling. Left for the maintainer: `docs/runtime-growth.md` doesn't yet say to run `--rates` after a new baseline.
- Fix phase: `run_summary.shipped_rates` builds its table with `DataFrame.from_dict` and a rename, not a nested comprehension (the standard's dense-comprehension rule). Left for the maintainer (outside Files, not a routine edit): `tools/test_registry.py`'s `NON_PYTHON_TESTS` needs `"rates.json": ("tests/toolbox/test_run_plan.py", "tests/toolbox/test_runtime_growth.py")` for the new shipped file, which `tests/repo/test_test_registry.py::test_every_non_python_toolbox_file_is_mapped_to_tests_that_exist` requires.
- Review-fix phase: dropped the "(D16)" citation from `run_summary.py`; renamed the writer `runtime_growth.rates_from_profile` (so `shipped_rates` names only the reader), its nested loop now one pass over the profile's runs with `_spread`, and `_run_rates` checks its `pieces` are a list of dicts before reading them; `SHIPPED_COLUMNS` maps the file's low/median/high to `ESTIMATE_SECONDS` once (no inversion); `run_summary.is_from_shipped_rates` is the one test of `RATES_FROM`, used by `estimate_text` (`is_shipped`) and `run_plan._estimate_sentence` (`first_run_note`); `main`'s guard reads `is_preview`; the `.reindex` fallback has a comment saying an unmeasured step leaves no total. `eda_helper/rates.json` regenerates byte-identical from `runtime-history/2026-12-19-a559956.json`.
- Rows for the one-function table: `run_summary.shipped_rates` (a Workflow's shipped rates, read from `rates.json`); `run_summary.is_from_shipped_rates` (whether a Run plan estimate uses the shipped rates); `runtime_growth.rates_from_profile` (the shipped rates written from a Runtime profile); `runtime_growth._run_rates` (a measured run's seconds per million Operations per step).
- Estimate against measured, within 02's profile (scale 0.05; explore, counted pieces' seconds vs the shipped rates times each run's Operations, low/median/high): 2,504 orders measured 1,852 s, estimate 999/1,822/1,890; 5,010 orders 3,083 s, estimate 1,615/3,018/3,158; 9,941 orders 4,357 s, estimate 4,356/7,894/8,195. Each lands in its range; the run's whole seconds (2,420, 3,668, 5,865) include uncounted Report time. The full build's every-model explore comparison Done when asks for has no measured full-build time in 02's profile, so it is left for the Answer/maintainer.
- Declined: `runtime_growth` importing `run_summary.MILLION` and `REFERENCE_MACHINE` stays, since the writer and reader must share one unit and one machine name; the 3x rule off for shipped rates and hours from an hour up in every Run summary sentence stay (the ticket's "about 3 hours ... (1 to 6)" needs both), for the beginner reader to see; the byte check and its list of changed outputs (the estimate table's `rates_from` column, its sentence, and the hours wording) are the finish phase's to run and record; the models step's post-Decision pass is whatever 04's code times into the profile's pieces, which the rates read unchanged.
- Left for the maintainer (outside Files): a `CONTEXT.md` entry for "reference machine"; `docs/runtime-growth.md` saying to run `--rates` after a new baseline; `tools/test_registry.py`'s `NON_PYTHON_TESTS` row for `rates.json`, which `tests/repo/test_test_registry.py::test_every_non_python_toolbox_file_is_mapped_to_tests_that_exist` needs to pass.
- Wording phase: the beginner reader's report is [reports/08-beginner-reader.md](../reports/08-beginner-reader.md) (its absolute paths written as `<user folder>`/`<scratchpad>`, as git holds none). Fixed its small stops: the `run_plan` docstring says the 3-times rule isn't applied to shipped rates (stop 5); the fallback "Some counted steps lack earlier rates" now reads "have no seconds per operation to estimate from" (stop 8, first half); the Run summary caption says the reference machine an estimate names is the one the shipped rates were measured on (stop 4); `runtime_growth`'s docstring and `--rates` help say writing the rates is the maintainer's step after a new baseline (stop 10). Left for the user, as they change what a sentence claims: stops 1-3, 6, 7, 8's second fallback, 9, and the four over-claiming sentences; and the `CONTEXT.md` "reference machine" entry (stop 3).
- Finish phase: not committed; the suite fails at `tests/repo/test_test_registry.py::test_every_non_python_toolbox_file_is_mapped_to_tests_that_exist` until `tools/test_registry.py` maps `rates.json` (outside Files, the maintainer's). The byte check and the full-build comparison are not yet run.
- Maintainer's answers to the first build's questions (wording the user may still overrule):
  - **Files add** `tools/test_registry.py` (the `NON_PYTHON_TESTS` row mapping `rates.json` to
    `tests/toolbox/test_run_plan.py` and `test_runtime_growth.py`), `CONTEXT.md` (a "Reference
    machine" entry) and `docs/runtime-growth.md` (run `runtime_growth --rates
    eda_helper/rates.json` after committing a new baseline).
  - **No "about 0 seconds (0 to 0)".** An estimate under a minute reads "under a minute on the
    reference machine". Where shipped rates cover only some of the steps, the sentence says how
    many steps it counts ("for the 2 of 9 steps it has rates for").
  - **The range has its unit** ("about 3 hours on the reference machine (1 to 6 hours)") and
    says what it is: the spread of the reference machine's measured runs, not an interval.
  - **Reference machine**: the CONTEXT.md entry, and one sentence after the estimate: a slower
    or busier computer takes longer, and the Study's own finished runs replace these rates.
  - **The fallback sentence** that says there are "no seconds per operation" when shipped rates
    exist but miss a step is made true: it names the steps with no rate.
  - **The two Proposal sentences** (a baseline and another run are needed before a time
    comparison, then a time) are reconciled: the comparison of two runs needs two runs; the
    estimate stands alone.
  - `rates_from` is blank on rows that count no seconds.
  - Kept as built: the 3x "can't estimate yet" rule stays off for shipped rates; times read in
    hours from 1 hour up; `cleaning_scripts`' 0.0 rate; the commit named in `rates.json` (dev
    provenance).
  - **Done when's comparison** is the one inside the profile (each of 02's three runs lands in
    its range), stated in the Answer; the profile on 04's code (`runtime-history/`, being
    measured) is compared once it lands.
  - The byte check is the finish phase's: run `tools/byte_check.py check <base>` on the
    ticket's commit and list the changed outputs in the Answer.
