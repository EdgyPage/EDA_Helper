# End to end split by Workflow

Type: task
Status: resolved
Blocked by: 06, 13, 16

## What to build

The user, 2026-12-13: "Add the tickets". After [05](05-one-full-walk-per-workflow.md) and
[06](06-the-readme-builds-the-full-walks.md), every full walk's readers share one shard, since
`tests/toolbox/test_end_to_end.py` reads all seven walks, so a push that changes the Toolbox
builds all seven on one job. Split it into one file per Workflow
(`test_end_to_end_<workflow>.py`), each reading only its Workflow's walk and the prepare walk it
builds on, so each full walk's group goes to a shard of its own and the explore group holds only
prepare's walk and explore's. A check that reads across Workflows (effects on both Clean
datasets, a run comparing with another) goes in the file of the Workflow that reads the other,
reading both walks.

Every test keeps its assertion; the split moves tests, it doesn't change them.

## Files

- `tests/toolbox/test_end_to_end.py` (split, then removed), `tests/toolbox/test_end_to_end_*.py` (new)
- `tests/conftest.py`: `SLOW_FILES`
- `tools/test_registry.py`: the full walks' readers, if the registry names them
- `tests/repo/test_readme.py`, only where it imports from `test_end_to_end`

## Done when

- `run_tests.py plan` puts the full walk groups on separate shards, the slowest shard's estimate
  before and after in the Answer.
- The collected count is unchanged.
- The `code-review` skill has run with this ticket as its spec.

## Comments

- Maintainer, 2026-12-14: after 16 moved the full walks off the push, the user kept this ticket
  ("Keep the rule to make CI scale up for later runs"): split by Workflow, each full walk group
  shards on its own in the nightly run, so its time grows by a shard per Workflow, not one job's
  length. The plan's figures in the Answer read the nightly's shards.
- Tests phase, 2026-12-14: `tests/repo/test_test_registry.py` (outside Files: its end-to-end expectations named the one file the ticket removes) pins the split through `run_tests.walks_read`, `conftest.SLOW_FILES` and `test_registry.LEFT_OUT_OF_STANDARD_FILES`: `test_end_to_end_is_one_file_per_workflow`, `test_each_end_to_end_file_reads_its_workflow_s_full_walk_and_prepare_s` (full walks read == its own and prepare's), `test_the_end_to_end_files_together_read_the_seven_full_walks`, `test_the_end_to_end_files_collect_the_tests_the_one_file_did` (61, by `--collect-only --full`), `test_each_end_to_end_file_is_a_slow_file_left_out_of_standard`, and the resume and edit runs' tests, now found in whichever split file holds them. For the builder: `run_tests.groups_of` joins files sharing any walk, and every full walk is built on `example-prepare`, so after the split all the full walks' readers still form one group; separate shards need `tools/run_tests.py` (not in Files) to stop counting prepare's walk as a link, and `plan` prints only the push's shards, while the Answer's figures read the nightly's. `tests/toolbox/test_memory_budget.py` and `test_workflow_growth.py` import `test_end_to_end` (callers to update).
- Implement phase, 2026-12-14: split `test_end_to_end.py` into seven `test_end_to_end_<workflow>.py` (8+10+6+7+16+7+7 = 61 tests) and a shared non-test module `tests/toolbox/end_to_end.py` (`Ran`, the walk helpers, `comparable_text_of`, and the six every-Report tests, which each file imports and runs on its own `RUNS` through `end_to_end.pytest_generate_tests`); `conftest.SLOW_FILES` and `test_registry.LEFT_OUT_OF_STANDARD_FILES` name the seven files. Choices: the staffing's prepare run sits in effects' file (it is effects' walk); `test_prepare_writes_each_clean_dataset_the_later_runs_read` moved to effects' file and its two "Clean datasets: clean-orders-1." lines for explore and periods moved into `test_explore_finds_the_lead_planted_at_harbour` and the periods test, since reading those walks there would join three full walks in one file; the tutorial test's two parameters became one test in prepare's file and one in explore's. Callers updated (outside Files): `tests/toolbox/test_memory_budget.py` and `test_workflow_growth.py` now `import end_to_end`. Left undone (outside Files): `tools/run_tests.py` still links groups through prepare's walk, so the seven files form one group until it stops; `tests/file_seconds.json` still times the old file (measuring needs a `--full` run); docstrings naming `test_end_to_end.py` in `tests/toolbox/explore_walks.py`, `test_report_periods.py` and `test_steps_periods.py`.
- Fix phase, 2026-12-14: `test_the_end_to_end_files_collect_the_tests_the_one_file_did` (tests/repo/test_test_registry.py, outside Files) collects with `pytest.main` in this same Python and a plugin keeping the session's items, not a `subprocess.run` of pytest, which the offline policy flags and an `ALLOWED` entry would need the user's OK for; the assertions (exit OK, all seven files, 61 tests) are unchanged.
- Review fixes, 2026-12-14: no code changed; each finding answered here.
  - Standards 1 (the seven files each import the six every-Report tests by name): declined. A star import with `__all__` would cut the lists to one line, but the offline policy refuses `from module import *` as dynamic code. A conftest hook would collect the shared tests once, in a module of their own, so they would lose the file's `RUNS` and its shard.
  - Standards 2 (`WORKFLOW_OF_EACH_RUN` is a central map beside each file's `RUNS`): declined. The old file's `test_the_runs_take_in_every_workflow` (now in prepare's file) reads all the runs' Workflows in one place, which a per-file `{fixture: workflow}` couldn't give without importing six test modules. `test_each_run_is_of_its_workflow` checks the run against that map as the old file did.
  - Standards 3 (the `test_end_to_end_{workflow}.py` pattern is spelled in three places; the pinned 61): declined. The test's own spelling is its expectation, and deriving it from `conftest`/`test_registry` would make the check circular. `conftest` and `tools/test_registry.py` each spelled the one file's name before the split, and conftest imports no tools. The 61 is the ticket's "collected count is unchanged", written by the tests phase. Retiring it after the merge is the maintainer's call.
  - Spec (c) (assertions moved): confirmed that none was dropped. Diffing the old file's `assert` lines with the new files' gives only the two moves the implement phase disclosed: "Clean datasets: clean-orders-1." moved into explore's and periods' tests, and the tutorial's two sections became two asserts.
  - Spec (a) (separate shards, the Answer, `tests/file_seconds.json`, stale docstrings): left undone, all outside Files or needing `--full`. `tools/run_tests.py` must stop counting prepare's walk as a link between groups, and `run_tests.py plan` must give the nightly's shards. The seven new files' times need a `--full --durations=0` run for `tools/run_tests.py measure`. The docstrings naming `test_end_to_end.py` are in `tests/toolbox/explore_walks.py`, `test_report_periods.py` and `test_steps_periods.py`. The Answer's before/after figures wait on the first two.
