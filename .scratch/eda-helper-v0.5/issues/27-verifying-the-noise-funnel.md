# 27: Verifying the noise funnel: a shuffle test, Predictor screening and rounds that shrink

Type: research
Status: resolved
Blocked by: 14

## The question

[D25](../decisions.md#d25---a-funnel-that-only-removes-and-a-shuffle-test-for-noise). Can
explore rule out noise early, honestly and reproducibly, and spend its costly intervals only on
what survives? Three parts, each with a pass criterion fixed before it runs.

**1. The shuffle test (one module, every caller).** A seeded Monte Carlo permutation test:
a statistic on the real rows, the same statistic on B copies with the Target (or one Predictor)
shuffled, p = (1 + number at least as good) / (B + 1), the decision p <= alpha. Its seeds come
from the run's seed. Shuffles keep a Predictor's one-hot block, and a collinear cluster,
together. Measure:
- the false-keep rate on pure noise Targets, at alpha = 0.05 and B = 99, near 5% (Wilson
  interval holding 0.05);
- its power: how often it keeps good scenarios and real Targets, by rows (2k, 5k, 20k) and
  effect strength;
- whether B = 19, 49 or 99 changes decisions, and its cost, where each shuffle reuses work
  (kNN's neighbour table re-averaged; a linear fit's projection reused) rather than refitting.

**2. Choosing Predictors without the full models.** Compare, on every scenario and the
orders data, each Target, these screens against what the final models use (permutation
importance of the full search's best model on Validation, and Confirmation scores of models
refitted on each screen's survivors):
- (a) the test grid's existing adjusted one-Predictor tests (`predictors_against_targets`);
- (b) mutual information per Predictor, with the shuffle test and Benjamini-Hochberg;
- (c) ReliefF, which scores Predictors by nearest neighbours and so sees interactions, with
  the shuffle test;
- (d) shadow Predictors (Boruta's idea): one gradient boosting fit with a shuffled copy of
  every Predictor added; keep the Predictors whose importance beats the best shadow's in most
  of a few seeded fits;
- (e) stability selection: an L1 (lasso or logistic lasso) path on many half-samples; keep
  the Predictors chosen in at least a fixed share, with its stated bound on false keeps.
For each: false keeps on planted noise Predictors, misses of planted ones (an interaction-only
pair among them, which (a) and (b) should miss), cost, and whether its survivors' models are
no worse on Confirmation.

**3. The rounds.** Round 0 the Target gate (the shuffle test on the whole design); round 1 the
best screen from part 2 with VIF pruning; round 2 search and fit on the survivors; round 3 drop
models not better than the baseline by the paired Validation interval; round 4 drop Predictors
whose importance interval holds 0 in every surviving model; back to round 2; stop when a round
removes nothing or after 3 rounds. Compare with today's single pass on everything: the final
pick's Confirmation score, the Leads found (planted ones kept, spurious ones), the rounds run,
how far each shrinks, and the count of resampled intervals (05's cost unit) saved.

## Files

`research/27/` scripts on 14's harness (`research/verification/`), the harness's record under
ticket "27", findings in `.scratch/eda-helper-v0.5/research/27-noise-funnel.md`, this ticket's
Answer, and task tickets numbered 50 onward. Nothing under `eda_helper/`, `tests/`, `tools/`
or `docs/`.

## Done when

- Part 1: the false-keep rate on noise with its interval, power by rows and strength, B's
  effect, cost per decision.
- Part 2: each screen's false keeps, misses (the interaction pair named), cost and
  Confirmation result; a recommended screen, or a combination, with its reason.
- Part 3: the funnel against the single pass on each scenario and the orders data: picks,
  Confirmation scores, Leads, rounds, shrinkage, intervals saved. The funnel passes when its
  pick is no worse on Confirmation (paired interval) in at least 90% of samples, it keeps every
  planted Lead in at least 90%, and it saves intervals.
- Task tickets for what passes: the shuffle-test module, the Target gate, the screen, the
  rounds and their Run file rule and Report section, and ticket 30's refusal moved onto the
  module. Each states whether it changes results (D07).

## Answer

Verified, with one change to the rounds and one screen rejected.
[The findings](../research/27-noise-funnel.md) were measured on `research/27-noise-funnel`,
with 14's harness and `research/27/`'s scripts; the trials are in the harness's record under
ticket "27". No limit was tuned, so every seed judges.

- **Part 1, the shuffle test as the Target gate: passes.** False keeps on noise Targets at
  alpha 0.05 and B = 99: 68/1,100 = 0.062 (0.049 to 0.078). Every clear relation and both
  orders Targets kept 20 of 20 at 2k, 5k and 20k; weak signals are found with rows. It never
  refused where a default model beat the baseline (0/54). B = 19 or 49 changes 3.2% and 1.8%
  of decisions. 2 fits and 99 re-scorings a Target. Tickets 50, 51, 54.
- **Part 2, the screens.** Sound: the grid (noise Targets, any kept, 2/80), mutual
  information (3/80), ReliefF (5/80) and stability selection (0/80). Unsound: shadows
  (11/90 = 0.12, 0.07 to 0.21). The grid and stability miss interaction-only relations;
  every screen misses the pair beside other real Predictors; none is safe as the only list
  (refit no worse on Confirmation 0.49 to 0.87) and each is harmless as an option. Searching
  over every option beat a search with one screen's option in 19 samples for the grid or
  stability, 5 for mutual information, 0 for ReliefF, and lost in at most 1. Ticket 52.
- **Part 3, the rounds: pass with round 4 protected** (it never drops what a screen kept).
  Pick no worse on Confirmation 226/232 = 0.97 (0.94 to 0.99), every planted Lead kept
  116/126 = 0.92 (0.86 to 0.96), 70% of importance intervals saved; with no round 4 (one
  cycle) 0.99, 0.96 and 81%. As D25 wrote it, round 4 fails: Leads kept 91/126 = 0.72
  (0.64 to 0.79). Ticket 53; its default level is the user's.
- **D27's record:** nothing lost (160/160); a planted near-copy left out of the prediction
  list (43 of 80 pairs) is classed redundant with its partner in 43 of 43; the
  interaction-only class needs its own shuffle test on interaction information, which finds
  the pair 240 of 240 with the right partner. Ticket 53.
- **AutoML measurements:** per-model lists never worse (0/160), better in 7/160, no extra
  fit inside the rounds (ticket 56, the user's call); 19% of screen lists duplicate another
  (23% after pruning), fitted once; each model's smallest list within one SE holds on
  Confirmation in 0.65 to 1.00 where smaller: a report beside each model's best, never the
  pick (ticket 55).

## Comments
- 2026-12-20, maintainer, from D26: part 2 no longer picks one screen. Judge each screen on soundness (false keeps on noise bounded, the interaction pair's misses stated) and cost; every sound screen becomes an option of the search's predictors stage, measured on Validation per Study. Part 3 runs the funnel with every sound screen as an option, and measures the gain of searching over screens against the single best one. Report models bucketed by Predictor count (bucket edges proposed from the data, e.g. by doubling: 1-2, 3-4, 5-8, 9-16, 17+), the best per bucket with its paired interval against the overall best.
- 2026-12-20, maintainer, from D27: round 4 and every removal shorten the prediction lists only. Each removed Predictor gets its class (noise, redundant with which, interaction-only with which, uncertain) and its evidence, kept in the record. The task tickets include the Report's account of it. Also measured, from the user's AutoML reading: per-model lists against one shared list, deduplicated lists, and each model's smallest list within one SE of its best.
