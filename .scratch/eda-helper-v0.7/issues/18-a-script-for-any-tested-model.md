# 18: A script for any tested model, by number

Type: task
Status: open
Blocked by: 05, 15

## What to build

[D25](../decisions.md#d25---every-tested-model-has-a-number-and-a-register-holds-its-full-name): a Replay script for every model tested, not the top ones alone.

- One call takes a number and a packet, and writes that model's script. It needs no run and no Study at hand.
- Shown and confirmed models get theirs with the run, as in 0.6. The rest are built when asked for.
- A fit from an early round read a sample of the rows. Its script draws the same sample, or the log holds what is needed to.
- A script makes the breaks that were kept, and says which `most_breaks` they were found under.
- Each transform, chain, ratio, flag, break and split of 0.7 replays, alone and together.

## Files

`replay_recipe.py`, `replay_script.py`, `replay_functions.py`, `run_log/actions.py`, tests, the guide, `CHANGES.md`.

## Done when

- Tests: on one small run, the script of every number in the register is built, run and matches. A new kind of feature with no
  step fails a test.
- What the log grew by is here.

## Comments
