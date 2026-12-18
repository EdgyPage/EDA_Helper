# Explore: findings, Headlines and graphs

Type: task
Status: resolved
Blocked by: 02

## What to build

As 07, for explore. Its row-count leads ("EDA for order_value used 20,787 eligible Training
rows") and bare ranks ("gradient_boosting ranked first") go under How we know; a Lead found on
Validation rows is "not checked" with its reason. Feature engineering and its other Topics
without a graph get one.

## Files

- eda_helper/report_explore.py
- eda_helper/report_explore_*.py
- tests for each, its Workflow's Report tests among them (`tests/toolbox/test_report_<workflow>.py`), where it adds
  `report_checks.principal_findings_problems_in` on its overview, passing

## Implements

D04, D06, D41, D43 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- The shared check passes on explore's Reports, in a test this ticket adds to its own Report tests.
- The beginner reader reads the new sentences; its report is linked here.
- The Definition of done.

## Comments

- 2026-12-17, tests phase: `test_report_explore.py`'s new "Principal findings, Headlines and
  each section's essential graph" block pins, through `workflows.EXPLORE.report` (the plan's
  findings) and the published Report on the small example: the overview passes
  `report_checks.principal_findings_problems_in` and isn't the no-findings line; every finding
  is a `report.Finding` in `report_claims.finding_text`'s words; each Target's eligible
  Training rows and each view's first-ranked model leave the findings for a How we know fold
  (eda's and model_selection's pages); a Lead finding exists, not checked, its reason naming
  Validation; every Topic page passes `topic_page_without_figure_in` and each Topic's first page
  draws a figure (today data_quality, data_stability, diagnostics, feature_engineering and
  hypothesis_testing draw none); a section whose Headline states a 95% interval draws its graph,
  the declared test and each Target's confirmation among them. `test_report_explore_full.py`
  adds the shared check, the harbour Lead not checked, and the figures on the full example
  (not run in this phase: its walk is the workflow's run).
- 2026-12-17, implement phase: `report_explore._findings` now gives 3 to 5 `report.Finding`s, each worded by `report_claims`. It takes up to 2 declared tests (`report_explore_grid._test_finding`, from the effect's interval when it is two-sided, not checked: Training rows only, with the pointer the table "Test ledger"). Then each Target's first-view winner: its Validation score with what Confirmation measured (`report_explore_confirmation._chosen_score_claims`, which points at its leaderboard row). Then the first Lead, the best model's 90th-percentile miss in its Segment (`report_explore_segments._lead_findings`): not checked, because it was found on Validation, with a warning. A Target's first exploratory effect fills the list only when it has fewer than 3. Eligible rows go into the eda "read" fold, and each view's winner (`ranked_text`) into model_selection's How we know. Graphs (D41), by section: Declared hypotheses has a Headline and draws the declared effect sizes (`graph:declared-effect-sizes-*`). Each Confirmation part has a Headline giving the winner's Confirmation score, and its existing scores graph shows that score. Data quality draws the rows Prepare kept and left out (`graph:prepare-check-*`). Data stability draws the unusual rows by part (`graph:unusual-rows-by-part-*`). Features and pruning draws the Predictor overlap heatmap again, under `graph:predictor-overlap-*`, because a graph id can sit on one Topic only (EvidenceIndex). Model checks shows the winner's predictions graph. That graph was packet-only before, and `_add_winner_graphs(but=)` now leaves it to Diagnostics. Choices left open: shared Topics' sections get their Headline and How we know after the shared renderer (`report_explore._completed`, `dataclasses.replace`), because `Part` carries only key, heading and body. For 07, which owns `report_shared_topics.py`: `Part` could carry headline, graph and how_we_know, and `_completed` would then go. `report_claims` always writes "95% interval", and explore states the run's own level, so a run set to another level would be mislabelled. That is for 01/05.
- 2026-12-17, fix phase: a declared or exploratory test's finding read "effect of X on Y", a causal phrase `wording` bans outside an effects run; it now reads "<measure> of <Target> by <Predictor>". `report_explore.py` had grown past its siblings' size bar (532 lines, bar 519); the eligible-rows How we know moved to `report_explore_read._eligible_html`, and each view's first-ranked sentence to `report_explore_leaderboards._firsts_on_validation_html`, which now gives the paragraphs. It sits at 519, exactly on the bar.
- 2026-12-17, review fixes. Standards: (1) fixed. `report_explore_shared._stated_estimate_of` now returns None wherever `report_claims.check_estimate` refuses, so it no longer has a second copy of that check. It is renamed from `_estimate_of`, and `_estimate_in` is now `_row_estimate_of`. (2) fixed. Both functions return a `_StatedEstimate(number, interval)`, and `_chosen_score_claims` is now `_chosen_score`, which returns a `_ChosenScore(finding, headline)`. (3) fixed. `_findings` stops with `break` and skips with `continue`, names `room_for_scores`, no longer reassigns `declared`, and keeps only the first Lead. (4) declined. The `report_explore_*` siblings already share private helpers by importing them across modules (`_cost_decision_html`, `_chosen_models_of`). `_completed` goes once `Part` carries the Headline and How we know, and `Part` is in 07's `report_shared_topics.py`, as the implement comment says. (5) fixed. The new `report_explore_shared._counts_figure` holds the bar chart and its "Counted from" caption for Data quality and the unusual rows. The `but=""` sentinel is gone: `_add_winner_graphs` asks `_diagnosed_predictions_id` itself, which now returns None for none. Declined: `graph=` is one id override, not a data clump. `_winner_charts` runs once on each of two Topic pages, which render apart, from small tables. `_winner_predictions_figure` now returns before drawing anything where Diagnostics shows no graph. (6) declined. Each is one conditional, and `_test_finding`'s docstring says when it gives None. (7) checked: `CONTEXT.md` defines Principal finding, How we know, Headline and Lead. `report_explore.py` is now 518 lines, which is the bar (`<=`, set by `report_explore_grid.py`).
- 2026-12-17, review fixes. Spec: the beginner reader's report and the code-review and drift steps belong to the finish phase, so the Done-when items they serve stay open until then. The "95% interval" label is deferred to 01/05, as the implement comment says. The second overlap heatmap, the predictions graph moved to Diagnostics and `_completed` are each disclosed in the implement comment, and each serves "Topics without a graph get one". An exploratory effect, picked from many ranked tests, only tops the list up to FEWEST_FINDINGS (3). That way it never displaces a declared test, a checked score or a Lead.
- 2026-12-17, wording phase: the beginner reader's report is
  [reports/08-beginner-reader-1.md](../reports/08-beginner-reader-1.md) (saved verbatim but for its
  scratchpad and worktree paths, written as `<scratchpad>` and "the ticket's build worktree").
  Fixed its wording stops: 1 (the Lead's warning says "not a checked finding"), 2's "more than
  overall" (now "more than it does on all the Validation rows"), 3 (both not-checked reasons
  name the Confirmation part), 4's word order (the compared levels follow the Predictor:
  "... of order_value by priority (High less Low)"), 13 and 14 (`_counts_figure` takes a
  `counted` caption: the rows Prepare's check kept or left out, the rows marked unusual in each
  part, each saying an empty bar isn't drawn) and 15 (the second heatmap's caption says it is
  EDA's Associations graph again). `report_explore_grid.py` grew to 527 lines, which raises
  the siblings' size bar `report_explore.py` (523) keeps. Left for the user, as they change
  what a sentence claims or what the page shows, or sit outside Files: 1's place of a Lead
  under Principal findings, 2's site list and overall figure, 4's "declared" and Holm, 5 and 6
  (pointers), 7, 8, 9, 10, 11, 12 (its caption, empty data fold and double period come from
  `charts_winner.py` and `page.figure`), 13's Source line, 14's title and order, and the
  "claim more than their numbers show" items.
- 2026-12-17, fix phase: `tests/toolbox/explore_walks.py`'s stub Report (outside Files) now also calls `_winner_predictions_figure`, since `_add_winner_graphs` leaves the predictions graph to Diagnostics; the packet test sees all three winner graphs again. `test_separate_distributions_for_distinct_or_unknown_populations[False]` now looks for the "did not record how many Training rows were eligible" sentence in the read part's How we know, not the overview, where the ticket moved it. Blocked: `test_report_explore_99.py::test_a_run_at_99_writes_its_level_and_never_95` fails because `report_claims` writes every claim's interval as "95% interval" (`INTERVAL_WORDS`), so a 99% run's findings and Headlines are mislabelled. The fix is outside Files: `report_claims.NumberClaim` (and `estimate_text`) carrying the run's level, and `report_checks.principal_findings_problems_in` accepting it (01's modules, or 05).

- 2026-12-17, maintainer, answering the build's block: `report_claims` now states each
  claim's own level (`7c63e9c` on dev: `NumberClaim.level`, and `level=` on every template), so
  a run at 99% writes "99% interval". Pass the run's level into each claim. This worktree was
  rebased onto dev at `7c63e9c`, which holds 13: `Section` takes `label`, `finding` and
  `source_line`.
- 2026-12-17, fixer: every explore `Finding` and `NumberClaim` now passes the run's level
  (`links.level`); `_test_finding` takes it as `level`. Two long lines in `report_explore.py`
  rewrapped for ruff. All edits inside Files.
- 2026-12-17, review fixes (second review). Standards: (1) fixed: `_findings` keeps the first
  Target's Lead with `if not first_lead:`. (3) fixed: `_chosen_score` names
  `validation_estimate`, `confirmation_estimate`, `confirmation_rows` and `confirmation_check`
  (and returns None on no Confirmation row before reading one); `shapes` is `added_fields`.
  (4) fixed: `_test_finding` finds its test in `_predictor_test_of` and words it in
  `_test_what`, which reads the in-units effect wherever the claim has one
  (`effect_in_units is not None`, the rule `suite_tests` builds the claim's estimate by), not
  by an exact float comparison. Smells fixed: the leading measure is named once,
  `_View.leading_measure`; the three constants have a line each; `MEASURE_WORDS` has its blank
  lines. (2) declined here: drawing each winner chart once needs `charts_winner.py` (outside
  Files) to draw one chart from its table, so Diagnostics draws only the predictions graph and
  the packet only the other two; the extra draws are three compact charts per Target, from
  the saved binned tables, so no memory at size. Left for the maintainer. Other smells left:
  the `(links, profile, views)` clump, `_StatedEstimate` beside `report_claims`' own records,
  and `added_fields` as a record, which goes with 07's `Part` (see the implement comment).
- 2026-12-17, review fixes, Spec: (a) fewer than 3 findings happens only where a run states
  fewer than 3 numbers with intervals (an EDA-only run with one or two tested Predictors);
  explore can't make up the rest, and whether such an overview shows its one or two findings
  or the none line is the map's call (07's "3 to 5, or the one line saying there are none"
  leaves it open). Brought to the maintainer. The Confirmation graph: its scores graph draws
  each chosen model's Confirmation score with its interval, and
  `test_a_section_whose_headline_states_a_number_draws_the_graph_beside_it` holds it, passing.
  (b) and (d) are disclosed above.
- 2026-12-17, wording phase (second reading, after the rebase and fixes): the beginner
  reader's report is [reports/08-beginner-reader.md](../reports/08-beginner-reader.md), saved
  verbatim but for its scratchpad and worktree paths (`<scratchpad>`, "the ticket's build
  worktree"); the first reading moved to `08-beginner-reader-1.md`, its link above updated.
  Fixed its wording stops: 3 (a declared test's not-checked reason, `DECLARED_NOT_CHECKED`,
  says it is primary on the Training rows, and both reasons say Confirmation scores the
  models, "not the tests"), 9 (a yes/no Target's shares read "shares of yes for late", not
  "of yes of late"), 14 (the eligible-rows fold says what eligible means: the Training rows
  Prepare's check didn't leave out), 15 (each view's first-ranked sentence gives a number
  Target's units, "median error in dollars") and 18 (the second heatmap's caption names the
  variance inflation factors pruning reads). Left for the user, as they change what a
  sentence claims or what the page shows: 1 (the Lead's "Not checked" while Confirmation
  re-scores the worst-looking Segment), 2 (a Lead under Principal findings; "Partial"), 4 (the
  declared tests that don't reach the overview), 5 (the overall figure; the site list), 6
  (which Lead), 12 and 13 (Headlines silent on the baseline and on chance), the rank without
  an interval, and 17's raw counts against shares. Outside Files: 7 (the pointer and evidence
  link name different tables) is the finding's design; 8, 10's three formats and 11 come from
  `report_claims` and the renderer; 16's "Every level" fold and 17's title "Rows by part"
  from `charts_distributions.level_counts_chart_of_counts`; 19 from `charts_winner.py`.
- Fix round (slow scope): pytest never ran. The workflow's `testsByName` loop ends on
  `[ -f tests/toolbox/test_report_explore_shared.py ] && echo`, a file that does not exist, so
  the loop exits 1, the `&&` chain stops before pytest, and "exit 1" lands under the whole
  run's "exit 0". No test failed; the fix is `.claude/workflows/phased-build.js` (end the loop
  body with `|| true`, or `if [ -f "$f" ]; then echo "$f"; fi`), outside Files.

- 2026-12-17, maintainer: the slow tests near the change ran after the workflow's test-file loop was fixed (`fdf9de4`) and passed (exit 0). D44 answers this ticket's question on 1 or 2 findings; the rest of its reader and review leftovers are ticket 14's.
