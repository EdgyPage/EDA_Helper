"""The pins: what the work computer is assumed to have, what dev tests on, and what CI runs.

- `requirements.txt`, what a user installs, is the stated minimum (the floor) of each library
  `tools/toolbox_registry.py` lets the Toolbox import, with what those need in turn, and no
  optional library;
- `requirements-dev.txt` pins each of those at the same version, beside the test tools;
- `requirements-newest.txt` pins the newest release of each of the same libraries, at or above
  its floor, with what those need in turn;
- `.github/workflows/dev.yml` runs pytest on each Python the work computer may run, at the
  floor and at the newest (AGENTS.md: "CI runs both").
"""

from __future__ import annotations

import importlib.metadata
import re
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

import toolbox_registry

ROOT = Path(__file__).resolve().parents[2]
FLOOR = "requirements.txt"
NEWEST = "requirements-newest.txt"
DEV = "requirements-dev.txt"
WORKFLOW = ROOT / ".github" / "workflows" / "dev.yml"


def pins_of(file_name: str) -> dict[str, str]:
    """A requirements file's pins, each package by its canonical name with its version, such
    as {"scikit-learn": "1.5.2"}. A line that isn't an exact pin fails here."""
    pins = {}
    for line in (ROOT / file_name).read_text(encoding="utf-8").splitlines():
        requirement = line.split("#", 1)[0].strip()
        if requirement:
            pinned = re.fullmatch(r"([A-Za-z0-9_.-]+)==([\w.]+)", requirement)
            assert pinned, f"{file_name} gives {requirement!r}, not a pin name==version"
            pins[canonicalize_name(pinned.group(1))] = pinned.group(2)
    return pins


def pip_names(libraries: dict[str, str]) -> set[str]:
    """The canonical names pip installs `libraries` by, from a registry list such as
    toolbox_registry.LIBRARIES, which gives each library's import name and its pip name."""
    return {canonicalize_name(name) for name in libraries.values()}


def test_the_floor_names_each_library_the_toolbox_may_import_and_no_optional_one() -> None:
    floor = set(pins_of(FLOOR))
    assert pip_names(toolbox_registry.LIBRARIES) <= floor
    assert pip_names(toolbox_registry.OPTIONAL_LIBRARIES).isdisjoint(floor)


def test_dev_tests_on_the_floor() -> None:
    # So a user installs exactly what dev and CI's floor jobs passed on.
    floor, dev = pins_of(FLOOR), pins_of(DEV)
    assert {name: dev.get(name) for name in floor} == floor


def test_the_newest_names_the_same_libraries_each_at_or_above_its_floor() -> None:
    floor, newest = pins_of(FLOOR), pins_of(NEWEST)
    assert pip_names(toolbox_registry.LIBRARIES) <= set(newest)
    assert pip_names(toolbox_registry.OPTIONAL_LIBRARIES).isdisjoint(newest)
    libraries = pip_names(toolbox_registry.LIBRARIES)
    below = {name: (newest[name], floor[name]) for name in libraries
             if Version(newest[name]) < Version(floor[name])}
    assert below == {}


def environment_of_the_work_computer(python: str) -> dict[str, str]:
    """The values a requirement's marker is read against on the work computer: Linux, on
    `python`, such as "3.12", with no extra asked for."""
    return {"python_version": python, "python_full_version": f"{python}.0",
            "sys_platform": "linux", "platform_system": "Linux", "os_name": "posix",
            "platform_machine": "x86_64", "implementation_name": "cpython",
            "platform_python_implementation": "CPython", "extra": ""}


def needs_on_the_work_computer(package: str) -> set[str]:
    """The packages an installed `package` needs in turn on the work computer, on any Python
    it may run, by canonical name; its extras left out."""
    needs = set()
    requires = importlib.metadata.distribution(package).requires
    if requires is None:
        requires = []
    for line in requires:
        requirement = Requirement(line)
        if requirement.marker is None or any(
                requirement.marker.evaluate(environment_of_the_work_computer(python))
                for python in toolbox_registry.PYTHONS):
            needs.add(canonicalize_name(requirement.name))
    return needs


def is_installed(pins: dict[str, str]) -> bool:
    """Whether this Python has every package of `pins` installed at its pinned version."""
    for name, version in pins.items():
        try:
            if importlib.metadata.version(name) != version:
                return False
        except importlib.metadata.PackageNotFoundError:
            return False
    return True


def test_the_installed_pins_list_what_each_needs_in_turn_and_nothing_else() -> None:
    # So pip installs nothing the file doesn't pin, and the file pins nothing nobody needs.
    # The floor is read where it is installed (dev, and CI's floor jobs), the newest where it
    # is (CI's newest jobs).
    installed = [file_name for file_name in (FLOOR, NEWEST) if is_installed(pins_of(file_name))]
    assert installed, f"this Python has neither {FLOOR}'s nor {NEWEST}'s pins installed"
    libraries = pip_names(toolbox_registry.LIBRARIES)
    for file_name in installed:
        listed = set(pins_of(file_name))
        needed = set()
        for name in listed:
            needed |= needs_on_the_work_computer(name)
        assert (file_name, needed - listed) == (file_name, set())
        assert (file_name, listed - needed - libraries) == (file_name, set())


def workflow_text() -> str:
    """dev.yml, as written."""
    return WORKFLOW.read_text(encoding="utf-8")


def workflow_matrix(key: str) -> list[str]:
    """The values dev.yml's matrix gives `key`, as written, such as ["3.12", "3.13"]."""
    workflow = workflow_text()
    found = re.search(rf"^\s+{key}: \[(.*)\]$", workflow, re.MULTILINE)
    assert found, f"dev.yml's matrix has no {key}"
    return [value.strip().strip('"') for value in found.group(1).split(",")]


def workflow_steps() -> list[str]:
    """What dev.yml runs, each run: line as written, so nothing can be added to one unseen."""
    workflow = workflow_text()
    return re.findall(r"^\s+(?:- )?run: (.*)$", workflow, re.MULTILINE)


def test_ci_runs_each_python_the_work_computer_may_run_at_the_floor_and_the_newest() -> None:
    assert workflow_matrix("python") == list(toolbox_registry.PYTHONS)
    assert workflow_matrix("libraries") == [FLOOR, NEWEST]
    assert 'python-version: "${{ matrix.python }}"' in workflow_text()


# The tests every job runs: all but the memory test on Python 3.13 at the floor, all but the
# scaling tests on Python 3.12 at the floor, and on the other two jobs all but both (dev.yml
# says why).
PYTEST_STEP = ("python -m pytest --full --shard ${{ matrix.shard }}/4 --durations=20 "
               "${{ (matrix.python == '3.13' && "
               "matrix.libraries == 'requirements.txt') && '-m \"not memory\" -rP' || "
               "(matrix.python == '3.12' && matrix.libraries == 'requirements.txt') && "
               "'-m \"not scaling\"' || '-m \"not scaling and not memory\"' }}")


def test_ci_installs_dev_then_the_matrix_s_libraries_over_it_then_runs_the_tests() -> None:
    assert workflow_steps() == [f"python -m pip install -r {DEV}",
                                "python -m pip install -r ${{ matrix.libraries }}",
                                PYTEST_STEP]


def test_no_ci_job_may_fail_unseen() -> None:
    workflow = workflow_text()
    assert "continue-on-error" not in workflow
    assert "fail-fast: false" in workflow


def test_each_library_the_toolbox_may_import_imports_on_this_python() -> None:
    # No Toolbox code imports them yet, so this is what shows a floor or newest set that
    # installs but doesn't import together. statsmodels.api reads pandas, scipy and patsy.
    import numpy
    import pandas
    import scipy.stats
    import sklearn.linear_model
    import statsmodels.api

    imported = [numpy, pandas, scipy, sklearn, statsmodels]
    assert sorted(module.__name__ for module in imported) == sorted(toolbox_registry.LIBRARIES)
