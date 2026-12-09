# Experiment charts

Type: task
Status: resolved
Blocked by: 15 (widened by the user, 2026-12-08)

## What to build

D37 Q10's graphs, in `charts_experiment.py`: the main effects plot, the interaction plot,
a Pareto of standardized effects, the half-normal plot with Lenth's PSE for an unreplicated
design, and the residuals' Q-Q and against-fitted plots.

## Files

- eda_helper/charts_experiment.py
- tests/toolbox/test_charts_experiment.py (new)
- (the contract test finds this module by itself: 02)

## Implements

D37 Q10, Q11.

## Done when

- Each chart passes the chart contract.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: `tests/toolbox/test_charts_experiment.py` pins six public chart functions of `charts_experiment` (`main_effects_chart(columns, design, target, artifact_id, *, drawn_for)`, `interaction_chart(columns, design, target, first, second, artifact_id, *, drawn_for)`, and `effects_pareto_chart`, `half_normal_chart`, `residuals_qq_chart`, `residuals_fitted_chart`, each `(result: designs.DesignEffects, artifact_id, *, drawn_for)`), fed by `designs.design_of`/`effects_of` on synthetic 2^3 and A/B/n data: the chart contract, Y-by-X titles, the Source line, the palette, each chart's data table (level means with intervals; cell means; effects in units with intervals and `standardized`, largest first, by Lenth's PSE when unreplicated; half-normal `size`/`quantile`), refusals (a non-Factor or repeated Factor; a half-normal of a replicated design), and at most `MOST_POINTS` dots for a 200,000-row fit's residual graphs.
- Implement phase: wrote the six chart functions in `eda_helper/charts_experiment.py` (one `_chart` builder, an `EXPERIMENT_CSS` piece with one line/dot class per palette series). Choices the ticket left open: level means carry t intervals; a non-Lenth Pareto standardizes each effect by its interval's half-width (the critical value behind the interval, t at the residual or cluster df or z for a Logit, isn't recorded in `DesignEffects`), so its line is 1, while an unreplicated one uses effect/PSE with the line margin/PSE; the half-normal plot draws |effect| up against the half-normal quantile at (i-0.5)/m, with the noise line (slope PSE) and Lenth's margin, naming only effects past the margin; the interaction plot refuses a second Factor of more than 8 levels (`SERIES_COLOURS`, the palette's series); residual graphs draw a stated sample of `MOST_POINTS` with seed `RESIDUALS_SEED = 0`. Left outside Files: Statistics guide entries for the half-normal plot and Lenth's PSE, if 15 didn't add them (`eda_helper/guide.html`).
- Review fixes: `_chart` takes `[] if legend is None else legend` and has a full docstring; `_scatter_frame` has one; `_frame_ticks(across=)` is split into `_y_ticks` and `_x_ticks`; `_dots` zips its arrays instead of `range(len(...))`; the main effects and interaction charts name `drawn = int(present.sum())` once; `SERIES_COLOURS` and `RESIDUALS_SEED` are private (`_SERIES_COLOURS`, `_RESIDUALS_SEED`), as only this module reads them.
- Declined (standards, `_dots` loop needs a scaling test): it steps over a stated sample of at most `MOST_POINTS` marks, a count that doesn't grow with the rows, and `test_a_large_fit_s_residual_graphs_draw_a_sample_and_say_so` holds the cap at 200,000 rows; the standard allows chart modules a mark per point of a bounded count.
- Declined (standards, `_chart`'s many arguments and `_mean_marks`' style strings): a record for them would be a second shape beside the other chart modules' builders, which pass the same pieces as arguments; better done across all chart modules at once than here.
- Declined (standards, repeated caption/source/`_chart` calls across the four effects and residual charts): each caption and title differs, and the shared `source_line_of(...)` call is one line; a helper would hide which columns each chart names.
- Declined (standards, fold `_units_words` and `_effect_text`): they answer different questions, a sentence's unit name (falling back to "X's units") and a number with its unit (none when unknown); `effects_models` has no such helper.
- Declined (standards, `_pareto_bar` takes a dict row): it reads one row of the Pareto's own data table, whose columns the function names; a separate record would duplicate that table.
- Declined (standards, `CSS = [EXPERIMENT_CSS]`): each chart module exports its pieces as `CSS` (`charts_models.CSS` is also one piece), which the page assembly reads.
- Spec, for the user: the interaction plot's refusal of a second Factor of more than 8 levels (the palette's 8 series colours) and the non-Lenth Pareto's standardizing by interval half-width (its line is 1; `DesignEffects` doesn't record the critical value) are choices the ticket left open, disclosed above; the user decides whether they stand.
- Spec, guide: `docs/guide/lenth-pse.md` (from 15) covers Lenth's PSE but no entry covers the half-normal plot or the Pareto of standardized effects; `docs/guide/` is outside this ticket's Files, so it is left for the maintainer (the map has each ticket write its own `docs/guide/*.md`; `guide.html` is 35's).
- Spec, beginner reader: not run in this phase; the finish phase runs it and links its report here.
- Wording: the [beginner reader report](../reports/20-beginner-reader.md) (its absolute worktree paths written repo-relative). Fixed: the module docstring's first line now names what the six charts draw (effects, their sizes, the residuals), not "the groups' balance"; `effects_pareto_chart`'s docstring says separately what each effect is divided by and where the line sits; the Pareto caption says a bar's length is the effect's size and its sign is in the data table and tooltip; the half-normal docstring defines Lenth's margin and points to the lenth-pse entry, its method says "Lenth's margin", and its caption's "stand out from it" is now "from the noise"; the half-normal refusal says which case applies (yes/no Target, or replicated or a Factor of more than 2 levels); the main effects method says each level's interval is from that level's rows alone, holding the other Factors' spread, not the effect's interval; the Q-Q caption reads "are what normal residuals give" and "the normal shape they assume"; the residuals-against-fitted caption reads "are what a right fit gives", "suggests a term is missing", "grows with the fitted value"; the interaction caption and both docstrings read "by more than their intervals allow, suggest". Left for the user: the Lenth line against the 1-df interval on an unreplicated design (stop 3); which level is first, and the effect's sign (stop 4); "percent" for an effect of a percent Target (percentage points); `number_text`'s digits and `level_text`'s "95.0%"; guide entries for the half-normal plot and the Pareto of standardized effects; the interaction legend naming its Factor (the tests phase pins `["hi", "lo"]`); a way out when both Factors have more than 8 levels; the residual graphs of a 1-df fit; Lenth's sparsity assumption behind "stands out"; the non-Lenth Pareto's line called a size; the main effects caption reading steepness without the intervals.
