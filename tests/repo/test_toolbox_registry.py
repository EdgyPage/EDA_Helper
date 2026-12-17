"""The Toolbox's registry, `tools/toolbox_registry.py`: which files `eda_helper/` holds and
what each may import.

The repo's `eda_helper/` must hold only registered files and import only what each may, and
each kind of finding is shown on a sample folder planted for the test.
"""

from __future__ import annotations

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
        (folder / name).write_text(text, encoding="utf-8")
    return folder


def test_a_file_the_registry_does_not_list_is_found(tmp_path: Path) -> None:
    folder = planted(tmp_path, {"stray.py": "x = 1\n"})
    assert toolbox_registry.files_unregistered(folder) == ["stray.py"]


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
    ("text_features", "SAMPLE_ROWS", 200_000),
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


def test_every_python_file_of_the_toolbox_has_one_layer() -> None:
    modules = [name.removesuffix(".py") for name in toolbox_registry.FILES
               if name.endswith(".py")]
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
REPORT_MODULES_PAST_THE_BAR = {
    "report.py": ("the helpers every Workflow's Report imports; splitting its six sections"
                  " moves every Report module's imports, a ticket of its own"),
    "report_describe.py": ("one Workflow's parts, each section short; outside ticket 09's"
                           " four, it splits along its dividers in a ticket of its own"),
    "report_history.py": ("the publication record's one writer, reader and checker; split,"
                          " its format would be known in two modules"),
    "report_library.py": ("the Evidence library's sections, written and indexed together;"
                          " each section is short and none is used elsewhere"),
}

# The modules split along their section dividers to the size their siblings keep.
SPLIT_REPORT_MODULES = ("report_prepare.py", "report_effects.py", "report_periods.py",
                        "report_explore_models.py")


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
