"""The functions a Replay script is built from, kept here as ordinary code so they can be read
and tested. `replay_script.write_script` copies the text of those a script needs into the
functions file beside it, with all they read in turn: a constant, an import, and a function or
class of another Toolbox module. So where the Toolbox fits a model by code of its own, a
function here calls that code, and the functions file holds it letter for letter, never a second
version of it. Nothing in the Toolbox calls
these functions to make a result.

A name here is never one another Toolbox module gives to something else, since a functions file
holds both under their own names.

A script hands these on from step to step:

- `split`, each row's place in the Raw data (`source`, `row`), its `part` of the Split (0
  Training, 1 Validation, 2 Confirmation, -1 none), whether it was `left_out`, whether the model
  read it (`is_read`), whether the baseline did (`is_read_by_baseline`), and its `weight`, or
  None where the Split has no weights;
- `columns`, each cleaned column by name, one row for each row of `split`;
- `differences`, a sentence for each thing that differs from the run;
- `rows`, `model` and `scores`, each under the function that returns it.

These are plain dicts, not the Toolbox's records, so the reader of a script goes through its
steps in order with no class to look up first.

A step that can't go on raises a ValueError whose message is one plain sentence; the script
prints it last.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import zipfile
from collections.abc import Callable, Iterator
from functools import partial
from importlib import metadata
from itertools import islice
from pathlib import Path
from platform import python_version

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import special
from sklearn import config_context
from sklearn.discriminant_analysis import (LinearDiscriminantAnalysis,
                                           QuadraticDiscriminantAnalysis)
from sklearn.ensemble import (HistGradientBoostingClassifier, HistGradientBoostingRegressor,
                              RandomForestClassifier, RandomForestRegressor)
from sklearn.linear_model import ElasticNetCV
from sklearn.model_selection import GroupKFold
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from statsmodels.duration.hazard_regression import PHReg

from .augmentation import Oversampling, _extra_by_class, _increased_fit_of
from .cache import stated_sample
from .reduction import (NEIGHBOUR_SAMPLE_ROWS, _batch_rows_of, _Blocks, _design_block,
                        _intrinsic_dimension_of, _neighbour_levels_of, _neighbour_weights_of,
                        _number_scale_of, _Predictor, _scores_of)
from .segments import _resampled_aucs_of, p90_miss_of
from .streamed_fits import (_chunk_rows_of, _irls_solution, _least_squares_triangle,
                            _merged_triangle, _solution_of, _terms_of,
                            independent_generated_terms)
from .suite_models import (COX_ITERATIONS, ELASTIC_NET_ITERATIONS, KNN_WORKING_MEGABYTES,
                           MOST_ITERATIONS, ORDERED_LOGIT_ITERATIONS, _calibrated_linear_svm,
                           _cox_terms_of, _huber_fit, _kernel_columns_fitted_on,
                           _level_ranks_of, _linear_svr, _log_losses_of, _OrderedLogit,
                           _pooled_predictors_of, complete_follow_up_of, least_loss_line_of)
from .suite_transforms import smeared_means
from .survival import _harrell_c, durations_of

# --- What differs from the run ----------------------------------------------------------------


def tell(differences: list[str], sentence: str) -> None:
    """Print a difference from the run, and keep it for the verdict."""
    differences.append(sentence)
    print(f"Differs from the run: {sentence}")


def version_differences_of(versions: dict[str, str], packages: list[str]) -> list[str]:
    """A sentence for Python and each of `packages` whose version isn't the one in `versions`,
    the run's."""
    installed = {"Python": python_version()}
    installed |= {package: metadata.version(package) for package in packages}
    return [f"{name} is {found} here and was {versions.get(name, 'not known')} in the run."
            for name, found in installed.items() if found != versions.get(name)]


# --- Reading and cleaning the data ------------------------------------------------------------


def csv_blocks_of(handle: io.BufferedIOBase, file_name: str, names: list[str]
                  ) -> Iterator[dict[str, np.ndarray]]:
    """The columns `names` of an opened CSV file, every value as its text, 20,000 rows at a
    time so a large file isn't held whole. Blank lines aren't rows."""
    csv.field_size_limit(2**31 - 1)
    with io.TextIOWrapper(handle, encoding="utf-8-sig", newline="") as text:
        lines = (line for line in csv.reader(text)
                 if line and not (len(line) == 1 and line[0].isspace()))
        for header in islice(lines, 1):
            absent = [name for name in names if name not in header]
            if absent:
                raise ValueError(f'The file {file_name} has no column named "{absent[0]}", '
                                 "which this script needs.")
            places = {name: header.index(name) for name in names}
            block = list(islice(lines, 20_000))
            while block:
                read = {}
                for name, place in places.items():
                    read[name] = np.array([line[place] if place < len(line) else ""
                                           for line in block], dtype=object)
                yield read
                block = list(islice(lines, 20_000))


def name_order_of(name: str) -> list[str | int]:
    """What a file's name sorts by: orders-10.csv comes after orders-9.csv."""
    return [int(piece) if piece.isdigit() else piece for piece in re.split(r"(\d+)", name)]


def raw_blocks_of(path: Path, names: list[str]) -> Iterator[dict[str, np.ndarray]]:
    """`csv_blocks_of` a Raw data file: a CSV file, or each CSV file in a zip, in name order."""
    try:
        if path.suffix.lower() != ".zip":
            with path.open("rb") as handle:
                yield from csv_blocks_of(handle, path.name, names)
            return
        with zipfile.ZipFile(path) as archive:
            # A Mac adds the folder __MACOSX, which holds no data.
            members = [name for name in archive.namelist()
                       if name.lower().endswith(".csv") and not name.startswith("__MACOSX/")]
            for name in sorted(members, key=name_order_of):
                with archive.open(name) as handle:
                    yield from csv_blocks_of(handle, name, names)
    except (UnicodeDecodeError, csv.Error, zipfile.BadZipFile):
        raise ValueError(f"{path.name} can't be read as the CSV data it was in the run.")


def read_split(path: Path, *, sources: list[str], clean_dataset: str | None, left_out: bool,
               weighted: bool, read_by: str, baseline_read_by: str
               ) -> dict[str, np.ndarray | None]:
    """Read each row's place in the Raw data and its part of the Split from the Data packet's
    file at `path`. `clean_dataset` picks one dataset's rows where the file holds several.
    `read_by` is the file's column of the rows the run fitted this model on or scored it on, and
    `baseline_read_by` that of the baseline it is measured against."""
    if not path.is_file():
        raise ValueError(f"{path.name} isn't in the Data packet, so this script can't tell "
                         "which rows the model was fitted on.")
    names = list(dict.fromkeys(["source", "row", "part", read_by, baseline_read_by]))
    if clean_dataset is not None:
        names.append("clean_dataset")
    if left_out:
        names.append("left_out")
    if weighted:
        names.append("weight")
    parts = pd.Index(["training", "validation", "confirmation"])
    found = {name: [] for name in names}
    with path.open("rb") as handle:
        for block in csv_blocks_of(handle, path.name, names):
            if clean_dataset is not None:
                own = block["clean_dataset"] == clean_dataset
                block = {name: values[own] for name, values in block.items()}
            found["source"].append(pd.Index(sources).get_indexer(block["source"]))
            found["row"].append(block["row"].astype(np.int64))
            found["part"].append(parts.get_indexer(block["part"]))
            for name in {"left_out", read_by, baseline_read_by}.intersection(names):
                found[name].append(block[name] == "True")
            if weighted:
                found["weight"].append(block["weight"].astype(np.float64))
    split = {name: np.concatenate(blocks) for name, blocks in found.items() if blocks}
    if not split:
        raise ValueError(f"{path.name} has no row of the data this model was fitted on.")
    split |= {"is_read": split[read_by], "is_read_by_baseline": split[baseline_read_by]}
    split.setdefault("left_out", np.zeros(len(split["row"]), dtype=bool))
    split.setdefault("weight", None)
    return split


def typed_values_of(text: np.ndarray, column: dict[str, object], codes: dict[str, int]
                    ) -> np.ndarray:
    """A column's text cleaned as the run cleaned it: a number, a date, or its level's place in
    `codes`, which gains each new level of a category as it first appears. Text that can't be
    read as the column's type is missing (NaN, NaT or -1). Each different text is read once."""
    places, different = pd.factorize(text)
    kind = column["type"]
    empty = {"", "NULL", *column.get("missing", [])}
    texts = pd.Series(different, dtype=object)
    present = ~(texts.isin(list(empty)) | texts.str.isspace().astype(bool)).to_numpy()
    if kind in ("numeric", "integer"):
        # Take out the marks around a number, such as $ and the comma in 1,200.
        marks = "|".join(re.escape(mark) for mark in column.get("strip", []))
        if marks:
            texts = texts.str.replace(marks, "", regex=True)
        present &= pd.to_numeric(texts, errors="coerce").notna().to_numpy()
        values = np.full(len(different), np.nan)
        values[present] = texts.to_numpy()[present].astype(np.float64)
        values[~np.isfinite(values)] = np.nan
        if kind == "integer":
            values[(values != np.floor(values)) | (np.abs(values) > 2**53 - 1)] = np.nan
    elif kind in ("date", "timestamp"):
        dates = pd.to_datetime(np.where(present, different, None), errors="coerce", utc=True,
                               format=column.get("format", "ISO8601"))
        values = dates.tz_convert(None).to_numpy(dtype="datetime64[s]")
    else:
        values = np.full(len(different), -1)
        for place in np.flatnonzero(present):
            level = different[place]
            if kind == "boolean":
                level = level.strip().lower()
            elif kind != "ordinal":
                codes.setdefault(level, len(codes))
            values[place] = codes.get(level, -1)
    return values[places]


def starting_codes_of(column: dict[str, object]) -> dict[str, int]:
    """The levels a column has before any row is read, each with its place: the words for no
    and yes, or an ordered category's levels in their order."""
    if column["type"] == "boolean":
        return (dict.fromkeys(("false", "no", "n", "f", "0"), 0)
                | dict.fromkeys(("true", "yes", "y", "t", "1"), 1))
    return {level: place for place, level in enumerate(column.get("order", []))}


def finished_column_of(values: np.ndarray, column: dict[str, object], levels: list[str]
                       ) -> pd.Series:
    """A cleaned column: numbers and dates as they are, places as a category of `levels`."""
    if values.dtype.kind in "fM":
        return pd.Series(values)
    if column["type"] == "boolean":
        levels = [False, True]
    return pd.Series(pd.Categorical.from_codes(values, levels,
                                               ordered=column["type"] == "ordinal"))


def cleaned_raw_columns(study: Path, split: dict[str, np.ndarray],
                        sources: dict[str, dict[str, str]],
                        columns: dict[str, dict[str, object]]) -> dict[str, pd.Series]:
    """Each of `columns` read from the Raw data and cleaned, for the rows of `split`. A row the
    Raw data no longer holds is missing throughout."""
    starts = {"numeric": np.nan, "integer": np.nan, "date": np.datetime64("NaT", "s"),
              "timestamp": np.datetime64("NaT", "s")}
    values = {name: np.full(len(split["row"]), starts.get(column["type"], -1))
              for name, column in columns.items()}
    codes = {name: starting_codes_of(column) for name, column in columns.items()}
    for source, files in enumerate(sources.values()):
        rows = np.flatnonzero(split["source"] == source)
        numbers = split["row"][rows]
        first = 0
        for file in files:
            for block in raw_blocks_of(study / file, list(columns)):
                count = len(block[list(columns)[0]])
                low, high = np.searchsorted(numbers, [first, first + count])
                for name, column in columns.items():
                    text = block[name][numbers[low:high] - first]
                    values[name][rows[low:high]] = typed_values_of(text, column, codes[name])
                first += count
    return {name: finished_column_of(values[name], column, list(codes[name]))
            for name, column in columns.items()}


def clean_dataset_columns(folder: Path, columns: dict[str, dict[str, object]], rows: int
                          ) -> dict[str, pd.Series]:
    """Each of `columns` as the run's Clean dataset in `folder` holds it, already cleaned, for
    its `rows` rows."""
    found = {}
    try:
        listed = json.loads((folder / "columns.json").read_text(encoding="utf-8"))["columns"]
        files = {entry["name"]: entry["file"] for entry in listed}
        for name, column in columns.items():
            values = np.load(folder / f"{files[name]}.npy", allow_pickle=False)
            levels = []
            if values.dtype.kind not in "fM":
                levels_file = folder / f"{files[name]}.levels.json"
                levels = json.loads(levels_file.read_text(encoding="utf-8"))
            found[name] = finished_column_of(values, column, levels)
        is_whole = all(len(column) == rows for column in found.values())
    except (OSError, EOFError, KeyError, ValueError):
        is_whole = False
    if not is_whole:
        raise ValueError(f"The Clean dataset {folder.name} isn't as the run left it, so this "
                         "script has no data to work from.")
    return found


def raw_differences_of(study: Path, sources: dict[str, dict[str, str]]) -> list[str]:
    """A sentence for each Raw data file that has changed since the run, and each CSV file
    added to a folder of them. `sources` holds each file's SHA-256 hash, a fingerprint that
    changes if one byte does."""
    sentences = []
    for source, files in sources.items():
        for file, published in files.items():
            if (study / file).is_file():
                with (study / file).open("rb") as handle:
                    if hashlib.file_digest(handle, "sha256").hexdigest() != published:
                        sentences.append(f"{file} has changed since the run read it.")
        for path in sorted((study / source).glob("*")):
            file = f"{source}/{path.name}"
            if path.suffix.lower() == ".csv" and file not in files:
                sentences.append(f"{file} wasn't there when the run read {source}, so this "
                                 "script leaves it out.")
    return sentences


def read_columns(study: Path, split: dict[str, np.ndarray], differences: list[str], *,
                 sources: dict[str, dict[str, str]], clean_dataset: str,
                 columns: dict[str, dict[str, object]]) -> dict[str, pd.Series]:
    """Read and clean `columns` from the Raw data, and name each file that isn't as the run
    read it, by its hash in `sources`. Where a file isn't found, start from the Clean dataset
    instead."""
    changed = raw_differences_of(study, sources)
    for sentence in changed:
        tell(differences, sentence)
    listed = []
    for files in sources.values():
        listed += files
    absent = ", ".join(file for file in listed if not (study / file).is_file())
    if absent:
        if not (study / clean_dataset).is_dir():
            raise ValueError(f"This script looked in the folder {study.resolve()} for "
                             f"{absent}, or else the Clean dataset {clean_dataset}, and they "
                             "were not found there. If the Study is somewhere else, run the "
                             "script again with the Study's folder after its name, in quotes.")
        tell(differences, f"{absent} was not found in the Study's folder, so this starts from "
                          f"the Clean dataset {clean_dataset} and the cleaning wasn't checked.")
        return clean_dataset_columns(study / clean_dataset, columns, len(split["row"]))
    if not changed:
        print("Each Raw data file is the one the run read.")
    return cleaned_raw_columns(study, split, sources, columns)


# --- Making the features ----------------------------------------------------------------------


def add_day_of_week(columns: dict[str, pd.Series], *, name: str, source: str) -> None:
    """Add the day of the week of the date `source`, as a category from Monday to Sunday."""
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    columns[name] = pd.Series(pd.Categorical(columns[source].dt.day_name(), categories=days))


def add_date_part(columns: dict[str, pd.Series], *, name: str, source: str, part: str) -> None:
    """Add one `part` of the date `source` as a number, missing where the date is."""
    dates = columns[source].dt
    if part == "month":
        values = dates.month
    elif part == "quarter":
        values = dates.quarter
    elif part == "week of year":
        values = dates.isocalendar().week
    else:
        values = dates.dayofweek >= 5
    numbers = pd.Series(values).astype("Float64").to_numpy(dtype=np.float64, na_value=np.nan)
    columns[name] = pd.Series(np.where(columns[source].isna(), np.nan, numbers))


def add_level_counts(columns: dict[str, pd.Series], split: dict[str, np.ndarray], *, name: str,
                     source: str) -> None:
    """Add how many Training rows hold each row's level of `source`. Missing counts as a level
    of its own."""
    levels = columns[source].cat.codes.to_numpy() + 1
    training = (split["part"] == 0) & ~split["left_out"]
    columns[name] = pd.Series(np.bincount(levels[training], minlength=levels.max() + 1)[levels]
                              .astype(np.float64))


def add_ordered_codes(columns: dict[str, pd.Series], *, name: str, source: str) -> None:
    """Add each row's place in the order of the levels of `source`, from 0, and -1 for
    missing."""
    columns[name] = pd.Series(columns[source].cat.codes.to_numpy(dtype=np.float64))


def add_threshold(columns: dict[str, pd.Series], *, name: str, source: str, level: str) -> None:
    """Add 1 where the ordered category `source` is at `level` or above it, and 0 below."""
    codes = columns[source].cat.codes.to_numpy()
    above = codes >= columns[source].cat.categories.get_loc(level)
    columns[name] = pd.Series(np.where(codes < 0, np.nan, above))


def add_quantile_bins(columns: dict[str, pd.Series], split: dict[str, np.ndarray], *, name: str,
                      source: str, bins: int) -> None:
    """Add which of `bins` equally filled ranges each number of `source` falls in. The ranges
    are cut on Training rows."""
    values = columns[source].to_numpy()
    training = (split["part"] == 0) & ~split["left_out"] & ~np.isnan(values)
    if not training.any():
        raise ValueError(f"{source} has no value on any Training row, so {name} can't be made.")
    edges = np.quantile(values[training], np.linspace(0, 1, bins + 1))
    codes = np.searchsorted(edges[1:-1], values, side="right")
    columns[name] = pd.Series(pd.Categorical.from_codes(
        np.where(np.isnan(values), -1, codes), [str(number) for number in range(bins)],
        ordered=True))


# --- The rows the model reads -----------------------------------------------------------------


def with_missing_level(column: pd.Series, training: np.ndarray) -> pd.Series:
    """A category with its missing values as a level of their own, where a Training row holds
    one."""
    codes = column.cat.codes.to_numpy()
    if not (codes[training] < 0).any():
        return column
    levels = [*column.cat.categories, "(missing)"]
    return pd.Series(pd.Categorical.from_codes(np.where(codes < 0, len(levels) - 1, codes),
                                               levels))


def prepare_rows(columns: dict[str, pd.Series], split: dict[str, np.ndarray], *, target: str,
                 target_type: str, unit: str | None, predictors: list[str],
                 unpooled: list[str], features: bool) -> dict[str, object]:
    """The rows and columns the model reads:

    - `target`, each row's number, or its class's place in `classes`, and `target_type`;
    - `part`, its part of the Split, or -1 for a row the run left out of this model;
    - `is_read_by_baseline`, whether it is a Training row the baseline read;
    - `units`, its Unit (`unit`, what a row is about, such as one order), and its `weight`;
    - `predictors`, each one's numbers, a category's as places in its `levels`, after the
      levels that few Training rows hold are pooled into one.

    A row whose own cell is missing here, as in a changed Raw data file, is left out too.
    `unpooled` are categories that keep every level, and `features` says whether the run made
    any Predictor, which changes how its models number the levels."""
    values, classes = columns[target], []
    if isinstance(values.dtype, pd.CategoricalDtype):
        classes = [str(level) for level in values.cat.categories]
        if target_type == "boolean":
            classes = ["no", "yes"]
        values = values.cat.codes.where(values.notna(), np.nan)
    values = values.to_numpy(dtype=np.float64)
    present = ~np.isnan(values)
    units = np.arange(len(values))
    if unit is not None:
        present &= columns[unit].notna().to_numpy()
        units = columns[unit].to_numpy()
        if isinstance(columns[unit].dtype, pd.CategoricalDtype):
            units = columns[unit].cat.codes.to_numpy()
    training = present & ~split["left_out"] & (split["part"] == 0)
    complete = present & split["is_read"]
    read = {}
    for name in predictors:
        read[name] = columns[name]
        if isinstance(read[name].dtype, pd.CategoricalDtype):
            read[name] = with_missing_level(read[name], training)
        complete = complete & read[name].notna().to_numpy()
    part = np.where(complete, split["part"], -1)
    if not (part == 0).any():
        raise ValueError("No Training row holds a value in every column the model needs.")
    numbers, levels, _ = _pooled_predictors_of(read, predictors, part == 0,
                                               frozenset(unpooled), keep_missing=features)
    return {"target": values, "target_type": target_type, "classes": classes, "part": part,
            "is_read_by_baseline": (present & split["is_read_by_baseline"]
                                    & (split["part"] == 0)),
            "units": units, "weight": split["weight"], "predictors": numbers, "levels": levels}


def rows_drawn_from(at: np.ndarray, most_rows: int, seed: int) -> np.ndarray:
    """The rows `at`, or `most_rows` of them drawn at random with `seed` where there are
    more, in their order."""
    return at[stated_sample(len(at), most_rows, seed).rows]


def fitted_rows_of(rows: dict[str, object], sample_rows: int, seed: int) -> np.ndarray:
    """The Training rows a fit reads: all of them, or `sample_rows` drawn with `seed` where the
    run had more. Rows made up to balance the classes aren't counted as the run's."""
    at = np.flatnonzero(rows["part"] == 0)
    if len(at) - rows.get("made_up", 0) <= sample_rows:
        return at
    return rows_drawn_from(at, sample_rows, seed)


def balance_classes(rows: dict[str, object], *, predictors: list[str], method: str,
                    neighbours: int, seed: int, working_bytes: int) -> dict[str, object]:
    """`rows` with Training rows added until each class has as many as the largest. By
    "random_oversampling" each added row is a copy of one of its class, drawn at random. By
    SMOTE it lies between one and one of its `neighbours` nearest of the class, and takes the
    category most of those neighbours hold."""
    at = np.flatnonzero(rows["part"] == 0)
    target = rows["target"][at]
    classes, codes, counts = np.unique(target, return_inverse=True, return_counts=True)
    extra = _extra_by_class(counts, 1.0)
    if not extra.any():
        return rows
    categories, nearest = [], None
    if method != "random_oversampling":
        categories = [place for place, name in enumerate(predictors) if name in rows["levels"]]
        nearest = min(neighbours, int(counts.min()) - 1)
    table = np.column_stack([rows["predictors"][name][at].astype(np.float64)
                             for name in predictors])
    balanced = _increased_fit_of(
        table, target, None, classes, codes, extra, categories, nearest,
        Oversampling(ratio=1.0, neighbours=nearest, category_ties="random"),
        np.random.default_rng(seed), working_bytes)
    added = int(extra.sum())
    longer = {}
    for place, name in enumerate(predictors):
        values = rows["predictors"][name]
        longer[name] = np.concatenate([
            values, balanced.predictors[balanced.synthetic, place].astype(values.dtype)])
    # Only the fit reads the added rows. They are in no part that is scored.
    fitted = rows | {"target": np.concatenate([rows["target"],
                                               balanced.target[balanced.synthetic]]),
                     "part": np.append(rows["part"], np.zeros(added, dtype=int)),
                     "is_read_by_baseline": np.append(rows["is_read_by_baseline"],
                                                      np.zeros(added, dtype=bool)),
                     "units": np.append(rows["units"], np.arange(added)),
                     "predictors": longer, "made_up": added}
    if rows["weight"] is not None:
        fitted["weight"] = np.append(rows["weight"], np.ones(added))
    return fitted


# --- What a fit reads, and its predictions ----------------------------------------------------


def design_table_of(rows: dict[str, object], predictors: list[str], at: np.ndarray
                    ) -> np.ndarray:
    """The Predictors at the rows `at` as a straight line reads them: a constant 1, each number
    as it is, and for each category one column of 0 and 1 for each level but its first."""
    table = [np.ones(len(at))]
    for name in predictors:
        values = rows["predictors"][name][at]
        if name in rows["levels"]:
            table += [(values == code).astype(np.float64)
                      for code in range(1, len(rows["levels"][name]))]
        else:
            table.append(values)
    return np.column_stack(table).astype(np.float64)


def tree_table_of(rows: dict[str, object], predictors: list[str], ranks: dict[str, np.ndarray],
                  at: np.ndarray) -> np.ndarray:
    """The Predictors at the rows `at`, one column each: a number as it is, a category as its
    level's place, or its rank where `ranks` gives one."""
    table = []
    for name in predictors:
        values = rows["predictors"][name][at]
        table.append(ranks[name][values] if name in ranks else values)
    return np.column_stack(table).astype(np.float64)


def independent_design_of(rows: dict[str, object], predictors: list[str],
                          made_predictors: list[str], at: np.ndarray
                          ) -> tuple[np.ndarray, list[int]]:
    """`design_table_of` for a fit, and the places of the columns it keeps. A column of a
    Predictor the run made (`made_predictors`) that only repeats a mix of the others is left
    out, since no fit could tell them apart."""
    design = design_table_of(rows, predictors, at)
    kept = independent_generated_terms(np.linalg.qr(design, mode="r"), predictors,
                                       rows["levels"], frozenset(made_predictors))
    if kept is None:
        return design, list(range(design.shape[1]))
    return design[:, kept], kept


def every_coefficient_of(coefficients: np.ndarray, kept: list[int], count: int) -> np.ndarray:
    """The coefficients of all `count` columns, 0 for one the fit left out."""
    every = np.zeros((count, *coefficients.shape[1:]))
    every[kept] = coefficients
    return every


def predicted_rows_of(rows: dict[str, object], predict: Callable[[np.ndarray], np.ndarray],
                      at_once: int = 100_000) -> np.ndarray:
    """What `predict` gives for each Validation and Confirmation row, `at_once` rows at a time,
    and NaN for every other: a number, the chance of yes, or a chance for each class."""
    shape = [len(rows["part"])]
    if rows["target_type"] in ("categorical", "ordinal"):
        shape.append(len(rows["classes"]))
    predictions = np.full(shape, np.nan)
    for part in (1, 2):
        scored = np.flatnonzero(rows["part"] == part)
        for first in range(0, len(scored), at_once):
            at = scored[first:first + at_once]
            predictions[at] = predict(at)
    return predictions


def library_predictions_of(estimator: object, rows: dict[str, object], table: np.ndarray
                           ) -> np.ndarray:
    """What scikit-learn's fitted `estimator` predicts for the rows of `table`: a number, the
    chance of yes, or each class's chance, 0 for a class it never saw."""
    if not rows["classes"]:
        return estimator.predict(table)
    chances = np.zeros((len(table), len(rows["classes"])))
    chances[:, estimator.classes_.astype(int)] = estimator.predict_proba(table)
    if rows["target_type"] == "boolean":
        return chances[:, 1]
    return chances


# --- The baseline -----------------------------------------------------------------------------


def fit_constant(rows: dict[str, object]) -> np.ndarray:
    """The baseline's one answer for every row: the Training rows' median, or each class's
    share of them."""
    target = rows["target"][rows["is_read_by_baseline"]]
    if not rows["classes"]:
        return np.array([np.median(target)])
    return np.bincount(target.astype(int), minlength=len(rows["classes"])) / len(target)


def predict_constant(model: np.ndarray, rows: dict[str, object]) -> np.ndarray:
    """The baseline's answer for each row the models score."""
    answer = model
    if rows["target_type"] == "boolean":
        answer = model[1]
    elif not rows["classes"]:
        answer = model[0]

    def predict(at: np.ndarray) -> np.ndarray:
        return np.tile(answer, (len(at), 1)) if np.ndim(answer) else np.full(len(at), answer)

    return predicted_rows_of(rows, predict)


# --- The models of a straight line ------------------------------------------------------------


def fit_least_squares(rows: dict[str, object], *, predictors: list[str],
                      made_predictors: list[str]) -> dict[str, object]:
    """The straight line with the least sum of squared misses on the Training rows (OLS), read
    a block of rows at a time."""
    target = np.where(rows["part"] == 0, rows["target"], np.nan)
    columns = {name: rows["predictors"][name] for name in predictors}
    levels = {name: rows["levels"][name] for name in predictors if name in rows["levels"]}
    terms = _terms_of(columns, levels)
    triangle, _, _ = _least_squares_triangle(target, columns, levels, None,
                                             _chunk_rows_of(len(terms), None))
    kept = independent_generated_terms(triangle[:, :-1], predictors, levels,
                                       frozenset(made_predictors))
    if kept is None:
        kept = list(range(len(terms)))
    else:
        triangle = _merged_triangle(np.empty((0, len(kept) + 1)), triangle[:, [*kept, -1]])
    coefficients, _ = _solution_of(triangle, [terms[place] for place in kept])
    return {"predictors": predictors, "link": "none",
            "coefficients": every_coefficient_of(coefficients, kept, len(terms))}


def fit_least_squares_of_log(rows: dict[str, object], *, predictors: list[str],
                             made_predictors: list[str]) -> dict[str, object]:
    """Least squares of the Target's log. exp of a predicted log is nearer the median than the
    mean, so each prediction is multiplied by `factor`, the mean of the Training misses' exp."""
    at = np.flatnonzero(rows["part"] == 0)
    logged = np.full(len(rows["target"]), np.nan)
    logged[at] = np.log(rows["target"][at])
    model = fit_least_squares(rows | {"target": logged}, predictors=predictors,
                              made_predictors=made_predictors)
    misses = logged[at] - design_table_of(rows, predictors, at) @ model["coefficients"]
    return model | {"link": "log", "factor": float(smeared_means(np.zeros(1), misses)[0])}


def fit_generalized_line(rows: dict[str, object], *, family: str, predictors: list[str],
                         made_predictors: list[str]) -> dict[str, object]:
    """A straight line of the log-odds (`family` "Logit") or of the log of the expected value
    (the other families), by weighted least squares repeated until the coefficients settle. The
    `family` says how far rows spread around their expected value."""
    target = np.where(rows["part"] == 0, rows["target"], np.nan)
    columns = {name: rows["predictors"][name] for name in predictors}
    levels = {name: rows["levels"][name] for name in predictors if name in rows["levels"]}
    terms = _terms_of(columns, levels)
    chunk_rows = _chunk_rows_of(len(terms), None)
    kept = None
    if made_predictors:
        triangle, _, _ = _least_squares_triangle(target, columns, levels, None, chunk_rows)
        kept = independent_generated_terms(triangle[:, :-1], predictors, levels,
                                           frozenset(made_predictors))
    places = list(range(len(terms))) if kept is None else kept
    coefficients, _, _ = _irls_solution(family, target, columns, levels, None, chunk_rows,
                                        [terms[place] for place in places], kept)
    return {"predictors": predictors, "link": "log-odds" if family == "Logit" else "log",
            "coefficients": every_coefficient_of(coefficients, places, len(terms))}


def fit_huber_line(rows: dict[str, object], *, predictors: list[str],
                   made_predictors: list[str], sample_rows: int, seed: int
                   ) -> dict[str, object]:
    """Robust regression: least squares in which a row with a large miss weighs less, so a few
    such rows pull the line less."""
    at = fitted_rows_of(rows, sample_rows, seed)
    design, kept = independent_design_of(rows, predictors, made_predictors, at)
    count = design_table_of(rows, predictors, at[:1]).shape[1]
    coefficients = _huber_fit(rows["target"][at], design).coefficients
    return {"predictors": predictors, "link": "none",
            "coefficients": every_coefficient_of(coefficients, kept, count)}


def fit_quantile_line(rows: dict[str, object], *, quantile: float, predictors: list[str],
                      made_predictors: list[str], sample_rows: int, seed: int
                      ) -> dict[str, object]:
    """Quantile regression: the line that a share `quantile` of the rows lie at or below, such
    as 0.5 for the median, solved exactly."""
    at = fitted_rows_of(rows, sample_rows, seed)
    design, kept = independent_design_of(rows, predictors, made_predictors, at)
    count = design_table_of(rows, predictors, at[:1]).shape[1]
    line = least_loss_line_of(rows["target"][at], design, quantile=quantile)
    return {"predictors": predictors, "link": "none",
            "coefficients": every_coefficient_of(np.asarray(line.results.params), kept, count)}


def predict_on_line(model: dict[str, object], rows: dict[str, object]) -> np.ndarray:
    """Each scored row's columns times their coefficients, added up, and brought back from the
    log or the log-odds where the line is of those."""
    def predict(at: np.ndarray) -> np.ndarray:
        line = design_table_of(rows, model["predictors"], at) @ model["coefficients"]
        if model["link"] == "log-odds":
            return special.expit(line)
        if model["link"] == "log":
            return np.exp(line) * model.get("factor", 1.0)
        return line

    return predicted_rows_of(rows, predict)


def fit_line_per_class(rows: dict[str, object], *, predictors: list[str],
                       made_predictors: list[str], sample_rows: int, seed: int
                       ) -> dict[str, object]:
    """The multinomial Logit: a line for each class but the first, of the log of its chance
    over the first class's."""
    at = fitted_rows_of(rows, sample_rows, seed)
    design, kept = independent_design_of(rows, predictors, made_predictors, at)
    count = design_table_of(rows, predictors, at[:1]).shape[1]
    fitted = sm.MNLogit(rows["target"][at].astype(int), design).fit(
        disp=False, maxiter=MOST_ITERATIONS)
    return {"predictors": predictors,
            "coefficients": every_coefficient_of(np.asarray(fitted.params), kept, count)}


def predict_line_per_class(model: dict[str, object], rows: dict[str, object]) -> np.ndarray:
    """Each class's chance for each scored row. The first class's line is 0."""
    def predict(at: np.ndarray) -> np.ndarray:
        lines = design_table_of(rows, model["predictors"], at) @ model["coefficients"]
        return special.softmax(np.column_stack([np.zeros(len(at)), lines]), axis=1)

    return predicted_rows_of(rows, predict)


def fit_ordered_line(rows: dict[str, object], *, predictors: list[str],
                     made_predictors: list[str], sample_rows: int, seed: int
                     ) -> dict[str, object]:
    """The ordered Logit: one line for every level, and the points on it where one level gives
    way to the next, which take the constant's place."""
    at = fitted_rows_of(rows, sample_rows, seed)
    design, kept = independent_design_of(rows, predictors, made_predictors, at)
    design = design[:, 1:]
    fitted = _OrderedLogit(rows["target"][at].astype(int), design if design.shape[1] else None,
                           distr="logit").fit(method="bfgs", disp=False,
                                              maxiter=ORDERED_LOGIT_ITERATIONS)
    return {"predictors": predictors, "kept": kept[1:], "fitted": fitted}


def predict_ordered_line(model: dict[str, object], rows: dict[str, object]) -> np.ndarray:
    """Each level's chance for each scored row."""
    def predict(at: np.ndarray) -> np.ndarray:
        design = design_table_of(rows, model["predictors"], at)[:, model["kept"]]
        return model["fitted"].model.predict(model["fitted"].params, exog=design)

    return predicted_rows_of(rows, predict)


# --- scikit-learn's models of the design's columns --------------------------------------------


def fit_by_elastic_net(rows: dict[str, object], *, predictors: list[str], l1_ratio: float,
                       folds: int, by_unit: bool, most_rows: int, seed: int
                       ) -> dict[str, object]:
    """Elastic net: least squares that shrinks every coefficient and sets the weakest to 0. How
    much is chosen on `folds` folds of the Training rows, each Unit's rows in one fold where
    `by_unit`."""
    at = rows_drawn_from(np.flatnonzero(rows["part"] == 0), most_rows, seed)
    units = rows["units"][at]
    split_by = folds
    if by_unit and len(np.unique(units)) >= folds:
        split_by = list(GroupKFold(n_splits=folds).split(at, groups=units))
    net = make_pipeline(StandardScaler(), ElasticNetCV(l1_ratio=l1_ratio, cv=split_by,
                                                       max_iter=ELASTIC_NET_ITERATIONS))
    net.fit(design_table_of(rows, predictors, at)[:, 1:], rows["target"][at])
    return {"predictors": predictors, "fitted": net}


def fit_by_linear_svr(rows: dict[str, object], *, predictors: list[str], miss_weight: float,
                      epsilon: float, sample_rows: int, seed: int) -> dict[str, object]:
    """The linear SVR: the line with the least sum of misses past `epsilon`, each weighed by
    `miss_weight` against the size of the coefficients."""
    at = fitted_rows_of(rows, sample_rows, seed)
    line = make_pipeline(StandardScaler(), _linear_svr(seed, miss_weight, epsilon))
    line.fit(design_table_of(rows, predictors, at)[:, 1:], rows["target"][at])
    return {"predictors": predictors, "fitted": line}


def fit_by_linear_svm(rows: dict[str, object], *, predictors: list[str], miss_weight: float,
                      sample_rows: int, seed: int) -> dict[str, object]:
    """The linear SVM: the line that parts one class from the rest with the widest gap, a miss
    weighed by `miss_weight`. Its scores are turned into chances on folds of the Training
    rows."""
    at = fitted_rows_of(rows, sample_rows, seed)
    line = make_pipeline(StandardScaler(), _calibrated_linear_svm(seed, miss_weight))
    line.fit(design_table_of(rows, predictors, at)[:, 1:], rows["target"][at].astype(int))
    return {"predictors": predictors, "fitted": line}


def fit_by_naive_bayes(rows: dict[str, object], *, predictors: list[str]) -> dict[str, object]:
    """Naive Bayes: a bell curve of each column in each class, as if the columns were unrelated
    within a class. It reads 100,000 Training rows at a time."""
    at = np.flatnonzero(rows["part"] == 0)
    curves = GaussianNB()
    for first in range(0, len(at), 100_000):
        block = at[first:first + 100_000]
        curves.partial_fit(design_table_of(rows, predictors, block)[:, 1:],
                           rows["target"][block].astype(int),
                           classes=np.arange(len(rows["classes"])))
    return {"predictors": predictors, "fitted": curves}


def fit_by_lda(rows: dict[str, object], *, predictors: list[str], sample_rows: int, seed: int
               ) -> dict[str, object]:
    """LDA: a bell curve over all the columns together for each class, every one of the same
    spread."""
    at = fitted_rows_of(rows, sample_rows, seed)
    curves = LinearDiscriminantAnalysis()
    curves.fit(design_table_of(rows, predictors, at)[:, 1:], rows["target"][at].astype(int))
    return {"predictors": predictors, "fitted": curves}


def fit_by_qda(rows: dict[str, object], *, predictors: list[str], sample_rows: int, seed: int
               ) -> dict[str, object]:
    """QDA: a bell curve over all the columns together for each class, each of its own
    spread."""
    at = fitted_rows_of(rows, sample_rows, seed)
    curves = QuadraticDiscriminantAnalysis()
    curves.fit(design_table_of(rows, predictors, at)[:, 1:], rows["target"][at].astype(int))
    return {"predictors": predictors, "fitted": curves}


def predict_from_design(model: dict[str, object], rows: dict[str, object]) -> np.ndarray:
    """What the fitted model predicts for each scored row from its design's columns."""
    def predict(at: np.ndarray) -> np.ndarray:
        design = design_table_of(rows, model["predictors"], at)[:, 1:]
        return library_predictions_of(model["fitted"], rows, design)

    return predicted_rows_of(rows, predict)


def fit_by_kernel_svm(rows: dict[str, object], *, predictors: list[str], columns: int,
                      gamma: float | str, miss_weight: float, epsilon: float, most_rows: int,
                      seed: int) -> dict[str, object]:
    """The approximate kernel SVM: how near each row is to `columns` of the Training rows, then
    a linear SVR or a linear SVM of those. `gamma` sets how fast nearness falls with
    distance."""
    at = rows_drawn_from(np.flatnonzero(rows["part"] == 0), most_rows, seed)
    kernel, nearness = _kernel_columns_fitted_on(
        design_table_of(rows, predictors, at)[:, 1:], seed, columns, gamma)
    if rows["classes"]:
        line = _calibrated_linear_svm(seed, miss_weight)
        line.fit(nearness, rows["target"][at].astype(int))
    else:
        line = _linear_svr(seed, miss_weight, epsilon)
        line.fit(nearness, rows["target"][at])
    return {"predictors": predictors, "kernel": kernel, "fitted": line}


def predict_from_kernel(model: dict[str, object], rows: dict[str, object]) -> np.ndarray:
    """What the kernel SVM predicts for each scored row, 1,000 rows at a time."""
    def predict(at: np.ndarray) -> np.ndarray:
        design = design_table_of(rows, model["predictors"], at)[:, 1:]
        return library_predictions_of(model["fitted"], rows, model["kernel"].of(design))

    return predicted_rows_of(rows, predict, 1_000)


# --- kNN --------------------------------------------------------------------------------------


def nearness_columns_of(rows: dict[str, object], predictors: list[str], at: np.ndarray
                        ) -> dict[str, pd.Series]:
    """The Predictors at the rows `at`, a category as one of its levels."""
    columns = {}
    for name in predictors:
        values = rows["predictors"][name][at]
        if name in rows["levels"]:
            columns[name] = pd.Series(pd.Categorical.from_codes(values, rows["levels"][name]))
        else:
            columns[name] = pd.Series(values.astype(np.float64))
    return columns


def nearness_scales_of(columns: dict[str, pd.Series], working_bytes: int
                       ) -> tuple[_Predictor, ...]:
    """How to scale each of the Training rows' `columns`: each number, and each level of a
    category but its first, to the same spread, so no one column sets the distances."""
    every_row = np.arange(len(next(iter(columns.values()))))
    batch_rows = _batch_rows_of(working_bytes, 1)
    scales = []
    for name, values in columns.items():
        scale_of = _number_scale_of
        if isinstance(values.dtype, pd.CategoricalDtype):
            scale_of = _neighbour_levels_of
        scales.append(_Predictor(name=name, scale=scale_of(values, every_row, batch_rows,
                                                           name)))
    return tuple(scales)


def nearest_search_of(rows: dict[str, object], at: np.ndarray, points: np.ndarray,
                      neighbours: int) -> KNeighborsClassifier | KNeighborsRegressor:
    """The search for a row's `neighbours` nearest among the Training rows `at`, which lie at
    `points`, answering with their mean Target or their share of each class."""
    kind = KNeighborsClassifier if rows["classes"] else KNeighborsRegressor
    return kind(n_neighbors=neighbours).fit(np.ascontiguousarray(points), rows["target"][at])


def fit_by_nearest_rows(rows: dict[str, object], *, predictors: list[str], neighbours: int,
                        most_rows: int, seed: int, working_bytes: int) -> dict[str, object]:
    """kNN: keep the Training rows, to answer for a new row with its `neighbours` nearest."""
    at = rows_drawn_from(np.flatnonzero(rows["part"] == 0), most_rows, seed)
    columns = nearness_columns_of(rows, predictors, at)
    scales = nearness_scales_of(columns, working_bytes)
    points = _design_block(columns, np.arange(len(at)), scales)
    return {"predictors": predictors, "scales": scales,
            "fitted": nearest_search_of(rows, at, points, neighbours)}


def predict_from_nearest_rows(model: dict[str, object], rows: dict[str, object]) -> np.ndarray:
    """The mean Target of each scored row's nearest Training rows, or their share of each
    class."""
    def predict(at: np.ndarray) -> np.ndarray:
        points = _design_block(nearness_columns_of(rows, model["predictors"], at),
                               np.arange(len(at)), model["scales"])
        with config_context(working_memory=KNN_WORKING_MEGABYTES):
            return library_predictions_of(model["fitted"], rows, np.ascontiguousarray(points))

    return predicted_rows_of(rows, predict)


def fit_by_nearest_rows_on_components(rows: dict[str, object], *, predictors: list[str],
                                      neighbours: int, most_rows: int, seed: int,
                                      working_bytes: int) -> dict[str, object]:
    """kNN whose distances are measured on a few principal components: mixes of the columns
    that hold most of their spread. There are as many as the directions the rows really spread
    in, or fewer where fewer hold 90% of the variance."""
    at = rows_drawn_from(np.flatnonzero(rows["part"] == 0), most_rows, seed)
    columns = nearness_columns_of(rows, predictors, at)
    scales = nearness_scales_of(columns, working_bytes)
    sampled = rows_drawn_from(np.arange(len(at)), NEIGHBOUR_SAMPLE_ROWS, seed)
    points = np.unique(_design_block(columns, sampled, scales), axis=0)
    blocks = _Blocks(columns=columns, rows=np.arange(len(at)), predictors=scales,
                     working_bytes=working_bytes)
    weights = _neighbour_weights_of(blocks, _intrinsic_dimension_of(points, working_bytes))
    return {"predictors": predictors, "scales": scales, "weights": weights,
            "working_bytes": working_bytes,
            "fitted": nearest_search_of(rows, at, _scores_of(blocks, weights), neighbours)}


def predict_from_components(model: dict[str, object], rows: dict[str, object]) -> np.ndarray:
    """`predict_from_nearest_rows`, each scored row placed by its principal components."""
    def predict(at: np.ndarray) -> np.ndarray:
        blocks = _Blocks(columns=nearness_columns_of(rows, model["predictors"], at),
                         rows=np.arange(len(at)), predictors=model["scales"],
                         working_bytes=model["working_bytes"])
        with config_context(working_memory=KNN_WORKING_MEGABYTES):
            return library_predictions_of(model["fitted"], rows,
                                          _scores_of(blocks, model["weights"]))

    return predicted_rows_of(rows, predict)


# --- The trees --------------------------------------------------------------------------------


def fit_by_one_tree(rows: dict[str, object], *, predictors: list[str], depth: int,
                    leaf_rows: int, leaf_share: float, sample_rows: int, seed: int
                    ) -> dict[str, object]:
    """Fit a tree of at most `depth` levels on the Training rows, or on `sample_rows` of them
    drawn with `seed`. A leaf holds at least `leaf_rows` rows and `leaf_share` of them. A
    category's levels are first put in order of the Target's mean (for several classes, of the
    commonest one's share), so one split can send several levels the same way."""
    at = fitted_rows_of(rows, sample_rows, seed)
    target = rows["target"][at]
    ranks = {}
    for name in predictors:
        if name in rows["levels"]:
            ranks[name] = _level_ranks_of(rows["predictors"][name][at], target,
                                          len(rows["levels"][name]), rows["target_type"])
    kind = DecisionTreeClassifier if rows["classes"] else DecisionTreeRegressor
    tree = kind(max_depth=depth, random_state=seed,
                min_samples_leaf=max(leaf_rows, math.ceil(leaf_share * len(at))))
    tree.fit(tree_table_of(rows, predictors, ranks, at), target)
    return {"predictors": predictors, "ranks": ranks, "fitted": tree}


def fit_by_boosting(rows: dict[str, object], *, predictors: list[str], trees: int, leaves: int,
                    learning_rate: float, leaf_rows: int, sample_rows: int, seed: int
                    ) -> dict[str, object]:
    """Gradient boosting: small trees, each fitted to what the ones before it still miss."""
    at = fitted_rows_of(rows, sample_rows, seed)
    categories = [name in rows["levels"] for name in predictors]
    settings = {"max_iter": trees, "max_leaf_nodes": leaves, "learning_rate": learning_rate,
                "min_samples_leaf": leaf_rows, "random_state": seed,
                "categorical_features": categories if any(categories) else None}
    if rows["classes"]:
        boosted = HistGradientBoostingClassifier(**settings)
    elif rows["target_type"] == "integer":
        boosted = HistGradientBoostingRegressor(loss="poisson", **settings)
    else:
        boosted = HistGradientBoostingRegressor(loss="absolute_error", **settings)
    boosted.fit(tree_table_of(rows, predictors, {}, at), rows["target"][at])
    return {"predictors": predictors, "ranks": {}, "fitted": boosted}


def fit_by_forest(rows: dict[str, object], *, predictors: list[str], trees: int, leaves: int,
                  rows_per_tree: int, sample_rows: int, seed: int) -> dict[str, object]:
    """A random forest: the mean of many trees, each grown on its own rows drawn at random."""
    at = fitted_rows_of(rows, sample_rows, seed)
    kind = RandomForestClassifier if rows["classes"] else RandomForestRegressor
    forest = kind(n_estimators=trees, max_leaf_nodes=leaves, random_state=seed,
                  max_samples=min(rows_per_tree, len(at)))
    forest.fit(tree_table_of(rows, predictors, {}, at), rows["target"][at])
    return {"predictors": predictors, "ranks": {}, "fitted": forest}


def predict_from_trees(model: dict[str, object], rows: dict[str, object]) -> np.ndarray:
    """What the tree or trees predict for each scored row."""
    def predict(at: np.ndarray) -> np.ndarray:
        table = tree_table_of(rows, model["predictors"], model["ranks"], at)
        return library_predictions_of(model["fitted"], rows, table)

    return predicted_rows_of(rows, predict)


# --- The time until an event ------------------------------------------------------------------


def follow_units(columns: dict[str, pd.Series], split: dict[str, np.ndarray], *,
                 time_to_event: dict[str, str], unit: str | None, predictors: list[str],
                 types: dict[str, str]) -> dict[str, object]:
    """The Training and Validation rows a model of the time until an event reads, of those the
    Split didn't leave out: each one's days followed (`time`), whether the `event` was seen by
    then, its `part`, -1 where the models left it out, its Unit, numbered in the order of the
    Units' text, and its Predictors, as `columns`. `time_to_event` names the columns the days
    are worked out from: the `start` and `end` dates, or the days (`duration`) and whether the
    `event` was seen."""
    at = np.flatnonzero(np.isin(split["part"], [0, 1]) & ~split["left_out"])
    names = dict.fromkeys([*time_to_event.values(), *predictors])
    if unit is not None:
        names[unit] = None
    near = {name: columns[name].iloc[at].reset_index(drop=True) for name in names}
    durations = durations_of(pd.DataFrame(near), time_to_event, unit=unit)
    durations = durations.at(split["is_read"][at[durations.rows]]
                             & complete_follow_up_of(durations, near, predictors, types))
    time, event = np.full(len(at), np.nan), np.zeros(len(at), dtype=bool)
    time[durations.rows], event[durations.rows] = durations.time, durations.event
    part = np.full(len(at), -1)
    part[durations.rows] = split["part"][at[durations.rows]]
    if not (part == 0).any():
        raise ValueError("No Training row holds a value in every column the model needs.")
    units = at
    if unit is not None:
        units = near[unit].to_numpy()
        if isinstance(near[unit].dtype, pd.CategoricalDtype):
            in_order = near[unit].cat.categories.astype(str).argsort()
            units = np.argsort(in_order)[near[unit].cat.codes.to_numpy()]
    return {"time": time, "event": event, "part": part, "units": units,
            "columns": {name: near[name] for name in predictors}}


def fit_hazards(rows: dict[str, object], *, predictors: list[str], types: dict[str, str]
                ) -> dict[str, object]:
    """Cox's model: how many times as fast the event comes for each 1 more of a number, or for
    a category's level against its first, whatever the day. Each term is measured
    from its Training mean."""
    at = np.flatnonzero(rows["part"] == 0)
    terms = _cox_terms_of(rows["columns"], predictors, types, at)
    fitted = PHReg(rows["time"][at], terms.design_of(rows["columns"])[at],
                   status=rows["event"][at].astype(np.float64)).fit(maxiter=COX_ITERATIONS)
    return {"terms": terms, "coefficients": np.asarray(fitted.params)}


def predict_risk(model: dict[str, object], rows: dict[str, object]) -> np.ndarray:
    """Each row's risk: higher where the event is expected sooner."""
    return model["terms"].design_of(rows["columns"]) @ model["coefficients"]


def predict_same_risk(rows: dict[str, object]) -> np.ndarray:
    """The baseline's risk, the same for every row, so it puts no row before another."""
    return np.zeros(len(rows["part"]))


def follow_up_scores_of(facts: dict[str, np.ndarray], times: np.ndarray
                        ) -> dict[str, np.ndarray]:
    """The score of a time until an event, once for each row of `times`, how often each row
    counts.

    - `harrell_c`: Harrell's C. Of the pairs of rows where one is known to have had the event
      first, the share in which that one had the higher risk. 0.5 is a coin's toss."""
    return {"harrell_c": _harrell_c(facts["time"], facts["event"], facts["risk"], times)}


def score_follow_up(rows: dict[str, object], risk: np.ndarray, *, seed: int, resamples: int,
                    interval_ends: list[float]) -> dict[str, dict[str, dict[str, float]]]:
    """The model's score on the Validation rows, with its interval, and says that there is no
    other: the run doesn't score a time until an event on the Confirmation rows."""
    print("The run gives a time to an event no Confirmation score, so this script checks the "
          "Validation score alone.")
    at = np.flatnonzero(rows["part"] == 1)
    facts = {"time": rows["time"][at], "event": rows["event"][at], "risk": risk[at]}
    return {"validation": {"": scores_with_intervals_of(
        partial(follow_up_scores_of, facts), rows["units"][at], seed=seed,
        resamples=resamples, interval_ends=interval_ends)}}


# --- The scores -------------------------------------------------------------------------------


def quantiles_of(order: np.ndarray, values: np.ndarray, weights: np.ndarray, drawn: np.ndarray,
                 share: float) -> np.ndarray:
    """The quantile at `share` of `values` for each row of `weights`, such as 0.5 for the
    median: each value counts as often as its weight, scaled so a row's weights add up to
    `drawn`. `order` sorts the values. `np.quantile` can't go between two weighted values, or
    take many sets of weights at once."""
    ends = np.cumsum(np.take(weights, order, axis=1), axis=1)
    ends *= (drawn / ends[:, -1])[:, np.newaxis]
    ends -= (drawn * 1e-9)[:, np.newaxis]            # rounding never moves to the next value
    place = (drawn - 1) * share
    below = np.floor(place)
    last = len(values) - 1
    low_at = np.minimum((ends <= below[:, np.newaxis]).sum(axis=1), last)
    above = np.minimum(below + 1, drawn - 1)
    high_at = np.minimum((ends <= above[:, np.newaxis]).sum(axis=1), last)
    low, high = values[order[low_at]], values[order[high_at]]
    part = place - below
    return np.where(part >= 0.5, high - (high - low) * (1 - part), low + (high - low) * part)


def scored_parts_of(rows: dict[str, object], parts: list[str]) -> dict[str, np.ndarray]:
    """The rows of each of `parts` of the Split that has any."""
    codes = {"validation": 1, "confirmation": 2}
    found = {part: np.flatnonzero(rows["part"] == codes[part]) for part in parts}
    return {part: at for part, at in found.items() if len(at)}


def number_scores_of(facts: dict[str, np.ndarray], times: np.ndarray) -> dict[str, np.ndarray]:
    """Each score of a number Target, once for each row of `times`, how often each row counts.
    A miss is the actual value less the predicted one, and its size leaves out the sign.

    - `median_error`: the median size of a miss.
    - `p90_error`: the size that 90% of the misses are within.
    - `large_miss_share`: the share of rows missed by more than the part's `p90_error`.
    - `bias`: the median miss, sign kept, above 0 where the model predicts too low.
    - `skill`: 1 less the summed sizes over those of always predicting this part's own median.
    - `skill_against_baseline`: the same against the median of the Training rows.
    - `mean_absolute_error`: the mean size of a miss.
    - `root_mean_squared_error`: the square root of the mean squared miss.
    - `r_squared`: 1 less the summed squared misses over those of always predicting this part's
      own mean.
    - `share_at_or_below`: the share of rows at or below their prediction. Only a model of a
      quantile publishes it: near 0.5 is right for the median, and near 0.9 for the 90th
      percentile."""
    weights = times * facts["weight"]
    drawn = times.sum(axis=1).astype(np.float64)
    total = weights.sum(axis=1)
    size, order = facts["size"], facts["size_order"]
    middle = quantiles_of(facts["actual_order"], facts["actual"], weights, drawn, 0.5)
    from_middle = (np.abs(facts["actual"] - middle[:, np.newaxis]) * weights).sum(axis=1)
    summed, squared = weights @ facts["exact_size"], weights @ facts["exact_size"] ** 2
    spread = weights @ facts["centred"] ** 2 - (weights @ facts["centred"]) ** 2 / total
    with np.errstate(divide="ignore", invalid="ignore"):
        return {"median_error": quantiles_of(order, size, weights, drawn, 0.5),
                "p90_error": quantiles_of(order, size, weights, drawn, 0.9),
                "large_miss_share": weights @ facts["large"] / total,
                "bias": quantiles_of(facts["miss_order"], facts["miss"], weights, drawn, 0.5),
                "skill": 1 - weights @ size / from_middle,
                "skill_against_baseline": 1 - summed / (weights @ facts["baseline_size"]),
                "mean_absolute_error": summed / total,
                "root_mean_squared_error": np.sqrt(squared / total),
                "r_squared": 1 - squared / spread,
                "share_at_or_below": weights @ facts["at_or_below"] / total}


def score_number_target(rows: dict[str, object], predictions: np.ndarray, *, parts: list[str],
                        seed: int, resamples: int, interval_ends: list[float]
                        ) -> dict[str, dict[str, dict[str, float]]]:
    """The model's scores on each of `parts`, each with its interval
    (`scores_with_intervals_of`)."""
    baseline = np.median(rows["target"][rows["is_read_by_baseline"]])
    scores = {}
    for part, at in scored_parts_of(rows, parts).items():
        actual = rows["target"][at]
        exact = actual - predictions[at]
        # A miss that only rounding makes counts as 0.
        rounding = 64 * np.finfo(np.float64).eps * np.abs(actual).max()
        miss = np.where(np.abs(exact) <= rounding, 0.0, exact)
        facts = {"actual": actual, "miss": miss, "size": np.abs(miss),
                 "exact_size": np.abs(exact), "centred": actual - actual.mean(),
                 "at_or_below": actual <= predictions[at],
                 "baseline_size": np.abs(actual - baseline), "weight": np.ones(len(at))}
        weight = None
        if rows["weight"] is not None:
            weight = facts["weight"] = rows["weight"][at]
        facts |= {f"{name}_order": np.argsort(facts[name], kind="stable")
                  for name in ("actual", "miss", "size")}
        facts["large"] = facts["size"] > p90_miss_of(exact, weight)
        scores[part] = {"": scores_with_intervals_of(
            partial(number_scores_of, facts), rows["units"][at], seed=seed,
            resamples=resamples, interval_ends=interval_ends)}
    return scores


def class_scores_of(facts: dict[str, object], times: np.ndarray) -> dict[str, np.ndarray]:
    """Each score of one class against the rest, such as yes against no, once for each row of
    `times`, how often each row counts.

    - `auc`: of the pairs of a row of the class and one not, the share in which the first has
      the higher chance. 0.5 is a coin's toss.
    - `calibration`: the share of rows of the class less the mean chance of it, above 0 where
      the model's chances are too low.
    - `large_miss_share`: the share of rows missed by more than 90% of the part's rows are.
    - `precision`: of the rows predicted as the class, the share that are.
    - `recall`: of the rows of the class, the share predicted as it.
    - `f1`: the two in one number, their harmonic mean.
    - `skill_against_baseline`: 1 less the summed squared misses of the chances over those of
      always giving the class's share of the Training rows."""
    weights = times * facts["weight"]
    total, actually = weights.sum(axis=1), weights @ facts["is_class"]
    predicted, hits = weights @ facts["predicted"], weights @ facts["hit"]
    with np.errstate(divide="ignore", invalid="ignore"):
        return {"auc": facts["auc_of"](times),
                "calibration": actually / total - weights @ facts["chance"] / total,
                "large_miss_share": weights @ facts["large"] / total,
                "precision": hits / predicted, "recall": hits / actually,
                "f1": 2 * hits / (predicted + actually),
                "skill_against_baseline": 1 - (weights @ facts["squared"]
                                               / (weights @ facts["baseline_squared"]))}


def every_class_scores_of(facts: dict[str, np.ndarray], times: np.ndarray
                          ) -> dict[str, np.ndarray]:
    """Each score of all the classes together, once for each row of `times`, how often each
    row counts.

    - `accuracy`: the share of rows whose likeliest class is the actual one.
    - `balanced_accuracy`: the mean of the classes' own shares predicted right.
    - `log_loss`: the mean of minus the log of the chance given to the actual class. Lower is
      better."""
    weights = times * facts["weight"]
    total = weights.sum(axis=1)
    in_class = weights @ facts["classes"]
    right = weights @ (facts["classes"] * facts["right"][:, np.newaxis])
    present = in_class > 0
    recalls = right / np.where(present, in_class, 1)
    return {"accuracy": weights @ facts["right"] / total,
            "balanced_accuracy": (recalls * present).sum(axis=1) / present.sum(axis=1),
            "log_loss": weights @ facts["loss"] / total}


def score_classes(rows: dict[str, object], predictions: np.ndarray, *, parts: list[str],
                  seed: int, resamples: int, interval_ends: list[float]
                  ) -> dict[str, dict[str, dict[str, float]]]:
    """The model's scores on each of `parts`, each with its interval
    (`scores_with_intervals_of`): under "" those of the whole Target, which for a yes/no one
    are of yes, then each class's own."""
    names = rows["classes"]
    training = rows["target"][rows["is_read_by_baseline"]].astype(int)
    shares = np.bincount(training, minlength=len(names)) / len(training)
    scores = {}
    for part, at in scored_parts_of(rows, parts).items():
        actual = rows["target"][at].astype(int)
        chances = predictions[at]
        if rows["target_type"] == "boolean":
            likeliest, scored = (chances >= 0.5).astype(int), {"": 1}
            chances = np.column_stack([1 - chances, chances])
        else:
            likeliest = np.argmax(chances, axis=1)
            scored = {name: code for code, name in enumerate(names)}
        own_weight, weight = None, np.ones(len(at))
        if rows["weight"] is not None:
            own_weight = weight = rows["weight"][at]
        with_intervals = partial(scores_with_intervals_of, units=rows["units"][at], seed=seed,
                                 resamples=resamples, interval_ends=interval_ends)
        facts = {"weight": weight, "right": likeliest == actual,
                 "classes": actual[:, np.newaxis] == np.arange(len(names)),
                 "loss": _log_losses_of(chances, actual)}
        found = {"": with_intervals(partial(every_class_scores_of, facts))}
        for name, code in scored.items():
            is_class = (actual == code).astype(np.float64)
            chance = chances[:, code]
            size = np.abs(is_class - chance)
            facts = {"weight": weight, "is_class": is_class, "chance": chance,
                     "predicted": likeliest == code,
                     "hit": (likeliest == code) & (actual == code),
                     "large": size > p90_miss_of(is_class - chance, own_weight),
                     "squared": size ** 2, "baseline_squared": (is_class - shares[code]) ** 2,
                     "auc_of": _resampled_aucs_of(
                         is_class, chance, np.arange(len(at)), own_weight)}
            found[name] = found.get(name, {}) | with_intervals(partial(class_scores_of, facts))
        scores[part] = found
    return scores


def scores_with_intervals_of(measure: Callable[[np.ndarray], dict[str, np.ndarray]],
                             units: np.ndarray, *, seed: int, resamples: int,
                             interval_ends: list[float]) -> dict[str, float]:
    """Each score `measure` gives, and the two ends of its interval (`_low`, `_high`): the
    range it falls in over `resamples` sets of Units drawn at random with `seed`. The model
    isn't fitted again, so it shows how far the score moves with the rows scored alone. Each set
    draws as many Units as there are, some more than once, and takes all of a Unit's rows each
    time. A few sets are worked out at a time, so memory stays small."""
    once = np.ones((1, len(units)), dtype=np.int64)
    scores = {name: float(value[0]) for name, value in measure(once).items()}
    units = np.unique(units, return_inverse=True)[1]
    count = units.max() + 1
    if count < 2:
        return scores
    draws = np.random.default_rng(seed)
    at_once = max(1, 2**20 // len(units))
    batches = []
    for first in range(0, resamples, at_once):
        drawn = draws.integers(0, count, (min(at_once, resamples - first), count))
        times = np.array([np.bincount(one, minlength=count) for one in drawn])
        batches.append(measure(np.take(times, units, axis=1)))
    for name in batches[0]:
        values = np.concatenate([batch[name] for batch in batches])
        low, high = np.nan, np.nan
        if np.isfinite(values).all():
            low, high = np.quantile(values, interval_ends)
        scores |= {f"{name}_low": float(low), f"{name}_high": float(high)}
    return scores


# --- The verdict ------------------------------------------------------------------------------


def compared_scores_of(published: dict[str, dict[str, dict[str, float]]],
                       scores: dict[str, dict[str, dict[str, float]]]
                       ) -> list[dict[str, object]]:
    """Each published score beside the one made again, None where it wasn't, and the difference
    as a share of the published score. A gap under a billionth of the root mean squared
    error, or of 1 for a score that isn't in the Target's units, is rounding and counts as
    0."""
    in_target_units = ("median_error", "p90_error", "bias", "mean_absolute", "root_mean")
    compared = []
    for part, by_class in published.items():
        for name, measures in by_class.items():
            for measure, value in measures.items():
                again = scores.get(part, {}).get(name, {}).get(measure, math.nan)
                row = {"part": part, "class": name, "measure": measure, "published": value,
                       "reproduced": None, "difference": None}
                if math.isfinite(again):
                    scale = 1.0
                    if measure.startswith(in_target_units):
                        scale = measures["root_mean_squared_error"]
                    gap = abs(again - value)
                    if gap <= 1e-9 * scale:
                        gap = 0.0
                    size = abs(value) if value else scale
                    row |= {"reproduced": again, "difference": gap / size}
                compared.append(row)
    return compared


def score_name_of(row: dict[str, object]) -> str:
    """What a sentence calls the score in `row`, such as "recall of late on Validation"."""
    of_class = f" of {row['class']}" if row["class"] else ""
    return f"{row['measure']}{of_class} on {row['part'].capitalize()}"


def score_differences_of(compared: list[dict[str, object]], tolerance: float) -> list[str]:
    """A sentence for each score further from the published one than `tolerance` allows."""
    sentences = []
    for row in compared:
        name = score_name_of(row)
        if row["reproduced"] is None:
            sentences.append(f"{name} couldn't be worked out again.")
        elif row["difference"] > tolerance:
            sentences.append(f"{name} is {row['reproduced']:.10g} here and was published as "
                             f"{row['published']:.10g}.")
    return sentences


def replay_verdict_of(differences: list[str], apart: list[str], count: int) -> str:
    """The verdict in a few words, from what `differences` the data and software have, and the
    sentences of the scores that are `apart`, of `count` in all."""
    if apart:
        verdict = (f"doesn't match: {len(apart)} of {count} scores differ, counting each end "
                   f"of an interval as one. {apart[0]}")
        if len(apart) > 1:
            verdict += " The table shows how far off each one is."
        if differences:
            verdict += " What else differs from the run:"
    elif differences:
        verdict = "matches, but not everything is as it was in the run."
    else:
        return "matches"
    return " ".join([verdict, *differences])


def report_result(path: Path, model: str, compared: list[dict[str, object]], verdict: str,
                  differences: list[str]) -> None:
    """Print each published score beside the one made again, the largest difference and the
    verdict, and write the same to the file at `path`."""
    print("\nEach difference is a share of the published score: 0.01 is 1% of it. A gap so "
          "small that it is only rounding counts as 0.")
    print(f"\n{'part':<13}{'score':<30}{'published':>16}{'made again':>16}{'difference':>12}")
    # A Target of several classes has the scores of all of them first, under a heading too.
    named_class = None if any(row["class"] for row in compared) else ""
    for row in compared:
        if row["class"] != named_class:
            named_class = row["class"]
            print(f"{named_class or 'every class'}:")
        again, apart = "-", "-"
        if row["reproduced"] is not None:
            again, apart = f"{row['reproduced']:.8g}", f"{row['difference']:.1e}"
        print(f"{row['part']:<13}{row['measure']:<30}{row['published']:>16.8g}{again:>16}"
              f"{apart:>12}")
    found = [row for row in compared if row["difference"] is not None]
    largest = None
    if found:
        furthest = max(found, key=lambda row: row["difference"])
        largest = furthest["difference"]
        named = ""
        if largest > 0:
            named = f" ({score_name_of(furthest)})"
        print(f"\nLargest difference, as a share of the published score: {largest:.1e}{named}")
    scores = []
    for row in compared:
        scores.append({name: row[name] for name in ("part", "class", "measure", "published",
                                                    "reproduced")})
    path.write_text(json.dumps({"model": model, "verdict": verdict, "differences": differences,
                                "largest_difference": largest, "scores": scores},
                               ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"This result is also in {path.name}.\n{verdict}")
