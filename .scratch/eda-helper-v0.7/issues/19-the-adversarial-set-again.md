# 19: The adversarial set, on the finished build

Type: research
Status: open
Blocked by: 07, 10, 14, 15, 17, 18, 26

## Question

Does the build at least match the naive grid search, and preferably exceed it, with less search ([D34](../decisions.md#d34---judged-against-a-naive-grid-search-not-against-a-fixed-number)), on tables no ticket has seen?

- 01's generator with fresh seeds, set beside 01's baseline and by the same rules.
- The parts together: a ratio with a break inside one kind of store.
- Three searches on the same tables: 0.7's, the same with every sweep run, and 0.6's. Each against the ceiling, the true function.
- Shapes, breaks, takeoff points and Segments, as rates beside the grid's. At most 5% of tables with nothing planted find something.
- Each setting of `most_breaks`: unrestricted, 50 and 3.
- The gain of the best model on fresh rows over 0.6's, and the harm where nothing is planted.
- How the search's fits, CPU time and memory grow with rows, Predictors and Segments, beside the naive grid's and 0.6's ([D35](../decisions.md#d35---search-cost-is-judged-by-how-it-scales)).

## Done when

- Every item that 01 marked "no way to say it today" is said, and is scored from the Run log ([D31](../decisions.md#d31---everything-todays-toolbox-cant-say-gets-a-way-to-be-said)). How often "can't tell" is the
  answer is here too, so that it can't hide a miss.
- The figures are here. Any mark missed goes to the user with what was tried, and isn't reworded into a pass.

## Comments
