# report.py's shared helpers, the library HTML in report_library

Type: task
Status: resolved
Blocked by: 01

## What to build

`report.py` (1427 lines) holds both the Workflows' shared helpers and the Evidence library's HTML,
and other modules reach into its private names.

- Move `_ledger_html`, `_lineage_html`, `_methods_html`, `_run_summary_html`,
  `_what_it_read_html` (about `report.py:1000-1427`, used only by `report_library`) into
  `report_library.py`.
- A private name used from another module becomes public or moves to its one caller:
  `report._names_json`, `_compared_with_sections` (from `report_publish`), `_graph_link_html`
  (`report_describe.py:451`), `report_explore_cards._card_html` (`report_library.py:11`),
  `report_build._fingerprint_of`, `report_publish._links` (from `report_share`).
- One `report.plan_of(inputs, links, scope, notices, ...)` builds what all seven `*_report()`
  repeat: `context = f"<p>{scope}</p>"`, `qualifications=(scope,)`, the opening from the
  context, `topic_notices` and notices (`report_effects.py:118-134`, `report_periods.py:97-117`,
  `report_forecast.py:47-67`, Experiment and Describe with extras; Explore and Prepare vary).
- One shared helper each for: the decision-reason names (`report_explore.py:450`,
  `report_periods.py:829`, `report_prepare.py:1016`); the earlier results without `RUN_RECORD`
  (`report_periods.py:229`, `report_prepare.py:370`); the run's Lineage (three forms:
  `report_forecast.py:80`, `report_experiment.py:108`, `report_describe.py:190`,
  `report_explore.py:387`, `report_periods.py:218`); a section (`_section` in
  `report_describe.py:131`, `report_effects.py:133`, `report_explore.py:163`). The per-module
  `_rows_dropped`, `_data_names` and `_lineage_of` with differing signatures fold into these.
- `report.target_sections` (`report.py:834`) returns `Section`s, not the old page tuples.
- Remove `ReportPlan.failed` (`report.py:187`), which no Workflow sets, and its branches in
  `report_publish.py`, unless a real failure path sets it; remove `report.proposals_of`,
  `run_name_of`, `lineage_anchor_of` if still uncalled.
- One `Section.key` scheme (Explore's `target-key` against bare constants); notes attach to keys,
  so a changed key keeps its Analyst notes attached (Report build ticket 08's tests).

## Files

- `eda_helper/report.py`, `report_library.py`, `report_publish.py`, `report_share.py`,
  `report_build.py`, `report_explore_cards.py`
- the seven Workflows' `report_*.py`
- their tests; `tests/toolbox/test_public_names.py`; `docs/agents/standards.md`'s one-place table

## Done when

- No module imports another's `_`-name among the Report modules (a test holds it).
- `report.py` holds only helpers two or more Workflows use.
- Reports unchanged: `report_checks.py` and the touched Workflows' walks pass; notes stay attached.

## Answer

## Comments
- Tests phase: `tests/toolbox/test_public_names.py` gains `test_no_report_module_reaches_into_another_s_private_names` (AST over `report*.py`: no `_`-name of the ticket's Report modules, `REPORT_MODULES`, taken by another; the Explore family's `report_explore_shared`/`_control_charts`/etc. names, `report_pages._DEFAULTS` (03) are outside its scope) and `test_no_two_report_modules_write_the_same_function` (catches describe/effects `_part`, `_section`); `tests/toolbox/test_report.py` gains `test_one_plan_opens_every_workflow_s_report_with_its_scope` (`report.plan_of(inputs, links, scope, notices, **plan fields)`), `test_a_report_plan_holds_no_failed_topics_no_workflow_sets`, `test_the_evidence_library_s_html_is_written_beside_the_library_not_in_report`, `test_a_workflow_s_report_takes_its_shared_jobs_from_report[*]` (no `_section`/`_lineage_of`/`_run_lineage_of` per `FOLDED_INTO_REPORT`, no `RUN_RECORD`, no `decision["reason"]` in the seven Workflow modules), and `test_the_targets_have_an_index` now expects `Section`s from `report.target_sections`. `report_publish._check_pages`/`_verify` (read by `report_share`) fall in scope: make them public here.
- Implement phase: the library's HTML (`_ledger_html`, `_lineage_html`, `_methods_html`, `_run_summary_html`, `_what_it_read_html` and the helpers only they used, with `DATA_CHECKS`, `INPUT_WORDS`) moved into `report_library.py`; `_graph_link_html` moved to its one caller `report_describe`, `_compared_with_sections`/`_names_json`/`_listed` to `report_publish`; made public: `report.results_of` (now a dict), `value_text`, `columns_html`, `report_build.fingerprint_of`, `report_explore_cards.card_html`/`cards_html`, `report_publish.links_in`/`check_pages`/`verify_pages`. New in `report`: `plan_of` (used by Effects, Forecast, Periods; Describe, Experiment, Explore and Prepare keep their own context or opening, which differ from the scope-only form), `section(key, heading, body, *, of=None)` (the one key scheme: `of` gives Explore's `<target-anchor>-<key>`; no key value changed, so notes stay attached), `steps_lineage`, `folder_lineage`, `decided_lineage` (the three Lineage forms; Explore dedupes its two with `add_lineage_entry` in `_lineage_shown`, Periods filters folders without `lineage.json`), `reason_names`. `target_sections` returns `Section`s. `ReportPlan.failed` removed with its publish branches and the overview's `failed` entry (`report_share` no longer reads it; `report_overview.render_overview`'s optional `failed` parameter, outside Files, is left). `proposals_of`, `run_name_of`, `lineage_anchor_of` are still called, so kept. Describe keeps the only `_part(section, body)`; Effects builds its one Part inline. standards.md's one-place table gains the new helpers. Wrapped two over-long lines in the tests phase's `_body_of` (formatting only).
- Review fixes: realigned `report_publish._names_json`'s continuation line; renamed `report.reason_names` to `reasons_of` (it returns the Decisions' reasons) and Explore's/Periods' `_lineage_shown` to `_read_and_steps_lineage`/`_read_and_decided_lineage` (they did different jobs); rewrote standards.md's `plan_of` and `reasons_of` rows.
- Declined (`plan_of(**fields)`): no type checker runs on this repo, `ReportPlan(**fields)` still refuses an unknown field, and explicit parameters would write ReportPlan's field list in a second place. The tests phase's test also calls it with plan fields as keywords.
- Declined (Section-to-Part copies in Describe, Effects, Explore): `report.py` can't build a `Part`, because `report_shared_topics` imports `report`. The fix is a `Part.of(section)` in `report_shared_topics.py`, which is outside Files, so it goes to the maintainer.
- Declined (Describe's `folder_lineage` without `clean_folder_of`): Describe reads its Clean dataset's name from its own `distributions` Artifact. The two `clean_folder_of`s are in `steps_forecast`/`steps_experiment`, outside Files, and they are themselves a copy, so that goes to the maintainer.
- Declined (`report_publish` reaching into `report`): `proposals_of`, `ledger_entries_of`, `claims_of`, `run_name_of`, `PAIRED_SECTION` and `COMPARED_WITH` are public and have callers in Workflows too. Only the two publish-only helpers moved.
- Declined (`render_overview`'s dead `failed` parameter): `report_overview.py` is ticket 03's file and outside these Files. It goes to the maintainer for 03.
- Declined (Spec: per-module `_rows_dropped`/`_data_names`): each one reads its own Workflow's Artifacts (Describe's VIF and row groups, Effects' Nodes, Forecast's weekly read, and so on), and no two share a body. Their shared parts did fold: Decision reasons into `reasons_of`, and the steps' results into `results_of`. Only the `_lineage_of`s were copies, and those folded.
- Declined (Spec: `plan_of` for Describe and Experiment): Describe's context isn't its qualification, which is empty unless held-out rows were read, and it puts `_drift_read_html` into the opening. Experiment's context adds its checks, aliases and fit warnings, and its opening uses the declared results in place of `topic_notices`. Fitting either into `plan_of` would need separate context, qualifications and opening parameters, which is `ReportPlan` itself.
- Answered (Spec: `results_of` dict, newly public names, overview `failed` entry): `results_of` became a dict because every caller looked steps up by name. The public names are what the no-private-reach test requires. The overview's `failed` entry read only `ReportPlan.failed`, so removing that field removed the entry.

- Maintainer, 2026-12-16: `plan_of`'s `**fields` stays. Explicit parameters would write
  `ReportPlan`'s field list a second time. The dead `failed` parameter, `Part.of` and the
  `clean_folder_of` copy go to 03 and 08.
