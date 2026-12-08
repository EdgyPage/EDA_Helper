## Beginner-reader report

I read ticket 13’s public API, table and warnings, synthetic test examples, and three Statistics guide entries. The Workflow does not call this screen yet, so I could not follow its notebook or Report output.

### Stops

- `eda_helper/interactions.py:100` — “same stated Training sample.” **Reread.** I expected a call example showing where to get `main_effect_intervals` and how `keep` affects the result.
- `docs/guide/weak-heredity.md:23` — “both miss that check stays in the screen table.” **Reread.** I expected the visible outcome. A pair can have a high FAST score and tree sources yet still have a blank rank. The packing example explains what qualifies. It leaves me wondering why the Toolbox uses this gate.
- `docs/guide/fast-interaction-screen.md:20` — “It also names pairs found in the existing trees.” **Stuck.** I could not tell what counts as finding a pair or whether multiple sources count as independent evidence. A tree can split on order size and then site along one branch. RuleFit can reuse that same boosting tree.
- `docs/guide/rulefit.md:17` — “rules of one or two conditions.” **Moment.** The order-and-site example makes the rule concrete. I had to infer that a path means following successive branch conditions, and that a one-condition rule can use a single Predictor.
- `eda_helper/interactions.py:86` — “Table rows without a rank were screened and did not qualify for testing.” **Stuck.** I could not tell whether rank 1 means strongest rule, highest FAST score, or first selected by `keep`. Rows with a FAST score sort first, weight breaks ties or orders rows without a score, and `keep` limits selection.

### Claims

- `docs/guide/fast-interaction-screen.md:39` — “The size of an interaction in business units comes from the later fit and its Validation test.” This sounds like Validation guarantees a business-unit estimate. State what the later fit estimates and what Validation measures.
- All three guides say the explore Workflow already uses the screen. That describes future wiring. I found no causal claim.

### Three longest stops

1. Reading the joint rank.
2. Interpreting multiple sources.
3. Understanding eligibility despite a high score.
