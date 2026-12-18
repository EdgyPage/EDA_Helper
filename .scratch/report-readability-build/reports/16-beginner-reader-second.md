Beginner-reader report for ticket 16. Worktree: .claude/worktrees/rrb16. Diff read: `git diff df8676f`, which includes uncommitted work.

**What I read**
- The diff's user-facing text:
  - CONTEXT.md "Held up"
  - Copilot 00, 05, 06, 12, 24 and the new 25
  - docstrings and wording in report_claims, report_overview, report_pages, report_experiment, steps_experiment and report.ReportPlan
- The Reports from three Workflows on the example Study, run through their end-to-end tests (`--basetemp` in the scratchpad):
  - experiment: <scratchpad>/r16b/exp/popen-gw0/experiment0/study/practice/run-experiment-channel-and-priority-1/
  - effects: <scratchpad>/r16b/eff/popen-gw0/effects0/study/practice/run-effects-staffing-1/
  - explore: <scratchpad>/r16b/expl/popen-gw0/explore0/study/practice/run-explore-order-value-1/
- Guide entry docs/guide/comparison-with-the-best.md.

**Fixed since the last reader report** (no stop now):
- The doubled "High less Low minus Low" Headline.
- The new effect claim, "order_value at priority High minus order_value at priority Low is 102.4 (95% interval 92.4 to 112.4)".
- The Decide line now names which number is the check's: "Estimate: 44.55 ... · The rows set aside gave: 49.86".
- "Rows set aside" is now Confirmation only, in both CONTEXT and Copilot 25.
- No "95% CI" is left on any page of the three Reports.
- The packet line now links `packet/`.

## Stops

1. **Stuck.** The overview's pointer link, from eda_helper/report_overview.py:133 (`return f"{finding.text} ", f"See its section on the {name} page."`), with :307 (`destination = index.href(OVERVIEW, evidence)`).
   - Every finding with a Data packet pointer, on all three overviews, ends with a link reading "See its section on the Hypothesis tests page." (or the Effect estimation, Model selection or Segments where models miss page).
   - The link actually opens the CSV: `href="report-9zp_k2ki/packet/table/experiment-effects-order_value.csv"`, `href="report-1a_hhqxv/packet/table/node-effects-late.csv"`, `href="report-b02vpliz/packet/table/leads-order_value.csv"`.
   - I expected a page section and got a CSV download. The ticket's "a pointer names what its link opens" is not true here, and neither is `_link_words`' own docstring ("the link doesn't open [the file]").
   - Even if the link did open the page, "its section" doesn't say which one: Effect estimation has "Target: late" and "Target: order_value", and Model selection has four sections.

2. **Stuck.** A table pointer whose link opens something else.
   - Explore overview, finding 1: "See the table "Test ledger"." links to `packet/test/grid-order_value-priority-welch_anova.json`.
   - On hypothesis_testing.html the same words link to `#declared`, the "Declared hypotheses" section. That comes from report_pages.py:146-149, `_pointer_href` ("for a table, the section `key` that shows it").
   - The Test ledger itself is on library.html. The words name a table, and the link opens either a JSON file or a different section.

3. **Stuck.** The effects overview, Decide, the finding the Report says "Did not hold up".
   - Quoted: "...order_value with staff_scheduled ... from 4 to 6 ...: higher by 55.17 (95% interval 52.19 to 58.15). Did not hold up on the rows set aside for checking: 48.22 (95% interval 43.30 to 53.14)."
   - The check is also clearly "higher", by 48. To me "did not hold up" means the effect failed to replicate.
   - Only CONTEXT.md:392-401 explains it: "agrees where the interval of the two estimates' difference holds zero". The Report says nothing like that, and Copilot 25:20 says only "the test ... went against it".
   - The reverse case also held me: "Held up" sits on a check of −1.885 against a claim of −0.9279, twice the size.

4. **Reread.** CONTEXT.md:398-399.
   - Quoted: "A Lead's Segment agrees where its miss there lies wholly above the part's overall miss".
   - "Miss" is not defined, and "lies wholly above" seems to mean its interval. On the example, every Lead is "Not checked", so I couldn't see the rule applied.
   - Also CONTEXT.md:399-400: "Measured means those rows gave a number for it that no such test decided". I needed two passes.
   - "Every how-sure line opens with these words" is not quite true: when both intervals hold zero, the line opens "The rows set aside for checking gave ...".

5. **Reread.** Effects overview: the sign flips between the sentence and the Decide line.
   - The sentence says "lower by 0.9279 percentage points (95% interval 0.2546 to 1.6013). Held up ...: −1.885 percentage points (95% interval −3.044 to −0.727)".
   - The Decide line says "Estimate, held up: −0.9279 percentage points (95% interval −1.6013 to −0.2546)".
   - One number appears unsigned with "lower by" and then signed, two lines apart.

6. **Reread.** Experiment effect_estimation.html, the Hsu tables.
   - The intro (report_experiment.py:542) and the caption now agree on one reference level ("the level with the most rows, web, and no level is called best"), which fixes the old stuck point.
   - But each table still has a `tied_for_best` column, False on every row (the reference web included), beside "no level is called best". The guide entry still says "A level whose interval reaches 0 is **tied for best**".
   - Also, the Headline above gives High less Low as 102.4, while the Hsu table gives High's difference from Low as 103.6. That is two numbers for one comparison on one page, and nothing says one is held fixed for channel. Not this diff's text, but its Headline sits over both.

7. **Reread.** copilot/25-a-report-s-views.md:50-52.
   - Quoted: "A group heading is not a claim's badge, its label such as Exploratory (R3 of file 05): quote any badge the paste gives too."
   - "Its label such as Exploratory" could refer to the heading or to the badge. It reads as the badge only after a second pass.

8. **Reread.** report_overview.py:79-82, the packet line on every overview.
   - Quoted: "It holds every table and graph whose caption names a file after "Data packet:", as that file."
   - "As that file" made me reread. The explore graph caption's "Data packet:" also lists `grid-order_value-priority-welch_anova.json`, a test, so "every table and graph" undersells what the folder holds.

9. **Moment.** Decide's numbering, left for ticket 12.
   - Effects in Decide reads 2 then 1. Explore reads 2, 3 under "Measured", then 1, 4 under "Not checked".
   - Nothing on the page says the numbers are the run's order.

10. **Moment.** Graph captions in Brief.
    - report_pages.py:11-12 now says "each table and each graph's caption folded in Brief". That holds on explore's eda, model_evaluation, model_selection, confirmation and segments pages.
    - It does not hold on experiment's effect_estimation, hypothesis_testing, design_integrity and experimental_design pages, or on explore's hypothesis_testing and diagnostics pages: 0 folded of 1 or 2 figcaptions.
    - So the docstring promises more than the pages do. Left for 12, but the docstring is new.

11. **Moment.** Explore hypothesis_testing.html, Decide line.
    - Quoted: "Effect: 96.48; omega squared 0.03031 (95% interval 85.77 to 107.2, ...)".
    - The interval follows omega squared, so it reads as omega squared's interval. It is 107.2 here and 107.18 in the Headline. Not this diff's.

12. **Moment.** "Order_value, priority High less Low: higher by 102.4" (experiment Headline and overview finding 1).
    - The column name is capitalised as a sentence start, so it no longer matches `order_value` elsewhere on the page.

13. **Moment.** The print notice "This view can leave parts out" is in every page's CSS on all three Reports, library included. The "only where" rule never drops it on the example, which is expected given the trail and method spans.

## Sentences that claim more than their numbers show

- "Did not hold up on the rows set aside for checking: 48.22 (95% interval 43.30 to 53.14)." (effects overview and effect_estimation.html, under "higher by 55.17").
  - It reads as a refutation. The check shows the same direction and a large effect; only the two estimates' difference excludes zero.
- "Held up on the rows set aside for checking: −1.885 percentage points (95% interval −3.044 to −0.727)." under "lower by 0.9279".
  - "Held up" reads as the size confirmed. The check is twice the claim, and only the difference interval holding zero is tested.
- "Since priority was assigned at random, order_value at priority High minus order_value at priority Low is 102.4 (95% interval 92.4 to 112.4)." (experiment overview and Topic pages).
  - It states random assignment as fact beside "Random assignment is taken as stated in the Run file. The rows cannot establish it." and a sample ratio mismatch warning (p < 0.001). The maintainer kept FACTOR_CLAUSE; I still read it as a causal licence stated as certain.
- "...by Hsu's multiple comparisons with the best..." with the `tied_for_best` column header, in a caption that says "no level is called best" (steps_experiment.py:622-626).
- CONTEXT.md:394-396, "A finding held up where its Workflow's test on those rows agreed with its claim".
  - "Agreed" means only that the difference interval holds zero, not that the size or the claim's interval was reproduced.

## The three costliest stops

1. Stop 1: "See its section on the <Topic> page." opens a Data packet CSV on every overview of all three Reports (report_overview.py:133 with :307). The link's words name a place it does not open, against this ticket's own rule.
2. Stop 3: "Did not hold up" on a check that shows the same direction (55.17 against 48.22). The Report gives no hint that it means only "the two estimates differ". The definition lives only in CONTEXT.md:392-401.
3. Stop 2: "See the table "Test ledger"" opens a test's JSON from the overview and the "Declared hypotheses" section from the Topic page (report_pages.py:146-149). Neither is the Test ledger.
