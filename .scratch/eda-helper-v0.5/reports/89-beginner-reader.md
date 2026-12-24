# Beginner reader: ticket 89's changed sentences

I read the experiment, describe, effects and explore pages of `<scratchpad>/v05/t89/study2/practice`. I read the wording from faa0e08e in the code. I changed no file.

- **Read in code only, because the practice Study never shows them:** the kNN card (kNN isn't in that run), and the record's "why" sentences (both chosen models read every Predictor, so no row is classed).
- **Result:** 5 serious stops and 13 minor ones. Most of the mends work, and the last section lists those.
- Paths below are relative to `the ticket's worktree`.

## Serious: I would have told my manager something wrong

**S1. The experiment page's reason for two different numbers points the wrong way.** `eda_helper/report_experiment.py:435-439`, on effect_estimation.html. Stuck.
> "The table of each term's effect reads its differences from the fit of all the Factors, so the two can differ."

- **Why I stopped:** The page gives High less Low as 102.4 in one table and 103.6 in the other. "The fit of all the Factors" sounded like 102.4 is the overall effect adjusted for channel, so I would have quoted it as the better overall number. It is phone's own difference (303.0 less 200.6 in the interactions table), and 103.6 pools all channels. The caption higher up says "first level", but this sentence, the one meant to explain the gap, doesn't.
- **Wording:** "Each difference here is between two plain means of the rows, over every level of the other Factors. In the table of each term's effect, where another Factor has more than 2 levels, the difference is the one at that Factor's first level alone, so the two can differ."

**S2. The coverage fold counts undecided rows as warnings.** `eda_helper/report_explore_confirmation.py:232-234`.
> "Prediction set coverage in each Segment: 4 of 36 rows carry a warning, open to read"

- **Why I stopped:** The count is every row whose Warning cell isn't empty. `_coverage_warnings` (line 239) also fills that cell with "Undecided: no confidence interval, for the reason the coverage column gives." The introduction above says such a row's "warning is left undecided". On a Study with small Segments, I would report failures nobody measured. I saw no undecided row in the parts of this Study's tables I read, so its counts (24 of 54 and 4 of 36) may be right. The fault is in the code.
- **Wording:** Count the two apart: "4 of 36 rows carry a warning and 3 are undecided, open to read".

**S3. Describe says "each pair" and names one, but the list below holds another.** `eda_helper/report_describe_relationships.py:88-90`, on eda.html.
> "The Headline and the graph leave out each pair whose columns go together by how they were made, such as two dates of one row or two columns made from one, since its strength says little new. Here that is order_date_days_since_first and billing_date_days_since_first."

- **Why I stopped:** The tenth pair listed is billing_date_day_of_week and billing_date_days_since_first (0.3487). Both are made from billing_date, so it fits "two columns made from one", but it isn't named. I took it for a real finding. The code only looks at pairs stronger than the weakest pair the graph leads with, and the sentence doesn't say so.
- **Wording:** Name every such pair in the list. Or: "Among the pairs strong enough to lead, that is …. A weaker pair further down the list can be of this kind too."

**S4. "Didn't change those digits" reads as "those Predictors don't matter".** `eda_helper/report_explore_leaderboards.py:255-257`, on model_selection.html.
> "For ols, the lists full and mutual_information score the same, to the digits shown, but hold different Predictors. On these rows, those they don't share didn't change those digits."

- **Why I stopped:** The shorter list lacks items, priority, channel and order_date_month. I would have said OLS doesn't need them. The record on the same page says ols (pruned) lost 10.42 when order_date_month was shuffled and 9.104 when items was. What the scores show is that the two lists as wholes score alike, since Predictors left in can stand in for those left out.
- **Wording:** "… score the same, to the digits shown, though they hold different Predictors. That compares the whole lists. It doesn't show that a Predictor only one of them holds has no use, since others can stand in for it."

**S5. The smallest-lists trials: "1 in 4" of what?** `eda_helper/report_explore_models.py:158-161`. New wording. Held me for two rereads.
> "In trials on 160 made-up samples, some smallest lists were shorter than the best one. Those did worse on new rows than one standard error allows about 1 time in 4 for gradient boosting and 1 in 3 for k-nearest neighbours."

- **Why I stopped:** The only count given is 160, so I read 1 in 4 as 40 of 160. The guide says 14 of 55 and 11 of 31.
- **Also missing:** The table under it lists ols, random_forest, shallow_tree and others, and nothing says what the trials found for them. I took the silence as "those are safe".
- **Wording:** "In trials on 160 made-up samples, gradient boosting's smallest list was shorter than its best one in 55. In 14 of those it did worse on new rows than one standard error allows. For k-nearest neighbours that was 11 of 31. The Statistics guide gives what else was tried. A model not named there wasn't measured."

## Minor

**M1. Why phone?** `steps_experiment.py`, the claim and Headline: "moving priority from Low to High, with channel at phone, changed order_value by 102.4". A reread.
- The words are clear, but I couldn't tell why phone, or whether other channels differ. "First level" isn't defined, and web has the most rows.
- The answer is on another page: channel x priority has adjusted p = 0.943.
- Add after the claim: "phone is channel's first level. Whether the effect differs by channel is in Factor interactions."

**M2. The caption and guide are silent on a 2-level other Factor.** `steps_experiment.py:415-416` and `docs/guide/factorial-designs.md:47-49`: "not a mean over its levels".
- For a 2-level other Factor, the code reads the effect midway between its two levels. Neither text says so, and the contrast made me guess.
- Add: "Where every other Factor has 2 levels, the effect is read midway between them."
- In the guide, the "Yield is 4.1 higher" example now follows "with channel at phone" and seems to illustrate it. Move the new sentence below the example.

**M3. "It need not be the shortest list".** `report_explore_models.py:169`. New wording. A reread.
- "It" follows four sentences about `suite.pin`, so I took it for the pin or the cell.
- "Can score worse" is weak too, since the smallest list can also score worse than the best.
- Move it up beside the definition: "The smallest list need not be the shortest one tried: a shorter list whose loss is more than one standard error above the best list's is passed over."

**M4. Where the link lands.** Same sentence: "What explore left out gives every list with how many Predictors it holds".
- It opens the top of a section covering both Targets, and the list table comes after the table of models against the baseline.
- Say: "its table 'The Predictor lists the search tried'", and link to the Target's own part if that is possible.

**M5. The Segment graph's note.** `charts_findings.py:379`. New wording. A moment.
> "This table shows the overall row alone. Every Segment's scores, intervals and full notes are in packet/graph/segments-confirmation-late.csv, one row for each Segment."

- It carried me to the right file. Dropping "such as those of one level of a Grouping column" was right, since the Confirmation file doesn't hold every whole site.
- "Every Segment" still made me expect all of them there. "The overall row" is jargon until you see it.
- Say: "This table shows only the row for all the rows together. The scores, intervals and full notes of every Segment drawn above are in …, one row for each."

**M6. "47.0% of the Unit resamples".** `winner_checks.py:260`.
- Naming the Target fixed which model is meant. I still didn't know if 47% is bad or what limit it broke.
- Add: "under the 50% that suite.winner_min_first_share asks for", using the run's own limit.

**M7. "For order_value, baseline (full) gives only 1 distinct prediction".** `winner_checks.py:273`.
- It reads as a fault. Only the guide says it is by design. It is already on your list as item 5.
- If it stays, add: "as the baseline does by design".

**M8. "pruned over full" in the record.** `predictor_record.py:403`: "(cycle 1, ols: pruned over full; …)".
- For a moment I read "over" as "beat". "Cycle" is explained only in a caption further up.
- Say: "pruned compared with full".

**M9. "since that needs every check".** `predictor_record.py:553`. Read in code. A reread.
> "No check that ran showed a relation. It isn't classed as noise, since that needs every check."

- Every check to do what? Say: "Calling it noise needs every check to have run, and one or more didn't."

**M10. "(this run has none for this Target)".** `predictor_record.py`, `why_no_p_value`. Read in code.
- None of what? Say: "(this run didn't make it for this Target)". The other two reasons are clear.

**M11. The robust-regression guide disagrees with itself.** `docs/guide/robust-regression.md:38` and `:46-47`.
- The first place says a coefficient outside OLS's interval is a sign that "some rows pull the straight line". The second adds "or misses spread more on one side". With a skewed Target, the first alone sends me hunting for bad rows. Use the longer form in both.
- "Misses spread more on one side" needs a gloss: "(a skewed Target)".
- "Look at the rows with large misses" doesn't say where the Report shows them.

**M12. "Neither says which of the two is right".** `robust-regression.md:47`. A reread.
- "Neither" could mean the two gaps or the two fits. Say: "No gap, large or small, says which fit is right."

**M13. ReliefF's trial and its lesson.** `docs/guide/relieff.md:46-53`. A reread.
- "Drawn three times at each size (3 datasets)" says one thing twice. Say: "in 3 datasets of each size".
- "Too few Predictors, not too many" leaves me asking how many is too few, and what to do.
- Add: "If you know a category matters and this list lacks it, look at its result in the other screens."

## Sentences that claim more than their numbers show

| Where | Sentence | Why |
|---|---|---|
| `report_explore_leaderboards.py:256` | "those they don't share didn't change those digits" | S4. The scores compare whole lists, not Predictors |
| `report_explore_confirmation.py:234` | "N of M rows carry a warning" | S2. Undecided rows are counted |
| `report_describe_relationships.py:88` | "leave out each pair … Here that is" | S3. It isn't all of them |
| `one-se-rule.md:23-24` | "whether a smallest list held up on the Confirmation part depended on the model" | 14 of 55, 11 of 31 and 0 of 10 are small counts. The first two don't differ clearly (Fisher p = 0.34), nor do the first and last (p = 0.10). Say "differed between the models, on few samples" |
| `one-se-rule.md:24-27` | The same passage gives three models | Ticket 55 records that the shallow tree's smallest list was shorter in 0.63 of the 160 samples, the most of any. The guide leaves it out, though it is in the Report's table. Add its count |
| `robust-regression.md:47` | "A smaller gap can be chance" | Both fits read the same rows, so I wasn't sure what chance means here. "A smaller gap is not taken as a sign" claims less |

One that isn't new: "Since priority was assigned at random … changed order_value by 102.4" stands under a Sample ratio mismatch warning with p < 0.001. It is on your list as item 2. "With channel at phone" makes the sentence more exact and so more convincing, which raises the cost of leaving it.

## What carried me through

- **Intervals that reach both ways:** "1.744 lower (from 17.69 lower to 15.21 higher)" was clear at once.
- **Predictor record:** "not isolated … without a number", with the gains given once above the table. The reasons for a missing test grid result also work.
- **Smallest lists in the guide:** "It held in all 10, too few to show that it always would" is a model for the others.
- **kNN card:** "This run dropped knn …" and "The search refused k-nearest neighbours …" now read as two different events, and the links follow only the second.
- **Effects:** "a model of its own (The total-effect model: …), holding fixed its adjustment set" reads as one sentence.
- **ReliefF:** "A likely reason is" claims the right amount.

## The three costliest stops

1. **S1:** the experiment page explains 102.4 against 103.6 without saying that 102.4 is phone's alone.
2. **S4:** tied lists read as proof that items, priority and order month don't matter to OLS.
3. **S2:** the coverage fold's count can include rows where nothing was decided.
