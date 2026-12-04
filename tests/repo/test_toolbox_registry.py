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
