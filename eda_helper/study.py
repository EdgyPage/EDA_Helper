"""The Study, the folder for one business problem, and the public names that make and open one.

`new_study(folder)` makes a Study and `open_study(folder)` opens one; a Study's `new_run`
starts a run of a Workflow and its `open_run` opens a run again. `next_version_name` is the
one function that names the next version of anything a Study keeps.

**The folder** is flat, and everything in it but the two pages carries its version in its
name and is never changed once written: a change writes the next version (v1-23 Q46, Q47).

    <study>/
      raw/                         Raw data, never written to by the Toolbox
      cleaning/                    Cleaning scripts, `<raw source>-<n>.py`, and the template
      clean-<dataset>-<n>/         a Clean dataset
      causal-graph-<n>.json        a Causal graph
      <kind>-<name>-<n>/           a Derived set, beside its Clean dataset
      run-<workflow>-<name>-<n>/   a run: run.json, report.html, packet/
      dashboard.html               the Dashboard, copied from the Toolbox
      overview.html                every run, its Objective, and which run fed which
"""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from . import page
from .checkpoints import fingerprint_of, progress_text
from .lineage import script_hash_of
from .notebooks import notebook_text
from .refusals import Refused, refuse
from .run import Run
from .run_file import (HISTORY_FOLDER, INPUT_KEYS, read_run_file, starting_run_file,
                       write_run_file)
from .workflows import WORKFLOWS

TOOLBOX_FOLDER = Path(__file__).parent
RAW_FOLDER = "raw"
CLEANING_FOLDER = "cleaning"
CLEANING_TEMPLATE = "cleaning_template.py"
DASHBOARD = "dashboard.html"
OVERVIEW = "overview.html"
RUN_FILE = "run.json"
RUN_PREFIX = "run"
# A run's name, as `new_run` takes it: lowercase words of letters and digits, joined by
# hyphens; and the ending a name can't have, a hyphen and a number, which is the version's.
RUN_NAME_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
VERSION_ENDING_PATTERN = re.compile(r"-[0-9]+$")
# A run's folder: its Workflow, its name and its version.
RUN_FOLDER_PATTERN = re.compile(f"{RUN_PREFIX}-({'|'.join(WORKFLOWS)})-(.+)-([1-9][0-9]*)")
VERSION_FILE = "version.txt"
# The inputs of a Run file that a run may have made: the rest are the person's.
MADE_BY_RUNS = ("clean_datasets", "derived_sets", "causal_graphs")
# The overview's own CSS, after the page module's, and what it says above its table.
OVERVIEW_CSS = "td{vertical-align:top}"
OVERVIEW_INTRODUCTION = (
    "Every run of this Study: the question its Objective asks, its Targets, what it reads, "
    "and the runs that read what it made. What a run reads is named by its version: Raw data "
    "in raw/, Cleaning scripts, Clean datasets, Derived sets (columns a run made for later "
    "runs, such as a Period column) and Causal graphs. A Clean dataset or Derived set keeps "
    "a copy of the Run file that made it, so it is traced to its run; anything else is "
    "traced to no run. "
    "The Toolbox writes this page again each time the Study is opened, a run is started or "
    "opened, or a run writes something for later runs, so edit nothing here.")


@dataclass(frozen=True)
class RunFolder:
    """A run's folder in a Study, `run-<workflow>-<name>-<version>`, and what its name says."""

    folder_name: str
    workflow: str
    name: str
    version: int


class Study:
    """One Study: the folder for one business problem, holding its Raw data, Cleaning scripts,
    Clean datasets, Causal graphs, and every run of a Workflow with its Report. Get one from
    `new_study` or `open_study`."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def new_run(self, workflow: str, name: str) -> Run:
        """Start a new run of a Workflow and return it.

        `workflow` is one of the four Workflows:

        - "prepare" reads your Raw data and makes a Clean dataset from it; always run first;
        - "explore" finds what relates to each Target in a Clean dataset;
        - "effects" estimates, from a Causal graph you draw in the Dashboard, how much each
          Node (one business quantity, such as staff on shift) changes the Target measured
          at the graph's last Node;
        - "periods" finds Periods: spans of time whose Predictors are distributed
          differently from the spans beside them.

        `name` is a short name of your own, such as "first-look": lowercase letters, digits
        and hyphens, not ending in a hyphen and a number, which the Study keeps for the
        version ("2025-review" is a name, "review-2025" isn't). The run gets its own folder
        in the Study, such as `run-explore-first-look-1`, with a starting Run file,
        `run.json`, where you write the run's Objective (its question, its Targets and the
        Predictors offered for each) and which data it reads; and its Workflow notebook,
        such as `run-explore-first-look-1.ipynb`, the Jupyter notebook you run it from,
        whose steps say what to write in the Run file and which cell to run next.

        Each call starts a new run: a second `new_run("explore", "first-look")` makes
        `run-explore-first-look-2` and leaves the first as it was. To come back to a run you
        started before, call `open_run`.

        >>> run = study.new_run("explore", "first-look")
        """
        if workflow not in WORKFLOWS:
            refuse(f'"{workflow}" isn\'t a Workflow; use "prepare", "explore", "effects" or '
                   '"periods".')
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
        write_overview(self._folder)
        print(f"Started the run {folder_name}. Write its Objective, and the data it reads, in "
              f"its Run file, {run_folder / RUN_FILE}: in the Dashboard (open "
              f"{self._folder / DASHBOARD} in a browser) or in a text editor. Then run it "
              f"from its Workflow notebook, {notebook_path}: open it in Jupyter and follow "
              "its steps.")
        return _run_in(run_folder)

    def open_run(self, name: str) -> Run:
        """Open a run of this Study again, by the name it was started with, and print how far
        it got: each step done, and the step `run.go()` carries on at.

        `name` is the name you gave `new_run`, such as "first-look". If you started more than
        one run of that name, it opens the latest, `run-explore-first-look-2` say, and tells
        you; to open another, give its folder's name, such as "run-explore-first-look-1".

        >>> run = study.open_run("first-look")
        """
        runs = _runs_of(self._folder)
        if name in [run.folder_name for run in runs]:
            folder_name = name
            opened = f"Opened the run {folder_name}."
        else:
            folder_name, opened = _run_to_open(self._folder, runs, name)
        run_folder = self._folder / folder_name
        fingerprints = step_fingerprints_of(self._folder, read_run_file(run_folder / RUN_FILE))
        print(opened)
        print(progress_text(run_folder, list(fingerprints), fingerprints))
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


def step_fingerprints_of(study_folder: Path, run_file: dict[str, object]) -> dict[str, str]:
    """Each step's fingerprint, by step, in its Workflow's order, for the run whose Run file
    is `run_file` in the Study `study_folder`: the one function for a run's fingerprints, which
    `open_run` and the runner both call.

    Each step's fingerprint (`checkpoints.fingerprint_of`) is made from the Run file sections
    it reads; the Study items it reads, by their versions, when it reads `inputs`; each
    Cleaning script, by its name and the hash of its text, when it reads `cleaning_scripts`,
    since a person edits a script in place; the Toolbox's version; and the step before it."""
    workflow = WORKFLOWS[run_file["workflow"]]
    toolbox_version = (TOOLBOX_FOLDER / VERSION_FILE).read_text(encoding="utf-8").strip()
    fingerprints = {}
    earlier_fingerprint = ""
    for step in workflow.steps:
        data_versions = []
        if "inputs" in step.reads:
            for key in INPUT_KEYS:
                data_versions += run_file["inputs"][key]
        if "cleaning_scripts" in step.reads:
            data_versions += [_cleaning_script_version(study_folder, script)
                              for script in run_file["cleaning_scripts"]]
        sections = {section: run_file[section] for section in step.reads}
        fingerprint = fingerprint_of(step.function.__name__, data_versions, sections,
                                     toolbox_version, earlier_fingerprint=earlier_fingerprint)
        fingerprints[step.function.__name__] = fingerprint
        earlier_fingerprint = fingerprint
    return fingerprints


def _cleaning_script_version(study_folder: Path, script: str) -> str:
    """A Cleaning script's version, for a fingerprint: its name and the hash of its text, or
    its name alone while the Study has no script of that name (the step refuses it then)."""
    path = study_folder / CLEANING_FOLDER / script
    if not path.is_file():
        return script
    return f"{script}:{script_hash_of(path)}"


def _runs_of(study_folder: Path) -> list[RunFolder]:
    """Each run's folder in the Study, in order of Workflow, name and version."""
    runs = []
    for path in study_folder.iterdir():
        found = RUN_FOLDER_PATTERN.fullmatch(path.name)
        if path.is_dir() and found is not None:
            runs.append(RunFolder(path.name, found.group(1), found.group(2),
                                  int(found.group(3))))
    return sorted(runs, key=lambda run: (run.workflow, run.name, run.version))


def _run_to_open(study_folder: Path, runs: list[RunFolder], name: str) -> tuple[str, str]:
    """The folder's name of the latest run named `name`, and the line that says which was
    opened; refused when no run has the name, or runs of two Workflows share it."""
    if not runs:
        refuse(f'The Study {study_folder.name} has no runs yet, so none is named "{name}". '
               "Start one with the Study's new_run.")
    named = [run for run in runs if run.name == name]
    if not named:
        refuse(f'No run of the Study {study_folder.name} is named "{name}". Its runs are: '
               + ", ".join(run.folder_name for run in runs) + ". Give open_run the name "
               "you gave new_run, or one of those folders' names.")
    if len({run.workflow for run in named}) > 1:
        refuse(f'Runs of more than one Workflow are named "{name}": '
               + ", ".join(run.folder_name for run in named) + ". Give open_run the "
               "folder's name of the one to open.")
    latest = max(named, key=lambda run: run.version)
    if len(named) == 1:
        return latest.folder_name, f"Opened the run {latest.folder_name}."
    return latest.folder_name, (
        f"Opened the run {latest.folder_name}, the latest of {len(named)} runs named {name}. "
        f"To open another, give its folder's name, such as {named[0].folder_name}.")


def _run_in(run_folder: Path) -> Run:
    """The Run kept in `run_folder`. Ticket 37 writes the Run's methods, which find its Run
    file, Report and Data packet in that folder; until the Run has a constructor of its own
    (ticket 32's Comments), the Study sets the folder it reads."""
    run = Run()
    run._folder = run_folder
    return run


def _is_a_study(folder: Path) -> bool:
    """Whether `folder` holds a Study, as `new_study` makes one."""
    return (folder / RAW_FOLDER).is_dir() and (folder / CLEANING_FOLDER).is_dir()


def next_version_name(study_folder: Path, stem: str) -> str:
    """The name of the next version of `stem` in the Study, such as "clean-orders-3" after
    "clean-orders-2", or "clean-orders-1" for the first. Nothing a Study keeps is changed once
    written: a change writes the next version.

    A version is a folder or a file in the Study named `<stem>-<n>`, or `<stem>-<n>.json`
    for a file such as a Causal graph; the next is one past the highest, so a version
    removed by hand is never named again."""
    version = re.compile(re.escape(stem) + r"-([1-9][0-9]*)(\.json)?")
    highest = 0
    for path in study_folder.iterdir():
        found = version.fullmatch(path.name)
        if found is not None:
            highest = max(highest, int(found.group(1)))
    return f"{stem}-{highest + 1}"


def write_overview(study_folder: Path) -> None:
    """Write the Study's overview page, `overview.html`, again: a table of every run, with
    its Objective's question and Targets, what it reads (each Study item by its version, with
    the run that made it), and the runs that read what it made. `new_study`, `open_study`,
    `new_run` and `open_run` write it, and so does the runner once a run writes a Study item.

    A Study item's maker is known by the copy of the Run file it keeps, `run.json`, as a
    Clean dataset or Derived set does: the run whose Run file, now or in its `history/`, is
    that text."""
    runs = _runs_of(study_folder)
    run_files = {}
    unreadable = {}
    for run in runs:
        try:
            run_path = study_folder / run.folder_name / RUN_FILE
            run_files[run.folder_name] = read_run_file(run_path)
        except Refused as refusal:
            unreadable[run.folder_name] = str(refusal)
    makers = _runs_that_made(study_folder, [run.folder_name for run in runs])
    rows = []
    for run in runs:
        if run.folder_name in unreadable:
            cells = [run.folder_name, run.workflow,
                     f"Its Run file can't be read: {unreadable[run.folder_name]}", "", "", ""]
            rows.append(_table_row([page.escaped_text(cell) for cell in cells]))
        else:
            rows.append(_overview_row(run.folder_name, run_files, makers))
    text = page.page(f"Study overview: {study_folder.name}",
                     _overview_body(study_folder.name, rows), [OVERVIEW_CSS], [])
    (study_folder / OVERVIEW).write_text(text, encoding="utf-8", newline="\n")


def _overview_body(study_name: str, rows: list[str]) -> str:
    """The overview page's body: its heading, what it shows, and the table of runs, each
    row's HTML in `rows`, or how to start a run when there is none."""
    heading = f"<header><h1>Study overview: {page.escaped_text(study_name)}</h1></header>"
    if not rows:
        return (f"{heading}\n<main><p>No run yet. Start one with the Study's new_run, such "
                'as study.new_run("prepare", "orders").</p></main>')
    return (f"{heading}\n<main><p>{OVERVIEW_INTRODUCTION}</p>\n<table>\n<tr><th>Run</th>"
            "<th>Workflow</th><th>Objective</th><th>Targets</th><th>Reads</th>"
            "<th>Read by</th></tr>\n" + "\n".join(rows) + "\n</table></main>")


def _overview_row(folder_name: str, run_files: dict[str, dict[str, object]],
                  makers: dict[str, list[str]]) -> str:
    """The overview's row for the run in `folder_name`, from every readable Run file in
    `run_files` and the runs that made each Study item, `makers`."""
    run_file = run_files[folder_name]
    question = run_file["objective"]["question"]
    if not question:
        question = "No question written yet"
    targets = [target["target"] for target in run_file["objective"]["targets"]]
    no_targets = "none yet"
    if run_file["workflow"] == "prepare":
        no_targets = "not used by prepare"
    reads = _reads_of(run_file, makers)
    made = {item for item, item_makers in makers.items() if folder_name in item_makers}
    fed = [other for other, other_file in run_files.items()
           if other != folder_name and made & set(_items_read(other_file))]
    reads_html = "nothing yet"
    if reads:
        reads_html = "<br>".join(page.escaped_text(line) for line in reads)
    cells = [page.escaped_text(folder_name), page.escaped_text(run_file["workflow"]),
             page.escaped_text(question), page.escaped_text(_listed(targets, no_targets)),
             reads_html, page.escaped_text(_listed(fed, "no run yet"))]
    return _table_row(cells)


def _table_row(cells_html: list[str]) -> str:
    """A row of the overview's table, from each cell's HTML."""
    return "<tr>" + "".join(f"<td>{cell}</td>" for cell in cells_html) + "</tr>"


def _listed(names: list[str], when_none: str) -> str:
    """`names` joined by commas, or `when_none` when there are none."""
    if not names:
        return when_none
    return ", ".join(names)


def _items_read(run_file: dict[str, object]) -> list[str]:
    """The Study items a Run file reads that a run may have made, by their versions: its
    Clean datasets, Derived sets and Causal graphs."""
    items = []
    for key in MADE_BY_RUNS:
        items += run_file["inputs"][key]
    return items


def _reads_of(run_file: dict[str, object], makers: dict[str, list[str]]) -> list[str]:
    """What a run reads, a line each, for the overview: its Raw data sources, its split
    folders and Cleaning scripts, then each Study item with the run that made it."""
    inputs = run_file["inputs"]
    lines = [f"{RAW_FOLDER}/{source}" for source in inputs["raw_data_sources"]]
    lines += inputs["batch_folders"]
    lines += [f"{CLEANING_FOLDER}/{script}" for script in run_file["cleaning_scripts"]]
    for item in _items_read(run_file):
        item_makers = makers.get(item, [])
        if item_makers:
            lines.append(f"{item}, made by {', '.join(item_makers)}")
        else:
            lines.append(f"{item}, traced to no run")
    return lines


def _runs_that_made(study_folder: Path, run_folder_names: list[str]) -> dict[str, list[str]]:
    """The runs that made each Study item that keeps a copy of the Run file that made it, by
    the item's name: each run whose Run file, now or kept in its `history/` folder, is the
    same text as the item's copy."""
    runs_by_text: dict[bytes, list[str]] = {}
    for folder_name in run_folder_names:
        run_folder = study_folder / folder_name
        texts = {path.read_bytes() for path in (run_folder / HISTORY_FOLDER).glob("*.json")}
        if (run_folder / RUN_FILE).is_file():
            texts.add((run_folder / RUN_FILE).read_bytes())
        for text in texts:
            runs_by_text.setdefault(text, []).append(folder_name)
    makers = {}
    for path in sorted(study_folder.iterdir()):
        copy = path / RUN_FILE
        if path.name not in run_folder_names and copy.is_file():
            makers[path.name] = runs_by_text.get(copy.read_bytes(), [])
    return makers
