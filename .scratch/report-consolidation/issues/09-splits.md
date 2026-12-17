# The oversized modules split

Type: task
Status: resolved
Blocked by: 10

## What to build

Split along existing section dividers, as `report_explore_*` already is, after 01 and 02 have
shrunk them. Measure each first; split only what is still past its siblings' size.

- `report_prepare.py` (1018): cards (about 481-650), distributions (650-797), the Types form,
  transforms and Split (797-975).
- `report_effects.py` (985): "Each Target" (603-975).
- `report_periods.py` (831): the Target searches and week-by-week sections (400-795).
- `report_explore_models.py` (966): leaderboards and the search path; learning curves and cost;
  settings (`_ChangedSetting` to `_name_linked_to_setting`) and interactions; winner warnings.

Register each new file in `tools/toolbox_registry.py` (FILES and LAYERS).

## Files

- the four modules and their new siblings; `tools/toolbox_registry.py`; their tests' imports

## Done when

- No Report module past the largest `report_explore_*` sibling without a reason in the Answer.
- Reports unchanged: the touched Workflows' walks pass.

## Answer

The four modules are split along their section dividers; each now keeps the size of its largest
`report_explore_*` sibling, `report_explore_grid.py` (471 lines): `report_prepare.py` 427,
`report_effects.py` 365 (`report_effects_targets.py` 401), `report_periods.py` 294,
`report_explore_models.py` 432. Four Report modules stay past that size, each with its reason
(held in `tests/repo/test_toolbox_registry.py`'s `REPORT_MODULES_PAST_THE_BAR`):

- `report.py` (1086): the helpers every Workflow's Report imports. Its six sections would split
  as these did, but the split moves every Report module's imports, so it is a ticket of its own.
- `report_describe.py` (674): one Workflow's parts, each section short. It was not one of this
  ticket's four; it splits along its dividers in a ticket of its own.
- `report_history.py` (568): the publication record's one writer, reader and checker. Split, the
  record's format would be known in two modules.
- `report_library.py` (564): the Evidence library's sections, written and indexed together; each
  is short and none is used elsewhere.

## Comments

- Tests phase: `tests/repo/test_toolbox_registry.py`'s `test_each_split_report_module_keeps_its_siblings_size` (each of the four), `test_no_report_module_passes_its_siblings_size_without_a_reason` and `test_each_report_module_let_past_its_siblings_size_is_still_past_it` test the line counts of `eda_helper/report*.py` against the largest `report_explore_*` module but the four being split (471, `report_explore_grid.py`, now); `REPORT_MODULES_PAST_THE_BAR` holds `report.py`, `report_describe.py`, `report_history.py`, `report_library.py` with a reason each, which the Answer should state (or revise). Registration of new files is held by the registry's existing tests; "Reports unchanged" by the touched Workflows' walks.
- Implement: split by moving whole top-level definitions (code unchanged) into siblings that never import their parent: `report_prepare` (435) into `_shared` (what the results hold, as `report_explore_shared`), `_distributions`, `_cards`, `_types_and_split`; `report_effects` (361) into `_read` (the `_Read` gathering, with `_graph_version_id_of`), `_targets` (Each Target, 404) and `_checks` (the checks and the search: Each Target alone left 546 lines); `report_periods` (293) into `_shared` (results and the timeline rebuilt, with `_summary_sentence`), `_searches`, `_weeks`; `report_explore_models` (431) into `_settings` (settings and interactions), `_leaderboards` (leaderboards, the search path and the winner's graphs and warnings: the warnings alone made a 30-line module, so they joined the leaderboards that choose the winner) and `_curves` (learning, model and cost curves). The Answer still needs the reasons for `REPORT_MODULES_PAST_THE_BAR`'s four. Callers updated to the moved names: `eda_helper/report_explore.py`, `eda_helper/report_explore_confirmation.py`, `tests/toolbox/explore_walks.py`, `tests/toolbox/test_report_explore.py`, `test_report_periods.py`, `test_report_prepare.py`; `tests/toolbox/test_steps_periods.py`'s `STEPS_AND_REPORTS` gained the 13 new Report modules so its one-way checks still read all the Workflows' Report code.
- Review fixes: wrote the Answer with the four reasons and restated `REPORT_MODULES_PAST_THE_BAR`'s reasons to match (Standards 1-2, Spec). Declined: renaming `size_bar` or fixing the bar as a constant (Standards 1, 3), since the ticket defines the bar as the largest `report_explore_*` sibling and a constant would go stale as siblings change; the smells: the `_shared` names follow `report_explore_shared`'s, `report_effects_checks` exists because Each Target alone was 546 lines, the winner's warnings sit with the leaderboards that choose the winner (recorded above), the private-name reaches and hand lists are the repo's existing pattern, and each split's import changes are the cost of the split the ticket asks for.
- Left for the maintainer: splitting `report.py` and `report_describe.py` along their dividers, outside this ticket's Files.
- Fixer: `test_designs.py::test_balance_scales_along_its_column_count_and_its_peak_stays_flat` failed at 2.54x against its 2.5x bound on sub-0.05 s jobs, a timing flake: the ticket touches no design code, and five reruns of the node passed; nothing changed.
