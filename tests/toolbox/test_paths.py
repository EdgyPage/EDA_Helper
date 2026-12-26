"""Paths, `eda_helper/paths.py`: the one place the Toolbox's folder is found and the fixed names
of the files and folders a Study holds are written, and the next version name of anything a
Study keeps."""

from __future__ import annotations

import ast
from pathlib import Path

import eda_helper as eh
from eda_helper import paths

TOOLBOX = Path(eh.__file__).parent
# The fixed names that only paths.py writes: a Study made by an earlier Toolbox holds them, so
# each is fixed for good.
FIXED_NAMES = {"RUN_FILE": "run.json", "LINEAGE_FILE": "lineage.json",
               "PACKET_FOLDER": "packet", "VERSION_FILE": "version.txt",
               "DASHBOARD": "dashboard.html", "GUIDE_PAGE": "guide.html",
               "CLEANING_TEMPLATE": "cleaning_template.py", "OVERVIEW": "overview.html",
               "PROFILE_FILE": "profile.json"}


def test_the_toolbox_s_folder_is_the_one_its_files_are_in() -> None:
    assert paths.TOOLBOX_FOLDER == TOOLBOX
    for name in ("VERSION_FILE", "DASHBOARD", "GUIDE_PAGE", "CLEANING_TEMPLATE"):
        assert (paths.TOOLBOX_FOLDER / getattr(paths, name)).is_file(), name


def test_each_fixed_name_is_the_one_a_study_already_holds() -> None:
    assert {name: getattr(paths, name) for name in FIXED_NAMES} == FIXED_NAMES
    assert (paths.RAW_FOLDER, paths.CLEANING_FOLDER, paths.RUN_PREFIX) == (
        "raw", "cleaning", "run")


def test_the_toolbox_s_version_is_read_from_its_version_file() -> None:
    version = paths.toolbox_version()
    assert version.startswith("EDA Helper ")
    assert version == (TOOLBOX / "version.txt").read_text(encoding="utf-8").strip()


def test_no_other_toolbox_file_finds_the_folder_or_writes_a_fixed_name() -> None:
    found = []
    for path in sorted(TOOLBOX.rglob("*.py")):
        if path.name == "paths.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        docstrings = {id(node.body[0].value) for node in ast.walk(tree)
                      if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef))
                      and node.body and isinstance(node.body[0], ast.Expr)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id == "__file__":
                found.append(f"{path.name}:{node.lineno} reads __file__")
            elif (isinstance(node, ast.Constant) and id(node) not in docstrings
                  and node.value in FIXED_NAMES.values()):
                found.append(f"{path.name}:{node.lineno} writes {node.value!r}")
    assert found == []


def test_the_first_version_is_1(tmp_path: Path) -> None:
    assert paths.next_version_name(tmp_path, "clean-orders") == "clean-orders-1"


def test_the_next_version_follows_the_highest_folder_or_file(tmp_path: Path) -> None:
    for name in ("clean-orders-1", "clean-orders-3", "clean-orders-eu-7",
                 "clean-orders-9.partial", "clean-orders"):
        (tmp_path / name).mkdir()
    for name in ("causal-graph-1.json", "causal-graph-2.json", "causal-graph-11.json"):
        (tmp_path / name).write_text("{}", encoding="utf-8")
    assert paths.next_version_name(tmp_path, "clean-orders") == "clean-orders-4"
    assert paths.next_version_name(tmp_path, "clean-orders-eu") == "clean-orders-eu-8"
    assert paths.next_version_name(tmp_path, "causal-graph") == "causal-graph-12"
    assert paths.next_version_name(tmp_path, "periods-weekly") == "periods-weekly-1"


def test_fixed_report_names_live_only_in_paths() -> None:
    assert paths.REPORT_FILE == "report.html"
    names = {"REPORT_FILE", "SNAPSHOTS_FOLDER", "REBUILD_STEM"}
    defined = set()
    for path in Path(paths.__file__).parent.rglob("*.py"):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                defined.update((path.name, target.id) for target in targets
                               if isinstance(target, ast.Name) and target.id in names)
    assert defined == {("paths.py", name) for name in names}
