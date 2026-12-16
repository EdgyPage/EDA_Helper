# report.py's shared helpers, the library HTML in report_library

Type: task
Status: open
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
