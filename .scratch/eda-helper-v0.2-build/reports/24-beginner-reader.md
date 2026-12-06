Beginner-reader report, build ticket 24 (one-sided tests for declared hypotheses). Worktree: <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b24, diff against 933c21b.

**What I read**
- Every changed docstring in effect_sizes.py, report.py, report_explore.py, steps_explore.py, streamed_fits.py and suite_tests.py.
- The new guide entry, docs/guide/one-and-two-sided-tests.md.
- The changed lines of copilot/02-writing-a-run-file.md.
- The real Report. I ran the explore Workflow on the example Study with the test file's four hypotheses (HYPOTHESES in tests/toolbox/test_steps_explore.py) in a temporary folder, which was deleted afterwards. I read the four primary claims, the Test ledger rows, the ranked lines, the declared ranking tables and the effect-size chart text.
- No shipped Workflow notebook declares a `direction`, so a person reading a notebook never sees any of this output. Only the tests' run does.

## Stops

1. **The chart contradicts its own method line.** Charts in the explore Report, from eda_helper/charts_findings.py:706 `words += " (no interval: rows of one Unit)"`.
   - The Report shows: "items: change from the Predictor's 25th to its 75th percentile 165.7 (no interval: rows of one Unit); n = 40,167; the slope's interval (HC3 standard error) times the spread ..., its lower end alone as the one-sided bound".
   - The same happens for "Pearson r 0.598 (no interval: rows of one Unit) ... Fisher's z, its lower end alone as the one-sided bound", and in the late chart for distance_km_log, Hedges' g and the percentile change.
   - I expected a bound, or at least the bound's line. Instead the dot says there is no interval because of "rows of one Unit", which is a reason that has nothing to do with this. Its own method text then says it has a one-sided bound. The open end reaches the chart as NaN, so the branch for "no interval because of Units" fires. The chart caption also still says "its line the 95% interval".
   - Held me: stuck. I couldn't tell which of the two statements to believe.

2. **Which way is "greater" for a category Predictor?** docs/guide/one-and-two-sided-tests.md:11-12 "that the Predictor goes with the Target higher ("greater") or lower ("less")".
   - The same gap is in eda_helper/run_file.py:18-20 "the way it says the Predictor moves the Target" and copilot/02:52-53 "`"greater"` or `"less"` only if they say up or down".
   - For a number Predictor I can work it out. For a two-level category such as site, the guide's own example is "at least $9.50 higher at the south site", but nothing tells me how to write `direction` so that it means "south higher than north".
   - The code takes the second level less the first, in the column's category order (suite_tests._level_names), and no user-facing text says so.
   - Held me: stuck. I couldn't write a correct Run file for the guide's own example.

3. **A contrary result is not flagged in the ranked line or the ledger.** The ranked line reads "2. distance_km_log: change from the Predictor's 25th to its 75th percentile 6.364 percentage points (95% upper bound 6.84, one-sided: less); Hedges' g 0.2777 (95% upper bound 0.2981, one-sided: less)". The ledger row reads "late welch_t distance_km_log ... 0.06364 (95% upper bound 0.0684, one-sided: less) 1 1 (Holm)".
   - Only the claim says "went the other way". The ranked line and the ledger show a positive estimate labelled "less" with no word on it.
   - I first thought the label was wrong. I had to open the claim to learn the estimate ran against the declaration.
   - Held me: a reread, and then cross-checking the claim.

4. **"p = 1" with nothing beside it.** The claim reads "Welch's t-test: t = 21.97, df = 12,912, p = 1, n = 38,865. Mann-Whitney's test: U = 147,415,827, p = 1".
   - A p-value of exactly 1 looks like a bug. Neither the claim nor the guide says that a one-sided p-value is near 1 when the estimate goes the other way.
   - Held me: a reread.

5. **Which comparison does the standardized effect describe?** The claim reads "the estimate went the other way from the one declared: 6.364 percentage points higher (95% upper bound 6.84 percentage points, one-sided as declared; n = 38,865); late yes less no, Hedges' g 0.2777 (95% upper bound 0.2981)".
   - The hypothesis is about late as distance rises. The Hedges' g compares distance_km_log between late yes and late no.
   - I had to work out that "less" on "late yes less no" means the same thing as "distance goes with late lower".
   - The upper bound, which sits above a positive estimate, also told me nothing useful.
   - Held me: stuck for a while.

6. **The ordered Predictor's "why" doesn't fit.** The claim reads "The hypothesis was declared "less", but the chi-square test has no one-sided form, so it is tested two-sided: priority has three or more levels, and a difference among them has no one way to go." The guide says the same at docs/guide/one-and-two-sided-tests.md:28-30.
   - priority is ordered (Low, Medium, High). "Higher priority is late less often" does have one way to go: a trend.
   - The Toolbox runs Spearman on ordered pairs elsewhere, so I expected a one-sided trend test, or a reason why not.
   - Held me: a reread, and doubting the reason.

7. **Fisher's reason is circular.** docs/guide/one-and-two-sided-tests.md:30 "and Fisher's exact test, run where an expected count is under 5, is read two-sided". The code text, suite_tests._why_no_one_sided_form, says "...and the Toolbox reads it two-sided".
   - The guide promises the claim says "so and why". For Fisher the "why" just restates "two-sided". I know Fisher's test has a one-sided form, so I wondered why it isn't used here.
   - Held me: a moment.

8. **The ledger heading says CI but some rows hold a bound.** The heading is built at eda_helper/report.py:1066 `f"Estimate ({level_words(links.level, 'CI')})"` and shows as "Estimate (95% CI)". The rows show "165.7 (95% lower bound 163.1, one-sided: greater)".
   - Under a 95% CI heading I expected two ends.
   - Held me: a moment.

9. **"Every interval here is a 95% interval" is no longer quite true.** report.py:788, shown in the Summary as "Every interval here is a 95% interval; a claim is judged at 5%."
   - The page now also holds one-sided bounds, which the guide says are the end of a 90% two-sided interval.
   - Held me: a moment.

10. **"at least ... higher" on a change.** The claim reads "change from items's 25th to its 75th percentile: at least 163.1 dollars higher (95% lower bound, one-sided as declared; n = 40,167), estimated at 165.7 dollars higher".
    - The ticket and guide promise "order_value is at least $9.50 higher at the south site". What I got is a change that is "higher", with n inside the bound's brackets and n repeated in the test sentence.
    - The guide writes "$9.50"; the Report writes "9.5 dollars".
    - Held me: a reread.

11. **The first line of one_sided_of is hard to parse.** eda_helper/effect_sizes.py:297 "`effect`, its interval made at `two_sided_level_of`, as a one-sided bound in `direction`".
    - On the cheat sheet this first line is a noun phrase with no verb. I had to reread it to learn that the caller must already have made the interval at 2L-1.
    - The first line of two_sided_level_of (line 288, "The two-sided level whose one end is the one-sided bound at confidence `level` in `direction`") also took a reread.
    - None of the five new public functions (two_sided_level_of, one_sided_of, direction_of, bound_of, bound_text), nor report.one_sided_text or streamed_fits.one_sided_coefficient, has a `>>>` example. I had nothing to check my reading against.
    - Held me: a reread each.

12. **"reads no other" — no other what?** docs/guide/one-and-two-sided-tests.md:42 "The Run file holds the direction beside the hypothesis, and the Toolbox reads no other."
    - Held me: a reread.

13. **"Source checked: no".** docs/guide/one-and-two-sided-tests.md:6.
    - I had to look this up in docs/guide/_template.md. It means the sources weren't checked, which made me trust the entry less.
    - Held me: a lookup.

14. **The guide names a function no Workflow calls.** docs/guide/one-and-two-sided-tests.md:5 "Runs as: `suite_tests.outcomes_of`, `streamed_fits.one_sided_coefficient`", and lines 31-32 "A single coefficient of a streamed model fit has its one-sided form too".
    - I went looking for where a coefficient's one-sided result appears in the Report. Nothing calls it; the ticket confirms there is no caller.
    - Held me: a moment, then a search.

15. **Copilot rules R3 and R6 pull against each other.** copilot/02:53 "Change `objective.confidence` only if asked."
    - R3 (line 45) says "Each object holds just the keys shown", and W1's `objective` doesn't show `confidence`. R6 doesn't give its form (a number such as 0.95, and its range).
    - I couldn't tell whether Copilot may write the key at all. With "each whole" section replacement, I also couldn't tell whether a set confidence would be silently dropped.
    - Held me: a reread.

16. **Copilot file 02 lost two sentences.** These were cut to fit under 9,000 characters (the file is now 8,999):
    - "The Toolbox refuses one that isn't valid, saying why."
    - "A second Target is another entry in `targets`."
    - R5's new "Each Target is one entry, listed once" says the second sentence less clearly. A reader no longer learns that an invalid Run file is refused with a reason.
    - Held me: a moment.

17. **The ledger note's wording for a yes/no Target.** The note reads "Tested one-sided, as declared: "less", that distance_km_log goes with late lower; its p-value looks that way only."
    - "late lower" for a yes/no Target means "late less often". It parses, but it's awkward.
    - Held me: a moment.

The refusal at eda_helper/steps_explore.py:573 ("...name {name} in different directions: ... Give {name} one direction in every hypothesis that names it.") read cleanly. So did the refusal in one_sided_coefficient.

## Sentences that claim more than their numbers show

- docs/guide/one-and-two-sided-tests.md:31-32: "A single coefficient of a streamed model fit has its one-sided form too, read from the same t or normal distribution as its two-sided p-value." Together with line 5's "Runs as: ... `streamed_fits.one_sided_coefficient`", this says it runs, and no Workflow calls it.
- docs/guide/one-and-two-sided-tests.md:28-30, and the claim "priority has three or more levels, and a difference among them has no one way to go". Said as a certainty. For an ordered Predictor a one-way trend exists.
- docs/guide/one-and-two-sided-tests.md:48-50: "the claim says how far the Target goes at least: "order_value is at least $9.50 higher at the south site ..."".
  - "at least" reads as a certainty, and "goes" as cause. Only the parenthesis softens it to a 95% bound.
  - The Report's version is "change from items's 25th to its 75th percentile: at least 163.1 dollars higher". "Change ... higher" reads as raising items raising order_value, though the data show only an association.
- Ledger and ranked lines: "(95% upper bound 0.0684, one-sided: less)" on a positive estimate. Labelling it "less" with nothing beside it reads as support for the declared direction, which the numbers contradict (p = 1).

## The three costliest stops

1. Stop 1: the chart says "no interval: rows of one Unit" for every one-sided effect, against its own "one-sided bound" method line. It's a wrong reason, and it's on every one-sided effect in the chart.
2. Stop 2: nothing tells a user which level "greater" refers to for a category Predictor. The guide's own "south site" example can't be declared correctly from the docs.
3. Stop 5, with stop 3: the "other way" result. The ranked line and ledger show a positive estimate labelled "less" with no flag. In the claim, the Hedges' g on "late yes less no" and an upper bound above the estimate leave the reader to work out the sign by hand.
