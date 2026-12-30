# Beginner reader: ticket 50, Explore's pages

**What I read:** the ticket, the diff's user-facing text, the four changed guide entries, and the Report of a prepare run and an explore run on the small example data. The runs used the worktree's code and wrote to a scratchpad. I edited nothing in the repo.

**Not seen in a rendered Report:** the smallest-list caption, the learning-curve sentence, "models with interactions", and the "not kept" sentences. For "not kept" I called the function. The others I read in code only. I did not read the whole cheat sheet or every docstring, since the task was the changed text.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-50/`.

## Stops

**1. The same small loss written two ways, side by side. Stuck.**
- Where: Feature engineering page. `eda_helper/steps_explore_interactions.py:529` writes the first sentence, and `eda_helper/report_statements.py` (`claim_numbers`, lines 90-119) writes the second.
- Quote: "The Validation gain in weighted log loss for late ... was −0.0006028. Recipe used: centered product. Validation prediction gain: above −0.001 (95% interval −0.004146 to 0.003283 ...)".
- Expected: one number. I read "above −0.001" as a second, different result, and perhaps a gain.
- The gains do it too: "0.0003068 lower", then "Validation prediction gain: below 0.001".
- `CHANGES.md:32` says "a small loss is written with its digits, not 'above −0.001'". On this page that isn't so yet.

**2. The wide-interval explanation. Stuck, then skimmed.**
- Where: Segments page, `eda_helper/segments_detectable.py:74-80`.
- Quote: "site in {central, harbour} and items > 3.5 (wide interval: could only detect 60.87 or more): the mark measures how wide the interval of its 90th-percentile error is, not how many rows it has. Its figure is more than 2 times the figure on all the rows together. The figure is the shift in that error its rows would find 80.0% of the time in a two-sided test at 5.0%, read from its 95.0% interval; a smaller one could be missed."
- "Figure" is used twice before it is defined. I didn't connect it to 60.87 until the third sentence.
- 60.87 has no unit (dollars), and nothing says what is being detected.
- The full paragraph appears 93 times on this one page, with only the name and number changing. Say it once above the list, then list names and numbers.

**3. A Predictor the tree never uses has an importance of "below 0.001", with an interval "above −0.001" to "below 0.001". Stuck.**
- Where: Library page, Model card of shallow_tree (full), the importance table.
- Quote: "site below 0.001 above −0.001 below 0.001".
- Expected: 0, since `CHANGES.md` says "Rounding is 0 ... how far a model relied on a Predictor whose coefficient is 0". The tree's splits don't name site. I couldn't tell "tiny" from "none". That pattern appears 42 times on the page.
- The rounding is mended in `predictor_record.py`, but the card's table doesn't show it.

**4. "The worst-looking Segment here", on Confirmation. Reread.**
- Where: `eda_helper/steps_explore_segments.py:443`, shown on both pages.
- Quote: "The worst-looking Segment here is site in {central, harbour} and items > 3.5, by the Validation scores of gamma_regression (full), since that model is first on the Validation Leaderboard and Confirmation scores its Segments again. Another model can miss a different Segment most."
- On the Confirmation page, "here" made me expect the worst on Confirmation rows. It is the worst on Validation. "The Segment that looked worst on Validation is ..." would settle it.
- "Since" explains the choice of model, but it reads as why the Segment is worst.
- On the Segments page the next sentence names the same Segment again: "... looks the worst of 21 ranked Segments".
- For priority, three classes give three different "worst-looking" Segments, all by ordered_logit (full). The sentence doesn't name the class.

**5. The pruned-list note. Reread.**
- Where: How this run decided, `eda_helper/report_decided.py:174-176`.
- Quote: "A model fitted on another list, the one picked among them, can still read the column."
- I read "the one picked among them" as a list, then as a column, then as the model. Try "A model fitted on another list can still read the column, and that can be the model picked."
- "Can" left me checking whether it did. Here it did: gamma_regression (full) was picked.
- The note stands above three long "columns not offered" rows that have nothing to do with pruning. The one row it explains (distance_km and travel_minutes) comes last.

**6. The blank-coefficient caption. Reread.**
- Where: Model selection page, `eda_helper/steps_explore_model_details.py:290-293`.
- Quote: "A blank coefficient marks a term that couldn't be estimated (order_date_weekend, site_frequency, channel_frequency, ... and fuel_cost_by_site_deviation): on the Training rows the fit read, such a term never varies or repeats what other terms say."
- Sixteen names sit in the middle of the sentence, and the reason comes after them.
- "Never varies or repeats" first reads as "never varies and never repeats", the opposite of what is meant. Write "either never varies, or repeats what other terms say".
- The Warnings text for the same fit names five "and 11 more", and doesn't say they are blank in the table.

**7. The Model card's formula against its table. A moment.**
- Where: `eda_helper/report_explore_cards.py:525`.
- Quote: "An empty coefficient couldn't be estimated ... The formula counts it as 0."
- The formula above it prints "+ 0 × site_frequency + 0 × channel_frequency ...", so I met the zeros first. The sentence does answer it.

**8. "Bands", "bins" and "n". A moment.**
- Where: calibration table, `eda_helper/steps_explore_model_details.py:174-178`.
- Quote: "Rows with the same chance are in one band, so a model that gives few different chances has fewer than ten bands. n = 1."
- The caption says bands, the column says "bin", and the guide says bins.
- "n = 1" beside a row of 1,058 orders looked like one order. It counts the table's rows. The n is not this ticket's, but a one-band baseline makes it stand out.

**9. Cell width. A moment.**
- Where: Diagnostics page, `eda_helper/charts_winner.py:334-337`.
- Quote: "A cell is this wide: 63.55 for baseline (full), 63.55 for gamma_regression (full), 64.47 for robust_regression (pruned) ...".
- There is no unit (dollars). Nothing says why the widths differ, so I wondered whether it mattered.
- The centre-of-a-cell explanation itself was clear.

**10. The near-dependency caption. Reread.**
- Where: EDA page, `eda_helper/steps_explore_pruning.py:22-27`.
- Quote: "two or more coefficients have over half of their variance on it".
- "Variance on it" means nothing to me at Green Belt level. The guide's Condition indices entry explains it, but the caption doesn't say that the columns hold those shares.
- The caption says "of the Predictors' correlations". The guide says the columns are scaled without taking off their mean, with the intercept included. Those don't sound like the same thing.

**11. "The Training rows the Split kept, without those it left out." A moment.**
- Where: `eda_helper/report_explore_read.py:80`.
- It says one thing twice, so I looked for a difference between "kept" and "didn't leave out".

**12. "Left out: distance_km_log (beside distance_km)." A moment.**
- Where: EDA page, `eda_helper/report_explore_grid.py:433-436`.
- "Beside" didn't tell me which one was fitted. "distance_km_log (distance_km was fitted instead)" would. The rest was clear.

**13. The `few_rows` column. A moment.**
- Where: `docs/guide/detectable-difference.md:47-52`.
- Quote: "marked in the `few_rows` column, such as 'wide interval: ...'". A column named few_rows whose mark is not about few rows needs a reread. The guide does explain it.

**14. Copilot still teaches the old mark. A moment, but it would mislead.**
- Where: `copilot/15-a-lead.md:46, 63, 104, 109`.
- Quotes: "a Segment, "few rows"", "a "few rows" mark says what it could detect" and "It marks few rows: a gap under 1.5 days could go unseen."
- The Report now says "wide interval", so a pasted sentence no longer matches the pattern.

**15. Interaction models "tried". A moment.**
- Where: `eda_helper/steps_explore_interactions.py:393-402`.
- Quote: "its fit with them gave no predicted chance on at least one Validation row, so its fit couldn't be scored. Only its fit without them is shown."
- "Fit" and "them" repeat until I lost which was which. "So that fit couldn't be scored" would help.
- The commonest case ("didn't rank above their fits without them on Validation") was clear.

**Read without stopping:** the guide's "Rows given the same chance always share a bin", the "models with interactions" wording, `already_combined`, "Rows by error from ...", "For order_value, other models did as well or better here", the list of models picked without the baseline, and "Fits with interactions are not in this table".

## Sentences that claim more than their numbers show

- "could only detect 60.87 or more" (Segments page). It reads as a hard limit. The number is what would be found 80% of the time, so a smaller shift can still be found. The guide calls it "a guide, not an exact bar".
- "Then one Predictor is nearly a weighted sum of others" (`steps_explore_pruning.py`). The guide says that a near-dependency can be the intercept and one Predictor, which "means that Predictor barely varies around its mean". The caption is too certain.
- "Their ranks say the same thing" (EDA page and `docs/guide/gaussian-graphical-model.md:26`). Mild: a transform that reverses the order gives opposite ranks, so an arc's sign would flip. "Read the fitted one's arcs as the pair's" has the same gap.
- "The model leans on order_date_week_of_year." (Model card, not changed by this ticket). It gives no size in the sentence, and the interval is 0.005304 to 3.51 dollars.

I found no causal claim and no bare "significant" in the changed text.

## The three costliest stops

1. **Stop 2:** the wide-interval paragraph, with "figure" undefined, no unit, and 93 repeats on one page.
2. **Stop 1:** "−0.0006028" beside "above −0.001" for the same number, which the change notes say is mended.
3. **Stop 3:** "below 0.001 / above −0.001 / below 0.001" for Predictors a model never uses, where I expected 0.
