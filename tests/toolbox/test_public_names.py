"""The Toolbox's public names: exactly the nineteen the tracker decided, each with its
signature.

v1-16 Q101 decided nine, v1-29 the tenth (`guide`) and v1-30 Q124 the eleventh
(`example_study`); gap G3 made `to_csv` a top-level function and G4 gave `example_study` its
folder. 0.2's D18 Q8 added three: a Run's `model`, and the `predict` and `card` of the fitted
model it returns. Report 24 added snapshot_report and rebuild_report.
Report 28 added export_topics. 0.6's D24 added copy_with_notes, and its build ticket 27 added
build_scripts.
A new public name needs a ticket ("No new public name without a ticket"), so
a name added, dropped or reshaped fails here until this table is changed with that ticket.

It also holds that every Python file the registry lists imports and says its one job, and
that the Report modules keep their private names to themselves and write each shared job once.
"""

from __future__ import annotations

import ast
import inspect
import sys
import types
from pathlib import Path

import pytest

import eda_helper
import report_checks
import toolbox_registry

# Every Python file of the Toolbox, imported here so a file that doesn't import fails (guide.py
# is imported by eda_helper itself, whose `guide` is the function).
from eda_helper import (  # noqa: F401 - imported to show each one imports
    artifacts, associations, augmentation, bayesian_network, best_level, cache, capability,
    charts_distributions, charts_experiment, charts_findings, charts_models, charts_place,
    charts_quality, charts_time, charts_winner, checkpoints, clean_dataset, cleaning,
    cleaning_template, collinearity, column_types, comparing, conformal, costs, dashboard,
    data_quality, designs, drift, effect_sizes, effects_models, encodings, error_costs,
    example, features, forecasting, graph, graph_data, graph_menu, graphical_models,
    group_features, halving, interactions, intervals, leads, leakage, links, locations,
    missing_data, model_cards, model_weights, moves, notebooks, notes, outliers, page, paths,
    period_search, period_tests, predictions, predictor_record, read, records, reduction,
    refusals, report, report_build, report_claims, report_decided, report_describe,
    report_describe_distributions, report_describe_process, report_describe_relationships,
    report_describe_shared, report_figures, report_results, report_statements, report_effects,
    report_effects_checks, report_effects_dependences, report_effects_findings,
    report_effects_read, report_effects_targets, report_evidence, report_experiment,
    report_experiment_checks, report_explore, report_explore_cards,
    report_explore_confirmation, report_explore_control_charts, report_explore_curves,
    report_explore_distributions, report_explore_drift, report_explore_features,
    report_explore_grid, report_explore_leaderboards, report_explore_models,
    report_explore_node_gains, report_explore_opening, report_explore_pruning,
    report_explore_read, report_explore_segments, report_explore_settings,
    report_explore_shared, report_exposure, report_forecast, report_gallery, report_history,
    report_library, report_overview, report_pages, report_periods, report_periods_searches,
    report_periods_shared, report_periods_weeks, report_publish, report_run, report_share,
    report_shared_topics, report_topics, report_prepare, report_prepare_cards,
    report_prepare_distributions, report_prepare_shared, report_prepare_types_and_split, rules,
    run, run_file, run_log, run_plan, run_summary, runtime_growth, screens, search, segments,
    segments_best_level, segments_detectable, segments_survival, shuffle_test, split,
    steps_describe, steps_effects, steps_experiment, steps_explore, steps_explore_confirmation,
    steps_explore_control_charts, steps_explore_dataset, steps_explore_distributions,
    steps_explore_drift, steps_explore_features, steps_explore_grid,
    steps_explore_interactions, steps_explore_model_cards, steps_explore_model_costs,
    steps_explore_model_details, steps_explore_model_fills, steps_explore_model_intervals,
    steps_explore_model_leaderboards, steps_explore_model_replay, steps_explore_model_rows,
    steps_explore_model_sizes, steps_explore_model_time_to_event, steps_explore_models,
    steps_explore_node_gains, steps_explore_pruning, steps_explore_run_log,
    steps_explore_run_log_search,
    steps_explore_run_plan, steps_explore_search, steps_explore_search_candidates,
    steps_explore_search_families, steps_explore_search_fits, steps_explore_search_gate,
    steps_explore_search_halving, steps_explore_search_lists, steps_explore_search_moves,
    steps_explore_search_neighbours, steps_explore_search_path,
    steps_explore_search_rounds, steps_explore_segments,
    steps_forecast, steps_periods, steps_prepare, streamed_fits, study, suite_control_charts,
    suite_distributions, suite_models, suite_tests, suite_transforms, survival, target_gate,
    text, text_features, understanding, units, winner_checks, wording, workflows)
from eda_helper.predictions import FittedModel
from eda_helper.run import Run
from eda_helper.study import Study

ROOT = Path(__file__).resolve().parents[2]

# Each module-level public name, with its signature as help() shows it.
TOP_LEVEL = {
    "new_study": "(folder: 'str | Path') -> 'Study'",
    "open_study": "(folder: 'str | Path') -> 'Study'",
    "guide": "() -> 'None'",
    "example_study": "(folder: 'str | Path') -> 'Study'",
    "to_csv": "(clean_folder: 'str | Path', csv_path: 'str | Path') -> 'None'",
}
# Each public method of a Study and of a Run, with its signature.
STUDY_METHODS = {
    "new_run": "(self, workflow: 'str', name: 'str') -> 'Run'",
    "open_run": "(self, name: 'str') -> 'Run'",
}
RUN_METHODS = {
    "apply_edit": "(self, path: 'str | Path') -> 'None'",
    "go": "(self) -> 'None'",
    "snapshot_report": "(self, name: 'str') -> 'Path'",
    "export_topics": "(self, destination: 'str | Path') -> 'Path'",
    "copy_with_notes": "(self, destination: 'str | Path') -> 'Path'",
    "rebuild_report": "(self) -> 'Path'",
    "decide": ("(self, proposal_id: 'str', answer: 'object', *, reason: 'str' = '') "
               "-> 'None'"),
    "accept_all": "(self) -> 'None'",
    "model": ("(self, target: 'str', model: 'str', predictors: 'str' = 'full') "
              "-> 'FittedModel'"),
    "build_scripts": "(self, model: 'str') -> 'list[Path]'",
}
# The fitted model `Run.model` returns: its one method, with its signature, and its `card`, a
# property holding the Model card as a dict.
FITTED_MODEL_METHODS = {
    "predict": "(self, path: 'str | Path') -> 'Path'",
}
FITTED_MODEL_PROPERTIES = {"card"}
PYTHON_FILES = sorted(name for name in toolbox_registry.FILES if name.endswith(".py"))


def public_names_of(value: object) -> set[str]:
    """The names a user reaches on `value` without an underscore, the Toolbox's own files left
    out."""
    return {name for name in dir(value)
            if not name.startswith("_")
            and not isinstance(getattr(value, name), types.ModuleType)}


def test_the_public_name_lists_hold_every_decided_name() -> None:
    assert len(TOP_LEVEL) + len(STUDY_METHODS) + len(RUN_METHODS) + len(
        FITTED_MODEL_METHODS) + len(FITTED_MODEL_PROPERTIES) == 19


def test_the_toolbox_s_module_level_public_names_are_exactly_its_top_level_names() -> None:
    assert sorted(eda_helper.__all__) == sorted(TOP_LEVEL)
    assert public_names_of(eda_helper) == set(TOP_LEVEL)


def test_a_study_and_a_run_have_exactly_their_public_methods() -> None:
    assert public_names_of(Study) == set(STUDY_METHODS)
    assert public_names_of(Run) == set(RUN_METHODS)
    assert public_names_of(FittedModel) == set(FITTED_MODEL_METHODS) | FITTED_MODEL_PROPERTIES


def test_a_fitted_model_s_card_is_a_property_saying_what_it_holds_for_help() -> None:
    for name in FITTED_MODEL_PROPERTIES:
        assert isinstance(vars(FittedModel)[name], property), name
        assert inspect.getdoc(vars(FittedModel)[name]), name


@pytest.mark.parametrize("name", sorted(TOP_LEVEL))
def test_each_module_level_name_has_its_decided_signature(name: str) -> None:
    assert str(inspect.signature(getattr(eda_helper, name))) == TOP_LEVEL[name]


@pytest.mark.parametrize(("public_class", "methods"),
                         [(Study, STUDY_METHODS), (Run, RUN_METHODS),
                          (FittedModel, FITTED_MODEL_METHODS)])
def test_each_method_has_its_decided_signature(public_class: type,
                                                methods: dict[str, str]) -> None:
    for name, signature in methods.items():
        assert str(inspect.signature(getattr(public_class, name))) == signature, name


@pytest.mark.parametrize("name", sorted(TOP_LEVEL))
def test_each_module_level_name_says_what_it_does_for_help(name: str) -> None:
    assert inspect.getdoc(getattr(eda_helper, name))


def test_each_method_says_what_it_does_for_help() -> None:
    for public_class, methods in ((Study, STUDY_METHODS), (Run, RUN_METHODS),
                                  (FittedModel, FITTED_MODEL_METHODS)):
        for name in methods:
            assert inspect.getdoc(getattr(public_class, name)), name


def test_every_python_file_of_the_toolbox_is_imported_above() -> None:
    for file_name in PYTHON_FILES:
        module_name = f"{toolbox_registry.FOLDER}.{file_name.removesuffix('.py')}"
        module_name = module_name.replace("/", ".").removesuffix(".__init__")
        assert module_name in sys.modules, file_name


@pytest.mark.parametrize("file_name", PYTHON_FILES)
def test_each_python_file_of_the_toolbox_says_its_one_job(file_name: str) -> None:
    path = ROOT / toolbox_registry.FOLDER / file_name
    assert ast.get_docstring(ast.parse(path.read_text(encoding="utf-8")))


# The parts that keep their private names even from their own family.
PRIVATE_IN_THE_FAMILY = ("report_describe_", "report_explore_cards")


def _report_trees() -> dict[str, ast.Module]:
    return {path.stem: ast.parse(path.read_text(encoding="utf-8"))
            for path in report_checks.report_modules()}


def _private_reaches(name: str, tree: ast.Module, modules: set[str]) -> list[str]:
    """Each `_`-name the module `name` takes from another of `modules`, as `module._name`,
    whether imported by name or read off the imported module."""
    bound: dict[str, str] = {}
    reaches = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.level != 1:
            continue
        if node.module is None:
            bound |= {alias.asname or alias.name: alias.name for alias in node.names
                      if alias.name in modules}
        elif node.module in modules and node.module != name:
            reaches += [f"{node.module}.{alias.name}" for alias in node.names
                        if alias.name.startswith("_")]
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
                and node.value.id in bound and node.attr.startswith("_")
                and bound[node.value.id] != name):
            reaches.append(f"{bound[node.value.id]}.{node.attr}")
    return sorted(set(reaches))


def _may_share_private_names(name: str, source: str) -> bool:
    """Whether the Report module `name` may take a private name from `source`: only from a
    part split off its own Workflow's Report, and not from one that keeps its names to
    itself."""
    for workflow in workflows.WORKFLOWS:
        family = [path.stem for path in report_checks.workflow_report_modules(workflow)]
        if name in family and source in family:
            return (source != f"report_{workflow}"
                    and not source.startswith(PRIVATE_IN_THE_FAMILY))
    return False


def test_no_report_module_reaches_into_another_s_private_names() -> None:
    trees = _report_trees()
    found = []
    for name, tree in trees.items():
        found += [f"{name} takes {reach}" for reach in _private_reaches(name, tree, set(trees))
                  if not _may_share_private_names(name, reach.split(".")[0])]
    assert found == []


def _body_of(function: ast.FunctionDef) -> str:
    """A function's arguments and code without its name or docstring, to compare with
    another's."""
    body = [statement for statement in function.body
            if not (isinstance(statement, ast.Expr)
                    and isinstance(statement.value, ast.Constant))]
    return ast.dump(function.args) + ast.dump(ast.Module(body=body, type_ignores=[]))


def test_no_two_report_modules_write_the_same_function() -> None:
    written: dict[str, list[str]] = {}
    for name, tree in _report_trees().items():
        for node in tree.body:
            if isinstance(node, ast.FunctionDef):
                written.setdefault(_body_of(node), []).append(f"{name}.{node.name}")
    copies = [places for places in written.values()
              if len({place.split(".")[0] for place in places}) > 1]
    assert copies == []
