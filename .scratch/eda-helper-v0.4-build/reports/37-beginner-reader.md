Beginner-reader report on ticket 37's user-facing changes (worktree `.claude/worktrees/b437`, diff against 25537de)

Scope: I read the changed docstrings, Report and printout sentences, guide entries, `CONTEXT.md` entries and the `rules.json` purpose. I did not run a Workflow. Each sentence below is quoted from the source that writes it, so the actual numbers will differ.

## Stops

1. `eda_helper/rules.json:8687`: "a model should beat it by more than its interval's width."
   - I don't know whose interval this is: the baseline's, the model's, or the paired difference's. "More than the width" is also not a rule I know; I'd expect "its interval leaves out 0". I couldn't find where this is defined.
   - Cost: stuck.

2. `eda_helper/comparing.py:281` (`_median_words_of`, with `than_earlier` from line 429) builds: "misses about the same at the median than the earlier run's X (newer less earlier 0.01 days, -0.1 to 0.2)".
   - "about the same … than" is ungrammatical. "about the same at the median" also reads as if the median miss was found to match, when the interval only holds 0.
   - The other two branches read "by 0.4 days less at the median than…", which is fine.
   - Cost: a reread.

3. `docs/guide/pareto-of-standardized-effects.md:35`: "Each effect's row names the level subtracted… 'temperature, less its level hi: 4.1 percentage points (95% interval 2.3 to 5.9)'".
   - No Toolbox code writes "less its level". The new `subtracted` column is dropped from both charts' data tables (`charts_experiment.py:265` and `:345` select only term/effect/lower/upper), so I can't find where a user sees it.
   - `tests/toolbox/test_designs.py:159` shows the levels sort alphabetically, so a two-level effect can be "lo less hi". That is the reverse of the high-minus-low sign a Green Belt expects.
   - Cost: stuck.

4. `docs/guide/rmst.md:10`: "The mean number of days a Unit goes without the event up to a horizon, on average: 365 days".
   - "mean… on average" says the same thing twice, and the colon makes it read as "the horizon is 365 days on average".
   - Cost: a reread.

5. `docs/guide/rmst.md:30-32`: "the area past it is read as the curve's last share. The Toolbox warns… since that area is then read off nothing".
   - Two sentences in a row give the area past the last day two different meanings. The same "read off nothing" appears in the Report warning at `steps_explore_grid.py:815`.
   - Cost: a reread.

6. `eda_helper/steps_explore_grid.py:753`: "The two levels compared were chosen as the best and the worst by the Target's `better`, so…"
   - A Report sentence uses a code-formatted key name in backticks.
   - "best by `better`" also needs the guide to decode that fewer days is better where `better` is lower.
   - Cost: a moment.

7. `docs/guide/confidence-level.md:24`: ("99.0% interval", "99% CI") and line 33: "a claim is judged at 1.0%."
   - The ticket says levels are now written whole, and `level_words` writes "judged at 1%". The guide still shows "99.0%" and "1.0%" beside "99%".
   - Cost: a reread.

8. `docs/guide/detectable-difference.md:77-79`: "(95% CI -0.2 to 1.0 days…) … found 80.0% of the time".
   - One example mixes "95%" and "80.0%". The code does the same: `wording.py:195,199` uses `percent_text(power)`, so the alike sentence now holds "80.0%" next to "judged at 5%".
   - Cost: a moment.

9. "reference" now carries several meanings:
   - The best-level warning (`best_level.py:232`): "never named best, the reference or the most consistent". But `CONTEXT.md`'s Best level entry says "_Avoid_: … reference level".
   - Capability's 1.33 is now "a reference" (`capability.py:493`).
   - Seasonal naive is "the reference" (`forecasting.py:435`).
   - Comparison-with-the-best keeps "**Benchmark**" as a reading name.
   - Cost: a reread; this sent me to `CONTEXT.md`.

10. `eda_helper/effects_models.py:769`: "north and east are tied for best: each other one's interval reaches 0, so the data can't separate them."
    - I can't tell what "each other one's interval" is (I think it's each level's difference from the best).
    - On the same page, the clause from `wording.py:1026` ends "…than at site east, tied for best", which doesn't say what "tied for best" attaches to.
    - Cost: a reread.

11. `docs/guide/ljung-box.md:11`: "whether a series of weeks still follows itself".
    - Line 19: "up to half the weeks less one" is ambiguous: (weeks/2) − 1, or (weeks − 1)/2?
    - Line 35: "A p-value at or above 5%". Is that fixed, or does it follow the run's Confidence level? `confidence-level.md` says every judged bar follows the level, but `PATTERN_ALPHA = 0.05` is fixed.
    - Cost: a moment for the first two, a reread for the third.

12. `eda_helper/capability.py:501`: "one week past the chart's limits is a flag to look into".
    - `_shifted_weeks_of` (lines 403-414) collects flags from every signal rule, not only rule 1. One week flagged by another rule would be described wrongly as "past the chart's limits".
    - Cost: a moment, then I checked the code.

13. `CONTEXT.md` Factor entry: "A claim about a Factor says the change in the Target goes with it, read inside "Since <factor> was assigned at random", the one setting where…"
    - "read inside" a quoted phrase took two passes.
    - Cost: a reread.

14. `CONTEXT.md` Most consistent: "the smallest raw spread in its Target, its standard deviation as measured".
    - "raw" as opposed to what? Transformed? Per period?
    - Cost: a moment.

15. `docs/guide/cox.md:48`: "churn at 2.0 times north's rate, taken over the time followed".
    - "taken over" is vague; the next clause explains it.
    - Cost: a moment.

16. `docs/guide/top-terms.md:47`: "a term passes where its log-odds ratio there is above 0, on the same side as on Training."
    - "above 0" and "on the same side" say the same thing, since only terms above 0 are listed. I also wondered whether there is no interval check.
    - Cost: a moment.

17. `eda_helper/best_level.py:232`: "it counts in the comparison but is never named best".
    - Counts how? Can "Other" make another level tied, or set the spread?
    - Cost: a moment.

## Sentences that claim more than their numbers show

- `segments_best_level.py:585`: "Every Segment by {column} tied for best, so none is named best: the data can't tell {a, b and c} apart." Each one only overlaps the best. Two non-best Segments may still differ from each other.
- `capability.py:504` (two or more flagged weeks): "the process shifted during these weeks". This is stated as certain from flags alone, even though one week now gets the softer reading.
- `wording.py:191-195` (alike clause): "Any difference is smaller than {d}, the smallest you said matters (two one-sided tests, judged at 5%…)". "Any difference is smaller" is a certainty; TOST supports it only at 5%.
- `docs/guide/ljung-box.md:12`: "A small p-value says the weeks hold a pattern a forecast can carry forward". The test shows autocorrelation, not that a forecast can use it.
- `docs/guide/top-terms.md:46-47`: "which repeats the Training finding", where the pass rule is only that the Confirmation estimate is above 0, with no interval.
- `eda_helper/comparing.py:281`: "about the same at the median", where the interval only holds 0. That is no difference shown, not sameness.
- `eda_helper/steps_explore_grid.py:772`: "so their difference is the largest among the levels". This is true by construction, but nothing warns that the comparison picked its own extremes, so its interval is optimistic.

## The three costliest stops

1. The baseline purpose, "beat it by more than its interval's width" (`rules.json:8687`): whose interval, and why that bar?
2. The `subtracted` level and the guide's "temperature, less its level hi" example (`pareto-of-standardized-effects.md:35`): no user-facing output carries it, and alphabetical order can make the sign lo − hi.
3. The paired sentence "misses about the same at the median than the earlier run's…" (`comparing.py:281`): it is ungrammatical and overstates sameness.
