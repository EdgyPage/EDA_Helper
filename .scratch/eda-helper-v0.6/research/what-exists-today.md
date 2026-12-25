# What exists today

Read from the code on 2026-12-23, at `24341d3`, by two agents. Nothing was run but the inspection of
one cached run. Items marked **checked** were read again by the maintainer. Line numbers move.

## Nodes and interactions

- **Checked.** Explore reads one Clean dataset per Target and refuses if none holds every Predictor
  offered (`steps_explore_dataset._profile_of_target`). It never joins Nodes.
- **Checked.** Effects builds one row per Unit across Nodes (`units.unit_table_of`), and no other
  Workflow calls it. Its OLS holds no product of terms (`effects_models._ols_estimate_of`).
- **Checked.** Explore scores every pair, then keeps one only if either Predictor has a main effect
  (`interactions._screened_pairs_of`).
- RuleFit's rules, at most 10, skip that check. Pairs and rules share a top 10 by default.
- The Unit table keeps each column's last value before the outcome. A Node with no Unit key joins by
  day alone, and the code warns that a Unit may take another site's value.
- A Unit missing from an adjustment Node drops out of that estimate.
- Effects can be estimated by Segment. No test of the difference between Segments was found.
- The interaction information test labels Predictors after the search. Nothing found feeds its pairs
  back as candidates. In 0.5's research 27 it found the planted pair in 240 of 240 samples, on
  single tables, and no test split a pair across Nodes.
- The graph check and the graph search use partial correlation. That they miss a pure interaction is
  inferred from the measure, not measured.
- The refusal of a child of the Target as a Predictor runs only in effects.

## What a run saves of a model

- **Checked.** The saved model is a pickle of the Toolbox's `FittedModel`, so it opens only with
  `eda_helper`. It stays out of the packet, since kNN and the baseline hold Training values.
- **Checked.** Prediction on a new file is refused for a model that reads group aggregates, or lags
  and rolling windows, since those need reference rows.
- **Checked.** No use of a hash on Raw data was found.
- **Checked, from the docstring.** A row missing a number Predictor of any list is left out of every
  model unless it is filled, so one model's rows depend on every list.
- The Model card and `model_cards.design_of` and `refit_of` make a model again with no search, from
  the Clean dataset and with Toolbox code.
- The packet holds no rows, no row's Split part, no cleaning script and no row's prediction. It does
  hold unrounded scores as CSV.
- By one agent's count, 25 models can be fitted: 12 near a plain library call, 13 with code of the
  Toolbox's own.
- Seeds are on each card. Thread settings aren't recorded, and library versions only on some cards.
- Not known: whether a refit gives the same bits on another computer or library version.

## From 0.5 since

Ticket 56 made a Family change its Predictor list only where the paired Validation interval shows the
other list better. On the small example Study the chosen model for `order_value` went from a median
miss of 46.21 to 48.71 on Confirmation. 0.5's ticket 81 measures whether that is chance or a cost.
