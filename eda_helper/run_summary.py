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

Inside a long piece, each part of its work that ends has a line too (`inner_row_of`), named
"<Target> · <what> <k>/<n>" (`checkpoints.inner_piece`), which counts no operations of its
own: its piece's line counts them. The runner prints each as it writes it, a Progress line
(`progress_line`). A run keeps every sitting's lines: the latest line of each piece, with
the lines inside it, is the run as it is now (`latest_of`), and a line a later sitting ran
again is earlier.

Each Checkpoint keeps its pieces' lines; `run_summary_artifact` gathers every line into the
`table:run-summary` Artifact, which the Report shows with the software that ran
(`software_versions`), and beside the time its steps took, the Run plan's estimate
(`estimate_text`). `requirements_text` writes that software's libraries as the exact pins the
Data packet holds.

**The time per operation.** Once a run finishes, its Run summary stays in its Data packet.
`earlier_rates` reads those of a Workflow's last finished runs in the Study, each step's
seconds per operation in each, read from each piece's latest line, from which the Run plan
estimates the next run's time.
`step_operations_of` is the count of operations of each step of a Workflow at given sizes,
which the Run plan reads before the run as the runner does after each step.
"""

from __future__ import annotations

import csv
import dataclasses
import datetime
import hashlib
import importlib.metadata
import json
import math
import platform
import re
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import median

import numpy as np
import pandas as pd

from .artifacts import packet_files_of
from .checkpoints import is_inner, target_of_inner
from .cache import MEASURE_TYPES, is_column_folder, read_column_index
from .clean_dataset import (CONFIRMATION, LEFT_OUT_COLUMN, PART_COLUMN, TRAINING, VALIDATION,
                            data_columns_of, open_clean_dataset, population_parts,
                            rows_in_parts)
from .costs import COSTS, StatedCost, big_o_of, method_cost_of, step_cost_of
from .intervals import confidence_of, resamples_of
from .paths import PACKET_FOLDER, TOOLBOX_FOLDER, toolbox_version
from .period_search import MISSING_DAY, days_of, mondays_of
from .records import ArtifactData, RunSummaryRow
from .reduction import NEIGHBOUR_LISTS_CHANGE
from .run_file import RUN_PLAN_ID, runs_of, whole_population
from .search import SECONDS_IN_A_MINUTE
from .segments import Segment
from .suite_models import QUANTILE_ROWS, FittedModel, ModelRows, _terms_of
from .target_gate import weak_evidence_text
from .text import duration_text, number_text
from .wording import count_of

ARTIFACT_ID = "table:run-summary"
# A line inside a piece's stated work: its piece's line counts it, so a line inside counts no
# operations of its own and the step's are never counted twice.
INNER_LINE_WORK = "counted in its piece's line"
# The piece of a step that ran once on everything.
WHOLE_PIECE = "all"
DRIFT_READ_ID = "profile:drift-parts-read"
# How a Target's guided search went, which explore's models step writes.
SEARCH_PROFILE = "profile:search"
# Its key for the Predictor lists k-nearest neighbours compared by its own scores.
NEIGHBOUR_LISTS = "neighbour_lists"
CONFIRMATION_PREDICTORS_NOTE = (
    " Adversarial validation read Confirmation Predictor values. This Predictor-only read "
    "does not count as an opening of the Confirmation part.")
PREDICTOR_LIST_NOTE = (
    " The search compared Predictor lists: Model selection in the Report gives its rule, new "
    "in version 0.5, and each choice.")
NO_CALLS_RECORDED = "no method calls recorded"
# A time as a line holds it: UTC, to the second.
UTC_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
# The Artifact's columns: a line's fields, with its step's title after its step.
COLUMNS = ["step", "title", *[field.name for field in dataclasses.fields(RunSummaryRow)
                              if field.name != "step"]]
# Each part of the Split, by the size that counts its rows.
PART_SIZES = {TRAINING: "n_tr", VALIDATION: "n_v", CONFIRMATION: "n_c"}
# The libraries whose versions the Run summary shows, by the names pip installs them by.
LIBRARIES = ("numpy", "pandas", "scipy", "statsmodels", "scikit-learn")
VERSION_NOT_FOUND = "not found"
NOT_KNOWN = "not known"
# Those versions in a run's Data packet: as data, and as pins pip installs.
VERSIONS_FILE = "versions.json"
REQUIREMENTS_FILE = "requirements.txt"
NO_STATED_COST = "no stated cost"
MILLION = 1e6
BILLION = 1e9
# The sizes the stated costs name for each model's fits, such as "ols_fits".
MODEL_FITS = tuple(COSTS["sizes"]["models_fit"]["sum_of"])
# Optional methods with no calls are left out of a completed step's stated work.
OPTIONAL_CALL_COUNTS = {name for name, rule in COSTS["sizes"].items()
                        if rule.get("default") == 0} - set(MODEL_FITS)
# The most times the slowest seconds per operation of the earlier runs may be of the fastest
# for the Run plan to estimate a run's time from them.
MOST_RATE_SPREAD = 3
CANT_ESTIMATE = "can't estimate yet"
# The Run plan's estimate's seconds: at the middle, the lowest and the highest earlier rate.
ESTIMATE_SECONDS = ("seconds", "low_seconds", "high_seconds")
# The rates the Toolbox ships, in its folder, which `runtime_growth --rates` writes from
# the Runtime profile: each Workflow's steps' seconds per million Operations at the lowest,
# the median and the highest of the profile's runs. `SHIPPED_COLUMNS` maps the file's name
# for each of the three to the `ESTIMATE_SECONDS` column it fills.
RATES_FILE = "rates.json"
SHIPPED_COLUMNS = {"median": "seconds", "low": "low_seconds", "high": "high_seconds"}
# Where the shipped rates were measured, the only machine the Toolbox names.
REFERENCE_MACHINE = "the reference machine"
# explore's step that fits and searches the models, most of its time.
MODELS_STEP = "models"
# The estimate table's column saying whose rates its seconds use: the reference machine's,
# shipped, before the Study has finished runs of the Workflow, then those runs'.
RATES_FROM = "rates_from"
STUDY_RUNS = "this Study's finished runs"
SECONDS_IN_AN_HOUR = 3600
# The units a time reads in, largest first: the seconds in each, with its noun.
TIME_UNITS = {SECONDS_IN_AN_HOUR: "hour", SECONDS_IN_A_MINUTE: "minute", 1: "second"}
# The sizes a step counts over every Target, which add up over its Targets
# (`gathered_sizes`); every other size is one Target's, such as `q`, the most of them.
SUMMED_SIZES = ("number_pairs", "two_group_pairs", "many_group_pairs", "table_pairs",
                "chosen_fits", "compared_fits", "S", "segment_rows", "node_operations",
                "drift_rows", "isolation_forest_calls", "min_cov_det_calls",
                "population_stability_index_calls", "adversarial_validation_calls",
                "adversarial_permutation_importance_calls",
                *MODEL_FITS)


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


def inner_row_of(*, step: str, piece: str, sitting: int, start: datetime.datetime,
                 seconds: float, memory_peak_mib: float, rows: int, columns: int
                 ) -> RunSummaryRow:
    """The line inside a piece of `step` named `piece` (`checkpoints.inner_piece`), which
    started at `start` and took `seconds` in the `sitting` that ran it, with its piece's
    memory peak so far, `memory_peak_mib`, and its piece's `rows` by `columns`. It counts no
    operations of its own (`INNER_LINE_WORK`)."""
    end = start + datetime.timedelta(seconds=seconds)
    return RunSummaryRow(step=step, piece=piece, sitting=sitting, start=utc_text(start),
                         end=utc_text(end), seconds=seconds, memory_peak_mib=memory_peak_mib,
                         rows=rows, columns=columns, big_o=INNER_LINE_WORK,
                         operations=math.nan)


def progress_line(line: RunSummaryRow) -> str:
    """The Progress line the runner prints of `line` as it writes it: the time it ended, on
    this computer's clock, its step, its piece and its seconds, as
    "[02:14:07] segments_and_leads · priority · Segments for each class 2/3 (41 s)"."""
    end = datetime.datetime.strptime(line.end, UTC_FORMAT).replace(tzinfo=datetime.UTC)
    return (f"[{end.astimezone().strftime('%H:%M:%S')}] {line.step} · {line.piece} "
            f"({duration_text(line.seconds, None)} s)")


def latest_of(lines: Sequence[tuple[str, str, int]]) -> list[bool]:
    """Whether each line, by its step, piece and sitting, is the run as it is now
    (`_is_now`): every other line is earlier, since a later sitting ran its piece again."""
    latest: dict[tuple[str, str], int] = {}
    for step, piece, sitting in lines:
        if not is_inner(piece):
            latest[(step, piece)] = max(sitting, latest.get((step, piece), sitting))
    now = {(step, piece, sitting) for (step, piece), sitting in latest.items()}
    return [_is_now(step, piece, sitting, now) for step, piece, sitting in lines]


def _is_now(step: str, piece: str, sitting: int, now: set[tuple[str, str, int]]) -> bool:
    """Whether the line of `step`'s `piece` in `sitting` is the run as it is now, where `now`
    holds each piece's latest sitting: a piece's line from that sitting, and a line inside a
    piece from that sitting of its piece (its Target's, or the step's whole piece)."""
    if not is_inner(piece):
        return (step, piece, sitting) in now
    return ((step, target_of_inner(piece), sitting) in now
            or (step, WHOLE_PIECE, sitting) in now)


def latest_piece_lines[T](lines: Sequence[T], *, key: Callable[[T], tuple[str, str, int]]
                          ) -> list[T]:
    """The pieces' own lines of `lines` that are the run as it is now (`latest_of`), never an
    earlier sitting's or a line inside a piece; `key` reads a line's step, piece and
    sitting."""
    keys = [key(line) for line in lines]
    now = latest_of(keys)
    return [line for index, line in enumerate(lines)
            if now[index] and not is_inner(keys[index][1])]


def packet_line_key(line: dict[str, str]) -> tuple[str, str, int]:
    """The step, piece and sitting of a Run summary's `line` read back from its Data packet,
    as `latest_piece_lines` reads them."""
    return line["step"], line["piece"], int(line["sitting"])


def now_and_earlier(lines: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The Run summary's `lines` that are the run as it is now (`latest_of`), and the earlier
    ones, each in the order written."""
    is_now = pd.Series(latest_of(list(zip(lines["step"], lines["piece"], lines["sitting"],
                                          strict=True))), index=lines.index)
    return lines[is_now], lines[~is_now]


def seconds_per_operation_of(lines: Sequence[RunSummaryRow]) -> float | None:
    """This run's seconds per operation from its lines so far, `lines`: the seconds of those
    whose operations were counted over those operations, or None where no line counted any."""
    counted = [line for line in lines if math.isfinite(line.operations) and line.operations > 0]
    if not counted:
        return None
    return sum(line.seconds for line in counted) / sum(line.operations for line in counted)


def _stated_work_of(workflow: str, step: str, sizes: dict[str, float]) -> tuple[str, float]:
    """The step's big O with its sizes filled in, and its count of operations, as
    `run_summary_row_of` says."""
    calls = COSTS["steps"].get(workflow, {}).get(step)
    if calls is None:
        return NO_STATED_COST, math.nan
    cost = _step_cost_at(workflow, step, sizes)
    uncalled = {name for name in OPTIONAL_CALL_COUNTS if cost.sizes.get(name) == 0}
    big_o = " + ".join(_call_text(call) for call in calls
                       if uncalled.isdisjoint(call["powers"]))
    if not big_o:
        return NO_CALLS_RECORDED, cost.operations
    # The sizes the big O names: a size only the memory reads isn't shown beside it.
    named = {name: value for name, value in cost.sizes.items() if _names(big_o, name)}
    known = [f"{name} = {number_text(value)}" for name, value in named.items()
             if not math.isnan(value)]
    not_known = [name for name, value in named.items() if math.isnan(value)]
    if not_known:
        known.append(f"not known: {', '.join(not_known)}")
    text = ", ".join([big_o, *known])
    if workflow == "explore" and step == "unusual_rows_and_drift":
        text += ". The unusual-row estimate excludes scoring later rows."
    return text, cost.operations


def _step_cost_at(workflow: str, step: str, sizes: dict[str, float]) -> StatedCost:
    """The stated cost of the Workflow's `step` at `sizes`: a size the step reads that `sizes`
    doesn't hold is not known, which leaves its count NaN."""
    # A size not known is NaN, so every term that reads it, and the count, is NaN too.
    return step_cost_of(workflow, step, _not_known_sizes(sizes) | sizes)


def step_operations_of(workflow: str, sizes: dict[str, float]) -> dict[str, float]:
    """The count of operations of each step of `workflow` the stated costs hold, in the
    Workflow's step order, at `sizes` (`sizes_of`): NaN for a step whose cost reads a size not
    known."""
    return {step: _step_cost_at(workflow, step, sizes).operations
            for step in COSTS["steps"].get(workflow, {})}


def projected_work_of(workflow: str, sizes: dict[str, float]) -> dict[str, str]:
    """Work the plan can name before optional calls are counted by the Workflow."""
    projected = {}
    for step, calls in COSTS["steps"].get(workflow, {}).items():
        pending = [call["method"] for call in calls
                   if OPTIONAL_CALL_COUNTS.intersection(call["powers"]).difference(sizes)]
        if pending:
            projected[step] = _pending_work_text(pending, sizes)
    return projected


def _pending_work_text(pending: list[str], sizes: dict[str, float]) -> str:
    """Known extra fits and the work that depends on which optional methods run."""
    work = []
    unpriced = set(pending)
    if "isolation_forest" in pending and {"n_tr", "p"} <= sizes.keys():
        units = method_cost_of("isolation_forest", sizes).operations
        work.append(f"The isolation forest's stated cost at this Training size is "
                    f"{operations_text(units)} operations per fit.")
        unpriced.remove("isolation_forest")
    if "learning_curve" in pending:
        work.append("When drawn, learning curves add five extra fits per applicable model "
                    "for each Target. That includes gradient boosting, the explanatory "
                    "model, and each model named for a curve. A model that qualifies more "
                    "than once counts once per Target. The fit work depends on the model "
                    "and its Training sample.")
        unpriced.remove("learning_curve")
    if unpriced:
        work.append("Other projected work depends on which methods run and how often.")
    return " ".join(work)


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
    of 0 is for a model the run doesn't fit, so it can't stand for one no step counted.
    Optional method calls use their zero defaults until a step supplies their counts."""
    not_known = {}
    for name, size in COSTS["sizes"].items():
        has_rule = "least_of" in size or "sum_of" in size
        if not has_rule and ("default" not in size or name in MODEL_FITS) and name not in sizes:
            not_known[name] = math.nan
    return not_known


def _call_text(call: dict[str, object]) -> str:
    """One method a step calls, as its big O, times how often the step calls it where the
    stated cost counts its calls: "targets·p_m × (O(n_selected + W) a column)"."""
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
    by their names in the stated costs (including discovery's `n_selected`), and each
    column's type, by its name."""

    sizes: dict[str, float]
    column_types: dict[str, str]


def _written_datasets(run_file: dict[str, object], study_folder: Path | None
                      ) -> Iterator[tuple[Path, dict[str, object]]]:
    """Each Clean dataset the Run file `run_file` names that is written in the Study
    `study_folder`, its folder with its column index."""
    for name in run_file.get("inputs", {}).get("clean_datasets", []):
        if study_folder is not None and is_column_folder(study_folder / name):
            yield study_folder / name, read_column_index(study_folder / name)


def _add_dimensions(sizes: dict[str, float], index: dict[str, object]) -> None:
    """Add a dataset's rows (`n`) and columns except the Split's (`c`), from its column index
    `index`, to `sizes`."""
    sizes["n"] = sizes.get("n", 0) + index["rows"]
    sizes["c"] = sizes.get("c", 0) + len(
        data_columns_of(entry["name"] for entry in index["columns"]))


def dataset_dimensions_of(run_file: dict[str, object], study_folder: Path | None
                          ) -> dict[str, float]:
    """The rows (`n`) and columns except the Split's (`c`) of the Clean datasets the Run file
    `run_file` names, each written in the Study `study_folder`, summed over the datasets and
    read from their column indexes alone; empty where no dataset is written yet. A pending
    plan needs only these, so it reads no Split."""
    sizes: dict[str, float] = {}
    for _, index in _written_datasets(run_file, study_folder):
        _add_dimensions(sizes, index)
    return sizes


def dataset_sizes_of(run_file: dict[str, object], study_folder: Path | None) -> DatasetSizes:
    """The sizes of the Clean datasets the Run file `run_file` names, each one written in the
    Study `study_folder`: their rows (`n`), their rows in each part of the Split and in
    Training and Validation together, and their columns except the Split's (`c`), each summed
    over the datasets; and each column's type. Both are empty where no dataset is written
    yet. A step's pieces all read the same datasets, so the runner reads this once a step,
    which reads the Split and exclusions once to count discovery rows separately."""
    sizes: dict[str, float] = {}
    column_types: dict[str, str] = {}
    for folder, index in _written_datasets(run_file, study_folder):
        _add_dimensions(sizes, index)
        column_types |= {entry["name"]: entry["type"] for entry in index["columns"]}
        split = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
        parts = split[PART_COLUMN].value_counts()
        dataset_sizes = {}
        if (run_file.get("workflow") in ("describe", "explore")
                or ("analysis" in run_file and "explore" in run_file["analysis"])):
            selected = rows_in_parts(split, population_parts(whole_population(run_file)))
            dataset_sizes["n_selected"] = int(selected.sum())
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
    where the datasets give their types, the most measures among them (`p_m`); the resample
    count (`B`) at its confidence level, when given; its Grouping
    columns (`g`) and its Causal graphs. Then the sizes the step met, `step_sizes`
    (`StepResult.sizes`), each used in place of the runner's, since the step counted what it
    ran. A size neither gives is left out."""
    sizes = dict(datasets.sizes)
    if "objective" in run_file:
        objective = run_file["objective"]
        if "confidence" in objective:
            sizes["B"] = resamples_of(confidence_of(run_file))
        targets = objective["targets"]
        predictors = [target["predictors"] for target in targets]
        sizes["targets"] = len(targets)
        sizes["p"] = max([len(names) for names in predictors], default=0)
        sizes["interaction_pairs"] = sizes["p"] * (sizes["p"] - 1) // 2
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
    less one, once its rare levels are pooled into one; the Target's classes (`K`), 1 for
    a number Target; and the Training sample size (`m_q`) when a quantile model was fitted."""
    sizes: dict[str, float] = dict.fromkeys(MODEL_FITS, 0)
    for fit in fits:
        sizes[f"{fit.row}_fits"] += 1
        if fit.row in QUANTILE_ROWS:
            sizes["m_q"] = fit.rows_used
    sizes["q"] = max(len(_terms_of(rows, names)) for names in rows.predictor_sets.values())
    sizes["K"] = max(1, len(rows.classes))
    return sizes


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


def run_summary_artifact(rows: list[RunSummaryRow], titles: dict[str, str], *,
                         estimate: pd.DataFrame | None = None,
                         drift_artifacts: Sequence[ArtifactData] = (),
                         model_artifacts: Sequence[ArtifactData] = (),
                         ) -> ArtifactData:
    """The `table:run-summary` Artifact: every line in `rows`, in order, each with its step's
    title from `titles`, by the step's name. Its caption says how long the steps took in all,
    beside the Run plan's estimate, `estimate`, its table (`run_plan.ESTIMATE_ARTIFACT_ID`),
    for a Workflow with a Run plan. `model_artifacts`, explore's models step's, say whether
    the guided search compared Predictor lists, whose rule the caption then points to, whether
    k-nearest neighbours compared its own, which is new and the caption then says, and which
    Targets the Target gate found only weak evidence for, which it names."""
    lines = [{"title": titles.get(row.step, row.step), **dataclasses.asdict(row)}
             for row in rows]
    table = pd.DataFrame(lines, columns=COLUMNS)
    confirmation = confirmation_predictors_read(drift_artifacts)
    if confirmation:
        table["confirmation_predictors_read_by_adversarial_validation"] = table["step"].eq(
            "unusual_rows_and_drift")
    read_note = CONFIRMATION_PREDICTORS_NOTE if confirmation else ""
    list_note = PREDICTOR_LIST_NOTE if predictor_lists_compared(model_artifacts) else ""
    if neighbour_lists_compared(model_artifacts):
        list_note = f"{list_note} {NEIGHBOUR_LISTS_CHANGE}"
    empty_calls = (' A row that says "no method calls recorded" has zero operations from '
                   'recorded calls.' if any(row.big_o == NO_CALLS_RECORDED for row in rows)
                   else "")
    weak = weak_evidence_text(model_artifacts)
    weak_note = f" {weak}" if weak else ""
    return ArtifactData(
        id=ARTIFACT_ID, kind="table",
        title="The Run summary: each step's times, memory and work",
        caption="One line for each piece of each step, and for each part inside a piece, "
                "in each sitting that ran it. A piece is named by its "
                "Target or Batch folder, or is \"all\" where the step ran once on everything. "
                "The sitting is the call of run.go() that ran the piece: a run cut short "
                "and carried on later keeps each sitting's lines, and a piece's line from a "
                "sitting before the latest that ran it is earlier. A line named \"<Target> · "
                "<what> <k>/<n>\" is a part inside a piece of its step: the kth of n parts "
                "of its work for that Target (in forecast, that measure), such as one "
                "model's fit, one stage of the search or the Segments for one class. Its "
                "piece's line already counts its time. A part can hold parts of its own. "
                "For example, the time for all models of a Target includes the time to "
                "read back a saved fit such as \"ols (full) read back\". Adding every line's "
                "seconds can count time more than once. A part shows its piece's memory "
                "peak so far and its piece's rows and columns. Times are in UTC, to the "
                "second; each Progress line the run printed starts with its line's end, in "
                "brackets, on the clock of the computer that ran it. The memory peak is the "
                "most memory Python had allocated while the piece ran, in MiB; a column read "
                "from the Clean dataset's files is mapped from the disk, not copied into "
                "Python's memory, so it isn't counted. The rows and columns are those of the "
                "dataset the piece read: its Clean dataset, or in prepare its Raw data. The "
                "stated cost is the step's big O, the Toolbox's own formula for its work, "
                "with each size's number filled in and each size the Toolbox couldn't read "
                "named as not known. The "
                "operations are what that formula comes to: a rough count, not measured, and "
                f"not counted where a size is not known.{empty_calls} "
                "Nothing here names the computer that ran it; the reference machine an "
                "estimate names is the one the Toolbox's shipped rates were measured on. "
                f"{_measured_sentence(rows, estimate)}{read_note}{list_note}{weak_note}",
        n=len(table), data=table)


def confirmation_predictors_read(artifacts: Sequence[ArtifactData]) -> bool:
    """Whether an adversarial comparison read Predictor values on Confirmation."""
    return any("confirmation" in artifact.data.get("adversarial parts", [])
               for artifact in artifacts if artifact.id.startswith(DRIFT_READ_ID))


def predictor_lists_compared(artifacts: Sequence[ArtifactData]) -> bool:
    """Whether a guided search compared another Predictor list with every Predictor."""
    return any("comparisons" in artifact.data for artifact in artifacts
               if artifact.id.startswith(SEARCH_PROFILE))


def neighbour_lists_compared(artifacts: Sequence[ArtifactData]) -> bool:
    """Whether k-nearest neighbours compared Predictor lists by its own scores in a search."""
    return any(NEIGHBOUR_LISTS in artifact.data for artifact in artifacts
               if artifact.id.startswith(SEARCH_PROFILE))


def _measured_sentence(lines: list[RunSummaryRow], estimate: pd.DataFrame | None) -> str:
    """The pieces' total elapsed time, as each piece's latest sitting ran it, what earlier
    sittings took besides, and the scope of the Run plan's estimate."""
    now = latest_piece_lines(lines, key=lambda line: (line.step, line.piece, line.sitting))
    now_seconds = sum(line.seconds for line in now)
    took = f"The steps took {time_text(now_seconds)} in all."
    earlier = sum(line.seconds for line in lines if not is_inner(line.piece)) - now_seconds
    if earlier > 0:
        took = (f"{took} Earlier sittings also spent {time_text(earlier)}, not in that "
                "total, on pieces a later sitting ran again.")
    if estimate is None:
        return took
    if estimate["operations"].sum() == 0:
        return (f"{took} The Run plan had no positive total of counted operations for a "
                "time estimate.")
    estimated = estimate_text(estimate)
    if estimated is None:
        return f"{took} The Run plan lacked rates for some or all counted steps."
    return f"{took} {_historical_estimate_sentence(now, estimate, estimated)}"


def _historical_estimate_sentence(rows: list[RunSummaryRow], estimate: pd.DataFrame,
                                  estimated: str) -> str:
    """How the historical rates estimate the plan's counted work, after which steps it left
    out."""
    said = estimate_opening(estimate)
    if "projected_work" in estimate:
        if estimated == CANT_ESTIMATE:
            return (f"The Run plan said it {CANT_ESTIMATE} because earlier rates "
                    "varied widely. Its estimates cover counted work only.")
        return (f"{said} {estimated} for counted work only. "
                "The measured time includes all work that ran.")
    if estimated == CANT_ESTIMATE:
        return (f"The Run plan said it {CANT_ESTIMATE}, as at each step's slowest "
                "seconds per operation in the earlier runs, the run would take more than "
                f"{number_text(MOST_RATE_SPREAD)} times as long as at each step's fastest.")
    counted = estimate.dropna(subset=["operations"])
    if len(counted) == len(estimate):
        return f"{said} {estimated}."
    counted_seconds = sum(row.seconds for row in rows if row.step in set(counted["step"]))
    return f"{said} {estimated}, and they took {time_text(counted_seconds)}."


def estimate_opening(estimate: pd.DataFrame) -> str:
    """How a sentence on what the Run plan estimated opens: first how many of its steps the
    `estimate` table counts, where it doesn't count them all, and that model fitting, most of
    an explore run's time, isn't among them, so the time never stands alone."""
    is_counted = estimate["operations"].notna()
    if is_counted.all():
        return "The Run plan estimated"
    models = ""
    if MODELS_STEP in set(estimate.loc[~is_counted, "step"]):
        models = ", and not the model steps, which take most of the time"
    return (f"The Run plan counted {number_text(int(is_counted.sum()))} of "
            f"{count_of(len(estimate), 'step')}{models}. For those it estimated")


def estimate_text(estimate: pd.DataFrame) -> str | None:
    """The time the Run plan's estimate table `estimate` (`run_plan.ESTIMATE_ARTIFACT_ID`)
    gives the run. Sum the steps' seconds at their median, lowest and highest rates.

    With rates from this Study's finished runs, return None if any counted step lacks a
    time and `CANT_ESTIMATE` if the highest total exceeds `MOST_RATE_SPREAD` times the
    lowest. Otherwise the estimate can read "about 25 minutes (15 to 40)".

    With shipped rates, use the counted steps they cover, however wide the spread, and
    return None if they cover none. Name the reference machine and say how many steps
    the rates cover if they cover only some. A range includes its unit, as in
    "about 3 hours on the reference machine (1 to 6 hours)".

    With either source, if the estimate passes these checks and even the highest total
    is under a minute, write "under a minute" without a range."""
    counted = estimate.dropna(subset=["operations"])
    if is_from_shipped_rates(estimate):
        return _shipped_estimate_text(counted)
    totals = counted[list(ESTIMATE_SECONDS)].sum(min_count=1, skipna=False)
    if totals.isna().any():
        return None
    middle, low, high = totals.tolist()
    if high > MOST_RATE_SPREAD * low:
        return CANT_ESTIMATE
    if high < SECONDS_IN_A_MINUTE:
        return "under a minute"
    unit = _unit_of(middle)
    return (f"about {time_text(middle, unit)} ({duration_text(low / unit, None)} to "
            f"{duration_text(high / unit, None)})")


def _shipped_estimate_text(counted: pd.DataFrame) -> str | None:
    """The time the shipped rates give the `counted` steps of a Run plan's estimate table,
    over the steps they have rates for: "about 3 hours on the reference machine (1 to 6
    hours)", adding "for the 2 of 9 steps the shipped rates cover" where they cover only some;
    None where they cover none. The range is the spread of the reference machine's own runs,
    which a first run has nothing narrower than, so it is stated however wide."""
    rated = counted.dropna(subset=list(ESTIMATE_SECONDS))
    if rated.empty:
        return None
    middle, low, high = rated[list(ESTIMATE_SECONDS)].sum().tolist()
    scope = ""
    if len(rated) < len(counted):
        scope = (f" for the {number_text(len(rated))} of {count_of(len(counted), 'step')} "
                 "the shipped rates cover")
    if high < SECONDS_IN_A_MINUTE:
        return f"under a minute on {REFERENCE_MACHINE}{scope}"
    unit = _unit_of(middle)
    # Its range names its unit, "(1 to 6 hours)", as a wide spread reads plainer so; the
    # Study's runs' range keeps the form its earlier Proposals had, "(15 to 40)".
    return (f"about {time_text(middle, unit)} on {REFERENCE_MACHINE} "
            f"({duration_text(low / unit, None)} to {time_text(high, unit)}){scope}")


def estimate_has_range(estimated: str) -> bool:
    """Whether the time from `estimate_text` includes a range to explain."""
    return estimated.startswith("about ")


def is_from_shipped_rates(estimate: pd.DataFrame) -> bool:
    """Whether the Run plan's `estimate` table's seconds use the rates the Toolbox ships,
    measured on the reference machine, as its `RATES_FROM` column says, not the Study's
    finished runs'."""
    return RATES_FROM in estimate and bool((estimate[RATES_FROM] == REFERENCE_MACHINE).any())


def time_text(seconds: float, unit: int | None = None) -> str:
    """`seconds` in hours, in minutes below an hour, or in seconds below a minute, unless
    `unit` (a key of `TIME_UNITS`) says which: "3 hours", "21 minutes", "40 seconds"."""
    unit = unit or _unit_of(seconds)
    return duration_text(seconds / unit, TIME_UNITS[unit])


def _unit_of(seconds: float) -> int:
    """The largest of `TIME_UNITS` a time of `seconds` reaches, seconds below a minute."""
    for unit in TIME_UNITS:
        if seconds >= unit:
            return unit
    return 1


@dataclass(frozen=True, kw_only=True)
class EarlierRun:
    folder: Path
    rates: dict[str, float]
    seconds: float


def shipped_rates(workflow: str) -> pd.DataFrame:
    """The rates the Toolbox ships for `workflow` (`RATES_FILE`): each step's seconds per
    Operation (the file holds seconds per million Operations), one row a step, in the
    `ESTIMATE_SECONDS` columns at the reference machine's median, lowest and highest; no row
    for a step it has no rate for."""
    shipped = json.loads((TOOLBOX_FOLDER / RATES_FILE).read_text(encoding="utf-8"))
    per_million = pd.DataFrame.from_dict(shipped["rates"].get(workflow, {}), orient="index",
                                         dtype=float)
    per_operation = per_million.rename(columns=SHIPPED_COLUMNS) / MILLION
    return per_operation.reindex(columns=list(ESTIMATE_SECONDS)).astype(float)


def earlier_rates(study_folder: Path, workflow: str, runs: int) -> list[EarlierRun]:
    """The seconds per operation of each step in each of the last `runs` finished runs of
    `workflow` in the Study `study_folder`, the latest at the end. A run has finished once its
    Run summary is in its Data packet, which the runner writes with its Report; the latest is
    the one whose first piece started last. A run's rates and seconds read each piece's
    latest line (`latest_of`), never an earlier sitting's or a line inside a piece. A step has
    no rate in a run where any of those lines counts no operations."""
    finished = []
    for run in runs_of(study_folder):
        if run.workflow != workflow:
            continue
        folder = study_folder / run.folder_name
        files = packet_files_of(ARTIFACT_ID, folder / PACKET_FOLDER)
        if not files:
            continue
        with files[0].open(encoding="utf-8", newline="") as handle:
            lines = list(csv.DictReader(handle))
        lines = latest_piece_lines(lines, key=packet_line_key)
        if lines:
            finished.append((min(line["start"] for line in lines), folder, lines))
    finished.sort(key=lambda run: run[0])
    history = []
    for _, folder, lines in finished[-runs:]:
        seconds = sum(float(line["seconds"]) for line in lines)
        history.append(EarlierRun(folder=folder, rates=_rates_of(lines), seconds=seconds))
    return history


def _rates_of(lines: list[dict[str, str]]) -> dict[str, float]:
    """Each step's seconds per operation over its lines `lines`, as a written Run summary
    holds them, its seconds and operations summed over its pieces; none for a step with a
    line that counts no operations (its `operations` empty)."""
    seconds: dict[str, float] = {}
    operations: dict[str, float] = {}
    for line in lines:
        step = line["step"]
        seconds[step] = seconds.get(step, 0) + float(line["seconds"])
        counted = float(line["operations"]) if line["operations"] else math.nan
        operations[step] = operations.get(step, 0) + counted
    return {step: seconds[step] / operations[step] for step in seconds
            if operations[step] > 0}


COMPONENTS = ("analysis", "graphs", "assembly", "verification")


@dataclass(frozen=True, kw_only=True)
class ComponentComparison:
    name: str
    workload: str
    ratios: dict[str, float]
    ranges: dict[str, tuple[float, float]]
    reason: str
    total_ratio: float | None = None
    total_range: tuple[float, float] | None = None


def _elapsed(intervals: dict[str, tuple[float, float]]) -> float:
    """Union of measured intervals, excluding both idle gaps and duplicate time."""
    end = -math.inf
    seconds = 0.0
    for start, stop in sorted(intervals[key] for key in COMPONENTS):
        seconds += max(0, stop - max(start, end))
        end = max(stop, end)
    return seconds


def _ratios(key: str, duration: float, samples: list[dict[str, tuple[float, float]]]
            ) -> list[float]:
    values = []
    for sample in samples:
        if key in sample:
            left, right = sample[key]
            ratio = (right - left) / duration
            if math.isfinite(ratio) and ratio >= 0:
                values.append(ratio)
    return values


def compare_components(*, baseline: dict[str, tuple[float, float]], name: str,
                       workload: str, samples: list[dict[str, tuple[float, float]]]
                       ) -> ComponentComparison:
    """Compare like workloads, retaining each component with usable measurements."""
    ratios = {}
    ranges = {}
    reason = ""
    if not name or not workload:
        reason = "No earlier run or dataset size to compare with."
    elif not samples:
        reason = "No comparable samples."
    if reason:
        return ComponentComparison(name=name, workload=workload, ratios={}, ranges={},
                                   reason=reason)
    complete = []
    for key in COMPONENTS:
        start, end = baseline.get(key, (0, 0))
        if not math.isfinite(end - start) or end <= start:
            continue
        values = _ratios(key, end - start, samples)
        if values:
            ratios[key] = median(values)
            ranges[key] = min(values), max(values)
        if len(values) == len(samples):
            complete.append(key)
    missing = [key for key in COMPONENTS if key not in complete]
    if missing:
        return ComponentComparison(name=name, workload=workload, ratios=ratios, ranges=ranges,
                                   reason=f"Incomplete timing for {', '.join(missing)}.")
    seconds = _elapsed(baseline)
    totals = [_elapsed(sample) / seconds for sample in samples]
    return ComponentComparison(name=name, workload=workload, ratios=ratios, ranges=ranges,
                               total_ratio=median(totals), reason="",
                               total_range=(min(totals), max(totals)))


def workload_key(content: dict[str, object], rows: int, columns: int) -> str:
    """Match analytical answers, ignoring Decision bookkeeping and plan approval."""
    settings = {k: v for k, v in content.items() if k not in ("proposals", "decisions")}
    settings["decisions"] = {
        key: (decision["answer"], decision.get("new_value"), decision.get("stale", False))
        for key, decision in content.get("decisions", {}).items() if key != RUN_PLAN_ID}
    payload = json.dumps([toolbox_version(), settings, rows, columns], sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def _serial_times(run: EarlierRun, metrics: dict[str, object]
                  ) -> dict[str, tuple[float, float]]:
    """The runner completes analysis before drawings, assembly and verification."""
    times = {}
    start = 0.0
    durations = (run.seconds, metrics.get("graph_seconds"), metrics.get("assembly_seconds"),
                 metrics.get("verification_seconds"))
    for name, duration in zip(COMPONENTS, durations):
        if duration is not None and duration > 0:
            times[name] = (start, start + duration)
            start += duration
    return times


def _multiple(value: float, bounds: tuple[float, float]) -> str:
    return (f"{number_text(value)}× (observed {number_text(bounds[0])} to "
            f"{number_text(bounds[1])}×)")


def component_estimate(measured: list[tuple[EarlierRun, dict[str, object]]],
                       content: dict[str, object], workflow: str, sizes: dict[str, float]
                       ) -> str:
    """Predict a repeat only from measured runs at the same settings and sizes: `measured`
    pairs each earlier run with its published Report's metrics, empty before publication."""
    rows, columns = int(sizes.get("n", 0)), int(sizes.get("c", 0))
    workload = f"{workflow}, {count_of(rows, 'row')} and {count_of(columns, 'column')}"
    key = workload_key(content, rows, columns)
    matches = []
    selection = None
    for run, metrics in reversed(measured):
        if metrics.get("workload") == key and not metrics.get("incremental"):
            keys = metrics.get("topic_keys"), metrics.get("graph_keys")
            if selection is None:
                selection = keys
            if keys == selection:
                matches.append((run.folder.name, _serial_times(run, metrics)))
    if len(matches) < 2:
        return (f"For {workload}, comparing analysis, graphs, assembly and verification "
                "with earlier runs would need a baseline run and another measured run "
                "with matching settings; the Run plan's time estimate doesn't depend on that "
                "comparison. ")
    name, baseline = matches[0]
    comparison = compare_components(baseline=baseline, name=name, workload=workload,
                                    samples=[times for _, times in matches[1:]])
    parts = []
    for label in COMPONENTS:
        value = comparison.ratios.get(label)
        text = "unmeasured" if value is None else _multiple(value, comparison.ranges[label])
        if value is not None:
            start, stop = baseline[label]
            text = f"{text} of {time_text(stop - start)}"
        parts.append(f"{label} {text}")
    if comparison.total_ratio is not None:
        seconds = _elapsed(baseline)
        ratio = _multiple(comparison.total_ratio, comparison.total_range)
        estimate = time_text(seconds * comparison.total_ratio)
        parts.append(f"whole Workflow {ratio} of {time_text(seconds)}, about {estimate}")
    else:
        parts.append(f"no Workflow total. {comparison.reason.rstrip('.')}")
    return (f"Expected time for {workload} relative to {name} at matching settings, "
            f"using the median of earlier measurements, {', '.join(parts)}. ")


def software_versions() -> list[tuple[str, str]]:
    """The software that ran: the Toolbox, Python and each library, each with its version
    ("not found" for a library whose version can't be read), then the matrix library they
    compute with, the processor code it chose and its threads (`_matrix_libraries`), and the
    system. It names no user, path or computer."""
    versions = [("The Toolbox", toolbox_version()), ("Python", platform.python_version())]
    for library in LIBRARIES:
        try:
            version = importlib.metadata.version(library)
        except importlib.metadata.PackageNotFoundError:
            version = VERSION_NOT_FOUND
        versions.append((library, version))
    system = f"{platform.system()} {platform.release()} {platform.machine()}"
    return [*versions, *_matrix_libraries(), ("System", system)]


def _matrix_libraries() -> list[tuple[str, str]]:
    """The matrix library numpy and scipy compute with, the processor code it chose and its
    threads. Each of the two can load its own, so every different value is named. A value is
    "not known" where threadpoolctl isn't installed or doesn't give it."""
    try:
        from threadpoolctl import threadpool_info
    except ImportError:
        matrix_libraries = []
    else:
        # Its other fields include each library's file, whose path can hold a user's name.
        # In one order, since threadpoolctl's own can differ from one call to the next.
        matrix_libraries = sorted(
            (each for each in threadpool_info() if each["user_api"] == "blas"),
            key=lambda each: (each["internal_api"] or "", each["version"] or ""))
    values_by_name = {
        "Matrix library": [" ".join(filter(None, (each["internal_api"], each["version"])))
                           for each in matrix_libraries],
        "Processor code": [each.get("architecture") for each in matrix_libraries],
        "Threads": [str(each["num_threads"]) for each in matrix_libraries]}
    versions = []
    for name, values in values_by_name.items():
        different = list(dict.fromkeys(value for value in values if value))
        versions.append((name, ", ".join(different) if different else NOT_KNOWN))
    return versions


def requirements_text(versions: dict[str, str]) -> str:
    """A pip requirements file that pins each library at its version in `versions`
    (`software_versions`, by name), leaving out one whose version wasn't found."""
    pins = "".join(f"{library}=={versions[library]}\n" for library in LIBRARIES
                   if versions[library] != VERSION_NOT_FOUND)
    return ("# The five libraries the Toolbox imports, at the versions of the run's last "
            f"sitting that ran a step,\n# with Python {versions['Python']}. Another version "
            "can change the last digits of a result.\n"
            "# To install them where packages can be downloaded, make a new environment with "
            "that Python and run in it:\n"
            f"# pip install -r {REQUIREMENTS_FILE}\n{pins}")
