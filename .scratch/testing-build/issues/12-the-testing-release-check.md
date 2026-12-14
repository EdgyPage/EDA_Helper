# The testing release check

Type: task
Status: open
Blocked by: 01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 13, 14, 15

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
