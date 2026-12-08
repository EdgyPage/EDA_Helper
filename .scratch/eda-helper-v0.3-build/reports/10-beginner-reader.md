## Beginner reader

I read the two chart docstrings, captions, axes, legends, tooltips and Source lines. The calibration axes distinguish the model’s predicted chance from how often “yes” occurred. The saved chart still draws one curve when only one summary is supplied.

### Reading stops

1. `eda_helper/charts_findings.py:857,864`, “Dots on the dashed diagonal” and “the dashed curve is after repair.” **Reread.** Both lines are dashed. Call the reference line “the straight diagonal from 0 to 1.” A point at 0.30 across and 0.20 up means the model predicted 30% on average in that group and 20% of the rows were “yes.” A curve closer to the diagonal shows closer agreement in the displayed Validation groups.
2. `eda_helper/charts_findings.py:1682–1684`, “once every other number column is adjusted for” and “0.02 or more in magnitude.” **Reread.** I had to work out what was held fixed and whether a negative value like −0.10 appeared. Suggested wording follows. “An arc shows an estimated association between two number columns while holding the others fixed. The arcs carry no arrowheads or causal interpretation. Thicker arcs show stronger associations of either sign. The chart hides values between −0.02 and 0.02.”
3. `eda_helper/charts_findings.py:849,854–855`, “For each curve, the same Validation rows are cut into bins of equal rows.” **Moment.** I expected corresponding dots to contain the same people. Clarify that each curve groups the same Validation rows by its own predicted chances, so corresponding dots can contain different rows.

### Claims beyond the evidence

- `eda_helper/charts_findings.py:1682`, “An edge means the two columns are related,” reads as a finding about the population. The chart shows a fitted estimate above a display cutoff. “Estimated association” keeps the claim at that level.
- `eda_helper/charts_distributions.py:223`, “missing …,” is the default reason attached to every row omitted from the undirected graph at `eda_helper/charts_findings.py:1668`. The ticket’s sample can omit rows because of the sample cap, so the Source line can give the wrong reason. Use the fit’s actual omission reason if available, or say “outside the rows used for the fit.”
- `eda_helper/charts_findings.py:849`, “the same Validation rows,” is a caller requirement documented at line 826. Equal counts alone cannot establish that the rows were the same. I found no claim that repair improved calibration overall.
