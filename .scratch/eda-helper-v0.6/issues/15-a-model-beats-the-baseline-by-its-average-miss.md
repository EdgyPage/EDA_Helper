# 15: A model beats the baseline by its average miss, and the Target gate warns

Type: task
Status: open
Blocked by: -

## What to build

[D14](../decisions.md#d14---the-baseline-is-the-targets-own-shares) and
[D15](../decisions.md#d15---what-the-search-may-refuse).

- Round 3 (`steps_explore_search_rounds._judged_models_of`) judges a model's gain over the baseline by the mean
  absolute miss, or log loss for classes. The Leaderboard's ranking measure doesn't change.
- The baseline doesn't change: Training's shares, or its median.
- The Target gate keeps its two checks and p-values and stops nothing. The Report says that the evidence was weak and
  that the search ran anyway. 0.5's overrule by a plain fit then has nothing to do, so remove it.
- `rounds` keeps its settings; `gate` and `off` say what each still does.
- A **result change**.

**Measure first.** 0.5's 82 found that plain fits let 35 of 420 small noise Targets through (400 Training rows)
before it corrected for the number compared. 06's 100 noise Studies let none through, at 1,200 Training
rows. Count false finds at 82's size, searched fits included, before anything else is built. Correct for the
number of models compared if the interval's low end is above 0.05.

## Files

`steps_explore_search_rounds.py`, `steps_explore_search_gate.py`, `steps_explore_search.py`, `target_gate.py`,
`report_explore_pruning.py`, `run_file.py`, `run_plan.py`, `notebooks.py`, `dashboard.py`, their tests,
`docs/guide/target-gate.md`, `guided-search.md`, `CONTEXT.md`, `CHANGES.md`.

## Done when

- The false finds are in this ticket, by Target type, with their intervals and the rule that follows.
- Tests: a Target held only by a pair is searched and its model kept; pure noise picks the baseline; a Target with
  heavy-tailed misses behaves the same.
- What the wider search costs on a Target that holds nothing is measured on the example Study.
- The byte check's differences are explained, and the beginner reader has read the change.

## Comments

- 2026-12-24, measure first. **The rule that follows: no correction for the number of models compared, for any
  Target type.** Nothing in the Toolbox was changed.

  **What was run.** 1,890 synthetic Studies at `ecea56e1`, one Target each, one row a Unit, 8 Predictors (5
  numbers, 2 categories, a yes/no), default Run file: read, test grid, pruning, then the models step with its
  interactions and whole search. Replaced in memory: the Target gate stops nothing, and round 3's gain is the mean
  absolute miss or log loss, with the same whole-Unit resamples, seed and level. Each model's best fit is still
  chosen by today's ranking measure. In five Studies, the published Leaderboard and the ruled-out record were read
  and agreed with the rule. A run compared 4 models for a number Target and 3 for the others (3 to 8 fits). A
  false find is a Leaderboard led by a model, on any class's board for several classes. The correction (as in 82,
  each interval at 1 - 0.05 / models compared) was read from the same fits.

  Targets that hold nothing (95% Wilson intervals):

  | Target | Training, Validation rows | Model picked, no correction | Plain, searched | Corrected by models |
  |---|---|---|---|---|
  | Number | 400, 400 | 3/300, 1.0% (0.3 to 2.9) | 2, 1 | 0/300 (0.0 to 1.3) |
  | Yes/no | 400, 400 | 0/300, 0.0% (0.0 to 1.3) | 0, 0 | 0/300 (0.0 to 1.3) |
  | Three classes | 400, 400 | 0/300, 0.0% (0.0 to 1.3) | 0, 0 | 0/300 (0.0 to 1.3) |
  | Number | 1,200, 400 | 1/120, 0.8% (0.1 to 4.6) | 0, 1 | 0/120 (0.0 to 3.1) |
  | Yes/no | 1,200, 400 | 1/120, 0.8% (0.1 to 4.6) | 0, 1 | 0/120 (0.0 to 3.1) |
  | Three classes | 1,200, 400 | 0/120, 0.0% (0.0 to 3.1) | 0, 0 | 0/120 (0.0 to 3.1) |
  | Number | 400, 133 | 1/90, 1.1% (0.2 to 6.0) | 0, 1 | 0/90 (0.0 to 4.1) |
  | Yes/no | 400, 133 | 6/90, 6.7% (3.1 to 13.8) | 2, 4 | 1/90, 1.1% (0.2 to 6.0) |
  | Three classes | 400, 133 | 0/90, 0.0% (0.0 to 4.1) | 0, 0 | 0/90 (0.0 to 4.1) |

  Every low end is below 5%, so the ticket's rule asks for no correction. At 82's size each type's whole interval
  is below 5%. A third of a number Target's Studies each had normal, heavy-tailed and skewed noise: 2, 0 and 1 of
  100 at 400, 400. The gate had refused 1,455 of the 1,530, so it is not what keeps the count low.

  **Why it is lower than 82's 35 of 420.** The measure. On the same fits, today's measure would keep a model in
  38 of 300 yes/no Targets at 82's size (AUC, 12.7%) and 5 of 300 number Targets (median miss). A fit of noise
  pays for it in log loss or mean miss, while its AUC falls either side of 0.5.

  **What a correction would cost**, 30 planted Studies a cell: three main effects sharing 5% of the variance, or a
  pair alone holding 20% (for classes, of the number that was cut into them). Model picked, without and with it:

  | Target | Main effects, 400 | Main effects, 1,200 | Pair, 400 | Pair, 1,200 |
  |---|---|---|---|---|
  | Number | 22, 19 | 23, 21 | 22, 22 | 27, 23 |
  | Yes/no | 5, 3 | 14, 7 | 22, 21 | 23, 23 |
  | Three classes | 2, 0 | 10, 6 | 5, 3 | 15, 9 |

  It would lose 33 of 190 real models: 20 of 76 with main effects (26%, 18 to 37) and 13 of 114 with a pair (11%, 7
  to 19). Without the gate, a model was picked in 120 of the 243 planted Studies it refused.

  **For the build:**
  - **Rounding can keep a model that says nothing.** In 539 of the 1,530 noise Studies a searched fit gave the
    baseline's own answer. Its gain was then about 4e-17 with an interval "above 0" in one trial Study, so I counted a
    gain within 1e-9 on every row as 0. Today's code has the fault: in 10 three-class Studies (9 of them noise) it
    kept a model, and all 10 were such ties. The table assumes this guard. Build it, with a test.
  - **The new measure finds fewer weak yes/no Targets.** With main effects, AUC kept a model in 28 of 30 Studies at
    both sizes; log loss kept 5 at 400 and 14 at 1,200. Part of AUC's count is its false finds. D14 chose
    log loss, so this is a cost to state, not a reason to change it here.
  - **Several classes: the fit picked may not be the one judged.** Round 3 judges a model's best fit by log loss, and
    each class's board ranks by AUC. In 12 of 32 picks a board was led by another fit of the kept model, and
    three such fits did far worse than the baseline on Confirmation in log loss. Today's code does the same.

  **What weakens this.**
  - Yes/no at 133 Validation rows, about what the default Split leaves beside 400 Training rows, is unsettled: 3.1%
    to 13.8% holds 5%. The rule as written still says no correction. I added this size as a check before the full
    run, and more Studies there would settle it.
  - Not run: rows that share Units, more or wider Predictors, models added by `suite.add` (more chances to pass),
    `rounds: shrink`, a rare class, or 0.6's other changes to which pairs reach the search.
  - The planted cells have 30 Studies each, so read the totals rather than one cell.
