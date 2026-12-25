"""The pins: what the work computer is assumed to have, what dev tests on, and what CI runs.

- `requirements.txt`, what a user installs, is the stated minimum (the floor) of each library
  `tools/toolbox_registry.py` lets the Toolbox import, with what those need in turn, and no
  optional library but one of those, as scikit-learn needs threadpoolctl;
- `requirements-dev.txt` pins each of those at the same version, beside the test tools;
- `requirements-newest.txt` pins the newest release of each of the same libraries, at or above
  its floor, with what those need in turn;
- `.github/workflows/dev.yml` runs `tools/run_tests.py standard` on each Python the work
  computer may run, at the floor and at the newest (AGENTS.md: "CI runs both"), each job
  restoring and saving its walks;
- `.github/workflows/nightly.yml` runs the full-size walks (`tools/run_tests.py nightly`) on the
  same four configurations, and the memory test on Python 3.12 at the floor.
"""

from __future__ import annotations

import ast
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
NIGHTLY = ROOT / ".github" / "workflows" / "nightly.yml"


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


def optional_and_needed_by_none() -> set[str]:
    """The optional libraries no library the Toolbox may import needs itself, so pip installs
    them only where a person asks for them."""
    needed = set()
    for name in pip_names(toolbox_registry.LIBRARIES):
        needed |= needs_on_the_work_computer(name)
    return pip_names(toolbox_registry.OPTIONAL_LIBRARIES) - needed


def test_the_floor_names_each_library_the_toolbox_may_import_and_no_optional_one() -> None:
    floor = set(pins_of(FLOOR))
    assert pip_names(toolbox_registry.LIBRARIES) <= floor
    assert optional_and_needed_by_none() == {"pyarrow", "matplotlib"}
    assert optional_and_needed_by_none().isdisjoint(floor)


def test_dev_tests_on_the_floor() -> None:
    # So a user installs exactly what dev and CI's floor jobs passed on.
    floor, dev = pins_of(FLOOR), pins_of(DEV)
    assert {name: dev.get(name) for name in floor} == floor


def test_the_newest_names_the_same_libraries_each_at_or_above_its_floor() -> None:
    floor, newest = pins_of(FLOOR), pins_of(NEWEST)
    assert pip_names(toolbox_registry.LIBRARIES) <= set(newest)
    assert optional_and_needed_by_none().isdisjoint(newest)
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


def workflow_text(path: Path = WORKFLOW) -> str:
    """The workflow file at `path` (dev.yml by default), as written."""
    assert path.is_file(), f"there is no {path.relative_to(ROOT).as_posix()}"
    return path.read_text(encoding="utf-8")


def workflow_matrix(key: str) -> list[str]:
    """The values dev.yml's matrix gives `key`, as written, such as ["3.12", "3.13"]."""
    workflow = workflow_text()
    found = re.search(rf"^\s+{key}: \[(.*)\]$", workflow, re.MULTILINE)
    assert found, f"dev.yml's matrix has no {key}"
    return [value.strip().strip('"') for value in found.group(1).split(",")]


def workflow_steps(workflow: str) -> list[str]:
    """What `workflow` runs, each run: line as written, so nothing can be added unseen."""
    return re.findall(r"^\s+(?:- )?run: (.*)$", workflow, re.MULTILINE)


def test_ci_runs_each_python_the_work_computer_may_run_at_the_floor_and_the_newest() -> None:
    assert workflow_matrix("python") == list(toolbox_registry.PYTHONS)
    assert workflow_matrix("libraries") == [FLOOR, NEWEST]
    assert 'python-version: "${{ matrix.python }}"' in workflow_text()


# The tests every push job runs: `tools/run_tests.py standard`, every test but the full-size
# walks, the memory test and the scaling tests, on all four configurations.
# The full-size walks run nightly, on the same four, and the memory test once a night alone;
# the scaling tests on no CI job.
PUSH_START = "python tools/run_tests.py standard --shard ${{ matrix.shard }}/"
NIGHTLY_START = "python tools/run_tests.py nightly"


def pytest_steps(workflow: str) -> list[str]:
    """The run: lines of `workflow` that run pytest itself."""
    return [step for step in workflow_steps(workflow) if "-m pytest" in step]


def run_by(workflow: str) -> list[str]:
    """The run: lines of `workflow` that run tests: pytest itself or tools/run_tests.py."""
    return [step for step in workflow_steps(workflow)
            if "-m pytest" in step or "tools/run_tests.py" in step]


def is_a_test_step(block: str) -> bool:
    """Whether a step's lines, as `step_blocks` gives them, run tests."""
    return "-m pytest" in block or "tools/run_tests.py" in block


def workflow_jobs(workflow: str) -> dict[str, str]:
    """Each job of `workflow` by its id, its lines as written."""
    jobs = workflow.split("\njobs:\n", 1)[1]
    parts = re.split(r"^  ([\w-]+):\n", jobs, flags=re.MULTILINE)[1:]
    return dict(zip(parts[::2], parts[1::2], strict=True))


def job_matrix(job: str, key: str) -> list[str]:
    """The values a job's matrix gives `key`, as written, or [] where it gives none."""
    found = re.search(rf"^\s+{key}: \[(.*)\]$", job, re.MULTILINE)
    return [value.strip().strip('"') for value in found.group(1).split(",")] if found else []


def test_ci_installs_dev_then_the_matrix_s_libraries_over_it_then_runs_the_tests() -> None:
    steps = workflow_steps(workflow_text())
    assert steps[:2] == [f"python -m pip install -r {DEV}",
                         "python -m pip install -r ${{ matrix.libraries }}"]
    (step,) = run_by(workflow_text())
    assert step.startswith(PUSH_START), step
    assert "--durations=0" in step


def test_a_push_runs_the_standard_level_and_no_scaling_test() -> None:
    """No push job runs a full-size walk, the memory test or a scaling test: `standard` leaves
    them out, and no configuration adds the scaling tests back."""
    assert not pytest_steps(workflow_text())
    (step,) = run_by(workflow_text())
    assert step.endswith(" --durations=0"), step
    assert "scaling" not in step and "matrix.python" not in step, step
    assert "--full" not in step and "-m " not in step, step


def test_no_ci_job_may_fail_unseen() -> None:
    workflow = workflow_text()
    assert "continue-on-error" not in workflow
    assert "fail-fast: false" in workflow
    assert "continue-on-error" not in workflow_text(NIGHTLY)


# --- the nightly memory test ----------------------------------------------------------------


def test_the_nightly_runs_on_a_schedule_and_on_request_never_on_a_push() -> None:
    nightly = workflow_text(NIGHTLY)
    assert re.search(r"^  schedule:\n\s+- cron: ", nightly, re.MULTILINE), nightly
    assert re.search(r"^  workflow_dispatch:", nightly, re.MULTILINE), nightly
    assert not re.search(r"^  (push|pull_request):", nightly, re.MULTILINE)


def test_each_nightly_job_running_tests_has_60_minutes() -> None:
    jobs = [job for job in workflow_jobs(workflow_text(NIGHTLY)).values() if run_by(job)]
    assert len(jobs) == 2, jobs
    for job in jobs:
        assert re.findall(r"^\s+timeout-minutes: (\d+)$", job, re.MULTILINE) == ["60"], job


def test_the_nightly_tests_dev_and_skips_a_scheduled_night_dev_has_not_changed_since() -> None:
    nightly = workflow_text(NIGHTLY)
    # The checkout reads dev, whatever branch the schedule starts from.
    assert re.search(r"^\s+ref: dev$", nightly, re.MULTILINE), nightly
    # On request it always runs; on the schedule, only when dev has moved since its last run.
    for job in workflow_jobs(nightly).values():
        if run_by(job):
            assert re.findall(r"^\s+ref: dev$", job, re.MULTILINE), job
            assert "github.event_name == 'workflow_dispatch'" in job, job
            assert re.search(r"^    if: ", job, re.MULTILINE), job


def test_the_nightly_runs_the_memory_test_whole_on_python_3_12_at_the_floor() -> None:
    (memory,) = [job for job in workflow_jobs(workflow_text(NIGHTLY)).values()
                 if pytest_steps(job)]
    assert re.findall(r"python-version: \"?([\d.]+)\"?", memory) == ["3.12"]
    installs = [step for step in workflow_steps(memory) if "pip install" in step]
    assert installs == [f"python -m pip install -r {DEV}"]
    (step,) = pytest_steps(memory)
    assert "--full" in step and "-m memory" in step and "--durations=0" in step, step
    assert "--shard" not in step


def test_the_nightly_runs_the_full_size_walks_on_all_four_configurations() -> None:
    """The tests `standard` leaves out but the memory test, on each Python the work computer
    may run at the floor and at the newest, as a push's jobs install them, each shard (where
    one job can't hold them) a job of its own."""
    (walks,) = [job for job in workflow_jobs(workflow_text(NIGHTLY)).values()
                if any(step.startswith(NIGHTLY_START) for step in run_by(job))]
    assert job_matrix(walks, "python") == list(toolbox_registry.PYTHONS)
    assert job_matrix(walks, "libraries") == [FLOOR, NEWEST]
    assert 'python-version: "${{ matrix.python }}"' in walks
    steps = workflow_steps(walks)
    assert [step for step in steps if "pip install" in step] == [
        f"python -m pip install -r {DEV}", "python -m pip install -r ${{ matrix.libraries }}"]
    (step,) = run_by(walks)
    assert "--durations=0" in step, step
    shards = job_matrix(walks, "shard")
    if shards:
        assert [int(shard) for shard in shards] == list(range(1, len(shards) + 1))
        assert f"--shard ${{{{ matrix.shard }}}}/{len(shards)}" in step, step
    else:
        assert "--shard" not in step, step
    assert "fail-fast: false" in walks


def test_the_nightly_builds_every_walk_with_no_cache() -> None:
    nightly = workflow_text(NIGHTLY)
    assert "actions/cache" not in nightly
    assert "EDA_HELPER_WALKED_RUNS" not in nightly


# --- what every CI job may do ---------------------------------------------------------------


def test_every_ci_job_only_reads_the_repo_and_runs_each_action_at_a_pinned_commit() -> None:
    for path in (WORKFLOW, NIGHTLY):
        name, workflow = path.name, workflow_text(path)
        assert re.search(r"^permissions:\n  contents: read$", workflow, re.MULTILINE), name
        assert ": write" not in workflow, name
        uses = re.findall(r"^\s+(?:- )?uses: (\S+)", workflow, re.MULTILINE)
        assert uses, name
        for action in uses:
            assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", action), (name, action)


# --- the walk cache -------------------------------------------------------------------------

def step_blocks(workflow: str) -> list[str]:
    """Each step of `workflow`'s one job, its lines as written, in order."""
    steps = workflow.split("\n    steps:\n", 1)[1]
    return list(re.split(r"^      - ", steps, flags=re.MULTILINE)[1:])


def setting_in(block: str, name: str) -> str:
    """The value a step's `name:` setting gives, as written on its line."""
    found = re.search(rf"^\s*{name}: (.*)$", block, re.MULTILINE)
    assert found, f"no {name} in {block}"
    return found.group(1).strip()


def cache_step_index(blocks: list[str], action: str) -> int:
    """The position among `blocks` of the one step using `actions/cache/<action>`."""
    at = [index for index, block in enumerate(blocks)
          if block.startswith(f"uses: actions/cache/{action}@")]
    assert len(at) == 1, f"{len(at)} actions/cache/{action} steps, not one"
    return at[0]


def cache_block(blocks: list[str], action: str) -> str:
    """The one step among `blocks` using `actions/cache/<action>`."""
    return blocks[cache_step_index(blocks, action)]


def test_each_push_job_restores_its_walks_before_the_tests_and_saves_them_after() -> None:
    workflow = workflow_text()
    blocks = step_blocks(workflow)
    tests = [index for index, block in enumerate(blocks) if is_a_test_step(block)]
    restore, save = cache_step_index(blocks, "restore"), cache_step_index(blocks, "save")
    assert restore < tests[0] < save
    # Both are the one release of actions/cache, at the commit its tag named.
    commits = {re.match(r"uses: actions/cache/\w+@(\S+)", blocks[index]).group(1)
               for index in (restore, save)}
    assert len(commits) == 1, commits
    # Both name the folder the walks are kept in, which the job's environment names for them.
    folder = re.search(r"^\s+EDA_HELPER_WALKED_RUNS: (\S.*)$", workflow, re.MULTILINE)
    assert folder
    # actions/cache refuses, with only a warning, a path with a `.` or `..` part, and then never
    # saves (dev run 49436948112).
    assert not {".", ".."} & set(folder.group(1).split("/")), folder.group(1)
    assert setting_in(blocks[restore], "path") == setting_in(blocks[save], "path")
    assert "EDA_HELPER_WALKED_RUNS" in setting_in(blocks[restore], "path")


def test_the_walk_cache_is_keyed_per_job_and_per_run_and_restores_by_its_prefix() -> None:
    blocks = step_blocks(workflow_text())
    restore = cache_block(blocks, "restore")
    # One restore key, on the key's own line.
    key, prefix = setting_in(restore, "key"), setting_in(restore, "restore-keys")
    for job in ("matrix.python", "matrix.libraries", "matrix.shard"):
        assert job in prefix, (job, prefix)
    assert "github.run_id" in key and "github.run_id" not in prefix
    assert key.startswith(prefix), (key, prefix)
    primary = f"${{{{ steps.{setting_in(restore, 'id')}.outputs.cache-primary-key }}}}"
    assert setting_in(cache_block(blocks, "save"), "key") in (key, primary)


def test_the_walks_are_saved_only_when_a_build_was_written_and_pruned_before() -> None:
    blocks = step_blocks(workflow_text())
    tests = next(index for index, block in enumerate(blocks) if is_a_test_step(block))
    save = cache_step_index(blocks, "save")
    assert setting_in(blocks[save], "if")
    between = [block for block in blocks[tests + 1:save] if "run:" in block]
    assert any("EDA_HELPER_WALKED_RUNS" in block for block in between), (
        "no step between the tests and the save prunes the walks no test read")


# --- the header comments --------------------------------------------------------------------


def test_dev_yml_s_header_says_the_memory_test_left_it_for_the_nightly() -> None:
    header = workflow_text().split("\nname:", 1)[0]
    assert "nightly.yml" in header
    assert "actions/cache" in header or "walk cache" in header.lower()
    assert "3.12 minimum-library job" not in header


def test_each_workflow_s_header_says_which_tests_run_where() -> None:
    dev = workflow_text().split("\nname:", 1)[0]
    nightly = workflow_text(NIGHTLY).split("\nname:", 1)[0]
    assert "tools/run_tests.py standard" in dev and "full-size walk" in dev
    assert "tools/run_tests.py nightly" in nightly and "full-size walk" in nightly
    # main ships nightly.yml, since a schedule runs only from the default branch.
    assert "main" in nightly and "export" in nightly


def test_the_memory_test_says_it_runs_nightly() -> None:
    source = (ROOT / "tests" / "toolbox" / "test_memory_budget.py").read_text(encoding="utf-8")
    docstring = ast.get_docstring(ast.parse(source)) or ""
    assert "nightly.yml" in docstring
    assert "3.12 minimum-library CI job" not in docstring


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
