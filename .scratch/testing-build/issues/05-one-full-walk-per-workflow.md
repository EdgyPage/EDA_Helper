# One full walk per Workflow

Type: task
Status: resolved
Blocked by: 02
Full: yes

## What to build

From [T07](../../testing/issues/07-walks-and-shared-fixtures.md).

The full walks are the seven Workflows `test_end_to_end.py` runs on the example Study, as a
person runs them, each built once through `copied_build`, registered as `full` and cached.
`test_end_to_end.py`'s tests, the full explore Report and steps tests
(`test_report_explore_full.py`, `test_steps_explore_full.py`) read them instead of building their
own. The explore full walk runs with the search at the Run file's default, so
`test_report_explore_searched.py`'s one test reads the shared walk and its own walk goes. The
explore walk built with the search off (`explored-example`) goes once nothing reads it.

Every test keeps its assertion: where a test read a walk with different Run file settings from
end to end's, it reads end to end's if what it proves still holds there, and otherwise stops and
asks the user. The resume and edit runs stay in `test_end_to_end.py` for 07 to move.

## Files

- `tests/toolbox/test_end_to_end.py`, `tests/toolbox/explore_walks.py`
- `tests/toolbox/test_report_explore_full.py`, `tests/toolbox/test_steps_explore_full.py`,
  `tests/toolbox/test_report_explore_searched.py` (folded or removed)
- `tools/test_registry.py`: the full walks' rows

## Done when

- The example Study is walked at full size once per Workflow per test session; the walks'
  builds counted in the Answer, before and after.
- Every test that read a removed walk passes reading a shared one, the list in the Answer.
- `run_tests.py full` passes on the files changed.
- The `code-review` skill has run with this ticket as its spec.

## Comments

- Tests phase: `tests/repo/test_test_registry.py` pins, through `test_registry.WALKS` and `run_tests.walks_read`, one full `walk` per Workflow named `example-<workflow>` (`FULL_WALKS`), all seven from one builder, read by `test_end_to_end.py`, the explore one read by `test_report_explore_full.py` and `test_steps_explore_full.py`, with `prepared-example`, `explored-example` and `searched-example` gone from the registry (`TODAY_S_WALKS`); `test_report_explore_full.py` pins the shared walk searching at `run_file.starting_run_file("explore")`'s default and holds the folded searched test (`test_the_example_at_default_shows_each_target_s_search_path`, over the walk's own Targets); `test_report_explore_searched.py` is removed, and the search-off honesty test reads the default search.
- Outside Files: `tests/repo/test_test_registry.py`'s `TODAY_S_WALKS` and `BUILT_IN_EXPLORE_WALKS` updated to the walks this ticket registers (an expectation its behaviour changes).
- Implement phase: `explore_walks.py` now builds the seven full walks (`example-<workflow>`, one builder, registered by one comprehension in `tools/test_registry.py`): `prepared_example` is end to end's prepare of the orders (Dashboard edit, stop before the Report and resume, `go_after_report_interruption`), and `explored_study`, `described_study`, `periods_study`, `effects_study` (the staffing prepared and the graph drawn inside it), `experiment_study` and `forecast_study` each copy it and run their Workflow; end to end's Run-file helpers moved there, and `test_end_to_end.py` copies each walk in (`study` is effects' Study, where the resume and edit runs stay for 07). Choice the ticket left open: the shared explore walk keeps the full Report and steps tests' Run file (`example_explore_run`: three Targets, four hypotheses, stated costs, units, `SUITE_ADD`, `interaction_models` 1) with the search at the Run file's default, so end to end's explore run is that one, not its old two-Target run; every reader's assertion holds as it was, but 06 brings the README in line with this run, and the user may prefer the two-Target run instead. The full-size variants still built on it (narrowed, planted and filled models, the Report's fills) turn the search off, as they were walked before; 07 moves them.
- Outside Files: `tests/repo/test_run_tests.py`'s full-readers shard test reads `example-explore` in the place of `explored-example` (an expectation the new walk names change).
- Implement phase, checks: `test_test_registry.py` passes; of `test_report_explore_full.py`'s new tests, `test_the_full_walk_searches_at_the_run_file_s_default` and `test_the_example_at_default_shows_each_target_s_search_path` pass (building `example-prepare` and `example-explore` took 1,131 s with `-n 0`), but `test_the_example_report_at_the_default_search_passes_every_honesty_check` fails at `assert NOT_CONFIRMED not in ...`: at the default search the Report rightly says order_value's search gain is "Not confirmed: no difference was shown". That clause held a search-off promise (a run with no search says nothing of a search gain), which the searched walk can't hold; it is the ticket's "stops and asks the user" case: hold it on a search-off walk (the small walk or the narrowed variant) or drop it. `tests/repo/test_run_tests.py::test_no_file_names_the_test_map_or_the_old_shard_script` fails on the base commit too (`LEFT_FOR_THEIR_TICKETS` still names `.claude/workflows/phased-build.js`, which 4db8e72 fixed), not this ticket's.
- Outside Files: `tests/repo/test_run_tests.py`'s `LEFT_FOR_THEIR_TICKETS` drops `.claude/workflows/phased-build.js`, which 4db8e72 cleared of the test map and old shard script names (shrinking a counter for a fixed break).
- Review fixes: the five full walks on the prepared orders (describe, periods, effects, experiment, forecast) are now one builder, `explore_walks.walked_study(factory, walk, folder)`, driven by the `ORDERS_RUNS` table (`OrdersRun`: Workflow, run name, Run-file change, `fewer_resamples`, a `before` step for effects' staffing and graph, `prepared_staffing`); `walked_on_the_orders` (whose name said "orders" for effects too and whose `fewer` hid the resample count) is folded into it, and `test_end_to_end.py` reads each run through `walked_run(factory, walk)` and ORDERS_RUNS's run names (Standards 1, 3). The module docstring's stale `walked_study` reference now holds.
- Answered, Standards 2 (walk names in three places): `tools/run_tests.py`'s walk reader reads a walk's name only as a constant written at the call (`_value`), so explore_walks keeps them literal, now each once (ORDERS_RUNS's keys, `prepared_example`, `explored_study`); the registry's comprehension and the tests phase's `FULL_WALKS` pin stay, the second being the check on the first.
- Answered, Standards 4 (`small` picks the mechanism): the `small` flag and its two branches predate this ticket (4db8e72's `walked_example` branched the same way); splitting it changes six readers' fixtures outside this ticket's Files, so it is left for 07, which moves the walks' readers. The empty `printed`/`packet_at_stops`/`confirmed` of the full walk are said in `Explored`'s docstring and read only by the small walk's tests.
- Answered, Standards minor: `test_the_searched_variant_s_file_is_folded_into_the_full_report_tests` is the tests phase's pin of this ticket's fold, not mine to change; `go_after_report_interruption`'s patch of `runner._write_report` moved unchanged from 4db8e72's `test_end_to_end.py`.
- Answered, Spec (b): the shared explore walk keeping the full Report test's Run file, and the full-size variants turning the search off, are the Implement phase's flagged choices; they wait on the user with the question below.
- Open for the user (Spec (a), (c)), the ticket's "stops and asks": `test_report_explore_full.py::test_the_example_report_at_the_default_search_passes_every_honesty_check` still fails at `assert NOT_CONFIRMED not in ...`, a search-off promise the searched full walk can't hold (its Report rightly says order_value's search gain is "Not confirmed"). Review fixes left it failing rather than choose: hold the clause on a search-off walk (the small walk or `narrowed-example`), or drop it. The Answer's build counts and reader list are the finish phase's.
- Fix phase, caller: `tests/toolbox/test_memory_budget.py` now takes the run writers, `new_run`, `edit_run_file`, `go_to_the_end` and `staffing_graph` from `explore_walks` (their new home and signatures), and keeps its own two-Target `explore_the_wide_orders`, since the full explore walk no longer writes its Run file through a content function; its workload is unchanged.
- Fix phase, caller: `tests/toolbox/test_workflow_growth.py` keeps its own `_answer_what_waits` and `_go_to_the_end` (its explore answer must reject optional Model proposals before `accept_all`, which `explore_walks.go_to_the_end` runs first), and takes `new_run`, `edit_run_file`, `decide_the_dates` and `printed_by` from `explore_walks`.
- Fix phase: `test_conformal.py::test_mondrian_runtime_scales_with_rows_and_levels` (2.54x against 2.5x on sub-0.1 s jobs under load) passed on rerun; a timing flake, untouched by this ticket.
- Fix phase, blocked: `test_the_example_report_at_the_default_search_passes_every_honesty_check`'s `NOT_CONFIRMED not in` clause is a search-off promise the default-search walk rightly breaks (order_value's search gain is "Not confirmed"); the code is right, and the only fixes (drop the clause, or move it to a search-off walk such as `narrowed-example`) change a tests-phase test, which the ticket's "stops and asks the user" leaves to the user. `test_report_explore.py` (lines 829-854) already holds the clause both ways on the small walks.
- Finish phase, not resolved: `test_report_explore_full.py::test_the_example_report_at_the_default_search_passes_every_honesty_check` still fails at line 119 (`assert NOT_CONFIRMED not in ...`) on 2026-12-13, run alone with `--full` against the cached walk, so the ticket stays open and uncommitted until the user decides the clause (drop it, or hold it on a search-off walk such as `narrowed-example`).
- Maintainer, 2026-12-14: the user decided both open items. The honesty test's search-off clause
  (`NOT_CONFIRMED not in` the Report) is dropped from the full test, since the searched walk
  rightly says "Not confirmed" and `test_report_explore.py` holds the clause both ways on the
  small walks ("Drop it"); the three-Target explore run stays end to end's ("Keep three-Target
  run"), and 06 brings the README in line. `--full` over the changed test files and tests/repo
  then passed (exit 0).

## Answer

- **Full-size builds per test session, before:** end to end walked all seven Workflows in its own
  module fixtures, uncached; beside it `prepared-example` and `explored-example` walked prepare
  and explore again, and `searched-example` explore a third time: ten full-size Workflow runs,
  explore's three.
- **After:** seven, one per Workflow (`example-<workflow>`, one builder in `explore_walks.py`,
  registered by one comprehension in `tools/test_registry.py`), each cached on disk by its
  fingerprint and copied into each reader.
- **Tests that read a removed walk, now reading a shared one:** `test_end_to_end.py` (every
  Workflow), `test_report_explore_full.py` (with `test_report_explore_searched.py` folded in and
  removed), `test_steps_explore_full.py`, `test_steps_explore.py`,
  `test_steps_explore_best_run.py` and `test_steps_explore_quantiles.py`; callers
  `test_memory_budget.py` and `test_workflow_growth.py` take the run writers from their new home.
- The full-size variants (narrowed, planted and filled models, the Report's fills) still build on
  `example-explore` with the search off; 07 moves them to the small example.
