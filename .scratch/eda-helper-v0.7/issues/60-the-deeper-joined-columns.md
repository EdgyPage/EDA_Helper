# 60 · The deeper joined columns, as one move

Type: research
Status: open
Blocked by: 53, 59

Design decisions · [D71](../decisions.md#d71---steps-that-come-to-the-same-are-never-made-twice), [D76](../decisions.md#d76---the-search-is-built-from-53s)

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
