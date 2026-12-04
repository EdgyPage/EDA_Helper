"""The Study, the folder for one business problem, and the public names that make and open one.

`new_study(folder)` makes a Study and `open_study(folder)` opens one; a Study's `new_run`
starts a run of a Workflow and its `open_run` opens a run again. `next_version_name` is the
one function that names the next version of anything a Study keeps.

Written by build ticket 32 (the Study); until then each raises NotImplementedError.
"""

from __future__ import annotations

from pathlib import Path

from .run import Run


class Study:
    """One Study: the folder for one business problem, holding its Raw data, Cleaning scripts,
    Clean datasets, Causal graphs, and every run of a Workflow with its Report. Get one from
    `new_study` or `open_study`."""

    def new_run(self, workflow: str, name: str) -> Run:
        """Start a new run of a Workflow and return it.

        `workflow` is one of the four Workflows:

        - "prepare" reads your Raw data and makes a Clean dataset from it; always run first;
        - "explore" finds what relates to each Target in a Clean dataset;
        - "effects" estimates each Node's effect on a final Target, from a Causal graph you
          draw in the Dashboard;
        - "periods" finds Periods: spans of time whose Predictors are distributed
          differently from the spans beside them.

        `name` is a short name of your own, such as "first-look". The run gets its own folder
        in the Study, such as `run-explore-first-look-1`, with a starting Run file (where you
        write the run's Objective, its Targets and the Predictors offered for each) and the
        Workflow notebook you run it from.
        """
        raise NotImplementedError("build ticket 32 (the Study) writes new_run")

    def open_run(self, name: str) -> Run:
        """Open a run of this Study again, by the name it was started with, and print how far
        it got: the steps done, and the Proposal it waits on for your Decision, if any."""
        raise NotImplementedError("build ticket 32 (the Study) writes open_run")


def new_study(folder: str | Path) -> Study:
    """Make a new Study in `folder`, an empty or new folder, and return it.

    The Study gets a `raw/` folder for your Raw data (CSV files, or zips of them, as your
    database wrote them); a `cleaning/` folder with a template for a Cleaning script, a short
    Python file you write only if your Raw data needs fixes the Toolbox can't propose; and
    `dashboard.html`, the Dashboard, a page you open in a browser to edit a Run file. Put
    your Raw data in `raw/`, then start a prepare run with the Study's `new_run`.
    """
    raise NotImplementedError("build ticket 32 (the Study) writes new_study")


def open_study(folder: str | Path) -> Study:
    """Open the Study already in `folder`, made earlier by `new_study`, and return it."""
    raise NotImplementedError("build ticket 32 (the Study) writes open_study")


def next_version_name(study_folder: Path, stem: str) -> str:
    """The name of the next version of `stem` in the Study, such as "clean-orders-3" after
    "clean-orders-2", or "clean-orders-1" for the first. Nothing a Study keeps is changed once
    written: a change writes the next version."""
    raise NotImplementedError("build ticket 32 (the Study) writes next_version_name")
