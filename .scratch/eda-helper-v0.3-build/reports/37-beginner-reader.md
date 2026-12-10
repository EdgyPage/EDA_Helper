Beginner reader report: build ticket 37 (decisions from error costs in explore), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b337, diff against 51b9031.

What I read: the whole Toolbox diff, the sentence builder it calls (eda_helper/error_costs.py, `_decision_sentence` and `decisions_from_costs`), `report.claim_html` and `_claim_numbers` (how the Claim shows), `charts_models.cost_curve_chart`, and the guide entries docs/guide/unit-resampled-interval.md, threshold-from-costs.md, cost-curve.md and cost-weighted-rule.md.

I did not run the example Workflow. The ticket's Comments say its fixture takes about 28 minutes. So the Report sentences below are put together from the code and the pinned tests (test_report_explore.py `IN_SENTENCE` patterns, test_steps_explore.py `COSTS`), not read off a written Report. The diff adds no public function except `cost_units_of`, whose one-line docstring read cleanly.

## Stops

1. eda_helper/steps_explore_models.py:79 `COST_ENTRIES = ("unit-resampled-interval",)`. This is what the Claim's "Method:" link shows.
   - Expected: a link to how the threshold or rule is chosen.
   - What happened: I got "The interval that resamples whole Units", Level: Beyond. Its "When the Toolbox runs" names only Segment errors and gaps, and costs are never mentioned. The entries that explain this Claim (threshold-from-costs.md, cost-curve.md, cost-weighted-rule.md, calibration-curve.md) are in docs/guide, but the Report doesn't link them. The ticket says this waits for 48.
   - Held: stuck. Nothing in the Report gets me to how the threshold was chosen.

2. steps_explore_models.py:741 `f"The decision {model} makes from your costs of each kind of miss: {rule}; ..."`, and the yes/no model choice (`_cost_decision_chosen_of`).
   - Expected: the decision to read the leaderboard's top model.
   - What happened: the ticket says gradient boosting fails calibration on the example, so the table names a different model. No caption, Claim or sentence says why that model and not the winner (that it is the best whose chances passed the calibration check).
   - Held: stuck. I had to read the code to learn why.

3. error_costs.py:351-353 (the Claim text): "At a threshold of 0.xx, chosen on Validation from your costs, the expected cost is 35.75 dollars (30 to 41) per row, against … when deciding by the most likely class."
   - What confused me: the "(30 to 41)" has no level and no units, and it sits between the cost and "per row". "Most likely class" for a yes/no Target means the 0.5 cutoff. Only the chart ("comparison cutoff of 0.5") and the guide say so.
   - Held: a reread.

4. error_costs.py:358, the Confirmation Claim: "… Checked on Confirmation, the expected cost is X (a to b) per row, against …".
   - What confused me: the text holds two estimates, Validation then Confirmation. The numbers line under it ("Expected cost per row: X (95% CI a to b); n = …") shows only the Confirmation one, and n is the Confirmation rows. I had to work out which estimate the numbers line belongs to.
   - Held: a reread.

5. steps_explore_models.py:736 "with the interval of the thresholds the Unit resamples choose".
   - What confused me: "Unit resamples" is jargon, and "thresholds … choose" reads backwards. The guide's wording ("choosing it again in each resample") is clearer.
   - Held: a reread.

6. steps_explore_models.py:784, cost-curve table caption: "… with its 95% interval resampling whole Units: the Validation chances' percentiles, the threshold chosen and 0.5."
   - What confused me: the part after the colon is a fragment. Only cost-curve.md told me it lists which thresholds are shown (1st to 99th percentiles plus the two marks).
   - Held: a reread.

7. steps_explore_models.py:746 "Rows count as they are, unweighted." and steps_explore_confirmation.py:191 "The counts are rows as they are."
   - What confused me: "as they are" doesn't say against what. The first has "unweighted"; the second has nothing, and only the older confusion caption explains the stratum weights.
   - Held: a moment.

8. steps_explore_models.py:599 "Where the Objective states what each kind of miss costs, the decision chosen from those costs is shown apart."
   - What confused me: "shown apart" doesn't say where (the cost table below, or the Confirmation part?).
   - Held: a moment.

9. The redrawn confusion table (steps_explore_confirmation.py:183-191) keeps the columns "predicted yes", etc. Its caption says "decided as each class".
   - What confused me: the column says predicted while the rows are decisions at the cost threshold.
   - Held: a moment.

10. The decision table's columns (steps_explore_models.py `_cost_decision_table_of`): `threshold_low`, `most_likely_cost`, `most_likely_low`, `rule` = "cost-weighted", and a `warning` column that is empty when all is well.
    - What confused me: raw snake_case, with no gloss in the caption for "most_likely".
    - Held: a moment.

11. Greyed path: report.py:535 plus steps_explore_models.py:814-817. The reader sees: "No decision was chosen from your costs for late." and then "Shown greyed: the assumptions of the tests that could back this claim don't hold here, since the threshold is unavailable because the Validation calibration check did not pass. …".
    - What confused me: no test backs this Claim. Calibration isn't a test assumption, and "since … because" stacks two reasons. It tells me not to rest a conclusion on a Claim that makes none.
    - Held: a reread. Not on the example run; this is the planted-failure path.

12. charts_models.py:156 (06's caption, now shown in explore): "a cutoff on the model's predicted probability for calling a row positive".
    - What confused me: the sentence, table and guide all say "chance of a yes", and here it is "positive".
    - Held: a moment.

## Sentences that claim more than their numbers show

- error_costs.py:351-353, "At a threshold of …, chosen on Validation from your costs, the expected cost is X (a to b) per row, against Y (c to d) when deciding by the most likely class."
  - The threshold was chosen as the minimum of the Validation curve and then scored on those same rows, so X is optimistic. The sentence doesn't say so; threshold-from-costs.md does ("The Validation cost was used to choose the threshold").
  - "against Y" invites reading Y − X as a saving, but no interval on the difference is given. The two intervals may overlap.
- "the expected cost is …" (same sentence, both steps): "expected" reads as a forecast. The number is the average observed cost on one part's rows (error_costs.py:40, "average observed costs").
- error_costs.py:358, "Checked on Confirmation, the expected cost is …": the "Checked on Confirmation" badge plus "checked" can read as "confirmed". It is one held-out estimate, with no comparison to the Validation figure or test of a difference.
- docs/guide/cost-curve.md: "Compare the costs at the two marks to see the estimated difference in cost per row on Validation." It invites reading a difference from two separate bands. The same entry later says each band is separate, but gives no interval for the difference.

## The three costliest stops

1. Stop 1: the Claim's only Method link goes to unit-resampled-interval.md, a Beyond-level entry about Segment errors. The cost entries that explain the decision exist but aren't linked.
2. Stop 2: the yes/no decision silently reads a model other than the leaderboard winner. Nothing says that model was picked as the best whose chances passed calibration.
3. Stop 4 together with stop 3: the Confirmation Claim's text carries two estimates while the numbers line shows only one, and the sentence's "(a to b)" has no level or units.
