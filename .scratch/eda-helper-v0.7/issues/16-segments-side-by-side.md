# 16: Segments side by side in the Report

Type: task
Status: open
Blocked by: 11, 15, 31, 37

Design decisions · [D38](../decisions.md#d38---q3), [D42](../decisions.md#d42---q7), [D43](../decisions.md#d43---q8), [D44](../decisions.md#d44---q9)

## What to build

**An analyst picks the answer they need** ([D52](../decisions.md#d52---three-searches-by-which-models-each-may-use)): the readable set to explain, the black-box or both to predict. Show the three side by side, each with its own Segments, scores and the gap to the others. Where their Segments differ, say which rows moved, and claim no more than was tested.

**Compare populations, routes and serving fits.** Reuse the keys in 11. For each Segment show the rule, support, transformations, main predictors, local and shared losses on identical rows, skipped alternatives, costs, fallback reasons and evidence flags. Provide separate summaries by reached Segment, route taken and fit used. Show the incremental benefit over the all-row model and each serving ancestor. Preserve the disabled-routing explanation.

[D22](../decisions.md#d22---the-report-compares-segments-provisional), as a main finding: "Stores 1 to 6: back orders. Stores 7 to 12: order volume."

- For each Segment: its top Predictors, their takeoff points and breaks, its rows, its model's number and full name, and its scores beside the all-rows model's.
- Every route, those not taken included, with why. Which rows had no Segment of their own.
- A difference between Segments is claimed only where it was tested. Two lists that merely look different aren't a finding.
- With `routing: "off"` the page isn't there, and the Report says that Segments weren't looked for.

## Files

`report_explore_models.py`, `report_explore_leaderboards.py`, `report_explore_opening.py`, `report_explore_segments.py`, `charts_findings.py`, tests, the
guide, `CHANGES.md`.

## Done when

- Reconcile each exclusive view against overall counts while distinguishing an unseen, a missing and an under-supported level served by one fit. Keep cumulative ancestor comparisons separate. Show a loss of sensitivity hidden by better accuracy, an undefined rate and conflicting evidence. Include 300 categories and the beginner review.
- Tests: no split, a flat one, a nested one, and 300 categories, which must stay readable.
- The beginner reader has read it.

## Comments

- 2026-12-30, by [D59](../decisions.md#d59---a-ranked-top-five-from-each-search): the Report opens model selection with the three top-five lists side by side, readable, black-box and both, and what a readable answer costs in accuracy. An entry opens to its Segments, or to its one model. Under the lists stands each family's best, which opens to that family's top five. A person asked for "interpretable models vs correct models" (D52): this page answers it.
- 2026-12-30, from [13's reader](../reports/13-beginner-reader.md), stop 2: the table of each category's model beside the all-rows one is on no Report page, and its caution that a category's loss can look better than it is, is seen nowhere. Show both, with an interval for the difference.
