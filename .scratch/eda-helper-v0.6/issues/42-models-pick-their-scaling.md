# 42: Models pick their scaling, and features are made from scaled columns

Type: task
Status: open
Blocked by: 25, 33, 43

## What to build

Added 2026-12-25 by [D27](../decisions.md#d27---models-pick-their-scaling-and-features-are-made-from-scaled-columns).

**Today** (read on `dev` at `77b3d870`): elastic net, the linear SVM and SVR, the kernel SVM and kNN scale every column by
its mean and spread, always. Nothing else is tried. The search turns the rote features on or off together, by two
stand-ins: a boosted tree for the trees, and a plain regression, which scaling can't change, for the rest. A skewed
column is normalized only by prepare's Proposal, once accepted, and no stage compares it with the raw one.

**1. Each model picks its own preparation.** A stage of the search tries, for each model whose fit depends on scale:

- **standard:** mean and spread, as today, and the plain fit's;
- **robust:** median and interquartile range, for columns with extreme values;
- **normalized:** each skewed number column straightened first (Box-Cox, or Yeo-Johnson where it holds zeros or negatives,
  its setting learned from Training), then scaled.

A model whose predictions can't change with scale is told so and tries only what can change it: a plain regression can
gain from **normalized**, and a tree from none of them. No fit is spent on an option that gives the same predictions.

**2. Features are made from scaled and normalized columns in the sweep.** For each engineered feature that its inputs' scale
can change, the sweep offers it made from the raw columns and from the prepared ones: products, splines, distances and
clusters, components, and group aggregates of a skewed column. One that can't change (a date part, a count, a bin by
rank) is offered once. Only
features the sweep makes today: no new kind is added here, and the rest of the transform funnel is
0.7's ([D29](../decisions.md#d29---the-transform-funnel-waits-for-07)). A ratio stays as 43 leaves it.

**3. Each model that depends on scale chooses for itself** whether to read the rote features, and which form, in place of
taking the regression stand-in's answer.

**Rules that hold.** Everything is learned from Training rows alone, and inside a fold where a setting is chosen by folds.
Each option is judged on Validation with today's rule for that stage, and Confirmation chooses nothing. A pin in the Run
file still fixes any of them. The Model card and the Report say which preparation each model took, what the others scored,
and give effects in the column's own units.

**Measure while building.** On 43's generator, with skewed columns, extreme values, very different scales, products of
skewed columns, and none of these: what each part gains on Confirmation, what it costs in fits and time, and how often it
picks other than **standard** where nothing is planted. If picking by the smallest loss does harm on noise, use the rule
for Predictor lists: today's preparation stays unless another is shown better.

## Files

`search.py`, `steps_explore_search_candidates.py`, `steps_explore_search_lists.py`, `steps_explore_search_fits.py`,
`steps_explore_features.py`, `features.py`, `interactions.py`, `suite_models.py`, `suite_transforms.py`, `reduction.py`,
`rules.json`, `run_file.py`, `dashboard.py`, `model_cards.py`, `model_weights.py`, the Replay script's functions, the
Report's explore pages, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: a skewed column that helps only when normalized is found and used by a scale-sensitive model; a planted product
  of two skewed columns is found from its prepared form; extreme values make a model take **robust**; a tree spends no fit
  on scaling; nothing is learned from Validation or Confirmation rows.
- The measurement is here, with counts and intervals, and the rule that follows.
- Every new preparation has a function in the Replay script and in the weights, or 25's test fails.
- Its cost in fits, time and memory is bounded by a scaling test. The beginner reader has read the change.

## Comments
