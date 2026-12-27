# Beginner reader: ticket 35, part 1 (the run logs of forecast, periods and describe)

**What I read**
- The diff: `CHANGES.md`, `CONTEXT.md`, `copilot/00`, `24`, `28`, `29` and `30`, the action dictionary and README text in `run_log/actions.py`, and the docstrings and row reasons.
- Six real `run-log.csv` files, made by running the ticket's three test files on their synthetic Studies (all tests passed). They cover one describe, two forecast and three periods runs.
- The text of the "details" column of the page "How this run decided", printed from those logs. I did not open the page in a browser.
- I did not read the full cheat sheet, a Workflow notebook or a whole Report. The Statistics guide is not in this diff.

Line numbers are the worktree's. Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-35/`. "30" means `copilot/30-more-on-what-a-log-holds.md`.

## Stops

### Describe

1. **`eda_helper/run_log/actions.py:944`, `headline_chosen`: "The Report leads with this pair of columns."** Stuck.
   - The real rows for places 3, 4 and 5 are customer and late (0.16, interval 0.0 to 0.23), customer and minutes (0.099, 0.0 to 0.20), and site and minutes_was_missing (0.068, 0.0 to 0.12).
   - I expected a Headline to be a real relationship. These intervals start at 0, and the reason only says "It is number 3 of the strongest pairs whose interval holds their estimate...".
   - Nothing in the row, the dictionary or 30's R14 says that a Headline can be this weak, or that an interval reaching 0 matters.

2. **"Headline" has two meanings.** Stuck; I looked it up in `CONTEXT.md`.
   - `CONTEXT.md:523`: "The sentence that opens a section of a Topic and states what the section found."
   - 30's Terms: "**Headline**: a pair of columns a describe Report leads with."
   - The run log entry in `CONTEXT.md` itself says "each Headline pair". The Report calls the same pairs Principal findings.

3. **`eda_helper/steps_describe_run_log.py`, row 15, site and area: "Its interval doesn't hold its estimate, so it states no finding. ... or where the measure is at its largest and the two differ by rounding."** Stuck.
   - The two columns name the same places, so this is the strongest pair in the data, yet the log says it "states no finding".
   - I could not tell which of the two causes applied. The row gives no estimate or interval, so I could not check.
   - The ticket already records the fault behind this. The wording is what a user meets.

4. **`headline_left_out` rows hold only `first` and `second`** (`actions.py:949`). A reread. "A pair is stronger than one the Report leads with" made me look for how strong. I had to open the associations table.

5. **`actions.py:926`, `distribution_chosen`, `kept`: "the distribution ranked first".** A moment. "Kept" reads as "accepted as a good fit". The reason's last sentence, "which can still fit badly", fixed it.

6. **`collinearity_measured`: "Each cluster is around a column whose VIF is 10 or more, with those over 5 that overlap it."** A reread. The row doesn't give the VIFs, and nothing says what 10 means.

7. **`adjusted_graph_fitted`: "Cross-validation tried 16 penalty settings and chose this one."** A reread. "This one" is `penalty: 0.00245` in another column. The page doesn't show parameters, so there "this one" points at nothing.

8. **`column_charted`, details "on the i_mr chart".** A moment. I know this as an I-MR chart. The page shows the code name.

### Periods

9. **`actions.py:851-857`, `periods_tested`: "What a search found was tested against shuffled weeks, and kept or not."** Stuck.
   - A real row has `kind` recurring, `tested` false, **`kept` true**, `p_value` empty and `shuffles` 199. Its reason says "not tested on a held-out year, so it is exploratory only".
   - So it was kept without a test, by an action named "tested", with 199 shuffles that were never drawn.
   - 30's R8 says "`kept` says whether the test kept them", which is false for this row. Its last sentence, on `exploratory_only`, only half repairs that.

10. **30, R8: "Where `kept` is false, the rows are one Period."** Stuck.
    - This holds only for `kind` timeline. In the daily run the recurring row has `kept` false because there were under two full years, which says nothing about one Period.
    - In the planted run the timeline can be kept while another kind isn't. Copilot following R8 would give a wrong answer.

11. **`p_value` 0.005 beside "0 of 199 shuffles had a pattern at least as strong".** A reread. 0 of 199 looked like p = 0. The dictionary explains it ("the data's own order counted as one"), but 30's R8 says only "how often shuffled weeks look as clear".

12. **`period_count_chosen`: "that is the bend of the search's cost curve."** A reread. "Cost" sounded like money, and no curve is mentioned before it. The first half of the sentence was enough.

13. **Same row in the daily run: `count` 4, `runner_up` 6, `marked_by_bic` 1.** A reread. Two scores say 4 and 1, and I wondered which to trust. "For comparison only" doesn't say what a disagreement means.

14. **`lead_offered`: `gap_closed_by_columns` is -0.162.** Stuck. The dictionary (`actions.py:897`) says "the share of the gap between the two that the Predictors explain". A share can't be negative to me. Say what below 0 means.

15. **`lead_offered`: `not_passed: ["persistence_not_testable"]`.** A moment. It is a code, listed as a check "it didn't pass", when the check couldn't be made. The reason also says "Partial Lead", which neither the dictionary nor 30 defines.

16. **`lead_left_out`: "It is too small to say whether the models miss it more than overall. Not ranked: 84 Validation rows from 70 Units, under the floor of 100 rows, so it uses the model chosen best overall."** A reread. The last clause answers a different question (which model to use for the group), and periods chooses no best model.

17. **`period_change_measured`: the reason and `label` repeat a long sentence on all 24 rows.** A moment each. The reason says nothing about this change, and `p_value` and `adjusted_p_value` are both empty with no word on why.

18. **Page details: "for site = north, in the search clean-shifts-1-shift_date-staffing-site-north, by site".** A reread. It says the site three times, and the search's name is an id, not words.

### Forecast

19. **`actions.py:816`, `interval_multiples`: "how many of the method's standard errors its 80% and 95% intervals reach each way".** Stuck.
    - The real values are 0.589 for 80% and 0.599 for 95%. From Green Belt I expected about 1.28 and 1.96.
    - The two intervals are almost the same: 16.28 to 23.72, and 16.22 to 23.78. The model's own 95% interval is 7.6 to 32.4.
    - Nothing in the row, the dictionary or 30's R5 warns that so few Validation weeks (4 here) can't separate 80% from 95%.

20. **`forecast_method_kept`, series north: seasonal naive kept with an error of 2.1 against 1.24 for ETS.** A reread. The reason does explain it, and 30's R3 and W1 are the clearest text in the change. "Ljung-Box and known inputs" is a name I don't know.

21. **`mase` 0.42 for the kept seasonal naive.** A reread. MASE is described as the error over seasonal naive's own, so I expected 1 for seasonal naive. The difference is that the divisor is over "all the weeks before Confirmation". Say that seasonal naive itself need not be 1.

22. **`series_built`: the dictionary says the series is called "Other"; the log holds "Other (2 levels)".** A moment.

23. **`warning_given` repeats, for all 8 series, the STL sentence that `left_out` already holds.** A moment. I looked for a difference between them.

24. **`forecast_scored`: `inside_95` is 3 of 4, and the reason gives only the 80% count.** A moment.

### README, glossary, change notes and Copilot files

25. **`CHANGES.md:245-255`, the run log bullet.** A reread. It is now one paragraph covering all the Workflows. I lost which "it" I was in by "In periods it holds". A list by Workflow would read at once.

26. **`CONTEXT.md:627-639`.** A reread, for the same reason.

27. **`_HELD_BY_DESCRIBE` (`actions.py:183`), "how many top terms a text column has".** A moment. "Top terms" isn't explained there.

28. **`copilot/30`, R6 to R10: each rule starts with an action name and then parameter names.** A moment. It works beside pasted rows.

29. **`copilot/28`, Objective: "...explains an effects or an experiment run's rows, or, for a forecast, periods or describe run, `30-...`."** A reread. The "or" comes late, so I first thought I needed 28, 29 and 30. P28 in file 00 is clear.

## Sentences that claim more than their numbers show

- "The Report leads with this pair of columns." and "It is number 3 of the strongest pairs..." for a pair of 0.16 with an interval of 0.0 to 0.23. "Strongest" ranks; it doesn't mean strong.
- "what held that share of its misses over the Validation weeks" (`interval_multiples`), and "3 of 4 held-out weeks fell inside the 80% interval". With 4 to 6 weeks, "80%" and "95%" promise a precision the data can't give.
- "In the week of 2025-12-01, order_value is expected between 16.28 and 23.72 (80% interval)." No caution that the interval rests on 4 weeks, or that the model's own is about twice as wide.
- "The weeks show no sign of a pattern" (p = 0.365), repeated in 30's W1. A test that didn't find a pattern isn't a sign there is none. "The test didn't find a pattern" is what the number shows.
- "limits from the spread within weeks would be so narrow that many weeks fall outside them", said for every column as a fact. No number in the row shows it for that column.
- 30, R8: "Where `kept` is false, the rows are one Period." The run treats them as one; that isn't shown. The reason's own "are taken as one Period" is right.
- 30, Terms: "**Interval**: the range the data allow for a number." It gives no confidence level, so it reads as certain.
- `lead_offered`: "every model misses it measurably more than the rows overall". The row gives the two errors, but no interval or p-value behind "measurably".

These read as honest: "Whether they are real is the test's to say", "It is no finding", "which can still fit badly", and the in-sample label "so it is optimistic".

## The three stops that cost the most

1. **`periods_tested` and 30's R8 (stops 9 and 10).** A row can be `tested` false and `kept` true, and R8's "one Period" is true only for the timeline kind. This one leads to a wrong answer, not just a slow one.
2. **Headlines (stops 1 to 3).** The word has two meanings, pairs whose intervals reach 0 are "led with", and the strongest pair in the data "states no finding".
3. **`interval_multiples` and the forecast's intervals (stop 19).** 0.589 and 0.599 standard errors for 80% and 95%, with nothing to say why they are nearly equal or how far to trust them.

# Beginner reader: ticket 35, part 2 (Replay scripts of forecast, periods and describe)

**What I read.** I read the diff's docstrings, `CHANGES.md`, `CONTEXT.md`, the main README, the guide entry "The Replay script", and the new text of the scripts, packet README, Report and run log. No file under `copilot/` changed.

I also made three of the tests' runs in a scratch folder: `by site, from raw data` (forecast), `planted` (periods) and `orders` (describe). I read each script, its printout, its packet README and the Report's "Check these numbers" section. All three scripts match. I ran `forecast.py` with four newer files: one with gaps, one too old, one lacking a column and one that doesn't exist.

I did not run the full example Study. The first forecast run uses the tests' stub Report, so I did not see forecast's "Check these numbers" on a page. "Script line" below is a line of a generated script, with its source after it.

## Stops

### Printouts

1. **`eda_helper/replay_functions.py:2228` and `:2238`**, `{'part':<13}`. Describe prints `rows describedskew   1.8133235` and `rows describedaic   6741.3606`.
   - I expected a part and a number's name. I read "describedskew" as one word and looked for it in `run-log-actions.csv`.
   - "rows described" is 14 characters in a column of 13, so every number of describe's table is run together. "held-out year" is exactly 13, so by the same format periods would print `held-out yearshare_removed`. I had no run that shows that one.
   - **Stuck**, until I counted characters.

2. **Periods script lines 171-183** (`replay_script.py:642`, `replay_periods.py:119`). The comment says "Read the Periods that begin at `first_steps`, as the run's search put them". The call has `first_steps=["2024-01-01", "2024-03-04", "2024-04-08", "2025-06-16"], kept=False`. The printout says "site = south: the run took these rows as one Period."
   - Four Periods or one? I had to work out that the search proposed four and the test then rejected them. Nothing in the script says that `kept=False` means this.
   - **Stuck**.

3. **Forecast script lines 44-47** (`replay_workflows.py:48`), "how many standard errors each interval reaches". The printout gives `interval_multiples 1.1161935` for 80% and `1.2492467` for 95%.
   - A Green Belt expects 1.28 and 1.96, so I thought the script was wrong. The reason ("With few such weeks the two can be nearly equal, and far from the 1.28 and 1.96 of a normal curve") is only in `run-log-actions.csv`.
   - **Stuck**, then a lookup.

4. **Forecast printout**, `lower_80` beside `model_lower_80` (252.2 and 235.6 for one series, −0.57 and 61.9 for another).
   - Two different 80% intervals for one week. The script's opening speaks of "their intervals" and never says there are two kinds, or which one the Report gives.
   - **Stuck**, then a lookup.

5. **Periods script line 96** (`replay_script.py:643`), "work out how clear they are (`share_removed`)". The printout gives 0.606, 0.700 and 0.053.
   - Share of what, removed from what? Is 0.6 clear? The guide's bullet (`docs/guide/replay-script.md:45`) says "how clear the Periods are" and doesn't define it either. The dictionary does: how much nearer the weeks are to their own Period than to all weeks.
   - **A lookup**.

6. **Periods printout**, "Periods that begin in the weeks 1, 31 of a year, not tested." The opening (script line 18) promises "the Periods that recur each year and the groups of days of the week, with the test of each".
   - I looked for the test and for the days of the week, and found neither. Two years are too few for the test, and this run grouped no days. The list doesn't depend on what the run had.
   - The same happens at script line 28, "each Target in each Period of an accepted column", and in describe's lines 29-30 (adversarial validation, top terms of a text column). I couldn't tell from the script whether this run had any of them.
   - **A reread**.

7. **Periods printout**, `gap_closed_by_columns -0.16239138`.
   - A negative share of a gap closed. The dictionary explains it ("they explain none of it"). The script doesn't.
   - **A lookup**.

8. **Last line of the periods and describe runs**, "matches, but not everything is as it was in the run. The run doesn't say which Raw data rows clean-shifts-1 came from."
   - I read "not everything is as it was" as something having changed. Nothing had: the run never recorded those rows. The README's step 3 explains only "matches" alone, so this run can never give the answer I was told to look for.
   - **A reread**.

### Forecasting on from newer weeks

9. **Forecast script line 20** (`replay_workflows.py`), "Rows in weeks the run already read aren't read again."
   - If my run ended midweek, its last week is half counted. The other half is in my newer file, and is dropped. I expected the printout to say how many rows weren't read, or that the run's last week may be short. It says only which week was last. From the code (`replay_forecast.py`, `came_in > last_week`), nothing is printed.
   - **Stuck**: I still don't know what to do in that case.

10. **The file that couldn't be used.** With `nothere.csv` or `lack.csv` the printout says "So there is no forecast from newer weeks." About 60 lines later the last line is `matches`.
    - The README tells me to read the last line. Doing that, I would think the forecast had worked. The same happens where the file holds nothing newer.
    - **A reread**.

11. **`replay_forecast.py:129`**, "Give its path from the folder this runs in."
    - Is that the script's folder, or the one my terminal is in? The script's opening runs it from `replay`, and the README from the packet's folder, so `newer.csv` belongs in a different place for each.
    - **A moment**.

12. **Packet README and script line 15**, "with the columns the run read, written as the Raw data has them".
    - Which columns? They aren't listed there. They are in the `types` of step 4 of the script.
    - **A moment**.

### Script text

13. **Script lines 1-2 of all three** (`replay_workflows.py:112`), "Make each number of a forecast run listed below again, and compare it with the run's:" and then the single word "forecast".
    - I expected a list after the colon. The list is 23 lines lower. "listed below" seems to go with "run".
    - **A reread**.

14. **"the Data packet's table of each of these"** (`replay_workflows.py:82`), under "It makes these again".
    - "Each of these" is the list the line itself is in. I took it to mean that every item above has its own table, but the test for a pattern has none.
    - **A reread**.

15. **"matches": every number is within 1 part in 1,000,000** (script line 53 and packet README step 3).
    - Tables aren't mentioned, though a differing table also gives "doesn't match". Only the guide (`replay-script.md:104`) says so.
    - **A moment**.

16. **Periods script line 19** (`replay_workflows.py:246`), "each Lead, with how far the models miss it and overall".
    - "miss it and overall" doesn't parse. I read it as "how far the models miss it, and how far they miss all rows".
    - **A reread**.

17. **Forecast script line 148**, `shape=[None, False]`.
    - The comment says "its trend and whether that is damped", so `None` must mean no trend. I guessed that.
    - **A moment**.

18. **Describe script line 97** (`replay_script.py:662`), "Of the distributions, the one with the lowest AIC fits best."
    - The printout then gives `items` two fits, normal (AIC 3869) and Poisson (3813). If the lowest is best, why keep both? The Report says "among fits of its kind".
    - **A reread**.

### Report, guide and README

19. **"How this run decided", heading "Make the estimates again"** (`report_decided.py:190`), above "A Replay script makes numbers again".
    - These three runs have "numbers" everywhere else, so I looked for estimates.
    - **A moment**.

20. **`docs/guide/replay-script.md:46`**, "the Periods that recur each year and the days of the week that group, with the test of each".
    - "days of the week that group" reads as a broken phrase. The script's own words, "the groups of days of the week", are clear.
    - **A reread**.

21. **`docs/main-readme.md:801-804`**, "A describe run that read a capability has the same as `split_units`. A **Replay script**, the Python script that makes one model's scores again without the Toolbox, reads it."
    - I read "the same as `split_units`" as a comparison with a column I should already know. It means the column is named `split_units`. "one model's scores" is no longer the whole of it. `CHANGES.md:367` has the same fact with no reason why I would want it.
    - **A reread**.

22. **Refusal, `replay_workflows.py:133`**, "it needs {each}, which a script can't make yet: {name} doesn't hold it, so it was made after prepare".
    - It gives no next step, where its two neighbours say "Make a new run". I read this in the code and didn't trigger it.
    - **A moment**.

What read easily: the numbered steps and their reasons, "It doesn't make these again", the newer-week warnings that name each Monday, and "A Lead says where to ask people, and is no finding."

## Sentences that claim more than their numbers show

- `replay_forecast.py:309`: "If the rows are only missing, the forecast is wrong." This is a certainty with no size. One missing week of a mean, filled from its neighbours, may move it little.
- `replay_script.py:662`: "Of the distributions, the one with the lowest AIC fits best." It is only the best among those tried and of its kind, and may still fit badly.
- `replay_recipe.py:1416`, in the Report: "To check these numbers, run packet/replay/periods.py, a Replay script that makes them again". It stands on a page that also gives the timeline test's p-values and the bands, which the script doesn't make. The later "It opens by listing what it makes again and what it doesn't" softens this. In describe it follows straight after the adjusted graph, which isn't made again either.
- Packet README: "It makes each number and table listed below again, and compares it with the Report's". For periods the list includes the tests, and in my run no recurring or day-group test was made.
- `replay_script.py:655`: "every one of them misses measurably more than overall". "Measurably" stands for a p-value here, with no size beside it. The printed table does give the sizes.
- `forecast.py` printout: "Each interval reaches as many standard errors as in the run." It is true, but the new file still heads its columns `lower_80` and `lower_95`. Those multiples came from 4 Validation weeks, and the printout doesn't repeat the Report's "so it can be far off".

I found no sentence in the changed text that claims a cause.

## The three costliest stops

1. **Stop 1**: describe's printed table runs the part into the number's name ("rows describedskew"), on every row.
2. **Stops 3 and 4**: forecast prints interval multiples of 1.12 and 1.25, and two 80% intervals for the same week, and explains neither where they are read.
3. **Stop 2**: the periods script is given four Periods for a group and then says the run took it as one.

Stop 9 is close behind. It cost less reading time, but it is the one that could give someone a wrong forecast without telling them.
