Beginner-reader report for ticket 16 (worktree .claude/worktrees/rrb16, diff against 403f563)

What I read: the diff's user-facing text (CONTEXT.md "Held up", Copilot 00/05/24 and the new 25, report_claims, report_overview, report_pages, report_experiment and steps_experiment wording). I also ran two Workflows on the example Study through their end-to-end tests and read the Reports they wrote:
- experiment: <scratchpad>/e2e/exp/experiment0/study/practice/run-experiment-channel-and-priority-1/ (overview.html, report-tdpj22al/*.html)
- explore: <scratchpad>/e2e/expl/explore0/study/practice/run-explore-order-value-1/ (overview.html, report-rnmch8pk/*.html)
- Statistics guide entries: docs/guide/comparison-with-the-best.md and docs/guide/factorial-designs.md.
- I did not run effects, so I never saw a real "Held up" or "Did not hold up" line. I also did not run describe, so I never saw eda's "Pearson r of ..." Headline.

## Stops

1. **Stuck.** Experiment, report-tdpj22al/effect_estimation.html, from eda_helper/report_experiment.py:544-546.
   - Quoted: "Each Factor's levels compared, by Hsu's multiple comparisons with the best, with the level whose observed mean leads."
   - The caption of the table directly under it (steps_experiment.py:631-633 plus notes) says: "...against the leading level's ... The Target has no `better` direction in its Objective, so each level is compared with the level with the most rows, web, and no level is called best."
   - I expected one reference level. The intro says the level that leads; the caption says the level with the most rows. Web is not the highest mean either: store is 265.7, web 240.3.
   - "Leads" in which direction? With no `better` there is none.
   - The table's title still says "Each level of channel against the best, for order_value" (steps_experiment.py:632), and its fold reads "The table: Each level of channel against the best".
   - The guide entry says "best level" throughout.
   - I could not tell what each row is compared against.

2. **Stuck.** The Headline h2 in experiment's effect_estimation.html, also in overview finding 1 and in the main-effects figure caption.
   - Quoted: "Order_value, priority High less Low minus priority Low: higher by 102.4 (95% interval 92.4 to 112.4)."
   - "High less Low minus Low" reads as a double subtraction. It comes from report_experiment.py:497: `what = f"{target}, {entry.note} {level} minus {entry.note} {levels[0]}"`, where `level` is already the term "High less Low".
   - This is not a line this diff changed, but the ticket makes it the whole Headline. Finding 2 on the overview has the same shape ("channel store less phone minus channel phone").

3. **Reread.** steps_experiment.py:568, the new effect claim, seen on both experiment Topic pages.
   - Quoted: "order_value at priority High less at priority Low is 102.4 (95% interval 92.4 to 112.4)."
   - On first read I took "less at priority Low" as "is less at Low". The guide's factorial-designs.md already has a clearer pattern: "Yield is 4.1 higher at 180 degrees than at 150 (95% interval ...)".

4. **Stuck.** copilot/25-a-report-s-views.md:18-19.
   - Quoted: "**Rows set aside for checking**: the Validation and Confirmation parts, which none of the run's choices saw."
   - The explore overview says the opposite of Validation: "Choosing the best of several models on the Validation part can make its score there optimistic". The Lead is "found by searching the Validation rows". The line "Measured on the rows set aside for checking: 49.86" gives the Confirmation number, beside the Validation 44.55.
   - So in the Report, "rows set aside" means the Confirmation part only. CONTEXT.md:393 never says which rows are meant.

5. **Stuck: looked it up and found nothing.** CONTEXT.md:393-395.
   - Quoted: "a finding held up where a test on those rows agreed with its claim, and did not hold up where the test didn't."
   - Which test? What does "agreed" mean: same sign, overlapping intervals, the claim inside the check's interval?
   - No Statistics guide entry covers "held up". The only rule I found is in code: report_effects.py:274, `verdict == CONSISTENT`.
   - Also a reread on "which none of the run's choices saw": "choices" of what?

6. **Reread.** The explore overview's Decide line, from report_overview.py:518, the "Estimate, <words>" label.
   - Quoted: "Estimate, measured: 44.55 (95% interval 43.52 to 45.62) · The rows set aside gave: 49.86 (95% interval 48.54 to 50.79)".
   - The label pins "measured" on 44.55, the Validation number. What was measured on the set-aside rows is 49.86.
   - "Estimate, not checked" and "Estimate, did not hold up" read better, but the same pattern applies to them.

7. **Moment.** Explore overview in Decide, from DECIDE_ORDER_CSS.
   - The "Measured ..." heading with findings 2 and 3 comes first, then "Not checked on the rows set aside." with 1 and 4. Decide therefore reads 2, 3, 1, 4.
   - Nothing on the page says the numbers are the run's order. Only Copilot 25 R2 explains it.

8. **Reread.** The overview's file-pointer findings, from report_overview.py `_link_words` (around line 509).
   - Quoted: "...See the "gradient_boosting (with interactions)" row of packet/table/leaderboard-order_value.csv, in the Data packet. Its section on the Model selection page"
   - Two pointers sit back to back. The one naming a file is not a link. The link has no full stop, and I had to work out what "Its" refers to.

9. **Moment.** Explore report-rnmch8pk/confirmation.html, the h2 followed by its how-sure line.
   - Quoted: "Median error of gradient_boosting (with interactions) for order_value on the Confirmation part: 49.86 (95% interval 48.54 to 50.79)." then "Measured on the rows set aside for checking: 49.86 (95% interval 48.54 to 50.79)."
   - The same number is given as both the claim and its check. Is it checking itself?

10. **Reread.** Explore report-rnmch8pk/hypothesis_testing.html.
    - The Headline says "(95% interval 85.77 to 107.18)". The body says "96.48 (95% CI 85.77 to 107.2)". The Decide line says "Effect: 96.48; omega squared 0.03031 (95% interval 85.77 to 107.2, n = 20,726; ...)".
    - That is two names and two roundings for one interval. In the Decide line the interval follows omega squared, so it reads as omega squared's interval.
    - This is the "95% CI" the ticket's Comments call blocked, but it is on the example Report.

11. **Moment.** report-*/library.html, the "Estimate (95% CI)" column header (report_library.py). Left, as the Comments say.

12. **Reread.** report_overview.py PACKET_LINE, on both overviews.
    - Quoted: "It holds every table whose caption names a file under "Data packet", as that file."
    - "Under" took a reread; it means after "Data packet:". Graph captions also list .svg files there ("Data packet: effects-pareto-order_value.svg · ..."), so "every table" leaves those out.

13. **Moment.** Experiment overview in Decide.
    - "Not checked" is said three times per finding: the heading "Not checked on the rows set aside.", the sentence "Not checked on the rows set aside: an experiment reads every eligible row...", and "Estimate, not checked: ...".

14. **Moment.** Graph captions in Brief are inconsistent from page to page.
    - Folded on explore's eda.html, model_evaluation.html and confirmation.html.
    - Shown in full on experiment's hypothesis_testing, effect_estimation, design_integrity and experimental_design pages, and on explore's hypothesis_testing and diagnostics pages.
    - Counts: `<figcaption[^>]*><details` = 0 against 1 or 2 figcaptions on those pages. So `report_pages.CAPTION` does not reach every figure.

15. **Reread.** copilot/25-a-report-s-views.md, R3.
    - Quoted: "A heading is no badge (R3 of file 05): quote any badge the paste gives too." I had to open 05 to find out what a badge is.

16. **Moment.** report_overview.py `_declared_tests_text` (read in code; the example has only one declared test).
    - Quoted: "Of this run's declared tests, two are not among these Principal findings."
    - Then where are they? The line points nowhere, not even to the Hypothesis tests Topic or the Test ledger.

17. **Moment.** The print notice "This view can leave parts out: ..." is in the CSS of every page of both Reports, since every page has a data-show part. The "only where" rule never hides it on the example.

## Sentences that claim more than their numbers show

- "Since priority was assigned at random, order_value at priority High less at priority Low is 102.4 (95% interval 92.4 to 112.4)." and "Since channel was assigned at random, ..." (wording.py:95 FACTOR_CLAUSE, on experiment's Topic pages).
  - They state random assignment as a fact beside "Random assignment is taken as stated in the Run file. The rows cannot establish it." and a sample ratio mismatch warning (p < 0.001).
  - The "changed" is gone, but the causal licence is still stated as certain.
- "Rows set aside for checking: the Validation and Confirmation parts, which none of the run's choices saw." (copilot/25:18-19). The run's model choice saw the Validation part.
- "with the level whose observed mean leads" and "the leading level could still perform worse than a tied one" (report_experiment.py:544-546). They claim a leading reference level on a run that compared with the most-rows level and called none best.
- "Each level of channel against the best, for order_value" (table title, steps_experiment.py:632). It sits in the same caption as "no level is called best".
- "a finding held up where a test on those rows agreed with its claim" (CONTEXT.md:394). "Held up" reads as confirmation, with no test, threshold or size named.

## The three costliest stops

1. Stop 1: the Hsu reference level. The "leading level" prose contradicts its own caption ("compared with the level with the most rows ... no level is called best") and the table title "against the best".
2. Stop 2: the garbled experiment Headline, "Order_value, priority High less Low minus priority Low: higher by 102.4" (report_experiment.py:497), now the whole h2 and the overview's first finding.
3. Stop 4 with stop 5: which rows are "set aside for checking" and what "held up" tests. Copilot 25 says Validation and Confirmation, against the Report's Confirmation-only use. CONTEXT's "a test on those rows agreed" names no test, and the guide has no entry for it.
