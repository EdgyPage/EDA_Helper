Beginner-reader report on build ticket 02 (its worktree, diff against 73cb3a4)

One note first: the relayed user request was "How many workers are going right now?". This read-only review can't answer that. I can't see the workflow's worker count.

Scope: what a user sees in this diff is limited to 18 new module docstrings and constant comments, two new docstring lines in segments.py, and five new or changed CONTEXT.md entries. All three readings' `columns_of` and `report_lines_of` return nothing, and no Workflow calls `reading_lines_of` yet. So no Report sentence, printout, refusal, notebook or Statistics guide entry changes, and a Workflow run would show nothing new. I read the diff text and did not run a notebook. Nothing was edited.

## Stops

1. CONTEXT.md, Split entry: "A run reads the Clean dataset through its Split, except in an experiment or forecast run."
   - Confusion: "forecast" has no glossary entry, and the Workflow entry right above lists only "prepare, explore, effects, periods, describe or experiment". Yet eda_helper/report_forecast.py says "The forecast Workflow's Report" and steps_forecast.py says "The forecast Workflow's steps". So I couldn't tell whether forecast is a Workflow or not.
   - Cost: stuck. I counted this as a CONTEXT.md stop.

2. eda_helper/segments_detectable.py:11-13: "# The z for a 95% interval, `intervals.normal_reach_of(0.95)`: the Answers fix the ratio 2.80 / 1.96, which turns a claim's 95% half-width into its detectable difference."
   - Confusion: "the Answers" is planning language. It's not in CONTEXT.md, and a user has no idea what it refers to.
   - The comment hard-codes 95%, but CONTEXT.md says every interval uses the run's Confidence level, "95% unless the Objective sets another". I couldn't tell whether this reading ignores a 90% run.
   - I could follow the 1.96 + 0.84 line (line 9). Getting from a half-width to the detectable difference took working out.
   - Cost: stuck.

3. CONTEXT.md, experiment entry: "Every row answers the declared hypotheses once, with no Split; anything not declared, such as another interaction or a Segment, is exploratory."
   - Confusion: "every row answers ... once" reads strangely. I guessed it means all rows are used in a single test, with no Training, Validation or Confirmation parts.
   - "built from explore's and effects' steps" also left me guessing which steps.
   - Cost: a reread, plus a CONTEXT.md lookup for "Declared hypothesis".

4. eda_helper/segments_detectable.py:1-3: "a flag on a Segment whose detectable difference is past twice the every-row one."
   - Confusion: I guessed "the every-row one" means the detectable difference computed on all rows. "Past" for "greater than" also slowed me.
   - Cost: a reread.

5. CONTEXT.md, Most consistent entry: "The level of a category with the smallest spread in its Target, such as its standard deviation, with an interval at the run's Confidence level. A level whose interval overlaps the smallest's is tied for most consistent."
   - Confusion: "such as" leaves open which spread measure is actually used.
   - Best level's tie rule is "the comparison can't tell from it", while this one is "intervals overlap". I stopped to ask whether these are the same test. They aren't: overlap is the looser of the two.
   - Cost: a reread.

6. eda_helper/best_level.py:5-6: "LEVELS_SHOWN = 8" and "LEVELS_KEPT = LEVELS_SHOWN - 1"
   - Confusion: KEPT has no comment. I had to work out that it's 7 named levels plus "Other".
   - survival.py's KAPLAN_MEIER_LEVELS = 8 then looked like the same number under a different name.
   - Cost: a moment.

7. eda_helper/segments.py:80-82: "# The readings of each Segment beyond its error measures, each its own module: the detectable difference, the best level and time to event."
   - Confusion: "reading" as a kind of thing isn't defined. CONTEXT.md only has "Shift and spread reading", which is something else.
   - Cost: a moment.

8. eda_helper/forecasting.py:7-10: "# The largest ARIMA orders searched: autoregressive, moving average and differencing." followed by MOST_P, MOST_Q, MOST_D
   - Confusion: the usual order is (p, d, q), so this order made me reread. "Fourier pairs that carry a yearly season" (line 11) needed a lookup. Both are past Green Belt level.
   - Cost: a reread and a lookup.

9. eda_helper/designs.py:1-7
   - Lines quoted: "the sample ratio check", "SRM_P_VALUE", "A standardized difference before treatment above this".
   - Confusion: the acronym SRM is never spelled out next to "sample ratio check". "Standardized difference" is past Green Belt and is not in the guide or the glossary.
   - Cost: a lookup.

10. eda_helper/capability.py:4-7: "The percentile method needs at least this many values" (10_000) and "A normal Q-Q plot's correlation at or above this reads the measure as near enough normal."
    - Confusion: I know Cpk and Ppk. Q-Q correlation as a normality test was new to me, and 10,000 values seemed high with no reason given.
    - Cost: a moment.

11. eda_helper/text_features.py:1-2: "its terms, each term's rows by level, and TF-IDF components"
    - Confusion: "each term's rows by level" needed a reread. TF-IDF needed a lookup.
    - Cost: a reread and a lookup.

12. eda_helper/locations.py:10: "# Two places this close, in kilometres, are checked as the same place."
    - Confusion: checked by what, and with what result: merged, or just flagged?
    - Cost: a moment.

13. eda_helper/survival.py:1 together with CONTEXT.md's Time to event entry, which says "_Avoid_: survival time"
    - Confusion: the modules are named survival and segments_survival while the glossary tells me to avoid the word. This one is minor.
    - Cost: a moment.

## Sentences that claim more than their numbers show

- designs.py:4: "A sample ratio check's p-value below this says the groups' sizes came out wrong." A p-value below 0.001 is evidence of a mismatch, not proof of one.
- designs.py:6: "...above this says the groups aren't balanced." This states a cutoff as a fact.
- CONTEXT.md, Factor: "Only a claim about a Factor may say it caused a change, since the assignment was random." It reads as permission to call any Factor difference causal. It gives no condition that the difference be clear of chance, or say how big it must be.
- segments_detectable.py:1-2: "the smallest difference each Segment's rows could show". It is really the difference detectable with 80% power at 5%, as line 9 says. Smaller real differences could still show up.
- capability.py:6: "reads the measure as near enough normal" is borderline. It is a cutoff, not a check that the measure is normal.

## The three costliest stops

1. CONTEXT.md, Split entry: "except in an experiment or forecast run". "forecast" is called a Workflow in report_forecast.py and steps_forecast.py, but it's missing from the Workflow entry's list and has no glossary entry (stuck).
2. segments_detectable.py:11-13: "the Answers fix the ratio 2.80 / 1.96". The planning word "Answers" is unexplained, and a 95% interval is fixed while the run's Confidence level may differ (stuck).
3. CONTEXT.md, experiment entry: "Every row answers the declared hypotheses once, with no Split" (a reread plus a glossary lookup).
