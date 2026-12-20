# 09: Shared Topic wording

Type: task
Status: open
Blocked by: 01

## What to build

[D17](../decisions.md#d17---the-05-notes-drain-into-this-map), from the 0.5 notes' "Report
Topics" item. The shared Topics' renderers (`report_shared_topics.py`) decide their sections,
but each Workflow writes its own text, so one Topic reads differently by Workflow. Move each
shared Topic's wording into its renderer, the Workflows passing only their evidence.

- **First, what the Workflows share.** The notes say moving the text needs the Workflows to
  share the steps they read, Describe's and Explore's preparation comparison for one. List,
  for each Topic two or more Workflows contribute to (`workflows.py`'s `topics`), which
  evidence each passes, and move the wording only where the evidence is the same kind.
- **Diagnostics and Hypothesis testing.** Explore and Experiment both publish them from
  unrelated steps, so they share a name, not evidence. Lay out what each holds; if sharing a
  renderer would change what a Report shows, put that to the user in this ticket before
  building it (what a Report shows is theirs).
- This is a refactor: every Report the same, byte for byte, unless the user decides a change.

## Files

- `eda_helper/report_shared_topics.py`: each shared Topic's wording.
- The `report_*` Workflow modules that contribute to a shared Topic (`report_describe.py`,
  `report_effects.py`, `report_experiment.py`, `report_experiment_checks.py`,
  `report_explore*.py`, `report_forecast.py`, `report_periods*.py`, `report_prepare*.py`),
  which pass evidence instead of sentences. Not `report_library.py`, which 03 owns this
  stage.
- `tests/toolbox/test_report_shared_topics.py` and the Report test files of the modules
  changed.
- `docs/agents/standards.md`: the shared renderers' row.
- This ticket.

## Done when

- Each shared Topic's wording is in one place; a Workflow's renderer passes evidence, not
  sentences.
- The byte check passes, or each changed page is a user decision recorded here.
- `docs/agents/standards.md`'s table of where each thing is built names the shared renderers.

## Comments
