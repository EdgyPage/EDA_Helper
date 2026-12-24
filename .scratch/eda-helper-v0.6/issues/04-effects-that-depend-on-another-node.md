# 04: Testing whether one Node's effect depends on another

Type: research
Label: wayfinder:research
Status: resolved
Blocked by: -
Findings: [04-effects-that-depend-on-another-node](../research/04-effects-that-depend-on-another-node.md), from `research/v06-04-effects-that-depend-on-another-node` at `4525842`.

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

## Answer

Test each allowed modifier in one model that holds what the graph says to hold and lets every number
column's own effect bend. Test the exposure's effect against the modifier both steadily and by thirds.
Correct over every pair tried, and estimate the finds again on Confirmation.

- Of two columns, the later in time is the exposure and the earlier the modifier.
- The recommended test's false finds were 2% to 6% in six planted cases of 500 samples. A plain product
  term reached 100% where effects were curved. It came from a second round, after the first round's
  methods failed, on new seeds with its rule fixed first.
- More tries find less: 91% found among 10 tried, 55% among 200.
- The graph's check and search can't see a pure interaction: 0 or 1 of 100 samples. This settles what
  [what exists today](../research/what-exists-today.md) only inferred.
- Nothing today tests whether Segments' effects differ.
- Where the data contradicts the graph, show the graph's estimate first, a second one beside it, and
  ask. This part is reasoned and not tested.
- Not tested: yes/no Targets, category exposures, modifiers of many levels, many confounders.

**A fourth fault in effects today**, read and rerun by the maintainer at `8b59d26`: a Segment on a column
the exposure affects can give a false effect with no warning. In the planted Study the effects were
-0.41 and -0.62 where the truth is 0. `graph.is_valid_adjustment` could answer, and only tests call it.

The findings' questions for the user go to [11](11-effects-and-the-graph-s-questions.md).
