Beginner-reader report, ticket 08 (explore: findings, Headlines and graphs), in the ticket's build worktree, diff against d6094aa.

**Scope.** The diff changes no public name, docstring, printout, refusal, notebook text, Statistics guide entry or Copilot file. Every function it touches is private (`_`). So the only things a user sees are the Report's sentences and graphs. To read them I ran `test_the_overview_leads_with_principal_findings_passing_the_shared_check` with `--basetemp` in the scratchpad. That builds the small example. Its Report is at `<scratchpad>/rr08/popen-gw0/example-small0/study/run-explore-first-look-explore-1/overview.html`, with its Topic pages in `report-ex_40gmc/` beside it. I did not run the full example, so I have not seen the harbour Lead. Each stop below quotes the page sentence, then gives the source line that writes it.

## Stops

1. **overview.html, Lead finding.** Source: `report_explore_segments.py:38` (LEAD_WARNING), shown under the "Principal findings" heading.
   - Quote: "Warning — A Lead is a place to look, not a finding: the worst of many Segments looks worse partly by chance."
   - Expected: everything listed under "Principal findings" to be a finding (CONTEXT.md:385).
   - Confused: the entry's own warning says it is "not a finding". I couldn't tell whether to count it as one of the 3 to 5 findings. **Stuck.**

2. **overview.html, Lead finding.** Source: `report_explore_segments.py:284`.
   - Quote: "90th-percentile miss of gamma_regression (full) for order_value at site in {west, south, east, north} and items > 3.5, where every model misses by more than overall: 279.1 dollars (95% interval 240.0 to 332.0)."
   - "misses by more than overall" means more than what? No overall number is given.
   - The list of four sites reads like "all sites". I had to guess that it means "every site but harbour".
   - **Reread, then a guess.**

3. **overview.html and the Lead's "Not checked" reason.** Source: `report_explore_segments.py:36` (LEAD_NOT_CHECKED) and `report_explore_grid.py:49` (TESTS_NOT_CHECKED).
   - Quote: "Not checked: a Lead is found by searching the Validation rows for large misses: a place to look, not a result the rows set aside were opened to check."
   - Validation rows are also set aside from Training, so "the rows set aside" could mean either part.
   - The phrase "rows set aside for checking" is not in CONTEXT.md, and the same findings say "Confirmation part" elsewhere. I worked out that it means the Confirmation part from the Confirmation Topic's question.
   - **Lookup (CONTEXT.md, Split), then a reread.**

4. **overview.html, declared-test findings.** Source: `report_explore_grid.py:49` and `:516`.
   - Quote: "Largest gap between two levels' means (High less Low) of order_value by priority: 119.7 dollars (95% interval 80.0 to 159.4). Not checked: explore tests each Predictor on the eligible Training rows; the rows set aside for checking score the chosen models instead."
   - Nothing says this was a declared, primary hypothesis, or that it passed after Holm's adjustment (p < 0.001 on the page).
   - So the pre-declared test reads as less sure ("Not checked") than the exploratory model score just below it ("Measured…").
   - The word order also slowed me: "(High less Low)" comes before I learn the levels are priority's.
   - **Reread.**

5. **overview.html, pointer.** Source: `report_explore_grid.py:52` (`TEST_LEDGER = Pointer(table="Test ledger")`).
   - Quote: 'See the table "Test ledger".'
   - The Test ledger is 729 rows over three library sections ("Test ledger, rows 1 to 256", and so on). The pointer gives no row id and no link.
   - Next to it, "See evidence" opens a JSON file (`packet/test/grid-order_value-priority-welch_anova.json`).
   - **Stuck:** I couldn't find the row without searching for the test id by hand.

6. **overview.html, Lead pointer versus link.**
   - Quote: 'See the "site in {west, …} and items > 3.5" row of packet/table/segments-order_value-gamma_regression-full.csv'
   - But "See evidence" opens `packet/table/leads-order_value.csv`, a different file.
   - **A moment.**

7. **overview.html, which findings appear.** Source: `report_explore.py:63` (`FEWEST_FINDINGS, MOST_FINDINGS, MOST_DECLARED = 3, 5, 2`) and `:155` (`room_for_scores`).
   - Three Targets were run, but priority's chosen-model score is missing.
   - Only 2 of the 4 declared hypotheses appear. Missing are order_value by items, which is one-sided, and late by distance_km_log, which "went the other way from the one declared".
   - Nothing on the page says why: the cap and the two-sided rule live only in code.
   - **Stuck guessing** why these five.

8. **hypothesis_testing.html, Headline.** Source: `report_explore.py:255` (`headline = stated[0]`).
   - Quote: "Largest gap between two levels' means (High less Low) of order_value by priority: 119.7 dollars (95% interval 80.0 to 159.4)."
   - A Headline "states what the section found" (CONTEXT.md:412). This one states only the first of four declared tests and covers one of the two Targets.
   - The body below writes the same number as "(95% CI 80 to 159.4)": "95% CI" against "95% interval", and "80" against "80.0".
   - **Reread.**

9. **model_selection.html, new How we know fold.** Source: `report_explore_leaderboards.py:122`.
   - Quote: "For order_value, on the Validation part, gamma_regression (full) ranks first by median error, at 53.17; gamma_regression (pruned) is next, at 53.5."
   - There is no unit; the finding says "53.17 dollars". There is no interval either.
   - The fold sits at the very end of a section about 700 lines long.
   - "How we know" is defined as method, provenance and caveats, but this fold holds a result.
   - **Reread, then a lookup of How we know.**

10. **eda.html, "What explore read" How we know.** Source: `report_explore_read.py:67`.
    - Quote: "EDA for order_value used 2,095 eligible Training rows."
    - It repeats the body's "Of these, 2,095 are eligible for EDA." I opened the fold expecting a method and found the same count again.
    - **A moment.**

11. **confirmation.html, Headlines.** Source: `report_explore_confirmation.py:61` and `:83`.
    - "AUC of ordered_logit (full) for priority = Low on the Confirmation part: 0.5088 (95% interval 0.4843 to 0.5493)."
      - Why only "= Low"? I worked out that it is the first view.
      - The interval holds 0.5. I know AUC only by name, and nothing tells me 0.5 means no better than chance.
    - "Median error of gamma_regression (full) … on the Confirmation part: 56.33 dollars". The overview banner says robust_regression (pruned) came first on Confirmation (54.83 in the table). The Headline is silent on that.
    - **Reread.**

12. **diagnostics.html, newly shown graph.** Source: `report_explore_leaderboards.py:162–171`; caption text from `charts_winner.py:300/303`.
    - Caption: "graph:winner-predictions-order_value Predicted against actual order_value, by model."
    - It says "by model" but never names which model; I guessed the winner.
    - It sits under "Model checks", which is about the Box–Cox and robust-regression proposals on Training rows, while the graph shows the Confirmation part.
    - Its "The data behind this graph" fold is **empty**.
    - Its How we know ends "The diagonal marks agreement.." with a double period.
    - **Stuck** on the empty fold.

13. **data_quality.html, new graph.** Source: `report_explore.py:206`; caption from `report_explore_shared.py:148`.
    - Caption: "Rows by Prepare's check. Each bar counts the rows at one level of Prepare's check; bars start at zero. No row was left out."
    - A check has no "levels". Only one bar is drawn ("kept 5,010"); the "left out" bar at 0 isn't shown.
    - "No row was left out" (of the graph) reads as Prepare's result, right beside "left out 0 rows".
    - Provenance says "drawn by the clean_dataset_export step".
    - **Reread.** The graph adds nothing the sentence above it doesn't already say.

14. **data_stability.html, new graph.** Source: `report_explore_drift.py:140/153`.
    - Caption: "Rows by part. Each bar counts the rows at one level of part".
    - The title doesn't say "unusual". "Training 21" first read as the Training part having 21 rows.
    - The graph comes before the paragraph that explains which rows were marked unusual, and it repeats "Rows marked unusual: 21 in Training, 10 in Validation, 10 in Confirmation."
    - **Reread.**

15. **feature_engineering.html, new graph.** Source: `report_explore.py:300` (`graph:predictor-overlap`).
    - The same heatmap as EDA's Associations is drawn again, with an identical caption ("Association by column pair…"). It sits at the bottom, after the interaction lines, and no sentence ties it to pruning.
    - The reason ("as the overlap pruning acts on") appears only in the docstring.
    - I compared the two graphs to see whether they differ. **Reread.**

## Sentences that claim more than their numbers show

- overview.html, Lead finding (`report_explore_segments.py:284`): "…where every model misses by more than overall: 279.1 dollars…". It claims every model does worse there, with no overall figure and no size or interval for the gap.
- overview.html: the Lead is listed under the heading "Principal findings", which gives it finding status that its own warning withdraws: "A Lead is a place to look, not a finding".
- model_selection.html How we know (`report_explore_leaderboards.py:122`):
  - "gamma_regression (full) ranks first by median error, at 53.17; gamma_regression (pruned) is next, at 53.5." The 0.33 gap sits inside intervals about 9 wide (48.68 to 57.43).
  - "For late, on the Validation part, logit (full) ranks first by AUC, at 0.6567; naive_bayes (full) is next, at 0.651." The interval is 0.6018 to 0.6928.
  - "For priority = Low, on the Validation part, ordered_logit (full) ranks first by AUC, at 0.5221; naive_bayes (full) is next, at 0.5029." This one is near chance.
  - In all three, "ranks first" is stated with no size or uncertainty.
- hypothesis_testing.html Headline (`report_explore.py:255`): it presents one test's result as what the "Declared hypotheses" section found. The section holds four tests, one of which went the other way from its declaration.

## The three costliest stops

1. **Stop 1 / claim 2:** the Lead is listed under "Principal findings" while its warning says it is "not a finding". I couldn't tell what the overview was telling me to believe.
2. **Stop 5:** 'See the table "Test ledger".' gives no row, no link, and points into a table of 729 rows; the evidence link opens raw JSON.
3. **Stop 7:** why these five findings? Priority is dropped, and two of the four declared tests are dropped. The rules for that (a cap of 5, at most 2 declared tests, two-sided intervals only) are written nowhere a reader can see.
