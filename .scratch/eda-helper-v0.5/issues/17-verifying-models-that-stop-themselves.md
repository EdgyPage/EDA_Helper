# 17: Verifying S2, models that stop themselves

Type: research
Status: open
Blocked by: 14

## The question

[The report](../research/model-cost-and-search-stopping.md)'s §2 and §5, S2: the kernel SVM's 20x jump in the baseline is liblinear
reaching its 1,000-iteration cap when a fold's rows are near the number of kernel columns,
which the search draws from 100 to 1,000. Does capping the kernel columns at about the fold's
rows ÷ 4 end it, and does gradient boosting's own early stopping (`early_stopping=True`,
`n_iter_no_change=10`) replace the search's draw of its iterations?

- Confirm the SVM's cause: log `n_iter_` against rows ÷ components over the search's
  space, at the requirements' minimum scikit-learn and the newest.
- The cap: its picks and Confirmation scores against the reference search, its fits and
  seconds; the memory of the largest setting (200k rows × 1,000 columns, past the budget in the
  report).
- Gradient boosting's early stopping: its picks and scores against the reference, its seconds,
  and the 10% of rows it holds out.
- Cost on each side of the caps (D22), at most one 250k single-model timing per model.

## Files

Research: no Toolbox file changes. Scripts on `research/17-models-stop-themselves`, from
14's branch; findings in `.scratch/eda-helper-v0.5/research/17-models-stop-themselves.md`
and this ticket's Answer come to dev.

## Done when

D23's S2 criterion is met or missed for each of the two, with the SVM's cause confirmed or
not. Each verified one writes its task ticket, a result change (D07).

## Comments
