Beginner-reader pass 2 on build ticket 15. Worktree: <user folder>/.claude/worktrees/rrb15, diff against c4e5354.

**What I read**
- The whole diff.
- The Reports the ticket's tests write. I ran them with `--basetemp` into my scratchpad and nothing in the repo was written:
  - experiment: aliased, factorial and troubled;
  - forecast: example;
  - periods: planted and two_targets;
  - effects: effects-report.
- The guide entries those Reports point to: weekly-line, pareto-of-standardized-effects, mase.

**Test results**
- `test_the_confirmation_topic_draws_the_methods_scores_not_the_forecast_again` fails. This is the probe the ticket already lists as open.
- `test_each_target_gets_a_finding_before_any_target_a_second` fails: all 5 findings are staffing's. This is the known fault in `workflows.py`.

**Fixed since the first pass:**
- The interaction finding now says what its number is.
- The sample ratio p-value now follows the clause it tests.
- Forecast's Data packet no longer lists one name twice.
- The weekly tooltip says "sum".
- The README view lines match the view bar.
- The Topic renames reach every page.

## Stops

1. **The second Target vanishes, and the page promises it.**
   - Where: two_targets Report, Change detection, from `eda_helper/report_periods.py:313-315`: "The overview's Principal findings are the changes found on every row, not within a Segment: each Target's strongest first, the Targets taking turns, a change's strength being its size over its interval's width."
   - What confused me: the same page's Run plan says "This run's Report will have 8 sections for 2 Targets" and names overtime. But apart from the Run plan, no Topic page shows an overtime search, finding or note. Nothing says it was skipped.
   - Expected: overtime's changes, or a line saying why there are none.
   - Cost: **stuck.** The cause is in `workflows.py`, outside Files.

2. **The periods findings name no Target, and are ranked by a number no table shows.**
   - Where: planted overview: "The median of the weekly medians of volume, Period 2 minus Period 1: higher by 1.457 (95% interval 1.317 to 1.578)… See the table "table:in-sample-effects-clean-shifts-1-shift_date-staffing"."
   - What confused me:
     - Every finding is a change in a Predictor (volume, channel). The only Target, staffing, appears only inside the table's name.
     - The ranking rule talks about Targets, and it sits on Change detection, not on the overview where the findings are.
     - "Strength" (size over interval width) is in no table, so I couldn't check the order.
   - Cost: **a reread.**

3. **The methods' Validation scores are drawn on the wrong Topic.**
   - Where: forecast Confirmation page, `eda_helper/report_forecast.py:362,366` and `eda_helper/charts_models.py:224`. The page text says "seasonal naive had an MAE of 10,852 (MASE 1.335)". Its graph says "seasonal naive (kept): MAE 8,934, MASE 1.099", the Validation weeks.
   - What confused me:
     - Two MAEs for one method, side by side. The Confirmation number isn't on the graph.
     - Model selection, whose question is "How did the methods compare on Validation weeks?", draws "Sum of order_value by week of order_date, by part" and not this comparison.
   - Cost: **a reread.**

4. **The reference method's own MASE is above 1.**
   - Where: `report_forecast.py:358-360`: "MASE divides this MAE by seasonal naive's MAE over all the weeks before Confirmation, so seasonal naive's own MASE on the Validation weeks need not be 1."
   - What confused me: the kept method is seasonal naive itself, at MASE 1.099 on Validation and 1.335 on Confirmation. The guide says to compare with seasonal naive's MASE, not with 1. Here that means comparing it with itself, so I still couldn't tell whether 1.335 is bad.
   - Cost: **a reread.**

5. **The forecast never says its number is a weekly total.**
   - Where: forecast overview: "The expected order_value in the week of 2026-01-05: 31,268". The forecast graph is titled "order_value by week, with its forecast", with axis "order_value each week". Patterns over time titles the same series "Sum of order_value by week".
   - Also: the ahead line, `eda_helper/forecasting.py:537`, reads "order_value in the week of 2026-01-05 are expected between…" ("are" after a singular).
   - Cost: **a reread.**

6. **The weekly table still counts rows.**
   - Where: `eda_helper/charts_findings.py:1454`. The table under "Sum of order_value by week" has columns "week | rows | sum", and every week shows "1".
   - What confused me: the tooltip dropped the row count, but the table kept it. Was there one order a week?
   - Cost: **a reread.**

7. **The weekly line's guide entry is out of date.**
   - `docs/guide/weekly-line.md:11` says it "takes the mean of the measure over each week's rows".
   - Line 18 says "Only when you ask for it".
   - Line 26 says "each point's tooltip and the table under the graph give its rows".
   - None of these holds for forecast's weekly sums.
   - Cost: **a reread.** This was left for the user last pass and is still open.

8. **The Pareto's guide entry doesn't match where it is drawn.**
   - `docs/guide/pareto-of-standardized-effects.md:16` says "experiment draws it for every factorial design it reads, beside the effects' table". It is now drawn on Hypothesis tests, only for declared Targets. Effect estimation has the table and no Pareto.
   - Line 26, "The chart says so beside the line": the chart shows only "line to pass: 1.00".
   - Line 34's example ("temperature, less its level hi") doesn't match the tooltip ("temperature, effect 4.017 (3.84 to 4.193); size of standardized effect: 22.78").
   - Cost: **a reread.**

9. **The Pareto's one line on a page of adjusted p-values.**
   - Where: aliased Hypothesis tests. The method says: "Each effect divided by its interval's half-width; an effect past 1 has an interval at 95% confidence that leaves out 0." The same page says the declared p-values are Holm-adjusted and the exploratory ones Benjamini-Hochberg-adjusted.
   - What confused me: should I trust the unadjusted line or the adjusted p-values (temperature x catalyst sits at 0.93)? Also, "temperature x pressure" is drawn as one bar with no alias mark, though it is read as one with speed x catalyst.
   - Cost: **a reread.**

10. **The interaction finding gives no direction.**
    - Where: `eda_helper/report_experiment.py:488-494`. Aliased overview: "Cycle_time, the temperature x pressure interaction (half of how much temperature's effect changes between pressure's two levels): higher by 1.93".
    - What confused me: it doesn't say at which pressure level temperature's effect is larger. I worked it out from the interaction plot: 2.09 at 1.0 and 5.95 at 2.0.
    - Cost: **a reread.**

11. **Findings run against the hypothesis's direction, and nothing says so.**
    - Troubled: the hypothesis "The new page makes fewer orders late." meets the finding "Late, variant control minus variant new: higher by 13.91 percentage points". I had to flip it to see that it agrees.
    - Aliased: "Running at high pressure lengthens the cycle." meets "lower by 2.891". No line says the data ran the other way.
    - Cost: **a reread.**

12. **One change, stated with and without its sign.**
    - Effects: "lower by 1.486 days (95% interval 1.437 to 1.535). Held up on the rows set aside for checking: −1.522 days (95% interval −1.615 to −1.429)."
    - Experiment: "lower by 2.891 (95% interval 2.715 to 3.067)", then "Estimate: −2.891 (95% interval −3.067 to −2.715)".
    - Cost: **a reread.** Still open from pass 1.

13. **The periods heatmap lists one name twice.**
    - Where: `eda_helper/report_periods_searches.py:84-86`, where the graph id `graph:distances` takes the table `table:distances`'s name. Data packet: "distances-clean-shifts-1-shift_date-staffing.svg · distances-clean-shifts-1-shift_date-staffing.csv · distances-clean-shifts-1-shift_date-staffing.csv".
    - This is the fault this ticket fixed for experiment and forecast.
    - Cost: **a reread.**

14. **Rounding and wording differ for one number.**
    - "4.017 (95% CI 3.84 to 4.193)" in the opening, "4.017 (95% interval 3.840 to 4.193)" in the findings: "CI" and "interval", and different digits.
    - Effects: "higher by 10 percentage points (95% interval 9 to 11)" sits beside "11.79 percentage points (95% interval 9.89 to 13.68)".
    - Cost: **a moment.**

15. **A Pareto of one bar.**
    - Troubled Hypothesis tests draws "Standardized effect for late by term" with a single bar, variant. Its Source line says "columns: late".
    - The tooltip says "percentage points" three times.
    - Cost: **a moment.**

16. **The changes graph's rows and step.**
    - It says "drawn from 2,184 rows" while the search read 4,368. Only "n is the most rows behind one effect" explains it.
    - Its Source line says "drawn by the held_out_tests step" for in-sample changes.
    - Cost: **a moment.**

17. **Topic names against file and notes names.**
    - "Sensitivity to assumptions" lives in robustness_and_sensitivity.html, and "Model checks" in diagnostics.html.
    - The notes headings are "## hypothesis_testing.declared-hypotheses" and "## interactions.factor-pairs".
    - Cost: **a moment.**

18. **The glossary lacks the new Topic names.** CONTEXT.md has entries for 10 Topics, but none for "Segments where models miss", "Proposed causal graph", "Patterns over time" or "Factor interactions". Looking up the first, I found only Segment and Lead. Cost: **a moment.**

19. **README.**
    - `docs/main-readme.md:733-734`: "Open "Model checks" for its section of the same name." A Topic and a section share one name.
    - Line 448: "shown in grey under its name". On the overview's index the question is in parentheses after the name.
    - Cost: **a moment.**

20. **The ADR's questions still differ from the Report's for shared Topics.**
    - Model selection: the ADR's "Which candidates were compared…" against the Report's "Which models were compared…".
    - Segments where models miss: the two questions differ.
    - Effects' Effect estimation: the page says "…changing a business quantity in the graph…", the ADR "…changing a Node…".
    - Cost: **a moment.**

21. **Public docstrings.**
    - `charts_experiment.term_effects_saved` (line 280): "its fit table's yes/no, Lenth's PSE and margin, and rows read". It doesn't name the keys it reads (`yes_no`, `lenth_pse`, `lenth_margin`, `n`), or that `effects` needs a `term` column. I had to read the code. **A reread.**
    - `charts_findings.weekly_line_chart` (line 1412) still opens "The mean of the measure `values` in each week". **A reread.**
    - `charts_findings.WeekPoint` (line 1474) is public, but only the private `_week_point_of` builds it, and its docstring is one dense sentence. **A reread.**
    - `RowsDrawn.rows` (line 550) is a title but reads like a count. With `rows_drawn`, `effect_sizes_chart`'s `predictors` holds things that aren't Predictors. **A moment.**
    - `method_scores_chart`'s Source line names "columns: method, mae", but MASE is in its table too. **A moment.**

## Sentences that claim more than their numbers show
- `charts_experiment.py:338`: "The vertical line is the size an effect must pass to stand out from the noise." The line is an unadjusted 95% line held to every term at once, on a page whose p-values are adjusted.
- Aliased Hypothesis tests, Factor interactions and overview: "cycle_time, temperature x pressure (declared). Adjusted p < 0.001 (Holm's adjustment, n = 480)." It reports significance with no size beside it. The same goes for "Adjusted p = 0.271 (The Benjamini-Hochberg adjustment…)".
- Troubled finding warning: "Sample ratio mismatch: check how rows were assigned before reading any effect, since the groups' sizes differ from the plan more than chance allows (p < 0.001, n = 1,000)." It gives a significance but neither the groups' shares nor the planned ones.
- Aliased overview: "Cycle_time, the temperature x pressure interaction…: higher by 1.93". It names one interaction, though its own Limitation says it "is aliased with speed x catalyst… read as one".
- Aliased Factor interactions, speed x catalyst plot: "lines that diverge or cross, by more than their intervals allow, suggest speed's effect depends on catalyst." The plot crosses strongly, but that is the aliased temperature x pressure contrast.
- Forecast overview: "The method was checked instead: of the 13 Confirmation weeks held back to check seasonal naive, 6 fell inside its 80% interval." It reads as reassurance, but 6 of 13 is about 46% against 80%.
- `report_periods.py:314`: "the Targets taking turns". In the two-Target run every finding is one Target's.
- `steps_experiment.claimed_term`: a Factor of 3 or more levels is stated by its level furthest from zero. That is a pick made after seeing the data, with an interval not widened for the pick. I read this in the code; I didn't see it in a run.

## The three costliest stops
1. Stop 1: the two-Target periods Report drops overtime silently while saying the Targets take turns.
2. Stops 3 and 4: forecast's Validation scores are drawn on Confirmation beside a different Confirmation MAE, Model selection lacks them, and the reference method's MASE is above 1.
3. Stop 2: the periods findings name no Target and are ranked by a "strength" shown nowhere, with the rule on a different page.
