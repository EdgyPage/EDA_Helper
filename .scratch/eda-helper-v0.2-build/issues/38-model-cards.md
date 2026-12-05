# Model cards

Type: task
Status: open
Blocked by: 35

## What to build

D20 Q19, D01 Q23 and D11 Q11: a Model card per fitted model, an Artifact
`model-card:<target>-<model>-<predictors>` in two forms: a Report section in plain words, and a
JSON copy in the Data packet holding no data rows.

- **Every card**: the Predictors in order, each linked to its Lineage, with every transform's λ,
  every pooled level and every fill and indicator (ticket 35); every setting with its default
  beside it (D11 Q11); the seed and sample (and the quantile sample if ticket 23 took it); "chosen
  by `suite.only`" in a narrowed run.
- **Closed-form models** (OLS, Logit, Poisson, quantile regression, Gamma and negative binomial
  regression, log-OLS): the formula written out ("delivery_days = 2.31 + 0.42 × distance_km +
  ..."), the link function, and every coefficient with its interval at the run's level, so it can
  be rebuilt by hand.
- **The shallow tree**: its rules.
- **Every other model**: settings, seed, sample, library versions, and permutation importances
  on a stated Validation sample of 20,000 rows.

## Files

- `eda_helper/model_cards.py`, `eda_helper/suite_models.py` (the tree's rules, the coefficients'
  intervals, permutation importance), `eda_helper/steps_explore.py`,
  `eda_helper/report_explore.py`
- `docs/guide/permutation-importance.md` (new)
- `tests/toolbox/test_model_cards.py` (new), `test_suite_models.py`, `test_steps_explore.py`,
  `test_report_explore.py`

## Implements

D20 Q19; D01 Q23; D11 Q11 (every setting on the card); D28 Q15 (the fill on the card).

## Done when

- A closed-form card's formula, applied by hand to a test row, gives the model's prediction; the
  tree's rules give its predictions.
- The JSON copy holds no data row (a test reads it for every Training value).
- Scaling: permutation importance doubling the Predictors at most 2.5 times as long, its memory
  flat as Predictors double.
- The card's section and the guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
