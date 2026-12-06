Beginner reader on ticket 28 (the missingness profile), worktree `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b28`, diff against b5f13ec.

**What I read:** the changed docstrings in `eda_helper/missing_data.py`, `steps_prepare.py`, `steps_explore.py` and `report_*.py`, plus the new guide entry `docs/guide/missingness-and-the-target.md`. I also ran prepare and then explore on the example Study, using the end-to-end test's helpers with RESAMPLES=200. The output is in `<scratchpad>\b28run\practice\` (the folders `run-prepare-orders-1` and `run-explore-orders-1`). None of the new functions has a `>>>` example. That matches the other modules, where only `clean_dataset`, `dashboard` and `study` have them.

**What the example shows:**
- prepare's patterns table: late 996, distance_km 926, channel 389, items 200, order_value 128, then "distance_km, late" 21, and so on.
- explore makes exactly one finding: order_value against distance_km, 5.202 (−11.03 to 19.03), p 0.5871, adjusted 0.5871.
- `late` gets none, because its Predictors channel (0.8%) and items (0.4%) are both under 1%. So the yes/no sentence never appears on the example data, and I never saw it rendered.
- The finding appears twice: in the Summary and in the "Predictors ranked" section.

## Stops

1. **`eda_helper/steps_explore.py:220` `MISSINGNESS_ENTRY = "unit-resampled-interval"`**, shown in the Report as "Method: The interval that resamples whole Units, The Benjamini-Hochberg adjustment".
   - Expected: a link to the guide entry for this method.
   - What happened: the linked entry (`docs/guide/unit-resampled-interval.md`) talks about Segment errors and says nothing about missing values or a p-value read from resamples. `eda_helper/guide.html` has 0 hits for `missingness-and-the-target`. From the Report I could not reach the entry that explains this finding, so I could not do step 4 of the reading.
   - Cost: stuck.

2. **The finding's sentence: "Rows missing distance_km have a mean order_value 5.202 higher (−11.03 to 19.03) than rows that hold a value."** (from `missing_data.py:175`). The claim line under it reads "Effect: estimate 5.202 (95% CI −11.03 to 19.03); n = 40,346".
   - Expected: a verdict, given that the Summary says "a claim is judged at 5%".
   - What happened: the claim card shows no p-value and no adjusted p-value. I had to find the Test ledger row ("order_value missingness distance_km … 0.5871 0.5871 (Benjamini–Hochberg)") to learn that this is a non-finding. Then I had to work out why the adjusted value equals the raw one (BH leaves the largest p-value unchanged).
   - Cost: stuck for a while.

3. **`missing_data.py:98` `units: np.ndarray` (each row's Unit) against `missing_data.py:152` `missing_difference_sentence(difference, units: str = "")` (the Target's units, such as dollars).**
   - Expected: one meaning per name within one module.
   - What happened: `steps_explore._missingness_of` builds `units = np.arange(...)` and then, two lines later, passes `str(profile["units"])`. On the example, `profile["units"]` is empty, so the sentence reads "5.202 higher" with no unit at all.
   - Cost: a reread.

4. **`steps_prepare.py:491-492`, the caption: "each row is counted once, under every column it misses together, and a row missing none is in no set."**
   - Confusion: "once" and "under every column" read as a contradiction. The Report paragraph's "under the set of every column it misses" (`report_prepare.py:444-446`) is clearer.
   - I also had to check that the table's "distance_km 926" is not the card's count of rows missing distance_km. That count is 926 + 21 + 14 + …
   - Cost: a reread.

5. **`report_explore.py:694`: "How order_value differs on the rows missing each Predictor missing on 1% of its rows or more, against the rows that hold it"**
   - Confusion: "missing each Predictor missing" doubles back on itself, and I had to parse it twice.
   - Cost: a reread.

6. **`steps_explore.py:1118-1120`, the caption: "The adjustment counts 1 difference in order_value where a Predictor is missing too."**
   - Confusion: "too" attaches to "missing", so it reads as if another Predictor is also missing.
   - Cost: a moment.

7. **`missing_data.py:153`: "its size and interval as positive numbers in the direction it goes"**
   - Expected: positive bounds, as the docstring says.
   - What happened: the Report shows "(−11.03 to 19.03)". When the interval crosses 0 a bound is negative, so the docstring is untrue.
   - Separately, the docstring examples at lines 155-157 leave out the second sentence the function always appends: "It describes the data, not why distance_km is missing."
   - Cost: a reread.

8. **The Test ledger's method name "missingness".**
   - Expected: the name of a test, like its neighbours "welch_anova" and "games_howell".
   - What happened: "missingness" names a property, not a method, and gives no hint that it is a bootstrap difference in means.
   - Cost: a moment.

9. **`missing_data.py:6-7`: "memory holds an eighth of a byte a row for each column, never the columns themselves."**
   - Confusion: the function takes the columns as Series that are already in memory, so "never the columns themselves" puzzled me.
   - Cost: a moment.

10. **`missing_data.py:180`: "a category's as its codes, so a yes/no column, a Categorical of False and True, as 0 and 1"**
    - Confusion: why would an ordinary category become arbitrary code numbers? This only makes sense for yes/no.
    - Cost: a moment.

11. **`docs/guide/missingness-and-the-target.md:31`: "That the Units are independent of each other, though rows within a Unit need not be"**
    - Confusion: "Unit" (capitalised) stopped me, and I looked it up in `CONTEXT.md:217`. The meaning there ("followed through the Nodes of a Causal graph") is about effects, not this check.
    - Cost: a lookup.

12. **`docs/guide/missingness-and-the-target.md:60-62`: "twice the smaller share of them at or below 0 and at or above 0, each count raised by 1 so it is never 0, at most 1. It is below 1 minus the run's level about when the interval leaves 0 out"**
    - Confusion: dense, and "about when" reads as a typo for "at about the point when".
    - Cost: a reread.

13. **`docs/guide/missingness-and-the-target.md:25`: "prepare shows the step before it"**
    - Confusion: "step" is a Workflow word, but here it means an earlier look at the data.
    - Cost: a moment.

14. **`docs/guide/missingness-and-the-target.md:21`: "counts in the Target's exploratory family"**
    - Confusion: "family" I know only as a word. The Benjamini-Hochberg link helps.
    - Cost: a moment.

15. **`late` has no missingness section at all**, even though prepare showed `late` itself missing on 996 rows.
    - Expected: a line saying no Predictor of `late` is missing on 1% of rows or more.
    - What happened: there is no such line, so I could not tell "not run" from "nothing found".
    - Cost: a moment.

## Sentences that claim more than their numbers show

- The Report and Summary sentence (`missing_data.py:175`): "Rows missing distance_km have a mean order_value 5.202 higher (−11.03 to 19.03) than rows that hold a value." It states a direction ("higher") while the interval covers 0, and nothing in the claim says the data can't tell the groups apart.
- `report_explore.py:694-697`: "rows that go missing in a way that goes with the Target aren't a fair sample, so dropping or filling them changes what the rest of the run sees." It is stated as a certainty, right above a finding that shows no gap.
- `docs/guide/missingness-and-the-target.md:37`, and the same in `missing_data.py:21`: "at a million rows it rejects every time". This is a certainty with no numbers behind it.
- `docs/guide/missingness-and-the-target.md:44-45`: "An interval far from 0 says the rows missing price aren't a fair sample of the rows". "Says" claims certainty.
- `docs/guide/missingness-and-the-target.md:62`: "so the two never tell different stories". This contradicts "about when" in the same sentence.
- `docs/guide/missingness-and-the-target.md:66-67`: "A gap in the Target rules out MCAR for that Predictor". Every sample shows some gap. Only an interval that leaves 0 out is evidence against MCAR, and even that doesn't rule it out.

## The three costliest stops

1. Stop 1: the finding's guide link goes to "The interval that resamples whole Units" (`steps_explore.py:220`), and the new entry isn't in `guide.html`. The method behind the finding can't be looked up from the Report.
2. Stop 2: the sentence says "higher" with an interval of −11.03 to 19.03, and the claim card has no p-value or verdict. You have to find the Test ledger row to learn it is a non-finding.
3. Stop 3: `units` means two things in `missing_data.py`, the row Units at line 98 and the Target's units at line 152. On the example the result is "5.202 higher" with no unit.
