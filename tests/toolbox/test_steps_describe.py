"""The steps of the describe Workflow, `eda_helper/steps_describe.py`, as a run of the example
Study (`eh.example_study`) runs them once its prepare run has written its Clean dataset: each
step's stated work is counted with the sizes it met, the columns it describes among them.
"""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import pytest

import eda_helper as eh
from eda_helper import workflows
from eda_helper.refusals import Refused
from eda_helper.text import number_text

from test_run_summary import recorded_lines, stated_work_not_counted
from test_steps_explore import edit_run_file, printed_by, prepared_study

# The columns described, or the measures among them, filled in as 0 in a line's big O.
COLUMNS_DESCRIBED_AS_0 = re.compile(r"(?<![A-Za-z_])p(_m)? = 0(?![\d.,])")


@dataclasses.dataclass
class Described:
    """The example Study's describe run, run through its steps: its folder."""

    run_folder: Path


@pytest.fixture(scope="module")
def described(tmp_path_factory: pytest.TempPathFactory) -> Described:
    folder = prepared_study(tmp_path_factory.mktemp("example") / "study")
    started = []
    printed_by(lambda: started.append(eh.open_study(folder).new_run("describe", "first-look")))
    run_folder = folder / "run-describe-first-look-1"
    (clean_folder,) = folder.glob("clean-*")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = [clean_folder.name]
        content["columns"]["grouping_columns"] = ["site"]
        content["columns"]["period_columns"] = ["order_date"]

    edit_run_file(run_folder, name_the_data)
    try:
        printed_by(started[0].go)
    except Refused as refused:
        # Each step runs; the describe Report comes in a later version.
        assert "describe Report" in str(refused)
    return Described(run_folder=run_folder)


def test_every_describe_step_has_its_line(described: Described) -> None:
    steps = [line["step"] for line in recorded_lines(described.run_folder)]
    assert steps == [step.function.__name__ for step in workflows.WORKFLOWS["describe"].steps]


def test_each_describe_step_leaves_no_size_of_its_stated_cost_not_known(
        described: Described) -> None:
    assert stated_work_not_counted(described.run_folder) == []


def test_the_columns_described_are_counted_never_taken_as_0(described: Described) -> None:
    # describe has no Target, so no Objective counts its Predictors: they are the columns it
    # describes, every column of the Clean dataset, which the steps give themselves.
    lines = {line["step"]: line for line in recorded_lines(described.run_folder)}
    for line in lines.values():
        assert COLUMNS_DESCRIBED_AS_0.search(line["big_o"]) is None, line["big_o"]
    weekly = lines["weekly_charts"]
    assert f"p = {number_text(weekly['columns'])}" in weekly["big_o"]
