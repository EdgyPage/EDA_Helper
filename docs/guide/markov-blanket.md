# Markov blanket

Level: Beyond
Kind: Method
Runs as: `graphical_models.markov_blanket_of`, `graphical_models.blanket_comparison_of`
Source checked: yes

## What it is

A Target's Markov blanket is a set of columns that leaves the remaining columns with no
further information about the Target. The Toolbox looks for a blanket with no redundant
members. It measures how much each Predictor and the Target still move together after it
accounts for other Predictors.

## When the Toolbox runs or proposes it

The method searches for the Target's blanket on Training and measures each member again
on Validation. A model pinned to the blanket in the Run file reads it as its Predictor list. Given a drawn Causal
graph, the method can also compare the two blankets. The drawn blanket covers the Target
Node's parents, its children, and the other parents of its children. The comparison gives
the columns in both blankets, only in the graph, and only in the Training blanket.

## What it assumes, and how the Toolbox checks

The blanket search uses partial correlation with binned adjustment. It accounts for the
other Predictors by grouping their values into ranges or category levels. It judges each
Training strength against 0.02 or twice the noise floor, whichever is higher. The noise floor is
the strength chance alone would tend to produce for the number of independent observations
and the columns in the test. Explore uses the number of distinct Units for this count.
A test with too few Units supplies no evidence for adding or keeping a Predictor.

One pattern can flag a possible child of the Target. Suppose order size and delivery delay
both affect a refund amount. Order size and delivery delay may be unrelated on their own,
yet among orders with the same refund amount, a larger order may go with a shorter delay.
If the search sees this pattern, it flags refund amount as a possible child of delivery
delay. Explore compares both links on the same eligible rows. When Units repeat, the
upper end of the interval for the link between order size and delivery delay must be
below its threshold before adjusting for refund amount. With refund amount held fixed,
the lower end must reach the threshold for the adjusted link. Check when the value
would be available before using it to predict delivery delay.

## Its effect size, and how to read it

For each member, read its Validation strength and interval after adjusting for all the
other members. A strength of 0.06 with a 95% confidence interval of 0.05 to 0.07 is an
estimate of how much the columns move together after adjustment, with the uncertainty shown
by the interval. The strength ranges from 0 to 1 and has no business units or sign.
Explore shows how many eligible rows and distinct Units each measurement used. When a
Unit contributes several rows, the interval draws whole Units with replacement and refits
the adjustment while keeping each Unit's rows together. Ranks, ranges and category levels
remain the same across draws. With one row per Unit, Explore uses Fisher's z interval.
See the Guide entry on partial correlation with binned adjustment.

If the blankets agree on 2 of 4 columns, two are in both blankets and four distinct
columns appear across them. A link found only by the Training search shows its Validation
strength and confidence interval in parentheses, when available. Check whether that
strength reaches its Validation threshold. A result can also give the reason Validation
could not measure the link.

## What it can't tell you

The blanket reflects the columns supplied and the kinds of relationships the partial
correlation can measure. Unmeasured quantities, weak links, or relationships the test
misses can change the set. Treat a possible child as a prompt to check the process timeline.

## Going further

Incremental Association Markov Blanket, or IAMB, first adds the strongest Predictor that
reaches its threshold given the set already chosen. It repeats until no candidate reaches
its threshold. Then it checks each member against the rest of the current set and removes
members whose links fall below the threshold or cannot be measured.

## Sources

- Tsamardinos, I., Aliferis, C. F., and Statnikov, A. (2003). Algorithms for Large Scale
  Markov Blanket Discovery. FLAIRS, 376–381 (cdn.aaai.org/FLAIRS/2003/Flairs03-073.pdf).
  The membership of a drawn blanket and IAMB's two passes.
- The partial correlation with binned adjustment entry in this guide. The strength,
  threshold, interval and limits of the Toolbox's comparison.
