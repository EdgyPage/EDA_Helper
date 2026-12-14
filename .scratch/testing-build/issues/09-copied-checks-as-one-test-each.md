# Copied checks as one test each

Type: task
Status: open
Blocked by: 01, 10

## What to build

From [T08](../../testing/issues/08-which-tests-go.md) and [the inventory](../../testing/inventory.md).

- **Each contract copied per module becomes one parametrized test over 01's list in
  `tools/test_registry.py`**, every case kept: the chart contract, palette and figure, and "y by
  x" title per chart module; the honesty and chart-contract checks per Workflow's Report; "each
  method has a guide entry"; "names no planning record" per Copilot file; the stated cost per
  Workflow's steps; the Copilot index per release. A new module joins its contracts by being registered.
- **Three exact duplicates go**, listed in the commit: `test_dashboard_graph_and_plan.py`'s two
  copies of `test_dashboard.py`'s tests, and `test_local_paths_hook.py`'s
  `test_a_commit_by_the_no_reply_address_goes_through`.
- **A repo test stops copies coming back**: `tests/repo/test_no_copied_tests.py`, holding the
  inventory's same-body check, fails on a new group of identical test bodies; T08's allowed pairs listed
  with their reasons.

Where a copied test's file is one 05, 06 or 07 owns, leave it to that ticket's builder in its
Comments rather than change it here.

## Files

- The test files holding the copies (`test_charts_*.py`, `test_report_describe.py`,
  `test_report_prepare.py`, `test_report_explore.py`, `test_designs.py`, `test_survival.py`,
  `test_text_features.py`, `tests/repo/test_copilot_*.py`, `test_steps_effects.py`,
  `test_steps_prepare.py`, `test_dashboard_graph_and_plan.py`, `tests/repo/test_local_paths_hook.py`)
- `tests/repo/test_no_copied_tests.py` (new)
- `.scratch/testing/inventory.py`, to call the check from there

## Done when

- The collected test count changes only by the three duplicates going (each parametrized case
  counts as one), the counts before and after in the Answer.
- The same-body guard fails on a planted copy, with a test.
- The `code-review` skill has run with this ticket as its spec.
