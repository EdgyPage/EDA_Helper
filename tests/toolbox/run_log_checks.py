"""What every run log is held to, whichever Workflow wrote it, for the tests of what one
Workflow logs of its steps (`test_forecast_run_log.py`, `test_periods_run_log.py` and
`test_describe_run_log.py`)."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pandas as pd

from eda_helper import report, run_log
from eda_helper.records import StepInputs
from eda_helper.report_decided import how_this_run_decided
from eda_helper.run_file import starting_run_file
from eda_helper.run_log.log import standing_rows, with_step_rows
from report_checks import elements_of, text_of, tree_of


def standing_rows_of(run_folder: Path) -> list[run_log.LogRow]:
    """The rows of the run's log that still hold; none where it wrote no log."""
    return standing_rows(run_log.read_log(run_folder / "packet") or [])


def as_logged(value: object) -> float | None:
    """A published number as a row holds it: None where there is none."""
    return None if value is None or pd.isna(value) else float(value)


def unexplained_parameters(rows: list[run_log.LogRow]) -> set[tuple[str, str]]:
    """Each action and parameter of `rows` that the dictionary doesn't explain."""
    return {(row.action, name) for row in rows for name in row.parameters
            if name not in run_log.ACTIONS[row.action].parameters
            | run_log.ACTIONS[row.action].may_fill}


def rows_that_replace_another(rows: list[run_log.LogRow]) -> list[run_log.LogRow]:
    """The rows of one step that a second go would put in the place of another choice's row:
    each of `rows` is given a new reason, and they come in the other order. Warnings are left
    out: two of one result differ only by what they say."""
    made = [dataclasses.replace(row, number=place, replaces=None) for place, row in enumerate(
        (row for row in rows if row.action != "warning_given"), start=1)]
    [step] = {row.step for row in made}
    again = [dataclasses.replace(row, reason=f"{row.reason} Again.") for row in made[::-1]]
    added = with_step_rows(made, step, again, [], [])[len(made):]
    assert len(added) == len(made)
    return [row for row, was in zip(added, made[::-1], strict=True)
            if row.replaces != was.number]


def rows_alike_on_the_page(rows: list[run_log.LogRow], workflow: str,
                           study_folder: Path) -> pd.DataFrame:
    """The rows of the Report's page of the log that say the same as another of what they are
    about, though each is a choice of its own."""
    inputs = StepInputs(run_file=starting_run_file(workflow), earlier={},
                        study_folder=study_folder)
    links = dataclasses.replace(report.links_of(inputs, []), workflow=workflow, log=rows)
    page = " ".join(section.finding for section in how_this_run_decided(inputs, links)
                    if section.key == "log")
    [table] = [element for element in elements_of(tree_of(page)) if element.tag == "table"]
    header, *shown = ([text_of(cell) for cell in elements_of(row) if cell.tag in ("th", "td")]
                      for row in elements_of(table) if row.tag == "tr")
    page_rows = pd.DataFrame(shown, columns=header)
    page_rows = page_rows[page_rows["action"] != "warning given"]
    names = [name for name in ("step", "Target", "column", "details", "dataset", "Proposal",
                               "action") if name in page_rows]
    return page_rows[page_rows.duplicated(names, keep=False)][names]
