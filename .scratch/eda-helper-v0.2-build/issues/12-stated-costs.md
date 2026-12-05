# Each method's stated cost

Type: task
Status: resolved
Blocked by: 11, G3, G11

## What to build

The stated cost of every method the Toolbox runs, as data both Python and the Dashboard can
fill in, in the form G3 settles.

- **The costs** in `rules.json`: for every `MODELS` row and every other heavy method of
  research 06's table (the test grid, the bootstraps and Unit-resampled intervals, distribution
  fits, associations, VIFs and condition indices, the four Segment kinds and their tables, the
  Periods search and gate, the effects models), its big O as text and its time and memory in
  the Toolbox's sizes (rows n, Predictors p, levels k, resamples B, trees, weeks), each with
  its source from research 06; and each Workflow step's cost, the methods it runs.
- **`costs.py`**: the one evaluator, filling a stated cost with a run's sizes, returning the
  count of work (D07 Q5: the leading terms' operations, constants dropped) and the memory in
  bytes.

## Files

- `eda_helper/costs.py`, `eda_helper/rules.json` (its costs section)
- `tests/toolbox/test_costs.py` (new)

## Implements

D07 Q5 (one unit; the cost beside each method, so a page and the estimate can't drift); D06
(each method's big O); D05 Q11 (the big O with its numbers filled in); D12's Comments (the page
computes from the shared cost data).

## Done when

- Each cost, filled in at research 06's worked sizes, gives the count its formula gives.
- Every `MODELS` row and every step of the four Workflows (and `describe`'s) has a cost; a
  test fails on a row or step without one.
- Nothing a user sees changes yet; the Definition of done.

## Comments

**Seams tested (tdd).** `costs.method_cost_of`, `costs.step_cost_of` and `costs.big_o_of`,
in `tests/toolbox/test_costs.py`, written red first (no `costs` section, `KeyError`). Each
cost is filled in at research 06's worked sizes (1,000,000 rows by 40 columns: n_tv 800,000,
n_tr 600,000, n_v and n_c 200,000, p 39, q 40, one number Target) and checked against its
formula's count:
- streamed OLS gives 2 × 600,000 × 40² + 40³;
- a GLM gives (100 + 1) passes;
- LDA reads at most the 200,000-row sample;
- gradient boosting gives about 4 × 10⁹, research's figure;
- the Validation scores give about 2.4 × 10⁹ a model;
- Kruskal–Wallis's bootstrap gives about 3 × 10¹⁰;
- log-OLS keeps 4.8 MB of residuals more than OLS;
- the day-grain Periods search over ten years holds 56 × 3,650² bytes, about 750 MB;
- a Segment table pays for its rows and for each Segment.

More tests:
- The evaluator: a size given wins over its default and over its rule; a log below 2 counts 1;
  a missing size, an unknown size, an unknown method or step is a ValueError naming it, and a
  missing worked-out size names the sizes it is worked out from.
- A step: its methods' operations each times its calls, and the largest memory; a model fit
  twice adds its fit, prediction and scores twice; a model the run doesn't fit adds nothing.
- Every `MODELS` row has a cost; every step of the five Workflows has one, and no step entry
  is left for a step that doesn't exist.
- The data's shape: every term names known sizes, every big O names each size its time reads,
  a worked-out size reads only sizes before it, and every method is a model row or is called
  by a step.
- Each size the code fixes defaults to the code's own constant (`intervals.RESAMPLES`,
  `streamed_fits.SAMPLE_ROWS`, `suite_models.FOREST_TREES` and the rest), so a change to one
  fails here until the cost follows.

**The form (G3).** `rules.json`'s `costs` section holds three things:
- `sizes`: 93 sizes, each with its meaning. A size the code fixes has a `default`. A size
  worked out from others has `least_of` (m = least of n_tr and `sample_rows`) or `sum_of`
  (`models_fit`, the sum of each model's fits). Every other size is the run's to give.
- `methods`: 69 methods, each with its big O as text in the sizes' own names, its time and
  memory as lists of terms (`coefficient`, `powers`, an optional `log` of one size, base 2,
  at least 1), and its source.
- `steps`: each Workflow step's calls, each a term with its `method`.

`costs.py` is the one evaluator. A step's operations are the sum of its calls. Its memory is
the largest of its methods', not the sum, since a step finishes with one call's rows before
the next ("Memory at size"). Operations and memory are floats, so a JavaScript evaluator
(ticket 37) gives the same numbers term by term, held with a relative tolerance.

**Choices made.**
- *Every iteration count defaults to its most* (`glm_passes` 100, `quantile_iterations`
  1,000, and the rest), as research 06 gives only the caps. So a cost is a bound, and
  quantile regression's dominates explore's models step at defaults. A caller that knows the
  passes a fit took (`StreamedFit.passes`) gives them as the size. Ticket 18's seconds per
  operation, measured per step, absorbs a steady overcount.
- *Each bootstrap branch is counted.* Cochran's switch, Mood's median past the fences and eta's
  small-group bootstrap all count, so the test grid's costs are bounds, as their sources say.
- *A tree's depth is a balanced tree's.* `boosting_depth` 5 and `forest_depth` 10, the log of
  31 and 1,000 leaves rounded up. Research 06 gives the range and says sklearn's formula
  assumes balanced trees; a test holds both to the code's leaves.
- *Each model's fits are a size of its own* (`ols_fits` and so on), defaulting to 0. The Run
  plan fills them from the Targets' types, the Predictor lists and `suite.only` / `suite.add`.
  So the models step lists every fitting model, and a narrowed run costs only what it fits.
- *The test grid is costed by kind of pair*: two numbers, a number and two groups, a number
  and three groups or more, two categories. Each kind's pairs are a size the Run plan counts.
- *Steps outside research 06* get own counts, marked so in their sources, because "every step
  has a cost" needs them. These are prepare's reading, Cleaning scripts, checks, Split and
  export, the Run plan, reading a Clean dataset, effects' Unit table, cross-product table,
  graph check and search, adjustment sets and robustness, the Period column, and describe's
  missingness profile and Confirmation pairs. The control charts are costed too.
- *describe's step costs are a first cut* for tickets 31 and 34, as its steps are stubs: p and
  p_m mean the columns described there.
- *periods' `dated_clean_dataset`* calls the ten always-run models: it fits those for its
  Leads, and nothing else.
- *A source names its library page or paper in words, with no URL.* The offline policy reads a
  URL in a string the code uses, and research 06's links stay in research 06.

**Files outside Files**, each agreed with the coordinator:
- `tests/toolbox/test_rules.py`: its `READERS` zips with `rules.json`'s sections (strict), so
  `costs.py` joins it as the costs section's reader. The section carries an empty
  `"sentences"` so every section keeps one shape.
- `eda_helper/dashboard.html`: regenerated by `python -m eda_helper.dashboard`, no code
  changed, since the page embeds `rules.json` whole (about 38 KB more).

**Rows for the one-function table.**
- A method's stated cost at a run's sizes: `costs.method_cost_of`.
- A Workflow step's stated cost at a run's sizes: `costs.step_cost_of`.
- A method's big O as text: `costs.big_o_of`.

**Code review** (fixed point a78d5ae, `review-standards` and `review-spec` on sonnet, over
the uncommitted diff).

Standards, fixed:
- The one-function rows above were added.
- The evaluator passed a `read` dict down three functions to fill as a side effect. Now
  `_sizes_named_in` returns the sizes a list of terms reads, and the helpers return only
  values.
- The step's merged sizes are named `sizes_read`.
- A missing worked-out size now names the sizes it is worked out from, not only itself.
- The rule chain in `_filled_sizes` is split into plainer branches.
- The tests' model-name set is one constant.

Standards, answered:
- The `dict[str, object]` hints on the JSON entries are the Toolbox's form for JSON
  (`rules.RULES`, `run_plan.column_types_of`). No file uses `Any`, and the standards bar
  aliases and TypedDict.
- A step's call is a term with a `method` key, so one evaluator reads both: the same grammar
  as a method's terms, which G3 asks for.

Spec, fixed:
- Each big O was in research 06's letters (I, T, s, d, A). Now it is in the sizes' own names
  (`glm_passes`, `trees`, `rows_per_tree`, `forest_depth`, `alphas`), so ticket 14 can show
  each size's number beside it, and a test holds every size a time term reads to its big O.
- The associations' 0.5 for counting pairs once is now 1, as research's O(p²·…) gives.
- Games–Howell's source now says scipy states no cost for the studentized range.
- The associations' source now says it is a bound.

Spec, answered:
- The empty `"sentences"` keeps the section's shape (above).
- The out rows' zero costs are there because they are `MODELS` rows, and the ticket says every
  row has a cost.
- The own-count methods are what "every step" needs (above).
- `dated_clean_dataset`'s ten models are right (above).

**Beginner reader**: not run. Nothing a user sees changed. The costs are data the Dashboard
embeds and nothing shows yet, and `costs.py` has no public name (ticket 14's Run summary is
the first to show a count).

**For later tickets.**
- 14: `StatedCost.sizes` gives the numbers to fill a big O with, and `big_o_of` its text.
- 18: `step_cost_of` with each `<model>_fits`, the pair kinds and `targets` filled from the
  Run plan.
- 13: changing the resamples with the level is the size `B`, given.
- 32: a setting is a size: `trees`, `leaves`, `rows_per_tree`, `boosting_iterations`,
  `sample_rows`, `knn_rows`, `elastic_net_rows`. Gradient boosting's `leaves` setting will need
  its own size beside `boosting_depth`.
- 26: a model row's stated cost is `costs.methods[<name>]`. When 26 renames `gamma` and
  `negative_binomial`, the costs' keys and their `_fits` sizes follow.
- 21's `data_quality` step adds its own cost entry, since the step test fails on a step
  without one.

**Suites.** The fast suite after the last edit, `pytest -n 6`: 4197 passed, 1 skipped, 0
failed (`tests/repo` included). No `--full` run: the ticket changes no memory, run time,
Report size or Workflow run.

## Answer

Every method the Toolbox runs has a stated cost in `rules.json`'s `costs` section. That
covers every `MODELS` row (the out rows at nothing), research 06's heavy methods (the test grid
by kind of pair, the scores' and Segment tables' Unit-resampled intervals, distribution fits,
associations, VIFs, condition indices and pruning, the four Segment kinds, the Periods' time
table, distances, search, gate, held-out tests and effects, the effects models) and own counts
for the rest of every step. Each method has its big O in the sizes' own names, its time and
memory as terms of 93 named sizes (the ones the code fixes held to its constants by a test),
and its source. Each step of the five Workflows lists the methods it calls and how often.
`costs.py` is the one evaluator: `method_cost_of` and `step_cost_of` fill a cost with a run's
sizes and give its operations, its bytes and the sizes it read; `big_o_of` gives its text.
Iteration counts default to their caps, so a stated cost is a bound. Nothing a user sees
changes; the Dashboard's page carries the data for ticket 37. Fast suite: 4197 passed, 1 skipped.
