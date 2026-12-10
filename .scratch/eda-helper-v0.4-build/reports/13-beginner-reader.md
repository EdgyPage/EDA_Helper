Beginner reader's report on build ticket 13 (the detectable difference in Reports), the ticket's worktree, diff against bffb8b9.

Scope. I read the changed docstrings and comments in eda_helper/run_plan.py, segments_detectable.py, steps_explore_grid.py and report.py, and the guide entry docs/guide/detectable-difference.md, which the new link points to. To see the text a user gets, I ran the ticket's own test helpers from scripts in my scratchpad; I did not run a full Workflow:
- the grid claims from `detectable_grid_of`, with no stated difference, with smallest 5, with smallest 0.001, and with one declared hypothesis;
- the Segment table and its Report lines from `_site_table`;
- the Run plan Proposal's evidence from `detectable_of`.
I edited no repository files. The dashboard.html change is only regenerated data, so I didn't read it.

## Stops

1. The grid claim text (built at eda_helper/steps_explore_grid.py:198, `clauses = sentence[sentence.index(DETECTABLE_CLAUSES):]`). The text I got: "value by site: site south less north, difference in means −0.01974 days (95.0% CI −0.2214 to 0.1819); ... Units appear more than once ... these p-values may be too small and the intervals too narrow. With these rows, a difference of 0.2883 days or more would have been found 80.0% of the time; a smaller one could be missed."
   - Expected: the guide's example opens with "Not detected: ...", so I expected the claim to say that too.
   - What confused me: the slice drops "Not detected:" and "the data are consistent with any value in that interval". So the claim never says it found nothing; I had to work that out from the CI holding 0.
   - The clause also comes straight after the warning that the intervals may be too narrow. I couldn't tell whether 0.2883 inherits that problem. It does, because it is read from the same interval, so the real detectable difference is larger.
   - Cost: a reread, close to stuck on the second point.

2. The same clause on a correlation claim: "value by amount: change from amount's 25th to its 75th percentile 0.03997 days ... With these rows, a difference of 0.2419 days or more would have been found".
   - What confused me: "a difference" of what? Here the effect is a percentile contrast, not a difference between groups. I had to guess the clause means "a change of that size from the 25th to the 75th percentile".
   - Cost: a reread.

3. The power figure at smallest 0.001: "A difference of 0.001 days, the smallest you said matters, would have been found 5.0% of the time."
   - What confused me: why exactly 5.0%? Only the docstring of `intervals.power_to_find` explains it ("at a true difference of 0 the power is `judged_at` itself"). The Report gives no hint. The mirror case, "would have been found 100.0% of the time", reads as certainty.
   - Cost: a reread.

4. Declared hypotheses at Holm's level. steps_explore_grid.py `_holm_levels_of` docstring: "the run's significance level over the number of tests not yet passed".
   - What confused me: the claim text never says it was judged at Holm's level, or what level. A reader comparing two claims with the same CI sees two different detectable differences and nothing that explains why.
   - The guide (detectable-difference.md:28-33) explains it, but I only knew to look because I had read the code.
   - Cost: stuck until I read the guide.

5. One-sided declared claims (`_one_sided_figures`: "a one-sided test's at twice the two-sided level. It gets no power to find a stated difference nor the alike sentence").
   - What confused me: someone who stated `smallest_difference` gets no power sentence on a one-sided hypothesis, and nothing in the Report says it was left out or why.
   - Cost: a moment.

6. The Run plan evidence, eda_helper/run_plan.py:1349-1353. The text I got: "revenue's detectable difference, from Training's spread: its Validation rows would find a difference of 2.53 in its mean 80.0% of the time, and its smallest Segment's rows one of 6.196; a smaller one could be missed."
   - Expected: as a Green Belt I expected a difference between two groups' means.
   - What confused me: the code uses spread / sqrt(rows), which is the standard error of one mean: a shift from a known value. The sentence doesn't say "difference between what and what". I couldn't tell which test this power belongs to.
   - Other gaps in the same sentence:
     - no units;
     - no confidence level;
     - the two numbers are written to different precision (2.53 against 6.196);
     - it is figured on rows, while the sentence just before it says "Units are counted by ... unit_id", so clustering is ignored.
   - "its smallest Segment's rows" means the fewest Validation rows of any Grouping column's group, whether or not that group meets the Segment floors. A group that never gets a Segment can set this number.
   - Cost: stuck.

7. run_plan.py:176, the comment "the difference in its mean its rows would find 80% of the time". The column name `smallest_segment_detectable_difference` has the same problem as stop 6: which test, which comparison. The column carries no unit.
   - Cost: a reread.

8. The Segment mark, segments_detectable.py:45, "few rows: could only detect {number_text(value)} or more". On the test's planted sites, every site is marked, even north and south, which have plenty of rows: overall 0.2662, then north 0.8097, west 0.9566, south 0.6473, east 0.6986, few 1.023, tiny 3.49.
   - Expected: "few rows" to pick out the tiny site.
   - What confused me: under the twice-every-row rule, any Segment holding under about a quarter of the rows is marked. The fix-phase Comment says the same. When all are marked, the mark tells me nothing. The tests also had to drop the harbour site, because with it nothing was marked at all.
   - Cost: stuck. I had to work out the square-root-of-n ratio myself.

9. The Report line, segments_detectable.py:54-56. The text I got: "site = north: few rows: could only detect 0.8097 or more, a difference in its 90th-percentile error its rows would find 80.0% of the time; a smaller one could be missed."
   - What confused me:
     - two colons in a row;
     - "a difference in its 90th-percentile error": a difference from what, the overall row's error?
     - no units;
     - four significant figures (0.8097) beside a p90 error printed as 8.4.
   - Six lines that are the same apart from the number crowd the section.
   - Cost: a reread.

10. segments_detectable.py:1-4 (module docstring) and 31-33: "in a two-sided test at 5%" and "taken as a 95% one".
    - What confused me: at a run level of 90% or 99%, the Segment figures use 95% while the grid claims beside them use the run's level. Nothing on the Report says the two are made differently.
    - Cost: a moment, but only because the ticket's Comments told me. Without them I would not have noticed.

11. The Methods line from report.py:542 (`fallback=entry.replace("-", " ")`).
    - What confused me: next to linked method names, the claim shows a plain, unlinked "detectable difference". Until guide.html is rebuilt, a user has no way to reach the entry from the Report.
    - Cost: a moment, but it leaves me with nowhere to look.

12. docs/guide/detectable-difference.md:3, "Level: Black Belt". The figure now appears in every Run plan and on Segment rows, which beginners read. The entry's "When the Toolbox runs" section doesn't mention the Run plan figure or the "few rows" mark, so neither has an explanation anywhere I could find.
    - Cost: stuck, for both new places.

## Sentences that claim more than their numbers show

- Grid claims with a stated difference: "Any difference is smaller than 5 days, the smallest you said matters." This is TOST at 5% on an interval rescaled to 90%. It is written as a fact, with no level, and it sits right after a warning that the intervals may be too narrow because rows of one Unit move together.
- "A difference of 5 days, the smallest you said matters, would have been found 100.0% of the time." Rounding turns this into certainty.
- The Run plan: "its Validation rows would find a difference of 2.53 in its mean 80.0% of the time, and its smallest Segment's rows one of 6.196". It is stated as fact before any test exists, from the standard error of one mean on rows rather than Units, with no level and no comparison named.
- The Segment mark "few rows: could only detect 0.8097 or more" on north, which is not a small Segment. "Few rows" states a finding about row count that the rule doesn't measure: it only compares each Segment to every row.
- Guide, detectable-difference.md:28: "Every claim the Report says was not detected gives its detectable difference beside its interval, in every Workflow." By the ticket's own Comments, missingness claims, named tests, experiment and forecast don't carry it yet.
- Guide, detectable-difference.md:52 (the example opening "Not detected: a difference in delivery days ..."). It promises a form that explore's grid claims don't use (see stop 1).

## The three costliest stops

1. Stop 6, the Run plan detectable difference: it is unclear which comparison it is for (one mean against two), and it has no units, no level, mixed precision and rows rather than Units. It sits in the first Proposal a user reads.
2. Stop 8, the "few rows" mark: on the example every Segment is marked, the name says something the rule doesn't measure, and one large gap elsewhere can remove every mark.
3. Stop 1, together with stop 4: the not-detected clause arrives without "Not detected:", after a "too narrow" warning it inherits without saying so, and declared claims are judged at an unnamed Holm level.

Scripts I used to see the output (outside the repo):
- <scratchpad>/peek13.py
- <scratchpad>/peek13b.py
