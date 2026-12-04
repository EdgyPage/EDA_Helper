"""The Toolbox's public names: exactly the eleven the tracker decided, each with its signature.

v1-16 Q101 decided nine, v1-29 the tenth (`guide`) and v1-30 Q124 the eleventh
(`example_study`); gap G3 made `to_csv` a top-level function and G4 gave `example_study` its
folder. A new public name needs a ticket ("No new public name without a ticket"), so a name
added, dropped or reshaped fails here until this table is changed with that ticket.

It also holds that every Python file the registry lists imports and says its one job.
"""

from __future__ import annotations

import ast
import inspect
import sys
import types
from pathlib import Path

import pytest

import eda_helper
import toolbox_registry

# Every Python file of the Toolbox, imported here so a file that doesn't import fails (guide.py
# is imported by eda_helper itself, whose `guide` is the function).
from eda_helper import (  # noqa: F401 - imported to show each one imports
    artifacts, associations, cache, charts_distributions, charts_findings, checkpoints,
    clean_dataset, cleaning, cleaning_template, collinearity, column_types, dashboard,
    effect_sizes, effects_models, example, graph, graph_data, intervals, leads, lineage,
    notebooks, page, period_search, period_tests, read, records, refusals, report,
    report_effects, report_explore, report_periods, report_prepare, run, run_file, run_plan,
    segments, split, steps_effects, steps_explore, steps_periods, steps_prepare, streamed_fits,
    study, suite_control_charts, suite_distributions, suite_models, suite_tests,
    suite_transforms, units, wording, workflows)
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
    "decide": ("(self, proposal_id: 'str', answer: 'object', *, reason: 'str' = '') "
               "-> 'None'"),
    "accept_all": "(self) -> 'None'",
}
PYTHON_FILES = sorted(name for name in toolbox_registry.FILES if name.endswith(".py"))


def public_names_of(value: object) -> set[str]:
    """The names a user reaches on `value` without an underscore, the Toolbox's own files left
    out."""
    return {name for name in dir(value)
            if not name.startswith("_")
            and not isinstance(getattr(value, name), types.ModuleType)}


def test_there_are_eleven_public_names() -> None:
    assert len(TOP_LEVEL) + len(STUDY_METHODS) + len(RUN_METHODS) == 11


def test_the_toolbox_s_module_level_public_names_are_exactly_the_five() -> None:
    assert sorted(eda_helper.__all__) == sorted(TOP_LEVEL)
    assert public_names_of(eda_helper) == set(TOP_LEVEL)


def test_a_study_and_a_run_have_exactly_their_public_methods() -> None:
    assert public_names_of(Study) == set(STUDY_METHODS)
    assert public_names_of(Run) == set(RUN_METHODS)


@pytest.mark.parametrize("name", sorted(TOP_LEVEL))
def test_each_module_level_name_has_its_decided_signature(name: str) -> None:
    assert str(inspect.signature(getattr(eda_helper, name))) == TOP_LEVEL[name]


@pytest.mark.parametrize(("public_class", "methods"),
                         [(Study, STUDY_METHODS), (Run, RUN_METHODS)])
def test_each_method_has_its_decided_signature(public_class: type,
                                                methods: dict[str, str]) -> None:
    for name, signature in methods.items():
        assert str(inspect.signature(getattr(public_class, name))) == signature, name


@pytest.mark.parametrize("name", sorted(TOP_LEVEL))
def test_each_module_level_name_says_what_it_does_for_help(name: str) -> None:
    assert inspect.getdoc(getattr(eda_helper, name))


def test_each_method_says_what_it_does_for_help() -> None:
    for public_class, methods in ((Study, STUDY_METHODS), (Run, RUN_METHODS)):
        for name in methods:
            assert inspect.getdoc(getattr(public_class, name)), name


def test_every_python_file_of_the_toolbox_is_imported_above() -> None:
    for file_name in PYTHON_FILES:
        module_name = f"{toolbox_registry.FOLDER}.{file_name.removesuffix('.py')}"
        if file_name == "__init__.py":
            module_name = toolbox_registry.FOLDER
        assert module_name in sys.modules, file_name


@pytest.mark.parametrize("file_name", PYTHON_FILES)
def test_each_python_file_of_the_toolbox_says_its_one_job(file_name: str) -> None:
    path = ROOT / toolbox_registry.FOLDER / file_name
    assert ast.get_docstring(ast.parse(path.read_text(encoding="utf-8")))
