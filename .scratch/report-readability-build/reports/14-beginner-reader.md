Beginner-reader report for ticket 14 (rrb14 worktree, diff against 3d2aa5f)

What I read: the diff's user-facing text (captions, Source lines, finding sentences, how-sure sentences, the Lead wording, prepare's scope line, the pointer in Features and pruning, and the Wilson guide entry). I also read three Reports the worktree's code wrote on the example Study. Nothing in the repo was edited. The Reports are in the scratchpad:
- describe: a new run on a copy of the cached prepare walk, at <scratchpad>/describe14/practice/run-describe-first-look-1
- explore and prepare: Reports rewritten by run.go(), "Report rebuilt; no step ran", on a copy of the cached example-explore walk, at <scratchpad>/r14/explore/practice/
- the pages as plain text: <scratchpad>/r14/{d-,e-,p-}*.txt

No changed function is on the cheat sheet: `eh.__all__` is example_study, guide, new_study, open_study and to_csv. So every stop below is in a Report or the guide.

## Stops

1. **Describe, Patterns and relationships > The strongest pairs of columns** (d-eda.txt lines 328–331; chosen in report_describe.py `_leading_pairs`).
   - Quoted: the Headline "Pearson r of distance_km and travel_minutes: 0.9913 (95% interval 0.9911 to 0.9914)", then "The 30 strongest pairs are shown in rank order, strongest first", then a first row of "order_date_days_since_first and billing_date_days_since_first … Pearson r 0.9991".
   - Expected: the Headline to be the strongest pair, or a sentence saying why the top pair is skipped.
   - Confusion: no sentence on any page, the overview included, says that a pair of two counts from one order's dates is left out of the lead. I worked out "made from the same date" only by reading the code.
   - How long: stuck.

2. **Describe overview, Principal findings** (overview.html).
   - Quoted: three of the five findings are "distance_km and travel_minutes", "distance_km and fuel_cost" and "travel_minutes and fuel_cost", all r ≥ 0.98.
   - Confusion: the same page's collinearity part already calls these three columns one cluster. Three of five Principal findings restate one fact. (The review answered this as left as designed.)
   - How long: a reread.

3. **Describe, the same pair at two precisions on one page.**
   - Quoted: the pair list reads "site and travel_minutes … 0.506 (95% interval 0.4993 to 0.5126)", while the graph's data table (d-eda.txt line 433) reads "0.506 0.499 0.513".
   - Also: "site order_value … 0.09235 (… 0.08291 to 0.102)" in the list against "0.09235 0.08291 0.10201" in the table.
   - In explore's EDA, the ranked list reads "Pearson r 0.01806 (95% CI 0.004311 to 0.03179)" and the grid table reads "0.01806 0.00431 0.03179".
   - Confusion: only the Headline pair reads the same everywhere.
   - How long: a moment each.

4. **Describe, the grid's Source line** (charts_distributions.py:1114).
   - Quoted: "drawn from 41,571 rows; 982 left out (by the pair with the fewest rows, for a missing value)".
   - Confusion: "left out by the pair" reads as the pair doing the leaving out. I had to subtract 40,589 from 41,571 to see that it means the rows missing from the pair with the fewest rows. The caption also says "n = 41,571" although the Headline pair has 40,768 rows.
   - How long: a reread.

5. **Describe, the grid's caption** (report_claims.py:387).
   - Quoted: "The section's Headline: Pearson r of distance_km and travel_minutes: 0.9913 …"
   - Confusion: two colons in one clause, and "Headline" is a term I had to look up in CONTEXT.md.
   - How long: a moment, plus a CONTEXT.md lookup.

6. **Describe, Population structure, graph:group-sizes** (report_describe.py:552–556).
   - Quoted: "1,090 rows with no value were left out. A row missing any measure is in no group."; the Source line "(missing group)"; the data table's header "level rows"; and "Every level, most rows first."
   - Confusion: one count gets three phrasings ("no value", "in no group", "missing group"), and the groups are still called "levels". "No value" of what? The next sentence answers it only by implication.
   - How long: a reread.

7. **Explore overview, the Lead finding** (report_explore_segments.py:300).
   - Quoted: "…where every model misses by more than it does on all the Validation rows, the first of the 16 Leads the Leads part lists, largest gap first: 984.3 (95% interval 766.8 to 1,829.9)."
   - Confusion 1: the colon after "largest gap first" makes 984.3 read as the gap. It is the 90th-percentile miss.
   - Confusion 2: the Leads part does not run largest gap first by any number it shows: 256.2, then 284.8, 265.1, 414.6, 430.6 (e-segments_and_leads.txt lines 800–830).
   - Confusion 3: the Leads part lists an interaction Lead ("Lead for site = north and order_date in 2024-09", line 799) before the 16, so "the first … the Leads part lists" is not the first on the page.
   - How long: stuck.

8. **Explore overview, why the Lead is not checked** (report_explore_segments.py:36).
   - Quoted: "Not checked: a Lead is found by searching the Validation rows for large misses, and the Confirmation part didn't score its Segment again."
   - Confusion 1: the Confirmation page gives the real reason, "These Segments hold no row of the Confirmation part … site = harbour and order_date in 2024-08". The finding doesn't say it.
   - Confusion 2: the second Lead (site in {harbour} and items > 4.5) was re-scored, with 792.8 against an overall 186.2. I wondered why the overview leads with the Lead it couldn't check rather than the one that held.
   - How long: stuck.

9. **The re-scored Lead's wording** (report_claims.py:343, read through the tests' planted cases).
   - Quoted: "Held up on the rows set aside for checking: 3 (95% interval 2 to 4)."
   - Confusion 1: held up against what? The sentence never names the reference, Confirmation's overall 90th-percentile miss, so I can't check the verdict.
   - Confusion 2: "Measured on the rows set aside for checking" now means "inconclusive" for a Lead. On the same overview it means "scored, with no comparison" for a model's score: one word, two meanings.
   - How long: a reread.

10. **Explore, the Leads part** (wording.py:216).
    - Quoted: "Lead that didn't pass every check, for qualitative research, not a finding: at site = harbour …"
    - Confusion 1: the opening reads as a fragment.
    - Confusion 2: the only check named, "whether the gap persisted into later data is not testable", was not run, so it did not fail. "Didn't pass" made me think a check failed.
    - How long: a reread.

11. **Explore, Feature engineering, the pointer** (report_explore_grid.py:329).
    - Quoted: "This section's graph is the association grid graph:associations-order_value in EDA's Associations part: how strongly each pair of Predictors goes together, the overlap pruning reads. It is drawn there once, not again here."
    - Confusion 1: it is plain text, not a link.
    - Confusion 2: no page is titled "EDA". The Topic index calls it "Patterns and relationships", and its part is "order_value — Associations".
    - Confusion 3: the section's own text says pruning reads the VIF, not this grid, so "the overlap pruning reads" made me reread.
    - How long: a reread.

12. **Explore, figures that draw a table of the same name** (report.py:271, `source_sentence`).
    - Quoted: "Drawn from table:associations-order_value, its file listed after the graph's own under Data packet. … Data packet: associations-order_value.svg · associations-order_value.csv · associations-order_value.csv"
    - Confusion: two links have the same file name, so "after the graph's own" doesn't tell me which is which.
    - Also: confirmation-scores-late.csv and segments-late-…csv.
    - How long: a moment.

13. **Explore, the association grid's data table and tooltip** (e-eda.txt line 267; charts_distributions.py:1236–1238).
    - Quoted: "site channel Cramér's V, bias-corrected 0.006043 0.009909 0.026562".
    - Confusion: the estimate lies below its own interval (the source CSV agrees). The new helper's docstring says it writes them "so the estimate reads inside its interval".
    - Note: this is the 20-resample walk. Six decimals ("0.026562") next to five elsewhere also caught my eye.
    - How long: stuck.

14. **Explore, Data quality, graph:prepare-check** (e-data_quality.txt lines 11–17).
    - Quoted: the title "Rows Prepare's check kept and left out", the Source line "none left out", and the table header "level rows / kept 50,183".
    - Confusion 1: "left out" means two things in one figure.
    - Confusion 2: "level" for kept/left out, and for Training/Validation/Confirmation in "Unusual rows by Split part".
    - How long: a moment.

15. **Prepare overview** (report_prepare.py:69; report_claims.py:33).
    - Quoted: "The checks describe the rows in this run, and this run makes no claim. Where a graph draws a share with its interval, the interval shows how precisely these rows measure that share.", followed by "This run has no Principal finding: none of its results came with both a number and its interval."
    - Confusion 1: the second sentence contradicts the first. The missing-shares graph draws numbers with 95% Wilson intervals, and the Box–Cox table has λ with its interval.
    - Confusion 2: if the rows make no claim beyond themselves, their share is exact. "How precisely these rows measure that share" leaves me asking: the share of what?
    - How long: stuck.

16. **Explore, Diagnostics, graph:winner-predictions** (charts_winner.py:310).
    - Quoted: "One panel for each model: baseline (full), gradient_boosting (with interactions), …"
    - Clear. But the now-shown data table has a "distinct" column, 1 for baseline and 10,518 for quantile_median, that nothing explains.
    - How long: a moment.

17. **docs/guide/wilson-interval.md, "When the Toolbox runs or proposes it"**.
    - Quoted: "for every graph that draws a share of yes with its interval: the calibration chart, `calibration_chart`, draws each bin …"
    - Confusion 1: I looked for a calibration chart in explore's Report and found none. `calibration_chart` has no caller in eda_helper; only the Graph request's `calibration_curve_chart` uses the interval.
    - Confusion 2: the next section's "The chart counts each row once" and "the line under the chart" don't say which of the two graphs now named.
    - How long: a reread.

## Sentences that claim more than their numbers show

- Explore overview: "the first of the 16 Leads the Leads part lists, largest gap first". The order shown contradicts it (256.2 is listed before 414.6 and 430.6), and an interaction Lead is listed before the 16.
- Explore Leads part: "Lead that didn't pass every check". It says a check failed where the sentence shows the check was not testable.
- A re-scored Lead: "Held up on the rows set aside for checking: <number> (<interval>)". It states a verdict without the reference it was judged against, Confirmation's overall miss.
- Prepare: "Where a graph draws a share with its interval, the interval shows how precisely these rows measure that share", beside "this run makes no claim". It makes an inferential statement while saying none is made. Also prepare's "none of its results came with both a number and its interval", which is false on the same Report.
- Feature engineering pointer: "the overlap pruning reads". It ties pruning to this grid, but pruning reads the VIF.
- Wilson guide: "for every graph that draws a share of yes with its interval: the calibration chart …". It implies a Report draws it.
- Outside this diff, read on the way: segments page, table:best-models-order_value, "Its gap scored on the Confirmation part, which no search saw, is the fairer size". That Segment was never scored on Confirmation.
- Possible, from the code: report_claims.how_sure_text's "held up" rule tests whether an interval holds 0. A ratio measure's interval holding 1 would still read "Held up". Not seen in a Report.

## The three costliest stops

1. Stop 1: the describe Headline and overview skip the top-ranked pair (r 0.9991) with no sentence saying why.
2. Stops 7 and 8: the explore overview's Lead says "largest gap first" against an order that isn't, and "Not checked" without the real reason (no Confirmation rows in 2024-08). Meanwhile the next Lead was re-scored and held.
3. Stop 15: prepare's scope line and its "no Principal finding" line contradict each other and the Wilson intervals on the same Report.

Close behind: stop 13, an estimate printed outside its own interval in the grid that now claims one precision.
