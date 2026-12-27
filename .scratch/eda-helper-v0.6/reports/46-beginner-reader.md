# Beginner reader: ticket 46

**What I read:** the diff against 0c1811ad in worktree v06-46. That covers `CHANGES.md`, the seven changed guide entries, and the changed captions, Report sentences and docstrings.
**What I ran:** the two changed sentence functions and `top_terms_of`, on small made inputs, to see the real wording.
**What I did not do:** run a whole Workflow or read a full Report. I also did not re-read the cheat sheet or the unchanged docstrings.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-46`.

## Stops

### Top terms

**1. `eda_helper/text_features.py:69-73`, the caption printed above every top-terms table. Stuck.**
> "log_odds, the log-odds ratio, chooses and orders the words, with its standard error. It is pulled toward 0, no difference, so that a chance difference counts for less. It doesn't say how many times."

- I expected the table to be sorted by `log_odds`. It is sorted by `log_odds` over its standard error, so the column can look out of order. "With its standard error" doesn't tell me that, and the table has no standard error column.
- "It doesn't say how many times" has no ending. How many times what?
- The guide seems to say the opposite: "each step of 0.7 doubles the odds" (`docs/guide/top-terms.md:48`).

**2. `docs/guide/top-terms.md:55-56`. Stuck.**
> "Unless a word is very common, its ratio can't pass about 1.4, even where only one level uses it."

- The sentence before says "0.43 ... which is 1.5 times", so I read 1.4 as "1.4 times". That can't be right, since 1.5 is already above it.
- It must be 1.4 on the log scale, about 4 times. With `share_ratio` now on the page, "its ratio" could also mean that one. Name `log_odds` and give the "times" value.

**3. `docs/guide/top-terms.md:42-43`. A reread.**
> "`log_odds`, with its interval, says how sure the data are of it, and chooses and orders the list."

- I expected an effect size, and was told it measures sureness. Lines 60-61 then say the order comes from the ratio over its standard error. So is sureness the ratio, the interval, or the ratio over its error?

**4. `docs/guide/top-terms.md:52-54`. A reread.**
- One word has three numbers: 4, 4.3 and 1.5. I had to work out that 4 is 8% / 2% and 4.3 is (800/9,200) / (200/9,800). The text explains neither why they differ nor which to quote. Line 58 answers that later.

**5. "endless" in the `share_ratio` column. A moment.**
- Any word only one level uses shows "endless" (both words did in my small run). The guide explains it at line 42; the caption above the table doesn't.

### Shares past the last day followed

**6. `eda_helper/steps_explore_model_time_to_event.py:192-193`, the calibration table's caption. Stuck.**
> "A share is blank past the last day followed, where the curve says nothing."

- I expected both columns to be blank there. For cox only the observed share is: `cox.md:95` says cox still gives a predicted share past Training's last day. The caption doesn't say which share, or whose last day (Training's or Validation's).

**7. `eda_helper/report_explore_models.py`, `_horizons_sentence`. A reread.** Printed for cox:
> "at 365 days, 40.0% predicted against none observed, as it is past the last day a Validation Unit was followed. A prediction inside the band is as near as these Units can show."

- "None observed" first read as 0% observed, so the model looked badly wrong. "No share observed" would stop that.
- The closing sentence speaks of a band, and at that day there is none.
- Nothing warns that the 40.0% may itself be past Training's last day. Only `cox.md:95-96` says so.

**8. Same function, for the baseline. A reread.**
> "at 365 days, none predicted, as it is past the last day a Training Unit was followed, against none observed, as it is past the last day a Validation Unit was followed."

- This is long, and it compares nothing with nothing. "No share at 365 days: neither part was followed that long" would do.

**9. `eda_helper/survival.py`, `share_at_horizon_sentence`. A moment.**
> "How many Units at south and east hadn't churned by 365 days isn't known: that is past the last day any of them was followed."

- Clear on the second read. "How many ... isn't known" is slow to parse, and the sentence before gives percentages, not counts.

**10. `docs/guide/kaplan-meier.md:54-55` against `eda_helper/steps_explore_grid.py:816-817`. A moment.**
- The guide gives an exception: a curve that has fallen to 0 keeps its 0. The table's caption says "A share is blank past the last day" with no exception, so a 0% there would look like a mistake.

### Cox

**11. `docs/guide/cox.md:90-94`. Stuck.**
> "the sum, over the days up to and including that one on which a Training Unit had the event, of the day's events over the hazard ratios of the Units followed that day."

- "That one on which" reads as one phrase, so I took it as a single day. "Over the hazard ratios" doesn't say they are added up.
- The example "where 80 of 200 do, Breslow's share is 67% and Kaplan-Meier's 60%" gives no working. 60% is easy; 67% needs e to minus 80/200, which I had to find for myself.
- It also leaves me asking which of the two is right. The text doesn't say.

**12. `docs/guide/cox.md:94`. A moment.**
> "It is not the curve that the models step's baseline model gives every Unit."

- "Baseline hazard", "reference Unit" and "baseline model" sit close together, and I had to sort out which was which.

### Harrell's C

**13. `docs/guide/concordance.md:10-12`. A reread.**
> "of every pair of Units where one had the event and the other is known to have lasted longer, the share in which the model gave that Unit the higher risk"

- "That Unit" points grammatically to the one that lasted longer, which is backwards. "The Unit that had the event" fixes it.

**14. `docs/guide/concordance.md:35-36`. A reread.**
> "A Unit that entered late is no pair with one whose event came on its entry day or before."

- "Its" could be either Unit. A two-Unit example with days would settle it.

**15. `eda_helper/survival.py`, `harrell_c` docstring. A reread.**
> "of the pairs of a Unit that had the event and a Unit followed that day that lasted longer (one last seen on that same day did)"

- "That ... that ... that" plus the bracket took two reads. The guide's bullets at lines 33-36 say it better.

**16. `docs/guide/concordance.md:54-58`. A reread.**
- "the pairs a Unit wins are the later rows with a lower risk, which a merge of halves counts" is an algorithm I don't need. I skipped it and lost nothing.

### Forecasting

**17. `docs/guide/ljung-box.md:54-57`. A reread.**
> "The p-value is the share of them, with the real series counted in, whose statistic is at least as large as the real one's, so it is never under 0.0005."

- I had to work out 1/2,000. The p in the Report is also multiplied by the number of tests (line 29), so with two tests it is never under 0.001. This sentence doesn't say it is the p-value before that.

**18. `docs/guide/ljung-box.md:51-52` against `CHANGES.md`. A reread.**
> "that curve finds a pattern in noise too often: 7 to 16 times in 100"

- `CHANGES.md` says 0.5 found one in "10% to 17%". I couldn't tell whether these are the same trial, or how many lags the 7 to 16 used. The ticket gives 7% to 13% at a fifth of the weeks, and 9.6% to 16.7% for 0.5. The guide's range may mix the two; please check it.

**19. `docs/guide/arima.md:55-57`. Stuck.**
> "It starts from a steady level, and a p-value under 5% says that the level wanders"

- "Starts from" means "its null hypothesis is", a term I know and would have understood at once. Without it, I wasn't sure which way the test ran.
- "KPSS" is never spelled out and has no entry of its own. "Wanders" isn't defined here either.

**20. `docs/guide/arima.md:57-59`. A reread.**
> "it differenced 5 to 7 in 100 with a steady level, and 13 to 21 in 100 where each week kept half of the last one's miss, and it missed 1 to 7 in 100 that wander"

- Three rates in one sentence, with "miss" and "missed" meaning different things. I couldn't tell whether 13 to 21 is an error; it is, since those series are steady too. Nor does it say what a wrong d costs me.

**21. `docs/guide/arima.md:20-22`. A moment.**
- "A test first chooses d" comes before p, d or q is explained, which happens at line 47.

### `CHANGES.md`

**22. The Cox item. A reread.**
> "left out the events of the last event day up to it"

- I needed the numbers after it to understand this. "Left out that day's own events" is plainer where the day is an event day.

**23. The ARIMA item. A moment.**
> "from 11% smaller to 5% larger, by the kind of series"

- It doesn't say which kind got worse. In the ticket it is the yearly series of 91 weeks, which a reader with yearly data would want to know.

**24. `eda_helper/best_level.py`, `_mcb_intervals` docstring. No stop.** It is private, so a user won't see it. The new limit on unequal rows is clear, but this diff puts it nowhere a user would read it.

## Sentences that claim more than their numbers show

- `docs/guide/ljung-box.md:13`: "A small p-value says the weeks hold a pattern a forecast can carry forward". A small p-value is evidence, not proof, and 5 in 100 noise series give one. `seasonal-naive.md:32-33` says this well. (Not changed by this ticket.)
- `docs/guide/arima.md:56-57`: "a p-value under 5% says that the level wanders". The next lines give false alarms of up to 21 in 100, so "is read as" would be fairer.
- `eda_helper/report_explore_models.py`: "A prediction inside the band is as near as these Units can show." It is printed even where no band exists.
- `CHANGES.md`: "its misses on the next 13 weeks were about the same: from 11% smaller to 5% larger". An 11% change is not obviously "about the same". The range is given, so this is mild.

I found no cause claimed from an association, and no "significant" without a size, in the changed text.

## The three costliest stops

1. **The top-terms caption (stop 1).** It is above every such table, it doesn't explain the order, and "It doesn't say how many times" seems to contradict the guide's "0.7 doubles the odds".
2. **"Its ratio can't pass about 1.4" (stop 2).** Straight after "1.5 times", it reads as impossible until you guess it is on the log scale.
3. **Blank and "none" shares in the calibration (stops 6 and 7).** "None observed" reads as 0%. The caption also says shares are blank past the last day, while cox still prints a predicted one with no warning in the Report.
