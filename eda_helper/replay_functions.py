"""The functions a Replay script is built from, kept here as ordinary code so they can be read
and tested. `replay_script.write_script` copies the text of those a script needs into it, so a
function here reads only the standard library, numpy, pandas, scikit-learn and the others of
this file. Nothing in the Toolbox calls them to make a result.

A script hands these on from step to step:

- `split`, each row's place in the Raw data (`source`, `row`), its `part` of the Split (0
  Training, 1 Validation, 2 Confirmation, -1 none), whether it was `left_out`, and its
  `weight`, or None where the Split has no weights;
- `columns`, each cleaned column by name, one row for each row of `split`;
- `differences`, a sentence for each thing that differs from the run;
- `rows`, `model` and `scores`, each under the function that returns it.

These are plain dicts, not the Toolbox's records, since a script holds only functions: its
reader goes through them in order, with no class to look up first.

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
from collections.abc import Iterator
from importlib import metadata
from itertools import islice
from pathlib import Path
from platform import python_version

import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeRegressor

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
               weighted: bool) -> dict[str, np.ndarray | None]:
    """Read each row's place in the Raw data and its part of the Split from the Data packet's
    file at `path`. `clean_dataset` picks one dataset's rows where the file holds several."""
    if not path.is_file():
        raise ValueError(f"{path.name} isn't in the Data packet, so this script can't tell "
                         "which rows the model was fitted on.")
    names = ["source", "row", "part"]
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
            if left_out:
                found["left_out"].append(block["left_out"] == "True")
            if weighted:
                found["weight"].append(block["weight"].astype(np.float64))
    split = {name: np.concatenate(blocks) for name, blocks in found.items() if blocks}
    if not split:
        raise ValueError(f"{path.name} has no row of the data this model was fitted on.")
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


def pooled_codes_of(column: pd.Series, training: np.ndarray, *, keep_all: bool, features: bool,
                    fewest_rows: int, most_levels: int) -> tuple[np.ndarray, int]:
    """A category's levels as whole numbers after its rare levels are pooled into one, and how
    many levels are left. A level is kept with at least `fewest_rows` Training rows, up to the
    `most_levels` largest, or with any at all where `keep_all`.

    `features` is whether the run made any Predictor. Its models then number the levels another
    way, and this follows them: a category with no order of its own takes the order in which
    the Training rows first show its levels, with "(missing)" last unless `keep_all`, and a
    level no Training row holds joins the first one where no other level is pooled."""
    codes, levels = column.cat.codes.to_numpy(), column.cat.categories
    counts = np.bincount(codes[training], minlength=len(levels))
    order = np.arange(len(levels))
    if features and not (column.cat.ordered or levels.dtype.kind == "b"):
        order = pd.unique(codes[training])           # in the order the rows show them
    if keep_all:
        kept = [code for code in order if counts[code] > 0]
    else:
        largest = order[np.argsort(-counts[order], kind="stable")[:most_levels]]
        kept = [code for code in order if code in largest and counts[code] >= fewest_rows]
        missing = len(levels) - 1
        if features and levels[missing] == "(missing)" and counts[missing]:
            kept = [code for code in kept if code != missing] + [missing]
    if kept == list(range(len(levels))):
        return codes, len(levels)
    left = np.setdiff1d(np.arange(len(levels)), kept)
    pooled = 0
    # A level no Training row holds joins the first one, as the model has never seen it.
    if not features or not kept or counts[left].any():
        pooled = len(kept)
    places = np.full(len(levels), pooled)
    places[kept] = np.arange(len(kept))
    return np.where(codes >= 0, places[codes], -1), max(len(kept), pooled + 1)


def prepare_rows(columns: dict[str, pd.Series], split: dict[str, np.ndarray], *, target: str,
                 unit: str | None, predictors: list[str], unpooled: list[str], features: bool,
                 fewest_rows: int, most_levels: int) -> dict[str, object]:
    """The rows and columns every model of `target` reads. A row counts only if it holds the
    Target, its Unit (`unit`, what a row is about, such as one order) and every one of
    `predictors`. `features` says whether any of them was made by the run."""
    values = columns[target].to_numpy(dtype=np.float64)
    complete = ~np.isnan(values) & ~split["left_out"]
    units = np.arange(len(values))
    if unit is not None:
        complete &= columns[unit].notna().to_numpy()
        units = columns[unit].to_numpy()
        if isinstance(columns[unit].dtype, pd.CategoricalDtype):
            units = columns[unit].cat.codes.to_numpy()
    training = complete & (split["part"] == 0)
    read = {}
    for name in predictors:
        read[name] = columns[name]
        if isinstance(read[name].dtype, pd.CategoricalDtype):
            read[name] = with_missing_level(read[name], training)
        complete = complete & read[name].notna().to_numpy()
    part = np.where(complete, split["part"], -1)
    if not (part == 0).any():
        raise ValueError("No Training row holds a value in every column the model needs.")
    level_counts = {}
    for name, column in read.items():
        if isinstance(column.dtype, pd.CategoricalDtype):
            read[name], level_counts[name] = pooled_codes_of(
                column, part == 0, keep_all=name in unpooled, features=features,
                fewest_rows=fewest_rows, most_levels=most_levels)
        else:
            read[name] = column.to_numpy()
    return {"target": values, "part": part, "units": units, "weight": split["weight"],
            "predictors": read, "level_counts": level_counts}


# --- The shallow tree -------------------------------------------------------------------------


def tree_table_of(rows: dict[str, object], predictors: list[str], ranks: dict[str, np.ndarray],
                  at: np.ndarray) -> np.ndarray:
    """The Predictors at the rows `at`, one column each: a number as it is, a category as the
    rank of its level."""
    table = []
    for name in predictors:
        values = rows["predictors"][name][at]
        table.append(ranks[name][values] if name in ranks else values)
    return np.column_stack(table).astype(np.float64)


def fit_shallow_tree(rows: dict[str, object], *, predictors: list[str], depth: int,
                     leaf_rows: int, leaf_share: float, sample_rows: int, seed: int
                     ) -> dict[str, object]:
    """Fit a tree of at most `depth` levels on the Training rows, or on `sample_rows` of them
    drawn with `seed`. A leaf holds at least `leaf_rows` rows and `leaf_share` of them. A
    category's levels are first put in order of the Target's mean, so one split can send several
    levels the same way."""
    at = np.flatnonzero(rows["part"] == 0)
    if len(at) > sample_rows:
        drawn = np.random.default_rng(seed).choice(len(at), size=sample_rows, replace=False)
        at = at[np.sort(drawn)]
    target = rows["target"][at]
    ranks = {}
    for name in predictors:
        if name in rows["level_counts"]:
            codes, count = rows["predictors"][name][at], rows["level_counts"][name]
            level_rows = np.bincount(codes, minlength=count)
            means = np.full(count, np.inf)
            np.divide(np.bincount(codes, weights=target, minlength=count), level_rows,
                      out=means, where=level_rows > 0)
            ranks[name] = np.argsort(np.argsort(means, kind="stable"), kind="stable")
    tree = DecisionTreeRegressor(max_depth=depth, random_state=seed,
                                 min_samples_leaf=max(leaf_rows,
                                                      math.ceil(leaf_share * len(at))))
    tree.fit(tree_table_of(rows, predictors, ranks, at), target)
    return {"tree": tree, "ranks": ranks, "predictors": predictors}


def predict_shallow_tree(model: dict[str, object], rows: dict[str, object]) -> np.ndarray:
    """The tree's prediction for each row the models score, and NaN for every other."""
    predictions = np.full(len(rows["part"]), np.nan)
    scored = np.flatnonzero(rows["part"] > 0)
    for first in range(0, len(scored), 100_000):
        at = scored[first:first + 100_000]
        predictions[at] = model["tree"].predict(
            tree_table_of(rows, model["predictors"], model["ranks"], at))
    return predictions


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
      own mean."""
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
                "r_squared": 1 - squared / spread}


def score_number_target(rows: dict[str, object], predictions: np.ndarray, *, seed: int,
                        resamples: int, interval_ends: list[float]
                        ) -> dict[str, dict[str, float]]:
    """The model's scores on the Validation and Confirmation parts, each with its interval
    (`_low`, `_high`): the range the score falls in over `resamples` sets of Units drawn at
    random with `seed`, so it shows how far the score could move with other rows."""
    baseline = np.median(rows["target"][rows["part"] == 0])
    scores = {}
    for code, part in ((1, "validation"), (2, "confirmation")):
        at = np.flatnonzero(rows["part"] == code)
        if len(at) == 0:
            continue
        actual = rows["target"][at]
        exact = actual - predictions[at]
        # A miss that only rounding makes counts as 0.
        rounding = 64 * np.finfo(np.float64).eps * np.abs(actual).max()
        miss = np.where(np.abs(exact) <= rounding, 0.0, exact)
        facts = {"actual": actual, "miss": miss, "size": np.abs(miss),
                 "exact_size": np.abs(exact), "centred": actual - actual.mean(),
                 "baseline_size": np.abs(actual - baseline), "weight": np.ones(len(at))}
        if rows["weight"] is not None:
            facts["weight"] = rows["weight"][at]
        facts |= {f"{name}_order": np.argsort(facts[name], kind="stable")
                  for name in ("actual", "miss", "size")}
        once = np.ones((1, len(at)))
        cut_off = quantiles_of(np.argsort(facts["exact_size"], kind="stable"),
                               facts["exact_size"], once * facts["weight"],
                               np.array([len(at)]), 0.9)
        facts["large"] = facts["size"] > cut_off
        scores[part] = {name: float(value[0])
                        for name, value in number_scores_of(facts, once).items()}
        units = np.unique(rows["units"][at], return_inverse=True)[1]
        if units.max() > 0:
            scores[part] |= score_intervals_of(facts, units, seed, resamples, interval_ends)
    return scores


def score_intervals_of(facts: dict[str, np.ndarray], units: np.ndarray, seed: int,
                       resamples: int, interval_ends: list[float]) -> dict[str, float]:
    """The two ends of each score's interval. Each resample draws as many Units as there are,
    some more than once, and takes all of a Unit's rows each time. A few resamples are worked
    out at a time, so memory stays small."""
    draws = np.random.default_rng(seed)
    count = units.max() + 1
    at_once = max(1, 2**20 // len(units))
    batches = []
    for first in range(0, resamples, at_once):
        drawn = draws.integers(0, count, (min(at_once, resamples - first), count))
        times = np.array([np.bincount(one, minlength=count) for one in drawn])
        batches.append(number_scores_of(facts, np.take(times, units, axis=1)))
    ends = {}
    for name in batches[0]:
        values = np.concatenate([batch[name] for batch in batches])
        low, high = np.nan, np.nan
        if np.isfinite(values).all():
            low, high = np.quantile(values, interval_ends)
        ends |= {f"{name}_low": float(low), f"{name}_high": float(high)}
    return ends


# --- The verdict ------------------------------------------------------------------------------


def compared_scores_of(published: dict[str, dict[str, float]],
                       scores: dict[str, dict[str, float]]) -> list[dict[str, object]]:
    """Each published score beside the one made again, None where it wasn't, and the difference
    as a share of the published score. A gap under a billionth of the root mean squared
    error, or of 1 for a score that isn't in the Target's units, is rounding and counts as
    0."""
    in_target_units = ("median_error", "p90_error", "bias", "mean_absolute", "root_mean")
    compared = []
    for part, measures in published.items():
        for measure, value in measures.items():
            again = scores.get(part, {}).get(measure, math.nan)
            row = {"part": part, "measure": measure, "published": value, "reproduced": None,
                   "difference": None}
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


def score_differences_of(compared: list[dict[str, object]], tolerance: float) -> list[str]:
    """A sentence for each score further from the published one than `tolerance` allows."""
    sentences = []
    for row in compared:
        name = f"{row['measure']} on {row['part'].capitalize()}"
        if row["reproduced"] is None:
            sentences.append(f"{name} couldn't be worked out again.")
        elif row["difference"] > tolerance:
            sentences.append(f"{name} is {row['reproduced']:.10g} here and was published as "
                             f"{row['published']:.10g}.")
    return sentences


def verdict_of(differences: list[str], apart: list[str], count: int) -> str:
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
    print("\nEach difference is a share of the published score: 0.01 is 1% of it.")
    print(f"\n{'part':<13}{'score':<30}{'published':>16}{'made again':>16}{'difference':>12}")
    for row in compared:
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
            named = f" ({furthest['measure']} on {furthest['part'].capitalize()})"
        print(f"\nLargest difference, as a share of the published score: {largest:.1e}{named}")
    scores = []
    for row in compared:
        scores.append({name: row[name] for name in ("part", "measure", "published",
                                                    "reproduced")})
    path.write_text(json.dumps({"model": model, "verdict": verdict, "differences": differences,
                                "largest_difference": largest, "scores": scores},
                               ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"This result is also in {path.name}.\n{verdict}")
