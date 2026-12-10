## Beginner reader report for ticket 44

Beginner-reader report for ticket 44 (predicting with a 0.3 model). Worktree: `.claude/worktrees/b344` (in the repo). Diff 566d564.

What I read: the new part of the `FittedModel.predict` docstring (`eda_helper/predictions.py`, lines 98-141), the new reason and printout strings (lines 1007, 1010, 1033), the guide entries conformal-prediction-intervals.md, prediction-sets.md, threshold-from-costs.md and cost-weighted-rule.md, and CONTEXT.md's "Grouping column", "Prediction interval" and "Prediction set". I also ran the test module's example run and called `predict` on 40 new rows, giving 3 of them an unseen region 'harbour', for order_value/ols and late/logit. That made a throwaway folder, `<scratchpad>/tmp71b9d5nk`. I changed no repository file.

What the run printed and wrote (abridged):
```
  3 rows with level of region not seen on Validation (pooled prediction interval).
  1 row with level of region with too few Validation rows (pooled prediction interval).
row  chance_no chance_yes prediction_set decision  uncertain_because
1    0.688     0.312      no             yes       ... | region_count 0.0 below the Training range (from 26) | level 'harbour' of region not seen on Validation, so the pooled prediction set
4    0.706     0.294      no             yes       (empty)
```
The card's decision was {'rule': 'threshold', 'threshold': 0.218, 'threshold_low': 0.033, 'threshold_high': 0.227, ...}.

## Stops

1. predictions.py:1007, the row reason, shown as "level 'harbour' of region not seen on Validation, so the pooled prediction set".
   - Expected: a whole clause, like the reasons beside it ("..., read as '(missing)'", "..., filled with 5").
   - What confused me: "so the pooled prediction set" has no verb. Used? Widened? Is it less trustworthy? On top of that, 'harbour' was never in Training either, yet the reason names only Validation, while the docstring's own example (line 126) and the channel reason in the same cell say "not seen in Training". I couldn't tell whether "not seen on Validation" is a weaker or a different condition. I had to read the guide's Going further section to learn what "pooled" means.
   - Cost: stuck, then a lookup.

2. The table itself (row 4 above): `prediction_set` is "no" but `decision` is "yes".
   - Expected: the decision to agree with the set, or with the larger chance.
   - What confused me: the reason is the cost threshold (0.218). But nothing in the table, the printout or the docstring gives the threshold's value or says the decision can go against both the most likely class and the set. Docstring line 123 says only "reaches the card's threshold". I had to open `fitted.card` and then threshold-from-costs.md to understand it.
   - Cost: stuck.

3. predictions.py:117-119: "`prediction_interval_low` and `prediction_interval_high`: the prediction interval, calibrated on the Validation part to hold the share of outcomes the run asked for (its coverage, on the Model card)".
   - Expected: the coverage (90%? 95%?) in the column name, or printed with "Wrote N rows".
   - What confused me: the CSV doesn't say which level it holds. I had to find the card's coverage myself.
   - Cost: a reread and a lookup.

4. predictions.py:128-129: "A Grouping column level with too few Validation rows for its own interval or set, or never seen on Validation, gets the pooled one".
   - What confused me: "the pooled one" isn't in CONTEXT.md. "Too few" gives no number; the guide says 500, the docstring doesn't. "Level" of a column is explained only in the guide.
   - Cost: a lookup (one CONTEXT.md stop, then the guide).

5. predictions.py:122: "`decision`, where the run stated the costs of each kind of miss".
   - Expected: a `decision` column whenever I gave costs.
   - What confused me: by the ticket's Comments, a threshold rule whose calibration check failed gives no `decision` column at all, and the docstring doesn't say so. A user with costs and no column would be left guessing.
   - Cost: a reread (only resolved by reading code and Comments).

6. predictions.py:123: '"yes" where the chance of a yes reaches the card's threshold, else "no"'.
   - What confused me: is that the literal text "yes"/"no", or the Target's class names? My Target was true/false text and came out as no/yes, so the Toolbox renames them somewhere. A Target with classes like "late"/"on time" leaves me unsure what `decision` will hold.
   - Cost: a moment.

7. predictions.py:120-121: "`prediction_set`: the classes, joined by "; "".
   - What confused me: the guide says a set can hold no classes. In the CSV an empty set and a blank (unpredictable) row both show as an empty cell, and the docstring doesn't say how to tell them apart (the test's `set_of` treats empty as an empty set). The same goes for an endless interval (inf in the CSV?) and the CQR case where the low end is above the high end. The guide describes both, the docstring neither.
   - Cost: a reread.

8. The row reason "region_count 0.0 below the Training range (from 26)".
   - What confused me: this comes from earlier code, but it appears now because an unseen Grouping level gets a count of 0. Two flags for one cause; I didn't know region fed a Predictor.
   - Cost: a moment.

9. predictions.py:124: "the class whose expected cost is least", and line 1033, "cost column {name} missing, so no decision".
   - "Expected cost" is defined only in cost-weighted-rule.md (chance × cost, summed). The phrase "cost column" (a Raw column the cost matrix names) is clear only after reading threshold-from-costs.md's example.
   - Cost: a moment each.

10. The printout "1 row with level of region with too few Validation rows (pooled prediction interval)".
    - Two "with"s; it reads as if the row has too few rows.
    - Cost: a moment.

## Sentences that claim more than their numbers show

- predictions.py:118-119: "calibrated on the Validation part to hold the share of outcomes the run asked for". "To hold" states it as certain. The guide and CONTEXT.md say "aims to include" and "should", and the guide adds that it holds only when new outcomes behave like Validation's.
- predictions.py:120-121: "the classes ... that together hold that share of outcomes". Read as a claim about each row's set, when coverage is a share across many rows. prediction-sets.md says outright "A single shipment's set may still miss its actual class."
- predictions.py:123 and the `decision` column itself: the decision is printed as a fixed yes/no from one threshold (0.218), but the card's own interval for that threshold runs from 0.033 to 0.227. Nothing beside the decision shows that uncertainty, so a row at chance 0.10 reads as decided as firmly as one at 0.80.
- The reason "..., so the pooled prediction interval" says nothing about whether coverage holds for an unseen level. The guide's caveat (it holds when new outcomes behave like Validation) matters most for exactly these rows, and the row text gives no hint.

## The three costliest stops

1. Stop 2: `decision` "yes" next to `prediction_set` "no" with nothing on the row to explain it (stuck).
2. Stop 1: "...not seen on Validation, so the pooled prediction set". An unfinished clause, a word ("pooled") not in the glossary, and it names Validation where its sibling reasons say Training (stuck).
3. Stop 3: interval columns that never state their coverage level (reread and lookup).
