# 14: A pair needs no main effect to be tried

Type: task
Status: open
Blocked by: -

## What to build

[D15](../decisions.md#d15---what-the-search-may-refuse), measured in
[06](../research/06-planted-interactions-across-nodes.md).

- `interactions._screened_pairs_of` stops asking that either Predictor has a main effect. The ranking, the 10
  places and the proof on Validation don't change.
- `model_cards.with_interaction_columns` drops a kept pair of two categories, or one with a missing value that was
  filled. Both join the search. A pair that still can't be fitted is named in the Report with its reason, so
  that no pair is called kept that no model could use.
- The Report, guide and glossary stop saying that a pair needs a main effect.
- A **result change**.

## Files

`interactions.py`, `model_cards.py`, `steps_explore_interactions.py`, `steps_explore_search_candidates.py`, their
tests, the interaction guide entries, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: a planted pair with no main effect is offered and kept; a category pair and a filled pair reach a searched
  model; pure noise keeps nothing.
- On at least 40 synthetic Studies with no interaction, false keeps are counted, with their interval. 06 had 1 of 40.
- One more fit a search at most, counted.
- The byte check's differences are each a pair now offered, or wording. The beginner reader has read the change.

## Comments
