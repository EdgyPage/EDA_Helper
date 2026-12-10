# Performance at size for 0.4

Type: task
Status: out-of-scope
Blocked by: 16, 19, 21, 22, 23, 24, 26, 27, 29

## What to build

Every Workflow within its allowance at 1,000,000 rows by 40 columns with 0.4's methods
on (explore 30 minutes, the others 10), and memory within about 1 GB working and 2 GB at
peak; the scaling and memory tests 0.4's tickets named, run together.

## Files

- tests/toolbox/test_memory_budget.py
- the scaling tests
- any hot path the measurements find

## Implements

D09 (0.2's performance work list).

## Done when

- `pytest --full` and the hosted memory job pass at size.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **Out of scope** (the user, 2026-12-10): performance at size moves to a later version, and the
  1,000,000-row confirmation is dropped as a requirement of this build. 35 no longer waits on
  this ticket. 0.3's 41 holds the measurements taken so far.
