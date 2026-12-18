Beginner-reader report on build ticket 17 (worktree <user folder>/.claude/worktrees/rrb17, diff against 403f563)

Scope: I read only the parts of the diff a user sees. That is six Statistics guide entries (weekly-line, pareto-of-standardized-effects, total-effect-model, e-value, adjustment-sets, if-the-drawn-graph-is-right), the forecast graph's title, axis and caption, the forecast's ahead line, effects' "95% interval" sentences, the experiment finding's wording and report_prepare's module docstring. The refactors (bar_row, designs.factors_of / aliased_terms / term_name) are not public names; none of the 14 public names changed. I rendered the forecast chart and the ahead line from the test fixtures. I did not run a whole forecast Workflow.

## Stops

1. docs/guide/weekly-line.md:37-38, "**A week with no rows breaks the line.** No line is drawn across an empty week, so a gap is never painted over."
   - Expected: line 13 now says forecast draws this graph too, so I expected this to hold for forecast as well.
   - Confusion: eda_helper/forecasting.py:111-114 (weekly_series) says "a week with no rows counts 0, sums to 0, and has a missing mean". So on forecast's sum or count line an empty week is drawn as a 0 point, not a gap.
   - Lines 31-34 and 54-55 don't fit forecast either. "A first or last week cut short ... holds fewer rows" and "read a lone spike next to its rows" assume rows can be checked, but "Forecast's weekly line counts no rows". For a sum, a cut-short week shows as a low value with nothing to check it against. The example data ends on a Wednesday (2025-12-31).
   - Held: stuck. I had to read forecasting.py to learn what the graph does.

2. docs/guide/weekly-line.md:13-15, "the week's sum or mean of the measure, as the Run file's forecast section takes it (its `how`), and the graph's heading and the name beside its values say which"
   - "sum or mean" leaves out "count". forecasting.WAYS, CONTEXT.md:42 and the refusal at forecasting.py:116 all give three ways.
   - "takes it (its `how`)": I had to look up that `how` is a key of each item in forecast.measures.
   - "the name beside its values" is a roundabout way to say "axis title", which a Green Belt reader knows. I reread it to work out which name was meant.
   - Held: a reread.

3. eda_helper/forecasting.py:537-539, the ahead line, rendered as "If the weekly pattern of the last 104 weeks continues, order_value in the week of 2026-01-05 is expected between 1,203 and 1,490 (80%)."
   - Expected: the same "sum of" the new chart title gives.
   - Confusion: the page says it three ways. The chart title says "Sum of order_value by week, with its forecast". The headline (report_forecast.py:98) says "the expected sum of order_value". This line says only "order_value", so it reads like one order's value.
   - "(80%)" alone doesn't say it is an 80% interval of the forecast.
   - "order_value ... is expected" (the ticket changed "are" to "is") reads oddly with a plural measure name, e.g. "orders in the week of ... is expected".
   - Held: a reread.

4. docs/guide/pareto-of-standardized-effects.md:28-30, "In the unreplicated case the graph's method line says so. In any other design the line is each effect's own interval, unadjusted, while the p-values on the same page are adjusted for the many tests made"
   - Confusion: "the line" is the vertical line at 1, so "the line is each effect's own interval" makes no sense as written. I think it means the test the line stands for.
   - "method line" is not defined. I worked out it is the "Method: ..." text under a graph.
   - "adjusted" doesn't say which adjustment. confidence-level.md says Holm for declared hypotheses.
   - Held: stuck for a while, about two rereads.

5. eda_helper/charts_time.py:182-183, `taken = f"{taken_by} of {measure}"` passed to `in_units_of(...)`.
   - For how="count" the axis reads "count of order_value each week, in GBP" (I rendered "count of orders each week, in orders" from the fixture). A count is not in the measure's units, though in_units_of's docstring assumes "a statistic of them, in the same units".
   - Held: a moment.

6. docs/guide/pareto-of-standardized-effects.md:101-104, "temperature, effect 4.017 (3.84 to 4.193); size of standardized effect: 22.78" and "named for the level less the first, "supplier: y less x""
   - The bracket has no level and doesn't say "interval". The old example said "95% interval".
   - The Report's own finding uses another word for the same subtraction (report_experiment.py:501): "{factor} {level} minus {factor} {levels[0]}". So one Report says both "less" and "minus".
   - "a bar for each level but its first, named for the level less the first" needed a reread.
   - Held: a reread.

7. docs/guide/pareto-of-standardized-effects.md:79-81, "on its Hypothesis tests page, one for each Target a declared hypothesis names ... its effects are in the effects table on Effect estimation"
   - I had to guess that "Hypothesis tests" and "Effect estimation" are Report pages (Topics) and that "declared hypothesis" is a Run file term.
   - Held: a moment.

8. eda_helper/effects_models.py:1012, plus the effects guide entries: "95% interval 0.90 to 1.02".
   - The wording is clear on its own, but the guide now uses two names. The four effects entries say "95% interval"; 19 other entries still say "95% CI" (welch-t.md:47, chi-square.md:38, games-howell.md:30 and others), and so do experiment's sentences (steps_experiment.py:556).
   - On the forecast pages "80% interval" is a forecast's (prediction) interval, so "interval" alone no longer tells a confidence interval from a forecast band.
   - The ticket's Comments already record that the "CI" left outside its Files is the maintainer's to decide.
   - Held: a moment each time I switched entries.

9. eda_helper/report_prepare.py:3, "Evidence for the four Topics:" followed by seven bold headings.
   - Only two of the headings are Topic names: Data quality, and Before and after preparation. The other two prepare Topics (Data preparation, Population and sampling, in report_topics.py) are not named.
   - The ticket renamed one heading but left the count and the mismatch.
   - Held: stuck until I read report_topics.py.

10. docs/guide/pareto-of-standardized-effects.md:87, "the line is Lenth's margin over it (the lenth-pse entry)"
   - This is past Green Belt, but the pointer to the lenth-pse entry is enough.
   - Held: a moment.

## Sentences that claim more than their numbers show

- docs/guide/pareto-of-standardized-effects.md:75, "It answers: which of the Factors and their interactions matter most?" The bars rank effect over yardstick, not size in units, so a long bar can be a small effect measured precisely.
- The Pareto caption (charts_experiment.py, not changed by this ticket), "a bar's length is the effect's size": it is the standardized size, which the guide's line 100 states correctly.
- eda_helper/charts_time.py:196, "the bands, its 80% and 95% intervals, are where each week ahead is expected to fall 80% and 95% of the time". This is stated as a frequency, but it rests on Validation errors and is checked on only 13 Confirmation weeks (11 of 13 fell inside the 80% band in the fixture).
- docs/guide/weekly-line.md:15-16, "Read it as a run chart of weekly values: it answers 'how did this measure move from week to week?'" For forecast's sum line, a cut-short first or last week or an empty week (drawn as 0) looks like a real movement, and the entry now says forecast's line has no rows to check it against.

## The three costliest stops

1. weekly-line.md:37-38 (and 31-34, 54-55): the empty-week and cut-short-week cautions are false for forecast's sum and count lines, which the entry now covers. Stuck.
2. pareto-of-standardized-effects.md:28-30: "the line is each effect's own interval, unadjusted", plus the undefined "method line" and adjustment. Stuck.
3. forecasting.py:537-539: the ahead line drops "sum of" that the chart title and headline now say, and leaves "(80%)" bare. Same tied with report_prepare.py:3 "four Topics" over seven headings.

---

Beginner-reader report on ticket 17, second pass (worktree `<user folder>/.claude/worktrees/rrb17`, `git diff 403f563`, with the widened Files)

**Scope.** I read the parts of the diff that a user sees:
- the 23 changed Statistics guide entries;
- `forecast_chart`'s title, axis and caption, which I rendered from `tests/toolbox/test_charts_time.py`'s fixture for sum, mean and count;
- the ahead line (`forecasting._forward_line`);
- the "95% interval" sentences in `effects_models`, `wording`, `report`, `report_explore_grid`, `report_library`, `suite_tests` and `steps_experiment`;
- the experiment finding's `what`;
- `report_prepare`'s module docstring.

`bar_row`, `factors_of`, `aliased_terms`, `is_interaction` and `term_name` are internal plumbing, and the Pareto's bar is still 14 px. I did not run a whole Workflow. Of the first reader's stops (`.scratch/report-readability-build/reports/17-beginner-reader.md`), 1, 2, 5, 7 and 9 now read cleanly. Stop 8 is fixed in the Toolbox and guide. Stops 3, 4 and 6 are partly fixed (see below).

## Stops

1. **`docs/guide/pareto-of-standardized-effects.md:30-34`**, "while the p-values on the same page are adjusted for the many tests made (the holm and benjamini-hochberg entries): read a bar just past the line beside its adjusted p-value"
   - **Expected:** each bar's adjusted p-value on the Hypothesis tests page, beside the Pareto.
   - **What confused me:** I couldn't find most of them. `report_experiment.hypothesis_testing` shows adjusted p-values only for declared claims and declared interactions. The page itself says the exploratory terms "are adjusted with the other exploratory tests ... The Test ledger holds each." So for most bars the adjusted p-value is in the Test ledger in the library, not on this page. With one declared hypothesis the page says "Its p-value is left as it is", so "adjusted" isn't true there either.
   - **Held:** stuck. I had to read `report_experiment.py:380-398`.

2. **`docs/guide/pareto-of-standardized-effects.md:40-45`**, "temperature, effect 4.017 (3.84 to 4.193) ... A Factor of more than two levels has a bar for each of its other levels, each the difference from its first level, named "supplier: y less x", so its sign can be read."
   - **What confused me:** the old text ("temperature, less its level hi") said which level was subtracted for a 2-level Factor. The new text explains the sign only for Factors with more than two levels. For "temperature, effect 4.017" I can't tell whether hi or lo is higher.
   - I found the rule in `designs.py:14-16`: second level in sorted order less the first, so levels "hi" and "lo" give "lo" less "hi". Without that, a Green Belt reader would guess hi less lo, which is backwards.
   - "its first level" doesn't say first in what order (sorted).
   - **Held:** stuck.

3. **`docs/guide/weekly-line.md:36-37`**, "**Every row with all its values.** A row missing the measure, the date or the group is left out"
   - **Expected:** this to hold for forecast's line too, now that the entry covers it (lines 13-16 and 25-26).
   - **What confused me:** `forecasting._chunk_weeks` (forecasting.py:131-140) does three things differently:
     - with `how="count"` it keeps every row that has a date, whether or not the measure is missing;
     - a missing group becomes a level of its own (`fillna(MISSING)`), not a dropped row;
     - the forecast's caption and Source line don't give a count of rows left out.
   - **Held:** stuck until I read forecasting.py.

4. **`eda_helper/charts_time.py:182-186`**, rendered for count as "Count of orders by week, with its forecast" / "count of orders each week"
   - On the example data this reads "Count of order_value by week". I took it to mean the number of non-missing order_value values. In fact it counts rows with a date (item 3).
   - **Held:** a reread.

5. **`eda_helper/forecasting.py:537-539`**, "If the weekly pattern of the last 104 weeks continues, order_value in the week of 2026-01-05 is expected between 1,203 and 1,490 (80% interval)."
   - "(80% interval)" is now clear. But the line still says "order_value" where the chart title says "Sum of order_value by week".
   - The parts graph caption, which this ticket left unchanged (`report_forecast.py:246`), still says "Each point is one week's order_value".
   - With a plural measure name, "orders ... is expected" reads wrong.
   - The ticket hands "sum of" to ticket 12. Noted here so it isn't lost.
   - **Held:** a reread.

6. **`eda_helper/report_experiment.py:500-502`**, `level = term.partition(": ")[2] or levels[1]` then `what = f"{target}, {factor} {level} minus {factor} {levels[0]}"`
   - I read this from the code; I did not render it. For a Factor with more than two levels, `claimed_term` returns a row such as "dose: 20 less 0". That makes `level` "20 less 0", so the finding would read "cycle_time, dose 20 less 0 minus dose 0".
   - The same Report also mixes "less" (Pareto, tables) with "minus" (findings).
   - This pre-dates the ticket, but the ticket rewrote this line. No fixture in `test_report_experiment.py` has a Factor with more than two levels, so nothing tests it.
   - **Held:** a reread (from code).

7. **`docs/guide/pareto-of-standardized-effects.md:33`**, "(the holm and benjamini-hochberg entries)"
   - In guide.html these entries are titled "Holm's adjustment" and "The Benjamini-Hochberg adjustment". The lowercase file names are not what I see, so I searched for them.
   - **Held:** a moment.

8. **`docs/guide/weekly-line.md:33`**, "Forecast's weekly line counts no rows"
   - Two lines earlier, a forecast line can be a *count* of the week's rows, so "counts no rows" reads as a contradiction. I worked out it means "shows no row count per point".
   - **Held:** a reread.

9. **`docs/guide/weekly-line.md:25`**, "its Report's Patterns over time draws"
   - The Pareto entry says "its Hypothesis tests page", but this entry gives the bare Topic name. I had to guess that Patterns over time is a page.
   - **Held:** a moment.

10. **`eda_helper/report_prepare.py:3-5`**, "Data quality holds the Raw data and Data quality below; ... and Before and after preparation is its own:"
    - "Data quality holds ... Data quality" names a Topic and a heading the same, so I reread it.
    - "is its own" leaves out a word: is its own what? (I took it as "holds its own heading".)
    - **Held:** a reread.

11. **Leftover "CI" outside Files:**
    - `copilot/06-the-causal-graph.md:118,122` and `copilot/12-an-experiment-run.md:126,129` quote a "Report:" line with "95% CI". The Report now writes "95% interval", so pasted Report text won't match Copilot's example.
    - `eda_helper/intervals.py:571` (`is_alike`, public) says "not the Report's 95% CI".
    - **Held:** a moment each.

12. **"interval" now names two things:**
    - On the forecast page, "(80% interval)" is a forecast band. Elsewhere "95% interval" is a confidence interval.
    - `docs/guide/confidence-level.md:13` says "every interval a Report gives is made at it".
    - With "CI" gone, nothing on the page tells a forecast band from a confidence interval. The forecast Report's "Each interval in this Report names its level" helps.
    - **Held:** a moment.

13. **`docs/guide/e-value.md:24-26`**, "what it would take for the ratio's interval to reach 1"
    - An interval "reaching" 1 means its nearer end reaching 1, so I reread it.
    - **Held:** a moment.

14. **`eda_helper/wording.py:691-694`**, level_words' examples: "95%", then "99.9% interval", then "judged at 1%"
    - Each example uses a different level, so I reread to check they belong to one function.
    - **Held:** a moment.

## Sentences that claim more than their numbers show

- **`docs/guide/pareto-of-standardized-effects.md:12`**, "It answers: which of the Factors and their interactions matter most?"
  - The bars rank effect over its yardstick, not size in units.
- **`docs/guide/pareto-of-standardized-effects.md:30-34`**, "the p-values on the same page are adjusted for the many tests made"
  - The page shows few of them, and with one declared hypothesis none is adjusted (stop 1).
- **`eda_helper/charts_time.py` caption** (rendered), "the bands, its 80% and 95% intervals, are where each week ahead is expected to fall 80% and 95% of the time"
  - This is stated as a fact about frequency, but it is checked on only 13 Confirmation weeks (11 of 13 fell inside the 80% band in the fixture).
- **`docs/guide/why-no-significant.md:41`**, "the interval says it is likely no more than 0.3 days"
  - A 95% confidence interval doesn't give a probability that the true value is in it.
- **`eda_helper/wording.py:323-324`** docstring example, "delivery days at site north would be 1.2 days higher (95% interval 0.9 to 1.5) than at site east, the best site"
  - "would be" reads as a cause (move an order and it changes), not as a measured difference.

## The three costliest stops

1. `pareto-of-standardized-effects.md:30-34`: "read a bar just past the line beside its adjusted p-value". For exploratory terms that p-value is not on the page, and with one declared hypothesis nothing is adjusted. Stuck.
2. `pareto-of-standardized-effects.md:40-45`: the guide no longer says which way a 2-level Factor's sign runs (second level in sorted order less the first, so "lo" less "hi"). Stuck until I read designs.py.
3. `weekly-line.md:36-37` with `charts_time.py`'s "Count of …": forecast's count counts every dated row, keeps a missing group as its own level, and reports nothing left out, so "a row missing the measure, the date or the group is left out" and "count of order_value" both mislead. Stuck until I read forecasting.py.
