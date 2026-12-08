# The model curve in the Graph menu

Type: task
Status: resolved
Blocked by: 06, 14, 18, G18

Blocked by 18 for `rules.json`.

## What to build

D32 Q14: "model curve" (model by Predictor) joins the Graph menu, so a person can ask for any
model curve beyond the five drawn by default.

- **The menu row** in `rules.json`'s menu section and `graph_menu.py`: the kind, what it takes,
  its sketch, its guide entry (14's).
- **A request** in G18's form, drawn by `go()` with no step rerun, from the run's saved model
  (v02b-42's loader, called by the runner), with 14's curve data and 06's graph.
- A request whose model or Predictor doesn't fit is refused, naming the kinds that fit (D13,
  reading R8).
- The Dashboard's graph panel offers it as G18 settles.

## Files

- `eda_helper/graph_menu.py`, `eda_helper/run.py` (loading the model for a model curve
  request)
- `eda_helper/rules.json` (its menu section), `eda_helper/dashboard.html` (regenerated)
- `tests/toolbox/test_graph_menu.py`, `tests/toolbox/test_run.py`

## Implements

D32 Q14; G18.

## Done when

- A model curve request draws the same curve the models step draws for that model and
  Predictor.
- A misfit request is refused with the kinds that fit.
- The Dashboard's page is what `dashboard.py` builds, and the parity tests pass.
- The menu's new row and the refusal: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

If G18's answer has the Dashboard's panel list the run's models, `eda_helper/dashboard.py` joins
this ticket's Files; 03 is its only other owner, so nothing else moves.

- The tests first reached the old Graph menu refusal from a run with fitted OLS
  models. The new request uses the Leaderboard fit name. A bare model name selects
  its full fit, matching `run.model()`. Equivalent requests that include Validation
  share one graph ID. The Dashboard lists the fits from the run's model index.
- The runner loads one requested fit at a time. The report passes its Validation
  curve to the existing chart function and includes its styles and Guide link.
  The Run-file check and existing loader share the full and pruned choices.
- [Beginner reader](../reports/32-beginner-reader.md). The picker now explains
  where to find a model curve, which columns to choose, and what distinguishes
  full and pruned fits. A refusal names other **graph** kinds for those columns.
- Rendering growth check. With the same 2,000 sampled rows and up to 50 individual
  lines, a source population of 500,000 rows took 0.95 times as long to render as
  250,000 rows. The fixed-work check also compares the rendered data at both sizes.
- Merged the shared chart from `dbcd1e0` without conflicts. It uses “mean”
  in the Report and labels the yes/no axis as a predicted chance. The Graph
  request caller passes the fitted Target type to the same chart.
- Shared replay in `steps_explore.py` and `predictions.py` reads the recorded
  Causal graph and rebuilds the original Target and direct-parent design. For
  ordinary fits it uses the same shared Validation filter as the default chart.
  Network fits use the original graph design and the fitted estimator. A Graph
  request refuses an unreadable fit or a missing graph record. Other model
  loader callers keep their existing refit behavior.
- Follow-up tests first. Missing graph parents exposed different requested and
  default OLS predictions and an unexpected Bayesian network refit. Seven
  Graph request tests now pass. The planted OLS and Bayesian requests match
  their default prediction CSVs byte for byte, and a guard forbids a network
  refit. The yes/no case checks the actual SVG axis. The generated Reports pass
  the honesty checks. Fifteen loader and Bayesian network neighbor checks passed.
- Measured the changed replay separately, with the graph Target, two direct
  parents and Split read from disk and zero network fits. Doubling 250,000 to
  500,000 rows took 1.69 times as long. Python-traced peak grew from 4.31 to
  8.22 MiB (1.91 times). The earlier chart-only result covers the unchanged
  request rendering path.
- Independent follow-up Spec and Standards reviews verified the shared design,
  no-refit behavior and chart call. The missing-graph and unreadable-fit
  refusals now describe where to recover the fit record or library versions.
  The updated [beginner-reader report](../reports/32-beginner-reader.md)
  confirms the earlier stops were addressed.
- The 793 focused tests passed with one skip. Two Dashboard fixtures fail on
  the branch base as well because their saved model menu and cost expectations
  predate current Model library rows. The generated Dashboard parity assertion
  passed, and Node reproduced the fit-specific IDs, duplicate warning and yes/no
  picker behavior. The three active Guide builder tests passed. Ticket 48 owns
  the committed Guide regeneration.
- The six Example Explore checks passed, including Report wording, citations,
  Report size, checkpoint rebuilding and per-step memory. Its Report was
  3,039,703 bytes. The new model-curve requests were exercised separately in the
  planted Reports. The staged local-path, offline policy and code audit checks passed.
- After integrating the shared chart, the final focused batch passed 799 checks
  with one platform skip, and all three default-model-curve Report checks passed.
  The two Dashboard fixtures already failing at the original branch base were
  kept outside the final batch.

- For CHANGES.md: Request a curve from a finished Explore run by Target,
  Predictor and fitted model, including its full or pruned Predictor list.
