BEGINNER READER, second pass: ticket 09 (effects and experiment: findings, Headlines and graphs)

Scope. I read the diff from `git diff 1cfaa41` in the worktree <user folder>/EDA_Helper/.claude/worktrees/rrb09. No public docstring, guide entry or Copilot file changed, so I read Report text only: findings, Headlines, captions, Source lines and the "draws no graph" notes. To get the Reports I ran the ticket's tests in that worktree with `--basetemp` set to my scratchpad, and all 15 selected tests passed. I touched no repo file. I compared what I saw with the first reader report (.scratch/report-readability-build/reports/09-beginner-reader.md).

Fixed since the first pass: the old stops 8, 9, 12 and 13 now read cleanly. The Causal graph Source line now says "draws no rows" instead of "drawn from 0 rows". The sentence form of stop 1 is fixed ("staff (Node "staffing")"). Stop 11 is better, but it still costs a reread (stop 9 below).

== STOPS ==

1. Effects overview, Topic index: "By measure — items at orders — finding 2 / items at orders — finding 4 / staff at staffing — finding 1 / staff at staffing — finding 3 / staff at staffing — finding 5". Source: eda_helper/report_effects.py:292, `measure=f"{row['exposure']} at {row['node']}"`.
   - Expected: the finding's own wording, "staff (Node "staffing")". The wording phase fixed the sentence but not the measure label.
   - Confused: "staff at staffing" appears three times, once per Target, and the Target isn't named. I read "staffing" as a level again.
   - Cost: a reread.

2. Effects overview, finding 5: "the change in reached the end with staff … −0.5219 percentage points (95% interval −1.5871 to 0.5433). Held up on the rows set aside for checking: −0.4703 percentage points (95% interval −2.3876 to 1.4469)." Source: report_effects.py:279-280, which picks `report_claims.held` on CONSISTENT.
   - Both intervals hold 0, and there is no "no direction is clear" (the experiment findings do say this).
   - I couldn't tell what "held up": an effect, or only agreement between the two parts. The Confirmation page answers it: "Consistent says the two don't differ measurably, not that the Confirmation part shows the estimate on its own". The overview doesn't say so.
   - Cost: stuck.

3. Effect estimation page, each Target's h2 Headline: "If the drawn graph is right and complete (causal-graph-1), the change in delivery_days … on the Training and Validation parts: −1.486 days (…). See the "causal-graph-1, staffing, staff" row of packet/table/confirmation-delivery_days.csv". Source: report_effects.py:281, which swaps the pointer to the Confirmation row.
   - That row's `estimate` column holds −1.522, not −1.486. The −1.486 is in the `earlier_estimate` column.
   - The ticket says a pointer "names that result, never the Training estimate". Here the pointer sits beside the Training figure.
   - Cost: a reread, then a lookup in the CSV.

4. Effect estimation page, Contents versus headings.
   - The Contents lists "Target: delivery_days / Target: late / Target: reached the end".
   - Each link lands on a 60-word h2 that starts "If the drawn graph is right and complete (causal-graph-1)…" and ends in a file path.
   - Graph evaluation and What-if keep "Target: delivery_days" as their headings, so the same section looks different from page to page.
   - Cost: a reread.

5. Factorial overview: "Only 2 of this run's results came with both a number and its interval, so it has 2 Principal findings, not the usual 3 to 5." Source: report_claims.py:45; the count comes from report_experiment.py `_effect_findings`.
   - The CSV the findings point to holds a third row with both: "temperature x pressure, −0.2711, −0.6300, 0.08778".
   - "Results" means Factor-effect Claims only. I had to guess that.
   - Cost: a reread, then a guess.

6. Aliased overview, Principal findings.
   - The findings are temperature, pressure, and two null exploratory effects (speed and catalyst, "no direction is clear").
   - The declared hypothesis "Temperature and pressure interact" is left out. Its size is 1.93 (1.754 to 2.107), p < 0.001, from the effects table on the Effect estimation page.
   - Each finding then repeats the same 3 alias limitations, 12 lines in all (report_experiment.py:479). These lines are about two-factor interactions, not the main effect they sit under.
   - Cost: stuck.

7. The main effects plot as an experiment's Headline graph. The caption says "Each dot is the mean of cycle_time at one level … The section's Headline: cycle_time, temperature high minus temperature low: −4.13 (95% interval −4.49 to −3.77)". The "data behind" note says "not the effect's interval in the Pareto of standardized effects" (charts_experiment.py:114).
   - The Report draws no Pareto anywhere: the fix phase removed it. So the note points at a graph I can't find.
   - The Headline's interval isn't drawn either. The dots carry the means' own t intervals.
   - In the troubled run the dots are 0.1763 and 0.3154, a 0-to-1 share, while the Headline says 13.91 percentage points. I had to subtract to match them.
   - Cost: stuck. I searched every page for the Pareto.

8. The same Headline written two ways on one page:
   - h2: "Cycle_time, temperature high minus temperature low: lower by 4.13 (95% interval 3.77 to 4.49)".
   - Caption: "cycle_time, … : −4.13 (95% interval −4.49 to −3.77)".
   - The effects CSV row: −4.130 (−4.489 to −3.772).
   - "lower by" plus a positive interval has to be turned back into a sign. The capital "C" and the lowercase "c" made me wonder whether these were two columns. No unit is given.
   - Cost: a reread.

9. Robustness page: "This section draws no graph: each estimate has an E-value or robustness value, and a second for its interval to reach no change, with no interval of their own, and the two kinds are on different scales, so the table above is how they compare." (report_effects.py:162)
   - One 50-word sentence holding four ideas.
   - "With no interval of their own" right after "its interval" made me reread which "their" was meant.
   - Cost: a reread.

10. Troubled overview: "Late, variant control minus variant new: higher by 13.91 percentage points".
    - The declared hypothesis is "The new page makes fewer orders late". I had to flip the sign to see that it's supported.
    - The `subtracted = new` column explains the order, but only in the CSV.
    - Cost: a reread.

11. Aliased Principal findings 1 and 2 against the declared hypotheses.
    - "temperature 180.0 minus temperature 150.0: higher by 4.017" sits beside the hypothesis "Running hot shortens the cycle".
    - "pressure 2.0 minus pressure 1.0: lower by 2.891" sits beside "Running at high pressure lengthens the cycle".
    - Both go against their hypothesis, and nothing on the overview or the Hypothesis testing page says so.
    - Cost: a reread. I compared each finding with its hypothesis by hand.

12. Confirmation page, graph:confirmation-effects-* caption and Source line: "n = 4,584 … drawn from 4,584 rows; 240 left out … drawn by the confirmation step".
    - The graph also draws the Confirmation estimates, at n = 1,118. That count isn't given.
    - Cost: a reread.

13. Experiment design graphs:
    - The Data packet line lists one file twice: "Data packet: experiment-cells.svg · experiment-cells.csv · experiment-cells.csv", and the same for sample-ratio. Source: report_experiment.py:367, `sources=[table]`.
    - graph:sample-ratio draws the same bars as graph:experiment-cells and doesn't draw the planned share: "Each group's planned share is in the table above". In the troubled run (688 against 312, planned 0.5 each) the graph can't show the mismatch that its section is about.
    - Cost: a moment each.

14. Troubled experiment-cells caption: "Each bar counts the rows at one level of variant … Each level here is one combination of the Factors' levels." (report_experiment.py:113)
    - There is one Factor, so "combination" made me look for a second one.
    - Cost: a moment.

15. Effects overview, the late/items finding: "10 percentage points (95% interval 9 to 11)".
    - The same estimate on the topic page reads "10.0 (9.1 to 10.9)". Every other finding has 4 significant figures, and the interval as shown is wider than the real one.
    - The cause is in report_claims.estimate_text, which is outside this ticket's files.
    - Cost: a reread.

16. Causal structure Source line: "columns: day, staff, …; draws no rows; drawn by the graphs_and_units step; test total-effect model (OLS); Test ledger row …".
    - "Draws no rows" is clear on its own. A test and a ledger row on a diagram that draws no rows made me stop for a moment.
    - Cost: a moment.

== SENTENCES THAT CLAIM MORE THAN THEIR NUMBERS ==

- Effects overview: "Held up on the rows set aside for checking: −0.4703 percentage points (95% interval −2.3876 to 1.4469)."
  - Both intervals hold 0. "Held up" reads as a confirmed effect, but the check behind it is only that the two parts don't differ measurably.
- Effects overview, all five findings: "Held up on the rows set aside for checking". The page it rests on calls this only "consistent".
- Factorial overview: "Only 2 of this run's results came with both a number and its interval". The table it points to shows a third.
- Aliased overview: "Cycle_time, temperature 180.0 minus temperature 150.0: higher by 4.017 (95% interval 3.840 to 4.193)."
  - It is stated as one effect, but temperature x pressure is 1.93 (p < 0.001) in the same table, so temperature's effect depends on pressure.
  - The finding names a non-touching alias but not this interaction.
- Aliased Hypothesis testing and Interactions: "cycle_time, temperature x pressure (declared). Adjusted p < 0.001 (Holm's adjustment, n = 480)."
  - A significant result with no size. The page then says "each declared result is listed above".
  - The term is also aliased with speed x catalyst, which isn't said on that line.
- Troubled Effect estimation and Hypothesis testing: "Since variant was assigned at random, moving variant from new to control changed late by 13.91 points". The same pages warn of a sample ratio mismatch (p < 0.001) and say machine_age differed by −0.9451 SD, "the groups weren't alike to begin with". "Changed" is causal, and the run's own warnings put random assignment in doubt. This wording isn't new, but it now sits under this ticket's Headline.

== THE THREE COSTLIEST STOPS ==

1. Stop 6 (with stop 5): what an experiment's Principal findings leave out.
   - The aliased run passes over the declared, large temperature x pressure interaction for two null exploratory effects, and repeats alias lines that don't apply to the effects they sit under.
   - In the factorial run, the "Only 2 … results" line is contradicted by the table it points to.
2. Stop 2: "Held up" on effects findings. It is stated for an estimate whose intervals hold 0 on both parts, with no "no direction is clear", and it overstates the consistency check.
3. Stop 7: the main effects plot as the experiment's Headline graph.
   - It points to a "Pareto of standardized effects" that the Report no longer draws.
   - It draws the means' intervals, not the Headline's.
   - For a yes/no Target it draws shares while the Headline is in percentage points.

Reports read (in my scratchpad, from the test run):
- Effects: <scratchpad>/rr09b/effects-report0/study/run-effects-delivery-1/
- Experiment runs: <scratchpad>/rr09b/{factorial0,troubled0,aliased0}/study/run-experiment-*/

---

FIRST PASS

BEGINNER READER: ticket 09 (effects and experiment: findings, Headlines and graphs)

Scope: the diff `git diff 1cfaa41` in the rrb09 worktree. No public docstring, guide entry or Copilot file changed; the changes are Report sentences, captions and the "draws no graph" notes. To see the Reports I ran the ticket's new tests with `--basetemp` in the scratchpad. No repo file was touched. The Reports I read are:
- Effects: <scratchpad>/rrb09/popen-gw0/effects-report0/study/run-effects-delivery-1/ (overview.html and report-4x8xeaei/*.html)
- Experiment: <scratchpad>/rrb09/popen-gw1/{factorial0,troubled0,aliased0}/study/run-experiment-*/
One test still fails, as the ticket expects: `test_no_figure_says_it_was_drawn_from_no_rows`. The Causal structure page still reads "drawn from 0 rows; none left out" three times.

== STOPS ==

1. Effects overview, every finding (source: eda_helper/report_effects.py:300-301, `f"{row['target']} with {row['exposure']} at {row['node']} {row['contrast']}, "`). The text reads: "the change in delivery_days with staff at staffing from 8 to 13, its 25th to 75th percentile".
   - What I expected: "staff at <value>", which is how the claim sentences on the topic page say it ("staff at 13 rather than 8").
   - What confused me: here "at" is followed by a Node name. I first read "staffing" as a level of staff. Only after the topic page and the adjustment-sets table did I work out the pattern "exposure at Node". I also looked up "exposure" in CONTEXT.md (a stop). It defines only "Potential exposure", which is about reusing data, so the Report uses the word in a second sense.
   - Cost: stuck.

2. Effects overview, all 5 findings: "Held up on the rows set aside for checking: …" (report_claims verdict, chosen at eda_helper/report_effects.py:276-278).
   - The fifth finding is "the change in reached the end … −0.5219 percentage points (95% interval −1.5871 to 0.5433). Held up … −0.4703 (95% interval −2.3876 to 1.4469)".
   - Both intervals hold 0, so I couldn't tell what "held up". Was it an effect, or only the agreement between the two parts? The Confirmation page answers it: "Consistent says the two don't differ measurably, not that the Confirmation part shows the estimate on its own". The overview doesn't say this.
   - The experiment findings mark a zero-holding interval with "an interval that holds zero, so no direction is clear". Effects findings never do, because `_estimate_of` doesn't pass `difference=True` even though each estimate is a change.
   - Cost: stuck. I also had to work out why a zero-holding effect is one of the five Principal findings (answer: the order is "made again first, then Target order").

3. Aliased experiment overview, Principal findings (source: report_experiment.py:445, which takes only Factor-effect Claims). The four findings are temperature, pressure, speed and catalyst. Speed and catalyst both "hold zero, so no direction is clear".
   - The declared hypothesis "Temperature and pressure interact" is missing. Its effect in the effects table is 1.93 (1.754 to 2.107), with adjusted p < 0.001.
   - I expected a declared result with a large effect to lead ahead of two null exploratory ones. Working out why it was left out (interactions are not "Factor effects") took reading the code comment.
   - Cost: stuck.

4. Aliased experiment overview: each of the 4 findings carries the same 3 limitations, 12 lines in all, e.g. "Limitation — temperature x catalyst is aliased with pressure x speed …" (source: report_experiment.py:474, `limitations = list(links.artifacts[READ_ID].data["alias_lines"])`).
   - These lines alias two-factor interactions with each other. They don't touch a main effect.
   - Attached to "temperature 180.0 minus temperature 150.0", they made me think the main effect itself was confounded. I had to reread the aliasing guide link to see that it isn't.
   - Cost: stuck.

5. Factorial experiment overview: "Only 2 of this run's results came with both a number and its interval, so it has 2 Principal findings, not the usual 3 to 5."
   - The effects table this finding points to holds a third row with both: "temperature x pressure −0.2711 (−0.6300 to 0.0878)".
   - I took "results" to mean the rows I could see. Only later did I guess it means Factor-effect Claims.
   - Cost: a reread, then a guess.

6. Effects overview, the late/items finding: "10 percentage points (95% interval 9 to 11)" (report_claims.estimate_text, reached through the new finding).
   - The packet CSV holds 10.0014 (9.0955 to 10.9073). The topic page gives "10.0 (9.1 to 10.9)".
   - Every other finding has 4 significant figures, e.g. "−11.21 (−12.26 to −10.17)", so I suspected a different estimate and checked the CSV. The interval as shown is wider than the real one.
   - Cost: a reread, then a lookup in the CSV.

7. Effect estimation page, each Target's Headline (an h2): "… −1.486 days (95% interval −1.535 to −1.437). See the "causal-graph-1, staffing, staff" row of packet/table/confirmation-delivery_days.csv".
   - The Headline gives the Training and Validation estimate, but it points at the confirmation file. The next line says "The graph is read from table:node-effects-delivery_days".
   - I couldn't tell which file holds −1.486. Both do: the confirmation CSV holds it as `earlier_estimate`. Source: report_effects.py:279 swaps the pointer to the Confirmation row.
   - Also, the Headline is a 50-word heading that ends in a file path.
   - Cost: a reread.

8. Effect estimation page: "The graph is read from table:node-effects-delivery_days, which holds every estimate …" (report_effects_targets.py:67).
   - The graph it refers to sits at the end of the Target section, after all three "Under causal-graph-N" blocks, about 90 lines further down.
   - I looked for a graph right after the sentence.
   - Cost: a moment.

9. Figure captions: "The section's Headline, if the drawn graph is right and complete (causal-graph-1), the change in …: −1.486 days (…)" (report_effects_targets.py:322 and report_experiment.py:415).
   - "The section's Headline, if …" reads as a conditional clause about the Headline.
   - Cost: a reread.

10. Confirmation page, graph:confirmation-effects-* caption and Source line: "n = 4,584", then "drawn from 4,584 rows; 240 left out … drawn by the confirmation step" (report_effects_targets.py:443, `drawn_from(links, cited)`).
    - The graph also draws the Confirmation estimates, which have n = 1,118. The figure gives only the earlier part's rows, under a "confirmation step" label.
    - Cost: a reread.

11. Robustness page: "This section draws no graph: each estimate has one E-value or robustness value, with no interval, and the two are on different scales, so the table above is how they compare." (report_effects.py:162-163)
    - The table above shows two numbers per row, `sensitivity` and `interval_sensitivity` (e.g. "E-value 20.05 12.55"). I took the second for an interval.
    - Cost: a reread.

12. What-if page: "This section draws no graph: each scenario's simulated value is listed above with its interval, under the graph it was simulated on." (report_effects.py:185)
    - Directly above it, under causal-graph-3, both scenarios were refused ("needs measured values for … 'weather'"; "must be set within its Training range"). No value is listed there.
    - Cost: a moment.

13. Hypothesis testing page, all three experiment runs: "This section draws no graph of its own: each declared hypothesis's Target is drawn in Effect estimation … with the hypothesis's difference stated in that graph's caption." (report_experiment.py:145)
    - The caption states one Headline only, the first declared Factor (temperature).
    - Not stated anywhere: the declared pressure hypothesis (factorial and aliased) and the declared interaction (aliased).
    - I searched the caption for them.
    - Cost: a reread.

14. Factorial overview: "Cycle_time, temperature high minus temperature low: lower by 4.13 (95% interval 3.77 to 4.49)."
    - "high minus low: lower by 4.13" with a positive interval had to be turned back into a sign. The pointed-at CSV row reads −4.130 (−4.489 to −3.772), and the graph caption on the same run reads "−4.13 (95% interval −4.49 to −3.77)". That is two forms of the same number.
    - No unit is given.
    - Cost: a reread.

15. Troubled overview: "Late, variant control minus variant new: higher by 13.91 percentage points".
    - The declared hypothesis is "The new page makes fewer orders late". The difference is taken control minus new, so I had to flip it to see that the hypothesis is supported.
    - The table caption, "a 2-level Factor's second level less its first", made me check which level is "first". It's `subtracted = new`.
    - Cost: a reread.

16. Experiment findings: "Cycle_time, …" and "Late, …".
    - The column name is capitalized, but the caption of the same Headline writes "cycle_time, …". For a moment I wondered whether it was a different column.
    - Cost: a moment.

17. Experiment graphs: "Data packet: experiment-cells.svg · experiment-cells.csv · experiment-cells.csv" (and the same with sample-ratio.csv). Source: report_experiment.py:525, `sources=[table]`.
    - The same file is listed twice. I looked for a difference between the two links.
    - Cost: a moment.

18. Experiment design_integrity graph:sample-ratio.
    - It is the same bars as graph:experiment-cells on the previous page.
    - It doesn't draw the planned share: "Each group's planned share is in the table above". So the section's "essential graph" doesn't show what the check compares, and in the troubled run the mismatch can't be seen from the graph.
    - Also, "Each bar counts the rows at one level of temperature, pressure, speed and catalyst" needs its patch sentence, "Each level here is one combination …".
    - Cost: a moment.

19. Effects overview: "on the Training and Validation parts" and "on the Confirmation part".
    - I looked up "Split" in CONTEXT.md (a stop). After that it was clear.
    - Cost: a moment.

20. Precision on one page: Headline "8.44 to 19.38" against claim "8.441 to 19.38" (troubled). Overview "0.04315 (−0.13318 to 0.21947)" against topic "−0.1332 to 0.2195" (aliased).
    - Cost: a moment.

== SENTENCES THAT CLAIM MORE THAN THEIR NUMBERS ==

- Effects overview: "Held up on the rows set aside for checking: −0.4703 percentage points (95% interval −2.3876 to 1.4469)."
  - This is the "reached the end" finding. Both intervals hold 0, and the Report's own Confirmation text says consistency is "not that the Confirmation part shows the estimate on its own". "Held up", with no "no direction is clear", reads as a confirmed effect.
- Effects overview, all findings: "Held up on the rows set aside for checking". The check behind it is only that the two parts don't differ measurably. "Held up" is stronger than the "consistent" it rests on.
- Factorial overview: "Only 2 of this run's results came with both a number and its interval". The run's effects table shows a third, temperature x pressure −0.2711 (−0.6300 to 0.0878).
- Hypothesis testing, all experiment runs: "with the hypothesis's difference stated in that graph's caption". Only the first declared hypothesis is stated.
- What-if: "each scenario's simulated value is listed above with its interval". Under causal-graph-3, and for the 60 scenario everywhere, no value exists.
- Robustness: "each estimate has one E-value or robustness value, with no interval". The table shows a second, interval value beside each.
- Troubled experiment (not new in this ticket, but it now sits under a Headline this ticket adds): "Since variant was assigned at random, moving variant from new to control changed late by 13.91 points". The same pages warn of a sample ratio mismatch (p < 0.001) and machine_age differing by −0.9451 SD before treatment, "the groups weren't alike to begin with". "Changed" is causal, and the run's own warnings say random assignment is in doubt.

== THE THREE COSTLIEST STOPS ==

1. Stop 3 plus stop 5: what an experiment's Principal findings leave out. In the aliased run, the declared, large temperature x pressure interaction (1.93, 1.754 to 2.107) is passed over for two null exploratory effects. In the factorial run, the "Only 2 … results" line is contradicted by the table it points to.
2. Stop 2: "Held up" on effects findings. It is stated for an estimate whose intervals hold 0 on both parts, with no "no direction is clear". It overstates what the consistency check shows.
3. Stop 1: "staff at staffing". Effects' finding wording puts a Node name where a value belongs, and leans on "exposure", which CONTEXT.md defines in a different sense. It stops the reader at the first sentence of every effects finding, Headline and caption.

Runner-up: stop 6, "10 percentage points (95% interval 9 to 11)", which shows a 9.1–10.9 interval as 9–11. The cause is in report_claims.estimate_text, outside this ticket's files, but it shows up in this ticket's findings.
