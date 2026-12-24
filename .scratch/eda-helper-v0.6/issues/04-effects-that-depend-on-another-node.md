# 04: Testing whether one Node's effect depends on another

Type: research
Label: wayfinder:research
Status: claimed
Blocked by: -
Findings: branch `research/v06-04-effects-that-depend-on-another-node`, file `research/04-effects-that-depend-on-another-node.md` beside this map.

## Question

How should an effects run test whether the effect of an exposure at one Node depends on a column at
another, and say so honestly?

- What a Causal graph does and doesn't say about effect modification. An edge claims no additivity.
- Which columns may be a modifier, given the graph and the timestamps, and which would bias the effect.
- Methods within the allowed libraries: product terms, the difference between Segments' effects,
  double machine learning and its kin. For each: assumptions, power, false finds, and cost.
- How many modifiers can be tried before the search itself misleads, and how to correct for it.
- What to do where the data contradicts the graph (D03), and whether the graph's check and search can
  be made to see a pure interaction.
