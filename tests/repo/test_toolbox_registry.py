"""The Toolbox's registry, `tools/toolbox_registry.py`: which files `eda_helper/` holds and
what each may import.

The repo's `eda_helper/` must hold only registered files and import only what each may, and
each kind of finding is shown on a sample folder planted for the test.
"""

from __future__ import annotations

import ast
from pathlib import Path
from types import ModuleType

import pytest

import toolbox_registry

ROOT = Path(__file__).resolve().parents[2]


def planted(tmp_path: Path, files: dict[str, str]) -> Path:
    """A Toolbox folder holding `files`, each name with its text."""
    folder = tmp_path / toolbox_registry.FOLDER
    folder.mkdir()
    for name, text in files.items():
        (folder / name).parent.mkdir(exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    return folder


def test_a_file_the_registry_does_not_list_is_found(tmp_path: Path) -> None:
    folder = planted(tmp_path, {"stray.py": "x = 1\n"})
    assert toolbox_registry.files_unregistered(folder) == ["stray.py"]


def test_a_file_in_a_folder_of_the_toolbox_is_listed_by_its_path(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(toolbox_registry, "FILES", ("run_log/__init__.py", "run_log/gone.py"))
    folder = planted(tmp_path, {"run_log/__init__.py": "", "run_log/stray.py": "",
                                "run_log/__pycache__/stray.pyc": ""})
    assert toolbox_registry.files_unregistered(folder) == ["run_log/stray.py"]
    assert toolbox_registry.files_missing(folder) == ["run_log/gone.py"]


def test_the_repo_s_toolbox_holds_exactly_the_registered_files() -> None:
    folder = ROOT / toolbox_registry.FOLDER
    assert toolbox_registry.files_unregistered(folder) == []
    assert toolbox_registry.files_missing(folder) == []


def test_each_toolbox_file_imports_only_what_the_registry_allows_it() -> None:
    assert toolbox_registry.imports_outside(ROOT / toolbox_registry.FOLDER) == []


def test_the_registry_has_the_new_analysis_and_chart_modules_in_their_layers() -> None:
    analysis = {
        "features", "encodings", "group_features", "augmentation", "reduction",
        "graphical_models", "bayesian_network", "interactions", "search", "halving",
        "outliers", "drift", "understanding", "conformal", "error_costs",
    }
    charts = {"charts_models"}
    expected_layers = {"L2 statistics": analysis, "L3 pages and graphs": charts}
    for layer, modules in expected_layers.items():
        assert modules <= set(dict(toolbox_registry.LAYERS)[layer])
    assert {f"{name}.py" for name in analysis | charts} <= set(toolbox_registry.FILES)


# The files 0.4 adds, by layer: each a stub until the ticket that fills it.
NEW_MODULES_BY_LAYER = {
    "L2 statistics": (
        "capability", "best_level", "survival", "text_features", "locations", "forecasting",
        "designs", "segments_detectable", "segments_best_level", "segments_survival"),
    "L3 pages and graphs": ("charts_quality", "charts_time", "charts_place",
                            "charts_experiment"),
    "L4 steps": ("steps_experiment", "steps_forecast"),
    "L5 Workflow Reports": ("report_experiment", "report_forecast"),
}
NEW_MODULES = sorted(name for names in NEW_MODULES_BY_LAYER.values() for name in names)

# The constants the decisions fix, each in the stub that will use it, so the stated costs
# can be held to them.
ANSWER_CONSTANTS = [
    ("capability", "PERCENTILE_METHOD_VALUES", 10_000),
    ("capability", "QQ_CORRELATION_FLOOR", 0.99),
    ("capability", "CAPABILITY_REFERENCE", 1.33),
    ("charts_quality", "PARETO_BARS", 20),
    ("segments_detectable", "FLAG_RATIO", 2),
    ("best_level", "LEVELS_SHOWN", 8),
    ("best_level", "LEVELS_KEPT", 7),
    ("best_level", "OTHER_LEVEL", "Other"),
    ("survival", "KAPLAN_MEIER_LEVELS", 8),
    ("survival", "HORIZON_DAYS", (30, 90, 365)),
    ("text_features", "TEXT_SAMPLE_ROWS", 200_000),
    ("text_features", "TERMS", 50),
    ("text_features", "TERMS_RANGE", (10, 200)),
    ("text_features", "TERM_FLOOR_ROWS", 50),
    ("text_features", "TERM_FLOOR_UNITS", 20),
    ("text_features", "PRIVACY_ROWS", 20),
    ("text_features", "PRIVACY_UNITS", 5),
    ("text_features", "TERMS_PER_LEVEL", 15),
    ("text_features", "TFIDF_COMPONENTS", 20),
    ("locations", "HEXAGON_FLOOR_ROWS", 10),
    ("locations", "GRID_CELL_KM", 50),
    ("locations", "MOST_CLUSTERS", 20),
    ("locations", "NEAR_KM", 1),
    ("forecasting", "HORIZON_WEEKS", 13),
    ("forecasting", "HORIZON_RANGE", (4, 52)),
    ("forecasting", "MOST_P", 2),
    ("forecasting", "MOST_Q", 2),
    ("forecasting", "MOST_D", 1),
    ("forecasting", "FOURIER_PAIRS", 4),
    ("forecasting", "SEASONAL_YEARS", 2),
    ("designs", "SRM_P_VALUE", 0.001),
    ("designs", "BALANCE_LIMIT", 0.1),
]


def test_the_registry_has_every_new_module_in_its_layer() -> None:
    layers = dict(toolbox_registry.LAYERS)
    for layer, modules in NEW_MODULES_BY_LAYER.items():
        assert set(modules) <= set(layers[layer]), layer
    assert {f"{name}.py" for name in NEW_MODULES} <= set(toolbox_registry.FILES)


def test_the_segment_readings_sit_at_the_segments_layer() -> None:
    layer_of = {module: layer for layer, modules in toolbox_registry.LAYERS
                for module in modules}
    for reading in ("segments_detectable", "segments_best_level", "segments_survival"):
        assert layer_of[reading] == layer_of["segments"]


def new_modules() -> dict[str, ModuleType]:
    """Each new module, imported, by name."""
    from eda_helper import (best_level, capability, charts_experiment, charts_place,
                            charts_quality, charts_time, designs, forecasting, locations,
                            report_experiment, report_forecast, segments_best_level,
                            segments_detectable, segments_survival, steps_experiment,
                            steps_forecast, survival, text_features)
    modules = (best_level, capability, charts_experiment, charts_place, charts_quality,
               charts_time, designs, forecasting, locations, report_experiment,
               report_forecast, segments_best_level, segments_detectable, segments_survival,
               steps_experiment, steps_forecast, survival, text_features)
    return {module.__name__.rsplit(".", 1)[-1]: module for module in modules}


def test_every_new_stub_imports_and_says_its_one_job() -> None:
    modules = new_modules()
    assert sorted(modules) == NEW_MODULES
    undocumented = [name for name, module in modules.items()
                    if not (module.__doc__ or "").strip()]
    assert undocumented == []


@pytest.mark.parametrize(("name", "constant", "value"), ANSWER_CONSTANTS,
                         ids=[f"{name}.{constant}" for name, constant, _ in ANSWER_CONSTANTS])
def test_each_stub_carries_the_constant_its_decision_fixes(name: str, constant: str,
                                                          value: object) -> None:
    assert getattr(new_modules()[name], constant) == value


def test_python_s_cache_is_not_a_toolbox_file(tmp_path: Path) -> None:
    folder = planted(tmp_path, {})
    (folder / "__pycache__").mkdir()
    assert toolbox_registry.files_unregistered(folder) == []


def test_an_import_beyond_the_standard_library_and_the_allowed_libraries_is_found(
        tmp_path: Path) -> None:
    folder = planted(tmp_path, {"reading.py": (
        "import json\nimport numpy as np\nimport requests\nfrom sklearn.linear_model import"
        " LinearRegression\nfrom . import shared\nfrom polars import DataFrame\n")})
    assert toolbox_registry.imports_outside(folder) == ["reading.py imports polars",
                                                        "reading.py imports requests"]


def test_an_optional_library_is_imported_only_where_its_absence_is_caught(
        tmp_path: Path) -> None:
    # Ticket 01: pyarrow and matplotlib may be missing on the work computer, so the Toolbox
    # must run without them.
    folder = planted(tmp_path, {
        "fast.py": ("try:\n    import pyarrow.csv\nexcept ImportError:\n    pyarrow = None\n"),
        "also_fast.py": ("try:\n    from matplotlib import pyplot\n"
                         "except (ModuleNotFoundError, OSError):\n    pyplot = None\n"),
        "careless.py": "import pyarrow\n",
        "wrong_catch.py": ("try:\n    import matplotlib\nexcept ValueError:\n    pass\n")})
    assert toolbox_registry.imports_outside(folder) == [
        "careless.py imports pyarrow outside a try that catches ImportError",
        "wrong_catch.py imports matplotlib outside a try that catches ImportError"]


def test_threadpoolctl_is_optional_and_only_the_run_summary_imports_it() -> None:
    # The user approved it for one use: to record the matrix library a run computed with.
    assert toolbox_registry.OPTIONAL_LIBRARIES.get("threadpoolctl") == "threadpoolctl"
    folder = ROOT / toolbox_registry.FOLDER
    importers = [path.name for path in sorted(folder.rglob("*.py"))
                 if any(name.split(".")[0] == "threadpoolctl" for name, _ in
                        toolbox_registry.imported(ast.parse(path.read_text(encoding="utf-8"))))]
    assert importers == ["run_summary.py"]


def test_every_python_file_of_the_toolbox_has_one_layer() -> None:
    # A folder inside the Toolbox is one module.
    modules = {name.removesuffix(".py").split("/")[0] for name in toolbox_registry.FILES
               if name.endswith(".py")}
    layered = [module for _, layer_modules in toolbox_registry.LAYERS
               for module in layer_modules]
    assert sorted(layered) == sorted(modules)


def test_no_toolbox_module_imports_one_of_a_higher_layer() -> None:
    assert toolbox_registry.upward_imports(ROOT / toolbox_registry.FOLDER) == []


def test_no_toolbox_module_imports_itself_through_others() -> None:
    assert toolbox_registry.import_cycles(ROOT / toolbox_registry.FOLDER) == []


def test_an_import_of_a_higher_layer_is_found(tmp_path: Path) -> None:
    # `records` is L0 and `page` L3: `page` importing `records` points down, which is allowed.
    folder = planted(tmp_path, {
        "records.py": "from . import page\nfrom .refusals import refuse\n",
        "page.py": "from .records import ArtifactData\n",
        "refusals.py": ""})
    assert toolbox_registry.upward_imports(folder) == [
        "records.py (L0 foundation) imports page (L3 pages and graphs)"]


def test_the_imports_of_a_file_in_a_folder_are_read_too(tmp_path: Path) -> None:
    """A folder is one module of the Toolbox: its files' `..` imports are its own."""
    folder = planted(tmp_path, {
        "run_log/__init__.py": "from .actions import ACTIONS\n",
        "run_log/actions.py": "import requests\nfrom ..report import links_of\n",
        "report.py": "from .run_log import ACTIONS\n"})
    assert toolbox_registry.imports_outside(folder) == ["run_log/actions.py imports requests"]
    (upward,) = toolbox_registry.upward_imports(folder)
    assert "run_log" in upward and "imports report" in upward
    (cycle,) = toolbox_registry.import_cycles(folder)
    assert {"run_log", "report"} == set(cycle.split(" -> "))


def test_an_import_inside_a_function_is_read_too(tmp_path: Path) -> None:
    folder = planted(tmp_path, {"text.py": "def f() -> None:\n    from . import report\n",
                                "report.py": ""})
    assert toolbox_registry.upward_imports(folder) == [
        "text.py (L0 foundation) imports report (L3 pages and graphs)"]


def test_an_import_cycle_is_found(tmp_path: Path) -> None:
    # Three modules of one layer, each importing the next: no import points up, but together
    # they close a cycle.
    folder = planted(tmp_path, {"run.py": "from . import study\n",
                                "study.py": "from .workflows import WORKFLOWS\n",
                                "workflows.py": "from .run import Run\n",
                                "notebooks.py": "from .workflows import WORKFLOWS\n"})
    assert toolbox_registry.upward_imports(folder) == []
    assert toolbox_registry.import_cycles(folder) == ["run -> study -> workflows -> run"]


# The Report modules let past the size their `report_explore_*` siblings keep, each with why.
# A module grows past that size only with its reason written here.
REPORT_MODULES_PAST_THE_BAR: dict[str, str] = {}

# The modules split along their section dividers to the size their siblings keep.
SPLIT_REPORT_MODULES = ("report_prepare.py", "report_effects.py", "report_periods.py",
                        "report_explore_models.py", "report.py", "report_describe.py")


def lines_of(name: str) -> int:
    """How many lines the Toolbox's file `name` holds."""
    text = (ROOT / toolbox_registry.FOLDER / name).read_text(encoding="utf-8")
    return len(text.splitlines())


def size_bar() -> int:
    """The size of the largest `report_explore_*` module but the modules being split."""
    return max(lines_of(name) for name in toolbox_registry.FILES
               if name.startswith("report_explore_") and name not in SPLIT_REPORT_MODULES)


@pytest.mark.parametrize("name", SPLIT_REPORT_MODULES)
def test_each_split_report_module_keeps_its_siblings_size(name: str) -> None:
    assert lines_of(name) <= size_bar(), name


def test_no_report_module_passes_its_siblings_size_without_a_reason() -> None:
    reports = [name for name in toolbox_registry.FILES
               if name.startswith("report") and name.endswith(".py")]
    past = {name for name in reports if lines_of(name) > size_bar()}
    unexplained = sorted(past - set(REPORT_MODULES_PAST_THE_BAR))
    assert not unexplained, unexplained


def test_each_report_module_let_past_its_siblings_size_is_still_past_it() -> None:
    within = [name for name in REPORT_MODULES_PAST_THE_BAR
              if lines_of(name) <= size_bar()]
    assert not within, within


# The models step is split along its parts, one module for each reason to change (0.5's 80).
MODELS_STEP = "steps_explore_models"
MODELS_STEP_LINES = 1_050  # "about 1,000"

# The steps layer's modules that hold another step's work: every module of the layer but
# these is a part of the models step, so a new one is held to its bar without being named here.
OTHER_STEP_MODULES = frozenset({
    "run_plan", "steps_prepare", "steps_explore", "steps_periods", "steps_effects",
    "steps_describe", "steps_experiment", "steps_forecast", "steps_explore_confirmation",
    "steps_explore_control_charts", "steps_explore_dataset", "steps_explore_distributions",
    "steps_explore_drift", "steps_explore_features", "steps_explore_grid",
    "steps_explore_interactions", "steps_explore_pruning", "steps_explore_run_plan",
    "steps_explore_segments",
})


def models_step_modules() -> list[str]:
    """The modules of the models step: the step's own, and those it is split into."""
    return sorted(set(dict(toolbox_registry.LAYERS)["L4 steps"]) - OTHER_STEP_MODULES)


def toolbox_trees(folder: Path) -> dict[str, ast.Module]:
    """Each Python module of the Toolbox's `folder`, parsed, by name."""
    return {path.stem: ast.parse(path.read_text(encoding="utf-8"))
            for path in folder.glob("*.py")}


def names_defined_in(tree: ast.Module) -> set[str]:
    """The functions, classes and constants a module defines itself."""
    found = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            found.add(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            found |= {name.id for target in targets for name in ast.walk(target)
                      if isinstance(name, ast.Name)}
    return found


def hands_on_its_arguments(function: ast.FunctionDef) -> bool:
    """Whether all a function does is call another with its own arguments, unchanged."""
    body = function.body[1:] if ast.get_docstring(function) else function.body
    if len(body) != 1 or not isinstance(body[0], (ast.Return, ast.Expr)):
        return False
    call = body[0].value
    if not isinstance(call, ast.Call) or not isinstance(call.func, (ast.Name, ast.Attribute)):
        return False
    if isinstance(call.func, ast.Attribute) and not isinstance(call.func.value, ast.Name):
        return False
    arguments = function.args
    own = [each.arg for each in
           (*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs)]
    given = [*call.args, *(keyword.value for keyword in call.keywords)]
    # A method called on an argument, such as `levels.astype`, does work of its own.
    called_on = call.func.value.id if isinstance(call.func, ast.Attribute) else None
    return (called_on not in own
            and [value.id if isinstance(value, ast.Name) else None for value in given] == own)


def passed_through(folder: Path, module: str) -> list[str]:
    """What `module` only passes on: each name another module of `folder` imports from it that
    it doesn't define, and each of its functions that only calls another."""
    trees = toolbox_trees(folder)
    defined = names_defined_in(trees[module])
    imported = {alias.name for tree in trees.values() for node in ast.walk(tree)
                if isinstance(node, ast.ImportFrom) and node.level == 1
                and node.module == module for alias in node.names}
    calls_only = {node.name for node in trees[module].body
                  if isinstance(node, ast.FunctionDef) and hands_on_its_arguments(node)}
    return sorted((imported - defined) | calls_only)


def test_each_module_of_the_models_step_holds_about_1_000_lines_at_most() -> None:
    past = {name: lines_of(f"{name}.py") for name in models_step_modules()
            if lines_of(f"{name}.py") > MODELS_STEP_LINES}
    assert not past, past


def test_no_module_of_the_models_step_imports_the_step() -> None:
    folder = ROOT / toolbox_registry.FOLDER
    parts = set(models_step_modules()) - {MODELS_STEP}
    importers = {name for name, tree in toolbox_trees(folder).items() for node in ast.walk(tree)
                 if isinstance(node, ast.ImportFrom) and node.level == 1
                 and (node.module == MODELS_STEP or node.module is None
                      and MODELS_STEP in {alias.name for alias in node.names})}
    assert not parts & importers, sorted(parts & importers)


def test_no_module_of_the_models_step_passes_through_another_s_work() -> None:
    folder = ROOT / toolbox_registry.FOLDER
    found = {name: passed_through(folder, name) for name in models_step_modules()}
    assert not any(found.values()), found


def test_a_name_or_a_call_only_passed_through_is_found(tmp_path: Path) -> None:
    folder = planted(tmp_path, {
        "home.py": "def fitted(rows, seed): return rows * seed\nLIMIT = 3\n",
        "between.py": ("from .home import LIMIT, fitted\n"
                       "OWN = LIMIT + 1\n"
                       "def refit(rows, seed):\n    \"\"\"Fit.\"\"\"\n"
                       "    return fitted(rows, seed=seed)\n"
                       "def fitted_twice(rows):\n    return fitted(rows, 2)\n"),
        "reader.py": "from .between import LIMIT, OWN, refit\n",
    })
    assert passed_through(folder, "between") == ["LIMIT", "refit"]
    assert passed_through(folder, "home") == []


def test_only_segments_works_out_the_slots_a_report_shows() -> None:
    trees = toolbox_trees(ROOT / toolbox_registry.FOLDER)
    found = sorted({
        name for name, tree in trees.items()
        if name.startswith(("steps_explore", "report_explore"))
        for node in ast.walk(tree)
        if isinstance(node, ast.Compare)
        and isinstance(node.ops[0], (ast.Lt, ast.LtE))
        and any(isinstance(part, ast.Constant) and part.value == "slot"
                for part in ast.walk(node.left))})
    assert found == [], "segments.shown_rows_of is the one home of a leaderboard's shown slots"
