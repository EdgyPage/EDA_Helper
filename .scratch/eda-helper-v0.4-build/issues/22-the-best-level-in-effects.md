# The best level in effects

Type: task
Status: resolved
Blocked by: 05, 06

## What to build

D48 in effects: a category exposure gets each level against the best by
`best_level.py`, adjusted by the drawn graph's adjustment set, in place of today's refusal,
worded inside "If the drawn graph is right".

## Files

- eda_helper/steps_effects.py
- eda_helper/effects_models.py
- eda_helper/report_effects.py
- eda_helper/wording.py
- tests for each

## Implements

D48.

## Done when

- The old refusal is gone; a synthetic exposure with a planted best level is read correctly.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: pins the seams `effects_models.node_effects_of(..., better_of: dict[str, str] | None = None)` (Target to "higher"/"lower") and a new `NodeEffect.comparison` (`best_level.BestLevelComparison`, None for other exposures), and `wording.level_against_best_text(compared, reference, *, exposure, target, difference, interval, direction, level=0.95, is_best=True)` (the clause inside `graph_conditional_sentence`, "site east, the best site", or "the site with the most rows" with `is_best=False`; a direction other than "higher"/"lower" raises ValueError). Tests: `test_effects_models.py` "A category exposure: each level against the best" (planted best read after the adjustment set on data a confounder steers, missed when the graph leaves it out, a rate Target, the claim's wording, no `better`), replacing the old refusal's test; `test_wording.py` "A level against the best level"; `test_steps_effects.py` and `test_report_effects.py` a `finished_with_sites` run (site an exposure, planted shifts, `better: "lower"` on delivery_days, none on late), read through the node-effects table's `claim`/`sentences`/`note` and the Report's Target section. The Run file's `better` key is ticket 03's: until it lands, `test_steps_effects.better_allowed()` patches `run_file.TARGET_KEYS`/`OPTIONAL_TARGET_KEYS` so steps can read `better` from each Objective Target; remove it when 03 adds the key.
- Implement phase: `effects_models` now reads a category exposure through `_level_comparison_of` in place of the refusal: the Target less what the adjustment set explains (a least-squares fit beside the levels, that part's mean added back; the Target itself when nothing is held) goes to `best_level.comparison_with_best` as `values`, so the MCB difference is the adjusted one. `node_effects_of` takes `better_of`, which `steps_effects._effects_of` (now given the Objective, not `units_of`) reads with `_better_of` from each Objective Target's `better`. Choices the ticket left open: the effect's `estimate`/`interval` are the named level furthest from the reference (`contrast` names the pair, `model` is `MCB`, `standard_error_kind` "classical", no sensitivity or minimal-set estimate); `p_value` is the comparison's overall test, so it joins the Target's Benjamini-Hochberg family and its Test ledger entry, with a sentence saying it is one overall test; the claim is the first level against the reference with what is held fixed, each other level its own conditional sentence, then levels tied for best and the comparison's warnings; a yes/no Target is adjusted as a share (linear probability), its differences in percentage points, and `_read_as_a_rate` blanks its row spread and sets `SPREAD_NOTE_FOR_A_RATE` since it reaches best_level as floats; a Target that takes one value refuses (scipy's Dunnett warns on it); a keyless exposure Node isn't clustered by day here (Dunnett pools rows); a graph with no path writes the levels as a check. Claims link `comparison-with-the-best` in place of `percentile-contrast`; the Report's estimates paragraph and the node-effects caption say how a category reads. The Target refusal (`_target_values_of`) no longer speaks of exposures. Renamed the tests phase's over-long test name (E501) in `test_effects_models.py`.
- Review fixes (Standards): fixed (2) `_level_comparison_of` hands `comparison_with_best` the levels as `pd.Categorical.from_codes` (integer codes beside their names, never a row-long text array) and counts levels with `np.bincount`; (3) added `test_a_category_exposure_s_comparison_time_scales_as_rows_double` (slow, scaling; 1.69x observed at 250,000 to 500,000 rows) - the loops over levels run over at most `best_level.LEVELS_SHOWN` (8) rows of the comparison's table, so no level-count test is added; (4) `_read_as_a_rate` renamed `_rate_comparison_of`; (6) the nested expression is an `if` setting the frame first; (7) `_level_clause_of`'s confidence parameter is `confidence`; smell (Duplicated Code) the `scale` maths is done once on the compared rows, so `_level_clause_of` and the effect read them as they are.
- Review answers (Standards): declined (1) the guide entry exists, `docs/guide/comparison-with-the-best.md`, written by ticket 06; (5) `_better_of` belongs beside `run_file.target_units_of`, but `run_file.py` is outside this ticket's Files and ticket 03 adds the `better` key, so it is for 03's builder to move it there with its one-function table row (left to the maintainer); smells Data Clumps/Shotgun Surgery: `better` travels as `units` and `is_yes_no_target` already do through the same four functions, and bundling them is a refactor of the whole effects path, not this ticket's; Feature Envy: the columns read (`level`, `difference`, `low`, `high`) are `BestLevelComparison.table`'s documented contract; Divergent Change: `NodeEffect`'s docstring says what `estimate`, `interval`, `contrast`, `model` and `p_value` hold when `comparison` is set, and the effects table and Test ledger read one record for every exposure. The `pd.Categorical` it now passes works through `pd.factorize`, though `comparison_with_best`'s hint says `np.ndarray`; widening that hint is outside Files (best_level.py).
- Review answers (Spec): `keep_levels` (the Run file's levels to keep) is deferred to ticket 03, which owns that Run file key; until then the comparison keeps the 7 levels with the most rows plus "Other", with best_level's warning. The beginner reader's report is the finish phase's, not this one's. The disclosed choices in (b) stand as the Implement phase's answers to what the ticket left open.
- Wording: the [beginner reader report](../reports/22-beginner-reader.md) (its absolute worktree path written repo-relative). Fixed: the claim now names the level the estimate is (the furthest from the reference), the other levels following, so the headline sentence and number agree (stop 1); the overall test's sentence names it (a one-way ANOVA on the Target with what is held fixed taken out) and says it is not any one level's difference (stop 3, in part); "set for every level at once" now "made wider so that all the intervals hold together, not just each one alone"; the Report's estimates paragraph and the node-effects caption say the estimate is a difference, name the level with the most rows where no direction is better, and the caption says a category's row has no minimal-set estimate, sensitivity or E-value (stops 2, 8); `level_against_best_text`'s docstring on how `reference` is named (stop 10). Left for the user: the chart caption's category dot (stop 5, `charts_findings.py`, outside Files); "total-effect model (MCB)" and `model` MCB (stop 4); the Confirmation sentence's "same step" when the pair is found again (stop 6); "the best site" said flatly beside ties (stop 7); the overall p in the Benjamini-Hochberg family and the "Effect:" line's p beside the furthest level's difference (stop 3); the guide entry's chi-square for a yes/no Target on the effects path (`docs/guide/`, outside Files).
