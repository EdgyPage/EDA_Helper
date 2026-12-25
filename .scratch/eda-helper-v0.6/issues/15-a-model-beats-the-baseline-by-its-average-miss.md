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
