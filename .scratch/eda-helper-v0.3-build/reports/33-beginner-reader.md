## Beginner-reader report

I read the Describe notebook, the changed step docstring, the three new sections in the generated Example Report, and the related Statistics guide entries.

| Where I stopped | What held me |
|---|---|
| Describe notebook, “Find unusual rows and measure drift” is a placeholder and produces no results yet. | **Stuck.** The notebook tells me to expect no output, but the Report contains all three sections. The placeholder wording comes from `workflows.py:106`. |
| Drift table, AUC `1.0` for both comparisons, with `split_left_out` and `split_stratum_weight` among the ranked Predictors. | **Stuck.** I looked up those columns to understand whether the measured data changed or the model detected how the Split was made. The graph also lists `split_stratum_weight` among its fitted columns. |
| Report Summary, “The drift checks read Predictor values from Training, Validation and Confirmation.” | **A reread.** The notebook defines a Predictor as a column offered to explain a Target, but Describe has no Target. It also says Confirmation is opened once. I needed the guide to distinguish reading column values for drift from checking associations on Confirmation. |
| Gaussian graphical model, “Training draw: n = 28,915 rows (every row, no sample drawn). Rows with all fitted values: 28,160.” | **A reread.** I had to infer that all Training rows were considered and 755 lacked usable data. “Fitted values” initially sounded like predictions. The figure links two different files both labeled `gaussian-graphical-model.csv`. |
| Unusual rows, “highest-scoring 1% of eligible Training rows,” and the comparison’s `group median` and `rest median`. | **A moment.** The caption gives the eligible count and explains which rows stay. The table labels made me check whether “rest” meant all rows or the other scored Training rows. |
| Drift tables, `fit_rows`, `score_rows`, and `n = 15,375`. | **A reread.** I had to add the scoring counts to understand `n`. Counts refer to the two comparisons separately, so the total can count a Training row twice. |

## Wording that may overstate the evidence

- “Above 0.7, the table lists up to five Predictors it relied on most.” I read this as a broader claim about how the model makes decisions. The guide describes the narrower measurement: which columns made held-out AUC fall most when shuffled. With Split bookkeeping among those columns, I would also hesitate to interpret the Example’s perfect AUC as evidence of a shift in measured data.

The three longest stops were the stale notebook instruction, the Split bookkeeping in the diagnostics, and the distinction between reading Confirmation values and opening Confirmation for an association check.
