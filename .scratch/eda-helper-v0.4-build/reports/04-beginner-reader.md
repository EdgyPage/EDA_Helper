Beginner-reader report for build ticket 04, process capability. Worktree: its worktree, diff against 275ca95.

What I read: the module and `capability_of` docstrings in eda_helper/capability.py, the refusals, the `lines` wording and the guide entry docs/guide/process-capability.md.

No Workflow or Report calls `capability_of` yet (it isn't wired into suite, explore or describe in this diff). So instead of a Report I read the wording it prints. I got it by running `capability_of` with read-only Bash calls on synthetic data in eight cases:
- normal data with dates and a shift partway through;
- an upper limit only, with a target;
- with Units;
- lognormal data with 5,000 rows;
- lognormal data with 20,000 rows and an upper limit only;
- one row per week for 104 weeks;
- the two refusals.

## Stops

1. capability.py:15-17 (module docstring), "Z.bench is the normal's distance, in standard deviations, that leaves the normal's share outside spec". I expected "Z.bench = the z-value whose one-tail area equals the total share out of spec". "The normal's distance ... that leaves the normal's share" uses "normal" twice without saying which normal or measured from where. Stuck until I read the guide and `_z_bench_of`.

2. capability.py:470-472, the printed line "Z.bench 3.096 (...): the distance, in standard deviations, beyond which a normal leaves the share the fitted normal puts outside spec." This is the same problem in the Report text: "a normal" and "the fitted normal" are two different normals and nothing says so. Reread three times; stuck.

3. capability.py:461-462 and guide line 46-47. With dates given, the printed share-outside line ends "its interval resampling rows", while every index line says "resampling whole weeks". The module docstring (line 14-15) has just told me a row-level interval "would be falsely narrow" when rows in a week move together. So why is the share's interval allowed to be row-level? It held me for a reread and then a guess: Units only, never weeks, for the share. I still don't know why.

4. capability.py:467-468, the printed line "Cp and Cpk read the spread within weeks, and these values have no date, so only Pp and Ppk show." This printed for an upper-limit-only spec, where only Ppk shows; Pp is absent. The line names an index that isn't there. A reread: I looked for a missing Pp line.

5. One row per week (104 weekly rows with dates): Cp and Cpk silently vanish. No line says why, though the ticket asks for "the line saying why" when Cp and Cpk are missing. I was stuck working out whether I had passed dates wrong.

6. capability.py:503, the printed line "The weekly I-MR chart flags 1 of 104 weeks: the process shifted during these weeks". It doesn't name the weeks, so "these weeks" points at nothing. `shifted_weeks` holds `[19527]`, which docstring line 99 calls "the Mondays (as day numbers)". Day numbers from what? I guessed days since 1970. A reread plus a guess.

7. capability.py:495, "1.33 is a benchmark many customers ask for". CONTEXT.md defines **Benchmark** as a Shift and spread reading label (line 301), and lists "benchmark" under _Avoid_ (line 440). The guide (line 74) says "a value many customers ask for" instead, so the Report and the guide word it differently. I looked the word up in CONTEXT.md. That counts as a stop, a moment.

8. capability.py:56, "# The capability index a process is commonly held to." This reads as a pass/fail bar, against the wording rule "never capable, not passed or failed". A moment.

9. capability.py:138-140, "`dates` (each row's date) gives the weeks Cp and Cpk read their spread within, and whose resampling gives each index its interval". The clause is nested, and "whose" binds to the weeks. Reread.

10. capability.py:141, "Every interval is at confidence `level`". `seed` and `level` are required, with no defaults and no `>>>` example. Is it 0.95 or 95? I guessed 0.95 from the printed "95.0% interval". A moment, but there is no example to settle it. No public docstring in the diff has a `>>>` example, so the cheat sheet plus example step had nothing to show.

11. capability.py:180, the refusal "give the limits as capability:<column>:<lower>:<upper>". I called `capability_of(values, lower=..., upper=...)` from Python, and the refusal answers in Run-file syntax I never used. A moment.

12. Guide line 35-38, "It runs for a column the Run file names in `suite.add` as `capability:<column>:<LSL>:<USL>` ... It shows in explore ... and in describe". Nothing in this diff wires it in, and grep finds no `capability:` handling in suite, explore or describe. Following the guide today would fail. Stuck: I searched for the wiring.

13. Guide line 21-23, "the pooled within-week standard deviation, over the constant c4 for its degrees of freedom plus 1". At Green Belt level I know c4 from control-chart tables, indexed by n. "Degrees of freedom plus 1" made me stop to work out that this is c4 at the pooled n. Reread. Module docstring line 10, "over c4, the control charts' subgroups", reads as if c4 *is* the subgroups. Reread.

14. capability.py:493-494, the printed line "Cp and Cpk read the normal's spread within weeks, which these values don't follow, so only the percentile method's indices show." Is it the normal shape they don't follow, or the weeks? This printed on dated data. A reread.

15. capability.py:490-492, "with no interval: its percentiles come from the fitted shape, which would be refitted on every resample." This gives a cost reason as if it made an interval impossible. I expected "no interval could be drawn" to mean impossible. A moment.

16. Guide line 56, "(over 13 values beyond each)". I had to work out 10,000 x 0.00135 = 13.5 to see why 10,000 is the threshold. A moment.

17. Printed numbers mix precision: "Ppk 1.051 (95.0% interval 0.9556 to 1.174)"; ppm "807.1 to 3,393" in one run and "800 to 3,400" in the next. A moment each.

18. Guide line 71-73. The example "0.4% of the 12,480 orders (95.0% interval 0.3% to 0.6%), 4,006 parts per million, arrived outside the 2 to 5 day spec" doesn't match what the code prints. The code prints "0.2% (95.0% interval ...) of the 5,000 values fall outside the spec limits: ... parts per million, its interval resampling rows." I compared the two to see whether there are two formats. A moment.

19. Guide line 50, "Q-Q correlation" and "0.99". I know a normal probability plot but not a correlation of one as a cut-off. A moment.

## Sentences that claim more than their numbers show

- capability.py:503 (printed): "the process shifted during these weeks, so these indices describe the past mix, not a stable process."
  - On stable simulated normal data with one row per week, this printed for "1 of 104 weeks". On stable lognormal data it printed for "1 of 31 weeks".
  - One rule-1 point is consistent with a false alarm, but the line states a shift as certain. Guide line 62-64 repeats it: "the section warns that the process shifted during these weeks".
- Printed: "0.0% (95.0% interval 0.0% to 0.0%) of the 104 values fall outside the spec limits: 0 (95.0% interval 0 to 0) parts per million".
  - Zero failures in 104 rows does not support an upper bound of 0. The rule of three gives roughly 2.9%.
  - The resampling interval collapses and reads as certainty.
- Guide line 75-76: "Cpk well above Ppk says the weeks move against each other more than the rows within a week vary."
  - Cpk/Ppk = overall SD / within SD. "Well above" shows week-to-week variation is a material part of the total. It does not show that it exceeds the variation within a week.
- Guide line 23-24: "Cp and Cpk say what the process could give if the weeks didn't move against each other". This is a counterfactual stated as fact. It holds only if the week is the right subgroup, a caveat given only at line 82-83.
- capability.py:56: "The capability index a process is commonly held to." It implies a pass/fail bar the wording elsewhere disclaims.

## The three costliest stops

1. The Z.bench definition (capability.py:470-472 printed line, and module docstring line 15-17): stuck. It's the one number in the Report I couldn't explain after reading it.
2. The shift warning (capability.py:503): stuck, then wrong.
   - It names no weeks.
   - It gives day numbers in `shifted_weeks` with no epoch.
   - It states "the process shifted" on one flagged week of stable data.
3. Cp and Cpk missing with a wrong or absent reason. Three related problems:
   - the "only Pp and Ppk show" line on a one-sided spec where only Ppk shows (capability.py:467-468);
   - no line at all when every week has one row;
   - the guide's `suite.add` / explore / describe claim (guide line 35-38), which this diff doesn't deliver.
