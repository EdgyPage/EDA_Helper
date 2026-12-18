Beginner-reader pass 3 on build ticket 15, in worktree `<user folder>/.claude/worktrees/rrb15`, diffed against c4e5354. I edited nothing.

**What I read**
- The whole diff.
- The changed public docstrings: `claimed_term`, `TermEffects`, `term_effects_of`, `term_effects_saved`, `effects_pareto_chart`, `RowsDrawn`, `effect_sizes_chart`, `weekly_line_chart`, `WeekPoint`, `method_scores_chart`, `plan_of`, `topic_notices`.
- The changed README steps, the CONTEXT entries and the ADR.
- The Reports the ticket's tests write, run with `--basetemp` in my scratchpad: experiment's aliased, factorial and troubled runs; periods' two_targets; forecast's example; effects' effects-report.
- The guide entries those Reports use: pareto-of-standardized-effects, weekly-line, sample-ratio-mismatch.

**Test results (observed, not a reading stop)**
- I ran `tests/toolbox/test_report_{experiment,periods,forecast,effects}.py` and `test_charts_models.py`. Exactly 2 fail:
  - `test_report_forecast.py::test_the_example_report_passes_every_report_check`
  - `test_report_forecast.py::test_the_noisy_report_passes_every_report_check`
- Both fail with "A bar with no zero line under it: seasonal naive (kept): MAE 8,934, MASE 1.099" (24 items in the noisy run).
- The cause: the new `charts_models.method_scores_chart` (`eda_helper/charts_models.py:189-233`) draws grid lines and an axis but no baseline line. The Pareto got one this ticket (`line_mark("baseline", ...)`); this chart didn't.
- So the ticket's own Done-when, "The shared check passes on effects, experiment, forecast and periods' Reports", fails on forecast.
- The two-Target periods test and the Confirmation-probe test now pass.

## Stops

1. **The two-Target periods overview states each change twice and names no Target.**
   - Where: `eda_helper/report_periods.py:127-140`, as shown in the two_targets overview: "The median of the weekly medians of volume, Period 2 minus Period 1: higher by 1.457 (95% interval 1.317 to 1.578)…" appears twice in a row. The two copies differ only in the table name at the end ("…shift_date-staffing" / "…shift_date-overtime"). So does "Period 3 minus Period 2: lower by 1.005". Five slots hold 3 different numbers.
   - What confused me: I took it for a duplication bug. Then I worked it out: Periods are found from Predictors only, both Targets share the Predictor volume, so each Target's search measures the same change in volume. The turn-taking rule ("each Target has a finding before any has a second") makes that sameness fill the overview.
   - Expected: each finding to name its Target, or the same change listed once with both Targets.
   - Cost: **stuck**, until I opened Change detection and compared the Run plan's Predictors for each Target.

2. **The forecast Confirmation page draws Validation scores beside a different Confirmation number.**
   - Where: `eda_helper/report_forecast.py:355-361` and `charts_models.py:224`. The page text says "seasonal naive had an MAE of 10,852 (MASE 1.335)". Its only graph is "MAE on the Validation weeks by forecasting method", with seasonal naive at "MAE 8,934, MASE 1.099".
   - The caption ("it alone was scored on the Confirmation weeks") explains the graph, but the page's question is "How accurately did the selected method predict unseen weeks?", and the Confirmation number isn't drawn.
   - Model selection, whose question is "How did the methods compare on Validation weeks?", draws "Sum of order_value by week of order_date, by part" and not this comparison.
   - Cost: **a reread**.

3. **The ranking rule is on a different page and uses a number no table shows.**
   - Where: `eda_helper/report_periods.py:313-315`: "…each Target's strongest first, the Targets taking turns, a change's strength being its size over its interval's width."
   - What confused me: the overview's order (1.457, 1.005, 1.38) isn't by size. I had to compute |estimate| / (high − low) myself from the changes graph's table (5.6, 5.1, 3.5) to see why. The rule sits in Change detection's "What periods searched", not next to the findings.
   - Cost: **a reread**.

4. **The interaction finding gives no direction.**
   - Where: `eda_helper/report_experiment.py:488-494`. Aliased overview: "Cycle_time, the temperature x pressure interaction (half of how much temperature's effect changes between pressure's two levels): higher by 1.93".
   - The new parenthetical says what the number is. But "higher by" doesn't say at which pressure temperature's effect is larger. I got it from the interaction plot: +2.09 at pressure 1.0 and +5.95 at 2.0.
   - Cost: **a reread**.

5. **Findings run against their hypothesis's direction, and no line says so.**
   - Aliased Hypothesis tests: "Running hot shortens the cycle." is answered with "changed cycle_time by 4.017" (hot lengthens it). Next to it, "Running at high pressure lengthens the cycle." gets −2.891.
   - Troubled: "The new page makes fewer orders late." is answered with "Late, variant control minus variant new: higher by 13.91 percentage points". I had to flip that one to see it agrees.
   - Cost: **a reread**.

6. **The Pareto's line is unadjusted, on a page of adjusted p-values, and aliased bars carry no mark.**
   - Where: `eda_helper/charts_experiment.py:333` ("line to pass: 1.00") and `:341`. On aliased Hypothesis tests, the method reads "an effect past 1 has an interval at 95% confidence that leaves out 0". The page's p-values are Holm- or Benjamini-Hochberg-adjusted, and temperature x catalyst sits at 0.93 unadjusted against an adjusted p of 0.271.
   - Bars such as "temperature x pressure" and "temperature x catalyst" are each read as one with an aliased pair, but nothing on the bar says so.
   - The guide entry (`docs/guide/pareto-of-standardized-effects.md:16`, `:26`, `:34`) still says:
     - "experiment draws it for every factorial design it reads, beside the effects' table". It is now on Hypothesis tests, for declared Targets only.
     - "The chart says so beside the line". The chart shows only "line to pass: 1.00".
     - Its example tooltip ("temperature, less its level hi") doesn't match the real one ("temperature, effect 4.017 (3.84 to 4.193); size of standardized effect: 22.78").
   - Cost: **a reread**.

7. **The forecast never says its number is a weekly sum or a weekly mean.**
   - Overview: "The expected order_value in the week of 2026-01-05: 31,268" and "The expected items in the week of 2026-01-05: 1.939". The second reads as about 2 items in the whole week. It is a weekly mean ("Mean of items by week" on Patterns over time).
   - The forecast graph titles "order_value by week, with its forecast" and "items by week, with its forecast" don't say sum or mean either.
   - The ahead line still says "order_value in the week of 2026-01-05 are expected between…" (`eda_helper/forecasting.py:537`).
   - Cost: **a reread**.

8. **The weekly line's guide entry is out of date.**
   - `docs/guide/weekly-line.md` still says it "takes the mean of the measure over each week's rows", runs "Only when you ask for it", and "each point's tooltip and the table under the graph give its rows".
   - Forecast now draws sums and means of week values on its own, with no rows column.
   - Cost: **a reread**.

9. **The changes graph's table header and row order don't match its new title.**
   - Where: `eda_helper/report_periods_searches.py:180-182` with `charts_findings.py:552`. The graph is now "Change in volume from Period to Period", axis "Periods compared". Its data table's first column is still headed "predictor", holding "Period 2 minus Period 1".
   - The rows are sorted by size (P2−P1, P4−P3, P3−P2), not by time. I expected time order on a timeline.
   - Also: the 1.38 change has the interval 1.295 to 1.691, so its estimate sits near the low end. That made me check it was the same row.
   - Cost: **a moment**.

10. **One number, stated two ways.**
    - Experiment: "changed cycle_time by 4.017 (95% CI 3.84 to 4.193)" beside "higher by 4.017 (95% interval 3.840 to 4.193)" ("CI" vs "interval", and different digits).
    - Troubled: "changed late by 13.91 points" beside "13.91 percentage points".
    - Effects: "lower by 1.486 days (95% interval 1.437 to 1.535). Held up on the rows set aside for checking: −1.522 days (95% interval −1.615 to −1.429)" (one unsigned, one signed).
    - Factorial: "−0.2711 (95% interval −0.6300 to 0.0878)" (trailing zeros on one end only).
    - Cost: **a moment** each.

11. **`claimed_term`'s first line.**
    - Where: `eda_helper/steps_experiment.py:580`: "The term of a Target's `effects`, indexed by term, that the claim of `factor`'s effect reads."
    - What stopped me: "claim" isn't in CONTEXT.md (I looked: counted as a stop). "A claim … reads a term" took a reread.
    - It is a public non-step function, but the module docstring lists only steps, so in the cheat sheet I took it for a step.
    - Cost: **a reread**.

12. **`charts_experiment.term_effects_of`.**
    - Where: `eda_helper/charts_experiment.py:275`: "What a Pareto draws of the fit `result`". `half_normal_chart` takes the same object, so I wondered whether the half-normal plot needs something else.
    - Cost: **a moment**.

13. **`RowsDrawn` and `WeekPoint` docstrings.**
    - `charts_findings.py:552`: "its `row_axis`'s title". `row_axis` *is* the title.
    - `charts_findings.py:1480`: this line runs past the others' width, and the sentence "`counts_rows` is whether its tooltip and table give the week's rows" wraps mid-clause.
    - `charts_findings.py:1416` breaks "With `group`, a category" onto its own short line.
    - Module docstring `charts_findings.py:19`: "where a row is already a week's" took a reread.
    - Cost: **a moment**.

14. **`plan_of(levels=...)`.**
    - Where: `eda_helper/report.py:249-250`: "passes the levels they are at as `levels`". From `plan_of` alone I couldn't tell whether that means 80 or 0.8. Only `topic_notices` says "percent `levels`".
    - Cost: **a moment**.

15. **`method_scores_chart`'s Source line names "columns: method, mae".**
    - Its table and tooltip carry mase too.
    - Cost: **a moment**.

16. **Data packet with two near-identical CSVs.**
    - Where: design integrity, "Data packet: sample-ratio-rows.svg · sample-ratio-rows.csv · sample-ratio.csv", and the same for experiment-cell-rows / experiment-cells.
    - The renames fixed the doubled name, but I opened both CSVs to see how they differ: the same counts, one with planned shares.
    - Cost: **a moment**.

17. **Topic names against file names and notes headings.**
    - "Sensitivity to assumptions" is robustness_and_sensitivity.html, "Proposed causal graph" is causal_structure.html, "Patterns over time" is temporal_structure.html, "Segments where models miss" is segments_and_leads.html, "Recurrence" is recurrence_and_validation.html.
    - Notes headings: "## hypothesis_testing.declared-hypotheses" under the Topic "Hypothesis tests".
    - `eda_helper/report_prepare.py:25,29` (module docstring) still says "Preparation impact".
    - Cost: **a moment**.

18. **README and question wording.**
    - `docs/main-readme.md:450`: "each question in brackets after its name". The index shows parentheses, and to me "brackets" meant [ ].
    - The effects index question "how much might changing a business quantity in the graph affect the Target?": "business quantity" is a new phrase for a Node. I looked for it in CONTEXT and didn't find it (counted as a stop).
    - Cost: **a moment**.

## Sentences that claim more than their numbers show

- `charts_experiment.py:341`: "The vertical line is the size an effect must pass to stand out from the noise." The line is an unadjusted 95% line held to every term at once, on a page whose p-values are adjusted.
- Aliased Hypothesis tests, Factor interactions and the overview:
  - "cycle_time, temperature x pressure (declared). Adjusted p < 0.001 (Holm's adjustment, n = 480)." This is significance with no size on that line.
  - The same goes for "Adjusted p = 0.271 (The Benjamini-Hochberg adjustment, n = 480)".
- `designs.py:598-600` as shown in the troubled run: "Sample ratio mismatch: check how rows were assigned before reading any effect, since the groups' sizes differ from the plan more than chance allows (p < 0.001, n = 1,000)."
  - "more than chance allows" is firmer than a p-value. The guide itself says "A mismatch does not establish an error".
  - No group shares or planned shares are given beside it, though the guide names those as its size.
- Aliased overview: "Cycle_time, the temperature x pressure interaction …: higher by 1.93". It names one interaction, though its Limitation says it "is aliased with speed x catalyst… read as one".
- Aliased Factor interactions, speed x catalyst plot: "lines that diverge or cross, by more than their intervals allow, suggest speed's effect depends on catalyst." What that plot shows is the aliased temperature x pressure contrast.
- Forecast graph caption: "the bands, its 80% and 95% intervals, are where each week ahead is expected to fall 80% and 95% of the time". The same caption reports 6 of 13 Confirmation weeks inside the 80% band.
- Forecast overview: "The method was checked instead: … 6 fell inside its 80% interval." It reads as reassurance, but 6 of 13 is 46% against 80%.
- Periods overview (two_targets): the same change listed twice under two table names reads as two pieces of evidence. It is one measurement.
- `steps_experiment.claimed_term` (`:580-583`), which I read in the code, not in a run: a Factor of 3+ levels is stated by its level furthest from zero. That level is picked after seeing the data, its interval isn't widened for the pick, and the finding doesn't say it was the largest of several.

## The three costliest stops

1. Stop 1: the two-Target periods overview fills its slots with the same volume changes twice, naming no Target.
2. Stop 2: forecast's Confirmation page draws Validation scores beside a different Confirmation MAE. That chart, with no baseline line, also fails the shared report check in both forecast Report tests.
3. Stop 3: periods' findings are ranked by a "strength" shown in no table, explained on another page.
