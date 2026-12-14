# CI: the nightly workflow, the walk cache and the shard guard

Type: task
Status: resolved
Blocked by: 02, 05, 13

## What to build

From [T05](../../testing/issues/05-the-memory-and-scaling-jobs.md),
[T02](../../testing/issues/02-sharing-walks-across-ci-jobs.md) and
[T06](../../testing/issues/06-the-test-architecture.md).

- **The memory test leaves the push.** `.github/workflows/nightly.yml`: on a schedule, only when
  dev has changed since its last run, and on request (`workflow_dispatch`), with a 60-minute
  limit; it runs the memory test whole on Python 3.12 at the floor, and builds every walk with no
  cache (T07).
- **The scaling tests stay on every push**, on the 3.13 floor configuration, split across its
  shards so no job carries them all.
- **The walk cache**: `actions/cache/restore` and `actions/cache/save` (v6.1.0, pinned to
  `55cc8345863c7cc4c66a329aec7e433d2d1c52a9`) on the folder `EDA_HELPER_WALKED_RUNS` names, keyed
  per job with a run-unique key and a prefix restore key, so the walk fingerprint decides reuse;
  saved only when a build was written; unused builds pruned before saving.
- **Within a job, `--dist worksteal`** is tried on one CI run against the hand-written
  `ShardScheduling`; the slower goes, its numbers in the Answer.
- **The shard count** is whatever 02's guard asks for at the end of this ticket.
- `dev.yml`'s header comment is rewritten to what it now does.

## Files

- `.github/workflows/dev.yml`, `.github/workflows/nightly.yml` (new)
- `tests/conftest.py`, only for the scheduling change
- `tests/repo/test_requirements.py` and any repo test that reads the workflow files
- `tests/toolbox/test_memory_budget.py`: its docstring's word on where it runs

## Done when

- A push's CI passes on all four configurations, each job well inside 30 minutes, the slowest
  job's wall time in the Answer, before and after.
- The nightly workflow has run once on request and passed, or its failure is a ticket's.
- A second push with no Toolbox change restores every walk from the cache, its saving in the
  Answer.
- The `code-review` skill has run with this ticket as its spec.

## Comments

- Tests phase: `tests/repo/test_requirements.py` pins the workflow files as written (regex over the YAML text): the push jobs' pytest marks (no memory test; scaling on 3.13 floor only), nightly.yml (schedule plus `workflow_dispatch`, never push; one 60-minute timeout; checkout `ref: dev` and a `github.event_name == 'workflow_dispatch'` skip condition; Python 3.12, `pip install -r requirements-dev.txt` only, one `pytest --full -m memory --durations=0` without `--shard`; no cache), read-only permissions and commit-pinned actions in both, the walk cache (restore before pytest, save after, both on the `EDA_HELPER_WALKED_RUNS` path, key with `github.run_id` and the three matrix values, `restore-keys` its prefix, save keyed the same or by `cache-primary-key`, save has an `if:`, a run step naming `EDA_HELPER_WALKED_RUNS` between pytest and save prunes), dev.yml's header naming nightly.yml and the cache, and test_memory_budget.py's docstring naming nightly.yml. `tests/repo/test_run_tests.py`: the guard test's strict xfail dropped, `LEFT_FOR_THEIR_TICKETS` emptied, and a new test that the scaling files sit in more than one shard. The guard fails today with one group alone at about 30 minutes, so the build refreshes `tests/file_seconds.json` from CI's logs (`run_tests.py measure`, the map's Notes give 03 this) before setting the count. Two more things for the build: `tests/conftest.py`'s `memory` and `scaling` marker help still says "one of its four jobs (dev.yml)", and a `schedule` trigger runs only from the default branch's copy of nightly.yml, so check which branch that is on GitHub.
- Implement phase: `dev.yml` drops the memory test from every push job (marks `-m "not memory" -rP` on 3.13 floor, which alone runs the scaling tests, split by the shards; `-m "not scaling and not memory"` on the rest), its header rewritten (nightly.yml, the walk cache, `tools/run_tests.py` for the retired shard script). The walk cache: job-level `EDA_HELPER_WALKED_RUNS` = `${{ github.workspace }}/../eda-helper-walked-runs` (outside the checkout); `actions/cache/restore` keyed `walked-runs-<python>-<libraries>-<shard>-<run_id>-<run_attempt>`, restore-keys its prefix; a step lists the restored walks into `$RUNNER_TEMP/walks-restored` (its time marking the tests' start); after pytest (on success or failure) a step removes every build whose `done` is not newer than that list (unread this job) and sets `written=true` when a build is left that was not restored; `actions/cache/save` runs only then, under the restore's `cache-primary-key`. `nightly.yml` (new): cron `0 4 * * *` plus `workflow_dispatch`; a small `dev-changed` job checks out dev and reports whether dev's last commit is under a day old (no API call, so nothing reaches the network); the `memory` job runs when requested or changed, 60 minutes, Python 3.12, `requirements-dev.txt` (the floors), `pytest --full -m memory --durations=0`, no cache. `tests/conftest.py`'s `scaling`/`memory` marker help and `test_memory_budget.py`'s docstring name where they now run. Left open: GitHub's default branch is `main`, whose tree has no `.github/`, so the schedule (and the Actions tab's request button) fires only once nightly.yml is on the default branch: the user's call (make dev the default, or export the workflow). Not done here, needing a push: the guard (`test_the_repo_s_shards_at_dev_yml_s_count_each_fit_in_15_minutes`) still fails, its group being the seven full walks' readers (`test_end_to_end.py` alone ~28.5 min estimated, 1082 s own plus 626 s waiting), which no shard count shortens and which ticket 14 splits; `tests/file_seconds.json` holds pre-05 CI times and no CI run of this code exists to `measure`, so the count stays 4, and the worksteal trial and the cache's saving wait on a CI run.
- Fix phase: ruff's three findings fixed (two long lines rewrapped, `step_blocks` returns `list(...)`). The shard guard still fails (shard 1 at ~30 min, the end-to-end group alone): only CI logs of this code (`run_tests.py measure`, needing a push) or ticket 14's split of `test_end_to_end.py` (outside Files) can change it; dev's last CI run predates 05, so there is no log to measure yet.
- Review fixes, Standards (all fixed): the save key test builds `cache-primary-key` with an f-string; `cache_step` is `cache_step_index` (its message no longer names dev.yml), with `cache_block` for the tests that want the step itself; `workflow_steps(workflow)` takes the text it reads; `workflow_text(path=WORKFLOW)` is the one reader of both workflow files (`nightly_text` gone); `CACHE_COMMIT` gone: the pin test already holds every action to a commit, and the cache test now holds restore and save to one commit, so bumping the action edits dev.yml alone; `restore-keys` is held to its one-line form (no block-scalar branch); `setting` is `setting_in`; `test_run_tests.py`'s empty `LEFT_FOR_THEIR_TICKETS` and its use are gone (the test asserts no file names them); the scaling-split test finds a file's mark with `SCALING_MARK` (a decorator or `pytestmark` line), not any mention.
- Review answers, Spec: (1) shard count still 4 and guard red, (2) worksteal trial and `## Answer`, (3) Done-when items: declined here, each needs a CI run of this code to `measure` or time, and the guard's ~30-minute group is `test_end_to_end.py`'s, which ticket 14 splits; for the finish phase or maintainer after a push. (4) Schedule on the default branch: the user's call, as noted above. (5) Prune relies on a read touching `done`: it does, `walked_runs.py`'s `walked_run` touches it on every return (the week-unused prune already relies on this); a test of it belongs with walked_runs' tests, outside Files. (6) conftest.py's marker help: the tests phase asked for it, as text its tests assert on. (7) `dev-changed`'s one-day window: an exact "since its last run" needs the Actions API (network) or a cache of the last-tested commit, which the tests phase's no-cache test refuses; with a daily cron, a one-day window gives the same answer except when a run starts late.
- Maintainer, 2026-12-14: the shard guard stays `xfail(strict=True)`, its reason naming 14 and
  the CI-log refresh, so it fails the day it passes and its mark comes off then. Resolved on what
  a local run can hold; the items only a CI run of this code can show (four configurations green
  with times before and after, nightly on request, the second push restoring walks from the cache,
  the worksteal trial, `run_tests.py measure` on fresh logs) go to 12, the release check, after
  the first push of dev. Also to 12: a test that reading a walk touches its `done` file, which
  the cache prune relies on. For the user at the push: the nightly schedule runs only from the
  default branch (main, which holds no `.github/`).
