# Switch the runner and retire the single-page path

Type: task
Status: claimed
Blocked by: 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q46–50, 61–70, 75

Connect all seven Workflows to the shared publisher. Wire scope controls, sharing, snapshots,
historical rebuilds and cost records through public entry points. Replace old notebook and
Study destinations with the new overview. Remove remaining transition machinery, single-file
assumptions and obsolete helpers once replacements pass.

If an asserted Copilot contract must change in this commit, update its paired instruction
and task here under the session opened by 27. Define held-out cases before tuning and run
changed-input dev checks. Record the affected files for 30 to include in its full inventory.

## Files

- `eda_helper/run.py`
- `eda_helper/report.py`
- `eda_helper/study.py`
- `eda_helper/workflows.py`
- `eda_helper/notebooks.py`
- integration and public API tests
- paired Copilot instructions, tasks and checks only for contracts that must move together

## Done when

Every Workflow opens the correct overview offline. Test pause, resume, missing evidence, changed notes and stale runs. No new run needs report.html or legacy redirects. Preserve unrelated Dashboard and workflow overview paths. Existing artifacts remain readable where compatible.

## Comments

- 24 uses Workflow.publishes_overview to protect historical Reports while
  adapters migrate. Remove this flag and make the guard unconditional.
