# 01: Where explore's search departs from AutoML's best practice

Type: research
Label: wayfinder:research
Status: resolved
Blocked by: -
Findings: [01-automl-best-practice](../research/01-automl-best-practice.md), from `research/v06-01-automl-best-practice` at `53cdc0a`.

## Question

Explore's search was worked out from first principles. Set beside AutoML's published practice, where
does it have gaps, where does a rule of thumb decide what the data could, and what is worth changing?

- Read the search as built on current `dev`: the Target gate, the Predictor lists, rounds, halving,
  the budget, the choice of a list and of a model, the runner-up check and Confirmation.
- Compare with the primary sources of at least AutoGluon, auto-sklearn, H2O AutoML, FLAML and TPOT, and
  with the benchmark papers. Cover: one Validation part against repeated or nested cross-validation;
  ensembles and stacking; the winner's curse in the choice; warm starts and portfolios; feature
  generation inside or outside the search; early stopping; and small data.
- **How much proof should a better-scoring option need before it is used?** 0.5's 56 and 81 meet this
  for a Family's list. Say what each system does and what theory supports.
- List every fixed threshold in the search, and say which could be measured on the Study instead.
- For each gap: the evidence, the change proposed, what it costs in fits and memory under this map's
  limits, and how to test it on planted data. Rank them. Say where explore is already sound.

## Answer

The search is sound at its core: Confirmation chooses nothing, plain fits stay ranked, whole Units are
read, comparisons are paired, and every list is measured. The gaps, ranked by the findings:

1. **The Target gate can stop a search that would have worked.** Let a plain fit that beats the baseline
   overrule a refusal. No new fit.
2. **A pair needs a main effect to be tried.** FAST, the published method, has no such rule. 02 and 09.
3. **The search chooses by the median miss, a noisy measure.** Choose by the mean, report the median.
4. **It asks for proof before it uses an option.** None of the five systems does. Use the lower loss to
   choose, and the interval only to claim "better". 10 settles this after 0.5's ticket 81.
5. Use folds of Training where Validation can't separate two lists.
6. Boosting's early stopping splits Units above 10,000 rows. The size of the harm isn't measured.
7. Try every Family on every list.

Advised against: stacking, a blend as the pick, learned warm starts, nested folds and refitting on
Validation rows.

3 to 5 rest on hand-written lists, one of them the true one, and number Targets only. That favours a
rule that leaves the full list readily, so they are proposals to test and not results to build on.

**The maintainer's check of 1**, on the Toolbox's own gate at `8b59d26` with fresh seeds, boosting alone
as the plain fit, and 38 noise columns:

| Target | Training rows | Gate keeps | Boosting beats the baseline | Refused though it does |
|---|---|---|---|---|
| A pair only | 1,200 | 7/30 | 20/30 | 14/30 |
| A pair only | 3,000 | 9/20 | 20/20 | 11/20 |
| Pure noise | 1,200 | 1/30 | 0/30 | 0/30 |
