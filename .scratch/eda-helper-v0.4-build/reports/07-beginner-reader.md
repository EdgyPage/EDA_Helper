Beginner-reader report, ticket 07 (time-to-event methods), its worktree, diff against 275ca95.

Scope: the diff changes eda_helper/survival.py (its docstrings, warnings, refusal and two sentence builders) and adds five guide entries: docs/guide/kaplan-meier.md, log-rank.md, cox.md, rmst.md and concordance.md. It touches no Workflow notebook or Report and no Copilot file, so steps 3 and 4 had nothing new to read. No survival.py docstring has a `>>>` example. Most modules have none either, so I did not count that as a stop. To check two warnings I ran durations_of and the two sentence builders on a 5-row frame, read-only.

## Stops

1. eda_helper/survival.py:145-146, `"... with a zero, negative or missing time to the event left out."` Expected the count to cover only bad durations. But `has_time = time > entry` (l.140) also drops a row whose start and end both fall before `first_date`. I ran it: Unit 2 (2023-06-01 to 2023-09-01, first_date 2024-01-01, a positive 92 days) was reported as "1 row with a zero, negative or missing time ... left out". The `Durations` docstring (l.51) says the same wrong thing: "left out for a zero, negative or missing time". The guide (kaplan-meier.md:30-31) doesn't mention this case either. Stuck: the warning was wrong about my data and nothing told me why.

2. survival.py:316-317 (hazard_ratio_of), `"How many times group `against`'s hazard group `of`'s is"`, and cox.md:13, `"how many times one group's hazard another's is"`. The verb is missing, so I couldn't tell which group is the numerator. I had to read `_pair_of` and `is_of` to learn that it is hazard(of) / hazard(against). Stuck, until I read the code. It matters because a ratio read upside down flips the finding.

3. kaplan-meier.md:32, `"A Unit that started before the data's first date is counted only from that date on (delayed entry)"`, and survival.py:118-119, `"(with no `first_date`, none does)"`. The default first date is the earliest start (l.170), so by definition no Unit starts before it. Then what is "the data's first date" in the guide: a Run file date, or a column? The guide never says where it comes from. A reread, then a look at the code.

4. kaplan-meier.md:30, `"or until the date the Run file gives"`, and rmst.md:11, `"365 days, the last horizon, unless the Run file gives another"`. I went looking for the Run file key that sets a censor date or a horizon and found none in eda_helper/ (only the `censor_date=` and `horizon=` arguments). It also suggests the 30/90/365 horizons can change, but `HORIZON_DAYS` is a constant. Stuck: I couldn't find out what to write in the Run file.

5. concordance.md:31-32, `"Units that move together: the interval resamples whole Units, so rows of one Unit stay together."` Three lines earlier the same entry, and the whole Kaplan-Meier data rule, says one row per Unit is kept. If each Unit has one row, resampling Units is the same as resampling rows. Why is it listed as an assumption? And why must `concordance_of` take `units=` (survival.py:456)? A reread, still unsure.

6. rmst.md:17-18, `"the difference between two levels with its interval"`; cox.md:19, `"between two levels of a category Predictor"`. Up to 8 levels are drawn. Which two are compared: the largest pair, the best level against the rest, every pair? Neither entry says. Stuck (it may belong to a later ticket, but the entry reads as current).

7. survival.py:520-536 and kaplan-meier.md:43, the output `"At 90 days, 72% of north's customers (70 to 74) hadn't churned, against 65% (63 to 67) at south."` The bracket comes right after "customers", so I first read "(70 to 74)" as a count of customers. It has no % sign and no "95%". The guide's own examples elsewhere write "95% interval". A reread.

8. rmst.md:43-44, `"the square of the area from that day to the horizon times d over n times n less d (Greenwood's terms)"`. Two parses: d/(n(n−d)), or (d/n)·(n−d). The code (l.343) settles it as d/(n(n−d)), but the words don't. A reread, then the code.

9. cox.md:51, `"its standard error times the normal curve's reach at the confidence level"`. "Reach" is a new word, used in no other guide entry. I guessed it means the z critical value (1.96). A moment.

10. survival.py:69-73 (Curve), `"the share without the event from `time` on, a step at each event's day and starting at day 0 at 1"`. Too many clauses. A reread to see that `time` and `share` are paired step arrays. `at_horizons` (l.83) has no docstring, so the order of the tuple (share, lower, upper) is only implied. A moment.

11. survival.py:27, `# The days at which each curve's share still waiting is read.` and the module docstring's "counted as still waiting". "Waiting" is the glossary's word for censored, but "share still waiting" in the comment means the KM share without the event, and that share falls with events, not with censoring. A moment.

12. survival.py:499-502, the PH warning: `"Read the Kaplan-Meier curves and the restricted mean time to the event over the hazard ratio."` "Over" can read as "computed over". It means "in preference to". A moment.

13. survival.py:508-512, `"120 of 400 customers hadn't churned by the data's end and are counted until then."` Under a forward Split's cut, Training's censoring is at the cut, not the data's end. In the duration form, each censored row stops at its own duration. So "counted until then" isn't true for every caller. A reread.

14. survival.py:121-122 and kaplan-meier.md:27, `"one row per Unit is kept, its first"`. First in table order, or the earliest start? The code (`duplicated()`) means table order, so the result depends on sort order. A moment.

15. concordance.md:13, `"It plays the part an AUC plays for a yes/no Target."` At Green Belt level I know AUC only by name. The comparison assumes I know it. A moment.

16. survival.py:458-459, concordance_of, `"each batch of resamples measured at once as weights"`. That's how it's computed, not what I get. It also doesn't say how many resamples are drawn (2,000 at 95%, from intervals.RESAMPLES). A moment.

17. rmst.md:24-25, under "What it assumes, and how the Toolbox checks": `"where every Unit of a group left the data before day 365, the curve stops early and the area past it is read as the curve's last share."` Under that heading I expected a warning. None is described, so I don't know whether I'd be told. A moment.

18. All five entries say `Source checked: no`. Nothing tells a reader what that flag means for trusting the entry. A moment.

19. concordance.md:37-38, `"the model predicted 71% without churn and 66% were (64 to 68)"`. The subject of "were" ("without churn") is left off. A moment.

## Sentences that claim more than their numbers show

- cox.md:35-36, `"south's customers churn at 2.0 times north's rate at any moment (95% interval 1.8 to 2.2)"`. "At any moment" states proportional hazards as fact. The same entry says the ratio is a summary that the PH check may reject.
- rmst.md:31-32, `"within the first year, south's customers stayed 77 days fewer than north's before churning"`. "On average" (mean) is dropped, so it reads as every customer. "Stayed fewer ... before churning" also counts customers who never churned within the year.
- kaplan-meier.md:44-45, `"half of north's customers had churned by day 139"`. That is an estimate under censoring, stated as a counted fact.
- log-rank.md:14-15, `"A small p-value says the groups' Kaplan-Meier curves differ by more than chance alone tends to make them."` It's a "significant" with no size. The entry does point to sizes at l.35-37, but the Report gives only the p-value "beside the curves" (l.20-21).
- survival.py:499, `"The hazards may not be proportional: the Schoenfeld residuals trend with time (p = ...)"`. It names a trend from a p-value alone, with no size of the trend.

## The three costliest stops

1. survival.py:145-146 (and l.51): the "zero, negative or missing time" warning also counts rows that ended before the first date. It misreports real data.
2. survival.py:316-317 and cox.md:13: the hazard ratio's direction (`of` over `against`) can't be read from the words.
3. kaplan-meier.md:30 / rmst.md:11 / kaplan-meier.md:32: the Run file censor date, the horizon and "the data's first date" are described as settings that I couldn't find anywhere.
