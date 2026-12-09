# Capability and Pareto charts

Type: task
Status: resolved
Blocked by: 02, 04

## What to build

The fixed charts of D35, in `charts_quality.py`:

- capability: the histogram with the spec limits, the target and the fitted shape;
- the Pareto: levels by count or by a weight's sum, largest first, up to 20 bars with "Other"
  always last, a cumulative-share line; each bar's share and its interval in the table, not on
  the chart;
- each through the chart contract and the shared palette.

## Files

- eda_helper/charts_quality.py
- tests/toolbox/test_charts_quality.py (new)
- (the contract test finds this module by itself: 02)

## Implements

D35 Q4.

## Done when

- Both charts pass the chart contract; the Pareto keeps "Other" last.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: `tests/toolbox/test_charts_quality.py` pins `charts_quality.capability_chart(values, reading, column, artifact_id, *, drawn_for)` (bars, `spec-limit` per stated limit, `target`, one `fitted-shape` named in the legend: normal, else `reading.percentile.source`) and `charts_quality.pareto_chart(codes, levels, column, artifact_id, *, drawn_for, weights=None, weight_column="")` (table columns level, rows or "sum of <weight>", share, share low, share high, cumulative share; largest first; at most `PARETO_BARS` bars with "Other" last; one `cumulative` line; no interval on the SVG), each through `contract_problems_of`, `chart_functions_not_drawn` and the page palette check.
- Implement phase: built `capability_chart` (Freedman–Diaconis bars, dashed `spec-limit` lines, solid `target`, the fitted pdf scaled to rows per bin across a range holding every limit; table adds each bin's "fitted rows") and `pareto_chart` (reuses `charts_distributions.groups_of` with `PARETO_BARS - 1` shown, renames its "Other (k levels)" to "Other"; counts slice by slice; rotated level labels; right-hand cumulative-share axis). Choices left open: where the percentile method read the data's own percentiles, the curve is the best family by AIC (`fits_of`, `SHAPE_SEED = 0`); each share's interval is Wilson at the run's level, on the rows, or with weights at the effective rows from a linearised variance (equal to Wilson on rows when every weight is 1); a negative weight is refused. Refactor for the maintainer: `_frozen_shape_of` repeats the family-to-SciPy mapping in `capability._percentiles_of`; one public `shape_of(fit)` in `suite_distributions` could serve both (outside this ticket's Files). Also rewrapped one over-long line the tests phase wrote in `test_charts_quality.py` (ruff E501).
- Review fixes: the Pareto's intervals now come from the table's `charts_findings._wilson_interval`, at the effective rows rounded to whole rows (`_share_ends`; the same ends as the hand-written formula it replaces, checked at 3/14, 0/10, 10/10, 412/1000, 1/3); its rows and left-out rows from `charts_distributions._rows_per_level`, with a second slice pass only for a weight's sums; the effective-rows sum is its own `_effective_rows_of`, its input named `squared_weights`; the 4-tuple is a `_Tally` dataclass, `_pareto_svg` takes plain arguments, the Other sentence is `_other_sentence`, the legend's bar key is one `BAR_KEY`, and the coordinates are `shape_x`, `line_x`, `centre_x`, `point_x`, `share_y`.
- Declined (Standards, Repeated Switches): `_frozen_shape_of` keeps its switch; one `shape_of(fit)` belongs in `suite_distributions` beside `DISTRIBUTIONS`, outside this ticket's Files (already flagged above).
- Declined (Standards, Duplicated Code): the capability bar loop repeats `charts_distributions._histogram_marks`'s; sharing it means a public bar-drawing function in `charts_distributions`, outside this ticket's Files. Refactor for the maintainer. The two `.bar-key` CSS rules stay, each scoped to its own chart's class as the contract asks.
- Declined (Standards, Feature Envy): the names taken from `charts_distributions` are its published chart kit (Frame, axes, marks, contract), which every charts module imports the same way.
- Declined (Standards, Speculative Generality): `SHAPE_SEED` and the `"data"` branch draw the curve the capability reading rests on when it read the data's own percentiles, a case the ticket's "the fitted shape" covers.
- Declined (Spec, "Other (" check): follows `charts_distributions._other_sentence`'s convention; `groups_of` makes the overflow name, so the check belongs with it.
- `tests/toolbox/test_public_names.py` fails run alone (`best_level.py` not imported, which only `segments` imports); this change touches neither, and the test needs the whole suite's imports.
- Wording: the [beginner reader report](../reports/12-beginner-reader.md) (its absolute worktree paths written repo-relative). Fixed: the module and `capability_chart` docstrings state one rule for the curve (the normal where its Q-Q correlation is at least `QQ_CORRELATION_FLOOR`, else the family whose percentiles the indices read; at `PERCENTILE_METHOD_VALUES` values or more the indices rest on no shape and the curve is the lowest-AIC family); the capability method line gives the Q-Q correlation and the floor in place of "fits", and in the data branch says the indices read the data's own percentiles, not this curve; the title is now "Capability of <column> against its spec limits"; "fitted rows" is now "expected rows", and the caption and curve tooltip say "expected to hold"; the Pareto caption reads "one level of <column>, by its <rows>"; the Other sentence says "summed into one Other bar"; the Pareto method line names share low and share high as the interval's ends, states the rows are taken as independent, and says what effective rows are in plain words; `pareto_chart`'s docstring points to `.cat.codes` and `.cat.categories`; the `SHAPE_SEED` comment rewritten. Also `_Tally` is now spelt `@dataclass(frozen=True, kw_only=True)`, the one record spelling `tests/repo/test_one_way.py` holds (it failed on the review-fixes spelling). Left for the user: an "effective rows" glossary word and a guide entry (or a wilson-interval.md section) for the weighted Pareto interval, with `pareto_chart` in its "Runs as"; whether a lowest-AIC curve belongs on the chart where the indices rest on no shape; a pointer from the AIC and Wilson mentions to their guide entries; the process-capability entry naming the chart; the level in the "share low"/"share high" column names (the tests phase pins them); the count of negative-weight rows in the refusal (it refuses at the first slice); `>>>` examples, which no charts_* module has.
