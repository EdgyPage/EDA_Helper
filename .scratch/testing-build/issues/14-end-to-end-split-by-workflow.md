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

## Answer

The nightly walks job's plan (`tools/run_tests.py plan nightly`), on `tests/file_seconds.json`'s
times, the seven end-to-end files each measured alone: one file per pytest run, `--full
--durations=0 -n 0`, a fresh walk cache each, so each file's walk is a cold build with nothing
beside it, timed as its first test's set-up (all seven files: explore 1981.2 s of walk, periods
183.9, forecast 31.1, describe 27.9, effects 27.7, experiment 19.7, prepare 16.2).

- Before (one group: every full walk's readers joined through prepare's walk): about 46.4 min
  at the nightly's one job (77.6 worker-min); at 8 shards the group still fills shard 1, 46.4
  min (66.6 worker-min, 16 files), shard 2 the memory budget file's non-memory tests (12.5), the
  rest empty.
- After (each full walk its own group), at nightly.yml's 8 shards: shard 1, explore's group
  (the README's walk, the explore end-to-end file and four full explore tests), about 46.4 min
  (64.4 worker-min, 6 files); then 12.5 (memory budget), 4.6 (periods), 2.6 (prepare's group,
  with the describe and forecast step and Report tests), 2.2, 2.0, 2.0 and 1.9 (effects,
  forecast, experiment, describe with the scaling file).
- Beside CI's last measured explore walk, 545.6 s (the README's wait, from a CI log), in place
  of this computer's 1981.2 s: 22.4 min before and after, at one job or 8 (slowest shard 42.7
  worker-min before, 40.5 after).
- Plainly: the split doesn't yet show the scaling the ticket was kept for in the slowest
  shard's estimate. The nightly's length is one file on one worker: the README's test waiting
  for the full explore walk, then its own tests (710.7 s), which no shard count shortens. What
  the split does is move the other six Workflows' walks off explore's shard (its worker-minutes
  fall, and each grows on its own shard), so a later Workflow's walk lengthening adds to its own
  shard, not to explore's job.
- This computer builds the explore walk about 3.6 times slower than CI did, so the local
  figures above overstate it; a `measure` of the walks job's first logs replaces them.
- The push's plan (`plan`) is unchanged, byte for byte: 12.0, 9.7, 9.4 and 9.4 min.
- The collected count: 61 tests before the split and after (the tests phase's pinned-count test,
  since removed, held it).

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
- Fix phase 2, 2026-12-14 (maintainer reopened: the seven files still formed one shard group).
  `tools/run_tests.py` (outside Files, the maintainer's call): the walk traversal records what
  each walk's build builds first (`built_on`); `own_walks` drops the walks a Workflow's own walk
  (kind `walk`) read is built on, and `groups_of` joins files only by own walks, so prepare's
  full walk joins no groups and each Workflow's full walk is a group of its own, prepare's built
  on each shard that holds one. A variant or planted Study keeps the walk it is built on: applying
  the rule to every walk split the push's small explore group across three shards, each building
  the small explore walk again, so it stays to Workflows' walks and the push's plan is unchanged.
  `plan nightly [shards]` prints the nightly walks job's plan at nightly.yml's count, held by
  `slow_plan_message` to `MOST_NIGHTLY_JOB_MINUTES`, its 60-minute timeout (explore's file alone
  passes half of it). `.github/workflows/nightly.yml` (16's file, continued here): the walks job
  shards 8 ways (`--shard ${{ matrix.shard }}/8`), the least count giving each full walk group a
  shard of its own; the export ships it to main, so main's copy changes at the next export.
  `test_end_to_end_explore.py`'s mid-search run now reads the small example prepared
  (`prepared_small_example`), not effects' small walk, which joined explore's and effects' groups;
  its assertions are unchanged. `tests/file_seconds.json` measured from the seven files' run (61
  passed in 37:50), dropping `test_end_to_end.py` and the long-gone
  `test_report_explore_searched.py`. Docstrings naming `test_end_to_end.py` fixed in
  `tests/toolbox/explore_walks.py`, `test_report_periods.py` and `test_steps_periods.py` (outside
  Files). `test_the_end_to_end_files_collect_the_tests_the_one_file_did` removed (maintainer's
  decision; the Answer records 61). New tests in `tests/repo/test_run_tests.py`: the built-on
  relation, own walks, two Workflow walks' readers on prepare's walk in two groups each charged
  its cold wait, the nightly plan giving each full walk group its own shard and fitting its 60
  minutes, and the nightly guard's message.
- Fix phase 3, 2026-12-14 (both reviews). `tests/toolbox/end_to_end.py`: `run_named`, which
  fetched each run's fixture inside the shared tests' bodies, is replaced by the fixture
  `named_run` (each file imports it beside the shared tests), so each walk is built in set-up:
  the `--durations=0` logs now show each file's walk as its first test's set-up. The optional
  fold of the two small Studies into one helper taking the walk's builder was tried and
  reverted: `run_tests.walks_read` reads a builder only where it is called by name, so the
  small walks went unseen (five tests in tests/repo failed); each file keeps its own call. The seven files were measured again each alone (see the Answer)
  and `tests/file_seconds.json` rewritten from those seven logs, replacing the earlier
  seven-at-once figures. Nightly guard: `MOST_NIGHTLY_JOB_MINUTES` stays at the walks job's
  60-minute timeout for now (maintainer: a guard at the limit; 12 revisits its margin once real
  nightly logs are measured, noted in 12's Comments). The collected count has no guard now
  (maintainer: fine; the Answer records 61).
