# The testing release check

Type: task
Status: resolved
Blocked by: 01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 13, 14, 15, 16

## What to build

The testing map's destination, checked. On dev after every ticket is merged:

- one push's CI: every job's wall time, the slowest within 15 minutes, set beside the last
  pre-testing run (`7eb476a`, run 48872346807);
- the nightly workflow passing on request;
- the collected test count against [the inventory](../../testing/inventory.md)'s 8,868 (only the
  three duplicates gone);
- the inventory rerun, its walks table showing one small and one full walk per Workflow and the
  registered variants and planted Studies;
- a dry feature: a new chart module registered adds cases to the contract tests and no walk,
  shown by `run_tests.py plan`.

## Files

- `.scratch/testing/inventory.md`, regenerated
- the Answer here

## Done when

- Each check above holds, its numbers in the Answer, or a failure is a new ticket's.
- `usage/` is refreshed and the drift review is clean before the push.

## Comments

- From [03](03-ci-nightly-cache-and-shards.md): the items only a CI run of 03's code can show
  come here, after the first push of dev: the four configurations green with times before and
  after, nightly on request, the second push restoring walks from the cache, the worksteal trial,
  `run_tests.py measure` on fresh logs (lifting the shard guard's xfail if it then fits); and a
  test that reading a walk touches its `done` file, which the cache prune relies on.
- From [14](14-end-to-end-split-by-workflow.md), maintainer, 2026-12-14: the nightly walks job
  shards 8 ways, and its plan guard, `tools/run_tests.py`'s `MOST_NIGHTLY_JOB_MINUTES`, stands at
  the job's 60-minute timeout for now, a guard at the limit. Once real nightly logs are measured
  (`run_tests.py measure` on the walks job's logs), revisit its margin (the push keeps half its
  30) and the shard count `plan nightly` then gives.
- Local half, 2026-12-14: `.scratch/testing/inventory.py` (outside Files, asked of this ticket):
  its walks table now reads `tools/test_registry.py`'s `WALKS`, one row per registered walk with
  its Workflow, size, kind and reason, and a summary line counting each kind and
  `walk_rule_breaks`; before, it listed only walks some file read, with no Workflow or reason.
  The checks below that need no push are in the Answer; Status stays open for the CI half.
- The CI half, 2026-12-15, on dev after 635d7d4: outside Files, asked of this ticket's close,
  each its own commit: `tests/file_seconds.json` measured from CI's logs (b318f26);
  `tools/run_tests.py`'s `MOST_NIGHTLY_JOB_MINUTES` 60 to 30, with `tests/repo/test_run_tests.py`'s
  nightly guard tests renamed and reworded to it (e35df08); 03's `done`-file test in
  `tests/repo/test_test_registry.py`, where walked_runs' tests are (d3b87b3). The worksteal trial
  and the nightly planner's gap go to the map's Not yet specified.

## Answer

The local half, on dev at 435e594 (2026-12-14). The CI half waits on a push the user approves.

### 1. The collected count: 9,327 against the inventory's 8,868 (+459)

`pytest --collect-only --full -q -p no:cacheprovider`, summed per file (Windows, so
`test_memory_budget.py` collects 0, as it did in the inventory). Each ticket's change, from the
per-file counts against the inventory's table and a collection at each ticket commit and its
parent:

| Ticket | Change | Where |
|---|---:|---|
| 01 | +51 | `test_test_registry.py` (new) |
| 02 | -3 | `test_run_tests.py` +29 (new, holding `test_ci_shards.py`'s moved planner tests); `test_ci_shards.py` -15 (folded in); `test_test_map.py` -17 (gone with the test map) |
| 03 | +13 | `test_requirements.py` +12, `test_run_tests.py` +1 |
| 04 | +16 | `test_export_main.py` |
| 05 | +13 | `test_test_registry.py` +12; `test_report_explore_full.py` +2 (the searched test folded in, the default-search pin); `test_report_explore_searched.py` -1 (folded) |
| 06 | +1 | `test_end_to_end.py` +3, `test_readme.py` +4; `test_steps_explore_full.py` -4, `test_report_explore_full.py` -2 (the `priority` cases, below) |
| 06's Toolbox fix (45d5086, 22abe74) | +6 | `test_run_file.py` +4, `test_dashboard.py` +1, `test_report.py` +1 |
| 07 | +12 | `test_test_registry.py` |
| 08 | +10 | `test_test_registry.py` |
| 09 | +27 | `test_no_copied_tests.py` +12; the three duplicates -3; +6 guide entries and +9 Copilot cases newly checked once each over the registry's lists; +3 guards that every registered chart module, Report and steps module is held (8,928 to 8,955 in its Comments) |
| 10 | +9 | `test_codex_hooks.py` |
| 11 | +11 | `test_build_workflow.py` (new) |
| 13 | +250 | the per-model cases: `test_suite_models.py` +210, `test_suite_models_more.py` +32 (13's 242); `test_run_tests.py` +8 |
| 14 | +20 | `test_test_registry.py` +14, `test_run_tests.py` +6; end to end 61 before the split and 61 after, over seven files |
| 15 | +11 | `test_ci_history.py` (written in `test_run_tests.py`, moved to its own file by 3b13c1f) |
| 16 | +12 | `test_run_tests.py` +5, `test_export_main.py` +4, `test_requirements.py` +2, `test_no_planning_references.py` +1 (main now ships `.github/workflows/nightly.yml`) |
| | **+459** | 8,868 + 459 = 9,327 |

Every test that went:

- **T08's three duplicates** (09): `test_dashboard_graph_and_plan.py`'s copies of
  `test_the_committed_page_is_what_dashboard_py_builds` and
  `test_the_page_still_keeps_the_page_rules_and_loads_nothing_from_outside_it`, and
  `test_local_paths_hook.py::test_a_commit_by_the_no_reply_address_goes_through`.
- **05's dropped clause**: `test_the_example_report_at_the_default_search_passes_every_honesty_check`
  lost its `NOT_CONFIRMED not in` clause (the user: "Drop it"; `test_report_explore.py` holds it
  both ways on the small walks). A clause, not a test: the count is unchanged by it.
  `test_report_explore_searched.py`'s one test moved into `test_report_explore_full.py`.
- **14's count test**: the tests phase's pinned-count test of 61 came and went inside 14 (the
  maintainer: "fine; the Answer records 61"), so it nets 0 against the inventory.

Two more go beyond that list, for the maintainer to confirm against "No test is lost":

- **02, `tests/repo/test_test_map.py`'s 17 tests**: removed with `tools/test_map.py`, which T06
  retires (02's ticket: "`tools/test_map.py`, `.test-map/` and `tests/repo/test_test_map.py`
  go"), and with them the repo test that demanded a measurement before a commit, which 02 also
  names as going. Their tool is gone, so no promise of theirs is left to hold.
- **06, six `priority` cases of the full explore walk**: `test_steps_explore_full.py`'s
  `test_confirmation_checks_the_winner_and_each_other_family_s_best_in_the_top_slots[priority-Low|Medium|High]`
  and `test_the_models_step_calibrates_each_model_s_interval_on_validation_by_site[priority]`,
  and `test_report_explore_full.py`'s `test_the_models_part_opens_with_one_line_per_changed_setting[priority]`
  and `test_each_table_marks_a_model_whose_setting_changed_linking_to_its_line[priority]`. The full
  walk became the README tutorial's run, whose Targets are `order_value` and `late`, so these are
  parametrized over its Targets. 06's fix phase says the small walk keeps `priority`; this check
  did not find a small-walk test holding these four promises for `priority` by name
  (`test_segments.py`'s Confirmation test of the same name runs on a planted leaderboard).
  **Restored on the small walk** (`priority` is among its Targets), each sharing its assertion
  body with the full test through a helper both call: `test_steps_explore.py`'s
  `test_confirmation_checks_each_class_s_winner_and_each_other_family_s_best[priority-Low|Medium|High]`
  (`assert_confirmation_checks_the_winner_and_each_family_s_best`) and
  `test_a_class_target_s_prediction_set_is_calibrated_on_validation_by_site`
  (`calibrated_by_site`; the small sites are each under the Validation rows a level needs to
  be calibrated alone, so the "some level calibrated alone" clause stays with the full walk);
  `test_report_explore.py`'s `test_a_class_target_s_models_part_opens_with_its_changed_setting`
  (`assert_the_models_part_opens_with_each_changed_setting`) and
  `test_each_class_s_leaderboard_marks_a_model_whose_setting_changed`
  (`assert_each_table_marks_the_changed_model`, now over each class's leaderboard), both on
  the small Report written again with the shallow tree's depth changed (the small suite has
  no gradient boosting); and `test_its_sections_come_in_the_article_s_order_one_per_target`
  (`assert_sections_in_the_article_s_order`), holding the `target-priority` section the full
  walk's section list lost.

### 2. The inventory rerun

`.venv/Scripts/python .scratch/testing/inventory.py`: "wrote .scratch/testing/inventory.md: 171
files"; 171 test files, 9,327 collected tests, 7,469 s of own tests plus walk wait (8,478 s in
the inventory). No moved API broke it; its walks table was extended to read the registry (see
Comments). The table's summary:

> The registry's 17 walks (`tools/test_registry.py`'s `WALKS`), by Workflow, size and kind, with
> the files that read each and their tests: 7 full walks (prepare, explore, effects, periods,
> describe, experiment, forecast), 3 small walks (prepare, explore, effects), 5 variants and 2
> planted Studies, 7 of them with a reason; `walk_rule_breaks` finds 0 breaks.

One full walk per Workflow (`example-<workflow>`) and at most one small walk per Workflow:
only prepare, explore and effects have a small walk, which the walk rule allows (one each, at
most). The variants (`narrowed-example`, `explored-example-99`, `planted-models`,
`filled-models`, `report-fills-models`) and planted Studies (`planted-blanket`,
`compared-small-example`) are all explore's, small, each with its reason in the table. The
inventory's "Same body" list holds 3 groups, the ones `ALLOWED_COPIES` allows.

### 3. The dry feature

In a temporary worktree at HEAD (added and removed, nothing committed): `eda_helper/charts_dry.py`
(one chart function, the forecast chart under a new name), registered in
`tools/toolbox_registry.py` (its file row and the L3 layer), `tools/test_registry.CHART_MODULES`
and `test_charts_experiment.py`'s `GRAPHS_OF`, with its own `tests/toolbox/test_charts_dry.py`
(its `GRAPHS` and `chart_functions_not_drawn`). Before the test file's docstring named
`contract_problems_of`, `test_chart_contract.py`'s
`test_every_chart_module_not_held_here_is_held_by_its_own_test_file` refused it, as it should.

- Collected: 9,327 before, 9,333 after (+6): `test_charts_experiment.py` 89 to 92 (the chart
  contract, palette-and-figure and "y by x" cases for `charts_dry: dry forecast`),
  `test_public_names.py` 150 to 151 (one job per file), `test_no_planning_references.py` 165 to
  166 (a file main ships), and `test_charts_dry.py`'s 1.
- The contract files and registries' tests (`test_charts_experiment`, `test_chart_contract`,
  `test_charts_dry`, `test_test_registry`, `test_toolbox_registry`, `test_no_copied_tests`,
  `test_public_names`), `--full`: 543 passed.
- No walk: `WALKS` 17 before and after; `run_tests.walks_read` gives the two changed test files
  no walk. `run_tests.py plan`: the four shards' minutes unchanged (12.0, 9.7, 9.4, 9.4), shard 3
  70 to 71 files at the median's 6.4 s, its worker-minutes 31.7 to 31.8, no group added.
  `plan nightly`: byte for byte the same.

### 4. The plans, beside the last pre-testing run

`run_tests.py plan` (push, 4 shards, dev.yml) against run 48872346807 (`7eb476a`, from
`ci-history/runs.csv`; planned then, then each configuration's wall minutes):

| Shard | Planned now | Planned at 7eb476a | 3.12 newest | 3.12 floor | 3.13 newest | 3.13 floor |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 12.0 (7 files: the small explore walks' group, 1,198 s, walks 626.5 s once) | 21.1 | 23.1 | 23.6 | 23.2 | 27.6 |
| 2 | 9.7 (`test_comparing.py` alone) | 19.5 | 22.8 | 24.6 | 13.4 | 12.6 |
| 3 | 9.4 (70 files, 3 per-model cases) | 15.0 | 14.2 | 8.5 | 10.7 | 18.3 |
| 4 | 9.4 (76 files, 11 per-model cases) | 15.0 | 8.0 | 30.2, cancelled at the limit | 6.2 | 8.4 |

The slowest job then: 30.2 min (cancelled at the 30-minute limit); the slowest planned now 12.0,
under the 15-minute guard (its strict xfail gone, the guard test passing). Planned minutes are
`tests/file_seconds.json`'s estimates; the "after" wall times are the CI half's.

`run_tests.py plan nightly` (8 shards, nightly.yml's walks job, 60-minute timeout,
`MOST_NIGHTLY_JOB_MINUTES` = 60): 38.1 (the full explore walk's readers: `test_readme.py`,
`test_end_to_end_explore.py`, `test_report_explore_full.py`, `test_steps_explore_best_run.py`,
`test_steps_explore_full.py`, `test_steps_explore_quantiles.py`; group 3,864 s, walks 1,981.2 s
once), 12.5 (`test_memory_budget.py`), 4.6 (periods), 2.6 (prepare, describe and forecast's
readers), 2.2 (effects), 2.0 (forecast), 2.0 (describe), 1.9 (experiment, `test_scaling.py`).
14's figures for explore's walk are this computer's, about 3.6 times CI's.

### 5. The CI half (2026-12-15)

Job times are each job's start to its end (`gh run view <id> --json jobs`).

**One push's CI.** Before, run 48872346807 (`7eb476a`): cancelled at the 30-minute limit, its
slowest job 30.2 min (3.12 floor, shard 4), the others 6.2 to 27.6 (the table in 4). On the new
layout:

| Run | Commit | Result | Slowest job | Note |
|---|---|---|---:|---|
| 49427260571 | 3145fbd | red | 12.6 | the audit's `.pyc`, the export's clock race, a memory-scaling artifact: each fixed |
| 49436948112 | 0c7e40b | green | 9.1 | |
| 49473391609 | d9135c6 | green | 9.3 | the scaling tests off CI (17, 18) |
| 49475159476 | 6ecfe52 | green | 9.4 | the first to save walk caches: 8, shards 1 and 3 of each configuration |
| 49478975122 | 635d7d4 | green | 8.1 | the walks restored on shards 1 and 3 of all four configurations |

49478975122 by shard, 3.12 newest / 3.12 floor / 3.13 newest / 3.13 floor: shard 1 4.9 / 3.4 /
5.0 / 2.9; shard 2 5.7 / 4.1 / 5.7 / 3.5; shard 3 8.1 / 6.8 / 5.9 / 6.9; shard 4 3.8 / 4.7 / 6.3
/ 6.2. Every job within 15 minutes, the slowest 8.1 against 30.2. Shards 2 and 4 read no walk,
so save none, by design. The cache's gain shows on shard 1, the small explore walks' shard then:
3.13 floor 6.4 cold (49475159476) to 2.9 restored, 3.12 newest 7.5 to 4.9.

**The nightly on request.** 49437005118 red: an empty shard 2, the README's count on the newest
libraries, the memory test cancelled at 60 minutes; each fixed or decided. 49473421809 (6e1beee)
green, 30 jobs: the `dev-changed` check, the memory test 9.6 min, and 28 walks jobs (7 shards on
each configuration): shard 1, the full explore walk's readers, 15.7 / 23.9 / 18.6 / 16.6 (3.12
newest / 3.12 floor / 3.13 newest / 3.13 floor), shards 2 to 7 1.0 to 2.9. The schedule runs from
main, which holds `.gitignore` and `nightly.yml` (the nightly-only export, pushed by the user).

**`run_tests.py measure` on fresh logs** (b318f26): the job logs of 49475159476 and 49478975122
(the push, cold and restored) and of 49473421809 (the nightly). Each time is the most any log
gave, so the cold run keeps the small explore walks' wait, 233.9 s, which a push pays on a cache
miss (any change to the Toolbox or a walk's sources); the restored run alone gave 3 s. The full
explore walk is CI's 763.6 s, against this computer's 1,981 s before.

| | Planned before | Planned now | CI took (on the old plan) |
|---|---|---|---|
| `plan`, 4 shards | 12.0, 9.7, 9.4, 9.4 | 8.4 (`test_report_periods.py` alone), 6.9 (92 files, the small explore walks' group), 6.9, 6.9 | at most 8.1, 5.7, 9.4, 6.3 per shard over the last two pushes |
| `plan nightly`, 7 shards | 38.1, then 1.9 to 4.6 | 17.5, then 1.8 to 3.0 | 15.7 to 23.9, then 1.0 to 2.9 |

The nightly's shard 1 ran past its plan by up to 6.4 minutes: its six files are more than the
four workers, all four wait out the walk together, and the two not waiting on it then queue
behind them (`test_steps_explore_best_run.py` 342 s, `test_steps_explore_quantiles.py` 274 s),
where `job_minutes` counts only the slowest file's wait and its own tests. A follow-up in the
map's Not yet specified; the guard below leaves room for it.

**The nightly guard** (e35df08): `MOST_NIGHTLY_JOB_MINUTES` 60 to 30, half nightly.yml's
60-minute timeout, as the push's 15 is half dev.yml's 30. The plan's slowest 17.5 fits, and so
did CI's slowest, 23.9. The 7 shards stay: the plan fits at that count. (`plan nightly 2` fits
too, 17.5 on shard 1, since the explore group alone sets the time; fewer shards would save job
starts, not wall time.)

**The `done`-file test** (d3b87b3): `test_test_registry.py`'s
`test_reading_a_kept_build_touches_its_done_file`: a kept build whose `done` is past
`UNUSED_DAYS` is read without a build, and its `done` is new after. It failed with `_built`'s
touch taken out.

**The worksteal trial** (03): not run. It needs two CI runs of the same code, one with
`--dist worksteal` in place of `ShardScheduling`'s order, which is a push this close does not
make. On the numbers above there is little to win on the push (its jobs end at 3 to 8 minutes),
and on the nightly the time is set by the walk wait, which no scheduler shortens. A follow-up in
the map's Not yet specified.

**The Done when.** Each check holds with its numbers: the push's slowest job 8.1 min (within 15,
against 30.2), the nightly green on request, the count, the inventory and the dry feature (1 to
3). `usage/` was refreshed (32ff5de) and the drift review clean (635d7d4) before the push that
ran 49478975122. This close adds one test (9,328 by the local half's count; 17 and 18's changes
are their own) and four commits a later push's drift review reads.
