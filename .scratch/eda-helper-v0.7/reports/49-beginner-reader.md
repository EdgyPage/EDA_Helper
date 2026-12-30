# Beginner reader: ticket 49

**What I read:** the changed text in the diff, the three changed guide entries, and the weekly pages from the test Studies `loads` (describe) and `fills` (explore), which I ran and read as text. I did not run the full example Study or a periods run, and did not look at the drawn graphs. Stops marked "from the code" are wordings I worked out from the source.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-49/`.

## Stops

### On the weekly pages (describe and explore)

1. **`eda_helper/report_explore_control_charts.py:169-172`. Stuck.**
   "Unusual against this process's own spread: the moving range of the week of 2024-04-15, at 3.992, is outside the individuals and moving range chart's limits of 0 to 3.612"
   - I expected to learn what happened that week. The next line says no week has a mean outside its limits, so I couldn't tell whether the week was unusual.
   - The page never says what a moving range is. I found the answer only in the guide: "A flagged moving range is a jump: that week and the week before differ by more than neighbouring weeks usually do".
   - The sentence names one week, but the finding is about two, and it doesn't say whether the measure went up or down.
   - On `fill_time`, the weeks of 05-27 and 06-03 have flagged means and 06-10 has a flagged moving range. I had to work out that 06-10 is the drop back to normal.

2. **`eda_helper/suite_control_charts.py:371` with `eda_helper/charts_distributions.py:1599`. Reread.**
   "Of the weeks missing, 10 weeks hold only rows the Split put in its Validation part ... which weren't read here. No row was left out."
   - These two sentences sit side by side and seem to contradict each other. "No row was left out" means no row lacked a value, but it doesn't say so.
   - The graph's own caption has "It holds 30 of the 40 weeks" and "No row was left out", without the reason weeks are missing.

3. **`eda_helper/report_describe.py:105-106`. Reread.**
   "Describe read 1,680 of the 2,100 Training rows: the Split left the rest out."
   - I thought the Split's job was to put rows in Training. How can it leave out a Training row?
   - The reason is on another page (`report_describe.py:138-140`): "falls within days of a week held out for another part, or belongs to a Unit held out in one". This line doesn't point there.
   - That sentence cost a second reread. "Within days" gives no number, "held out in one" doesn't say one what, and I looked up "Unit" in `CONTEXT.md` (counted as a stop).

4. **`eda_helper/suite_control_charts.py:353-368`. Reread.**
   "10 weeks hold only rows the Split put in its Validation part, in its Confirmation part or out of every part"
   - "Put out of every part" is hard to parse, and I didn't know rows could be in no part.
   - There is no count for each reason, so I can't tell whether most weeks are Validation or simply dropped.

5. **`eda_helper/suite_control_charts.py:278`. A moment.**
   "A moving range is taken only between neighbours, so the first point after a gap has none, and no run rule reads across a gap."
   - Neighbours of what? The guide says "two weeks next to each other", which I understood at once.
   - "Run rule" is also new here. The page says it twice per chart, for every chart.

6. **`eda_helper/report_explore_control_charts.py:87-88`. A moment, from the code.**
   "There is no weekly chart of {words}, which only counts the days since a first date: it rises with the calendar"
   - With two columns it reads "billing_date_days_since_first and order_date_days_since_first, which only counts ... it rises". The ticket's figures table shows the example Study has both columns.
   - "A first date" made me ask whose first date. It is the column's earliest date.

7. **`eda_helper/report_explore_control_charts.py:36-40`. A moment.**
   "such as `capability:fill_time:7:13`"
   - The describe page I read has no `fill_time` column (its measures are `weight` and `minutes`), so I looked for it.
   - The text says "lower and upper limits", but nothing says 7 is the lower and 13 the upper.
   - On describe this comes first, before any chart, so the page opens with what wasn't done.

8. **`eda_helper/steps_describe.py:888`. A moment.**
   "from the selected rows"
   - Selected by whom? The opening says "Training rows", and explore says "the eligible Training rows". That is three names for what look like the same rows.

9. **`eda_helper/suite_control_charts.py:294-303` with `report_explore_control_charts.py:155`. A moment, from the code.**
   - A chart with no limits says so in the table's caption, again in the graph's caption, and again below: "has no limits, so no week can be called unusual on it".
   - The reason itself is clear.

10. **The table's columns `western_electric_1` and `moving range western_electric_1`** (`flag_column_of` in `suite_control_charts.py`). **A moment.**
    - The first is the mean's flag, but its name doesn't say so. I understood it only by comparing the two.

### On the periods page

11. **`eda_helper/steps_periods.py:948-959`. Would leave me stuck, from the code.**
    - The caption always says "A point beyond its limits is unusual against this process's own spread ... The limits are drawn over every week, whatever Periods are found". The chart's notes follow, and they can now say "This chart has no limits".
    - So where gaps leave no limits, one caption says both. The weekly chart caption in `steps_describe.py` already drops its limits phrase in that case.

### On the page of decisions

12. **`eda_helper/report_decided.py:342`. Reread, from the code.**
    "Without {column}: {reason}"
    - I first read this as "if the column were removed, then...". It means the column was not read, and why.

13. **`eda_helper/report_decided.py:359`. A moment, from the code.**
    "{n} rows not scored, for a value missing"
    - Scored for what? The unusual-rows search isn't named in this phrase.

### In the guide, glossary and change notes

14. **`CHANGES.md:14-15`. Stuck.**
    "`order_value` has 31 of its 62 weeks outside the limits, where 0.6 showed 23."
    - Half the weeks are "unusual". I expected to be told whether that is better, worse or a fault, and what to do.
    - Periods explains many flags (`report_periods_weeks.py:237`: "That many weeks beyond the limits means the weeks differ by more than their own week-to-week spread"). The describe and explore weekly pages, and the I-MR guide entry, have no such sentence.

15. **`docs/guide/western-electric-rules.md:36-37`. Reread.**
    "On a chart of single weekly values, a missing week ends the row too"
    - Does a p or c chart behave differently? It seems to, but the entry doesn't say so. `CHANGES.md:14` says "no run rule reads across a gap" and then "Periods' charts do the same", with no exception.

16. **`docs/guide/i-mr-chart.md:48`. A moment.**
    "describe and explore read only Training rows"
    - "When the Toolbox runs or proposes it" lists only explore and periods, so I wondered whether describe draws this chart.
    - The paragraph gives only the Split as a cause of missing weeks. On periods, the cause is weeks with no rows.

17. **`CONTEXT.md:203-204`. A moment.**
    "A week that follows a missing week has none."
    - Clear, but it doesn't say what a large one means, which is what I had come to look up.

**No stop:** "It holds 30 of the 40 weeks from its first to its last", "n = 1,560 rows (those with a value, of the 1,680 read)", "No week of minutes's 30 weeks has a mean or a moving range outside its limits", and the capability entry's new sentence.

## Sentences that claim more than their numbers show

- **`docs/guide/western-electric-rules.md:33-34`:** "with rule 1 alone, a stable process flags about 1 point in 371 by chance". This holds for the means. Moving ranges are now flagged too, and by my own calculation for bell-shaped, independent values, about 1 in 110 goes past its limit by chance. A reader will apply 371 to both.
- **"Unusual against this process's own spread"** for `pressure`'s moving range, "at 1.885 ... limits of 0 to 1.869". It is over by less than 1%, yet worded the same as `fill_time`'s 0.9956 against 0.4519. Nothing says how far past the limit it is.
- **`docs/guide/i-mr-chart.md:52-53`:** "sigma from so few is often a third or more out". "Often" has no number.
- **`CHANGES.md:12-13`:** "which usually made the limits too wide". "Usually" has no number. The ticket's table supports it for the example Study only.
- **`eda_helper/report_periods_weeks.py:237-238`** (unchanged text beside the change): "That many weeks beyond the limits means the weeks differ by more than their own week-to-week spread, as Periods would make them." This suggests a cause. A trend or a season could do the same.
- **`docs/guide/process-capability.md:67`** (unchanged text beside the change): "the section warns that the process shifted during these weeks". A flag shows unusual weeks, not a proven shift.

## The three costliest stops

1. **A flagged moving range that isn't explained on the page** (stop 1). It is this ticket's new finding. The guide's "a jump: that week and the week before differ by more than neighbouring weeks usually do" is the sentence I needed there.
2. **31 of 62 weeks outside the limits, with nothing on how to read that many** (stop 14).
3. **What was left out, told in sentences that seem to disagree** (stops 2, 3 and 4): "weren't read here" beside "No row was left out", and Training rows that "the Split left out".

Stop 11, the periods caption that describes limits and then says there are none, should be rare, but it is a plain contradiction.
