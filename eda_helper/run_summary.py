"""The Run summary: when each step of a run started and ended, how long it took, the memory it
used and the work it did, beside each method's stated cost.

The runner measures each piece of each step (a Target, a Batch folder, or "all" where the
step runs once on everything) and makes its line here, a `records.RunSummaryRow`:

- **its times**: its start and end in UTC, to the second (`utc_text`), its seconds and the
  most memory Python allocated while it ran, in MiB, and the sitting that ran it;
- **its size**: the rows by columns of the Clean dataset it read;
- **its work**: the step's stated cost (`costs.py`), its big O with each size's number filled
  in, and the count of operations it comes to, which a person reads in millions or billions
  (`operations_text`).

The runner reads the sizes it can itself (`sizes_of`): the Clean dataset's rows, in each part
of the Split, and its columns; the Targets, their Predictors and the measures among them; the
Grouping columns and the Causal graphs. Each step gives the sizes it met (`StepResult.sizes`),
such as each model's fits or the Segments found, and where both give a size, the step's
count is used in place of the runner's. A size the stated cost reads that neither gives is
named "not known", and the line counts no operations: it is never filled with a guess. A
line holds nothing that says which computer ran it: no host, user, path, CPU, memory size,
operating system or time zone.

Each Checkpoint keeps its pieces' lines; `run_summary_artifact` gathers every line into the
`table:run-summary` Artifact, which the Report shows with the software that ran
(`software_versions`).
"""

from __future__ import annotations

import dataclasses
import datetime
import importlib.metadata
import math
import platform
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .cache import MEASURE_TYPES, is_column_folder, read_column_index
from .clean_dataset import PART_COLUMN, open_clean_dataset
from .costs import COSTS, big_o_of, step_cost_of
from .paths import toolbox_version
from .period_search import MISSING_DAY, days_of, mondays_of
from .records import ArtifactData, RunSummaryRow
from .segments import Segment
from .suite_models import FittedModel, ModelRows
from .text import number_text

ARTIFACT_ID = "table:run-summary"
# A time as a line holds it: UTC, to the second.
UTC_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
# The Artifact's columns: a line's fields, with its step's title after its step.
COLUMNS = ["step", "title", *[field.name for field in dataclasses.fields(RunSummaryRow)
                              if field.name != "step"]]
# Each part of the Split, by the size that counts its rows.
PART_SIZES = {"training": "n_tr", "validation": "n_v", "confirmation": "n_c"}
# The libraries whose versions the Run summary shows, by the names pip installs them by.
LIBRARIES = ("numpy", "pandas", "scipy", "statsmodels", "scikit-learn")
NO_STATED_COST = "no stated cost"
MILLION = 1e6
BILLION = 1e9
# The sizes the stated costs name for each model's fits, such as "ols_fits".
MODEL_FITS = tuple(COSTS["sizes"]["models_fit"]["sum_of"])
# The sizes a step counts over every Target, which add up over its Targets
# (`gathered_sizes`); every other size is one Target's, such as `q`, the most of them.
SUMMED_SIZES = ("number_pairs", "two_group_pairs", "many_group_pairs", "table_pairs",
                "chosen_fits", "compared_fits", "S", "segment_rows", *MODEL_FITS)


def utc_text(moment: datetime.datetime) -> str:
    """`moment`, a time that knows its zone, in UTC to the second, as a line holds it:
    2026-12-05T14:03:22Z."""
    return moment.astimezone(datetime.UTC).strftime(UTC_FORMAT)


def run_summary_row_of(*, workflow: str, step: str, piece: str, sitting: int,
                       start: datetime.datetime, seconds: float, memory_peak_mib: float,
                       sizes: dict[str, float]) -> RunSummaryRow:
    """The line of one piece of the Workflow's `step`, which started at `start` and took
    `seconds`, with a memory peak of `memory_peak_mib`, in the `sitting` that ran it, read at
    `sizes` (`sizes_of`). Its big O is the step's stated cost with each size filled in, and
    each size neither the runner nor the step gave named "not known"; its operations are what
    that cost comes to, or NaN where a size is not known. A step the stated costs don't hold
    has "no stated cost". Its rows by columns are those of the dataset it read (`n` by `c`),
    each 0 where that size isn't given."""
    end = start + datetime.timedelta(seconds=seconds)
    big_o, operations = _stated_work_of(workflow, step, sizes)
    return RunSummaryRow(step=step, piece=piece, sitting=sitting, start=utc_text(start),
                         end=utc_text(end), seconds=seconds, memory_peak_mib=memory_peak_mib,
                         rows=int(sizes.get("n", 0)), columns=int(sizes.get("c", 0)),
                         big_o=big_o, operations=operations)


def _stated_work_of(workflow: str, step: str, sizes: dict[str, float]) -> tuple[str, float]:
    """The step's big O with its sizes filled in, and its count of operations, as
    `run_summary_row_of` says."""
    calls = COSTS["steps"].get(workflow, {}).get(step)
    if calls is None:
        return NO_STATED_COST, math.nan
    # A size not known is NaN, so every term that reads it, and the count, is NaN too.
    cost = step_cost_of(workflow, step, _not_known_sizes(sizes) | sizes)
    big_o = " + ".join(_call_text(call) for call in calls)
    # The sizes the big O names: a size only the memory reads isn't shown beside it.
    named = {name: value for name, value in cost.sizes.items() if _names(big_o, name)}
    known = [f"{name} = {number_text(value)}" for name, value in named.items()
             if not math.isnan(value)]
    not_known = [name for name, value in named.items() if math.isnan(value)]
    if not_known:
        known.append(f"not known: {', '.join(not_known)}")
    return ", ".join([big_o, *known]), cost.operations


def _names(text: str, size: str) -> bool:
    """Whether `text` names the size `size` as a word of its own: "q" in "O(q²)", never "q" in
    "quantile_median_fits"."""
    return re.search(rf"(?<![A-Za-z_]){size}(?![A-Za-z_])", text) is not None


def sizes_named(big_o_texts: list[str]) -> list[tuple[str, str]]:
    """Each size the lines' big O texts `big_o_texts` name, once, with what it counts, in the
    stated costs' order: ("n", "rows of the dataset read: ...")."""
    every_text = "\n".join(big_o_texts)
    return [(name, size["meaning"]) for name, size in COSTS["sizes"].items()
            if _names(every_text, name)]


def _not_known_sizes(sizes: dict[str, float]) -> dict[str, float]:
    """Each size of the stated costs that is the run's to give, NaN, but those in `sizes`:
    every size with no default and no rule, and each count of a model's fits, whose default
    of 0 is for a model the run doesn't fit, so it can't stand for one no step counted."""
    not_known = {}
    for name, size in COSTS["sizes"].items():
        has_rule = "least_of" in size or "sum_of" in size
        if not has_rule and size.get("default", 0) == 0 and name not in sizes:
            not_known[name] = math.nan
    return not_known


def _call_text(call: dict[str, object]) -> str:
    """One method a step calls, as its big O, times how often the step calls it where the
    stated cost counts its calls: "targets·p_m × (O(n_tv + W) a column)"."""
    factors = []
    if call["coefficient"] != 1:
        factors.append(number_text(call["coefficient"]))
    for name, power in call["powers"].items():
        if power == 1:
            factors.append(name)
        else:
            factors.append(f"{name}^{number_text(power)}")
    big_o = big_o_of(call["method"])
    if not factors:
        return big_o
    return f"{'·'.join(factors)} × ({big_o})"


def operations_text(operations: float) -> str:
    """A count of operations as a person reads it, in billions from a billion and in millions
    below: "2.4 billion", "3.5 million"; "not counted" where a size was not known."""
    if math.isnan(operations):
        return "not counted"
    if operations >= BILLION:
        return f"{number_text(operations / BILLION)} billion"
    return f"{number_text(operations / MILLION)} million"


@dataclass(frozen=True, kw_only=True)
class DatasetSizes:
    """The Clean datasets a Run file names, as the runner reads them once a step: their sizes,
    by their names in the stated costs (`n`, `n_tr`, `n_v`, `n_c`, `n_tv` and `c`), and each
    column's type, by its name."""

    sizes: dict[str, float]
    column_types: dict[str, str]


def dataset_sizes_of(run_file: dict[str, object], study_folder: Path | None) -> DatasetSizes:
    """The sizes of the Clean datasets the Run file `run_file` names, each one written in the
    Study `study_folder`: their rows (`n`), their rows in each part of the Split and in
    Training and Validation together, and their columns except the Split's (`c`), each summed
    over the datasets; and each column's type. Both are empty where no dataset is written
    yet. A step's pieces all read the same datasets, so the runner reads this once a step,
    which reads the Split's column once from its file to count each part's rows."""
    sizes: dict[str, float] = {}
    column_types: dict[str, str] = {}
    for name in run_file.get("inputs", {}).get("clean_datasets", []):
        if study_folder is None or not is_column_folder(study_folder / name):
            continue
        folder = study_folder / name
        index = read_column_index(folder)
        column_types |= {entry["name"]: entry["type"] for entry in index["columns"]}
        parts = open_clean_dataset(folder, [PART_COLUMN])[PART_COLUMN].value_counts()
        dataset_sizes = {"n": index["rows"], "c": len(index["columns"]) - 1}
        dataset_sizes |= {size: int(parts.get(part, 0)) for part, size in PART_SIZES.items()}
        dataset_sizes["n_tv"] = dataset_sizes["n_tr"] + dataset_sizes["n_v"]
        for size, value in dataset_sizes.items():
            sizes[size] = sizes.get(size, 0) + value
    return DatasetSizes(sizes=sizes, column_types=column_types)


def sizes_of(run_file: dict[str, object], datasets: DatasetSizes, *,
             step_sizes: dict[str, float] | None = None) -> dict[str, float]:
    """The sizes of a piece whose Run file is `run_file`, its Targets narrowed to the
    piece's, by their names in the stated costs. The runner reads the sizes of the Clean
    datasets it reads, `datasets`; its Targets, the most Predictors of one Target (`p`) and,
    where the datasets give their types, the most measures among them (`p_m`); its Grouping
    columns (`g`) and its Causal graphs. Then the sizes the step met, `step_sizes`
    (`StepResult.sizes`), each used in place of the runner's, since the step counted what it
    ran. A size neither gives is left out."""
    sizes = dict(datasets.sizes)
    if "objective" in run_file:
        targets = run_file["objective"]["targets"]
        predictors = [target["predictors"] for target in targets]
        sizes["targets"] = len(targets)
        sizes["p"] = max([len(names) for names in predictors], default=0)
        if datasets.column_types:
            sizes["p_m"] = max([_measures_in(names, datasets.column_types)
                                for names in predictors], default=0)
    if "columns" in run_file:
        sizes["g"] = len(run_file["columns"]["grouping_columns"])
    inputs = run_file.get("inputs", {})
    if "causal_graphs" in inputs:
        sizes["graphs"] = len(inputs["causal_graphs"])
    return sizes | (step_sizes or {})


def gathered_sizes(each: list[dict[str, float]]) -> dict[str, float]:
    """The sizes a step met over several Targets (or a Target's classes), from what it met on
    each, `each`: a count over every Target (`SUMMED_SIZES`) is the sum of the Targets'
    counts, and every other size, which is one Target's, is the most of them."""
    gathered: dict[str, float] = {}
    for sizes in each:
        for name, value in sizes.items():
            if name in SUMMED_SIZES:
                gathered[name] = gathered.get(name, 0) + value
            else:
                gathered[name] = max(gathered.get(name, value), value)
    return gathered


def model_sizes_of(rows: ModelRows, fits: list[FittedModel]) -> dict[str, float]:
    """The sizes the models `fits`, fitted on `rows`, met: each model's fits, by its name in
    the stated costs, 0 for each model not fitted; the most terms of one list of
    Predictors' design (`q`): the constant, each number Predictor, and each category's levels,
    less one, once its rare levels are pooled into one; and the Target's classes (`K`), 1 for
    a number Target."""
    sizes: dict[str, float] = dict.fromkeys(MODEL_FITS, 0)
    for fit in fits:
        sizes[f"{fit.row}_fits"] += 1
    sizes["q"] = max(_terms_of(rows, names) for names in rows.predictor_sets.values())
    sizes["K"] = max(1, len(rows.classes))
    return sizes


def _terms_of(rows: ModelRows, names: list[str]) -> int:
    """The terms of the design of the Predictors `names` on `rows`: the constant, each
    number, and each category's levels, less one, once its rare levels are pooled into one."""
    return 1 + sum(len(rows.levels[name]) - 1 if name in rows.levels else 1 for name in names)


def segment_sizes_of(found: list[Segment], tables: int) -> dict[str, float]:
    """The sizes of the Segments `found`, each scored in `tables` Segment tables: the
    tables made (`compared_fits`), the Segments (`S`) and the rows over every Segment
    (`segment_rows`)."""
    return {"compared_fits": tables, "S": len(found),
            "segment_rows": sum(len(segment.rows) for segment in found)}


def weeks_of(dates: pd.Series) -> int:
    """The weeks, Monday first, that the date column `dates` holds a date in: the time steps
    (`W`) of a weekly table of it."""
    days = days_of(dates, str(dates.name))
    return len(np.unique(mondays_of(days[days != MISSING_DAY])))


def _measures_in(names: list[str], column_types: dict[str, str]) -> int:
    """How many of the columns `names` are measures, by the Clean dataset's `column_types`."""
    return len([name for name in names if column_types.get(name) in MEASURE_TYPES])


def run_summary_artifact(rows: list[RunSummaryRow], titles: dict[str, str]) -> ArtifactData:
    """The `table:run-summary` Artifact: every line in `rows`, in order, each with its step's
    title from `titles`, by the step's name."""
    lines = [{"title": titles.get(row.step, row.step), **dataclasses.asdict(row)}
             for row in rows]
    table = pd.DataFrame(lines, columns=COLUMNS)
    return ArtifactData(
        id=ARTIFACT_ID, kind="table",
        title="The Run summary: each step's times, memory and work",
        caption="One line for each piece of each step, as it ran. A piece is named by its "
                "Target or Batch folder, or is \"all\" where the step ran once on everything. "
                "The sitting is the call of run.go() that ran the piece: a run that stopped "
                "and carried on later keeps each piece's times from the sitting that ran it. "
                "Times are in UTC, to the second. The memory peak is the most memory Python "
                "had allocated while the piece ran, in MiB; a column read from the Clean "
                "dataset's files is mapped from the disk, not copied into Python's memory, so "
                "it isn't counted. The rows and columns are those of the dataset the piece "
                "read: its Clean dataset, or in prepare its Raw data. The stated cost is the "
                "step's big O, the Toolbox's own formula for its work, with each size's number "
                "filled in and each size the Toolbox couldn't read named as not known. The "
                "operations are what that formula comes to: a rough count, not measured, and "
                "not counted where a size is not known. Nothing here names the computer that "
                "ran it.",
        n=len(table), data=table)


def software_versions() -> list[tuple[str, str]]:
    """The software that ran: the Toolbox, Python and each library, each with its version;
    "not found" for a library whose version can't be read."""
    versions = [("The Toolbox", toolbox_version()), ("Python", platform.python_version())]
    for library in LIBRARIES:
        try:
            version = importlib.metadata.version(library)
        except importlib.metadata.PackageNotFoundError:
            version = "not found"
        versions.append((library, version))
    return versions
