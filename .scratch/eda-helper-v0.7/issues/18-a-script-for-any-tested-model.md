# 18: A script for any tested model, by number

Type: task
Status: open
Blocked by: 05, 15, 30, 31

Design decisions · [D36](../decisions.md#d36---q1), [D37](../decisions.md#d37---q2), [D40](../decisions.md#d40---q5), [D42](../decisions.md#d42---q7), [D44](../decisions.md#d44---q9)

## What to build

**In the one search:** any fit or any branch is made again from the record, without searching.

**Reproduce a fit or an entire set independently.** Generate a standalone script on demand by fit number or Set ID. Reuse the existing recipe builder and function copier. Repeat the actual fitting sample and transformations for each successful fit, including losers and early rounds. Rebuild the set and verify the recorded decision with its original comparison inputs. Independently calculate the scores and policy results for only the stages reached. Preserve older scripts and give reasons for unavailable evidence and failed fits.

[D25](../decisions.md#d25---every-tested-model-has-a-number-and-a-register-holds-its-full-name): a Replay script for every model tested, not the top ones alone.

- One call takes a number and a packet, and writes that model's script. It needs no run and no Study at hand.
- Every answer in the three top-five lists gets its script with the run, a set's as one script that makes all its models ([D59](../decisions.md#d59---a-ranked-top-five-from-each-search)). Other shown and confirmed models get theirs too, as in 0.6. The rest are built when asked for.
- A fit from an early round read a sample of the rows. Its script draws the same sample, or the log holds what is needed to.
- A script makes the breaks that were kept, and says which `most_breaks` they were found under.
- 44 makes the scripts show the models they make. Keep each step's fitted numbers where it can read them.
- Each transform, chain, ratio, flag, break and split of 0.7 replays, alone and together.

## Files

`replay_recipe.py`, `replay_script.py`, `replay_functions.py`, `run_log/actions.py`, tests, the guide, `CHANGES.md`.

## Done when

- Run outside the Toolbox. Detect changed membership, a changed threshold, scores, a different winner on the same domain, and altered predictions. Replay a complete set and an early fit that never reached Confirmation. Reconstruct raw and weighted evidence separately. A later re-evaluation has its own identity. Measure packet growth.
- Tests: on one small run, the script of every successful fit number in the register is built, run and matches. For a failed attempt verify the recorded reason instead of scoring it. A new kind of feature with no
  step fails a test.
- What the log grew by is here.

## Comments
- 2026-12-30, from the Linux check before the push: on the newest libraries (pandas 3.1.2), `test_the_memory_of_reading_another_dataset_grows_with_the_rows_and_columns_alone` takes 423 bytes a row where its limit is 400. It passes on the oldest. No CI job runs it. Find what holds the 23 more, or give the newest its own figure with why.
