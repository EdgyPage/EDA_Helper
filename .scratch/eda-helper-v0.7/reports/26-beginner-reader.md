**Beginner reader, ticket 26.** I read the diff from d282628c in `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-26`.

- **Scope:** I read only what the ticket changes. I skipped the cheat sheet and a whole Workflow notebook.
- **What I ran:** the models and segments steps, in memory, on one synthetic number Study and one yes/no Study ("two bends", 3,000 and 1,000 rows). Quoted Proposals and tables come from those runs.
- **What I only read in the code:** the rendered HTML Report page, the "not checked" warnings and the several-classes wording.
- **Paths:** relative to that worktree. I edited nothing.

## Stops

### Bins and splines: Proposals and the checks table

1. **`eda_helper/steps_explore_features.py:852-856`, stuck.** "The AUC rose by 0.05707 (interval 0.01629 to 0.09784, resampling whole Units). 5 Predictors had this check, and the interval is widened so that the chance of any false find among them stays within 5%."
   - I expected a confidence level. None is given, so I read it as 95%. It is 99.8% for bins and 99% for a spline, which only the `level` column of another table says.
   - For bins, "5 Predictors" can't explain 99.8%, because five bin counts each makes 25 tries. The Proposal never says so.

2. **`steps_explore_features.py:883-885`, stuck.** "The fewest bins win among those whose gain is above 0 this way and whose score interval overlaps the best score's interval."
   - There are now two intervals, the gain's and the score's, at different levels. "This way" points back three sentences.
   - In my run 2 bins won with a gain of 0.088, while 8 bins gained 0.135. I needed three readings to see that overlap counts as a tie and fewer bins win a tie.

3. **`steps_explore_features.py:909-910`, reread.** "The table compares negative AUC, then absolute calibration error. Lower is better for both table values."
   - This follows directly after "The AUC rose by 0.05707". I had just read that up is good, then met -0.668 and "lower is better". The sentence is old, but the new one before it makes the clash.

4. **`steps_explore_features.py:832`, reread.** "Another number of bins was chosen."
   - It sits beside rows with a larger gain than the chosen one. The table's caption (785-791) doesn't give the fewest-bins rule, so the choice looks like a mistake.

5. **`steps_explore_features.py:790-791`, reread.** "No row was tested again on rows that the choice never saw, so each is unchecked."
   - The first "row" is a line of this table and the second is data rows. "Unchecked" in a table titled "Every check of bins and splines" sounds as if the check didn't happen.

6. **`steps_explore_features.py:825`, a moment.** "The model scored no better with it."
   - `gain low` and `gain high` are blank on these rows, though a gain is given (such as -0.0070). The caption promises an interval, and nothing says one is left out when the gain is 0 or less.

7. **`docs/guide/quantile-bins.md:27`, `docs/guide/number-splines.md:25` and `CHANGES.md:139-140`, stuck.** "One table for each Target lists every check"; "a new table, `table:feature-checks`".
   - I couldn't tell where to find it. The guide gives no name or place. The real id ends in the Target (`table:feature-checks-value`), while another CHANGES entry writes `-<Target>`.
   - No report module names this table, and the features part of the Report doesn't cite it.
   - The per-Predictor table is `table:feature-check-value-...`, one letter different.

8. **`docs/guide/quantile-bins.md:24-25`, reread.** "with 10 number Predictors, each of the 50 intervals is at 99.9%."
   - I had to work out 5% / 50 = 0.1%. Showing that division would remove the stop. The spline entry's 99.5% is the same.

9. **`docs/guide/quantile-bins.md:26`, reread.** "it uses the fewest bins whose score is tied with the best."
   - "Tied" reads as equal. It means that the two score intervals overlap, which only the Proposal says.

10. **`steps_explore_features.py:726-728`, reread.** "It holds one value for each store on the Training rows, so the model can't tell the two apart. Leave store out of the Predictors to check it."
    - "It" could be the number or the store. I also couldn't tell whether to do this for good or only for a trial run, or what I lose by dropping store.

11. **`steps_explore_features.py:689`, a moment.** "Which rows share a Unit isn't known, so a gain can have no interval."
    - "Can have no interval" reads as "may lack one". It means "can't have one". It also doesn't say what to set.

### Segments and Leads

12. **`eda_helper/report.py:255-261` with `report_statements.py:87-88`, stuck (read in the code, not rendered).** "... after Benjamini-Hochberg over N tests".
    - N still counts only the ledger's tests, which are the ranked Segments. The p-value is now adjusted over `groups_counted`, 94 in my run. The Report would name a smaller number than the one used, and contradict the table.

13. **`docs/guide/leads.md:42`, stuck.** "with a p-value under 0.05 once adjusted across the ranked Segments".
    - `docs/guide/segment-error-measures.md:84-86` now says "across the ranked Segments and every other group the scan scored". I couldn't tell which was right. The Leads entry looks left behind.
    - Two more passages have the same gap: the example at `segment-error-measures.md:95-96` ("over the 6 ranked site Segments") and `docs/guide/benjamini-hochberg.md:18-19`.

14. **`docs/guide/leads.md:44-46`, stuck.** "a chance near a half is missed by more than one near 0 or 1 even when it is right. So the test there takes off the share of large misses that the model's own chances expect".
    - How can a right chance be "missed"? How can chances "expect" misses? One example would settle it: a right chance of 0.5 always misses by 0.5, and a right 0.05 usually misses by 0.05.
    - The paragraph has just said the share must be above 10%. For a yes/no Target that is no longer the test.

15. **`eda_helper/segments.py:1157-1159`, stuck.** "logit (full)'s share of large misses in site in {north, harbour} and amount > 978.3 beyond the share its own chances expect, compared with its overall share."
    - It has no verb, and two comparisons in a row. "In site in" made me reread too.
    - The sentence says "compared with its overall share", but the code compares with 0 when the overall excess is below 0. Mine was -0.012, so subtracting the table's two numbers doesn't give the estimate.

16. **`eda_helper/report_explore_segments.py:221-222`, reread.** "For a yes/no Target, both are first taken less the share that the model's own chances expect."
    - "Both" could be the estimate and interval, or the two shares. "Taken less" isn't plain English. It has the same gap about 0 as stop 15.

17. **`eda_helper/segments.py:111-112`, reread.** "The adjustment counts every group the scan scored, and only the Segments kept of the tree's search."
    - The second half is hard to parse. The guide's wording is clearer: "The groups the tree looked at and didn't keep aren't counted".

18. **`docs/guide/segment-error-measures.md:32` and `:124`, reread.** "There are three measures"; "The statistic is the share less the overall share".
    - `large_miss_excess` is a fourth column for a yes/no Target and isn't in that list. The formula at line 124 is now true only of a number Target.
    - No entry says how to read a value. In my table a Segment had 22% large misses and an excess of 0.0005. I had to work out that this means "nothing wrong here".

## Sentences that claim more than their numbers show

- **`CHANGES.md:137-138`:** "The median misses most of the curves that the mean finds." The ticket's figures are 11 of 20 found by the median and 20 of 20 by the mean, so the median misses 9 of 20, which isn't most.
- **`CHANGES.md:135-136`:** "luck proposes bins in at most 5% of runs on data with no pattern, and splines the same." This is what the method aims for. The support is 200 synthetic Studies of each type (0 to 2 alarms each on the fresh seeds). It is also for each Target, not each run.
- **`steps_explore_features.py:854-856`:** "the chance of any false find among them stays within 5%." This is stated as certain, though the interval is an approximation. It covers one kind of check on one Target. Bins and splines together can reach about 10%, and the Proposal doesn't say so.
- **`docs/guide/leads.md:46`:** "a Segment is measurably worse only where its chances are wrong." A p-value under 0.05 can't promise "only". The ticket counted Leads by luck in 3 of 200 plain lines.
- **`CHANGES.md:144`:** "A Lead on a yes/no Target now needs chances that are wrong." The same certainty.
- **`CHANGES.md:131`:** "Bins are proposed only where they clearly help." "Clearly" has no size. An interval just above 0 passes, however small the gain.
- **`steps_explore_features.py:881-883` and `:897-898`:** "improved on the unbinned fit"; "improved the score". The size now follows, which is good. Neither Proposal says that no later rows have tested it. The bins guide entry does (line 50), but the spline entry doesn't.
- **An understatement, `CHANGES.md:136`:** "A weak curve can be missed where it wasn't before." The ticket measured curves holding 5% of the variance found in 5 of 20 Studies, and 20% curves on 900 and 300 rows found in 14 of 20. A reader with a small table would want those figures.

## The three costliest stops

1. **Stops 12 and 13: how many tests the adjusted p-value allows for.** The Report's "over N tests", the Leads entry and the `groups_counted` column disagree. I couldn't settle it without reading code.
2. **Stops 14, 15 and 16: the large misses "the model's own chances expect".** It is the key idea behind every yes/no Lead. It has no worked example, and the Claim's sentence is hard to parse and misstates the comparison when the overall excess is below 0.
3. **Stops 1 and 2: the bins Proposal.** The interval has no level, the five bin counts aren't mentioned, and a second interval decides the winner. I couldn't say why 2 bins beat 8.
