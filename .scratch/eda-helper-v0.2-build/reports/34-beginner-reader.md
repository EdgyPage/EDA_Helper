# Beginner reader: ticket 34, the describe Report

Beginner-reader report for ticket 34 (`describe`'s Report)

Worktree: <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b34. I read the diff against f2a63db, which changes only `eda_helper/report_describe.py` in the Toolbox. I ran a describe run of the example Study the way the ticket's test does (confidence 0.9, `order_date` as the period column, `site` as the grouping column) into the scratchpad. I read the Report it wrote and the 15 Statistics guide entries in the Report's Methods appendix.
- Report: <scratchpad>\b34\out\study\run-describe-first-look-1\report.html (1.33 MB, 16 weekly charts, 27 Questions)
- Text dump of the Report: <scratchpad>\b34\report.txt

I edited nothing.

## Stops

Line numbers are in `eda_helper/report_describe.py` unless another file is named. "Report" means the page above.

1. **Pairs ranked across measures.** Line 241–246: "the pairs ranked by effect size: the size of that measure, whichever way it points". The ranking mixes Pearson r, Spearman rho, Cramér's V and eta in one list. The guide entries the Report itself includes say not to do that. Eta: "It isn't on the same scale as Pearson's r or Cramér's V, so don't rank it against them". Cramér's V: "V is not on the same scale as Pearson's r or eta, so don't rank them against each other". The page doesn't say how many pairs were measured either (25 columns, so about 300 pairs). **Stuck**: I can't tell whether the top 30 order means anything.

2. **What counts as a strong pair.** Lines 381–383: "A strong pair is one of the strongest pairs whose interval lies wholly on one side of 0 on both the Training and the Confirmation part". I expected "strong" to be a size threshold. It is a 90% interval missing 0, and with about 28,000 rows almost every pair passes: 24 of the 30 become Questions, including site and late (Cramér's V 0.12, then 0.088 on Confirmation). V and eta are never below 0, so "one side of 0" just means "above 0". The rule also ignores whether the pair held. Question 10, billing_date_day_of_week with order_date_days_since_first, has eta 0.19 on Training and 0.68 on Confirmation and still qualifies. Yet line 252 says a pair "held" when its Confirmation measure is "near its Training one". **Stuck.**

3. **Cluster Questions contradict the overlap part.** Line 270: "A model given all of a cluster's columns finds their effects hard to tell apart." Lines 383–384 and 443 then make each cluster a suggested Target with "the others its Predictors".
   - Question 26 asks distance_km to be predicted from distance_km_log, its own log.
   - Question 27 makes split_left_out a Target. Its Lineage says it is the Toolbox's own flag: "Whether no model is fitted or scored on the row".
   - Question 1 pairs two day-counters made from the two date columns.

   I had to work out why these were suggested at all. **Stuck.**

4. **Toolbox-made split columns treated as data.** split_left_out and split_stratum_weight are rank 2 of the top pairs, form Cluster 3, are grouped on, get weekly charts and get a Question. On Confirmation, three of their pairs show "point-biserial r no value (90% interval no value to no value)". The reason exists only in the Data packet's note column ("split_left_out holds only one value in the rows both columns have"); the page doesn't show it. I had to read the Lineage to learn what the columns are. **Stuck**, then a reread.

5. **An eta outside its own interval.** Report, pair 30: "supplier and split_stratum_weight are associated: correlation ratio eta 0.09183 (90% interval 0.1082 to 0.1267)". The estimate lies below its whole interval. The eta guide entry only says the interval "can sit a little below the sample's eta", not above it. The interval method (a percentile bootstrap) is only in the CSV. **Stuck.**

6. **Summary legend wrong for describe.** `eda_helper/report.py:795`, shown in the Report's Summary: "A Checked on Confirmation claim is a chosen model's score on the Confirmation part ... since the run chose that model itself on the Validation part." describe chooses no model. I looked up CONTEXT.md: the worktree's copy says the same thing, while dev's copy was widened (5028399) to cover "describe's strongest pairs". This shell sentence was not widened with it. **Reread, plus a CONTEXT.md lookup.**

7. **Confirmation claims you can't compare.** Line 251 onward, "The same pairs, checked on the Confirmation part". Thirty claims follow, and each still ends "Exploratory: found by ranking every pair", which is the Training sentence (`steps_describe.py:103`). Nothing marks which pairs held. I compared 30 pairs between two lists by hand. Each badge also doubles its own text: "Checked on ConfirmationChecked on Confirmation:". **Reread.**

8. **How to paste the Questions.** Lines 377–379: "copy the block's keys, targets and hypotheses, into its Run file's objective, beside a question of your own." This doesn't say how to combine two blocks: both hold `targets`, and the Run file already has `"targets": []`. "a question of your own" turns out to mean `objective.question`, which I had to look up in run.json. **Reread.**

9. **Not a fresh test, but labelled Primary.** Lines 386–388: "an explore run of the same Clean dataset isn't a fresh test of them". CONTEXT.md says a declared hypothesis is what explore reports as Primary. Pasting a block into explore on the same data would therefore label a claim this run went fishing for as Primary. The Workflow notebook's next step (`notebooks.py`, `AFTER_THE_REPORT["describe"]`) says nothing about the Questions or this caution. **Reread.**

10. **How the Target is picked.** Line 383: "its first measure or column the Target". I couldn't tell whether this means the first measure, or the first column when neither is a measure. The code (lines 418–419) prefers whichever column is a measure. **Reread.**

11. **How a cluster is formed.** The overlap part lists "Cluster 1/2/3" but never gives the rule. It lives in the `table:collinear-clusters` caption ("flagged over a VIF of 5 that overlap each..."), which the page shows only as a chip. order_value_log ("over 5") is in no cluster, and I had to guess why. The flag column says "10 or more" while the caption says "over 5 is flagged". **Reread.**

12. **Two rank-1 fits.** Line 213 writes "items fits best as the gamma family", but its table has two `aic_rank` 1 rows, gamma and poisson. items is a whole-number count. I needed the AIC guide entry ("ranks continuous fits and count fits apart") to see why the count fit isn't mentioned. **Reread, plus a guide lookup.**

13. **"Fits best" with nothing to beat.** For split_stratum_weight and both days_since_first columns, "fits best as the normal family" is the only fit possible: every other family "fits only values above zero". The Q–Q correlation is 0.82. **A moment.**

14. **Guide entries written for explore.** The Report links guide entries that describe explore, not describe:
   - k-means: "sort the Validation part's rows", "a seeded sample of at most 100,000 rows", "the chosen model's median error"
   - VIF: "starts the pruning Proposal"

   describe says Training rows, every row, no model. Line 76 links `segment-clusters`, titled "Groups of rows alike in their Predictors", but describe has no Predictors. **Reread.**

15. **Row groups have no description.** Lines 312–314 list "Group 1: 4,716 rows." with nothing about what the group is. The medians sit in a collapsed 60-row table. **A moment.**

16. **The weekly chart caption.** `steps_describe.py:524`: "items each week on the i_mr chart". `i_mr` is a code name. Some weeks are missing (2024-01-01, then 2024-01-22) and there are 60 weeks across two years; I guessed the cause is the Training/Confirmation split. Two more snags:
   - The days-since-first counters are charted against time, with 54 and 55 of 60 weeks "outside their limits".
   - "Data packet: control-chart-items.svg · control-chart-items.csv · control-chart-items.csv" lists the same CSV twice.

   **Reread.**

17. **"judged at 10%" with no tests.** Summary: "a claim is judged at 10%". The Test ledger says "The run made no test." **A moment.**

18. **Run summary sizes.** It shows "50,183 × 25", and the associations step's cost uses n_tv = 40,455 ("Training and Validation rows"). The parts say 28,915 Training rows. I couldn't tell whether describe has a Validation part. **A moment.**

19. **Smaller snags.**
   - "28 of items's 60 weeks" ("items's").
   - "how far do split_stratum_weight go with split_left_out?" (line 443: "do … go" with one column).
   - Samples lists the same distributions line 12 times.
   - "For all, the Confirmation part was opened 1 time."

   **A moment each.**

20. **Module docstring jargon.** Line 4: "between the shell's Summary and its Lineage". "Shell" is not in CONTEXT.md, so I counted this as a lookup stop. Line 25, "a declared hypothesis about a suggested Target", stacks two glossary words. **A moment.**

## Sentences that claim more than their numbers show

- Line 381: "A strong pair is one of the strongest pairs whose interval lies wholly on one side of 0 on both the Training and the Confirmation part". "Strong" is given to pairs as small as V 0.088, by an interval that excludes 0, not by size.
- Report, Confirmation claim: "split_left_out and split_stratum_weight are associated: point-biserial r no value (90% interval no value to no value) on 9,728 Confirmation rows." It claims an association with no number behind it. The same holds for order_date_day_of_week / split_left_out, billing_date_day_of_week / split_left_out and supplier / split_stratum_weight.
- Report, Confirmation claim: "order_date_day_of_week and split_stratum_weight are associated: correlation ratio eta 0.03204 (90% interval 0 to 0.04157)". The interval reaches 0 and the Training eta was 0.54, yet it still says "are associated". The same holds for billing_date_day_of_week / split_stratum_weight (0 to 0.03017).
- Report, every Confirmation claim: "Exploratory: found by ranking every pair". These were not found by ranking on Confirmation rows.
- Line 213, as written for split_stratum_weight, order_date_days_since_first and billing_date_days_since_first: "fits best as the normal family". Only one family could be fitted.
- Report Summary (`report.py:795`): "A Checked on Confirmation claim is a chosen model's score on the Confirmation part: a fair score". No model was chosen in describe.
- Line 422 headings, e.g. "Question 20: is late associated with site on new rows?", and the 24 Questions taken together. Every pair that merely excludes 0 becomes a ready-to-paste declared hypothesis, which explore will then call Primary.
- Weekly sentences for the day counters, e.g. "Unusual against this process's own spread: the week of …" repeated for 54 of 60 weeks of order_date_days_since_first. A counter that rises with time is called unusual week after week.

## The three costliest stops

1. **Stops 2 and 3, Questions worth asking.** "Strong pair" means an interval missing 0, not a size and not "held", so 24 of 30 pairs qualify. The cluster Questions put a cluster's overlapping columns together as Predictors, which the part above says a model can't separate, and they include a column's own log and the Toolbox's split flag.
2. **Stop 1, the ranking.** r, rho, V and eta are ranked together by "effect size", while the eta and V guide entries in the same Report say not to rank them against each other.
3. **Stop 4, the split columns.** split_left_out and split_stratum_weight are described as data across every part, and their Confirmation claims read "no value … are associated" with the reason hidden in the CSV. Together with stops 6 and 7, I couldn't tell which Confirmation checks held.
