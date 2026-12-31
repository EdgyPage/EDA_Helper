# 54 · When a Segment is too like another to search

Type: research
Status: open
Blocked by: 53

Design decisions · [D66](../decisions.md#d66---each-level-reads-only-its-own-rows-and-must-prove-more), [D67](../decisions.md#d67---effects-and-splits-each-get-their-own-way-at-a-level-provisional), [D68](../decisions.md#d68---a-segment-id-a-results-cache-and-a-likeness-between-segments)

## Question

A search of rows 1-500 has been made, and rows 1-501 come up. How like must a new Segment be to one already searched before it is passed over, what does that save, and what does it lose?

It touches no product code. 14 is built with a cut-off of 1, so only the same rows are passed over, and doesn't wait for this.

## Measure

In 53's search, with the order of effects and splits it takes, and with "both ways grown" whether or not that is taken, since it makes the most Segments:

- **First, how often it happens.** The likeness of each Segment to the nearest one searched before it, by level. If hardly any come between 90% and 100%, say so and stop: there is nothing to save.
- **A bound before a cut-off** ([D70](../decisions.md#d70---the-tree-search-as-dynamic-programming)): read the similar support bound of OSDT and GOSDT and the similarity bound of MurTree in full. Say whether one holds for a loss added up over rows with a model in each part: if two Segments differ in k rows, how much can their best losses differ? A Segment skipped by a bound can't have won, so it needs no figure for what is lost.
- **Which orders bear fruit:** for each entry reached by more than one order of steps, how often the orders end in another model, which kind of step came first in the better one, and whether a fixed order would have done as well. If one would, say so: it is simpler than keeping them all.
- **Then the cut-off:** 1, 0.99, 0.98, 0.95, 0.9 and 0.8. For each, the fits and CPU saved, percent caught, the Segments found, and false finds.
- **Three likenesses, side by side** ([D69](../decisions.md#d69---two-segments-can-be-alike-in-behaviour-and-not-only-in-rows)): the share of rows; the cosine of the two sets of rows; and the cosine of the two profiles. Which one best tells beforehand that a second search would have found the same model? Judge it by how far apart the two models' predictions are on the same rows. A profile from few rows is mostly noise, so give its cosine an interval.
- **What stands in for the one passed over:** the near one's model as it is, or its effects fitted again on the new rows, which costs one fit.
- **Rows are not all that counts.** Where a yes is rare, one more row can hold a tenth of them. Try the likeness of the rarer outcome's rows beside that of all rows, and take the lower.
- **Where the edge is the answer:** a tipping point placed at row 500 or 501 is a question of place, and is settled by the scores of one split. Check that no cut-off moves a found place.
- **The cost of asking:** time and memory to compare one Segment with 100 and 1,000 searched ones, as rows grow, by scaling and not by a million-row run (D66).

## Tables

46's open plans and 01's nested ones, on new seeds, and tables with nothing planted. Sealed plans stay sealed.

## Done when

- The rules were committed before the main run, on seeds of its own.
- One cut-off, or none, with what it saves and loses. It is taken only if the search with it at least matches the search without it, and false finds don't rise.
- The cut-off is written as a step for 14. If 14 is done by then, its constant is changed in a commit of its own, with the byte check.

## Limits

At most two processes at Idle priority.

## Comments
- 2026-12-31, by [D76](../decisions.md#d76---the-search-is-built-from-53s): only this is left to measure: a part that keeps four fifths of its parent's rows starts from its parent's model alone. On 135 tables it saved 11.2% of the CPU for 0.07 points (research 06, section 12). The rest is answered: no two unrelated branches come near.
