# 51: The Target gate: a Target with no relation to its Predictors is said so, not modelled

Type: task
Status: open
Blocked by: 27, 50, and the user's decision below

## What to build

[D25](../decisions.md#d25---a-funnel-that-only-removes-and-a-shuffle-test-for-noise), round
0, as [27](27-verifying-the-noise-funnel.md) verified it
([findings](../research/27-noise-funnel.md), part 1). A **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): a Target the gate refuses
gets no searched models, so its leaderboard, pick and Report pages change. It is stated where
the result is read and in `CHANGES.md`, and it opens the version item for 0.5.0 (D01).

Before explore's search, on each Target, one call of 50's shuffle test:

- **The statistic:** the baseline's Validation loss less the smaller of two stand-ins'
  Validation losses: a linear least-squares fit (one-hot, standardized, fitted on Training)
  and kNN at 25 neighbours on the same design. The loss is the median absolute error for a
  number Target and the Brier score for a class Target, as the leaderboard reads them.
- **The copies:** B = 99 shuffles of the Training Target, from the run's seed. Each copy
  re-reads the linear fit's pseudo-inverse and kNN's neighbour table: 2 fits a Target, then
  B matrix products and B re-averagings, never a refit.
- **The decision:** p <= 0.05 keeps the Target. Otherwise the Target is refused: no searched
  model is fitted for it, and the Report says so in one sentence with p, B and the seed ("No
  model of these Predictors predicts X better than its median on rows it hasn't seen: in 99
  seeded shuffles of X, N did as well. p = ..."). The Target stays in the record with its p.
- Both stand-ins are needed: on the interaction-only scenario `e_clear` the linear fit alone
  keeps 1 of 60 samples, kNN alone 60 of 60.
- The Run file's `rounds` rule (53) turns it off with `off`.

What 27 measured (1,820 gate decisions, 20 seeds at 2k, 5k and 20k rows):

- False keeps on five pure-noise Targets (number and class, mixed and wide designs, the
  orders data with a shuffled Target): 68/1,100 = 0.062 (0.049 to 0.078). Each source's
  interval holds 0.05; the test is exact, so this is chance.
- Power: every planted scenario with a clear relation, and both orders Targets, kept 20 of
  20 at every size. The weak planted signals are missed at 2k rows (strength 0.10: 0 of 20;
  0.20: 2; 0.35: 4) and found with rows (0.35: 20 of 20 at 20k).
- **The gate never refused a Target where any of today's default models beat the baseline
  by its paired Validation interval:** of 240 samples of the weak planted signals and
  `p_num` (20 seeds at 2k, 5k and 20k rows), a default model beat the baseline in 54, and
  the gate kept all 54 (refusals 0/54, 0.00 to 0.07). The gate also kept 41 weak Targets
  where no default model beat the baseline: it is the more sensitive of the two.
- Cost: 2 fits and 99 re-scorings a Target. B = 19 or 49 would change 3.2% and 1.8% of
  decisions, almost all on noise near the line.

**The user's to decide before the build:** what a refused Target shows. Either its pages say
"no relation found" and stop (27's mirror), or its baseline and the gate's two stand-ins are
still shown beside the sentence.

## Files

- `eda_helper/steps_explore.py` (or the search's entry in `steps_explore_models.py`): the
  gate before the search, its record and its Report sentence.
- `eda_helper/shuffle_test.py` (50): the gate's statistic as a caller.
- The Run summary and Report writers for the refusal sentence.
- `tests/toolbox/test_steps_explore_search.py`: a seeded noise Target is refused, a planted
  relation is kept, a run repeats exactly; the gate's two fits are counted.
- `CHANGES.md` (the line below), the Statistics guide entry "Target gate", and this ticket.

## Done when

- The tests pass. The byte check runs against this ticket's base: each Workflow whose
  Targets all pass the gate is byte-equal but for the gate's sentence; each difference is a
  refused Target, and the ticket lists them.
- `CHANGES.md` carries the line below; the version item for 0.5.0 is opened for the user.
- The beginner reader has read the refusal's wording, and its report is linked here.

`CHANGES.md` line:

- **A Target with no relation is said so.** Before searching models for a Target, explore
  tests whether any simple model predicts it better than shuffled copies of itself. Where
  none does, it says so and fits no more models for that Target. On data with no relation,
  this keeps a Target about 1 time in 20.
