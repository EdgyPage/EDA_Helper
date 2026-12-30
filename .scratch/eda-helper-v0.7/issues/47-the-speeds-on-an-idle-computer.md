# 47 · The speeds, measured on an idle computer

Type: task
Status: open
Blocked by: 20

0.6's [38](../../eda-helper-v0.6/issues/38-speeds-measured-on-an-idle-computer.md), moved here by the user, 2026-12-29: "We can move it to .7 if it's not directly tied to this work."

## What to build

The shipped `eda_helper/rates.json` is from 21 December, before 0.5's search was finished. Measure the Runtime profile as `docs/runtime-growth.md` says, once 0.7's steps are settled, and refresh the rates from it.

- **Ask the user for the time first.** Every other session, and Codex, must be idle.
- Read the load before, during and after. Throw the run away if anything else ran.

## Files

`runtime-history/`, `eda_helper/rates.json`, `CHANGES.md`.

## Done when

- One profile and its report are committed, with the load seen while it ran.
- The Run plan's estimate for the example Study is beside what the run took.

## Comments
