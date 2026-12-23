# 72: The Target gate stops only what it can test, on a bounded sample

Type: task
Status: open
Blocked by: 51, 70

## What to build

Two faults 51's builder found and measured, fixed before anyone exports the gate. A **result
change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)) only for Targets with a
Unit key and for more than 25,000 Training rows.

**1. A strong relation inside Units is stopped.** The gate's copies swap whole Units, each Unit's
rows in their order. Where every Unit holds the same Predictor rows, as in a balanced repeated
design, a swap lines each Target value up with an equal row, so the copies keep the relation and
score as well as the real rows. In `interaction_study` the baseline's loss is 10.08 and the
neighbour fit's 0.28, yet p = 0.41 and the search stops. The same happens in part wherever the
useful Predictor varies inside a Unit.

So with a Unit key the gate stops a Target only where two shuffles both fail to show evidence:

- **Units swapped**, as today: does the relation show between Units?
- **Rows shuffled inside each Unit**, every Unit keeping its own values: does it show within them?

Both read the same two fits and the same statistic, with 99 copies each from the run's seed, and
the search goes ahead where either p is at most 0.05. The first to pass settles it, so the second
is drawn only where the first fails or can't run. With one row a Unit there is nothing inside to
shuffle, and today's one test stands. Where only one of the two can run, it decides alone, and
the evidence says so. Where neither can, the search goes ahead, as today.

This errs toward searching: with a Unit key a Target with no relation passes up to about 1 time in
10, and more often where a Unit's rows follow each other in time. A wrong pass costs fits; a
wrong stop hides a lead. Say both rates where the gate's sentences and guide entry give 1 in 20.

**2. No bound on rows.** The neighbour search compares every Validation row with every Training
row. 51 measured 67.6 s at 160,000 Training rows, and projects near 1 GB of memory at 600,000
Training and 200,000 Validation rows. The gate reads the rows the search's first round of
successive halving reads (`halving.round_samples`: up to 25,000 Training rows and 50,000
Validation rows, whole Units kept together), a stated sample said in its evidence. It is still an
exact test on those rows, and up to 25,000 Training rows it is unchanged.

## Files

- `eda_helper/shuffle_test.py`: the within-Unit shuffle, beside `_order_drawer`, so every caller
  can ask for it; `can_reach_alpha` for both kinds.
- `eda_helper/target_gate.py`: the two shuffles, their evidence and sentences.
- `eda_helper/steps_explore_models.py`: `_target_gate_of` and `_target_gate_artifact` only.
- The Report writer of the gate's evidence, if its fields change.
- `tests/toolbox/test_shuffle_test.py`, `test_target_gate.py`, and in
  `test_steps_explore_search.py` only the gate's own tests. The scaling test of the gate.
- `docs/guide/target-gate.md`, the rebuilt guide, 51's line in `CHANGES.md`, and this ticket.

## Done when

- `interaction_study`'s Target passes. Noise Targets with a Unit key pass at most at the stated
  rate, measured on seeded small samples; without a Unit key nothing changes.
- A Target beyond 25,000 Training rows reads the sample and says so; its memory is bounded, by the
  scaling test's small sizes.
- The byte check against this ticket's base lists every difference.
- The beginner reader has read the new wording, and its report is linked here.

## Comments

- 2026-12-23, maintainer. From 51's reader too: say how large the gain was in the passed
  sentence, soften the guide's "A gain of 0.1 is ordinary for shuffled rows", say what
  time-ordered rows do to the test and what to do (set `rounds` to `off`, or read a pass with
  care), and give the example its Units case.
- Built beside the search tickets. Change nothing else in `steps_explore_models.py`.
