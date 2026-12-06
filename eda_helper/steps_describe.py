"""The steps of the `describe` Workflow, which describes each column of a Clean dataset and
how the columns relate, with no Target: each a plain function from `StepInputs` to
`StepResult` that writes nothing, in the order its Workflow (`workflows`) lists them.

1. `distributions` shows each column's whole distribution, with its fitted family.
2. `missingness` profiles where values are missing, and which columns go missing together.
3. `associations` measures how strongly each pair of columns is associated, ranked by
   effect size.
4. `collinearity` finds clusters of columns that overlap, with each column's VIF.
5. `row_groups` finds groups of rows alike, each described by how it differs from the rest.
6. `weekly_charts` charts each column week by week, when the data has a date.
7. `confirmation` measures the strongest pairs, found on the Training part, once on the
   Confirmation part.

In this version each step is named and finds nothing yet, so a `describe` run starts, and
stops at its Report, which comes later. Each gives the sizes of the columns it describes,
by the stated costs' names, so the Run summary counts its stated work.
"""

from __future__ import annotations

from pathlib import Path

from .cache import MEASURE_TYPES, read_column_index, read_levels
from .clean_dataset import PART_COLUMN, open_clean_dataset
from .records import StepInputs, StepResult
from .run_summary import weeks_of
from .steps_explore import CATEGORY_TYPES
from .suite_models import MOST_LEVELS


def distributions(inputs: StepInputs) -> StepResult:
    """Show each column's whole distribution, with the family of distributions that fits it
    best. Finds nothing yet."""
    return StepResult(sizes={"p_m": _described_sizes(inputs)["p_m"]})


def missingness(inputs: StepInputs) -> StepResult:
    """Profile where values are missing: how many in each column, and which columns go
    missing together. Finds nothing yet."""
    return StepResult()


def associations(inputs: StepInputs) -> StepResult:
    """Measure how strongly each pair of columns is associated, ranked by effect size, the
    strongest with intervals at the run's confidence level. Finds nothing yet."""
    described = _described_sizes(inputs)
    return StepResult(sizes={"p": described["p"], "k": described["k"]})


def collinearity(inputs: StepInputs) -> StepResult:
    """Find clusters of columns that overlap (collinearity), with each column's variance
    inflation factor (VIF). Finds nothing yet."""
    return StepResult(sizes={"q": _described_sizes(inputs)["q"]})


def row_groups(inputs: StepInputs) -> StepResult:
    """Find groups of rows alike, each described by how it differs from the rest. Finds
    nothing yet."""
    return StepResult(sizes={"p_m": _described_sizes(inputs)["p_m"]})


def weekly_charts(inputs: StepInputs) -> StepResult:
    """Chart each column week by week (control charts), when the data has a date. Finds
    nothing yet. Its weeks (`W`) are the most weeks any period column holds a date in, or
    0 when none holds a date."""
    weeks = [0]
    for folder in _clean_folders_of(inputs):
        names = [entry["name"] for entry in read_column_index(folder)["columns"]]
        for name in inputs.run_file["columns"]["period_columns"]:
            if name in names:
                weeks.append(weeks_of(open_clean_dataset(folder, [name])[name]))
    return StepResult(sizes={"p": _described_sizes(inputs)["p"], "W": max(weeks)})


def confirmation(inputs: StepInputs) -> StepResult:
    """Measure the strongest pairs, found on the Training part, once on the Confirmation
    part. Finds nothing yet, so it measures no pair."""
    return StepResult(sizes={"strongest_pairs": 0})


def _clean_folders_of(inputs: StepInputs) -> list[Path]:
    """The folder of each Clean dataset the Run file names."""
    return [inputs.study_folder / name for name in inputs.run_file["inputs"]["clean_datasets"]]


def _described_sizes(inputs: StepInputs) -> dict[str, float]:
    """The sizes of the columns described, every column of each Clean dataset but the
    Split's, by the stated costs' names: the columns (`p`), the measures among them (`p_m`),
    the levels of the widest category (`k`), and the terms of one design of every number
    and category (`q`): the constant, each number, and each category's levels but one, at
    most `MOST_LEVELS` of them."""
    sizes: dict[str, float] = {"p": 0, "p_m": 0, "k": 0, "q": 1}
    for folder in _clean_folders_of(inputs):
        for entry in read_column_index(folder)["columns"]:
            if entry["name"] == PART_COLUMN:
                continue
            sizes["p"] += 1
            if entry["type"] in MEASURE_TYPES:
                sizes["p_m"] += 1
                sizes["q"] += 1
            elif entry["type"] in CATEGORY_TYPES:
                levels = len(read_levels(folder, entry["name"]))
                sizes["k"] = max(sizes["k"], levels)
                sizes["q"] += min(levels, MOST_LEVELS) - 1
    return sizes
