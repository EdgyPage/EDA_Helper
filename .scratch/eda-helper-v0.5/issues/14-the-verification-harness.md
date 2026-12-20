# 14: The verification harness: planted data and a reference search

Type: research
Status: resolved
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

## Answer

Yes. [The findings](../research/14-verification-harness.md) were measured on
`research/14-verification-harness` from `fb93904`. The harness is `research/verification/`,
which calls the Toolbox's own functions. Its record, `research/verification/trials.csv`,
holds 2,052 trials. Every check of Done when passes:

- **Dimension.** TwoNN recovers (a)'s dimension of 3 (3.06 to 3.54) and the swiss roll's 2
  (1.86 to 2.10) within ±20% in 60 of 60 seeds each. Levina-Bickel does too (2.83 to 2.94;
  1.76 to 1.84).
- **The clear winner.** The reference search picks (e)'s clear winner, kNN at 5
  neighbours, in **20 of 20 seeds** at 2,000, 5,000 and 20,000 rows. Its margin over the
  runner-up is at least 1.8 Validation SEs. On the tie, its picks spread over 6 to 8 of the
  8 tied candidates, each within one SE of the best population loss.
- **Cost.** Today's halving on (a) at 20,000 rows (23 candidates over four models) takes 29
  seconds and 23 fits.

Each other planted answer is confirmed too. kNN is meaningful against the baseline exactly
where planted, in 240 of 240 runs. (a) and (d)'s best number of components is 3 in 120 of
120. (b)'s is 12 within ±1 in 56 of 60.

Changed from the plan: (e) states its own candidate grid, since a clear winner can't be
planted in the halving's random plan. Findings for later tickets:

- **For 15:** the dimension of (c), 40, and of (b), 12, reads low, as these estimators do in
  high dimension, though (c) stays above step 5's ~20. Levina-Bickel misreads (d) above
  2,000 rows, so use TwoNN. Parallel analysis over-counts on one-hot designs: it keeps 5 to
  13 components on (d), against a planted 3. Its 0 on (b) has to mean "don't reduce". The
  relative contrast grows with the rows, so its threshold needs a fixed sample size.
- **For 16:** under 25,000 Training rows, explore's loss cache already makes each halving
  candidate's fit once (35 scores asked, 24 fits). S1 would change the allowance charged and
  the path counted, not the fits or seconds.

## Comments
