# 59 · What judges a small table

Type: research
Status: open
Blocked by: 53

Design decisions · [D55](../decisions.md#d55---when-one-model-replaces-another), [D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row), [D77](../decisions.md#d77---what-judges-a-small-table)

## Question

One Validation part judges every step of the search. On a small table, or where a yes is rare, it can't tell a right step from a wrong one. Do folds over the same rows judge better, once the step is chosen again in each fold? It touches no product code.

## Measure

- *Which judge,* in 53's search: one Validation part, as now; folds with the step's column, form and place chosen again in each; the same with the choice held, to show what that costs; folds for the steps and Validation for one last look; folds repeated, or later in time.
- *53's false finds where rows share a Unit,* which nobody has measured. If they pass 5%, carry over the research search's noise by Unit (`fits.Left.sure`) and measure again.
- *A failure that starts at Validation* can only be seen by a later part: what each judge does to the failing meter.
- *Cost,* in fits and CPU.

**Tables.** 46's open plans and 01's at 600, 1,200 and 5,000 rows, all four Targets, and 600 empty tables, some with four rows a Unit. The seven real tables once, at the end.

## Done when

- The marks were committed before the main run, on seeds no run has used.
- Each judge has its figures: signal recovered, tables at the bar, false finds and cost, small tables apart.
- The user has chosen, and the choice is written as steps for 14 and 15 and as a sentence for the Report: how many rows of the rarer outcome a finding needs.

## Comments

- 2026-12-31, maintainer, **a first look,** by `judges.py`: a line in every Predictor against the same with the planted effect, the Target redrawn 60 times on the same rows. Percent of draws in which each judge is sure of the effect, then falsely sure of it where it isn't there (by 2 standard errors):

  | Rows | Target | Tables | One Validation part | Five folds | Five folds, 3 times |
  |---|---|---|---|---|---|
  | 1,200 | a number | 50 | 73.2, 1.5 | 94.9, 0.0 | 95.3, 0.0 |
  | 1,200 | a yes in 50% | 50 | 52.5, 1.6 | 90.8, 0.0 | 90.7, 0.0 |
  | 1,200 | a yes in 10% | 50 | 34.8, 1.5 | 73.3, 0.0 | 73.6, 0.0 |
  | 1,200 | a yes in 2% | 50 | 12.8, 2.1 | 29.4, 0.3 | 29.1, 0.2 |
  | 5,000 | a number | 25 | 94.8, 1.9 | 96.0, 0.0 | 96.0, 0.0 |
  | 5,000 | a yes in 50% | 25 | 90.6, 1.7 | 96.0, 0.0 | 96.0, 0.0 |
  | 5,000 | a yes in 10% | 25 | 75.3, 1.3 | 95.3, 0.0 | 95.5, 0.0 |
  | 5,000 | a yes in 2% | 25 | 43.3, 1.7 | 69.9, 0.0 | 70.6, 0.0 |

  Every judge reads the same rows. Folds gain most where rows are few or a yes is rare, and drawing them three times adds nothing. They are falsely sure less than 2 standard errors should allow, so their error is read too wide, or their bar could be lower. **What this can't say:** the effect is given and not searched for, so no fold had to choose it again. The full results are in `research/06-search/judges-out.json`.
