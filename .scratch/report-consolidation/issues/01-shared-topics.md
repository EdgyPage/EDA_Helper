# One renderer per shared Topic

Type: task
Status: open
Blocked by: none

## What to build

The ADR: "Define each Topic once. Workflows share its structure and supply the evidence relevant
to the current run." `eda_helper/report_shared_topics.py` (Report build ticket 10) is called by
no Workflow; each renders the shared Topics its own way:

| Topic | Rendered in |
|---|---|
| `data_quality` | `report_prepare.py:129`, `report_describe.py:135`, `report_explore.py:168` |
| `eda`, `data_stability`, `process_performance` | `report_describe.py:142/155/159`, `report_explore.py:186/231/236` |
| `confirmation` | `report_explore.py`, `report_effects.py:190`, `report_forecast.py:170` |
| `effect_estimation` | `report_effects.py:157`, `report_experiment.py:145` |
| `temporal_structure` | `report_periods.py:119`, `report_forecast.py:122` |
| `model_selection` | `report_explore.py:259`, `report_forecast.py:144` |
| `segments_and_leads` | `report_explore.py:291`, `report_periods.py:199` |

Give each shared Topic one renderer, in `report_shared_topics`, that every Workflow calls with
its own evidence and `links`. Where Workflows differ legitimately (Effects' scenarios against
Experiment's design read), the renderer takes the difference as evidence, not as a second
renderer. Describe and Explore render EDA, Data stability and Process performance from the same
steps, so one renderer serves both.

- Prepare's `data_quality` takes `links` like the rest, so `Contribution.uses_links` and
  `PlannedTopic.uses_links` (`report_topics.py:132`) go.
- `report_shared_topics._links` gives way to `report.citation_chips`; its reach into
  `report._claim_numbers` and `report._assumptions_html` becomes public names.
- Three classes are named `Finding` (`leakage.py:82`, `report_overview.py:16`,
  `report_shared_topics.py:17`). Keep `report_overview.Finding` as the Report's; rename or
  merge the shared-topics one.

## Files

- `eda_helper/report_shared_topics.py`, `report_topics.py`, `report.py` (the two helpers made public)
- the seven Workflows' `report_*.py` where they render a shared Topic, and `report_explore_*.py`
- `tests/toolbox/test_report_shared_topics.py` and the Workflows' Report tests
- `tools/toolbox_registry.py` if a layer changes; `tests/toolbox/test_public_names.py`

## Done when

- Each shared Topic has one renderer, which every Workflow that publishes it calls; a test holds
  that no Workflow module renders a shared Topic's sections itself.
- `uses_links` is gone; one `Finding` among the Report modules.
- The Reports pass `report_checks.py`; the full walks of the touched Workflows pass.
- The beginner reader has read the shared Topics' wording where it changed; report linked here.

## Answer

## Comments
