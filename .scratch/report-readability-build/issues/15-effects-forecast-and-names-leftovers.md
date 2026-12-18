# 03, 09 and 10's leftovers: names, which findings lead, and each Workflow's words

Type: task
Status: resolved
Blocked by: 14

## What to build

03, 09 and 10's beginner readers ([03](../reports/03-beginner-reader.md),
[09](../reports/09-beginner-reader.md), [10](../reports/10-beginner-reader.md)) and reviews
left these. Each is the maintainer's call within D03, D04, D41, D44 and D45; 14 lands the
shared template fixes first.

- **Which findings lead** (D45's seam): experiment's `_principal_findings` passes over a large
  declared interaction for null exploratory effects (09's stops 3 and 5): a declared test's
  effect leads before an exploratory one. Periods' findings follow the order its searches ran,
  so the first search can take every slot: take each Target's strongest change in turn. In the
  factorial run, the line on few findings must agree with the table it points to.
- **Each finding's lines once**: the aliased run repeats the same 3 alias limitations under
  every finding (09's stop 4): say them once, under the list.
- **Topic names** (03's reader): `docs/main-readme.md`'s Report steps and the test that holds
  its wording name Topics by their names; `report_gallery`'s placement labels show the name;
  ADR 0002 names Topics as `report_topics` does; describe's "Preparation impact" heading reads
  "Before and after preparation"; CONTEXT gets Model checks and Graph checks; "Segments and
  leads" is renamed so it doesn't read as the glossary's Lead; Causal structure and Robustness
  are named for what their pages show.
- **Words** (10's reader F1, F2, F10, F14; 09's stop 17): the level banner in `report.py`;
  `weekly_line_chart`'s "Mean" title, axis and method; `effect_sizes_chart`'s title and Source
  line; the forecast step's ahead line; an experiment graph's Data packet listing its CSV once.
- **09's second reader pass** (stops 2 to 8, 10 to 13, 15 and 16, and its list of sentences
  that claim more than their numbers support): fix each within this ticket's Files.
- **One rule, one place**: `steps_experiment` exposes the rule `_effect_claim` uses to pick a
  term, so `report_experiment._term_of` stops mirroring it; `designs` words the sample ratio
  warning without its p-value, so `_assignment_warnings` stops stripping it.
- **Charts**: `charts_experiment.effects_pareto_chart` draws from the saved table, with a zero
  line and "effect on" only inside a Factor clause, so Hypothesis testing draws it; forecast's
  confirmation Topic draws the methods' Validation scores, not the forecast chart again.

Sections that say they draw no graph (robustness, what-if, graph evaluation, yes/no
diagnostics, wide Factor pairs) stay so: D06 is met by the line saying why. 12's sweep
reports whether readers miss them.

## Files

- eda_helper/report_effects*.py, report_experiment.py, report_forecast.py, report_periods.py
- eda_helper/report_gallery.py, report.py, report_describe.py (the heading only)
- eda_helper/workflows.py (two PERIODS Steps' per_target only)
- eda_helper/report_topics.py (the three renames); period_search.py, steps_periods.py (the
  two-Target fault only, if it is there)
- eda_helper/report_periods_searches.py, report_prepare_distributions.py (the caption line),
  report_overview.py (the declared-tests line only)
- eda_helper/charts_experiment.py, charts_findings.py, charts_models.py
- eda_helper/steps_forecast.py (the ahead line only), steps_experiment.py (the term rule
  only), designs.py (the warning's words only)
- docs/main-readme.md, docs/adr/0002-report-topics.md, CONTEXT.md
- tests for each, the Workflows' Report tests among them

## Done when

- Experiment's aliased run leads with its declared interaction; a test plants the case.
- Periods' overview gives each Target a finding before any Target a second; a test holds it.
- No page names a Topic by its question where it means the Topic; a test reads the README.
- The shared check passes on effects, experiment, forecast and periods' Reports.

## Comments

- 2026-12-18, maintainer, from 04's reader (second pass, point 3): `docs/main-readme.md's Report steps say each page has the Brief, Decide and Evidence bar, what each view shows, and that Evidence shows everything.

- 2026-12-18, maintainer, from 14's build: also fix here
  - 14's reader stops 1, 3, 7 to 15 and 17's first point
    ([its report](../reports/14-beginner-reader.md)), each within this ticket's Files or the
    file the stop names;
  - "linked here after the graph's own" in `report_periods_searches.py` and
    `report_prepare_distributions.py`, worded as explore now words it;
  - the overview's line for declared tests it leaves out, in `report_overview.py` (after 05
    lands; 05 owns that file until then).

- 2026-12-18, tests phase: the tests, through each Workflow's Report (`<workflow>_report`, its
  published pages, `report_topics.TOPICS`, `graph_gallery`, `designs.sample_ratio_of`):
  experiment's `test_the_aliased_run_leads_with_its_declared_interaction`,
  `..._alias_lines_are_said_once_under_the_findings`, `..._line_on_few_findings_agrees_with_the_table_it_points_to`,
  `..._each_graph_lists_each_data_packet_file_once`, `..._hypothesis_testing_draws_the_pareto_of_the_saved_effects`;
  periods' `two_targets` fixture with `test_each_target_gets_a_finding_before_any_target_a_second`,
  `..._changes_graph_is_titled_and_sourced_for_what_it_draws`, `..._a_caption_names_where_its_source_file_is_as_explore_does`
  (and prepare's of that name); forecast's `..._level_line_agrees_with_every_interval_it_states`,
  `..._weekly_graph_of_sums_is_never_called_a_mean`, `..._confirmation_topic_draws_the_methods_scores_not_the_forecast_again`,
  `..._ahead_line_states_the_interval_its_headline_does` (passes already: a guard);
  effects' `..._each_finding_is_stated_as_a_change`, `..._a_finding_s_pointer_names_the_figure_it_sits_beside`;
  topics' README, ADR, glossary and name tests (`PROTOTYPE_NAMES` loses the three renamed;
  the Confirmation test now wants `Open "Confirmation"`); gallery's placement label; designs'
  warning without its p-value; describe's heading, asserted in the preparation comparison's test.
  Periods with two Targets runs only the first: `dated_clean_dataset` saves one
  `plan:period-searches` per Target under one id and `period_search.searches_of` reads the
  first, so overtime never reaches a later step. That fix is outside Files; the two-Target test
  fails on it until it is made.

- 2026-12-18, implement phase: experiment's findings now read every experiment Test ledger entry,
  so a declared interaction that is one contrast leads as a finding; an alias line goes only with
  the finding of a term it names. `steps_experiment.claimed_term` is the one term rule. The sample
  ratio warning carries no p-value. Two graph ids were renamed (`-cell-rows`, `-sample-ratio-rows`).
  Hypothesis testing draws `effects_pareto_chart` for each declared Target, refit the way
  diagnostics refits (choice: not yet from the saved table; no zero line or "effect on" change).
  Periods leads with each Target's strongest change, |estimate| over interval width, a Target at
  a time; its changes graph uses `effect_sizes_chart(drawn_as=...)`. Captions use
  `report.source_sentence`. Forecast: `plan_of(levels=LEVELS)` says each interval names its level
  (80% or 95%); `weekly_line_chart(weekly=how)` names sums as sums; Confirmation draws the new
  `charts_models.method_scores_chart` (a test added in test_charts_models). Effects' findings are
  stated as changes and point at their own row. Docs name Topics by name, using proposed renames
  "Segments where models miss", "Proposed causal graph" and "Sensitivity to assumptions".
  Left open: renaming those 3 in `report_topics.py` (outside Files), periods' two-Target bug,
  and the forecast Confirmation test's probe (graphs carry no `data-artifact` chip).

- 2026-12-18, fix phase: Hypothesis testing's Pareto now draws from the saved effects and fit
  tables (`charts_experiment.TermEffects`; `term_effects_of` for a fit), with a zero line, its
  tooltip ending in the drawn size, and no "effect on" in its title or caption. Experiment's
  findings read each effects table's row (one `_effect_finding` for a Factor's and an
  interaction's), keeping `report_experiment.py` under its siblings' size. Periods' turn-taking
  loop is no longer a dense comprehension.
  - Outside Files: `graph_menu._effects_pareto` and `test_charts_experiment`'s 3 Pareto calls
    updated to `effects_pareto_chart`'s new argument.
  - `test_every_principal_finding_is_a_result_of_the_run_in_report_claims_words` now reads the
    Test ledger entries beside the claims: a declared interaction's finding is a ledger result,
    not a claim.
  - Still failing, each on an edit outside Files: the 4 topics tests (README, ADR, glossary,
    name) need `report_topics.py`'s 3 renames; periods' two-Target test needs
    `dated_clean_dataset`/`period_search.searches_of` to keep every Target's searches (the step
    saves two `plan:period-searches` Artifacts; `searches_of` reads the first, staffing's).

- 2026-12-18, review fixes:
  - Fixed (Standards): `report_experiment._is_interaction` is the one " x " test, used by
    `_effect_findings` and `_effect_finding` (whose `what` is now one if/else).
  - Fixed (Standards): `_alias_line_names` reads an alias line's two sides instead of the
    `re.split`. The split never matched the second side, which carries the line's ": the
    design ran..." tail, so it now attaches a line to the findings of both terms it names.
  - Fixed (Standards): `half_normal_chart` takes `TermEffects` too, so `_effect_text` and
    `_effect_units_of` take one shape. `charts_experiment.term_effects_saved` builds a
    `TermEffects` from a run's saved effects and fit tables, and `_pareto_figure` calls it.
  - Fixed (Standards): `effect_sizes_chart(drawn_as=)` takes a `charts_findings.DrawnAs`
    (title, rows, columns), not a triple. `weekly_line_chart`'s `weekly` is now `taken_by`,
    named for `forecasting`'s "rows taken by how", and `_weekly_chart`'s local is renamed to
    match. `fit` is `fit_table` in `_pareto_figure`/`_effect_finding`, and
    `hypothesis_testing`'s `named` is `targets`.
  - Fixed (Standards): the opening states the sample ratio test's "(p, n)" once, as `tested`.
  - Outside Files: `graph_menu._half_normal` and `test_charts_experiment`'s 2 half-normal calls
    are updated to `half_normal_chart`'s `TermEffects` argument.
  - Declined (Standards), `weekly` as a Literal: its values are `forecasting.WAYS`, which
    `forecasting` refuses on at the producer. A Literal would only add a cast where it is read
    back from the saved table, and the docstring names the set.
  - Declined (Standards), sample-ratio wording in three places: the warning's words are now
    in one place, `designs`. The opening adds the test's statistic in the form its pass line
    uses, and `_assignment_warnings` passes the words through. Before, it stripped them.
  - Declined (Standards), `levels` threaded through `plan_of`/`topic_notices`: it is one
    optional argument to the seam that owns the notices that survive any selection, and it
    words a different sentence from `_level_sentence` (several levels, not one).
  - Declined here (Standards), a shared bar-row helper for `method_scores_chart` and
    `_pareto_bar`: the third copy and the shared base are in `charts_distributions.py`, which
    is outside Files. Left for the maintainer.
  - Spec: the 3 renames in `report_topics.py` and the periods two-Target fix
    (`period_search.searches_of`/`dated_clean_dataset`) are still outside Files and still
    open. Those tests fail until the maintainer makes those edits.

- 2026-12-18, wording phase: the beginner reader's pass is
  [its report](../reports/15-beginner-reader-first.md) (local paths written as `<user folder>` and
  `<scratchpad>`). Fixed here:
  - stop 1: an interaction's finding says what its number is ("half of how much temperature's
    effect changes between pressure's two levels");
  - stop 3: forecast's methods graph is `graph:forecast-method-scores`, so its Data packet no
    longer lists the table's CSV name twice;
  - stop 4: a weekly line of week values names its value by `taken_by` in its data column and
    tooltip, and its tooltip counts no rows;
  - stop 5: `designs`' warning ends "...since the groups' sizes differ from the plan more than
    chance allows", so the opening's "(p, n)" follows the clause it tests, with one colon;
  - stop 7: Confirmation says seasonal naive's own MASE on the Validation weeks need not be 1;
  - stop 9: the main-effects method points at the fit's effects table, not a Pareto elsewhere;
  - stop 12: periods' scope says the Principal findings are every-row changes, each Target's
    strongest first, Targets in turn, strength being size over interval width;
  - stop 14: the README's view lines open with the view bar's words;
  - stop 16: the ADR's questions for six one-Workflow Topics are `report_topics`' questions;
  - stop 17: the level line reads "Each interval in this Report names its level, 80% or 95%";
  - stop 18: the `plan_of`, `topic_notices`, `claimed_term` and periods `_principal_findings`
    docstrings are split into shorter sentences.
  - Expectation updated: `test_designs.SRM_TEXT`, to the warning's new word order.
  - Left for the user: stops 2, 4's guide entry, 6, 8, 10, 11, 13, 15, the ADR's questions for
    shared Topics, and the reader's sentences that claim more than their numbers show (see the
    phase's reply).

- 2026-12-18, maintainer, answering the build's blocks:
  - Files widened: `eda_helper/report_topics.py` for the three renames the name test asks
    for ("Segments where models miss", "Proposed causal graph", "Sensitivity to
    assumptions"; drop them from `PROTOTYPE_NAMES`). These are wording within D03, the
    maintainer's call.
  - The two-Target periods test: `steps_periods._searches_in` already lists every Target's
    searches in the one `plan:period-searches` Artifact, so the build's diagnosis (one
    Artifact per Target) doesn't hold. Find where the second Target is lost: the fixture's run,
    the change step or `report_periods._principal_findings`. Fix it there, the smallest honest
    fix (Periods work is low priority). Files widened to `period_search.py` and
    `steps_periods.py` only if the fault is in them.
  - The overview's line for the declared tests it leaves out is still owed here, in
    `report_overview.py`.

- 2026-12-18, fix phase (second):
  - `report_topics.py`'s 3 renames made; `report_effects.graph_evaluation`'s no-graph line
    names the Topic "Proposed causal graph".
  - `report_experiment.py` back under its siblings' size (562 of 563): the two `continue`
    tests in `_interaction_tests` joined, `_with_article` and `_aliases_html` inlined at their
    one caller, `_assignment_warnings` and `_best_html` each a join. `weekly_line_chart`'s
    point and method words moved to `_weekly_point_words` (body 50 lines).
  - Periods' sentence on how the Principal findings are chosen moved from the scope, which
    every Topic page's Brief shows (80 words before the first Headline), to "What periods
    searched" in Change detection.
  - Outside Files: `eda_helper/guide.html` regenerated with `tools/build_guide.py`.
  - Periods' two-Target fault is in `workflows.py`, outside Files: the runner runs a step once
    per Target when it reads `objective` (`run._pieces_of`), so `dated_clean_dataset` saves
    one `plan:period-searches` per Target and `searches_of` reads the first (the build's
    diagnosis held). The fix: `per_target=False` on PERIODS' `dated_clean_dataset` and
    `weekly_distances` Steps, which loop over every search themselves. Checked by patching
    `WORKFLOWS` in a scratch run of the `two_targets` fixture: both Targets' searches listed,
    findings alternate staffing/overtime, and no step result holds a duplicate Artifact id.
  - `test_rendering_twice_as_many_sections` passed on rerun: a wall-clock flake.

- 2026-12-18, review fixes (second):
  - Fixed (Standards): `effect_sizes_chart` sets its default with `if rows_drawn is None`;
    `DrawnAs` is `RowsDrawn` (the graph's rows where they aren't Predictors), its argument
    `rows_drawn`. `weekly_line_chart` reads `taken_by` once, into a `WeekPoint` (value word,
    title words, caption, method, whether the tooltip counts rows) that its table, caption,
    method and SVG read; `_weekly_point_words` is gone.
  - Fixed (Standards): `_effect_findings` picks the term in one if/elif/else, indexes the
    effects table once and hands `_effect_finding` the row (the term is its name); the
    declared go first by sorting the ledger entries on their family, so the sort no longer
    names "hypothesis_testing". `_opening_html`'s `tested` is `p_and_n`;
    `_assignment_warnings` is a comprehension; `_design_html`'s article reads
    `kind.startswith`, so an empty kind takes "a". `charts_experiment`'s docstring wrap and
    two split signatures are joined. `report_experiment.py` stays at its siblings' 563.
  - Declined (Standards), the leftover `is not None` filter: `_effect_finding` returns None
    for an interval that can't be stated, so the filter drops those; the if/elif/else is a
    different case (no term to read).
  - Declined here (Standards), `_alias_line_names`, `_is_interaction` and `entry.note`'s two
    meanings moving to `designs`: `designs.py` is in Files for the warning's words only, and
    `steps_experiment` splits " x " the same way (`_factors_named`). Left for the maintainer:
    one `designs` reader of a term's Factors and of an alias line's terms.
  - Declined (Standards), `levels` threaded through `plan_of`/`topic_notices`: answered in
    the first review fixes above.
  - Rows for the one-function table:

    | Task | Function (tickets) |
    |---|---|
    | The term of a Target's effects table a Factor's claim reads | `steps_experiment.claimed_term` (report-readability 15) |
    | A design's term effects for a Pareto or half-normal plot, from a fit | `charts_experiment.term_effects_of` (report-readability 15) |
    | The same, from a run's saved effects and fit tables | `charts_experiment.term_effects_saved` (report-readability 15) |

    `_is_interaction` and `_alias_line_names` are private to `report_experiment`, so no row.
  - Spec (a)1, periods' two-Target fault: still open and outside Files. The fix is
    `per_target=False` on PERIODS' `dated_clean_dataset` and `weekly_distances` Steps in
    `eda_helper/workflows.py`; it is not in Files, so it stays undone and
    `test_each_target_gets_a_finding_before_any_target_a_second` fails until it is made.
  - Spec (a)2, the overview's line for declared tests it leaves out: not made. The overview
    gets only the Principal findings. To word the line it needs each Workflow's count of
    declared tests, carried by a new `ReportPlan` field through `report_publish`'s overview
    record and `report_share`'s re-render. Explore is the Workflow that leaves declared tests
    out (08's reader: at most 2 reach the overview), and its modules are outside Files.
    Experiment now leads with every declared test, so it leaves none out below
    `MOST_FINDINGS`. Left for the maintainer.
  - Spec (a)3: the ahead line already states its headline's interval. Its test is a guard
    that passes, so `steps_forecast.py` needs no change.
  - Spec (a)4: the stops left for the user are 15's own reader's stops, not 09's. The reader
    only advises, so those are the user's to decide.
  - Spec (a)5: Confirmation draws `method_scores_chart` under `graph:forecast-method-scores`,
    and not the forecast. Its test,
    `test_the_confirmation_topic_draws_the_methods_scores_not_the_forecast_again`, still fails
    on its probe: it looks for `data-artifact="graph:..."`, which only a Citation chip
    (`page.citation_chip`) writes, and no Report cites a graph with a chip. The test is the
    tests phase's, so this phase leaves it. The fix is to read the drawn graph ids from what a
    figure writes, e.g. its caption id or its Data packet links.
  - Rerun by node id after these fixes: `test_charts_experiment.py`, `test_toolbox_registry.py`,
    and the weekly-line and effect-sizes chart tests pass. So do experiment's aliased, alias,
    few-findings, principal, warnings, sample ratio and Pareto tests, periods' changes graph
    and forecast's sums test. The Confirmation test fails as above.

- 2026-12-18, wording phase (second): the beginner reader's second pass is
  [its report](../reports/15-beginner-reader-second.md) (the worktree's path written as
  `<user folder>`); the first pass's report moved to `15-beginner-reader-first.md`. Fixed here:
  - stop 6: a weekly line of week values (`taken_by`) has no rows column in its table, as its
    tooltip has none (`WeekPoint.columns`);
  - stop 13: periods' heatmap is `graph:distance-heatmap`, so its Data packet no longer lists
    the distances table's CSV name twice;
  - stop 15: the Pareto's tooltip names the units once, after the effect and its interval;
  - stop 18: CONTEXT defines Segments where models miss, Proposed causal graph, Patterns over
    time and Factor interactions;
  - stop 19: the README says where a Topic's question is shown on its page and on the index,
    and that Model checks' one section shares its name;
  - stop 20: the ADR's Model selection and Segments where models miss rows (explore) and
    Effect estimation row (effects) quote the Report's questions;
  - stop 21: `term_effects_saved` names the keys and column it reads; `weekly_line_chart`'s
    docstring and the module's opens with the line, not the mean; `WeekPoint`'s docstring is
    split; `RowsDrawn.rows` is `row_axis`, and `effect_sizes_chart` says `predictors` holds
    the row labels.
  - Left: stops 1 (the two-Target fault in `workflows.py`), 5 (`charts_time.py`'s forecast
    title and axis, `forecasting.py:537`'s "are"), 7 and 8 (`docs/guide/`), 14's "CI" (the
    claims' words in `effects_models.py`), each outside Files; 16's "held_out_tests" step is
    the step that writes the in-sample table, so its Source line holds; `method_scores_chart`'s
    Source line names the columns drawn, as every summary chart's does. Stops 2, 3, 4, 9, 10,
    11, 12, 14's digits, 17 and the reader's sentences that claim more than their numbers show
    are for the user.

- 2026-12-18, finish phase: not committed. The suite and the slow tests near the change did not
  pass. Still failing: periods' `test_each_target_gets_a_finding_before_any_target_a_second`
  (needs `per_target=False` on PERIODS' `dated_clean_dataset` and `weekly_distances` Steps in
  `eda_helper/workflows.py`, outside Files) and forecast's
  `test_the_confirmation_topic_draws_the_methods_scores_not_the_forecast_again` (its probe
  looks for a `data-artifact="graph:..."` chip no Report writes; the test is the tests
  phase's). The overview's line for declared tests it leaves out (`report_overview.py`) is
  still owed.

- 2026-12-18, maintainer, answering the second build's blocks:
  - The two-Target fault is as the build found: `dated_clean_dataset` lists every Target's
    searches itself, but reads `objective`, so the runner also splits it per Target and each
    piece saves the one `plan:period-searches` id. Files widened to `eda_helper/workflows.py`:
    `per_target=False` on PERIODS' `dated_clean_dataset` and `weekly_distances` Steps, and
    nothing else there. Check that a one-Target periods run's results are unchanged.
  - The forecast Confirmation test is this ticket's own test: rewrite its probe to read the
    drawn graph's id where a Report writes it (its caption or its Data packet link).
  - The overview's line for the declared tests it leaves out moves to 16: it needs a seam
    through `report_publish` and `report_share`, beyond this ticket.
  - The three Topic renames stand: wording within D03.
  - The reader stops left in Comments go to 16 or 12's sweep; this ticket doesn't chase them.

- 2026-12-18, fix phase (two Targets): the second Target was lost in `workflows.PERIODS`, not in
  `period_search` or `steps_periods`. `dated_clean_dataset` and `weekly_distances` read
  "objective", so `run._pieces_of` ran each once per Target on a one-Target Objective, and
  the pieces' one `plan:period-searches` Artifact kept staffing's alone. Both read every
  Target themselves, so both are now `per_target=False`; the two-Target test passes.

- 2026-12-18, review fixes (third):
  - Fixed (Spec a1): the Confirmation test's probe reads the drawn graphs' ids from each
    figure's caption id (`id="caption-graph:..."`, `page.caption_id_of`), not a Citation chip's
    `data-artifact`; it passes.
  - Fixed (Standards 1): `weekly_line_chart`'s title begins with `wording.sentence_start`, so a
    column's own case is kept.
  - Fixed (Standards 2): `_pareto_bar`'s tooltip and `_effect_text` share `_with_units`, an
    `if`, for "the value with its units where known".
  - Fixed (Standards 3): `_effect_finding` picks the level term's level, or the Factor's
    second level, with an `if`.
  - Fixed (Standards 4): `_confidence_html` writes each level with `intervals.level_text`.
  - Fixed (Standards smells): `effect_sizes_chart`'s first argument is `labels`, each row's
    label, and its mismatch error says rows; `WeekPoint.value` is `column` and `measured_as`
    is `axis_title`. `WeekPoint`'s `counts_rows` stays beside the words: it and the words are
    both what `_week_point_of` decides from `taken_by`, and `columns` reads it.
  - Declined (Standards smell), a shared horizontal-bars helper: its home is
    `charts_distributions.py`, outside Files (answered in the first review fixes). Left for
    the maintainer.
  - Declined (Standards smell), `levels` as whole-percent ints: they are `forecasting.LEVELS`
    as that module saves them (`inside_80`), outside Files; the empty default is answered in
    the first review fixes.
  - Declined (Standards smell), `entry.note`'s two meanings and `_is_interaction` twice:
    answered in the second review fixes (one `designs` reader, left for the maintainer).
  - Declined (Standards smell), `claimed_term`'s `max()` over no level term: every Factor of
    a fit has its own term or its level terms in the effects table, so an empty list is a
    broken fit, and the bare error says so where it happens.
  - Spec a2 and a3: moved to 16 or 12's sweep by the maintainer's answer above. Spec a4: the
    Pareto's title, method and tooltip carry no "effect on" (checked by reading
    `effects_pareto_chart`); only the half-normal's title and caption say it.
  - Rerun by node id: the effect-sizes, weekly-line and Pareto chart tests, forecast's
    Confirmation and level-line tests, and experiment's principal, best-level and alias tests
    pass.

- 2026-12-18, wording phase (third): the beginner reader's third pass is
  [its report](../reports/15-beginner-reader.md) (the worktree's path written as
  `<user folder>`); the second pass's report moved to `15-beginner-reader-second.md`. Fixed here:
  - its test finding: `method_scores_chart` draws a zero line under its bars, as the Pareto
    does, and its tooltip ends with the drawn value, "ets, MASE 0.98; MAE: 8.0", as the
    Pareto's does, so forecast's two Report-check tests pass the shared check;
  - stop 7 (the overview): forecast's finding names how a week's rows were taken, "the
    expected sum of order_value in the week of ...", read from the step's `how`
    (`_taken_by`, which the weekly line now reads too);
  - stop 11: `claimed_term` says it is not a step, and names the finding, not a "claim";
  - stop 12: `term_effects_of` says both the Pareto and the half-normal plot draw it;
  - stop 13: `RowsDrawn`'s `row_axis` is the title; `WeekPoint`'s and `weekly_line_chart`'s
    docstrings rewrapped; the module docstring's weekly line reworded;
  - stop 14: `plan_of` says `levels` are in percent, such as 80 and 95;
  - stop 18: the README says "in parentheses", not "in brackets". "Business quantity" is
    CONTEXT's own definition of a Node, so the question stands.
  - Left, outside Files: stop 7's forecast graph titles (`charts_time.py`) and ahead line
    (`forecasting.py:537`); stops 6 and 8's guide entries (`docs/guide/`); stop 10's "CI"
    (`effects_models.py`); stop 17's `report_prepare.py` module docstring and the Topics'
    file names and notes headings. Stop 15: the Source line names the columns drawn, as every
    summary chart's does. For the user: stops 1 to 6, 9 (the table's "predictor" header is a
    saved column, and the rows' order), 10's digits and signs, 16, and the sentences that
    claim more than their numbers show.
  - Rerun by node id: the methods' scores chart test, forecast's two Report-check tests, its
    principal-finding, overview, level-line, sums and ahead-line tests pass.

- Fix phase: the three scaling-bound failures (winner checks, run plan feature counts, error-cost thresholds) are wall-clock timing under parallel load; the ticket touches none of those paths, and all three pass run alone (`--full -n0`, error costs at 2.28x of 2.5x). No code changed.

- 2026-12-18, finish phase: the suite and the slow tests near the change passed; resolved and
  committed. Every review finding above is fixed or answered.
