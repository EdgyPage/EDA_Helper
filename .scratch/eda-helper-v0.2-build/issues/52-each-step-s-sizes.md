# Each step's sizes, so every stated cost is counted

Type: task
Status: resolved
Blocked by: 14, 15, 17

## What to build

Ticket 14's Run summary fills a step's stated cost (`costs.step_cost_of`) only with the sizes
the runner can read for itself: the rows of each part, the columns, Targets, Predictors,
measures, Grouping columns and graphs. A cost that reads any other size (each model's fits,
the test grid's pairs by kind, `q`, `k`, `K`, Segments, weeks, searches, Units) shows its big O
with the known sizes filled in, says which are "not known", and leaves its operations
uncounted. A size is never taken as 0, so a count never comes out silently low. Ticket 18's
seconds per operation needs every step counted. Found by ticket 14's builder; the maintainer
placed it here (2026-12-05).

- `StepResult` gains one field, the sizes the step met, by the names in `rules.json`'s
  `costs.sizes` (such as `{"q": 40, "lda_fits": 3}`). Every step fills it with what it
  actually ran: its own counts, never the cap's default, where it knows the count.
- Each `steps_*.py` fills the field for each of its steps: prepare, describe, explore,
  effects and periods.
- The Run summary reads the field after the runner's own sizes, so a step's count is read
  before anything inferred. A size still missing stays "not known", as 14 shows it.
- A test holds that each step of each Workflow, run on the example Study, leaves no size its
  stated cost reads "not known".

## Files

- `eda_helper/records.py` (the one field)
- `eda_helper/steps_prepare.py`, `steps_describe.py`, `steps_explore.py`, `steps_effects.py`,
  `steps_periods.py` (filling it)
- `eda_helper/run_summary.py` (reading it)
- `tests/toolbox/test_records.py`, `test_steps_prepare.py`, `test_steps_describe.py`,
  `test_steps_explore.py`, `test_steps_effects.py`, `test_steps_periods.py`,
  `test_run_summary.py`

## Implements

D05 Q11 and D07 Q5 (each piece's stated work, counted), for D07 Q6 and Q7 (the time estimate).

## Done when

- `.venv/Scripts/python -m pytest` passes, then `--full` (it touches every Workflow's run).
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- Nothing a user sees changes but counts that were "not known"; the beginner reader reads a
  Run summary once.
- Nothing that ships names a ticket or "the work computer".

## Comments

- Tests phase: `StepResult.sizes` (test_records.py); `run_summary.sizes_of(run_file, datasets, step_sizes=...)` reading the step's counts over the runner's (test_run_summary.py, with the `recorded_lines` and `stated_work_not_counted` helpers over `run-record.json`); and, through each Workflow's run, no line "not known" (test_steps_prepare/explore/periods/effects.py on their module runs, new test_steps_describe.py on the example Study), with prepare's rows and columns, explore's naive_bayes fits and describe's columns described never 0. The builder also needs `run.py` (pass the result's sizes to `sizes_of`) and `run_plan.add_result` (merge a dict field), both outside Files.
- Implement phase: `StepResult.sizes` (records.py); `sizes_of(..., step_sizes=)` reads the step's counts over the runner's, and run_summary.py holds the shared size readers (`model_sizes_of`: each model's fits, 0 for those not fitted, `q` after pooling and `K`; `weeks_of`; `gathered_sizes`: counts over every Target summed, the rest the most); each steps_*.py fills its sizes, explore's and periods' multi-Target steps gathering them. Choices the ticket left open: prepare gives the Raw data's `n` and `c` on every step, cleaning_scripts too when it runs no script; a piece that builds nothing (effects' non-first Target in graphs_and_units and adjustment_sets) gives `u` or `nodes` 0; describe's stubs give the sizes of the columns they describe (`p` every column but `part`, `p_m`, `k`, `q` capped at 50 levels a category, `W` of the period columns) and `strongest_pairs` 0, since they measure nothing yet; `u` in effects is the whole Unit table. Left for the maintainer, outside Files: `run_plan.add_result` must merge the dict field (`result.sizes.update(other.sizes)`; the list `extend` crashes on it), `run.py` must pass `step_sizes=result.sizes` to `sizes_of`, `workflows.py` must add `"inputs"` to the reads of describe's associations, collinearity, row_groups and weekly_charts (then regenerate `docs/workflows.md`), and `tests/toolbox/test_workflows.py`'s `test_each_describe_step_says_its_job_and_finds_nothing_yet` must no longer expect `StepResult()` from describe's stubs. Checked with the first three patched in by a scratch pytest plugin: the touched test files pass, and the rest of the plain suite passes but for the describe-stub test and docs/workflows.md, which those edits update.
- Fix phase: every failure listed traces to an edit outside Files, so none was made: `run_plan.add_result` crashes extending the dict `sizes` (nearly every failure and setup error); describe's steps get no `inputs` section since `workflows.py` does not list it in their reads (test_steps_describe.py); and `test_workflows.py`'s describe-stub test still expects `StepResult()`. All three wait for the maintainer, as the implement phase noted.
- Second fix phase: the same three failures, each still caused only outside Files (`run_plan.add_result` needs `result.sizes.update(other.sizes)` in place of the list `extend` for the dict field; `workflows.py` must list `"inputs"` in describe's step reads and regenerate `docs/workflows.md`; `test_workflows.py`'s describe-stub test must stop expecting `StepResult()`), so nothing was edited; a step-local merge or a stub that hides its sizes from an empty run file would only mask them.
- Third fix phase: unchanged; the three causes are still outside Files (`run_plan.add_result`, `workflows.py` reads for describe plus `docs/workflows.md`, `test_workflows.py`'s describe-stub test, and `run.py` passing `step_sizes=`), so nothing was edited. The ticket's Files should take these four, or the maintainer make them.
- Fourth fix phase: unchanged, nothing edited; the same causes sit outside Files (`run_plan.add_result`, `run.py`'s `step_sizes=`, `workflows.py`'s describe reads with `docs/workflows.md`, `test_workflows.py`'s describe-stub test).
- Fifth fix phase: unchanged, nothing edited; the causes still sit outside Files (`run_plan.add_result`, `run.py`'s `step_sizes=`, `workflows.py`'s describe reads with `docs/workflows.md`, `test_workflows.py`'s describe-stub test).
- Sixth fix phase: unchanged, nothing edited; the causes still sit outside Files (`run_plan.add_result` with its test in test_run_plan.py, `run.py`'s `step_sizes=`, `workflows.py`'s describe reads with `docs/workflows.md`, `test_workflows.py`'s describe-stub test).
- Review fixes phase: describe imports explore's `CATEGORY_TYPES` instead of a second copy; periods' Leads give their sizes back (`_add_leads` a list, `_add_column_leads` one dict) and `dated_clean_dataset` gathers them once, as `held_out_tests` does, and explore's collinearity gathers its `q` the same way, so no step mutates `result.sizes`; the Segments' sizes have one builder, explore's `segment_sizes_of` (made public), which periods' Leads call; `again` is `segments_later`, and `_for_each_target`'s docstring says how its sizes are gathered. The touched test files and `tests/repo` pass, with the outside-Files wiring patched in by a scratch pytest plugin.
- Declined (standards 2, `q` three ways): each source differs (pooled `ModelRows` levels, the VIF table's `df`, describe's raw levels capped), and what they share is "1 +", so one function would be shallower than its callers; `run_summary._terms_of` does repeat the length of `suite_models._terms_of`, which is private and outside Files: for the maintainer, a public `suite_models` terms count would let run_summary call it.
- Declined (standards 4, describe's reads): the ticket asks each step for what it ran, and `W` needs the period column's dates; the reads are one memory-mapped column per dataset and the small column index and level files, once a step.
- Declined (smell, run_summary on the modelling layer): a `sizes` module is a new file outside Files; for the maintainer if wanted.
- Declined (smells, string keys, magic zeros, `step_sizes=None`): the keys are `rules.json`'s size names, which `costs` reads by string; the zeros are real counts of work not done (a stub measures no pair, a non-first Target builds no Units); `run.py`, outside Files, does not yet pass `step_sizes`, so the default keeps its call working until the maintainer wires it.
- Declined (smell, `_clean_folders_of` feature envy): a one-line join of the Run file's names, used only by describe.
- Spec review: `run.py`, `run_plan.add_result`, `workflows.py` with `docs/workflows.md`, and `test_workflows.py`'s describe-stub test are outside Files and left for the maintainer, as earlier phases noted; the beginner reader's pass and prepare's Raw-data rows by columns (user-visible caption change) are the maintainer's to run and confirm.
- Seventh fix phase: `segment_sizes_of` moved from steps_explore.py to run_summary.py with the other shared size readers, so the explore steps file holds only steps again (test_workflows.py's file-order test passes); every other failure (49 in test_steps_explore/periods.py, all the `add_result` dict `extend`) and the describe-stub test in test_workflows.py still sit outside Files, unedited.
- Eighth fix phase: unchanged, nothing edited; every listed failure still traces to an edit outside Files (`run_plan.add_result` extending the dict `sizes`, with its test in test_run_plan.py; `run.py`'s `step_sizes=`; `workflows.py`'s describe reads with `docs/workflows.md`; `test_workflows.py`'s describe-stub test).
- Ninth fix phase: unchanged, nothing edited; every listed failure still traces to an edit outside Files (`run_plan.add_result` extending the dict `sizes`; `run.py`'s `step_sizes=`; `workflows.py`'s describe reads with `docs/workflows.md`; `test_workflows.py`'s describe-stub test).
- Tenth fix phase: nothing edited. The two timing tests (odds ratio's rows, unit-resampled interval's resamples) pass run alone, so they were load noise; test_run.py's record test fails on `run_plan.add_result` extending the dict `sizes`, and the `run_file={}` KeyError and `StepResult()` mismatch are test_workflows.py's describe-stub test; all still outside Files with `run.py`'s `step_sizes=` and `workflows.py`'s describe reads plus `docs/workflows.md`.
- Eleventh fix phase: unchanged, nothing edited; the failures trace to edits outside Files (`run_plan.add_result` extending the dict `sizes`, with test_run_plan.py's add-result test; `run.py` not passing `step_sizes=`; `workflows.py`'s describe reads with `docs/workflows.md`; test_workflows.py's describe-stub test), and the two timing tests are load noise.
- Twelfth fix phase: unchanged, nothing edited; every listed failure traces to an edit outside Files (`run_plan.add_result` extending the dict `sizes`, with test_run_plan.py's add-result test and the scaling runs; `run.py`'s `step_sizes=`; `workflows.py`'s describe reads with `docs/workflows.md`, behind test_steps_describe.py's KeyErrors; test_workflows.py's describe-stub test, whose `strongest_pairs: 0` is describe's, not explore's). This loop cannot close until the maintainer makes these edits or adds the files to Files.
- **Beginner reader:** [report](../reports/52-beginner-reader.md) (its local paths written as `<worktree>` and `<scratchpad>`). Fixed, wording only: the Checkpoint sentence and the `rules.json` pointer (records.py, stops 11-12); "read over" said as "used in place of", the `gathered_sizes` sentence, "after pooling but one", the 0 rows by columns, and the caption's not-known size named as report.py names it (run_summary.py, stops 10, 13-15, 18); "none without one" and the private `_described_sizes` name (steps_describe.py, stops 16-17). Left for the user, since each changes what a line claims or sits outside Files: counts for work not run (no-script cleaning_scripts, prepare's proposal steps, describe's stubs with uncapped `k`; stops 1-2 and the report's claim list), explore distributions' `p_m` counting the transform partners (stop 3), the export's `c` of the Raw data, not the Clean dataset's (stop 4), three `W` for one date column (stop 5), confirmation's `S` of Segments formed again (stop 6), and in `rules.json` the meanings of `S`, `n`, `segment_rows`, `compared_fits`, `baseline_fits` and the `a` matched in "a model" (stops 6-9, 14, 19), report.py's `_run_summary_cells` docstring (stop 18).

**Maintainer** (2026-12-05): the edits outside Files the fix phases were blocked on.
`run_plan.add_result` gathers a piece's `sizes` with `run_summary.gathered_sizes` (it called
`.extend` on the new dict field); `run._run_step` passes `step_sizes=result.sizes` to the Run
summary line, so a step's own counts reach it; describe's sized steps read `inputs` in
`workflows.py`, since they read the Clean datasets' sizes; `test_workflows.py`'s describe check
compares each result but its sizes, from a starting describe Run file; `docs/workflows.md`
regenerated for the new reads.
