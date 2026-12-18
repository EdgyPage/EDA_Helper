Beginner-reader pass on build ticket 15 (worktree `<user folder>/.claude/worktrees/rrb15`, diff against c4e5354)

What I read: the full diff. I also ran the ticket's experiment (factorial, troubled, aliased), forecast (example), periods (planted) and effects tests with `--basetemp` in my scratchpad, so I could read the Reports they write. Those Reports are under `<scratchpad>/exp` and `<scratchpad>/fpe`. One of the ticket's tests fails in this worktree: the forecast Confirmation test (`test_report_forecast.py:392`, `drawn` is an empty set). The ticket already lists that probe as open. The Statistics guide entries I read: pareto-of-standardized-effects, mase, factorial-designs, sample-ratio-mismatch, weekly-line.

## Stops

1. **The interaction finding says "higher by" with no baseline.** Aliased run, overview, Principal findings: "Cycle_time, the temperature x pressure interaction: higher by 1.93 (95% interval 1.75 to 2.11)". Source: `eda_helper/report_experiment.py:496` (`what = f"{target}, the {term} interaction"`).
   - Expected: a change I could picture, like the Factor findings above it ("temperature 180.0 minus temperature 150.0").
   - Confusing: higher than what? Nothing on the page says what an interaction's number is. The effects table's note only describes Factors ("a 2-level Factor's second level less its first..."). I found the meaning in docs/guide/factorial-designs.md:48: half of how much one Factor's effect changes across the other's levels. So temperature's effect is about 3.9 larger at high pressure.
   - **Stuck** until the guide. The factorial run's null interaction ("Cycle_time, the temperature x pressure interaction: −0.2711 ...") has the same problem.

2. **README, ADR and CONTEXT now use Topic names the Report doesn't show.**
   - docs/main-readme.md:736: `Open "Segments where models miss" for "Segments" and "Leads".` The explore and periods Topic index still shows "Segments and leads" (`report_topics.py:46`).
   - CONTEXT.md:290 defines `**Sensitivity to assumptions**`. The effects Report's index shows "Robustness" and "Causal structure", and CONTEXT has no "Robustness" entry. The ADR's "Proposed causal graph" doesn't appear on any page either.
   - Following the README step-by-step, I can't find the Topic it names. I can only match it by the grey question.
   - **Stuck.** The ticket's Comments already say the `report_topics.py` renames are outside Files. Until they land, this ticket makes the README less true than it was.

3. **Forecast Confirmation's Data packet lists the same file name twice.**
   - Every forecast Confirmation figure: "Data packet: forecast-methods-order_value-all-rows.svg · forecast-methods-order_value-all-rows.csv · forecast-methods-order_value-all-rows.csv".
   - The caption says "Drawn from table:forecast-methods-order_value-all-rows, its file listed after the graph's own under Data packet." With two identical names I can't tell which is which.
   - Cause: the new graph id `graph:forecast-methods` (`report_forecast.py:371`) takes the table's name (`steps_forecast.py:41`, `table:forecast-methods`). This is the same problem 09's stop 17 fixed for experiment in this ticket (`-cell-rows`, `-sample-ratio-rows`), brought back here.
   - **A reread.**

4. **A graph titled "Sum" whose data says "mean".** Forecast, Patterns over time page.
   - The title says "Sum of order_value by week of order_date" and the axis says "sum of order_value". But each point's tooltip reads "order_value, week of 2024-01-01: mean 28,229, 1 row", and the data table and weeks-order_value.csv have columns `week,rows,mean`.
   - `charts_findings.py:1440/1454/1536` still label the value "mean" when `taken_by` is given.
   - So is it a sum or a mean? And "1 row" a week? **A reread.**
   - The guide entry docs/guide/weekly-line.md:11 and :19 adds to this. It says the graph "takes the mean of the measure over each week's rows" and is drawn "Only when you ask for it", but forecast draws it on its own, of sums.

5. **The sample ratio p-value now sits after the wrong clause.** Troubled overview and every page opening: "Warning: Sample ratio mismatch: the groups' sizes differ from the plan more than chance allows: check how rows were assigned before reading any effect (p < 0.001, n = 1,000)."
   - The p-value now reads as if it belongs to "reading any effect". Before, it came right after "Sample ratio mismatch".
   - Source: `report_experiment.py:288-291` (`f"{warning} {tested}"`) after `designs.py:598` dropped the p-value from the warning.
   - **A reread.** Two colons in a row before it don't help.

6. **Positive and negative forms of one change, side by side.** Effects overview: "...: lower by 1.486 days (95% interval 1.437 to 1.535). Held up on the rows set aside for checking: −1.522 days (95% interval −1.615 to −1.429)." The next line has "Estimate: −1.486 days (95% interval −1.535 to −1.437)".
   - One sentence gives the same change with its sign dropped, then signed.
   - New with `difference=True` (`report_effects.py:290`).
   - **A reread** to convince myself the two agree.

7. **MASE on the new methods graph.** Forecast Confirmation graph: "seasonal naive (kept): MAE 8,934, MASE 1.099". The Report text says "MASE divides this MAE by seasonal naive's MAE before Confirmation."
   - Expected seasonal naive's own MASE to be 1.
   - docs/guide/mase.md answers it ("seasonal naive's own MASE on the Validation weeks need not be 1"), but nothing on the page does.
   - **Stuck** until the guide.

8. **The Pareto's guide entry no longer matches the Pareto the Report draws.**
   - docs/guide/pareto-of-standardized-effects.md:16 says "experiment draws it for every factorial design it reads, beside the effects' table". The Report now draws it on Hypothesis tests, and only for declared Targets.
   - Line 26: "Many effects at once... The chart says so beside the line." The replicated runs' Pareto (all three fixtures) says only "line to pass: 1.00". The chance note exists only in the Lenth branch.
   - Line 34's example, "temperature, less its level hi: 4.1...", doesn't match the tooltip I saw: "temperature, effect 4.017 (3.84 to 4.193); size of standardized effect: 22.78". It names no level subtracted.
   - **A reread.**

9. **The main-effects caption points at a Pareto on another page.** Aliased Effect estimation page, main-effects caption: "...: not the effect's interval in the Pareto of standardized effects." The Pareto is now on Hypothesis tests, not on this page, and nothing says where. **A moment.**

10. **An interaction finding filed under the wrong Topic.** Factorial overview, Topic index: "Effect estimation ... By measure — temperature x pressure". The exploratory interaction finding goes under Effect estimation, though there is a "Factor interactions" Topic. That Topic's page gives only "Adjusted p = 0.138". **A moment.**

11. **Why these exploratory findings and not others.** In the aliased overview, after the declared three, the findings are speed (standardized 0.24) and catalyst (0.28), both "no direction is clear". The Pareto on the same Report shows temperature x catalyst at 0.93, which isn't a finding. Nothing says how the exploratory findings were chosen or ordered. **A moment.**

12. **Periods: why these findings, in this order.** Planted overview: the 5 findings are volume's three changes (strongest first, a rule the page never states), then two channel changes whose intervals hold zero. Meanwhile the site = north changes (3.085, −2.072, clear) are left out. Nothing says that findings come only from every-row searches, or that they are ranked by |estimate| over interval width. **A reread.** The two-Target turn-taking can't be seen at all yet: per the ticket, only the first Target's searches run.

13. **Rounding differs between a finding and its graph.** Aliased finding: "1.93 (95% interval 1.75 to 2.11)"; Pareto tooltip and table: "1.93 (1.754 to 2.107)"; the Factor findings show "3.840 to 4.193". **A moment.**

14. **The README's view descriptions don't match the Report's own bar.** docs/main-readme.md:451-453: "Brief states each finding and where its detail is. Decide groups the findings by how sure the run is of each..." The Report's bar says "Brief: the findings, with their warnings. Decide: how sure each finding is." **A moment.**

15. **A section shares a Topic's name.** `report_describe.py:170`: the EDA section heading is now "Before and after preparation", which is also a Topic name (CONTEXT.md:431). Inside "Patterns and relationships" I wondered whether I'd landed in the other Topic. **A moment.**

16. **ADR questions differ from the Report's.** docs/adr/0002-report-topics.md, for example: Factor interactions "How did the effect of one Factor vary with another?" vs the Report's "How did each Factor's effects vary across other Factors?". Change detection, Period comparisons, and effects' Effect estimation also differ. The new ADR test checks names only. **A moment.**

17. **The forecast level line.** Overview: "Each interval here names its level: 80% or 95%." It's clear, but every Principal finding is at 80%. I looked for a 95% one and found none on the overview. **A moment.**

18. **Changed internal docstrings.**
    - `report.plan_of` / `topic_notices`: "with the interval `levels` the Workflow states where they aren't the run's".
    - `steps_experiment.claimed_term`: "...else its level's term furthest from zero, the first of those tied".
    - Periods `_principal_findings`: a six-clause sentence.
    - **A reread each.** None is public.

## Sentences that claim more than their numbers show

- Pareto caption (`charts_experiment.py:338`): "The vertical line is the size an effect must pass to stand out from the noise." With no Lenth margin, the line is just "interval excludes 0", unadjusted, across 7 terms at once. The same page says the exploratory p-values are BH-adjusted, so "stand out from the noise" implies more certainty than the line gives.
- Aliased Hypothesis tests: "cycle_time, temperature x pressure (declared). Adjusted p < 0.001 (Holm's adjustment, n = 480)." A significant result with no size. The size (1.93) is only in the Pareto and the overview. The same goes for the factorial Factor interactions page: "Adjusted p = 0.138 ...".
- Aliased overview: "Cycle_time, the temperature x pressure interaction: higher by 1.93". It names one interaction while the line under it says it "is aliased with speed x catalyst ... their effects are read as one".
- Not changed by this diff, but read in the run: the forecast overview's "The method was checked instead: of the 13 Confirmation weeks held back to check seasonal naive, 6 fell inside its 80% interval." It reads as reassurance, but 6 of 13 is well under 80%.
- Not changed by this diff, but read in the run: the hypothesis "Running at high pressure lengthens the cycle." sits above a result of −2.891 (shorter). No line says the data ran the other way.

## The three costliest stops

1. The README, ADR and CONTEXT Topic names that the Report doesn't show yet ("Segments where models miss", "Sensitivity to assumptions" vs "Robustness"). A step-by-step reader can't follow the README. (Stop 2)
2. The interaction finding's "higher by 1.93" with no meaning given on the page. It now leads among the Principal findings. (Stop 1)
3. The "Sum of order_value" graph whose data and tooltips say "mean", against a guide entry that says the weekly line is always a mean. (Stop 4) Close behind: the forecast Data packet's duplicate CSV name, the same fault this ticket fixed for experiment. (Stop 3)
