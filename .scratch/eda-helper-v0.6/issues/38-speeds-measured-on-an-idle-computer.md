# 38: The speeds are measured again on an idle computer

Type: task
Status: resolved
Blocked by: 41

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

- 2026-12-29, maintainer. **Moved to 0.7.** The user: "We can move it to .7 if it's not directly tied to this work." It isn't: it refreshes the
  speeds behind the time estimates, and changes no result, model or Report number. Until then the estimates rest on 21 December's
  speeds, a run's own history replaces them after the first run of a Study, and the Run plan says first that the model steps aren't counted.
  It is in [0.7's notes](../../eda-helper-v0.7/handoff-notes.md), as it stands above.
