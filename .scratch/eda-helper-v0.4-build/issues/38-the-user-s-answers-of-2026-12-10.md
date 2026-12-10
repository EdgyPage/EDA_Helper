# The user's answers of 2026-12-10

Type: task
Status: resolved
Blocked by: none

## What to build

On 2026-12-10 the user answered eight questions that 0.4's 13, 14 and 36 and the CI fixes
of that day left open, taking every recommendation. One of them, the fill indicator, is built
on its own first, because CI's memory job fails until it lands; the rest are this ticket's.

- **A fill indicator that never varies on Training** (done apart, first): an accepted fill's
  `<column>_was_missing` indicator is left out when Training has no missing value in that
  column (or no filled one), with a warning in the Report, the way ticket 14 leaves out a
  text part that never varies. The memory job's wide Study failed on this: ols and logit
  refused on the constant column and the search warned on every option it tried for them.
- **Segment figures at the run's level** (13): each Segment's detectable difference is read at
  the run's level, not a fixed 95%, and a Segment whose detectable difference is larger than
  the Objective's `smallest_difference` is marked. `segments.READINGS`' `columns_of` takes the
  level and `smallest_difference`. The "few rows" rule stays as built.
- **Free-text examples on the Types form** (14): for a free-text column the Types form shows
  each example's length in characters and words and its first 40 characters, not the raw
  value.
- **The Run plan reads `suite.interaction_models`** (36): its time and memory estimate counts
  interaction fits for the best N models only.
- **Segments and Confirmation replay only the kept interaction models** (36): the replay fits
  interactions only for the models the models step fitted with them.
- **Thin slope contrasts** (CI fix of 1eee78f): the interaction screen skips a Validation
  slope contrast where a level has fewer than 2 clusters with more than one Predictor value,
  and its table says why.

- **The beginner reader's stops on the fill indicator**
  (`reports/38-fill-indicator-beginner-reader.md`): the Report warning names "the Training rows
  the models read", as `CHANGES.md` does; the "could not estimate" warning stops calling a fill
  indicator a generated term and names the sample where it was read on one; the guide says
  what a coefficient with blank errors means, and `filling-missing-values.md` lines 44-46 and
  67-68 agree with the new rule.

Kept as they are, by the user's answer: the "few rows" rule and its name; Games-Howell's
p-values from SciPy's `studentized_range.sf`.

## Acceptance criteria

- [ ] Each change above has a test that fails before it.
- [ ] The guide entries, `CHANGES.md` and the Copilot files say what changed where they name
      it.
- [ ] The tests near each change and `tests/repo` pass.

## Comments
- 2026-12-10: first bullet (a fill indicator that never varies on Training) done in b4800bd, merged as bb6686b.
- 2026-12-10, tests phase: `test_segments_detectable.py` pins each of `segments.READINGS`' `columns_of` taking `level` and `smallest_difference`, the figure read at the run's level through `segments.segment_table_of(..., level=, smallest_difference=)`, the report line naming that level, and a Segment past `smallest_difference` but within twice the every-row figure marked, its line naming the value; `test_steps_prepare.py` pins the Types form's free-text `examples` (each of the first five values' characters, words and first 40 characters, never a raw value past 40) through a prepare run; `test_run_plan.py` pins the explore plan estimate's `models` row naming the interaction fits for `suite.interaction_models` (none with `suite.interactions` 0), and `test_workflows.py`'s restart row for `suite.interaction_models` now expects `run_plan_proposal` (outside the new tests: the plan reads the key, by the user's answer); `test_steps_explore_features.py` pins `steps_explore_models._rows_and_fits_again_of` (the Segments and Confirmation replay) fitting `with interactions` only for the models step's kept `interaction_models`, and `_fills_result`'s warning naming "the Training rows the models read"; `test_interactions.py` pins `test_interactions_of` skipping a Validation slope contrast where a level has fewer than 2 Units with more than one Predictor value, its note saying so; `test_suite_models.py` pins `fit_with_warnings`' could-not-estimate sentence for a fill indicator aliased on the quantile sample (shrunk by patching `QUANTILE_SAMPLE_ROWS`, the indicator passed as generated so the rank rule drops it on any numpy): no "generated term", names the fill and the sample. Not pinned by a test: the guide's blank-errors text and the CHANGES/Copilot wording (prose).
- 2026-12-10, implement phase: `segments_detectable.columns_of(table, *, level, smallest_difference)` reads the figure at the run's level and marks a Segment past twice every row's or past the Target's `smallest_difference`, with a new `few_rows_why` column (what marked it, the level) that `report_lines_of` reads, since the Report reads the table alone; every reading's `columns_of` takes both keywords (best level and time to event ignore them); `segment_table_of` takes `smallest_difference` (default None) and the explore Segments, Confirmation and periods Leads pass it, through `run_file.smallest_difference_of` (moved from `steps_explore_grid`). Types form: a free-text example shows as "52 characters, 9 words: "first 40..."" (`steps_prepare.FREE_TEXT_OPENING`). Run plan: the plan step reads `suite.interaction_models` (`workflows.py`), and the estimate's models row's `projected_work` names up to N more fits a Target, none where a whole Run file gives `suite.interactions` 0 (the plan isn't handed `suite.interactions`, so it restarts at models, as the tests phase left it). Replay: `_kept_interaction_fits_again` fits only the kept interaction models (quantile ones rebuilt from their tables); `_keep_interaction_models` and the unused `_rows_and_fits_of` are gone. Slope contrasts: `interactions.SLOPE_CLUSTERS = 2`, and the note says "No slope contrast: ...". Could-not-estimate: a fill's indicator gets its own sentence naming the quantile sample's size. The shared unvarying warning now says "the Training rows the models read" (text parts too). Prose: guide entries (detectable-difference, quantile-regression's blank errors, filling-missing-values lines 66-68), CHANGES, `copilot/03-a-cleaning-script.md`; `guide.html` rebuilt. Outside Files (callers of changed signatures): `tests/toolbox/test_segments.py`, `test_segments_best_level.py` and the pre-existing `test_segments_detectable.py` call pass `level`/`smallest_difference`.
- 2026-12-10, review fixes: Standards 1 fixed, `suite_models.fit_or_rebuild` (fit, or rebuild a quantile model from its table) now serves both `fitted_models_of` and `_kept_interaction_fits_again`. Standards 2 fixed: `merged_fits` names the merge and a comment says why the replay fits the plain lists apart. Standards 4 fixed: `segments_detectable._why_of` takes two bools and the reach. Standards 5 fixed: `_validation_slopes_of` returns a `_ValidationSlopes` record; `SLOPE_CLUSTERS` set off by a blank line. The `filling-missing-values.md` sentence was reworded and rewrapped, and `guide.html` rebuilt.
- Declined, Standards 3: the ticket asks that every `segments.READINGS` `columns_of` take `level` and `smallest_difference`. The uniform signature is what lets `segment_table_of` call each reading the same way, and a reading that ignores them says so.
- Declined, Standards 6: each Segment caller must hand on the run's `smallest_difference`, because the figure is read in each of them; one pass-through per caller is the least that does it.
- Declined, Spec (a) estimate: `memory_warnings_of` warns of each model's own peak, which doesn't grow with how many models are fitted again. The interaction fits' operations read how many interactions the screen accepts, which is known only once it runs, so by the module's rule they go in projected work rather than the counted shares.
- Declined, Spec (a) `suite.interactions`: the user's answer names `suite.interaction_models` alone. The estimate says "up to", which stays true when `suite.interactions` is 0 and the plan isn't handed that key.
- Spec (a): `filling-missing-values.md` lines 44-47 already agree with the rule: an indicator only where it varies on the Training rows a model reads.
- 2026-12-10, wording phase: the beginner reader's report is [reports/38-beginner-reader.md](../reports/38-beginner-reader.md). Fixed: stop 1 (the Segment interval read at the run's level), 3 (the fill indicator's sentence allows a repeated term, says the coefficient shows 0 with blank standard errors, "each marking"), 4 ("blank standard errors", "shown as 0, but that 0 is not an estimate"), 6 (the plan's interaction-fits text), 7 (the module docstring says the fits are outside the counted shares and seconds), 8 (the slope-contrast note names "the level '...'" and drops "clustered"), 9 and 10 (CHANGES names the quantile fit's sample and what "kept" means), 11 (the docstring example's numbers), 12 (best level and time to event say they ignore the keywords), 13 (rewrapped); `guide.html` rebuilt. Left for the user: stop 2 and stop 5 (they change what a sentence claims).
- 2026-12-10, finish phase (blocked, not committed): still failing: `test_predictions.py` (the 26 tests that replay or load a model: `predict_quantile` multiplies a 24-column design by a quantile fit's 25 coefficients, so the quantile fit and the prediction design disagree on a fill indicator's column); `test_segments.py::test_the_segment_table_carries_each_reading_s_columns` (its planted reading's `columns_of` lacks `level`/`smallest_difference`); `test_costs.py::test_the_plan_shows_projected_work_separately_from_observed_empty_steps` and `test_run_summary.py::test_zero_counted_work_with_projected_work_and_an_earlier_rate` (call `run_plan._estimate_artifact` without its new `suite` argument); `test_workflows.py::test_the_committed_overview_is_what_workflows_draws` (`docs/workflows.md` must be regenerated for `suite.interaction_models`, an edit outside Files and outside the routine list).
- 2026-12-10, finish phase (second run): the `test_predictions.py` failures were 38's own (they pass at the base 7039790). `_rows_and_fits_again_of` replaced the replay rows' Predictor lists with the saved `setup["predictor_sets"]`, which lack the fill indicators `model_rows_of` adds where they vary on Training (bb6686b's rule), so the Confirmation's quantile ends were rebuilt on a list one term short of the models step's fit (24 against 25 coefficients). The replay now keeps the rows' own lists, the ones every fit reads. Stop 5 fixed in `CHANGES.md`: the time estimate names the interaction fits as projected work, outside the time it counts. Outside Files, routine: `tests/toolbox/test_segments.py`'s planted reading takes `level`/`smallest_difference` (changed signature); `test_costs.py` and `test_run_summary.py` pass `run_plan._estimate_artifact` its new `suite` argument; `docs/workflows.md` regenerated for `suite.interaction_models`.
- 2026-12-10, Finish: built in 4f2e847, dev merged in f24a1b4 with no conflicts (`guide.html`, `docs/workflows.md` and `dashboard.html` regenerated and unchanged). Tests near the change and `tests/repo` pass before the merge (3563); after it, `test_predictions.py`, `test_model_cards.py` and `tests/repo` pass but for `test_predictions.py::test_prediction_chunks_shrink_when_the_design_or_class_count_grows`, which fails the same way on dev alone (669d21a) on Windows, outside this ticket. Left for the user: the beginner reader's stop 2 and the declined Standards 3 and 6 and Spec (a) findings above.
