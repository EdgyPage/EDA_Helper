# The Bayesian network row and the out rows

Type: task
Status: resolved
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

### Review

- A one-class multinomial or ordered Node gives a fit warning. The other Nodes still fit.
- Validation chooses the models using only its own complete rows. If the chosen network
  shares no complete rows in Confirmation, its score is unavailable and the remaining scores
  can still be shown.
- Explore adds network fitting work once across Targets, even for a fit that cannot be
  scored, and records the largest Target's workspace bound.
- Graph-specific pooled levels have their own table and Lineage entries. The Model card for
  each fit uses the evidence from that fit's design, and saved predictions use the same graph
  and parent encoding.
- The guide sources and Model library check are in this ticket. The check builds the guide in
  memory, and ticket 48 owns the checked-in page and the one-function table. Ticket 31 owns the
  effects fit and ticket 40 owns the per-Node formulas in the Model card.

### For CHANGES.md

- Explore can fit a Bayesian network on the latest compatible Causal graph in the Study and
  predict the Target from its direct parents.
- Explore skips named energy-based models, hidden Markov models and general Markov random fields
  on mixed data, with the reason in the Run file warnings and Report.

### Beginner reader

The [beginner reader's report](../reports/18-beginner-reader.md) tested a synthetic Explore
run with OLS, the network and all three skipped rows. The saved-model help and Report now
explain the graph parents behind the `full` label. The Guide shows Run file examples and
spells out how Explore picks a graph. The missing-Target warning names the Causal graph.
The Report distinguishes the model selection setting from the fits that ran. The Guide
names the matching regressions, clarifies where to name skipped rows and explains how
probabilities are normalized from energy weights. The Markov random fields entry gives an
example of mixed data and explains when the Bayesian network is a suitable alternative.

The model row's `Runs as` metadata still identifies the row for Guide verification. Ticket
48 can use the saved-model help and Guide example when checking the Explore notebook's
Predictor description and navigation to the Model library.

### Verification

In the focused growth tests, 250,000 to 500,000 rows at four Nodes took 1.87× as long.
Four to eight Nodes at 75,000 rows took 2.12× as long, and the peak-memory bound passed.
An Explore run selected the older compatible graph, reopened the fitted model and wrote
predictions for two new rows. Another retained the network on Validation when it shared no
complete Confirmation rows. A run with no compatible graph finished with a skip warning.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| The Study's Causal graph files, in version order | `graph.causal_graph_files`, replacing `run._causal_graph_files` |
| Warnings for named Model library rows that are out | `run_file.out_model_warnings` |

Ticket 18 uses the existing Explore runner and replay path to select and remember the Study's
compatible graph, score the Target's parent regression and preserve the original design for
the saved model. It extracts the existing out-row warning into a shared reader in
`run_file.py` so Explore's Report and the Run file use the same sentence. This read-only
extraction is a narrow exception to that file's ticket 03 reservation. The Run file's shape
and allowed settings are unchanged.
