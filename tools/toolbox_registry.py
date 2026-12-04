"""The Toolbox's folder, `eda_helper/`, defined once for every tool and test on `dev`.

The Toolbox is this one folder, pasted onto the work computer, never installed. `FILES` lists
every file it holds, and `files_unregistered` and `files_missing` say where the folder and the
list part. What a file may import besides the standard library and its own folder is
`may_import`'s answer: the libraries the work computer is assumed to have (`LIBRARIES`), and
the optional ones (`OPTIONAL_LIBRARIES`) inside a `try` that catches their absence.
`imports_outside` lists every import that breaks it. `PYTHONS` are the Pythons the work
computer may run.

requirements.txt pins each of `LIBRARIES` at its floor, and CI runs the tests on each of
`PYTHONS` at the floor and at the newest; tests/repo/test_requirements.py holds both to this
file.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

FOLDER = "eda_helper"
# The Pythons the work computer may run (CLAUDE.md), each tested by CI.
PYTHONS = ("3.12", "3.13")
# Every file the folder holds, each with the build ticket that writes it
# (`.scratch/eda-helper-v1-build/`). Build ticket 01 wrote every row: no later ticket adds one.
FILES: tuple[str, ...] = (
    # Written in full by ticket 01: the public names' entry, the shared records, refusing.
    "__init__.py", "records.py", "refusals.py",
    # The one place the Toolbox's version is written (CLAUDE.md), set by the user.
    "version.txt",
    "read.py",                                          # 02 reading Raw data
    "column_types.py",                                  # 03 types from strings
    "cache.py", "clean_dataset.py",                     # 04 column cache, Clean dataset
    "run_file.py",                                      # 05 the Run file
    "lineage.py", "artifacts.py",                       # 06 Lineage and Artifacts
    "checkpoints.py",                                   # 07 checkpoints
    "page.py",                                          # 08 the page module
    "workflows.py",                                     # 09 the Workflows
    "streamed_fits.py",                                 # 10 streamed fits
    "effect_sizes.py", "intervals.py",                  # 11 effect sizes and intervals
    "split.py",                                         # 12 the Split
    "associations.py", "collinearity.py",               # 13 associations, collinearity
    "graph.py",                                         # 14 Causal graph rules
    "graph_data.py",                                    # 15 graph check and search
    "period_search.py",                                 # 16 finding Periods
    "units.py",                                         # 17 Units across Nodes
    "suite_distributions.py",                           # 18 the distributions table
    "suite_control_charts.py",                          # 19 the control charts table
    "suite_transforms.py",                              # 20 the transforms table
    "wording.py",                                       # 21 wording
    "example.py",                                       # 22 the example Study's data
    "charts_distributions.py",                          # 23 graphs of distributions
    "charts_findings.py",                               # 24 graphs of findings
    "guide.py", "guide.html",                           # 25 the Statistics guide (generated)
    "suite_tests.py",                                   # 26 the test grid
    "suite_models.py",                                  # 27 always-run, 35 proposed models
    "segments.py",                                      # 28 Segments
    "period_tests.py",                                  # 29 testing Periods
    "effects_models.py",                                # 30 each Node's effect
    "run_plan.py",                                      # 31 the Run plan
    "study.py",                                         # 32 the Study
    # 33 Cleaning scripts: the template is a Toolbox file `new_study` copies (gap G2).
    "cleaning.py", "cleaning_template.py",
    "dashboard.py", "dashboard.html",                   # 34, 39 the Dashboard (generated)
    "leads.py",                                         # 36 Leads
    "run.py",                                           # 37 the runner
    "report.py",                                        # 38 the Report's shell
    "steps_prepare.py", "steps_explore.py",             # 40, 41 the Workflows' steps
    "steps_periods.py", "steps_effects.py",             # 42, 43
    "report_prepare.py", "report_explore.py",           # 44, 45 the Workflows' Reports
    "report_periods.py", "report_effects.py",           # 46, 47
    # 48 the Workflow notebooks, written from code by `new_run`; no .ipynb ships (gap G1).
    "notebooks.py",
)

# The libraries every Toolbox file may import besides the standard library and its own folder,
# each by the name it is imported as, with the name pip installs it by (ticket 01: the
# standard stack the work computer is assumed to have).
LIBRARIES = {"numpy": "numpy", "pandas": "pandas", "scipy": "scipy",
             "statsmodels": "statsmodels", "sklearn": "scikit-learn"}


# The libraries the work computer may not have (ticket 01): a Toolbox file may import one only
# inside a `try` that catches ImportError, so the Toolbox runs without it. Neither is installed
# on dev or in CI, nor in requirements.txt, so the tests run as a work computer without them.
OPTIONAL_LIBRARIES = {"pyarrow": "pyarrow", "matplotlib": "matplotlib"}
# The exceptions that catch a missing library: ImportError, or the ModuleNotFoundError under it.
CATCHES_A_MISSING_LIBRARY = frozenset({"ImportError", "ModuleNotFoundError"})


def may_import(file_name: str) -> frozenset[str]:
    """What a Toolbox file may import besides the standard library and its own folder, each by
    the name it is imported as. Every file may import the same, for now."""
    return frozenset(LIBRARIES) | frozenset(OPTIONAL_LIBRARIES)


def imports_outside(folder: Path) -> list[str]:
    """Each import in the Toolbox's `folder` that `may_import` refuses, as
    "<file> imports <name>", and each import of an optional library outside a `try` that
    catches ImportError, as "<file> imports <name> outside a try that catches ImportError"."""
    found = []
    for path in sorted(folder.glob("*.py")):
        allowed = sys.stdlib_module_names | may_import(path.name) | {"__future__"}
        tree = ast.parse(path.read_text(encoding="utf-8"))
        caught = _imports_caught(tree)
        for name, node in _imported(tree):
            library = name.split(".")[0]
            if library not in allowed:
                found.append(f"{path.name} imports {name}")
            elif library in OPTIONAL_LIBRARIES and node not in caught:
                found.append(f"{path.name} imports {name} outside a try that catches "
                             "ImportError")
    return sorted(found)


def _imported(tree: ast.Module) -> list[tuple[str, ast.Import | ast.ImportFrom]]:
    """Every module a file imports by name, with the statement that imports it; those of its
    own folder, imported relatively, aren't listed."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(alias.name, node) for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            found.append((node.module, node))
    return found


def _imports_caught(tree: ast.Module) -> set[ast.AST]:
    """Every import statement inside the body of a `try` with a handler that catches a missing
    library (`CATCHES_A_MISSING_LIBRARY`), by itself or in a tuple."""
    caught = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Try) and any(_is_a_handler_for_a_missing_library(handler)
                                             for handler in node.handlers):
            for statement in node.body:
                caught |= set(ast.walk(statement))
    return caught


def _is_a_handler_for_a_missing_library(handler: ast.ExceptHandler) -> bool:
    """Whether an `except` names ImportError or ModuleNotFoundError, by itself or in a tuple."""
    if isinstance(handler.type, ast.Tuple):
        caught = handler.type.elts
    else:
        caught = [handler.type]
    return any(isinstance(name, ast.Name) and name.id in CATCHES_A_MISSING_LIBRARY
               for name in caught)


def files_unregistered(folder: Path) -> list[str]:
    """Each file in the Toolbox's `folder` that `FILES` doesn't list, by name; none where the
    folder doesn't exist yet."""
    return sorted(set(_names_in(folder)) - set(FILES))


def files_missing(folder: Path) -> list[str]:
    """Each file `FILES` lists that the Toolbox's `folder` doesn't hold, by name."""
    return sorted(set(FILES) - set(_names_in(folder)))


def _names_in(folder: Path) -> list[str]:
    """The name of each file and folder in `folder`, Python's own `__pycache__` left out; none
    where the folder doesn't exist."""
    if not folder.is_dir():
        return []
    return [path.name for path in folder.iterdir() if path.name != "__pycache__"]
