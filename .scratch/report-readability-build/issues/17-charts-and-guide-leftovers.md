# 15's leftovers outside the Report files: two refactors and the reader's stops

Type: task
Status: resolved
Blocked by: 15

## What to build

15's build and its three beginner-reader passes
([first](../reports/15-beginner-reader-first.md), [second and third](../reports/15-beginner-reader.md))
left these in files no other ticket owns. Each is the maintainer's call:

- **One horizontal-bars helper**: `method_scores_chart`, `_pareto_bar` and the copy in
  `charts_distributions.py` draw the same bar row; make one helper and call it from each.
- **One designs reader of a term**: a term's Factors and an alias line's terms are read in
  three places (`report_experiment._is_interaction`, `report_experiment._alias_line_names`,
  `steps_experiment._factors_named`), and `entry.note` holds two meanings. Make one reader
  in `designs.py` and call it from each.
- **The reader's stops in these files**: the forecast graph's title and axis
  (`charts_time.py`); the ahead line's wording (`forecasting.py`); "CI" in `effects_models.py`
  (D21: one name for an interval); `report_prepare.py`'s module docstring; the Statistics
  guide entries the readers name (`docs/guide/`, then `tools/build_guide.py`).

## Files

- eda_helper/charts_distributions.py, charts_models.py, charts_experiment.py, charts_time.py
- eda_helper/designs.py, report_experiment.py, steps_experiment.py (the term reader only)
- eda_helper/wording.py, report.py, report_explore_grid.py, report_library.py, suite_tests.py
  (the interval's name only)
- eda_helper/forecasting.py, effects_models.py (the words only), report_prepare.py (the
  docstring only)
- docs/guide/, eda_helper/guide.html (regenerated)
- tests for each

## Done when

- The bar row is drawn by one helper; a test reads that each chart calls it.
- A term's Factors are read in one place; the three callers' tests pass unchanged.
- No page says "CI"; each named reader stop is fixed or answered in Comments.

## Comments

- 2026-12-18, tests phase: the bar row's seam is `charts_distributions.bar_row(name, value,
  tip, top, frame, *, shade="bar")` (its marks, and a spy on each chart module's `bar_row`
  holding every `rect.bar` of the level counts, the Split's parts, the methods' scores and the
  Pareto); the term reader's is `designs.factors_of(term, factors)` and
  `designs.aliased_terms(line)`, with an `ast` check that `report_experiment` and
  `steps_experiment` split no " x " or " is aliased with " themselves; the words' are
  `charts_time.forecast_chart(..., taken_by=)` ("Sum of orders by week, with its forecast"),
  `forecasting.forecast_of`'s ahead line ("is expected"), `effects_models`' sentences ("95%
  interval", never "CI"), `report_prepare.__doc__` and the weekly-line, Pareto and four
  effects guide entries (`tests/repo/test_guide_and_glossary_wording.py`). Routine: the
  "95% CI" expectations of effects' own sentences in `test_effects_models.py`,
  `test_steps_effects.py` and `test_report_effects.py`, and forecasting's "are expected" in
  `test_forecasting.py`, now say "95% interval" and "is expected". Outside Files: "CI" is
  still written by `wording.level_words(..., "CI")` and its callers in `report.py`,
  `report_explore_grid.py`, `report_library.py`, `suite_tests.py` and `steps_experiment.py`
  (and quoted by the guide entries of those tests), so "no page says CI" needs them too.
- 2026-12-18, implement phase: `charts_distributions.bar_row` draws every horizontal bar row
  (level counts and the Split's parts, `_pareto_bar`, `method_scores_chart`); `designs` reads a
  term back (`factors_of`, `aliased_terms`) and names one (`term_name`, made public from
  `_term_name`, also used by `_anova_name` and steps_experiment's two joins), replacing
  `_is_interaction`, `_alias_line_names` and `_factors_named`; report_experiment now reads
  `entry.note` as a term through `factors_of`, so its main-effect branch names the Factor, not
  the note. `forecast_chart`'s `taken_by` is a required keyword (the Report always knows it),
  and its caption says "each week's sum of orders" too. Effects says "interval" for "CI"; the
  ahead line says "is expected"; report_prepare's docstring and the four effects, weekly-line
  and Pareto guide entries are fixed and guide.html rebuilt. The Pareto entry answers stop 6's
  unadjusted line in words (read a bar beside its adjusted p-value); marking aliased bars is
  left. Routine: `report_forecast._forecast_figure` passes `taken_by` (caller of the changed
  signature); `test_charts_time.forecast_drawn` passes `taken_by="sum"`. Left: report_prepare's
  comment at line 74 still says "Preparation impact" (Files allow its docstring only), and the
  other guide entries' "95% CI" quote `wording.level_words` output outside Files.
- 2026-12-18, fix phase: the weekly-line entry's "the title and the axis" used two words the
  glossary avoids; it now says "the graph's heading and the name beside its values", and
  guide.html is rebuilt. Routine: `test_effects_models.py`'s two level-parametrized checks
  (`..._interval_is_at_the_run_s_level_as_statsmodels`, `..._names_the_run_s_level`) now expect
  "90%/99% interval", not "CI".
- 2026-12-18, review-fix phase: Standards 1 fixed, one `charts_distributions.BAR_ROW_HEIGHT`
  (22) sets `bar_row`'s label, bar and height and every bar chart's row step (level counts,
  Pareto, methods' scores). Standards 2 fixed, `designs.is_interaction(term, factors)` beside
  `factors_of` (tested in `test_designs.py`) is `_effect_findings`' test; `_effect_finding`
  keeps `len(factors) > 1` since it uses those Factors next, and reading them once more per
  finding costs nothing worth a wider signature. Standards 3 fixed, `bar_row`'s `tip` is
  `tooltip`, documented as plain text it escapes. Standards 4 declined: the guard is the
  Pareto's and the methods' no-value rows, the one helper's case for them. Standards 5
  declined: the Report reads the read step's saved `alias_lines`, which hold no pairs, so the
  text is read back, in one place beside the words that write it.
- Spec (a) answered: "No page says CI" needs `wording.level_words(..., "CI")` and its callers
  in `report.py`, `report_explore_grid.py`, `report_library.py`, `suite_tests.py` and
  `steps_experiment.py`'s other sentences, all outside Files; left for the maintainer, and
  this ticket's Done-when line holds only for effects' sentences and the named guide entries.
  `report_prepare.py:74`'s comment is left, Files allowing its docstring only. Spec (b):
  `_effect_findings` reads `factors` from the read step's data, which `steps_experiment` always
  saves, so the callers' tests need no change. Spec (c): the 14 px bar is now `BAR_ROW_HEIGHT -
  8`, as the level counts drew it. Spec (d): the removed `from eda_helper import designs` line
  is merged into the import beside it, not lost.
- 2026-12-18, wording phase: the beginner reader's report is
  [17-beginner-reader.md](../reports/17-beginner-reader.md). Fixed: stop 1, the weekly-line
  entry now says forecast's line draws an empty week's sum or count at 0 (its mean breaks the
  line) and a cut-short week's sum or count shows low with no count beside it, as
  `forecasting.weekly_series` makes them; stop 2, "sum, mean or count", "each measure's `how`",
  "the words up its left side"; stop 3 in part, the ahead line ends "(80% interval)"; stop 4,
  the Pareto entry says a bar passes the line when its own interval leaves out 0, names the
  "Method:" line under the graph and points to the holm and benjamini-hochberg entries; stop 5,
  `forecast_chart`'s axis gives no units for a count; stop 6 in part, the tooltip example's
  bracket is named the interval and the level-difference bar reworded; stop 7, Hypothesis
  tests and Effect estimation are named as the Report's pages and a declared hypothesis is
  glossed; stop 9, report_prepare's docstring says which Topic holds each heading. guide.html
  rebuilt. Routine: `test_forecasting.py`'s `endswith("(80%).")` (not the tests phase's) now
  expects "(80% interval).". Left for the maintainer: stop 3's "sum of" in the ahead line
  (`forecast_of` gets no `how`; `steps_forecast` passes only the name), stop 5's same count
  units in `charts_findings.weekly_line_chart`, stop 6's "less" against the finding's "minus"
  (`report_experiment`'s finding words), stop 8's "CI" (already above), and the four claims
  the reader found larger than their numbers.
- Fixer: the two scaling timing failures (model-card importance 8 vs 4 models; design fit 250,000 vs 500,000 rows at 2.51x) were runner load, not the ticket: neither path is changed by the diff, and rerun alone (`--full -n0`) both pass, at 1.01x and 1.89x. No code changed.

- 2026-12-18, maintainer, answering the build's blocks:
  - The slow failures were load: alone on a quiet machine the designs scaling test passes
    three times on this worktree and three on dev, at the same 4 to 8 seconds; the diff
    doesn't touch the model-card path.
  - "No page says CI" stands (D21: one name for an interval, "95% interval"). Files widened:
    `wording.level_words` and its callers (`report.py`, `report_explore_grid.py`,
    `report_library.py`'s "Estimate (95% CI)" header, `suite_tests.py`,
    `steps_experiment.py`'s other sentences), `wording.py`'s strength sentence, and the guide
    entries that quote them. 16's experiment check waits on this.
  - Also `report_prepare.py`'s "Preparation impact" comment (line 74).
  - The reader's stops 3, 5, 6, the four larger claims and marking the Pareto's aliased bars
    go to 12's sweep.
- 2026-12-18, implement phase (widened Files): `wording.level_words` has no "CI" form left, so
  every interval is "95% interval": the not-detected, against-the-best and found-edge
  sentences, `report.claim_numbers` (one form, tested or not), the explore grid's ranked line,
  the ledger's "Estimate (95% interval)" header, the experiment's factor sentence and
  `suite_tests._interval_text`, with their docstrings; report_prepare's line-74 comment says
  "Before and after preparation"; every guide entry's quoted "N% CI" now says "N% interval"
  (rewrapped where it ran long) and guide.html is rebuilt. Routine: the "CI" expectations in
  `test_wording.py` (its `LEVEL_WORDS` drops the CI form), `test_suite_tests.py`,
  `test_report.py`, `test_report_explore_99.py`, `test_report_explore_full.py` and
  `test_steps_explore.py` now say "interval". Left outside Files: `intervals.py:571`'s
  docstring ("the Report's 95% CI") and the quoted "95% CI" in `copilot/06-the-causal-graph.md`
  and `copilot/12-an-experiment-run.md`.
- 2026-12-18, review-fixes phase:
  - Fixed (Standards 2, 3): `_effect_finding` decides an interaction with
    `designs.is_interaction`, so the test is written once, and both `_effect_findings` and
    `_effect_finding` read the design's Factors through the file's one `_factors_of(links)`.
  - Fixed (Standards, Duplicated Code): `_level_rows_svg` places its count label at
    `x_of(frame, count) + 4` and no longer works out the bar's width beside `bar_row`.
  - Declined (Standards 1, Primitive Obsession on `taken_by`): the reviewer judged the bare
    "count" fine; it is one of `forecasting.WAYS`, and the comment says why it drops units.
  - Declined (Standards, `bar_row`'s `shade` and `isfinite` guard): both are used, by method
    scores and by Pareto and method scores.
  - Declined (Standards, an `interval_text` helper): the reviewer marks it later work, not a
    breach; `level_words(level, "interval")` is now the one form.
  - Declined (Standards, `aliased_terms` parses text): the parse sits in one place.
  - Left outside Files (Spec a): `intervals.py:571`'s docstring "the Report's 95% CI" and the
    quoted "95% CI" in `copilot/06-the-causal-graph.md` (118, 122) and
    `copilot/12-an-experiment-run.md` (126, 129), which now differ from the Report's "95%
    interval"; they need an owner from the maintainer.
- 2026-12-18, wording phase (second reader pass): the report is the second part of
  [17-beginner-reader.md](../reports/17-beginner-reader.md), below the first. Fixed: stop 1,
  the Pareto entry says a declared term's adjusted p-value is on the page (one declared
  hypothesis left as it is) and every other term's is in the Test ledger; stop 2, it says a
  Factor's levels are taken in sorted order and a 2-level effect is the second less the first
  ("lo" less "hi"); stop 3, the weekly-line entry says what forecast's line leaves out (a row
  with no date, or for a sum or mean no measure, uncounted), that its count counts every dated
  row and that a row with no group is the level "missing"; stop 6's garble, `_effect_finding`
  reads "dose: 20 less 0" as level "20" (no fixture has a Factor of more than two levels, so no
  test reads it); stop 7, the entries are named by their titles; stop 8, "gives no week's
  number of rows"; stop 9, "Patterns over time page"; stop 10, report_prepare's docstring;
  stop 12, the confidence-level entry says a forecast's bands are always 80% and 95%; stop 13,
  "at its end nearer 1"; stop 14, level_words' examples are all at 95%. guide.html rebuilt.
  Left for the maintainer: stop 4 (a count's title names the measure though it counts dated
  rows), stop 5 (12's "sum of"), stop 6's "less" against "minus", stop 11 (outside Files) and
  the five larger claims.

- Fixer: the three scaling timings that failed (missing-data patterns, drift's PSI, forecasting's
  series doubling) pass on rerun with no change. The ticket changes no timed path (missing_data
  and drift untouched; forecasting.py only rewords `_forward_line`), so they were wall-clock flakes.
