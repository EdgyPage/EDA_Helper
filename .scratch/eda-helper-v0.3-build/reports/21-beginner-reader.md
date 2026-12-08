### Beginner-reader stops

1. **Stuck** · `docs/guide/interaction-features.md:40–44`, “Larger groups of candidate tests can use more draws.” I couldn’t explain why a positive interval might yield no Proposal. Show that 95% implies an adjusted cutoff of 0.05, BH accounts for testing several candidates, and too few draws can leave the adjusted result unresolved even with a positive interval.
2. **Reread** · `docs/guide/interaction-features.md:30–32`, “the same complete Validation rows.” I initially read “same” as applying across candidates. Say each comparison uses rows with the Target, both original Predictors, and the new feature available. Different candidates can have different row counts.
3. **Stuck** · `docs/guide/interaction-features.md:48–50`, “For a number Target.” The earlier model list separates numbers and counts, leaving me unsure how to read a count gain. State that both use mean absolute miss, in Target units.
4. **Reread** · `docs/guide/interaction-features.md:18–19`, “a product after subtracting each number’s Training median.” Show `(items − median_items) × (weight − median_weight)` and say those medians also apply on Validation. Identify the first column as numerator and explain that the positivity gate checks Training, while a zero Validation denominator leaves the ratio missing.
5. **Reread** · `docs/guide/interaction-features.md:20–22`, “when a row meets the rule.” The combination guide’s site examples explain slopes and deviations. The rule still needs an example with two conditions, plus what happens to missing values.
6. **Reread** · `eda_helper/interactions.py:893`, “Candidate {test.rank} lowered.” A pair can have two operations with the same rank. Put the operation and Predictor names in the evidence. The replay docstring at line 311 also left me looking for an Approval step. The supported API takes the saved Proposal change and the same Split.

### Overclaims

`docs/guide/combination-predictors.md:37`, “Explore can also propose a combination,” and `docs/guide/interaction-features.md:17`, “Explore tests the highest-ranked candidates,” imply Workflow availability. The callable returns Proposals, but Workflow integration is pending. I found no causal overclaim.

**Three biggest stops, in order:** limited test resolution, comparison row counts, count-score interpretation.
