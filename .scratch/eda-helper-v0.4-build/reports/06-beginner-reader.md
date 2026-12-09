Beginner reader report, ticket 06 (comparison with the best level), its worktree, diff against 275ca95.

What a user sees in this ticket: the module docstring, the `comparison_with_best` and `BestLevelComparison` docstrings, three warnings, `SPREAD_NOTE_FOR_A_RATE` and the new guide entry docs/guide/comparison-with-the-best.md. No Workflow calls this function yet (effects, experiment and explore wire it in later tickets), so no Report sentence could be read. Steps 3 and 4 of my reading came down to running the function on synthetic levels and reading the guide entry. Like most modules, it has no `>>>` example.

## Stops

1. eda_helper/best_level.py:74-75, `def comparison_with_best(values, levels, *, better, level, ...)`. I took `level` to mean a category level, because the next argument is `levels` and the table has a `level` column. It is the confidence level. Docstring line 80, "at the confidence `level`", sorted it out only after a reread. Cost: a reread, and a likely misuse (`level="A"`).

2. eda_helper/best_level.py:47-60, the `BestLevelComparison` docstring: "`best` is the best level, None with no `better`; `reference` is the level each is compared with." I had to work out how `best` and `reference` differ (they are the same level when `better` is given). CONTEXT.md:291 lists "reference level" under Best level's _Avoid_, yet the field is named `reference` and line 57 says "comparisons with the reference". Cost: a reread plus a CONTEXT.md lookup (counted as a stop).

3. eda_helper/best_level.py:56-57: "`overall_p` reads whether the levels differ at all, over `comparisons` comparisons with the reference." The overall test is one ANOVA or chi-square, so it doesn't run "over" any comparisons. I couldn't tell whether `overall_p` is corrected for those comparisons. In my run `comparisons` was 7, which counts "Other". Cost: stuck for a while.

4. A real result I couldn't explain. I planted 7 levels with mean 10 and 3 small levels with mean 13, which were folded into "Other". The output was `best='G'` (10.07), and "Other" (13.07, difference +3.0) came out `tied_for_best=False`, reading "Steady but off target". Rows that beat the "best" by 3 points are labelled not tied for best and off target. The guide (lines 43-44) says the best is "picked among the levels named, never 'Other'", but nothing says Other's interval and reading then mean something different. Cost: stuck. A reader would take this as a bug.

5. The warning text at eda_helper/best_level.py:223-225: '9 levels folded into "Other", since at most 8 levels are shown: B, C, ...'. I ran `keep_levels=['A','Z']`, and 9 levels were folded because the list named only A, not because of the cap of 8. The reason the warning gives is wrong. Cost: a reread.

6. eda_helper/best_level.py:85: "`adjusted` is the Target after the caller's adjustment, whose spread is read the same way." Is it residuals, or adjusted fitted values? For a yes/no Target, is it still a 0/1 rate? Guide line 62-63, "the spread left after the run's adjustment", suggests residuals. Cost: a guess.

7. docs/guide/comparison-with-the-best.md:37-40: "Where the levels' spreads differ a lot, the intervals are a little too narrow for the steadier levels and a little too wide for the others." A pooled SD is larger than a steady level's own SD, so comparisons involving steady levels should come out too wide, not too narrow. As I read it, the sentence has the direction backwards. Cost: stuck working it out.

8. Guide lines 43 and 48, "The Run file can list the levels to keep." and "...in `spread_by`". Neither says which Run file key to use, or whether it is set per Target or per category. The docstring calls the argument `keep_levels`, but I can't tell whether the Run file uses that name. Cost: a guess.

9. Guide lines 45-46, "the rows' spread is set by the rate itself", and SPREAD_NOTE_FOR_A_RATE (best_level.py:40), "since a rate sets its own spread". I had to recall that a 0/1 column's SD is sqrt(p(1-p)). A Green Belt may not connect this. Cost: a moment.

10. Guide lines 62-64, "the drawn graph's adjustment set in effects, the Factors and blocks in experiment, and the Target's explanatory model in explore". I know "adjustment set" only by name, and I don't know what "explanatory model" means here. Cost: a moment (accepted on trust).

11. Guide lines 67-72, "as Cpk sets shift against Cp's spread". The analogy helps, but "Steady but off target" uses a lowercase target beside the glossary's Target (the column). I briefly read it as "off the Target column". Cost: a moment.

12. Guide lines 92-93, "tied for best exactly when its result lies within that critical value's reach of the best". "Reach" is undefined; I guessed critical value times standard error. Cost: a reread.

13. best_level.py:54 and `_readings`: "Other" also gets a reading (in my run, "Benchmark" or "Steady but off target"). A reading such as "Benchmark: the process to copy" is meaningless for a mix of levels. The docs don't say whether Other's reading should be shown or ignored. Cost: a moment.

14. The guide header says "Source checked: no". I didn't know whether that means the method itself is unverified. Cost: a moment.

15. The missing-level warning at best_level.py:210, "The levels to keep name Z, which the data doesn't hold." Reading "name" as a verb took a second pass. Cost: a moment.

## Sentences that claim more than their numbers show

- Guide line 16-17: "because the best level should also be the steadiest." This is a normative claim, given as a fact.
- Guide line 69: "**Benchmark** ... The process to copy." This implies copying it would cause the result. The guide's own line 80 says a difference outside effects or experiment is only an association.
- Guide line 70: "**Erratic best** ... Find what its good days have." This assumes a cause sits in its good days.
- Guide line 71: "**Steady but off target** ... A centering fix." This prescribes a cause and a remedy from a tie and a non-tie.
- Guide lines 18-19: "the Report points to the pair as worth investigating". This is acceptable, but it rests on "clearly different", which is only two non-overlaps.
- Guide lines 39-40: "a little too narrow ... a little too wide". "A little" is a size with no number behind it, and I think the direction is reversed (stop 7).
- Guide lines 92-93: "which is Hsu's rule for which levels could be the best", and "exactly" before it. This states equivalence with certainty. The intervals are symmetric difference ± critical value times SE, not Hsu's constrained MCB intervals, and the guide doesn't say that.
- Guide line 76: "With few rows or periods, the ties are wide, so noise isn't flagged." This is a certainty claim. It only makes noise less likely to be flagged.

## The three costliest stops

1. Stop 4: the rows in "Other" beat the best by 3 points yet read "not tied for best, Steady but off target". This is stuck, and it looks like a wrong answer.
2. Stop 1: `level` (confidence) beside `levels` (the category) and the table's `level` column. This invites a wrong call.
3. Stop 7: the pooled-spread caveat at guide lines 37-40 seems to have the direction backwards, and I couldn't resolve it from the text.
