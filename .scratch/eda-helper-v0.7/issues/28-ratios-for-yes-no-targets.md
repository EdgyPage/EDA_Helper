# 28: Ratios for yes/no Targets

Type: research
Status: claimed
Blocked by: 02, 03

## Question

What makes [02](02-ratios-and-the-order-of-steps.md)'s short list at least match a naive grid on yes/no Targets?

The maintainer's check of 02's raw results, 2026-12-27, 288 Studies of each Target type, percent caught less the grid:

| | Number | Yes/no |
|---|---|---|
| All | +3.63 (2.74 to 4.61) | **-0.28 (-1.87 to 1.34)**, match not shown |
| 5,000 rows | +3.17 (2.31 to 4.19) | **-1.20 (-2.27 to -0.22)** |

By [D34](../decisions.md#d34---judged-against-a-naive-grid-search-not-against-a-fixed-number) that isn't enough, and the user's own case is failures, which are yes/no.

- **The likely cause** [inferred]: the slopes fit a straight line through chances. 03 fits a yes/no Target by a logistic regression and scores places on its
  working response, on the log odds. Try the short list's slopes that way.
- **The fair grid.** 02's grid had one floor where the short list had four, and with one floor each they were level (+0.15, -0.71 to 1.02). D34's grid skips
  nothing, so give it every floor the short list may pick.
- A yes in 10% of rows, as well as half.
- Breaks on a ratio or its parts, where 02 missed the grid by 0.7: put 03's exact placing in the place of 02's one knot.
- A ratio listed where only a curve in one column was planted (119 of 144): do 03's shapes, fitted first, stop that?

## Done when

On fresh seeds the list at least matches the fair grid on yes/no Targets and on numbers, with nothing listed in at most 5% of Studies with nothing planted,
or the shortfall goes to the user with what was tried.

## Comments
