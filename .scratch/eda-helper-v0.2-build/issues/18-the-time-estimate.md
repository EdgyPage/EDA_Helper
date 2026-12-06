# The time estimate in the Run plan

Type: task
Status: resolved
Blocked by: 13, 14, 52

## What to build

D07 Q6, Q7 and D01 Q9:

- **Seconds per unit of work, per step name**: the Run plan reads `table:run-summary` from the
  Study's last 3 finished runs of the same Workflow and takes the median seconds per unit for
  each step; a step with no earlier run uses the median over all its Workflow's steps. Nothing
  new is stored.
- **What the Run plan shows**: with no finished run of the Workflow, each step's share of the
  work ("models: 61% of the work") and no minutes; otherwise a range, "about 25 minutes (15 to
  40)", from the lowest and highest seconds per unit; "can't estimate yet" and the shares when
  the high end is more than 3 times the low.
- **After the run**: the Run summary shows the estimate beside the measured time.

## Files

- `eda_helper/run_plan.py`, `eda_helper/run_summary.py`
- `tests/toolbox/test_run_plan.py`, `test_run_summary.py`

## Implements

D07 Q6, Q7; D01 Q9.

## Done when

- On a Study with no runs the Run plan shows shares; after three runs of a Workflow, a range;
  with planted runs whose rates differ more than 3 times, "can't estimate yet".
- The Run summary of the third run shows its estimate beside its measured time.
- The Run plan's and Run summary's sentences: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- From ticket 12 (maintainer, 2026-12-05): `costs.py` counts every iterative method at its
  iteration cap, so each stated cost is an upper bound. Quantile regression's cap makes it
  dominate explore's models step until a run supplies measured passes. Turning operations
  into seconds per step will therefore overestimate, and by about the same factor every
  run, so fit the seconds per operation against the capped counts, or feed back measured
  iteration counts.
- From ticket 14 (maintainer, 2026-12-05): the Run summary can't yet count the work of most
  steps. The runner reads only the sizes it can find for itself (`run_summary.sizes_of`): the
  Clean dataset's rows (`n`, and `n_tr`, `n_v`, `n_c`, `n_tv` from the Split's part column),
  its columns `c`, the Targets, the Predictors `p`, the measures among them `p_m`, the
  Grouping columns `g` and the Causal graphs. A step whose cost reads any other size shows its
  big O with that size named "not known", and its `operations` is NaN (empty in the CSV).
  Those other sizes are each `<model>_fits`, the test grid's pairs by kind, `q`, `k`, `K`, the
  Segments, the weeks, the searches and the Units. A `_fits` size is never taken at its
  default of 0. So only the steps that read nothing but the runner's sizes are counted, such
  as reading a Clean dataset or the Run plan. The fix, agreed with the coordinator, who will
  place it in the map: each step reports its own sizes through a new `StepResult` field
  (records.py) that every `steps_*.py` fills, and the runner passes those to
  `run_summary.run_summary_row_of` beside the ones it reads. This ticket's
  seconds-per-operation needs it: a step with no count has no rate. `run_summary.py`'s
  `_not_known_sizes` relies on `costs.py` carrying NaN through every term (a NaN size makes
  its terms and the step's count NaN); `test_run_summary.py` holds that.
- Tests phase (2026-12-05): `tests/toolbox/test_run_plan.py`'s "The time estimate" section pins `run_plan_result` (Proposal evidence: "<step>: N% of the work" with no minutes, "about N minutes (L to H)", "can't estimate yet") and a new `run_plan.ESTIMATE_ARTIFACT_ID` table (`step`, `operations`, `share`, `seconds`, `low_seconds`, `high_seconds`), over finished runs planted as `run-<workflow>-<name>-<v>/packet/table/run-summary.csv` beside `report.html`; `tests/toolbox/test_run_summary.py`'s "The estimate beside the measured time" pins `run_summary_artifact(rows, titles, estimate=<that table>)`, its caption showing the estimate beside the summed seconds ("21 minutes"). The runner (`run.py` `_write_report`) must pass the Run plan step's estimate table: a caller update.
- Implement phase (2026-12-05): `run_plan.py` adds `table:run-plan-estimate` to the counted plan (a plan from the Run file alone has none) and one evidence sentence (range, "can't estimate yet" with shares, or shares only). `run_summary.py` gives it what it needs: `step_operations_of` (the runner's own sizes, so plan and Run summary count alike), `earlier_rates` (reads written Run summaries with the stdlib `csv`, since `pd.read_*` is an offline-policy site) and `estimate_text`, the one writer of the estimate's words, which the Run summary caption reuses beside the summed seconds. Choices left open: a run counts as finished once its Run summary is in its packet, and "last 3" means the 3 whose first piece started last (not ended last: a slow run can end after a later one starts); a step with no earlier rate takes the median over steps of each of the middle, lowest and highest rates; the spread test is on the summed seconds; times read in whole minutes, or seconds below a minute. Only steps counted by the runner's sizes get operations until ticket 14's step sizes reach the plan (the models step is left out today). Routine edits: `eda_helper/run.py` `_write_report` passes the Run plan's estimate (caller update); `test_run_plan.py`'s groups-table test now expects the estimate's id among the plan's Artifacts; the tests phase's range test lacked `unfinished.mkdir()` before writing its Run file, added.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| Each step's count of operations at a run's sizes, before or after it runs | `run_summary.step_operations_of` (18) |
| Each step's seconds per operation in a Workflow's last finished runs | `run_summary.earlier_rates` (18) |
| The Run plan's time estimate in words ("about 25 minutes (15 to 40)") | `run_summary.estimate_text` (18) |
| The Run plan's time estimate table | `run_plan._estimate_artifact` (18) |

**Code review** (fixed point 933c21b, `review-standards` and `review-spec` on sonnet, over the uncommitted diff).
- Standards, fixed: the rows above added; the share, `EARLIER_RUNS` and `MOST_RATE_SPREAD` written with `number_text` in every sentence and caption; the `SUMMED_SIZES` comment back above its constant; `_step_cost_at`'s docstring rewritten; "stated count of operations" in the evidence and caption now "rough count of operations", as the Run summary says; the minutes-or-seconds choice is one helper, `_unit_of`; `ESTIMATE_SECONDS` moved to `run_summary.py`, which `estimate_text` reads it from and `run_plan.py` imports; `estimate_text`'s docstring names `MOST_RATE_SPREAD`, not "3".
- Standards, declined: "can't estimate yet" stays in the Proposal ("The Run plan can't estimate yet how long this run takes"), as the ticket asks for those words. The `str | None` result with `CANT_ESTIMATE` stays: "Plain types only", and the two callers say different things (before the run, with shares and the reason; after it, beside the measured time), so one switch over the three cases wouldn't remove the other. `_estimate_sentence` stays in `run_plan.py`, since it is the Proposal's evidence; `estimate_text` stays the one writer of the time itself. `earlier_rates` reads with the stdlib `csv`, since `pd.read_*` is an offline-policy site and `artifacts.py` has no CSV reader to use.
- Spec, fixed: where the estimate leaves out a step it couldn't count, the Run summary sets the estimate beside the seconds of the steps it counted, beside the total ("for the steps it could count, which took ..."), so the two are of the same steps. Where earlier runs exist but none gave a rate, the Proposal, the caption and the estimate table no longer say no run has finished: they say no finished run counted its steps' operations.
- Spec, declined: the models step's count (and so "models: 61% of the work" for explore) waits on ticket 14's `StepResult` sizes, outside this ticket's Files; the plan says so ("A step whose operations can be counted only once it runs is left out"). The extra sentences (left out, no finished run, the spread's reason) say why the plan shows what it shows, which the reader needs. The beginner reader's report is the workflow's later step, not this phase's. The per-column medians for a step with no earlier rate, and "last 3" by first start, are the choices the Implement comment states.

**Beginner reader:** [report](../reports/18-beginner-reader.md) (saved as given, its two local
paths written as `<user folder>` and `<scratchpad>`). Fixed in the wording: stop 2 and the first
and last overclaims (where steps are left out, the Proposal now says "The 2 of this run's 8
steps it can count should take ...", the shares are "the work of" those steps, and it says how
many steps are left out); stop 3 in part (the range now reads as each step's fastest to slowest
seconds per operation, the middle as their median); stop 4 and 5 (the module docstring
rewritten, "rough count of operations" throughout); stop 7 (a step with no seconds per
operation takes the median of the other steps'); stop 8 (no trailing "from"; the table caption
says a run has finished once its Report is written); stop 9 and the third overclaim (the
spread is said as the time at each step's slowest rate against its fastest, in the Proposal and
the Run summary caption); stop 11 (`EARLIER_RUNS`' comment says the last to start); stop 12's
"in its order" (the Workflow's step order). Left for the user: stop 1 (step titles for function
names, and the Run plan counted as half the work), stop 3's "(25 to 25)" from one run and how
many runs were read, stop 6 (the table's seconds beside "can't estimate yet", and what "yet"
waits on), stop 10 (naming the counted steps; the sentence's place in the caption), stop 12's
`str | None` result (declined in code review) and stop 13 (CONTEXT.md's Run plan entry and the
README's step 17, outside Files).
