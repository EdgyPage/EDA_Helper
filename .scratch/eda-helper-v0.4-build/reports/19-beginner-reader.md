Beginner reader report for ticket 19 (capability in explore), its worktree, diff against ae155dd.

What I read: the changed module docstrings and wording in eda_helper/steps_explore_control_charts.py and eda_helper/report_explore_control_charts.py, the capability wording they reuse (eda_helper/capability.py `_lines_of`), and the guide entry docs/guide/process-capability.md (eda_helper/guide.html#guide-process-capability). I also rendered explore's distributions part on the tests' synthetic Clean dataset, dated and undated, with `capability:fill_time:6:14:10` and `capability:pressure::65`. I used a scratch script that only reads and calls the tests' helpers. Its output is in <scratchpad>/br19/part_True.txt and part_False.txt. No new public function, so there is no new cheat-sheet line or `>>>` example. I didn't need CONTEXT.md.

## Stops

1. Report text (dated run, pressure section), from eda_helper/steps_explore_control_charts.py:175 `" and a date in {date}, the rows its weekly control chart reads"` and eda_helper/capability.py:499-502 `"The weekly I-MR chart flags 1 of 40 weeks (the week of 2024-06-10): the process shifted during these weeks..."`.
   - Expected: a control chart for pressure somewhere in the Report.
   - Confused: the Report draws only graph:control-chart-fill_time. Pressure gets no chart unless `control_chart:pressure` is also named. The text points me to a chart and a flagged week that I can't find on the page, so I can't check the flag.
   - Held: stuck.

2. Same pressure section: `"flags 1 of 40 weeks ... the process shifted during these weeks"`.
   - Expected: pressure was generated steady. The test data's docstring says "pressure, normal around 50 and steady".
   - Confused: the Report states a shift as fact for a single flagged week out of 40. At Green Belt level I know a 3-sigma chart gives false alarms, so I had to decide whether to believe the sentence or the data. "1 ... these weeks" also reads oddly in the singular.
   - Held: stuck.

3. Report text (both runs): `"0.0% (90.0% interval 0.0% to 0.0%) of the 3,800 values fall outside the spec limits: 0 (90.0% interval 0 to 0) parts per million"`.
   - Expected: with 0 of 3,800 outside, an upper bound above zero (about 0.08%, like a Wilson or rule-of-three bound).
   - Confused: an interval of 0 to 0 reads as certainty that nothing ever falls outside. The guide's own example shows a non-zero case only.
   - Held: a reread, then stuck on whether to trust it.

4. Report, dated fill_time section: the whole caption paragraph (about 200 words, starting "The capability of fill_time against its spec limits, on the Training and Validation rows...") is printed in full above the graph. It is printed word for word again as the table's caption after "Evidence:", and the same happens for pressure.
   - Confused: I reread both copies to find what differed. Nothing did.
   - Held: a reread.

5. Report: `"Data packet: capability-fill_time.svg · capability-fill_time.csv · capability-fill_time.csv"`.
   - Confused: the same file is listed twice. Are there two different CSVs (graph bins and index table) under one name?
   - Held: a moment.

6. Report: the capability text starts straight after the last "Unusual against this process's own spread..." item. There is no heading.
   - Expected: the ticket says "a section".
   - Confused: I first read the capability paragraph as part of the control chart's commentary.
   - Held: a moment.

7. Report: `"... its interval resampling rows. Pp 1.295 (...), its interval resampling whole weeks."`
   - Confused: why does the share outside spec resample rows when the indices beside it resample weeks? The guide's "What it assumes" explains it (share: Units or rows; indices: weeks), but only after I went looking.
   - Held: a reread.

8. Report: `"Z.bench 3.706 (...): the share the fitted normal puts outside spec, both tails together, written as the number of standard deviations beyond which one tail of the standard normal holds that same share."`
   - Confused: one 40-word clause. I had to take it apart to see that Z.bench is not the distance to the nearer limit.
   - Held: a reread.

9. Guide docs/guide/process-capability.md:38 (guide.html:2980): `"It shows in explore, for a Target or any measure, and in describe, beside the column's control chart."`
   - Expected: `capability:` on any measure works in explore.
   - Confused: eda_helper/steps_explore_control_charts.py:122 `if column not in (target, *profile["predictors"]): continue` silently skips any other column. No section and no refusal appear. It is also unclear whether "beside the column's control chart" belongs to explore, describe or both.
   - Held: stuck. Only the code answered it. The ticket's own review comment flags this.

10. Guide (guide.html:2987): `"Cpk well above Ppk says the weeks move against each other more than the rows within a week vary."`
    - Confused: the dated run gives Cpk 1.32 against Ppk 1.275, with the planted 3-week shift. Is that "well above"? No size is given for "well".
    - Held: a moment.

11. Report: the graph's provenance line reads `"Drawn from table:capability-fill_time-pressure"`.
    - Confused: why does pressure's capability id carry fill_time? I guessed it is keyed by Target, as control-chart ids are.
    - Held: a moment.

12. eda_helper/steps_explore_control_charts.py:38 `CAPABILITY_CALLS = "capability_week_resampling_calls"`.
    - Confused: the size key's name says "week resampling", but it counts every capability read, including the undated ones that resample rows or Units. A user who sees the run's sizes would misread it.
    - Held: a moment.

The refusal at line 125 (`"... which is a categorical column, not a number column (a measure). Name a number column, or take {name} out of suite.add."`) read cleanly.

## Sentences that claim more than their numbers show

- eda_helper/capability.py:499-502, as it appears in the pressure section: "The weekly I-MR chart flags 1 of 40 weeks (the week of 2024-06-10): the process shifted during these weeks, so these indices describe the past mix, not a stable process." This states a cause and a certainty ("shifted") from one chart signal, on a column the test data generates steady. The control-chart sentences just above are worded with care ("Unusual against this process's own spread"); this one is not.
- The same sentence for fill_time ("flags 3 of 40 weeks ... the process shifted") is true here only because the shift was planted. The wording would be the same on a false alarm.
- eda_helper/capability.py:465-467 rendered: "0.0% (90.0% interval 0.0% to 0.0%) ... 0 (90.0% interval 0 to 0) parts per million". This is a zero-width interval on zero events, and it reads as certainty.
- The guide's "What it assumes": "Where the weekly I-MR chart flags weeks, the section warns that the process shifted during these weeks". The guide endorses the same causal reading of a flag.

## The three costliest stops

1. Stop 1 (with 2): the pressure section cites "its weekly control chart" and a flagged week, but no pressure chart is drawn. The flag sits on steady data and is stated as "the process shifted".
2. Stop 9: the guide promises capability "for a Target or any measure" in explore, but the step silently skips any column that isn't the Target or one of its Predictors.
3. Stop 3: the share outside spec shows "0.0% (90.0% interval 0.0% to 0.0%)" and "0 (90.0% interval 0 to 0) parts per million", which reads as certainty that nothing falls outside spec.
