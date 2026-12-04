# Each Node's effect

Type: task
Status: open
Blocked by: 10, 11, 14

## What to build

`eda_helper/effects_models.py`: one total-effect model per Node and exposure, never one big
regression read as every effect.

- Several exposures per Node, each estimated separately, with the adjustment set ticket 14
  reads from the graph; a standardized OLS (numeric Target) or Logit (yes/no) estimate with
  robust standard errors, clustered by day where a keyless Node joined by time, with a warning
  below 30 clusters.
- A continuous exposure's effect from its 25th to its 75th percentile, in business units first.
- Sensitivity: the E-value for a yes/no Target and the robustness value for a numeric one, both
  starting "source checked: no" until ticket 53 checks their formulas.
- Effects per named Segment, Benjamini–Hochberg across them; effects under each graph of the
  run's list side by side, one multiplicity family.
- Every effect worded inside "If the drawn graph is right and complete, …" (ticket 21), with the
  share of Units that dropped out; "Units passing on days with…" for keyless Nodes. No
  direct/indirect split.

## Files

- `eda_helper/effects_models.py`
- `tests/toolbox/test_effects_models.py`
- `docs/guide/` entries for the total-effect model, the E-value and the robustness value

## Implements

v1-22 (one total-effect model per Node; O-set adjustment; standardized OLS or Logit with robust
SEs; no direct/indirect split; cluster SEs on the bucket; E-value and robustness value; the
wording); v1-21 Accept B (25th to 75th percentile; warning below 30 clusters; no
direct/indirect; E-values once checked), Q39 comment (several exposures per Node), Q68 (side by
side, one family), Q71 (clustered by day), Q72 (drop-out share); v1-25 Q78 (per named Segment,
BH across).

## Done when

- Tests hold, on synthetic data drawn from known graphs with known effects: the estimate's
  interval covers the true effect with the O-set and misses it when a collider is adjusted; the
  cluster warning fires under 30; every sentence passes the banned-wording check as effects'.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The wording and guide entries
  are what a user sees: the beginner reader reads them.

## Comments

- **From build 21 (wording, `6eb6189`):** an effect claim that runs past one sentence needs `inside_conditional=True` for its later sentences. Research 22's E-value sentence "For the CI to include no effect" is banned: write "to include zero".

- **From build 24 (findings graphs, `391f3ff`):**
  `effects_chart` takes one table with a row per graph, Node and
  exposure: `graph`, `node`, `exposure`, `contrast` (such as "from 8 to 14 staff, its 25th to
  75th percentile"), `estimate`, `low`, `high` (the Target's change across the contrast, in its
  units), `n`, and optionally `note` (why one wasn't estimated, the estimate NaN).
