"""The Toolbox's registry, `tools/toolbox_registry.py`: which files `eda_helper/` holds and
what each may import.

The repo's `eda_helper/` must hold only registered files and import only what each may, and
each kind of finding is shown on a sample folder planted for the test.
"""

from __future__ import annotations

from pathlib import Path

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
