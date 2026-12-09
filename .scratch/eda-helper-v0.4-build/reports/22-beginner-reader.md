Beginner-reader report: ticket 22 (a category exposure, each level against the best), its worktree, diff against 8eee406.

Your request was different: you asked for an explanation of the slowdown fix and whether interaction-effects work kept running after the first interaction model fit. Ticket 22 doesn't touch that. Its diff changes only effects_models.py, steps_effects.py, report_effects.py, wording.py and their tests, so this report doesn't answer your question. That needs a separate look at the interaction-screen code, most likely the fix/readme-interactions commits 4b16524 and c75d7f7.

How I read it: I went through the changed docstrings, the new refusal text, the claims and sentences, the caption and the Report paragraph. I also used test_steps_effects' `finished_with_sites` and test_report_effects' `finished_with_sites` to print the real node-effects rows and the rendered Report Target sections. Those runs wrote to temp folders only (test files in my scratchpad and pytest's temp folder). Nothing in the repo was edited.

## Stops

1. **The claim and the estimate name different levels (stuck).** Here is what the run printed for `late`:
   - claim: "... the share of Units where late is yes at site north would be 11.6 percentage points lower (95.0% CI 8.7 to 14.6) than at site south, the site with the most rows."
   - the row's contrast and estimate: "site east rather than site south", −26.65.
   - The Report's "Effect:" line under that claim gives −26.65, the east figure.
   - I expected the headline number to match the headline sentence. The cause is in `effects_models.py` `_level_claims_of`: `claim = f"{segment}with {held_fixed} held fixed, {clauses[0]}"`. This uses the first row of the table. The estimate, from `furthest = named["difference"].abs().idxmax()`, uses the level furthest from the reference.
   - It matched for delivery_days only by chance: south happened to be both first and furthest.

2. **report_effects.py:557, "its estimate is the level furthest from the best, its interval set for every level at once" (reread).**
   - The estimate is a difference, not a level.
   - With no `better`, nothing is "the best". The comparison is with the level with the most rows, and this paragraph doesn't say so.
   - I couldn't work out what "set for every level at once" means. I guessed simultaneous intervals, but that is past Green Belt. The same phrase is in the claim sentence "each interval is Hsu's comparison with the best (MCB), set for every level at once".
   - The caption at steps_effects.py:446-448 ("it is the level furthest from the best level, each level compared with the best in the claim and its sentences") has the same two problems.

3. **"Effect: 1.533 days (95.0% interval 1.449 to 1.617 days, n = 4,584 ; p < 0.001, < 0.001 after Benjamini-Hochberg over 7 tests)" (stuck).**
   - I read that p as belonging to the south-vs-east difference. Only two sentences later does "The p-value is of one overall test of whether delivery_days differs across the levels of site at all" say otherwise. That sentence doesn't name the test either.
   - The guide entry says it is one-way ANOVA for a number and chi-square for a yes/no Target. But in effects a yes/no Target reaches best_level as adjusted floats (`_rate_comparison_of`: "reached it as numbers"), so I take it to be ANOVA on adjusted shares, not chi-square. The guide doesn't cover that case.
   - The guide's best_level docstring says `overall_p` is "not corrected for the comparisons", yet here it joins the Benjamini-Hochberg family ("over 7 tests"). Was it one of the 7?

4. **"total-effect model (MCB)" in the source line's "Other tests drawn here", and `model : MCB` in the table (reread).** MCB is a way of comparing levels, not a model. Calling it a "total-effect model" made me hunt for which model was fitted. The answer, a least-squares adjustment and then MCB, is only in the effects_models module docstring: "on the Target less what the adjustment set explains in a least-squares fit beside the levels". I couldn't parse "beside the levels" either. I guessed it means the levels are in the same fit.

5. **The chart caption, "each dot is how much delivery_days would change, in days, as a Node's exposure moves across its contrast (for a number, from its 25th to its 75th percentile)" (reread).**
   - It says nothing of what a category's dot is. The dot label "site south rather than site east" explained it in the end.
   - North never appears on the chart, so a reader of the chart alone misses it.

6. **Confirmation, "over the same step of site as before (site south rather than site east, ...)" (reread).**
   - "Step" fits a percentile move, not a pair of levels.
   - On the Confirmation part, the best level and the furthest level are found again. If they came out different, the sentence would still say "same step" while comparing a different pair. Here they matched.

7. **"site east, the best site" in every level's sentence (a moment).** This is said flatly, while ties are reported separately ("could be the best ... too"). For a beginner, "the best" reads as settled. The guide's Going further section says picking the winner from the data "flatters the winner".

8. **The table row for site has blank minimal_estimate, sensitivity and E-value cells, with no note why (a moment).** For staff and items those cells are filled. The ticket says "no sensitivity or minimal-set estimate", but nothing a user sees says so.

9. **NodeEffect docstring, "`p_value` is the comparison's one overall test of whether the levels differ at all" (a moment).** Clear on its own. Together with node_effects_of's "Each Target's estimated effects are one family, adjusted by Benjamini-Hochberg", it is what raised stop 3.

10. **wording.py `level_against_best_text`, "with `is_best` False (no direction is better) as the level with the most rows" (reread).** It took me a second read to see that `reference` gets named one of two ways. The example is clear.

11. **The new refusal, "Add to the Unit table a yes/no column (true/false or 0/1) for the level that matters, and name it as the Target instead." (a moment).** It's clear. I paused only on "Unit table" (didn't look it up).

12. **The claim "delivery_days at site south would be 1.53 higher" carries no units in the steps-level run (a moment).** The Report run, which names units, shows "1.53 days". This is fine for users; the steps fixture just names no units.

## Sentences that claim more than their numbers show

- "... than at site east, the best site." This calls east the best outright, every time. Whether it is clearly best depends on the intervals and ties, which appear only in a later sentence and only when ties exist.
- "p < 0.001, < 0.001 after Benjamini-Hochberg over 7 tests", placed next to "Effect: 1.533 days". It reads as the significance of that one difference, but it is the overall test's.
- "Over the same step of site as before ... It is consistent with the earlier estimate". This claims the same comparison was repeated, but the pair is found again on Confirmation and nothing guarantees it is the same pair.
- Guide comparison-with-the-best.md, "one overall test answers 'do the levels differ at all?' (one-way ANOVA for a number Target, the chi-square test for a yes/no Target)". This isn't true on the effects path, where a yes/no Target is linear-probability adjusted and passed as numbers (see stop 3).

## The three costliest stops

1. Stop 1: the claim's level (north, 11.6 points) isn't the estimate's level (east, −26.65).
2. Stop 3: the overall test's p-value printed as the furthest level's own p, inside a Benjamini-Hochberg family, and for a yes/no Target not the test the guide names.
3. Stop 2: "its estimate is the level furthest from the best, its interval set for every level at once", which is wrong with no `better` and unexplained for a Green Belt reader.
