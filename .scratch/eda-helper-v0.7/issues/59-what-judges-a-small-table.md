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

- 2026-12-31, maintainer, **a first look,** by `judges.py`: a line in every Predictor against the same with the planted effect, the Target redrawn 60 times on the same rows. At 1,200 rows with a number (25 plans): one part is sure of the effect in 73.7% of draws and falsely sure in 2.0%; five folds are sure in 94.8% and falsely in 0.0%. The rest is running, and comes here.
