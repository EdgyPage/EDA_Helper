# 37: Two leftover trials of GitHub's test times

Type: task
Status: resolved
Blocked by: -

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

From the [testing build's map](../../testing-build/map.md), never run:

- `--dist worksteal` against today's slowest-first order, on two CI runs of the same code. It needs a push of its own
  on a branch, which is the user's.
- `job_minutes` leaves out the time files wait for a walk to be built, so it planned the nightly's explore shard at 17.5
  minutes where CI took 23.9. Count the wait.

The 30-minute limit that once cancelled jobs isn't a problem now: 0.5's last push took about 15 minutes.

## Files

`tools/run_tests.py`, `tests/conftest.py`, `.github/workflows/`, their tests in `tests/repo/`.

## Done when

- `job_minutes` is within 2 minutes of CI's own time on the last nightly recorded in `ci-history/`.
- The trial's two times are here with the choice, or the ticket says that the user didn't want the push.

## Comments

- Tests phase: `tests/repo/test_run_tests.py` pins the wait through `run_tests.job_minutes`: `test_a_job_counts_a_file_left_waiting_while_every_worker_waits_on_a_walk`, and `test_the_recorded_nightly_s_explore_shard_is_estimated_within_2_minutes_of_ci_s_time` on each configuration of run 49767405833, the last nightly in `ci-history/`. In its logs, CI's times fit `test_steps_explore_best_run.py` and `test_steps_explore_quantiles.py` running one after the other on the worker `test_readme.py` freed (18.7, 20.8, 20.8 and 21.2 minutes against CI's 18.3, 20.1, 20.1 and 21.1); each file to the first free worker would still fall 2.5 to 3.2 minutes short. The worksteal trial has no test: it waits on the user's push.
- Implement phase: `job_minutes` now plays a job's files out on its 4 workers as `ShardScheduling` deals them, each walk waited for once. The two readers ran in a row because xdist hands a worker holding two tests or fewer another file at once, and each has one test: the estimate counts a file's test functions for this (a parametrized file, or one not in the tree, counts as more than two). By `tests/file_seconds.json` the nightly's explore shard is now planned at 21.4 minutes (15.8 before), under the 30-minute guard; the push's slowest shard stays at 9.2, with some quick files dealt to other shards. Not run: the worksteal trial, which waits on the user's push.
- Review fixes: Standards 1 to 6 and 8 fixed. The shards' groups are now ordered by `job_minutes([group])`, the one estimate; both plans are unchanged by it. Standards 7: `ShardScheduling`'s docstring now names `job_minutes` as what to change with it. Sharing the code is declined, as the scheduler deals live test nodes through pytest-xdist's own classes and the estimate deals files by their seconds.
- Spec (c) fixed: a file's tests are counted without those marked `scaling` or `memory` (the jobs pass `--full`, so they leave out no slow test by mark), and with those it imports, as the end-to-end files do. Checked against pytest's own collection for a push and the nightly: every file now falls on the right side of `HANDED_ON_AT`, and the minutes are the same (9.2 and 21.4 for the slowest shards). `test_a_job_hands_a_file_on_by_the_tests_it_runs_not_those_left_out_by_mark` holds it.
- Spec (a) 2: the 2 minutes are held for each configuration by its own recorded file times. `plan nightly` gives 21.4 for the explore shard from `tests/file_seconds.json`, which keeps the most seconds any log gave, so it plans the slowest job: 0.3 minutes over CI's slowest configuration (21.1), and 1.3, 1.3 and 3.1 over the others (20.1, 20.1 and 18.3).
- Spec (a) 1, still open: the worksteal trial needs the user's push, or their word that they don't want it. The ticket can't close before one of the two.
- Finish phase: the job estimate is committed, and the status stays `open`: the second "Done when" is unmet, as no record holds the trial's two times or the user's word that they don't want the push. Set it `resolved` once one of the two is written here. No edits were made outside `## Files`.

- 2026-12-29, maintainer. **Two of the push's 16 jobs were cancelled at the 30-minute limit** (run 52658969931, shard 3), with no test failed. `test_steps_explore_search.py`
  takes 922 s where `file_seconds.json` said 52, and `test_steps_explore.py` 928 s where it said 302, since a search now always runs. The seconds are measured again from
  that run's 14 whole logs, and the longest of 4 shards is planned at 18.3 minutes. That is over the 15 a plan aims for, and more shards don't help, as each of
  the two is one file on one worker. Splitting each file in two would, and is left for whoever next works in them.
- 2026-12-29, builder. **Each push shard is planned at 13.5 minutes again, at 4 shards** (18.3 before; the nightly's longest stays at 21.4). Three files are split by subject, every test moved whole:
  `test_steps_explore_search.py` (386 s) and `test_steps_explore_search_lists.py` (537 s); `test_steps_explore.py` (423 s) and `test_steps_explore_progress.py` (529 s, 492 of them one test);
  `test_report_explore.py` (369 s) and `test_report_explore_search.py` (385 s), as its 751 s after its walk also passed 15 minutes. What two parts need is in `explore_searches.py` and
  `explore_report_parts.py`. The seconds are the parts' own tests' in run 52658969931's logs, taken before two runs were shared, each built again by every test or case that read it, by a
  module fixture (`unstopped_search`, `decided_study`), so they are a little high until CI's next logs. Edits outside `## Files`: the split files, and the imports of the test files that read their helpers.

- 2026-12-30, maintainer. **The worksteal trial, at the user's word: today's way stays.** Two pushes of the same code (`c2c24320`), each on a branch of its own
  with no cached walks: run 52690466791 with `ShardScheduling`, run 52690466745 with `--dist worksteal`.

  | | Today's way | worksteal |
  |---|---|---|
  | The 16 jobs together | 195.6 minutes | 250.7 minutes |
  | The longest job | 16.6 minutes | 27.0 minutes |
  | Job by job | faster in 12 | faster in 4 |

  Four jobs of the second failed one test each, `test_a_push_runs_the_standard_level_and_no_scaling_test`, which reads the workflow's own line: no other test
  failed. The computers of a shared runner differ, but 28% more time in all is past that. A file whose tests are split over workers builds its
  fixtures on each. The branches `trial/loadscope` and `trial/worksteal` are never merged. **The ticket is done.**
