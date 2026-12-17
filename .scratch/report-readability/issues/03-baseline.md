# The baseline's study command

Type: task
Status: open
Blocked by: 02

## What to build

The command that makes the fixed inputs every round reads
([D08](../decisions.md#d08---the-baseline-reports)). Split from the baseline's tasks, now
[07](07-baseline-tasks.md) ([D25](../decisions.md#d25---the-baseline-is-made-between-two-tickets)).

- **`review_output.py study <folder>`** makes the baseline runs in a new example Study:
  prepare (orders, then staffing, with the README's Causal graph drawn), describe on orders
  (no Target), the full explore run on order_value and late, and effects on staffing. Each at
  the Toolbox's normal settings, answering each stop as the end-to-end walks do: the explore
  run is the README tutorial's (`tests/toolbox/explore_walks.py`'s `explored_study` follows
  it); the others take the Run file edits `explore_walks.py` gives them (`name_the_orders`,
  `name_the_staffing`, `name_described_orders`, `estimate_staffing`, `staffing_graph`).
  Read those settings from one place, so `study` and the walks can't drift apart; the test
  conveniences (fewer bootstrap resamples, stub Reports) are not the baseline's.
- After the runs, `study` marks the Study into `<folder>/review/` with 01's `mark`, and writes
  `<folder>/made.json`: the commit, the date, and each run's folder.
- The git-ignored `Prototype/run_example_sweep.py`, which this replaces, imports
  `test_end_to_end`, which no longer exists; it is deleted.

## Files

- `tools/review_output.py`, `tests/repo/test_review_output.py` (`study`)
- `tests/toolbox/explore_walks.py`, only to move settings `study` reads into one place
- delete `Prototype/run_example_sweep.py` (git-ignored)

## Done when

- A test makes a small Study with `study`'s steps (not the full explore run, which CI's
  walks already cover) and finds each run's Report and the marked copy.
- The `code-review` skill has run with this ticket as its spec.
- Not a build phase's job: running `study` on the full example takes about 90 minutes. The
  maintainer runs it after this ticket, for 07.

## Answer

## Comments
- Maintainer, before the build (2026-12-17): the maintainer's attempt to make the baseline
  with the copied `Prototype/run_example_sweep.py` failed: it imports `test_end_to_end`, whose
  settings moved to `tests/toolbox/explore_walks.py`. So the ticket was split (D25): this one
  builds `study`; the maintainer runs it; 07 writes the tasks against its runs. The copied
  script is in this worktree's `Prototype/` (git-ignored) for reading; delete it here, and the
  maintainer deletes the main checkout's.
