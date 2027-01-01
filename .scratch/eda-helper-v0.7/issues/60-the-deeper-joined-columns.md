# 60 · The deeper joined columns, as one move

Type: research
Status: resolved
Blocked by: 53, 59

Design decisions · [D71](../decisions.md#d71---steps-that-come-to-the-same-are-never-made-twice), [D76](../decisions.md#d76---the-search-is-built-from-53s)

## Answer

**Not taken,** by marks written before the run. 1,028 tables, on the branch `claude/research-v07-dp-search-c589e7` at `ca1eeeb4` (section 14.3 of its report, `06-search/deeper/`), computed again by the maintainer.

| Mark | With the move, less without | |
|---|---|---|
| 46's rates and products exceed | +1.5 on 82 tables named so (+0.7 to +2.5); the run's own 72 give +1.7 | Met |
| 01's plans are no worse | -0.12 (-0.28 to -0.01), 138 tables: five lower, none higher | **Not met** |
| Something beyond a line, where nothing is planted | 5 of 312, and 5 without it | Met |
| The same, with plain lines | 11 of 288, and 10 without it | **Not met** |

- **Both misses are narrow, and the gain is real on the hard plans:** +1.6 over all 290 (+0.7 to +2.8), with 128 at 95% of the fitted truth in place of 114. Two tables of the failing meter carry part of it: without that family it is +0.9 (+0.5 to +1.3).
- **Why it slips:** on the five, a joined column was taken where a bend or a Segment was the answer.
- **It costs** 1.3 to 1.4 times the computing.
- 07 builds 53's joined columns as they are. A tighter version would be a changed move, with new marks on new tables.

## Question

The research's search leads 53's on products (+9.1, 3.9 to 14.7) and rates (+8.5, -1.2 to +21.3) on tables neither had seen, and reaches a rate three steps deep on 9 of 16 tables where 53's reaches none. Does its way of joining columns do the same as a move inside 53's search?

## Measure

In 53's search with the judge 59 comes to, alone and paired with the search without it, as 53 measured each of its moves:

- *The menu:* a ratio of a sum, a product over a column, a log of either; what shows most is joined again for as long as the best offer changes, to three steps (`columns.py`, `search.steps`).
- *The count:* a column's chance counted over the menu at its depth, whether it was scanned or not (`search.among`).
- *Set beside its simpler readings:* a joined column stands only where it is worth more than every simpler set of the same Predictors (`search.apart`).

**Tables.** 46's plans, "product", "rate" and "several at once" most of all, 01's, and 600 empty ones, on new seeds.

## Done when

- The marks were committed before the main run. It is taken if it exceeds the search without it on those families, matches it elsewhere, and false finds stay under 5%.
- If taken, its steps are wording for 07, with the functions to carry over.
