# The interaction screen

Type: task
Status: open
Blocked by: 01, 02

## What to build

D26 Q1 to Q4: finding interaction candidates without enumerating every model, in
`interactions.py`. A screen warns and never refuses.

- **FAST** (Q1), on a 200,000-row Training sample:
  - each Predictor in at most 16 bins: number columns at their quantiles, categories as their
    15 most common levels and one for the rest, a missing value as its own bin;
  - what is scored is what the Predictors' main effects leave of the Target (each Predictor's
    bin means, fitted together by a few rounds of backfitting); for a yes/no Target, the 0/1
    Target less its fitted chance;
  - each pair's score is how much the best 2-by-2 split of its grid (one cut on each
    Predictor) reduces what is left, found from one 16-by-16 table of sums per pair.
- **Weak heredity** (Q2): every pair is screened; a pair becomes a candidate only when at least
  one of its two Predictors has a main effect whose interval leaves out 0 in the grid.
- **Tree pairs** (Q3): v1's shallow tree's split pairs, plus gradient boosting's: each pair
  split one below the other in its trees, weighted by the gain of the lower split, read from
  the fit already made.
- **RuleFit rules** (Q3): the paths of at most 2 conditions in the gradient boosting fit
  already made (no new trees), each a 0/1 rule, fitted by an L1 model on the 200,000-row
  sample; its 10 strongest join.
- **One list** (Q3, Q4): a pair found by more than one source is listed once, each source
  named; ranked by FAST score, a tree pair or rule without one last by its own weight; the top
  `suite.interactions` (10; 25 overnight) go on to be made (21); every candidate screened, with
  its score and sources, in one table for the Data packet.

## Files

- `eda_helper/interactions.py`
- `tests/toolbox/test_interactions.py` (new)
- `docs/guide/`: new entries for the FAST screen, heredity and RuleFit

## Implements

D26 Q1, Q2, Q3, Q4; D01 Q32.

## Done when

- A planted interaction ranks first; a planted pair of two noise Predictors is screened but
  never a candidate.
- A pair found by FAST and by a tree is listed once with both sources.
- Scaling along rows and along pairs (doubling the Predictors), each within its bound for
  O(sample × pairs); memory flat as pairs double (one 16-by-16 table at a time).
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
