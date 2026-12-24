# 09: How interactions enter the search

Type: grilling
Label: wayfinder:grilling
Status: resolved
Blocked by: 01, 02, 06, 10

## Question

Does the main-effect rule go? Which test proposes pairs, when does it run, how many may compete, and
how do they compete on Validation? What does the search give up to pay for them?

## Comments

- 2026-12-24, maintainer, from [06](06-planted-interactions-across-nodes.md). Leaning: drop the main-effect rule; let
  a pair of categories, or one with a filled value, join the search; leave the all-pairs scan out of the
  models' choice until wide data asks for it (02's gain was at 200 Predictors).
- 2026-12-24, the user: the main-effect rule goes and the proof stays
  ([D15](../decisions.md#d15---what-the-search-may-refuse)). Still open: how many pairs compete, and the scan.

## Answer

Resolved 2026-12-24 (D15). The main-effect rule goes, and Validation's proof stays. The number that compete stays
at the setting's 10. The user left the technical choices to the maintainer:

- FAST still proposes, and nothing is added to pay for: 06 found no gain from the all-pairs scan or the lean fit at 24
  to 46 Predictors. They come back if a real Study with some 200 Predictors asks for them.
- 0.5's interaction information test doesn't propose pairs: 02 found it false 200 of 200 times where both columns
  have main effects.
- Built in 14.
