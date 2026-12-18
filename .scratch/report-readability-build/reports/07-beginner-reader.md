Beginner reader's report on build ticket 07, after the maintainer's answer (worktree `.claude/worktrees/rrb07`, `git diff 7c63e9c`).

What I read: the diff changes no public docstring. `eh.__all__` is still the five names, and the new chart functions are internal. It changes no notebook, Copilot or guide text. So what a user sees is the Reports. I made a fresh example Study with the worktree Toolbox and ran:
- prepare to the end, with the test's decisions: `<scratchpad>/rrb07r/study/run-prepare-orders-1/overview.html`
- describe at 0.95 with `compare_preparation` on: `.../rrb07r/study/run-describe-first-look-1/overview.html`
- describe at 0.9: `.../rrb07r/study/run-describe-at-ninety-1/overview.html`
- describe on the whole population, to see the PSI graph: `.../rrb07r/study/run-describe-whole-1/overview.html`

Text dumps of every page are beside them, at `<scratchpad>/rrb07r/*.txt`.

Earlier stops now fixed: 1 (90% runs now show findings), 4 (the files are now `group-sizes.csv` and `row-groups.csv`), 6, 8, 11 and 12 (Preparation impact has a graph).
Earlier stops still open, left for the user: 2, 3, 5, 7, 9 and 10. Two of them are worse now (see stops 6 and 12 below).

## Stops

1. **Preparation impact graph, both pages** (`report_prepare.py` `impact_graph`; describe eda "Preparation impact"; prepare `preparation_impact.html`). Caption: "The Raw Training panel counts the Training rows before preparation and the Clean Training panel after it, each from the summary saved with the Clean dataset."
   - Expected: what preparation changed.
   - Confusion: both panels are identical, value for value (late 435 of 20,459, distance_km 391, and so on). I couldn't tell whether preparation changed nothing or the "Raw" summary is taken after preparation. The code says the second: `steps_prepare._raw_training` reads the Raw values already as their decided types, so `N/A` in `late` is already missing. "Before preparation" is also odd for "Training rows", since the Split that makes Training is a step of preparation.
   - Held: stuck.

2. **Prepare's scope line beside intervals.** `report_prepare.py:69` "The checks describe the rows in this run. This run makes no claim about a wider population." stands above graph:missing-shares, whose caption reads "...and its line the 95% Wilson interval."
   - Confusion: an interval only means something about rows beyond these ones. I couldn't tell what the 95% covers if no claim is made. Prepare's Data quality, prepare's Preparation impact, and describe's Data quality and Preparation impact all draw these intervals.
   - Held: stuck.

3. **Prepare overview: "This run has no Principal finding: none of its results came with both a number and its interval."** (`report_claims.NO_FINDINGS`, placed by `report_overview._findings_section`)
   - Confusion: two clicks away, the same Report shows each column's missing share as a number with its interval. The reason given is now untrue for prepare. The true reason is closer to "prepare makes no claim".
   - Held: reread.

4. **Strongest-pairs grid caption: "Where two number columns have both Pearson's r and Spearman's rho, the cell shows r; the table below holds both."** (`charts_distributions.py:1119-1121`)
   - Confusion: the cells show a mix of r and ρ. For example distance_km × order_date_days_since_first shows "ρ 0", and items × order_value shows ρ 0.7057, which matches the overview's 5th finding. The chart takes each pair's first row, and the table it is passed is sorted by strength, so the caption is wrong for this graph. I compared caption, cells and table twice before trusting the cells.
   - Held: stuck.

5. **The same grid's tooltips: "distance_km and order_date_days_since_first: Spearman rho = 0.00396, 95% interval no value to no value, n = 20,068".**
   - Confusion: "no value to no value" reads like a fault. Only the 30 strongest pairs get an interval, but the tooltip doesn't say so.
   - Held: a moment.

6. **eda page: the relationships section's heading is the Headline**, `<h2>Pearson r of order_date_days_since_first and billing_date_days_since_first: 0.99912 (95% interval 0.99909 to 0.99914). See the table "table:associations".</h2>`
   - Expected: the Contents entry "The strongest pairs of columns" and the notes list "The strongest pairs of columns: ## eda.relationships" both point here.
   - Confusion: no heading on the page carries that label. The heading also ends in a pointer sentence holding an id rather than a name. This is stop 9 made worse: the Headline replaced the label rather than following it.
   - Held: reread.

7. **Overview Principal findings, now 5**, all with "See the table "table:associations"." and the same two warnings repeated under each (10 warning lines).
   - Confusion: I read each warning again, looking for a difference, and found none. Four of the five findings sit inside the page's own collinear clusters ("Cluster 1", "Cluster 2"), so earlier stop 2 is now 4 findings of 5. The fifth, items/order_value ρ 0.7057, is the only one I'd call a finding.
   - Held: reread.

8. **Same Headline against its graph.** The Headline reads 0.99912 (0.99909 to 0.99914). The grid cell reads "+1". The list line above reads "0.9991 (95% interval 0.9991 to 0.9991)".
   - Confusion: these are three precisions of one number. The interval "0.9991 to 0.9991" looks like zero width. This is earlier stop 5, still present.
   - Held: reread.

9. **Prepare Split graph, data "Training 20,459", against the text above it: "The Training part holds 28,915 rows, the Validation part 11,540 and the Confirmation part 9,728."** (`report_prepare._split_figure`, `charts_distributions.split_parts_chart`)
   - Confusion: I had to subtract (28,915 − 8,456 = 20,459) to see that every left-out row belongs to Training.
   - The caption, "the rows marked in split_left_out: they keep their part, but no model is fitted or scored on them", says they keep their part, yet they are drawn in a separate bar.
   - The bar is named "Left out of fitting and scoring", while the graph's Source line says "drawn from 50,183 rows; none left out". That is two meanings of "left out" on one figure.
   - Held: reread.

10. **Stability graph caption: "Each dot is how far a Predictor's values in a later part lie from its Training values"** (`charts_findings.py:833`)
    - Confusion: the Split here is blocked_season, with whole weeks held out throughout the year, so Validation and Confirmation aren't later in time. I read "later" as time and had to check the Split section.
    - Held: a moment.

11. **Missing-shares graph, describe Data quality.** The table above gives "share 0.01911"; the graph's data gives "missing % 1.911". The panel is named "Selected rows", while the banner says "eligible Training rows" and the intro "the rows Describe used".
    - Confusion: the same number appears in two units, and one set of rows has three names on one page.
    - Held: a moment.

12. **Missing-shares caption: "a column with no dot wasn't counted there, and its tooltip says why."**
    - Confusion: I couldn't see where to hover when there is no dot.
    - Related: the "How we know" line, "Wilson score intervals at 95%; one axis.", doesn't say the rows are taken as independent, although the Pareto chart on the same page says so. It also doesn't link the guide's Wilson entry, so I looked it up (`docs/guide/wilson-interval.md`). That entry still says "Runs as: `charts_findings.calibration_chart`" (line 5) and "No Report draws the chart yet" (line 21), so it doesn't mention missing shares.
    - Held: a moment, plus a lookup.

13. **Overview: "Not checked: a Describe run reads only the Training part, not the Validation and Confirmation parts it would be checked on."**
    - Clearer than before. But it doesn't say what would check it, for example a later run. I wondered whether I should do something.
    - Held: a moment.

14. **Still open from the earlier report:**
    - 3: graph:group-sizes reads "No row was left out. A row missing any measure is in no group." on n = 19,929 of 20,459.
    - 10: "Each bar counts the rows at one level of group".
    - 7: strongest-pairs "n = 20,459" beside "474 left out (missing from some pairs)".

## Sentences that claim more than their numbers show

- "This run makes no claim about a wider population." (`report_prepare.py:69`), on a page that draws 95% Wilson intervals. One of the two oversteps: either the intervals claim a wider population or the sentence understates them.
- "This run has no Principal finding: none of its results came with both a number and its interval." (prepare overview). It is false here: the missing shares come with intervals.
- "The Raw Training panel counts the Training rows before preparation..." It says "before preparation", but the Raw values were already read with the decided types and missing markers.
- "No row was left out." (graph:group-sizes) beside 530 eligible rows in no group. This is still open.
- The five Principal findings, each "(95% interval …)", are the strongest 5 of 153 pairs. Their intervals are Fisher-z intervals that take the rows as independent and aren't adjusted for that selection. The overview doesn't hint at either. It is mild at r ≈ 0.99, but not for the fifth (ρ 0.7057).
- "Exploratory, found by measuring every pair: a lead to check on new rows, not a settled effect." (`report_describe.py:101`). "Effect" still implies influence, and a near-identity of two date columns isn't a "lead". This is mild.
- "Below 0.1 reads as stable, 0.1 to 0.25 as moderate and above 0.25, the dashed line, as large." (graph:stability-index). The bands are stated as fact with no source. The guide calls them reading thresholds, and its "check the counts" caveat isn't carried into the caption. This is mild.

## Outside what a user sees (for the maintainer)

`docs/agents/standards.md:249` still names `charts_findings._wilson_interval`, which this diff renames to `wilson_interval`.

## The three costliest stops

1. Stop 1: the Raw-beside-Clean graph shows two identical panels and calls the first "before preparation". The new graph for Preparation impact therefore shows no impact and doesn't say why.
2. Stops 2 and 3 together: prepare now draws 95% intervals under "This run makes no claim about a wider population", and its overview says it has no finding because no result had an interval.
3. Stop 4: the strongest-pairs grid's caption says each cell shows r, but the cells mix r and ρ. The overview's 5th finding (ρ 0.7057) is drawn as ρ against that caption.
