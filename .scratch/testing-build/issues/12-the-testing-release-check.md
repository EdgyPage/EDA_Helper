# The testing release check

Type: task
Status: open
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
