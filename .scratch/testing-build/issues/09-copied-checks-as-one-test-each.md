# Copied checks as one test each

Type: task
Status: resolved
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

## Comments

- Tests phase: `tests/repo/test_no_copied_tests.py` pins the seam the build fills in that module, `same_body_groups(paths) -> list[list[str]]` (sorted groups of sorted `<file name>::<test>` labels whose bodies match once name and docstring are left out, class tests included) and `ALLOWED_COPIES: dict[tuple[str, ...], str]` (exactly T08's three pairs, each with a reason); it also checks that no unallowed group is left in the repo, that a planted copy is found, that each contract list in `tools/test_registry.py` is read by a `parametrize` over `test_registry.<NAME>`, and that `.scratch/testing/inventory.py` calls `same_body_groups`. Collected count before (`--collect-only --full`): 8928.
- Implement phase: `same_body_groups` and `ALLOWED_COPIES` are in `tests/repo/test_no_copied_tests.py`, and the inventory now calls `same_body_groups` instead of its own body key. Each copied contract is now one test parametrized over its registry list, held in a file the ticket already lists:
  - charts: `test_charts_experiment.py`, over `CHART_MODULES` × each module's `GRAPHS`. Quality has no title case, because a capability title isn't "y by x".
  - Reports' honesty and chart contract: `test_report_prepare.py`.
  - stated cost: `test_steps_prepare.py`.
  - guide entries: `test_designs.py`.
  - planning record: `test_copilot_files.py`, which now uses 00's case-sensitive regex.
  - index topics: `test_copilot_file_00.py`.
- Choice the ticket left open: Reports and steps are held beside prepare, the costliest fixture. Only describe's example (through a new `guide_built_afresh_in` context), explore's small example (a fixture in prepare's own file, because importing `test_report_explore` there makes a cycle through `test_dashboard`) and effects' finished run are built again on that worker. A module joins by being registered and its fixture or `GRAPHS` named in the holding file's map. Modules with no such fixture (the other Workflows, the other chart modules) keep their own different-body checks.
- Count, `--collect-only --full`: 8940 before, which is 8928 plus this file's 12, and 8952 after. That is -3 duplicates, +6 guide entries (the registry's forecast entries were not checked before) and +9 Copilot cases (25 files, each once; before, 16 cases with 02, 05 and 08 doubled).
- Outside Files: `tests/file_seconds.json` measured for the new file (`ci_shards.py measure-log`, 2.2 s), which `test_ci_shards` requires, though the map gives the file to 02.
- Review fixes: `T08_ALLOWED` dropped (the test now pins `len(ALLOWED_COPIES) == 3`); the inventory imports the check's test finder, now public as `collected_tests`, instead of keeping its own; `_all_groups` and `_plant` have docstrings. A registered module with no case no longer goes unseen: charts, Reports and steps each gain a test that every registered module is in the holding file's map or named where it is held (`CHART_MODULES_HELD_IN_TEST_CHART_CONTRACT`, `REPORTS_CHECKED_IN_THEIR_OWN_FILES`, `STEPS_NOT_HELD_HERE`), and an index release with no topics fails collection. Count after: 8955 (the three guards).
- For the maintainer: `steps_experiment` and `steps_forecast` are held to their stated cost by no test, before or after this ticket; the new steps guard names them rather than hiding it.
- Declined, the four filter helpers as one: each map has its own shape (pairs for charts and topics, fixture names for Reports and steps) and its own file; a shared helper would live outside Files for a one-line comprehension.
- Declined, fixture names as strings through `request.getfixturevalue`: it is pytest's way to parametrize over fixtures, and a misspelt name fails its case loudly.
- Declined, moving shared fixtures to a conftest: the cross-file fixture imports are the suite's existing pattern, and a conftest is outside Files.
- Declined, the inventory importing a test module: the ticket asks for the inventory to call this check from there.
- Declined, renaming `TOPICS_OF`, `TITLES_NOT_Y_BY_X` and `T08`: each has a comment saying what it holds, and T08's ticket file stays.
- Answered, the three deleted tests: they are the ticket's named exact duplicates (`test_dashboard_graph_and_plan.py`'s copies of `test_dashboard.py`'s `test_the_committed_page_is_what_dashboard_py_builds` and `test_the_page_still_keeps_the_page_rules_and_loads_nothing_from_outside_it`, and `test_local_paths_hook.py`'s `test_a_commit_by_the_no_reply_address_goes_through`, whose body is `test_a_commit_with_no_findings_goes_through`'s in the same file). The commit will list them.
- Answered, the count beyond -3: +6 guide entries and +9 Copilot cases are cases newly checked when the contract became one test over the registry's list. The maintainer should confirm this against "changes only by the three duplicates".
- Answered, the Copilot regex: one test over every file needs one pattern, and 00's case-sensitive ids are the stricter-to-false-alarms form; the case-insensitive `ticket` and `build map` words are kept.
- Answered, 05/06/07 ownership: no file this ticket edits is in 05's, 06's or 07's Files.
