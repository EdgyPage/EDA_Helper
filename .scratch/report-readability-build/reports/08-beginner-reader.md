Beginner reader's report on ticket 08 (explore's Principal findings, Headlines, How we know and graphs). Worktree: the ticket's build worktree, diff against 7c63e9c.

What I read: the diff, covering 8 files in eda_helper/report_explore*.py. Every new or changed function in it is private (`_findings`, `_chosen_score`, `_test_finding`, `_lead_findings`, `_counts_figure` and the rest). No public docstring, `>>>` example, printout, refusal, guide entry or Copilot file changed, so the cheat sheet has no new lines. The user-visible change is the Report, so I read the Report that the small example walk writes. I wrote it by running one test, `test_report_explore.py -k test_the_summary_names_the_clean_dataset_and_links_each_target`, with `--basetemp` in the scratchpad. The Report is at <scratchpad>/rrb08run/popen-gw0/example-small0/study/run-explore-first-look-explore-1/ (overview.html and report-aoi8tm9h/*.html). I also read the Statistics guide entry docs/guide/leads.md and `CONTEXT.md`'s Lead, Principal finding, Headline and How we know (2 stops, both counted below). I did not read the earlier 08-beginner-reader.md, so this reading is independent of it.

## Stops

1. **STUCK.** overview.html, Principal finding 5. Source: report_explore_segments.py:36 `LEAD_NOT_CHECKED`.
   > "90th-percentile miss of gamma_regression (full) for order_value at site in {west, south, east, north} and items > 3.5 ... 279.1 dollars (95% interval 240.0 to 332.0). Not checked: a Lead is found by searching the Validation rows for large misses: a place to look, not a result the Confirmation part was opened to check."
   - I expected "Not checked" to mean that no Confirmation number exists.
   - But confirmation.html shows this Segment re-formed on Confirmation and scored there with gamma_regression (full): "The ranked Segments the tree and scan found on Validation ... the worst-looking Segment, re-formed on Confirmation by the same rule and scored there". Its gap is given as "Effect: 7.619 percentage points (95% interval 3.464 to 13.58 ...)".
   - packet/table/segments-confirmation-order_value.csv gives this Segment's p90 miss on Confirmation as 246.6 (225.0 to 307.7), against 204.4 overall.
   - segments_and_leads.html says outright: "Its gap scored on the Confirmation part, which no search saw, is the fairer size."
   - So the finding calls something "not checked" that the Report checks two pages later. The model-score findings handle the same situation with "Measured on the rows set aside for checking: ...".
   - I could not settle which statement is true.

2. **STUCK.** overview.html, heading "Principal findings" with the Lead as item 5.
   - Source: report_explore.py:147-160 `_findings` keeps `first_lead`. The Warning text comes from report_explore_segments.py:38.
   - The Leads part says: "Partial Lead for qualitative research, not a finding: at site in {west, south, east, north} ...".
   - docs/guide/leads.md:14-15 says: "The Report gives it as a pointer for qualitative research ..., never as a finding".
   - The overview's own Warning says: "A Lead is a place to look, not a checked finding".
   - So three places say a Lead is not a finding, yet it is listed under Principal findings. I looked up `CONTEXT.md` "Principal finding" (one stop): "A claim about the data ... with one number and its interval". That didn't resolve it.
   - The overview also drops the Leads page's word "Partial".

3. **REREAD.** overview.html, findings 1 and 2. Source: report_explore_grid.py:49 `TESTS_NOT_CHECKED`.
   > "Largest gap between two levels' means of order_value by priority (High less Low): 119.7 dollars ... Not checked: explore tests each Predictor on the eligible Training rows; the Confirmation part, set aside for checking, scores the chosen models instead."
   - The summary just above calls these "4 primary, on a declared hypothesis", and the page banner says "Confirmation ... cannot make them primary".
   - I read "Not checked" as a downgrade of the confirmatory tests, and they look weaker than the "exploratory" model scores that carry "Measured on the rows set aside". It took a reread to see that "checked" and "primary" are separate axes.

4. **MOMENT, with a selection concern.** The overview shows 2 declared findings while the summary says 4 primary, and nothing says where the other two went.
   - Source: report_explore.py:147 (`_stated` drops a test with a one-sided interval, per report_explore_grid.py:504 "None where it gives no number with an interval on both sides") and :158 `declared[:MOST_DECLARED]`.
   - The two dropped tests are "order_value by items", one-sided and held, and "late by distance_km_log", where "the estimate went the other way from the one declared".
   - So the declared hypothesis that failed never reaches the overview. The overview has no line such as "2 more declared tests: see Hypothesis testing".

5. **MOMENT.** overview.html finding 5: "where every model misses by more than it does on all the Validation rows: 279.1 dollars".
   - I expected the overall figure to compare against. The Leads page gives it ("against 211.3 dollars overall"); the finding doesn't.
   - The Segment's place in the finding is also odd: "site in {west, south, east, north}" reads as every site until you learn there are six.

6. **MOMENT.** Why this Lead? Its 279.1 is the smallest p90 of the three order_value Leads (328.1 and 367.3 are larger). The best-models table calls it "the worst of 21 ranked Segments", but I could not see by what measure.

7. **MOMENT.** overview.html finding 5 points to two different files.
   - The pointer: "See the ... row of packet/table/segments-order_value-gamma_regression-full.csv".
   - The "See evidence" link: packet/table/leads-order_value.csv.
   - Also, from the overview, the written path "packet/table/..." is really report-aoi8tm9h/packet/table/....

8. **MOMENT.** overview.html findings 1 and 2: "See the table "Test ledger"." The text is not a link, and I had to hunt for the table (it is in the Evidence library).

9. **REREAD.** overview.html finding 2: "Largest gap between two levels' shares of yes of late by priority (Low less High)".
   - "shares of yes of late" took a second pass.
   - "Largest gap" made me wonder whether picking the largest pair biases the number. Only the figure's data table says the interval is "Games-Howell ..., which allows for every pair".

10. **MOMENT.** hypothesis_testing.html, the h2 Headline. Source: report_explore.py:261 `headline = stated[0]`.
    > "Largest gap between two levels' means of order_value by priority (High less Low): 119.7 dollars (95% interval 80.0 to 159.4). See the table "Test ledger"."
    - The section holds 4 declared tests across 2 Targets, and the Headline states one, without saying why that one.
    - The same number is written three ways: "80.0 to 159.4" in the Headline, "95% CI 80 to 159.4" in the body, and "95% interval 80 to 159.4 dollars" in the Effect line.

11. **MOMENT.** confirmation.html and hypothesis_testing.html: the Headline replaces the section's heading.
    - Contents lists "order_value — The Confirmation part", but the heading the link lands on is a two-line sentence ending in a file path ("See the "gamma_regression (full)" row of packet/table/confirmation-scores-order_value.csv, in the Data packet.").
    - The label never appears in the body. The renderer is 13's, but these Headlines are this ticket's.

12. **MOMENT.** confirmation.html Headline. Source: report_explore_confirmation.py:85.
    > "Median error of gamma_regression (full) for order_value on the Confirmation part: 56.33 dollars"
    - The Headline doesn't say whether that is good. The baseline's 91.57 and robust_regression (pruned)'s better 54.83 sit in the table below.
    - The overview's banner says robust_regression (pruned) "comes first ... on the Confirmation part". The Headline is silent on it.

13. **MOMENT.** confirmation.html, priority's Headline. Source: report_explore_confirmation.py:60 `view = views[0]`.
    > "AUC of ordered_logit (full) for priority = Low on the Confirmation part: 0.5088 (95% interval 0.4843 to 0.5493)"
    - It covers "= Low" only, of three classes.
    - Its interval holds 0.5, chance, and the Headline never says so.
    - priority also has no Principal finding (the cap at 5 cut it). The overview doesn't say so.

14. **MOMENT.** eda.html, "What explore read". Source: report_explore_read.py:67.
    - The fold reads "How we know: EDA for order_value used 2,095 eligible Training rows."
    - The body above already says "Of these, 2,095 are eligible for EDA."
    - The fold repeats the body and gives no method, while `CONTEXT.md` "How we know" says it "holds its method, its caveats and its Source line". That definition is the second lookup counted under stop 2.

15. **MOMENT.** model_selection.html, How we know. Source: report_explore_leaderboards.py:123.
    > "For order_value, on the Validation part, gamma_regression (full) ranks first by median error, at 53.17; gamma_regression (pruned) is next, at 53.5."
    - The fold gives no units, although the finding says "53.17 dollars".
    - It gives no interval either, so I couldn't tell that the 0.33 gap is noise. See also the claims list below.

16. **MOMENT.** data_quality.html, graph:prepare-check-clean-orders-1, "Rows by Prepare's check".
    - The figure is a single bar, "kept 5,010", because "a bar with no rows isn't drawn". I stopped to ask what a one-bar chart tells me. Source: report_explore.py:210-213.
    - Its fold, "How we know: Every level, most rows first.", calls kept and left out "levels".

17. **REREAD.** data_stability.html, graph:unusual-rows-by-part-clean-orders-1. Source: report_explore_drift.py:139-143.
    - The title is "Rows by part." and does not mention unusual rows.
    - The bars are raw counts: Training 21, Validation 10, Confirmation 10.
    - The parts differ in size: about 2,034 Training rows scored and 2,046 later rows across two parts. So all three rates are about 1%, but the bars read as "Training has twice the unusual rows".
    - The sentence below says the same three numbers again.

18. **MOMENT.** feature_engineering.html, graph:predictor-overlap-*.
    > "The same graph as EDA's Associations part, shown again beside the Predictors' overlap."
    - "the Predictors' overlap" is not named. Is it the VIF table? Does pruning act on this heatmap or on VIF?

19. **REREAD.** diagnostics.html, graph:winner-predictions-order_value. Source: report_explore.py:349.
    > "Predicted against actual order_value, by model. Each dot maps predicted against actual on the Confirmation part."
    - The caption says "by model" but doesn't name the model.
    - "The data behind this graph" fold is empty.
    - A Confirmation-part graph sits under "Were the statistical assumptions reasonable? / Model checks", whose body is about the Proposals made before fitting. I had to work out why it is there.

## Sentences that claim more than their numbers show

- overview.html, Lead finding: "where every model misses by more than it does on all the Validation rows". It says "more" with no size; the overall figure, 211.3, is left out. It is also marked "Not checked" although Confirmation shows the gap shrinking: 246.6 against 204.4 overall, and the large-miss gap goes from 15.95 to 7.6 pp. Under the heading "Principal findings", the found-on-search number stands as a finding.
- model_selection.html: "gamma_regression (full) ranks first by median error, at 53.17; gamma_regression (pruned) is next, at 53.5." It ranks with no interval, though each interval is about ±4.4. The overview's own banner says the winner "ranks first ... in 45.0% of the Unit resamples on the Confirmation part".
- model_selection.html: "For priority = Low, on the Validation part, ordered_logit (full) ranks first by AUC, at 0.5221; naive_bayes (full) is next, at 0.5029", and the same for Medium and High. It ranks models that are all at about chance (0.5) with no word saying so.
- confirmation.html priority Headline: "AUC of ordered_logit (full) for priority = Low on the Confirmation part: 0.5088 (95% interval 0.4843 to 0.5493)". As the section's Headline, it reads as a result, but the interval holds chance.
- data_stability.html graph "Rows by part": it implies Training holds more unusual rows, but the counts are not shares of parts of different sizes.

## The three costliest stops

1. Stop 1: the Lead finding's "Not checked" contradicts the Confirmation page, which re-scores that Segment, and the Segments page, which calls that score "the fairer size". The overview states the Validation number, 279.1, and hides the checked one, 246.6.
2. Stop 2: a Lead is listed under "Principal findings" while the Leads part, docs/guide/leads.md:14-15 and the finding's own Warning all say a Lead is "not a finding".
3. Stop 4, with stop 3: only 2 of the 4 declared tests reach the overview. The one that went the wrong way silently drops out, and the two that remain carry a "Not checked" label that reads as weaker than the exploratory model scores.
