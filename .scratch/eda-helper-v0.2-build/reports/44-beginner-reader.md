# Beginner reader report for ticket 44

The DataFrame refusal gives a command I can use immediately. The examples make `prediction`, `chance_yes`, and `chance_no` clear. Four places stopped me, ranked by cost. All line references are in `eda_helper/predictions.py` as reviewed.

1. **Line 95 — stuck.** “A new successful prediction replaces that day’s file for this model.” I would call OLS with full and pruned Predictors two different fitted models. Both write `ols-<date>.csv`, as do OLS fits for different Targets in this run. I need to know when to save a copy before comparing fits.
2. **Line 769 — a reread.** “Wrote predictions for …” In the four-row Batch example, the CSV has four rows and only three numeric predictions. I initially read the printed count as the number of successful predictions. “Wrote 4 rows” would match what I find in the file.
3. **Line 99 — a reread.** “`uncertain_because`, saying why the prediction is less sure.” The unseen-site example has a reason and a blank prediction. The extrapolation example has a reason and a numeric prediction. I needed both examples to understand that this column can explain an absent prediction or flag an input that deserves attention. “Less sure” implies a measured loss of confidence that the flags do not quantify.
4. **Line 104 — a moment.** “It prints how many rows each kind of reason marks.” The unknown-channel row can count toward both an unseen-level reason and a missing-value fill. A short note that one row can count more than once would explain why the counts need not add up to the number of flagged rows.

The first three are the highest-cost stops. I found no statistical overclaim in a Report or guide sentence within this review’s scope.

## Newest-library CI follow-up

The unseen-site row now gives the original level and why it was unfamiliar. Its prediction
is blank, and its reason gives no fitted category for that row. A pooled or filled row can
still state the assigned level. The reader noted that “scored as” could clarify that phrase
in a future wording pass.
