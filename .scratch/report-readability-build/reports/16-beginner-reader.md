Beginner-reader report for ticket 16, third round. Worktree: .claude/worktrees/rrb16. Diff read: `git diff df8676f`, which includes uncommitted work.

**What I read**
- The diff's user-facing text:
  - CONTEXT.md "Held up"
  - Copilot 00, 05, 06, 12, 24 and 25
  - docs/copilot-eval.md
  - the docstrings and wording in report_claims, report_overview, report_pages, report_experiment, steps_experiment, report.ReportPlan and report_history
- The Reports from three Workflows on the example Study, run through their end-to-end tests with `--full` and `--basetemp` in the scratchpad:
  - experiment: <scratchpad>/r16c/exp/popen-gw0/experiment0/study/practice/run-experiment-channel-and-priority-1/
  - effects: <scratchpad>/r16c/eff/popen-gw0/effects0/study/practice/run-effects-staffing-1/
  - explore: <scratchpad>/r16c/expl/popen-gw0/explore0/study/practice/run-explore-order-value-1/
- The guide entry docs/guide/comparison-with-the-best.md, and eda_helper/best_level.py, to check the Hsu text.

**Fixed since the last report** (no stop now):
- On the experiment and effects overviews, and explore's findings 2 and 3, a pointer whose file is the one the link opens is the link itself.
- "Order_value, priority High less Low" now appears once.
- The Decide line names the check's number ("The rows set aside gave").
- Copilot 25's R3 says what a badge is.
- Copilot 06 says "95% interval".
- The packet line links `packet/`.

## Stops

1. **Stuck.** report_overview.py:134, `return f"{finding.text} ", f"See its section on the {name} page."`. Seen on the explore overview, finding 4 (the Lead).
   - The finding ends with two "See" sentences. First, an unlinked "See the "site = harbour and order_date in 2024-08" row of packet/table/segments-order_value-gradient_boosting-with-interactions.csv, in the Data packet." Then a link reading "See its section on the Segments where models miss page."
   - That link opens `report-1mji8i5i/packet/table/leads-order_value.csv`: a third place, a CSV, not a page section.
   - The fallback still assumes that a link not opening the pointer's file opens a page. Here it opens a different file.
   - Its Decide line then says "Where to look: the ... row of packet/table/segments-...csv", which is neither the link's words nor its target.
   - Three places for one finding.

2. **Stuck** (persists; the maintainer left it to 12). The table pointer "See the table "Test ledger"." on explore.
   - On the overview (finding 1) it links to `packet/test/grid-order_value-priority-welch_anova.json`. On hypothesis_testing.html it links to `#declared`, the "Declared hypotheses" section.
   - Decide's line says "Where to look: Test ledger".
   - The Test ledger is on library.html, and nothing links there. `_link_words` checks only file pointers, so this ticket's "a pointer names what its link opens" doesn't hold here.

3. **Reread, nearly stuck.** report_experiment.py:542-546 and steps_experiment.py:622-626.
   - Quoted: "Each Factor's levels compared, by Hsu's multiple comparisons with the best, with one reference level ... the level whose observed mean leads where the Objective says which way is better, else the level with the most rows."
   - The caption reads "against that of the reference level, web, by Hsu's multiple comparisons with the best".
   - On the example there is no `better` direction, so the reference is the level with the most rows. best_level._mcb_intervals says that case is "the two-sided Dunnett interval against the reference", not Hsu's.
   - The guide entry the Method link opens says the Toolbox "compares each level with the best one rather than with an arbitrary first level". The page names a method it didn't run.
   - "Leads" also made me pause: does it mean the highest, or the best?
   - The table still has a `tied_for_best` column, False on every row, beside "no level is called best".
   - The priority table's High at 103.6 sits under a Headline of 102.4 for the same High less Low, and nothing says why (persists).

4. **Reread.** copilot/12-an-experiment-run.md:124-130.
   - The worked pattern's Report reads "Since oven was assigned at random, moving oven from A to B changed cycle_time by -1.2 minutes (95% interval -1.6 to -0.8)", and its Reply repeats "changed".
   - The Toolbox no longer writes this sentence. The example Report says "order_value at priority High minus order_value at priority Low is 102.4 (95% interval 92.4 to 112.4)".
   - Only the interval's name was changed here. Copilot now teaches a Report sentence, with a causal "changed", that the Toolbox stopped writing.

5. **Reread.** report_overview.py:82 (`PACKET_LINE`, "The Data packet is the folder named packet, beside this page.") and copilot/25:23 ("the folder `packet` beside the overview").
   - The link goes to `report-1mji8i5i/packet/`, a folder one level down inside the report-… folder, not beside overview.html.
   - Someone looking in the run folder for `packet` won't find it there.

6. **Stuck** (persists; left to 12). Effects overview, Decide.
   - Quoted: "higher by 55.17 (95% interval 52.19 to 58.15). Did not hold up on the rows set aside for checking: 48.22 (95% interval 43.30 to 53.14)".
   - The check is clearly the same direction. The page never says "did not hold up" means "the two estimates differ". Only CONTEXT.md:396-397 says so ("the interval of the two estimates' difference").

7. **Reread.** CONTEXT.md:392-403, "Held up".
   - The entry is named "Held up" but defines all four how-sure words. "How sure a Principal finding is" reads as the definition of a different word.
   - "A Lead's Segment agrees where the interval of the best model's 90th-percentile error on its rows there lies wholly above that error on the whole part" needed two passes: which best model, and "there" refers to what?
   - Counted as a lookup stop as well.

8. **Moment.** copilot/25:30-32.
   - Quoted: "under each finding, a line gives its estimate with its how-sure word, the number the rows set aside gave, and "Where to look"".
   - On the example, the "Measured" and "Not checked" lines read "Estimate: 44.55 ..." with no how-sure word (`_decide_line`, `VERDICT_KINDS`). The "Not checked" lines also have no set-aside number.
   - Copilot describes a line that only "held up" and "did not hold up" findings get.

9. **Moment.** Experiment overview and Decide heading.
   - Quoted: "Not checked on the rows set aside: an experiment reads every eligible row and sets none aside".
   - Also the Decide heading "Not checked on the rows set aside." The words presuppose rows set aside that the next clause says don't exist. Copilot 25:19 agrees: "An experiment sets no rows aside".

10. **Moment** (persists; left to 12). In Decide, explore's numbers read 2, 3 under "Measured", then 1, 4 under "Not checked". Effects reads 2, then 1.
    - Copilot 25:16 says "numbered in the run's order". The Report never says so.

11. **Moment** (persists). report_pages.py:11-12: "each table and each caption `page.figure` writes folded in Brief".
    - On the example, these graph captions are not folded: experiment's effect_estimation, hypothesis_testing, design_integrity and experimental_design pages (1 caption each, 0 folded), and explore's hypothesis_testing (1 of 1) and diagnostics (2 of 2).

12. **Moment.** report_history.py:232, the refusal `raise ValueError("Missing Data packet folder")`.
    - It doesn't say which folder, why it matters, or what to do.

13. **Moment** (persists). Every page of both Reports I checked (13 explore, 7 experiment, library included) still carries the print notice "This view can leave parts out".
    - `needs_print_notice` ("only where a view left something out") never drops it on the example, so I couldn't see what the rule changes.

14. **Moment** (persists). Explore's hypothesis_testing.html.
    - The Headline reads "96.48 (95% interval 85.77 to 107.18)". The claim below it reads "96.48 ... (95% interval 85.77 to 107.2)".
    - The Decide line "Effect: 96.48; omega squared 0.03031 (95% interval 85.77 to 107.2, ...)" puts the interval after omega squared.

## Sentences that claim more than their numbers show

- Effects overview and effect_estimation.html: "Did not hold up on the rows set aside for checking: 48.22 (95% interval 43.30 to 53.14)." under "higher by 55.17".
  - It reads as a refutation of an effect the check also finds, large and in the same direction.
- Effects overview and effect_estimation.html: "Held up on the rows set aside for checking: −1.885 percentage points (95% interval −3.044 to −0.727)." under "lower by 0.9279".
  - It reads as the size confirmed, though the check is twice the claim.
- Experiment overview and Topic pages: "Since priority was assigned at random, order_value at priority High minus order_value at priority Low is 102.4 (95% interval 92.4 to 112.4)."
  - It states random assignment as fact beside "The rows cannot establish it" and a sample ratio mismatch warning (p < 0.001). The maintainer kept FACTOR_CLAUSE; I still read it as a causal licence stated as certain.
- copilot/12:125-130: "Since oven was assigned at random, moving oven from A to B changed cycle_time by -1.2 minutes", and the Reply's "moving from A to B changed cycle_time".
  - This is the causal "changed" the ticket removed from the Report.
- Experiment effect_estimation.html: "by Hsu's multiple comparisons with the best" for a comparison against the level with the most rows, which best_level.py runs as two-sided Dunnett.
  - The page names a method the run didn't use.
- CONTEXT.md:394-395: "A finding held up where its Workflow's test on those rows agreed with its claim".
  - "Agreed" means only that the interval of the two estimates' difference holds zero.
- Explore overview, finding 4: "where every model misses by more than it does on all the Validation rows: 984.3 (95% interval 766.8 to 1,829.9)".
  - "Every model" is claimed, but the number is one model's. This text is not from this diff.

## The three costliest stops

1. Stop 1: the Lead's finding on the explore overview gives three places. An unlinked file sentence, a link reading "See its section on the Segments where models miss page." that opens `packet/table/leads-order_value.csv`, and a Decide "Where to look" naming the first file (report_overview.py:134).
2. Stop 3: experiment's comparison against a reference is called "Hsu's multiple comparisons with the best". On the example it is a two-sided Dunnett against the level with the most rows, beside a `tied_for_best` column and a guide entry about "the best one" (report_experiment.py:542-546, steps_experiment.py:622-626).
3. Stop 2: "See the table "Test ledger"" opens a test's JSON from the overview and the "Declared hypotheses" section from the Topic page. Neither is the Test ledger.
