# 14: The verification harness: planted data and a reference search

Type: research
Status: open
Blocked by: 03

## The question

Can the reduction procedure and the stop rules be judged against answers known in advance?
Build what tickets 15 to 18 all judge with
([D19](../decisions.md#d19---the-reduction-and-stop-rules-are-verified-before-any-ships),
[D20](../decisions.md#d20---the-research-harness-lives-on-research-branches),
[D21](../decisions.md#d21---planted-data-carries-the-verdicts)). The research is
[the report](../research/model-cost-and-search-stopping.md), §3 and §5.

- **Planted data.** A generator, seeded, for each scenario of D21, each at 2k, 5k and 20k
  rows: (a) a 3-dimensional signal embedded in 40 columns with noise, (b) 12 independent
  relevant columns, (c) 40 columns of pure noise, (d) mixed scales and one-hot levels, (e) one
  dataset whose best setting is clearly best and one where several tie within noise. Each
  scenario states its known answer: its intrinsic dimension, its best number of components,
  whether kNN is meaningful, and its best model and settings where it has one. Shaped as the
  Toolbox reads data, so the rules run on the Toolbox's own functions.
- **The other sources.** The Runtime profile's wide orders data, and scikit-learn's bundled
  offline datasets and generators (digits, wine, breast cancer, diabetes, `make_swiss_roll`,
  whose intrinsic dimension is 2). Nothing is downloaded.
- **The reference search.** For a scenario and a model, every candidate of the search's space
  fitted on Training and scored on Validation, with the winner judged on a held-out
  Confirmation part: the yardstick D23's criteria read.
- **The record.** One table of every trial (scenario, rows, seed, rule, its pick, fits,
  seconds, Confirmation score) that 15 to 18 append to and read, with each rate's interval.

## Files

Research: no Toolbox file changes. The scripts go on a `research/14-verification-harness`
branch, which 15 to 18 branch from; the findings
(`.scratch/eda-helper-v0.5/research/14-verification-harness.md`: each scenario, its known
answer and how the generator plants it, a check that the reference search finds each planted
best) and this ticket's Answer come to dev.

## Done when

Each scenario's generator plants its answer and a check confirms it: TwoNN or Levina-Bickel
recover (a)'s dimension near 3 and the swiss roll's near 2; the reference search finds (e)'s
clear winner in at least 19 of 20 seeds. The harness runs a rule on a scenario in a few
minutes at 20k rows.

## Comments
