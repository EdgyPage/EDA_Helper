"""The Study, the folder for one business problem, and the public names that make and open one.

`new_study(folder)` makes a Study and `open_study(folder)` opens one; a Study's `new_run`
starts a run of a Workflow and its `open_run` opens a run again. The folder's fixed names, and
`next_version_name`, the one function that names the next version of anything a Study keeps,
are in `paths.py`; a run's step fingerprints and the overview page are written by `run.py`,
which a run calls too.

**The folder** is flat, and everything in it but the two pages carries its version in its
name and is never changed once written: a change writes the next version.

    <study>/
      raw/                         Raw data, never written to by the Toolbox
      cleaning/                    Cleaning scripts, `<raw source>-<n>.py`, and the template
      clean-<dataset>-<n>/         a Clean dataset
      causal-graph-<n>.json        a Causal graph
      <kind>-<name>-<n>/           a Derived set, beside its Clean dataset
      run-<workflow>-<name>-<n>/   a run: run.json, overview.html, packet/, and its own
                                   Dashboard, dashboard-run-<workflow>-<name>-<n>.html
      dashboard.html               the Dashboard, copied from the Toolbox
      overview.html                every run, its Objective, and which run fed which
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from .checkpoints import progress_text
from .notebooks import notebook_text
from .paths import (CLEANING_FOLDER, CLEANING_TEMPLATE, DASHBOARD, RAW_FOLDER, RUN_FILE,
                    RUN_PREFIX, TOOLBOX_FOLDER, next_version_name)
from .refusals import refuse
from .run import (Run, step_fingerprints_of, step_sections_of, take_away_name, write_overview,
                  write_take_away)
from .run_file import RunFolder, read_run_file, runs_of, starting_run_file, write_run_file
from .wording import joined_as_list
from .workflows import WORKFLOWS

# A run's name, as `new_run` takes it: lowercase words of letters and digits, joined by
# hyphens; and the ending a name can't have, a hyphen and a number, which is the version's.
RUN_NAME_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
VERSION_ENDING_PATTERN = re.compile(r"-[0-9]+$")


class Study:
    """One Study: the folder for one business problem, holding its Raw data, Cleaning scripts,
    Clean datasets, Causal graphs, and every run of a Workflow with its Report. Get one from
    `new_study` or `open_study`."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def new_run(self, workflow: str, name: str) -> Run:
        """Start a new run of a Workflow and return it.

        `workflow` is one of the seven Workflows:

        - "prepare" reads your Raw data and makes a Clean dataset from it; always run first;
        - "describe" shows each column's shape and how the columns relate to each other,
          with no Target needed;
        - "explore" finds what relates to each Target in a Clean dataset;
        - "effects" estimates, from a Causal graph you draw in the Dashboard, how much each
          Node (one business quantity, such as staff on shift) changes the Target measured
          at the graph's last Node;
        - "periods" finds Periods: spans of time whose Predictors are distributed
          differently from the spans beside them;
        - "experiment" measures each Factor's effect in a planned experiment, a Factor
          being a column the experiment set at random;
        - "forecast" forecasts each measure week by week for the weeks ahead.

        `name` is a short name of your own, such as "first-look": lowercase letters, digits
        and hyphens, not ending in a hyphen and a number, which the Study keeps for the
        version ("2025-review" is a name, "review-2025" isn't). The run gets its own folder
        in the Study, such as `run-explore-first-look-1`, with a starting Run file,
        `run.json`, where you write the run's Objective (its question, its Targets and the
        Predictors offered for each) and which data it reads; and its Workflow notebook,
        such as `run-explore-first-look-1.ipynb`, the Jupyter notebook you run it from,
        whose steps say what to write in the Run file and which cell to run next. Beside
        them is the run's own Dashboard, such as `dashboard-run-explore-first-look-1.html`,
        holding its Run file, to carry to a computer whose browser runs scripts; the run
        writes it again each time the Toolbox changes its Run file.

        Each call starts a new run: a second `new_run("explore", "first-look")` makes
        `run-explore-first-look-2` and leaves the first as it was. To come back to a run you
        started before, call `open_run`.

        >>> run = study.new_run("explore", "first-look")
        """
        if workflow not in WORKFLOWS:
            names = joined_as_list([f'"{name}"' for name in WORKFLOWS], "or")
            refuse(f'"{workflow}" isn\'t a Workflow; use {names}.')
        if (RUN_NAME_PATTERN.fullmatch(name) is None
                or VERSION_ENDING_PATTERN.search(name) is not None):
            refuse(f'"{name}" can\'t name a run: use lowercase letters, digits and hyphens, '
                   'such as "first-look" or "2025-review", and don\'t end it with a hyphen '
                   "and a number, which the Study keeps for the version.")
        folder_name = next_version_name(self._folder, f"{RUN_PREFIX}-{workflow}-{name}")
        run_folder = self._folder / folder_name
        run_folder.mkdir()
        write_run_file(starting_run_file(workflow), run_folder / RUN_FILE)
        notebook_path = run_folder / f"{folder_name}.ipynb"
        study_name = self._folder.resolve().name
        notebook_path.write_text(notebook_text(workflow, folder_name, study_name),
                                 encoding="utf-8", newline="\n")
        write_take_away(run_folder)
        write_overview(self._folder)
        print(f"Started the run {folder_name}. Write its Objective, and the data it reads, in "
              f"its Run file, {run_folder / RUN_FILE}: in the Dashboard (open "
              f"{self._folder / DASHBOARD} in a browser, or carry the run's own Dashboard, "
              f"{run_folder / take_away_name(folder_name)}, to a computer whose browser runs "
              "scripts) or in a text editor. Then run it "
              f"from its Workflow notebook, {notebook_path}: open it in Jupyter and follow "
              "its steps.")
        return _run_in(run_folder)

    def open_run(self, name: str) -> Run:
        """Open a run of this Study again, by the name it was started with, and print how far
        it got: each step done, and where `run.go()` carries on: a changed Run file can have it
        make the Run plan again, then go on from a later step.

        `name` is the name you gave `new_run`, such as "first-look". If you started more than
        one run of that name, it opens the latest, `run-explore-first-look-2` say, and tells
        you; to open another, give its folder's name, such as "run-explore-first-look-1".

        >>> run = study.open_run("first-look")
        """
        runs = runs_of(self._folder)
        if name in [run.folder_name for run in runs]:
            folder_name = name
            opened = f"Opened the run {folder_name}."
        else:
            folder_name, opened = _run_to_open(self._folder, runs, name)
        run_folder = self._folder / folder_name
        run_file = read_run_file(run_folder / RUN_FILE)
        fingerprints = step_fingerprints_of(self._folder, run_file)
        print(opened)
        print(progress_text(run_folder, list(fingerprints), fingerprints,
                            step_sections_of(run_file)))
        write_overview(self._folder)
        return _run_in(run_folder)


def new_study(folder: str | Path) -> Study:
    """Make a new Study in `folder`, an empty or new folder, and return it.

    The Study gets a `raw/` folder for your Raw data (CSV files, or zips of them, as your
    database wrote them); a `cleaning/` folder with a template for a Cleaning script, a short
    Python file you write only if your Raw data needs fixes the Toolbox can't propose; and
    `dashboard.html`, the Dashboard, a page you open in a browser to edit a Run file. Put
    your Raw data in `raw/`, then start a prepare run with the Study's `new_run`.
    """
    folder = Path(folder)
    if folder.is_file():
        refuse(f"{folder} is a file, so a Study can't be made there. Give new_study a new "
               "folder, or an empty one, such as late-orders.")
    if _is_a_study(folder):
        refuse(f"{folder} is a Study already. Open it with eh.open_study, or give new_study "
               "a new folder.")
    if folder.is_dir() and any(folder.iterdir()):
        refuse(f"{folder} isn't empty, so a Study can't be made there without mixing in what "
               "it holds. Give new_study a new folder, or an empty one.")
    (folder / RAW_FOLDER).mkdir(parents=True)
    (folder / CLEANING_FOLDER).mkdir()
    shutil.copyfile(TOOLBOX_FOLDER / CLEANING_TEMPLATE,
                    folder / CLEANING_FOLDER / CLEANING_TEMPLATE)
    shutil.copyfile(TOOLBOX_FOLDER / DASHBOARD, folder / DASHBOARD)
    write_overview(folder)
    return Study(folder)


def open_study(folder: str | Path) -> Study:
    """Open the Study already in `folder`, made earlier by `new_study`, and return it.

    It also writes the Study's overview page again, and copies the Toolbox's Dashboard over
    the Study's when the two differ, so a Study made with an older Toolbox gets the Dashboard
    that matches the Toolbox you run. Your edits are kept in each run's Run file, never in
    the Dashboard, so none is lost."""
    folder = Path(folder).resolve()
    if not _is_a_study(folder):
        refuse(f"{folder} isn't a Study: a Study's folder holds a raw/ folder and a cleaning/ "
               "folder, which new_study makes. Check the folder's name, or make a Study "
               "there with eh.new_study.")
    toolbox_dashboard = TOOLBOX_FOLDER / DASHBOARD
    study_dashboard = folder / DASHBOARD
    if (not study_dashboard.is_file()
            or study_dashboard.read_bytes() != toolbox_dashboard.read_bytes()):
        shutil.copyfile(toolbox_dashboard, study_dashboard)
    write_overview(folder)
    return Study(folder)


def _run_to_open(study_folder: Path, runs: list[RunFolder], name: str) -> tuple[str, str]:
    """The folder's name of the latest run named `name`, and the line that says which was
    opened; refused when no run has the name, or runs of two Workflows share it."""
    if not runs:
        refuse(f'The Study {study_folder.name} has no runs yet, so none is named "{name}". '
               "Start one with the Study's new_run.")
    named = [run for run in runs if run.name == name]
    if not named:
        every_run = ", ".join(run.folder_name for run in runs)
        refuse(f'No run of the Study {study_folder.name} is named "{name}". Its runs are: '
               f"{every_run}. Give open_run the name you gave new_run, or one of those "
               "folders' names.")
    if len({run.workflow for run in named}) > 1:
        runs_named = ", ".join(run.folder_name for run in named)
        refuse(f'Runs of more than one Workflow are named "{name}": {runs_named}. Give '
               "open_run the folder's name of the one to open.")
    latest = max(named, key=lambda run: run.version)
    if len(named) == 1:
        return latest.folder_name, f"Opened the run {latest.folder_name}."
    return latest.folder_name, (
        f"Opened the run {latest.folder_name}, the latest of {len(named)} runs named {name}. "
        f"To open another, give its folder's name, such as {named[0].folder_name}.")


def _run_in(run_folder: Path) -> Run:
    """The Run kept in `run_folder`. The Run's methods find its Run file, Report and Data
    packet in that folder; the Run has no constructor that takes it, so the Study sets the
    folder it reads."""
    run = Run()
    run._folder = run_folder
    return run


def _is_a_study(folder: Path) -> bool:
    """Whether `folder` holds a Study, as `new_study` makes one."""
    return (folder / RAW_FOLDER).is_dir() and (folder / CLEANING_FOLDER).is_dir()
