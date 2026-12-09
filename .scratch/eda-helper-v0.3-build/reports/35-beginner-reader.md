Beginner-reader report for ticket 35 (conformal intervals in explore). Worktree: <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b335, diff against 51b9031.

What I read: the diff to eda_helper/report_explore_confirmation.py, steps_explore_confirmation.py and steps_explore_models.py; conformal.coverage_by_segment, which writes the sentences and warnings the Report shows; docs/guide/conformal-prediction-intervals.md and docs/guide/prediction-sets.md. I also ran explore on the example Study the same way test_report_explore's `example` fixture does, using a script in my scratchpad. Nothing in the repo was edited. I read the Report's three "Prediction interval/set coverage" sections and the packet CSVs prediction-intervals-*.csv and confirmation-coverage-*.csv.

## Stops

1. eda_helper/report_explore_confirmation.py:97 says "Its coverage target is 90.0%", but every table row (conformal.py:341) says "Covered 90.0% (89.4 to 90.6) against 90.0% promised." and the warning (conformal.py:343) says "Coverage fell below the promised share". The packet caption (steps_explore_confirmation.py:177) also says "the promised share".
   - I expected one name for one number. The intro names it "coverage target" and then the rows switch to "promised", so I checked whether these were two different shares.
   - Cost: a reread.

2. In the packet, prediction-intervals-order_value.csv has a `coverage` column of 0.9 (steps_explore_models.py:1095, `table.insert(5, "coverage", coverage)`). confirmation-coverage-order_value.csv also has a `coverage` column, but there it holds the measured share (0.900, 0.905, ...), and the target is in a column called `promised`.
   - I expected the same column name to mean the same thing in two sibling tables. Here it means the target in one and the result in the other.
   - Cost: stuck, until I opened both CSVs side by side.

3. steps_explore_models.py:1074: `value = "quantile" if number else "threshold"`. The CSV header is `quantile`, with values like 278.93 and 453.55 for order_value.
   - To a Green Belt, a "quantile" is a percentile of a distribution, so I tried to read 278.93 as a 90th percentile. The caption says it is a half width, or a widening of the fitted ends. Separately, the `quantile_ends` column is a True/False flag, not ends.
   - Cost: a reread, then the caption, then the guide's "Going further".

4. report_explore_confirmation.py:93 and :100: "with the 95.0% uncertainty interval around that share in brackets (all rows of each sampled order_id resampled together)".
   - First, the numbers are in parentheses, not square brackets.
   - Second, on the example each order_id holds one row. For late, the baseline's lower end 0.99960 is the exact binomial (Clopper-Pearson) value for n = 9,301, so nothing was resampled. The guide does say that one row per Unit gets an exact binomial interval.
   - Cost: stuck. I only worked it out from the CSV's lower end.
   - The packet caption has the same problem: steps_explore_confirmation.py:175 says "interval resampling whole Units".

5. The Report rows for late and priority read "Covered 100.0% (100.0 to 100.0) against 90.0% promised." for baseline (full).
   - "100.0 to 100.0" looks like an interval with no width. That is exactly the "no spread" case the intro says gets no interval, yet here an interval is shown.
   - Nothing says why the baseline covers everything. Its threshold is 0.21, so every class lands in every set. I had to reason that out from the CSV and the prediction-sets guide ("A set can hold ... every class").
   - Cost: stuck.

6. report_explore_confirmation.py:95: "Each model's prediction set is the range of outcomes a new row is expected to fall in". This is shown for late and priority.
   - A set of classes is not a "range". The sentence is the interval wording reused for sets.
   - Cost: a moment.

7. report_explore_confirmation.py:88: "An interval whose calibrated lower end passes its upper end is empty and holds no outcome."
   - "Passes" made me stop on what it meant (exceeds?), and nothing says how this could happen. The CQR explanation is only in the guide's "Going further", which the Report doesn't link (see 9).
   - Cost: a reread.

8. report_explore_confirmation.py:132: "Undecided: no uncertainty interval, for the reason its coverage gives."
   - "Its coverage" means the sentence in the next column, not a number. I had to work that out.
   - Cost: a reread. The example never shows this case.

9. The ticket says the Confirmation part links the guide entry, but the example Report shows no guide link beside "Evidence: table:confirmation-coverage-order_value". The Report has no guide links anywhere.
   - The cause: eda_helper/guide.html in this worktree has no "conformal-prediction-intervals" entry, so `_available_guide_links` drops the link without saying so.
   - Cost: stuck. Without the link I had no way to "how is this calibrated" from the Report.

10. The warning text is "Coverage fell below the promised share on Confirmation. The data may have drifted."
    - Nothing in the Report tells me this Split was cut by time, which is why drift is mentioned.
    - Cost: a moment.

11. steps_explore_models.py:930 (the caption of the prediction-intervals table): "The Target is skewed, but its two quantile fits on the Training rows didn't converge, so each interval widens the model's own prediction."
    - "Widens the model's own prediction" means the prediction plus or minus a half width from absolute misses, but I had to guess that. "Quantile fits" is not defined anywhere near it.
    - Cost: a reread.

12. Segment tables
    - order_value's Segment table has 23 models × 6 sites = 138 rows, folded behind "Prediction interval coverage in each Segment: open to read".
    - priority's 30 rows are shown open.
    - Nothing points to the chosen model's rows, so finding the model I care about means scanning.
    - Cost: a moment.

13. The guide (conformal-prediction-intervals.md:51) says "88.7% covered with a confidence interval from 88.3% to 89.1%". The Report calls the same thing an "uncertainty interval" and says it is "not a coefficient's confidence interval". The scores just above say "95.0% interval".
    - That is three names for intervals in one part, which made me reread.
    - Cost: a reread.

## Sentences that claim more than their numbers show

- conformal.py:343–345, shown in the Report: "Coverage fell below the promised share on Confirmation. The data may have drifted."
  - It points at drift as a cause and gives no size.
  - On the example it fires for logit (with interactions), All rows: "Covered 89.2% (88.6 to 89.9) against 90.0% promised." Its upper end is 0.1 point short.
  - It also fires across many site rows. For order_value alone, 23 models × 7 rows = 161 checks are each made at 95%, so some warnings are expected by chance. Nothing says so.
- report_explore_confirmation.py:95: "Each model's prediction interval is the range of outcomes a new row is expected to fall in".
  - It reads as a statement about each row. The interval holds about 90% of rows' outcomes, and the guide's "What it can't tell you" says it says nothing about any one row.
- report_explore_confirmation.py:100 together with :93: "(all rows of each sampled order_id resampled together)".
  - It names a resampling the numbers didn't use: on the example every interval is the exact binomial one.
- steps_explore_confirmation.py:175: "with its 95.0% interval resampling whole Units".
  - Same problem, in the packet caption.

## The three costliest stops

1. Stop 2 (with 1): `coverage` means the target in prediction-intervals-*.csv and the measured share in confirmation-coverage-*.csv, and the Report calls the target both "coverage target" and "promised".
2. Stop 4 (with 5): the interval is said to resample whole order_ids, but it is the exact binomial one. Combined with "100.0% (100.0 to 100.0)" for the baseline, I couldn't tell how the interval was made or why the baseline covers everything.
3. Stop 9: the guide link is missing from the coverage section in the example Report, so the empty-interval, CQR and Mondrian sentences have nowhere to send the reader.

Files:
- <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b335/eda_helper/report_explore_confirmation.py
- <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b335/eda_helper/steps_explore_models.py
- <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b335/eda_helper/steps_explore_confirmation.py
- <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b335/eda_helper/conformal.py
- <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b335/docs/guide/conformal-prediction-intervals.md
- The example Report I read: <scratchpad>/b335/report.html
