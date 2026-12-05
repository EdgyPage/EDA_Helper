# Markov blankets and the Gaussian graphical model

Type: task
Status: open
Blocked by: 01, 02, G8

## What to build

The graphical models that need no drawn graph to fit, in `graphical_models.py`.

- **IAMB** (D21 Q5): the Target's Markov blanket found from the data, on `graph_data`'s
  `partial_correlation` and its threshold, over the cross-product table, on Training; each
  member measured again on Validation with its strength and interval.
- **The drawn graph's blanket** (D21 Q5): from a Causal graph, the Target's parents, children
  and the children's other parents; the three lists (in both, only in the graph, only in the
  data) and the sentence "the data and the drawn graph agree on 5 of 7; the data finds a link
  the graph lacks between X and the Target (0.06, 0.05 to 0.07)".
- **A found child of the Target**, by G8's rule, for 16's warning and Proposal.
- **The blanket as a Predictor list** for the search's stage 4 (D21 Q5, D25 Q2).
- **The Gaussian graphical model** (D21 Q8): scikit-learn's `GraphicalLassoCV` over the number
  columns on normal scores, on a 200,000-row Training sample, its penalty chosen by 5-fold
  cross-validation grouped by Unit; its edges with their partial correlations (02's record);
  an edge claims only "related once every other number column is adjusted for".

## Files

- `eda_helper/graphical_models.py`
- `tests/toolbox/test_graphical_models.py` (new)
- `docs/guide/`: new entries for the Markov blanket and for the Gaussian graphical model

## Implements

D21 Q5, Q8; D01 Q25.

## Done when

- On a planted chain with a collider, IAMB finds the blanket, and G8's rule names the child.
- The three lists and the sentence match a planted disagreement.
- `GraphicalLassoCV` recovers a planted sparse structure; its folds keep each Unit in one fold.
- Scaling along rows and along columns; memory flat as rows double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
