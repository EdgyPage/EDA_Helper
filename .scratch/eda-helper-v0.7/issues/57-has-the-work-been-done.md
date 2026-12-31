# 57 · Has the work been done on this Segment?

Type: research
Status: open
Blocked by: 53

Design decisions · [D55](../decisions.md#d55---when-one-model-replaces-another), [D67](../decisions.md#d67---effects-and-splits-each-get-their-own-way-at-a-level-provisional), [D72](../decisions.md#d72---has-the-work-been-done-on-this-segment)

## Question

A search that takes the best step each time can turn down a step whose worth shows only later. Can a branch say that nothing more can be found on its rows with what it is offered, and can it look again at what it turned down, without trying every order?

It takes in the draft of the same number in [research 06](../research/06-dynamic-programming-search.md#5-order), on where the order of steps matters. Its drafts 56 and 58 keep their numbers and wait for the user. It touches no product code.

## Measure

In 53's search as taken:

- **What is left.** After a branch stops, the largest cosine between what is unexplained and any offer, less what the model already says of it. Set it beside what luck gives, from the gate's own draws. How often does a branch that failed still have something above it? That is work not done.
- **Looking again.** After each step taken, the best few turned down are scored again, a step taken early may be dropped if a later one makes it idle, and the best four offers are fitted in pairs. Each alone, then together.
- **Pruning later.** A split or a step that hasn't paid yet is kept open until what is below it is done, and judged once with all of it. Splits have this already (D55). Try it for effects, one step ahead and two.
- **Where order matters:** whether gains add, by the test in research 06, and a second way only where they don't.
- **A start from a like Segment:** its steps fitted again on the new rows, then the test of what is left. Fits saved, and how often the served model is the one a full search finds. Try the likeness from 0.8 to 0.99, and no likeness at all, since the test may make it needless.
- **A yes/no Target** has no exact share. Use the score test from the model's own chances, and say how near it comes to what a fit gains.

**What holds it back is false finds:** each look again is one more chance for luck. The test of what is left counts every offer of the branch, and at most 5% of tables with nothing planted may find something.

## Tables

46's open plans, "several at once", "close columns" and "product" most of all, and 01's, 250 on new seeds; 600 with nothing planted. Sealed plans stay sealed.

## Done when

- The rules were committed before the main run, on seeds of its own.
- For each part: signal recovered, failures mended and made by the failure log, fits, false finds. Taken or left.
- The test of what is left, if taken, is written as steps for 14 and as a sentence for 11: "nothing we can try explains more of what is left than luck would".

## Limits

At most 10,000 rows, and two processes at Idle priority.

## Comments
- 2026-12-31, by [D76](../decisions.md#d76---the-search-is-built-from-53s): with 53's moves, "picked and pruned" and "proposed, not picked" are 93 of 215 failures. 59 comes first: most of those may be the judge's. No likeness threshold, and an effect that hasn't paid is judged with the next step at its own branch.
