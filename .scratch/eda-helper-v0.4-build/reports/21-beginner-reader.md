BEGINNER READER: ticket 21 (time to event in explore), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b421, diff against 5ac89e7

How I read it: I read the diff's docstrings and wording, then ran the ticket's own churn fixture (`churned` in tests/toolbox/test_steps_explore_time_to_event.py, through a throwaway test file in my scratchpad; I changed nothing in the repo). The Report it wrote is at <scratchpad>/b421/report.html, and a text copy is report.txt in the same folder. "Report L<n>" below means a line of that report.txt. I also read the guide entries the Report links (docs/guide/kaplan-meier.md, log-rank.md, cox.md, rmst.md). I looked in CONTEXT.md once, for "naive".

STOPS

1. Report L125/L129, ranked table (built at eda_helper/steps_explore_grid.py:676-678): header "standardized measure | standardized | standardized low | standardized high", row "hazard ratio per one more monthly_spend | 1.04 | 1.036 | 1.045".
   - What I expected: a standardized effect in those columns, like Cohen's d.
   - What confused me: they hold the hazard ratio. A hazard ratio is not standardized. Then the chart's data table (Report L217 HTML) has a "standardized" column that reads "False" for both rows. I couldn't tell whether "standardized" meant a number or a yes/no.
   - Cost: stuck.

2. Report L119-125, the ranking itself. monthly_spend ranks 1st with −67.75 ("monthly_spend above 49.96 less 49.96 or under"). region ranks 2nd with 57.17 ("north less east").
   - What I expected: one size measured the same way for every Predictor.
   - What confused me: the two contrasts are built differently. One splits a number at its median; the other is the largest pair picked out of four levels. So the order depends on how each contrast was built. The ranked part's opening ("in the Target's own units where the test gives one, else by its standardized measure ... Holm's adjustment across the declared hypotheses") is the old wording and doesn't explain either. Each pair is only explained in a code docstring (steps_explore_grid.py:611-614, and the claim note at :706).
   - Cost: stuck.

3. Report L119-125, the claim's "Effect: estimate 0.5365 (95.0% interval 0.464 to 0.6203, n = 2,385; p < 0.001 ...)".
   - What I expected: the estimate the part ranks by, which is restricted mean days.
   - What confused me: "Effect: estimate" is the hazard ratio, with no name on it, while the ranking is by days. The p-value beside it is the log-rank test across all 3 degrees of freedom, not a test of north against east.
   - Cost: reread, twice.

4. Report L217, the effect-size chart's axis: "restricted mean difference to 365 days, in signup_date to churn_date's units". The caption also says "Measures in the Target's own units (signup_date to churn_date's units)".
   - What I expected: "days".
   - What confused me: the Target's name is a pair of dates, so "its units" says nothing. (The fallback is at report_explore_grid.py:212.)
   - Cost: a moment.

5. eda_helper/report_explore.py:126, shown at Report L1857: "explore fits no model of a time-to-event Target: its Predictors are read by the log-rank tests and one-term Cox models above".
   - What confused me: the same sentence says no model is fitted and names a Cox model, which is a model. The guide's cox.md:18 says "explore fits a Cox model".
   - Cost: reread.

6. Report L1843, the Collinearity part (not in this diff, but this run shows it): "the models are fitted on every Predictor (full) and on those the Decision keeps (pruned), and both are shown".
   - What confused me: no model was fitted, so I went looking for full and pruned models and found none.
   - Cost: a moment.

7. Report L20, Summary: "0 checked on the Confirmation part, the chosen models' scores, exploratory since the run chose those models itself". Also Report L17: "The Objective: What goes with each Target, and where do models miss?"
   - What confused me: the run has no models. The new opening clause ("to read the follow-up in its Segments") fixes one clause, but the next sentence still talks about models.
   - Cost: a moment.

8. Report L90: "Its Unit key is customer_id: every interval resamples whole Units."
   - What confused me: every interval in the time-to-event parts says another method. The ranking says "Wald, from the Kaplan-Meier curve's variance"; the curve bands say "log-log interval from Greenwood's variance"; the hazard ratio is a Cox Wald interval. I couldn't tell which statement held.
   - Cost: reread.

9. Report L1834-1835 and the guide.
   - The text: "The median days until half the Units had reached churn_date, by level: west, 277 days (243 to 305), east, 275 days (226 to 306), north, 535 days (471 to 613) and south, 290 days (252 to 332)." (report_explore_grid.py:466-467)
   - What confused me: each item has a comma inside it, and the items are also separated by commas, so I had to count them to pair names with numbers. The order is also not the horizon sentences' order (north first), so the two sentences can't be read side by side.
   - Cost: reread.

10. The event words: "reached churn_date" (Report L140, L1834, L1869-1873), built at steps_explore.py:235-238.
    - What confused me: "had reached churn_date" reads as if a calendar date arrived. I had to work out that it means "had churned".
    - "its Units went 244.4 days without it on average": I had to look back for what "it" is.
    - The duration form returns "had the event churned", so the sentences would print "hadn't had the event churned" and "had had the event churned". The docstring's own example ('after "had" or "hadn't": ... "had the event churned"') shows this. I didn't see it in this run, only in the code.
    - Cost: reread.

11. Report L1834, the horizon sentence: "At 30 days, 97% of north's Units (95 to 98) hadn't reached churn_date, against 92% (90 to 94) at west, 91% (89 to 93) at east ...".
    - What confused me: "at west" (I expected "in west"), and intervals with no % sign. Also, the every-Unit curve gets no horizon or median sentence, only a table of fractions like 0.9283, while the levels get percentages.
    - Cost: a moment.

12. Report L708, the Kaplan-Meier figure's file links: "Data packet: kaplan-meier-signup_date-to-churn_date.svg · kaplan-meier-signup_date-to-churn_date.csv · kaplan-meier-signup_date-to-churn_date.csv".
    - What confused me: the same file name appears twice. Only the href shows one is packet/graph/ and the other packet/table/.
    - Cost: a moment.

13. Report L140, the time-to-event part.
    - The text: "778 of 2,385 Units hadn't reached churn_date by the data's end and are counted until then.  Each curve steps down..."
    - What confused me: there is a double space where the empty warnings go, which made me look for a missing sentence. Also, the log-rank guide (log-rank.md:20-21) says "The Report gives its p-value beside the curves". This part has no p-value; it is only in the ranked part.
    - Cost: a moment, then I searched for the p-value.

14. Report L1863-1868, the Segments table: "kind" column "naive", and a first row "overall | overall".
    - What confused me: the new intro (report_explore_segments.py:94-97) no longer says what "naive" means; the old intro said it.
    - Cost: a lookup in CONTEXT.md (Grouping column, line 120).

15. The Confirmation part, Report L1878-1890.
    - What confused me: the Segments are read again on the Confirmation rows, and west's restricted mean falls from 225.9 (Validation) to 194.7 (Confirmation). Nothing says what the second reading is for, or how to compare it with the first. "0 checked on the Confirmation part" adds to the confusion.
    - Cost: reread.

16. Report L1835 / docs/guide/rmst.md:10-11: "365 days, the last horizon, unless the Run file gives another."
    - What confused me: I looked for the Run file setting. I found no RMST horizon key; the code uses the fixed survival.HORIZON_DAYS[-1] (`RESTRICTED_SPAN`).
    - Cost: a lookup.

17. Report L90/L93, the target-by-part table: "days minimum ... days maximum".
    - What confused me: the days followed mix Units whose event was seen with censored Units. The caption names both, but I had to stop and work out that these are not days to the event.
    - Cost: a moment.

18. Report L119 "monthly_spend above 49.96 less 49.96 or under", and "hazard ratio per one more monthly_spend" (steps_explore_grid.py:618, 629).
    - What confused me: "less" between two ranges reads as arithmetic; I took it for minus. "one more monthly_spend" made me stop to translate it into one more dollar.
    - Cost: reread.

19. Report L128/L1838, the Distributions part: "The quantiles of signup_date to churn_date and its measured Predictors". Report L138: "No association matrix was made for this Target."
    - What confused me: the Target has no row in the quantiles table, and the association line gives no reason.
    - Cost: a moment.

20. Report L2029-2030, the Run summary rows: "Find the Segments, groups of Units the models predict worse than the rest", and "Score the best models ... not known: chosen_fits".
    - What confused me: these describe model work this run never did.
    - Cost: a moment.

SENTENCES THAT CLAIM MORE THAN THEIR NUMBERS SHOW

- Report L90: "every interval resamples whole Units." No time-to-event interval is resampled; they are Wald, Greenwood and Cox Wald intervals.
- The region claim (Report L21 and L130; note at steps_explore_grid.py:706): "the hazard ratio (north over east) is 0.5365 (95.0% interval 0.464 to 0.6203), and the restricted mean difference to 365 days (north less east) is 57.17 days (43.27 to 71.08)".
  - The pair was picked as the extreme of four levels after seeing the data. The note says so, but the interval is the plain interval for one pair, so it looks tighter than a picked maximum earns.
  - The p-value shown with it is the 3-df omnibus test, not this pair's.
- docs/guide/log-rank.md:28-31: "The Toolbox checks this from the Schoenfeld residuals of the one-term Cox model ... and warns when the rates aren't proportional."
  - For a category Predictor, the code always sets `warning=None` (steps_explore_grid.py:607). The north-over-east hazard ratio is never checked, yet the guide says it is.
- docs/guide/cox.md:35-36: "south's customers churn at 2.0 times north's rate at any moment". "At any moment" states proportional hazards as fact; one ratio can't show that.
- docs/guide/rmst.md:10-11: "unless the Run file gives another". It promises a setting I couldn't find.
- docs/guide/log-rank.md:20-21: "The Report gives its p-value beside the curves." The time-to-event part shows no p-value.

THE THREE COSTLIEST STOPS

1. Stop 1: the hazard ratio sits in the ranked table's "standardized measure / standardized" columns, and the chart's "standardized" column reads "False".
2. Stop 2: the ranking compares a median split of monthly_spend with the largest pair picked from region's levels. The Report never explains either contrast, so the order can't be read.
3. Stop 5 with stops 6, 7 and 20: "explore fits no model" next to "one-term Cox models", plus the Collinearity, Summary and Run summary text that still talks about fitted, pruned and scored models.
