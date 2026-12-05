# The Bayesian network row and the out rows

Type: task
Status: open
Blocked by: 04, 15, G9, G22

Blocked by 04 for `rules.json` and 15 for `suite_models.py`.

## What to build

D21 Q6 and Q8: four new Model library rows.

- **`bayesian_network`** (Q6), in `bayesian_network.py` and joined to its row in
  `suite_models.MODELS`:
  - all five Target types; it runs when named and in effects once a graph exists, as G9
    settles; its family is G22's;
  - each Node's columns fitted on its parent Nodes' columns with what the Toolbox has: OLS for
    a number, Logit for yes/no, Poisson for a count, and the multinomial or ordered Logit on
    the 200,000-row sample;
  - the Target predicted by its own regression on its parents; inference from children is out;
  - its stated cost the sum of its Nodes' (04); its guide entry "Bayesian network on the drawn
    graph".
- **The out rows** (Q8, D01 Q25): energy-based models, HMMs and general Markov random fields
  on mixed data, each with its reason. A named out row is skipped with 03's warning, never
  refused at fit, so the run goes on; the Report lists what was skipped with the Run file's
  warnings, and the guide's Model library page shows the reasons (built from `MODELS` at 48).

## Files

- `eda_helper/bayesian_network.py`, `eda_helper/suite_models.py` (the rows; an out row
  skipped)
- `eda_helper/rules.json` (its models section: the four rows), `eda_helper/dashboard.html`
  (regenerated)
- `tests/toolbox/test_bayesian_network.py` (new), `tests/toolbox/test_suite_models.py`
- `docs/guide/`: new entries for the Bayesian network on the drawn graph, energy-based models,
  HMMs and Markov random fields

## Implements

D21 Q6, Q8; D01 Q25; G9, G22.

## Done when

- On a planted graph with known regressions, each Node's fit recovers its coefficients, and the
  Target's prediction uses only its parents.
- Each out row named in `suite.only` is skipped with its reason, and the run finishes.
- `tests/repo/test_build_guide.py` holds the Model library page to the new rows.
- Scaling along Nodes; memory flat as Nodes double.
- The guide entries and warnings: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
