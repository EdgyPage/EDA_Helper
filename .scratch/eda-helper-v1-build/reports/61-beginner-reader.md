# Beginner reader: ticket 61 (fix wave 3's follow-ups)

The `beginner-reader` agent (Opus), reading what ticket 61 changed that a user sees: README steps
11 and 19 to 21 and the Self-check; effects' Confirmation sentences ("consistent with the earlier
estimate", "no measurable change") and the total-effect model entry; the no-path note; effects
estimates in the Target's units; the Segment note, refusal and names in `segments.py`; Copilot
file 05's Primary; prepare's histogram link. Advisory only; it edited nothing. Its report, lightly
cleaned, then what was done about each stop.

## Stops, costliest first

1. **README step 11, "give each supplier at least 100 rows in every part, the floor the Run
   file's `split` section sets". Stuck.** The Run file of step 6 holds only `date_column` and
   `seed`; nothing said suppliers matter to the Split. Step 9's bulk accept had made `supplier` a
   column to group by (`grouping:supplier`), and `split.floors` defaults to 100 rows and 5 Units.
   Suggested: name `grouping:supplier` and `split.floors` with its default.
2. **The check-of-graph sentence: "As a check of the graph, it shows no measurable change from
   its estimate on the Training and Validation parts ... Its interval here leaves out 0, where
   the graph says it should hold 0." Stuck, then reread.** "No measurable change" read as "the
   Target didn't change", so the graph passed, and the next sentence seemed to contradict it: two
   zeros (the difference's and the estimate's) blur. Suggested: say the estimate is what shows no
   change.
3. **README step 20 and Copilot file 05: "Primary ... or is the Confirmation part's check of
   one". Reread.** The W2 reply gives Copilot both alternatives, so its answer doesn't say which
   applies. Suggested: one sentence in step 20 on what checking a hypothesis there means; W2's
   reply picks one.
4. **README step 11, paragraph order. Reread.** The Action said step 4 then step 3, but the third
   stop needs the step 5 cell; "Here it is:" read as "here is the Split"; "still keeps whole
   weeks together" has nothing to do with the floor.
5. **README step 11's fallback, "lower its floors in `split.floors`". A moment.** No example
   value.
6. **README step 19, "two checks find a reason ... so it proposes three". A moment**: which
   check gives which model? Step 21's bullet (step 5 cell before step 4) a reread.
7. **`segments.py`'s name "rows alike 2 (staff about 9, ...)". A moment**: reads like a count.
   `CLUSTER_NOTE`'s "rows like these" asks which rows. The refusal names no Run file key.
8. **`_consistency_html`, "by the same 95% interval". A moment**, until "same" meant the
   interval of the difference.
9. **`run_file.py`'s docstring** says what explore writes when `units` is left out, not effects.

Sentences that read as claiming more than their numbers: "within what chance alone gives with
this many Units in each part"; "its scores are a fair check" (step 21); "an estimate whose 95%
interval leaves out 0 suggests the graph is missing a path" (a rule with no size); "Consistent
says the two don't differ measurably" (the guide caveats it in its next clause).

What read well: the consistency sentence itself, with its numbers, "an honest improvement on
'held up'"; the guide's admissions of where the comparison runs too narrow or too wide; step 21's
reason the Confirmation part is opened once and its example reason; estimates in the Target's
units ("0.96 days"); the histogram's link to the Freedman–Diaconis entry; step 11's example
reason.

## What was done

- **1, fixed**: step 11 names `grouping:supplier` among step 9's 14 and `split.floors`, "100 rows
  unless you change it" (its Units floor is left to the rule below, since the README defines a
  Unit only at the next stop).
- **2, fixed**: "As a check of the graph, its estimate here shows no measurable change from its
  estimate on the Training and Validation parts: the two differ by ... Its own interval here
  ...". The words "no measurable change" are the user's decision, kept.
- **3, part fixed**: W2's reply now says the run's Objective declared a hypothesis on items.
  Step 20 is left as the Report's own legend words it; whether explore's model-score claim on
  the Confirmation part is Primary is ticket 56's open question for the user.
- **4, fixed**: the Action names the step 5 cell at the third stop; "It is close enough here";
  the whole-weeks clause cut.
- **5, fixed**: the fallback shows `{"rows": 70, "units": 5}`.
- **6, fixed**: step 19 says OLS's misses growing with order value gave Gamma and log-OLS, a
  few large misses gave robust regression. Step 21's order kept: rejecting must come before the
  bulk accept.
- **7, part fixed**: the names read "group 2 of rows alike (staff about 9, distance about 80)".
  The refusal is never shown to a user (explore passes only number Predictors), so it is kept.
- **8, fixed**: "by the same 95% interval of the difference".
- **9, fixed**: "left out, explore writes "in revenue's units" and effects the bare number".
- **Overclaims**: "fair check" now "no choice was made after seeing its scores". "Within what
  chance alone gives" is ticket 58's wording, kept. "Leaves out 0" is the user's definition of
  "clearly away from 0" (the fix wave's decisions); a size rule would be a new decision, left to
  the user.
