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
- This ticket.

## Done when

- A first explore walk's Run plan states a time with its range, read from the shipped rates;
  a walk with an earlier finished run reads that run's rates, as now.
- The full build's every-model explore, estimated from the shipped rates, lands within the
  stated range of 02's measured time; the Answer gives both.
- The byte check passes but for the Run plan's estimate table and its sentence, this
  ticket's change, listed in the Answer.

## Comments
