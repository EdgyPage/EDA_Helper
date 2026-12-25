# Beginner reader: ticket 17, explore reads every Node's columns

**What I read**
- The changed docstrings, printouts, refusals, Dashboard and Run file text, `CHANGES.md`, `CONTEXT.md`, the Copilot line and the new guide entry, in worktree `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-17`.
- The Report of one linked run: the ticket's planted test Study (900 orders, bakes, sites), `analysis.explore` "eda", with `effects.outcome_time_column` null. I wrote it to scratch and deleted it.

**What I did not read or run**
- The full cheat sheet, the unchanged docstrings, a Workflow notebook and the packaged example data, since the task was this ticket's changes.
- A full run with models.
- A link with marks. I read that wording in the code only.

The main account is clear. "7 had no key, 11 had no match and 13 had a match only after the cutoff" needed no study, and the guide's worked example explains it.

## Stops

### Report, "Columns read from other datasets" (`eda_helper/report_explore_opening.py`)

1. **Line 201: "What shows that the link can be trusted: ..."** Stuck.
   - I expected proof. The paragraph ends "Finding a match doesn't show that a key is right".
   - For the sites it also says "whether its rows were known early enough can't be checked". The label promises what the text takes back, so I couldn't tell if the link had passed.
   - "What was checked about this link" would fit.

2. **`eda_helper/links.py` 791-795: "Pairing each Target row with every row that has its key, the matching row was known before the cutoff in 85.2% of the pairs where both times are there, and in 51.4% with the keys shuffled, which is what chance gives."** Stuck, about three readings.
   - "Pairs", "both times" and "keys shuffled" are not explained here.
   - I first read 85.2% as contradicting 869 of 900 (97%). One counts pairs, the other counts orders, and nothing says so.
   - The guide has one sentence on it and no worked example with the two shares.

3. **Lines 232-235: "Many rows share one, so the data holds fewer separate values of these columns than it has rows, and the intervals on them may be too narrow."** A reread, then a search.
   - The warning appears once, in this section. The ranked section shows `sites_crew_by_site` with "95% interval −1.599 to 3.108" and n = 497, and no warning there. A reader who goes straight to the ranking misses it.
   - The next section says "Its Unit key is order_id: every interval resamples whole Units", which sounds as if the problem was handled.
   - It says nothing about p-values. I had to guess that they are affected too.

4. **Line 163: "Each row reads only what was known before its cutoff: its shipped, the date that prepare split the data on, read as its outcome time since effects.outcome_time_column names none."** A reread.
   - "Cutoff", "split date" and "outcome time" are one column here, chained in one sentence. "Its shipped" doesn't read as English.
   - The warning after it is good and says what to do.

5. **`links.py`, in the evidence: "known before the cutoff: the outcome time, or an earlier time the Run file names."** A moment.
   - The page has already said which one it is, so the "or" made me go back and check.

6. **Lines 172-175: "The columns of clean-orders-1 itself have no time of their own to check."** A reread.
   - The dataset has `shipped` and `promised`, so I thought this was wrong. It means that no column says when `amount` was recorded.

7. **Line 175 on: "The Run plan's check for a Predictor that gives the Target away didn't measure the columns read from other datasets."** A reread.
   - It is important, but it is the last sentence of a paragraph about the Target's own columns.
   - It doesn't say what I should do about it.

8. **Line 223: "A matching row with no time counts as after the cutoff."** A moment.
   - I couldn't tell whether any of the 13 were such rows.

9. **"The 869 rows that could read a value read 869 distinct rows of clean-bakes-1."** A moment.
   - "Read ... read", and rows that read rows. "869 orders took their value from 869 different bakes" is what I worked out.

10. **`eda_helper/report_explore_read.py` 52: "Selected Derived sets include links-orders-1."** A reread.
    - I selected none, and the Run plan printed `"derived_sets": []`. The run made it.
    - This line is not in the diff, but linked runs now reach it.

### Run plan printout

11. **"run-plan, on value: proposes {"clean_datasets": ["clean-orders-1", "clean-bakes-1"], ...} ... Every check passed."** A reread.
    - Nothing says that `oven_temp` will be read from the bakes, by which key, or before which date. I accepted without knowing a link was involved.
    - The first word of it is in the Report, after the run.
    - A space is also missing: "modelling.Every check passed."

### Run file, Dashboard and refusals

12. **`run_file.py` 42 and `dashboard.py` 281-282: "null for the dataset's end time column, or its time column where it has no end time column."** Stuck.
    - Nothing says what makes a column the "end time column".
    - In the code, explore never passes one. It uses the date prepare split on, else the first date column. So for explore this text looks untrue, and it matters because a start time can let in values known only at the end.
    - The Report's "also holds ..." sentence (line 194) helps, but only afterwards.

13. **`run_file.py` 32: "Only explore reads it", against the refusal at `links.py` 266-267: "this works in explore and effects runs alike."** A reread.
    - The two contradict each other. The refusal's text is not in the diff.

14. **`dashboard.py` 706: "one with no times is left out", and 287: "Unticked, a dataset with no times is left out."** A reread.
    - I expected the run to go on without it. It stops: "crew can't be read. clean-sites-1 has no times, ... and it is left out."
    - The refusal has the same clash: "can't be read" and "is left out" in one message. Its fix (set `fixed` to true) is clear.

15. **`run_file.py` 35-36: "outside `objective`, use that name for it."** A reread.
    - So one column has two names, depending on the section. I must know the long name before the run that makes it.
    - The pattern is only shown by example. It isn't said that `_last` is dropped for a dataset with no times (`sites_crew_by_site`).

16. **`dashboard.py` 361: "In explore, it links the Clean datasets the run reads, and empty means the Unit key prepare used."** A moment.
    - It follows "Leave it empty for none", so empty means two things.

17. **`predictions.py` 114 and 1019: "under the name the Report gives it, with its value for each new row."** A reread.
    - It doesn't say that the value must be the last one known before the new row's own cutoff. I could easily supply today's value.
    - The guide (lines 22-23) and `CHANGES.md` leave this out too.

### Guide and change notes

18. **`docs/guide/columns-from-linked-datasets.md` 30-32: "It marks keys that do no better than shuffled ones, keys that look written two ways and keys that look used again for something else."** A reread.
    - It doesn't say what to do about a mark.

19. **Same file, line 55: "less than or equal to the left row's, and `allow_exact_matches=False` keeps only strictly earlier rows."** A moment.
    - The entry above says "before" and never says that a value recorded at the exact cutoff isn't read.

20. **`CONTEXT.md` 211-212: "row for row, such as a Period column or the columns explore read from other datasets by their Links, that is read beside it."** A reread.
    - I lost what "that is read beside it" belongs to.

## Sentences that claim more than their numbers show

- "What shows that the link can be trusted: ..." No number there shows trust.
- "That is more than shuffled keys give, as a right key would." "As a right key would" reads as a verdict. The guide says no check settles it.
- "... with the keys shuffled, which is what chance gives." This is the average of a set of shuffles, stated as a fixed value, with no range.
- "Every check passed." (Run plan printout) It says nothing of the columns read from other datasets, which the Report later says the leakage check didn't measure.
- "Its Unit key is order_id: every interval resamples whole Units." Existing text. The ranked intervals name other methods ("HC3 standard error", "Fisher's z"), and the site values repeat across Units.
- "Each distribution fitted to bakes_oven_temp_last_by_order_id by maximum likelihood, on n = 500 rows (every row, no sample drawn)". Existing text. The table under it says n = 482, because 18 are missing. Linked columns will often have missing values, so this will show more often.

In the guide entry I found no claim of cause, and no "significant" without a size.

## The three costliest stops

1. **The link's evidence (stops 1 and 2).** A label that promises trust, then two percentages I couldn't read without study, then a sentence saying they don't settle it.
2. **"End time column" (stop 12).** It is undefined, and explore doesn't appear to use one, so following the text could let in values known too late.
3. **The narrow-interval warning is far from the intervals it is about (stop 3).** The ranked `sites_crew_by_site` result has no warning beside it.
