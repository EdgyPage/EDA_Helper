# CI: the nightly workflow, the walk cache and the shard guard

Type: task
Status: open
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
