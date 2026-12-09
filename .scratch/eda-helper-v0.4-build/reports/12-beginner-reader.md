Beginner read of build ticket 12 (capability and Pareto charts). Worktree: the ticket's worktree, diff against 8eee406.

Scope: the only user-facing change is in eda_helper/charts_quality.py: the module docstring, `capability_chart` and `pareto_chart`, their captions, method lines, legends and tables, and one refusal. No Workflow or Report calls either function yet, so there is no Report to read. To see the real text I drew both charts in memory with the test file's synthetic helpers (normal and lognormal minutes; 25 causes, by rows and weighted by a cost column). No file was written. The guide entries I read: docs/guide/wilson-interval.md, docs/guide/process-capability.md, plus a check that docs/guide/freedman-diaconis-bins.md and docs/guide/aic.md exist.

Note: the relayed user request was "Explain the slowdown fix ... interaction effects running past the first model fit". That has nothing to do with ticket 12 and this diff. I did only the read the computed task assigned. Whoever runs the workflow should make sure the user's actual question gets answered somewhere.

## Stops

1. charts_quality.py, `capability_chart` docstring: "the normal where it fits (`reading.indices`), else the family the percentile method read, or, where it read the data's own percentiles, the family that fits best by AIC."
   I expected one plain rule for which curve is drawn. Instead there are three branches, a field name in brackets that doesn't say how "fits" is decided, and two terms I didn't know ("percentile method", "the data's own percentiles"). I had to go to capability.py and the process-capability guide entry to learn that "fits" means a Q-Q correlation of at least 0.99, and "data's own" means 10,000 values or more. Stuck.

2. `_capability_method` output, data branch: "the {family}, the family that fits best by AIC; the indices read the data's own percentiles".
   The module docstring says the curve is "the fitted shape the capability reading rests on". But in this branch the reading rests on no shape at all: the curve is a separate AIC pick drawn on top. I couldn't tell whether the curve has anything to do with the Ppk shown beside it. AIC is past Green Belt; aic.md exists, but this line doesn't point to it. Stuck.

3. Method line, weighted Pareto: "each share's 95.0% Wilson interval in the table, at the effective rows the weights' spread leaves".
   "Effective rows" isn't in CONTEXT.md. No guide entry explains it, and wilson-interval.md says only "Runs as: `charts_findings.calibration_chart`", with nothing on Pareto bars or weights. The `_effective_rows_of` docstring gives a formula ("((1 - p)^2 s + p^2 (S - s)) / T^2") that I can't check at Green Belt level. I couldn't say what a 34% to 45% interval on a share of cost means, or what it assumes. Stuck.

4. Capability chart title: "Rows by minutes".
   I expected the word "capability", or the spec limits, in the title. This is the same title a plain histogram gets, so two figures in one Report could carry the same name. Reread.

5. Capability table column "fitted rows" (values such as 0.743809).
   A fractional count of rows held me until I worked out it is the expected count under the curve. The caption says "scaled to the rows each bin would hold" but doesn't say "expected". Reread.

6. Capability method: "the normal, which fits these values".
   I wondered which test decided that. It's a Q-Q correlation at or above 0.99, which is not stated here. A moment, and it's also listed under overclaims below.

7. Pareto caption: "Each bar is one level of cause's rows, largest first".
   This reads as though a bar were a level of rows. I expected "Each bar is one level of cause, by its rows". Weighted, it becomes "one level of cause's sum of cost", which is no better. Reread.

8. Pareto caption: "Past 20 levels, the 19 largest are drawn and the other 6 summed as Other, always last."
   I had to count to see that 19 + Other = 20 bars, and that 25 levels make "other 6". Clear once counted. A moment.

9. Method line: "each share's 95.0% Wilson interval".
   "95.0%" with a decimal stopped me: is it different from 95%? The level_text docstring shows this is house style. A moment.

10. Pareto table columns "share low", "share high".
    The level isn't in the column name, and nothing says these are interval ends rather than a low or high share among the bars. I had to find the method line. A moment.

11. `pareto_chart` docstring: "`codes` are the column's codes into `levels`, -1 for a missing value".
    As an analyst holding a DataFrame column, I didn't know how to get codes and levels. pandas' `.cat.codes` / `.cat.categories` is my guess, but nothing says so. Neither public function has a `>>>` example. That matches the other charts_* modules, but it leaves me with no way to call these. Stuck, if these are meant to be called by hand. If they are internal to Reports only, a moment.

12. Refusal: "Each row's cost must be at least 0 for a Pareto chart to sum it, and some here are below 0."
    Clear. It doesn't say how many rows or which ones, so I would have to go and find them. A moment.

13. `SHAPE_SEED` comment: "it draws rows only past the distributions suite's 200,000."
    I couldn't parse this on first read: does it draw a sample of 200,000 rows past that size? Reread. This is maintainer-facing, not user-facing.

## Sentences that claim more than their numbers show

- Method line: "the curve is the normal, which fits these values". A Q-Q correlation of 0.99 or more means the departure is small, not that the normal fits. "Fits" reads as a pass/fail certainty, with no number beside it.
- Method line: "the {family}, the family whose percentiles the indices read, as the normal doesn't fit". The same certainty the other way: the normal's Q-Q correlation fell below 0.99.
- Module docstring: "the fitted shape the capability reading rests on". In the data's-own-percentiles case (10,000 values or more) the reading rests on no fitted shape. The curve is a separate AIC pick, so the sentence claims a link that isn't there.
- Weighted Pareto method line: "Wilson interval ... at the effective rows the weights' spread leaves". The interval is presented without its assumption (rows independent, as wilson-interval.md says for the unweighted case), and that guide entry doesn't cover the weighted use at all.

No sentence says "significant" or claims a cause.

## The three costliest stops

1. Stop 3: the weighted Pareto's "effective rows". No glossary word, no guide entry, and wilson-interval.md's "Runs as" doesn't list `pareto_chart`.
2. Stop 2, together with the data-branch overclaim: in the data's-own-percentiles case the curve isn't what the indices rest on, but the docstring and the chart suggest it is.
3. Stop 1: the three-branch rule for which curve `capability_chart` draws. "Fits" is never defined in this file (it means a Q-Q correlation of 0.99 or more), and the process-capability guide entry doesn't mention the chart.
