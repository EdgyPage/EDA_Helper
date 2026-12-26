"""Where the Toolbox's own files are, and the fixed names of what a Study holds.

This is the one place the Toolbox's folder is found and each fixed file or folder name is
written; every other module names them from here. `toolbox_version` reads the Toolbox's
version, and `next_version_name` is the one function that names the next version of anything
a Study keeps. The Study's layout is drawn in `study.py`.
"""

from __future__ import annotations

import re
from pathlib import Path

# The Toolbox's folder, the one this file is in, and the files in it that a module reads.
TOOLBOX_FOLDER = Path(__file__).parent
VERSION_FILE = "version.txt"
GUIDE_PAGE = "guide.html"
# The Reader notes' overlay, which a Report's pages carry.
READER_NOTES_PAGE = "reader_notes.html"
CLEANING_TEMPLATE = "cleaning_template.py"
# The Dashboard, in the Toolbox's folder and copied into each Study's.
DASHBOARD = "dashboard.html"

# A Study's own folders and pages.
RAW_FOLDER = "raw"
CLEANING_FOLDER = "cleaning"
HOLIDAYS_FOLDER = Path("holidays")
OVERVIEW = "overview.html"
# An older run's one-file Report, which a run keeps and a new Report never overwrites.
REPORT_FILE = "report.html"
# The Study's named sites, a CSV of name, lat and lon, that distances are measured to.
SITES_FILE = "sites.csv"
# What starts a run's folder's name: `run-<workflow>-<name>-<version>`.
RUN_PREFIX = "run"

# In a run's folder: its Run file, its Lineage and its Data packet. A Clean dataset's or
# Derived set's folder holds a Lineage and a copy of the Run file that made it too.
RUN_FILE = "run.json"
LINEAGE_FILE = "lineage.json"
# The profile a Clean dataset is saved with: its column profiles and preparation evidence.
PROFILE_FILE = "profile.json"
PACKET_FOLDER = "packet"
SNAPSHOTS_FOLDER = "snapshots"
REBUILD_STEM = "rebuilt"
SPLIT_UNITS_FILE = ".split-units.npy"


def toolbox_version() -> str:
    """The Toolbox's version, as `version.txt` writes it, such as "EDA Helper 0.1.0"."""
    return (TOOLBOX_FOLDER / VERSION_FILE).read_text(encoding="utf-8").strip()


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


def dataset_name_of(clean_dataset: str) -> str:
    """The name in a Clean dataset's folder name, without its version: "orders" for
    "clean-orders-3"."""
    return re.sub(r"-[0-9]+$", "", clean_dataset.removeprefix("clean-"))


def derived_set_names(study_folder: Path, kind: str, datasets: list[str]) -> dict[str, str]:
    """The Derived set of `kind` that a run writes for each Clean dataset of `datasets`, with
    its next version, such as `periods-orders-2` for `clean-orders-3`; two datasets of one name
    take versions one after the other."""
    names = {}
    taken: dict[str, int] = {}
    for dataset in datasets:
        stem = f"{kind}-{dataset_name_of(dataset)}"
        version = int(next_version_name(study_folder, stem).rsplit("-", 1)[1])
        version = max(version, taken.get(stem, 0) + 1)
        taken[stem] = version
        names[dataset] = f"{stem}-{version}"
    return names
