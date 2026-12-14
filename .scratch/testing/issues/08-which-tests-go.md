# Which tests go

Type: grilling
Status: resolved
Blocked by: 04

## Question

From the inventory's list of tests that check the same thing: which are exact duplicates (gone
on the maintainer's judgement, listed in the commit), and which hold a stated principle or a
promise to the user and need the user's OK? The user approves the second list.

## Answer

Settled with the user, 2026-12-13, from [the inventory](../inventory.md)'s candidates, each group
read by hand.

- **Exact duplicates go** (the maintainer's call, listed in the commit): `test_dashboard_graph_and_plan.py`'s
  `test_the_committed_page_is_what_dashboard_py_builds` and
  `test_the_page_still_keeps_the_page_rules_and_loads_nothing_from_outside_it` (word for word
  `test_dashboard.py`'s), and `test_local_paths_hook.py`'s
  `test_a_commit_by_the_no_reply_address_goes_through` (the helper's default email is already the
  no-reply address, so it is `test_a_commit_with_no_findings_goes_through` again).
- **A contract copied per module becomes one parametrized test over a list read from
  `tools/toolbox_registry.py`**, so a new module joins its contracts by being registered and every
  case stays: the chart contract, palette and figure, and "y by x" title per chart module; the
  honesty and chart-contract checks per Workflow's Report; "each method has a guide entry"; "names
  no planning record" per Copilot file; the stated cost per Workflow's steps; the Copilot index
  per release.
- **Same body, different cases stay apart** (`test_offline_policy`, `test_text`,
  `test_build_guide`): each name states its own promise, and merging saves no time.
- **False positives stay**: `test_run_file.py`'s "same calls" groups (different Run files, same
  call) and `test_steps_describe.py`'s "same claim" pair (training rows against confirmation rows).
- **A repo test guards against copies coming back**: it runs the inventory's same-body check and
  fails on a new group of identical bodies, the pairs above listed as allowed, each with its
  reason.
- **The costly walk tests are [Walks and shared fixtures](07-walks-and-shared-fixtures.md)'s**,
  with whether `test_readme` and `test_end_to_end` run the example Study twice.
