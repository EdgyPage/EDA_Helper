# 06: What explore misses across Nodes, measured

Type: research
Label: wayfinder:research
Status: resolved
Blocked by: 02, 03
Findings: branch `research/v06-06-planted-interactions-across-nodes`, file `research/06-planted-interactions-across-nodes.md` beside this map.

## Question

On synthetic Studies with interactions planted across Nodes, how often does explore as built find them,
and how often do the methods from 02 on the joins from 03?

Fix the measures and the decision rule before any run. Plant pairs with and without main effects;
several events per Unit; keys that partly match; a dataset that mixes two processes; and Studies with no
interaction, to count false finds. Report the choice's loss on Confirmation beside the finds. Stay
within the example Study's rows.

## Answer

Resolved 2026-12-24, research branch at `462af01`. [The findings](../research/06-planted-interactions-across-nodes.md),
184 synthetic Studies judged once, and the maintainer's checks at their end. Losses are in percent above the best
possible.

- **Joining the last value matters most**, -14.4 points, mostly from other Nodes' main effects.
- **Drop the main-effect rule**, -0.63 points. The planted pair was kept in 79 of 144 Studies against 46; false keeps
  were 1 of 40 against 2 of 40. It repeated on new seeds.
- **Keep the Validation proof for a pair.** Unproven pairs cost 1.15 points where nothing interacts.
- **The Target gate and round 3 throw out real models.** Judging by the mean miss with the gate set aside, -0.70, and
  no model picked in 100 pure-noise Studies, 40 of them with heavy or skewed misses.
- **Not shown:** the scan and the lean fit at 24 to 46 Predictors. The lower loss for lists barely passed, and didn't
  repeat.
- **Summaries** gain where the Target follows them and cost 3.25 points where it follows the last value.
- **A fault found:** `model_cards.with_interaction_columns` drops a kept pair of two categories, or with a missing
  value. No model can then use a pair the Report says was kept.
