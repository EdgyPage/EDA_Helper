# 29: Predictor relevance, discovery and prediction

Type: design
Status: resolved
Blocked by: 27, 18 (both resolved; see Comments)

The user's reading on AutoML opened seven questions about Predictor selection. The Answer
below records the decisions after 18 and 27 reported and the user settled the open choices.

## What the reading said

From the user's notes on AutoML's feature selection:

- AutoML treats Predictor selection as one more part of model selection, using five kinds of
  method: structural filtering (constants, duplicates, identifiers), filters (one Predictor
  against the Target), embedded selection (the model chooses while it fits, as the lasso or
  trees do), wrappers (fit models on different lists and compare) and stability selection
  (repeat on samples and keep what is chosen consistently).
- **AutoGluon**'s optional pruning fits every model, measures permutation importance with a
  proxy model, removes the least important Predictors recursively, refits, and keeps the
  shorter list separately for each model whose Validation score improves. It is off by
  default.
- **DataRobot** builds competing lists (raw, informative, leakage removed, univariate
  selections, reduced by the leading model's importance) and retrains the leading model on the
  reduced list to compare.
- **auto-sklearn** puts selection, reduction, the model and its settings in one search space,
  including no preprocessing at all.
- There is no reason to expect one best list for every model: linear models want few, kNN very
  few, forests and boosting more.
- "Relevant" hides three questions with different answers: does the Predictor carry information
  about the Target (association); does it improve predictions given the others (conditional
  contribution); does this fitted model rely on it (permutation importance). Celsius beside
  Fahrenheit: both relevant, either sufficient, one may get all the importance.
- Finding all relevant Predictors (Boruta's aim) differs from finding a minimal predictive list.
  EDA Helper can pursue both: discovery, prediction and interpretation.

Already decided: D25 (a funnel that only removes, judged by a shuffle test), D26 (no screen
assumed; every option measured; models read by Predictor count) and D27 (removals shorten
prediction lists only; the record keeps every Predictor with its class).

## The design tracts

1. **One list per Target or one per model family?** Today the search picks one predictors-stage
   choice per Target from stand-in models. 27 measures per-model lists (AutoGluon's acceptance)
   against one shared list, on Confirmation, with their cost in fits.
2. **Which competing lists are offered**, and how they are deduplicated: the full list, each
   sound screen's survivors (27), the reduced space for kNN (30), the importance-reduced list.
3. **How the smallest competitive list is picked**: the one-standard-error rule over list size
   (18), and whether it is the pick or shown beside the best.
4. **The three questions of relevance in the Report**: how each Predictor's association,
   conditional contribution and reliance by each model are shown, and how a Predictor is
   classed (noise, redundant with which, interaction-only with which, uncertain; D27). Where it
   sits: explore's Report, a Topic of its own, the Leaderboard, the Model cards.
5. **Models bucketed by Predictor count** (D26): the buckets' edges, and where the buckets are
   shown.
6. **What each tract costs**, against 05's cost unit (resampled intervals) and the D18 runtime
   target, and what moves results (D07) and so the version.
7. **Leakage**: DataRobot's "leakage removed" list. Whether explore flags a Predictor that
   predicts the Target too well to be true, and how (not yet researched).

## Done when

Each tract is resolved, by 27's and 18's numbers or by the user in a grilling session, and
recorded as a decision; the task tickets that build them are written; and this ticket's Answer
lists each tract with its decision.

## Answer

1. D31 and D35, ticket 56. Each Family shares one list, decided by its best fits on
   Validation. The experiment compared named models, so its gains are indicative only.
2. D26 and D28, tickets 52 and 60. Keep the full list in contention with the distinct
   alternatives from the four sound screens and existing lists. Ticket 30 offers kNN a
   reduced space. Ticket 54 alone decides its refusal. Importance can shorten a list only
   under 53's protected `shrink` rule.
3. D28, tickets 55 and 60. Show the shortest list within one SE. Adopt another list only
   on a clear paired gain over full.
4. D27 and D36, tickets 53 and 62. One table per Target in Model selection separates the
   three questions, names the evidence and distinguishes unavailable comparisons.
5. D26, ticket 55. Show 1–2, 3–4, 5–8, 9–16 and 17+ Predictors on the leaderboard and
   in the Report. Include the best score achieved with fewer Predictors.
6. D29, D30, D33 and D34. [27](../research/27-noise-funnel.md) measured 2,892 fits for
   one cycle versus 1,768 in the reference, with 81% fewer importance intervals. Tickets
   51 to 56 change results or what is reported. The first such merge opens 0.5.0. Show the
   gate evidence. No runtime limit.
7. D32, [67](67-verifying-the-leakage-audit.md). Measure the existing Run plan audit.
   Any change to how the Toolbox handles leakage needs a later decision.

## Comments

- 2026-12-21, maintainer. The user's choices and delegated decisions are D31 to D36.
  The nearby suite passed. The standard suite's single failure was the temporary Git remote
  test. Git's shell could not start in the Windows sandbox. That test passed in isolation
  outside it. No production or test code changed for this design ticket.

- 2026-12-20, maintainer, from 18: tract 3 is settled by the numbers. The smallest list within one SE of a model's best is reported beside its best, not picked: it holds for OLS (1.00, and truly a little better) but not for gradient boosting (0.898, truly worse by 0.20 SE). Tract 2's pick between lists: 18's paired-interval rule (keep every Predictor unless another list is wholly better on Validation) passes D23 at 0.987, ticket 60, waiting on the user's call on D26's 'the best by Validation is kept'.
- 2026-12-20, maintainer, from 27: tract 1 (per-model lists) measured: same pick in 143/160, never worse on Confirmation (0/160), better in 7/160; no extra fits inside the rounds, twice today's fits against the stand-in design. Ticket 56, the user's call (D27's last clause). Tract 2 settled: four sound screens (grid, mutual information, ReliefF, stability selection) beside the full list, deduplicated (19% of lists repeat); shadows unsound until they get a Target-shuffle null (ticket 52). Tract 4 settled in part: the classes work (redundant 43/43 with the partner named; noise 947/967); interaction-only needs its own shuffle test on interaction information (240/240, false keeps 0.049), in ticket 53; how the Report shows the three questions of relevance is still open. Tract 5: ticket 55. Tract 6: 27's costs per screen and per round. Tract 7 (leakage) is unresearched.
