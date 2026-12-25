# 38: The speeds are measured again on an idle computer

Type: task
Status: open
Blocked by: 30, 31, 35, 36

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

The shipped rates are 21 December's, from before 0.5's search was finished, so time estimates for explore run short. 0.5
measured twice under load and kept neither. The user, 2026-12-24: measure later, on a computer doing nothing else.

- When every other ticket is merged, measure the Runtime profile as `docs/runtime-growth.md` says, and refresh
  `eda_helper/rates.json` from it.
- Ask the user for the idle time first. Check the load before, during and after, and throw the run away if anything
  else ran.

## Files

`runtime-history/`, `eda_helper/rates.json`, `CHANGES.md`.

## Done when

- One profile and its report are committed, with the load seen while it ran.
- The Run plan's estimate for the example Study is beside what the run took.

## Comments
