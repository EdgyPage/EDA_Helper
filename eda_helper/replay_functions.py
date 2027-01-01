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
  None where the Split has no weights; once `load_cleaning_scripts` has run, the file and the
  function of each Raw data source's Cleaning script (`clean_functions`), and why any can't be
  run (`cleaning_stopped`); and, once `note_targets_and_units` has run, each row's Target and
  Unit;
- `columns`, each cleaned column by name, one row for each row of `split`;
- `linked_split` and `linked`, the same two of another dataset that the model reads columns of,
  until `add_linked_columns` has added those to `columns`. This `split` has only each row's
  place in the Raw data and what its Cleaning scripts add;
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
from dataclasses import replace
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
from .cache import (COORDINATE_LIMITS, _date_values, exact_quantiles, stated_sample)
from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN
from .cleaning import clean_function_of
from .encodings import (identifier_length_of, identifier_prefix_of, target_encoding_of)
from .features import (CLIPPING_QUANTILES, _SPLINE_KNOT_COUNT, _bin_numbers, _spline_basis,
                       distinct_columns_of, flag_cells_of, flag_read_of,
                       term_cross_products_of)
from .group_features import (group_aggregates, lagged_features,
                             training_group_means_and_deviations)
from .interactions import RuleCondition, _saved_category_codes, rule_indicator_of
from .intervals import unit_codes_of
from .links import (COUNT_SUMMARY, _matches_among, any_holds_only_dates, cutoff_bounds_of,
                    link_codes_of, rests_on_a_date, rows_at, summaries_of)
from .locations import (SITE_COLUMNS, fit_location_clusters, grid_cells, haversine_km,
                        nearest_sites)
from .missing_data import (MISSING_LEVEL, MISSING_LEVEL_FILL, _fill_value_of,
                           indicator_name)
from .model_cards import _placed_values_filled_in, target_signal, with_top_levels
from .paths import SPLIT_UNITS_FILE
from .read import (ASSUMED_FREE_BYTES, _average_line_bytes, _chunks_of_one_csv,
                   _mark_missing_values, rows_per_chunk)
from .reduction import (NEIGHBOUR_SAMPLE_ROWS, _batch_rows_of, _Blocks, _design_block,
                        _intrinsic_dimension_of, _neighbour_levels_of, _neighbour_weights_of,
                        _number_scale_of, _Predictor, _scores_of)
from .refusals import Refused
from .run_log.lineage import script_hash_of
from .segments import _resampled_aucs_of, p90_miss_of
from .split import unit_codes_for
from .streamed_fits import (_chunk_rows_of, _irls_solution, _least_squares_triangle,
                            _merged_triangle, _solution_of, _terms_in,
                            independent_generated_terms)
from .suite_models import (COX_ITERATIONS, ELASTIC_NET_ITERATIONS, KNN_WORKING_MEGABYTES,
                           MOST_ITERATIONS, ORDERED_LOGIT_ITERATIONS, _calibrated_linear_svm,
                           _cox_terms_of, _huber_fit, _kernel_columns_fitted_on,
                           _level_ranks_of, _linear_svr, _log_losses_of, _OrderedLogit,
                           _pooled_predictors_of, complete_follow_up_of, least_loss_line_of)
from .suite_transforms import (_arithmetic_combination_of, _box_cox_of, _commonest_joined_of,
                               _days_since, _joint_codes_of, _slopes_by_level, _yeo_johnson_of,
                               fitted_power_of, numbers_of, ranked_training_levels_of,
                               smeared_means, straightened_columns_of, straightened_values_of,
                               training_centers_of)
from .survival import COX_TIES, _harrell_c, durations_of
from .text_features import basic_features_of, fit_bag_of_words, fit_tfidf
from .units import SECONDS, keyed_rows_of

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


def csv_blocks_of(handle: io.BufferedIOBase, file_name: str, names: list[str], rows: int
                  ) -> Iterator[dict[str, np.ndarray]]:
    """The columns `names` of an opened CSV file, every value as its text, `rows` rows at a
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
            block = list(islice(lines, rows))
            while block:
                read = {}
                for name, place in places.items():
                    read[name] = np.array([line[place] if place < len(line) else ""
                                           for line in block], dtype=object)
                yield read
                block = list(islice(lines, rows))


def name_order_of(name: str) -> list[str | int]:
    """What a file's name sorts by: orders-10.csv comes after orders-9.csv."""
    return [int(piece) if piece.isdigit() else piece for piece in re.split(r"(\d+)", name)]


def opened_csv_files_of(path: Path) -> Iterator[tuple[str, io.BufferedIOBase]]:
    """A Raw data file, opened, with its name: a CSV file, or each CSV file in a zip, in name
    order."""
    if path.suffix.lower() != ".zip":
        with path.open("rb") as handle:
            yield path.name, handle
        return
    with zipfile.ZipFile(path) as archive:
        # A Mac adds the folder __MACOSX, which holds no data.
        members = [name for name in archive.namelist()
                   if name.lower().endswith(".csv") and not name.startswith("__MACOSX/")]
        for name in sorted(members, key=name_order_of):
            with archive.open(name) as handle:
                yield name, handle


def raw_blocks_of(path: Path, names: list[str], first: int,
                  script: tuple[str, Callable[[pd.DataFrame], pd.DataFrame]] | None
                  ) -> Iterator[pd.DataFrame]:
    """The columns `names` of a Raw data file as text, NULL and empty as missing, a block of
    rows at a time. The blocks are prepare's, since what is read can depend on them. `script` is
    the file and the function of the source's Cleaning script, or None. The function gets each
    block whole, with its rows numbered on from `first`, and a row it drops is missing
    throughout."""
    try:
        for file_name, handle in opened_csv_files_of(path):
            rows = rows_per_chunk(_average_line_bytes(handle), ASSUMED_FREE_BYTES)
            if script is None:
                for block in csv_blocks_of(handle, file_name, names, rows):
                    table = pd.DataFrame(block, dtype=object)
                    _mark_missing_values(table)
                    yield table
                continue
            for table in _chunks_of_one_csv(file_name, handle, rows):
                places = pd.RangeIndex(first, first + len(table))
                first += len(table)
                table.index = places
                _mark_missing_values(table)
                yield cleaned_block_of(table, names, script, file_name)
    except (UnicodeDecodeError, csv.Error, zipfile.BadZipFile, pd.errors.ParserError, Refused,
            OSError):
        raise ValueError(f"{path.name} can't be read as the CSV data it was in the run.")


def cleaned_block_of(table: pd.DataFrame, names: list[str],
                     script: tuple[str, Callable[[pd.DataFrame], pd.DataFrame]],
                     file_name: str) -> pd.DataFrame:
    """The columns `names` of `table`, a block of the file `file_name`, once the function of
    `script` has run on it, a row for each it had."""
    script_file, clean = script
    named = f"The Data packet's copy of the Cleaning script {script_file}"
    places = table.index
    try:
        cleaned = clean(table).reindex(places)
        absent = [name for name in names if name not in cleaned.columns]
    except Exception as error:
        raise ValueError(f"{named} stopped with an error on {file_name} "
                         f"({error_text_of(error)}).")
    if absent:
        raise ValueError(f'{named} gave no column named "{absent[0]}" for {file_name}, which '
                         "this script needs.")
    return cleaned[names]


def error_text_of(error: BaseException) -> str:
    """What Python calls `error`, and what it says, on one line."""
    return " ".join(f"{type(error).__name__}: {error}".split()).removesuffix(".")


def typed_split_block_of(block: dict[str, np.ndarray], sources: list[str],
                         clean_dataset: str | None, numbers: dict[str, type]
                         ) -> dict[str, np.ndarray]:
    """One block of the file `read_split` reads, `clean_dataset`'s rows alone where it is
    given: the place of each row's source in `sources` and
    of its part of the Split, -1 for none; the columns `numbers` names as those types; and each
    other as whether it says "True"."""
    if clean_dataset is not None:
        own = block.pop("clean_dataset") == clean_dataset
        block = {name: text[own] for name, text in block.items()}
    parts = pd.Index(["training", "validation", "confirmation"])
    typed = {"source": pd.Index(sources).get_indexer(block["source"]),
             "part": parts.get_indexer(block["part"])}
    for name, text in block.items():
        if name in numbers:
            typed[name] = text.astype(numbers[name])
        elif name not in typed:
            typed[name] = text == "True"
    return typed


def rows_file_columns_of(path: Path, sources: list[str], clean_dataset: str | None,
                         marks: list[str], numbers: dict[str, type]) -> dict[str, np.ndarray]:
    """The Data packet's file at `path`: each row's place in the Raw data (`source`, `row`) and
    its `part`, with the columns `marks`, each a yes or no, and `numbers`, by their types.
    `clean_dataset` picks one dataset's rows where the file holds several."""
    if not path.is_file():
        raise ValueError(f"{path.name} isn't in the Data packet, so this script can't tell "
                         "which rows the model was fitted on.")
    numbers = {"row": np.int64} | numbers
    names = ["source", "part", *numbers, *marks]
    if clean_dataset is not None:
        names.append("clean_dataset")
    found = {name: [] for name in names}
    with path.open("rb") as handle:
        for block in csv_blocks_of(handle, path.name, names, rows=20_000):
            typed = typed_split_block_of(block, sources, clean_dataset, numbers)
            for name, values in typed.items():
                found[name].append(values)
    split = {name: np.concatenate(blocks) for name, blocks in found.items() if blocks}
    if not split:
        raise ValueError(f"{path.name} has no row of the data this model was fitted on.")
    return split


def read_linked_rows(path: Path, *, sources: list[str], clean_dataset: str
                     ) -> dict[str, np.ndarray]:
    """Each row of another dataset, `clean_dataset`, as its place in that dataset's Raw data,
    from the Data packet's file at `path`."""
    split = rows_file_columns_of(path, sources, clean_dataset, [], {})
    return {name: split[name] for name in ("source", "row")}


def read_split(path: Path, *, sources: list[str], clean_dataset: str | None, left_out: bool,
               weighted: bool, read_by: str, baseline_read_by: str,
               split_unit: str | None = None) -> dict[str, np.ndarray | None]:
    """Read each row's place in the Raw data and its part of the Split from the Data packet's
    file at `path`. `clean_dataset` picks one dataset's rows where the file holds several.
    `read_by` is the file's column of the rows the run fitted this model on or scored it on, and
    `baseline_read_by` that of the baseline it is measured against. `split_unit` is its column
    of the Unit each row was split by, given where the run kept a row's copies as one Unit."""
    numbers = {}
    if weighted:
        numbers["weight"] = np.float64
    if split_unit is not None:
        numbers[split_unit] = np.int64
    marks = list(dict.fromkeys([read_by, baseline_read_by]))
    if left_out:
        marks.append("left_out")
    split = rows_file_columns_of(path, sources, clean_dataset, marks, numbers)
    split |= {"is_read": split[read_by], "is_read_by_baseline": split[baseline_read_by]}
    split.setdefault("left_out", np.zeros(len(split["row"]), dtype=bool))
    split.setdefault("weight", None)
    if split_unit is not None:
        split["split_units"] = split[split_unit]
    return split


def keep_branch_rows(path: Path, split: dict[str, np.ndarray | None], *, sources: list[str],
                     clean_dataset: str | None, branch_by: str, branch: int) -> None:
    """Leave out of `split` each row that isn't of the model's own category, as the run did, so
    that nothing is learned from it or scored on it. `branch_by` is the column of the Data
    packet's file at `path` that numbers the category search each row is of, 0 for none, and
    `branch` this model's. `sources` and `clean_dataset` are as `read_split` was given them."""
    numbered = rows_file_columns_of(path, sources, clean_dataset, [], {branch_by: np.int64})
    is_own = numbered[branch_by] == branch
    split["left_out"] = split["left_out"] | ~is_own
    for mark in ("is_read", "is_read_by_baseline"):
        split[mark] = split[mark] & is_own


def read_dataset_rows(path: Path, *, sources: list[str], clean_dataset: str | None,
                      left_out: bool, split_units: bool = False) -> dict[str, np.ndarray]:
    """Each row of a Clean dataset as its place in the Raw data (`source`, `row`), its `part` of
    the Split and whether the Split left it out (`left_out`), from the Data packet's file at
    `path`. `clean_dataset` picks one dataset's rows where the file holds several. With
    `split_units`, the Unit the Split kept each row with is there too, by number."""
    split = rows_file_columns_of(path, sources, clean_dataset, ["left_out"] if left_out else [],
                                 {"split_units": np.int64} if split_units else {})
    split.setdefault("left_out", np.zeros(len(split["row"]), dtype=bool))
    return split


def read_clean_rows(study: Path, *, clean_dataset: str, left_out: bool,
                    split_units: bool = False) -> dict[str, np.ndarray]:
    """Each row's `part` of the Split and whether the Split left it out (`left_out`), from the
    Clean dataset itself, where the run kept no list of its Raw data rows. `row` numbers
    them. With `split_units`, the Unit the Split kept each row with is there too."""
    folder = study / clean_dataset
    rows = clean_index_of(folder)["rows"]
    names = {PART_COLUMN: {"type": "categorical"}}
    if left_out:
        names[LEFT_OUT_COLUMN] = {"type": "boolean"}
    held = clean_dataset_columns(folder, names, rows)
    is_left_out = np.zeros(rows, dtype=bool)
    if left_out:
        is_left_out = held[LEFT_OUT_COLUMN].isin([True]).to_numpy()
    split = {"row": np.arange(rows), "part": held[PART_COLUMN].cat.codes.to_numpy(),
             "left_out": is_left_out}
    if split_units:
        split["split_units"] = np.load(folder / SPLIT_UNITS_FILE, allow_pickle=False)
    return split


def read_clean_columns(study: Path, split: dict[str, object], differences: list[str], *,
                       clean_dataset: str, columns: list[str]) -> dict[str, pd.Series]:
    """Each of `columns` as the Clean dataset holds it, already cleaned, where the run kept no
    list of the Raw data files it came from."""
    tell(differences, f"The run doesn't say which Raw data rows {clean_dataset} came from. So "
                      "this starts from that Clean dataset, and the cleaning wasn't checked, "
                      "since it wasn't made again.")
    folder = study / clean_dataset
    listed = clean_index_of(folder)["columns"]
    types = {entry["name"]: {"type": entry["type"]} for entry in listed
             if entry["name"] in columns}
    return clean_dataset_columns(folder, types, len(split["row"]))


def clean_index_of(folder: Path) -> dict[str, object]:
    """The list of columns and the count of rows of the Clean dataset in `folder`."""
    if not (folder / "columns.json").is_file():
        raise ValueError(f"The Clean dataset {folder.name} was not found in the folder "
                         f"{folder.parent.resolve()}. If the Study is somewhere else, run the "
                         "script again with the Study's folder after its name, in quotes.")
    return json.loads((folder / "columns.json").read_text(encoding="utf-8"))


def typed_values_of(text: np.ndarray, column: dict[str, object], codes: dict[str, int]
                    ) -> np.ndarray:
    """A column's text cleaned as the run cleaned it: a number, a date, or its level's place in
    `codes`, which gains each new level of a category as it first appears. Text that can't be
    read as the column's type is missing (NaN, NaT or -1). Each different text is read once, but
    for dates: pandas reads a time with no zone by the zone of the time before it."""
    kind = column["type"]
    if kind in ("date", "timestamp"):
        times = pd.Series(text, dtype=object)
        return _date_values(times.mask(times.isin(column.get("missing", []))), column)
    places, different = pd.factorize(text)
    texts = pd.Series(different, dtype=object)
    present = ~texts.isin(column.get("missing", [])).to_numpy()
    if kind in ("numeric", "integer", *COORDINATE_LIMITS):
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
        elif kind in COORDINATE_LIMITS:
            # A latitude or longitude of 0 is most often a place nobody filled in.
            values[(values == 0) | (np.abs(values) > COORDINATE_LIMITS[kind])] = np.nan
        missing = np.nan
    else:
        missing = -1
        values = np.full(len(different), missing)
        for place in np.flatnonzero(present):
            level = different[place]
            if kind == "boolean":
                level = level.strip().lower()
            elif kind != "ordinal":
                codes.setdefault(level, len(codes))
            values[place] = codes.get(level, missing)
    # A missing text's place is -1, which reads the last value.
    return np.append(values, missing)[places]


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


def cleaned_raw_columns(study: Path, split: dict[str, object],
                        sources: dict[str, dict[str, str]],
                        columns: dict[str, dict[str, object]]) -> dict[str, pd.Series]:
    """Each of `columns` read from the Raw data and cleaned, for the rows of `split`, by the
    source's Cleaning script first where `split` has one. A row the Raw data no longer holds is
    missing throughout."""
    starts = dict.fromkeys(("numeric", "integer", *COORDINATE_LIMITS), np.nan)
    starts |= dict.fromkeys(("date", "timestamp"), np.datetime64("NaT", "s"))
    values = {name: np.full(len(split["row"]), starts.get(column["type"], -1))
              for name, column in columns.items()}
    codes = {name: starting_codes_of(column) for name, column in columns.items()}
    for source, (source_name, files) in enumerate(sources.items()):
        script = split.get("clean_functions", {}).get(source_name)
        rows = np.flatnonzero(split["source"] == source)
        # A Cleaning script can put the rows of a block in another order, which prepare kept.
        rows = rows[np.argsort(split["row"][rows], kind="stable")]
        numbers = split["row"][rows]
        first = 0
        for file in files:
            for block in raw_blocks_of(study / file, list(columns), first, script):
                low, high = np.searchsorted(numbers, [first, first + len(block)])
                own = np.sort(rows[low:high])
                for name, column in columns.items():
                    text = block[name].to_numpy(dtype=object)[split["row"][own] - first]
                    values[name][own] = typed_values_of(text, column, codes[name])
                first += len(block)
    return {name: finished_column_of(values[name], column, list(codes[name]))
            for name, column in columns.items()}


def clean_dataset_columns(folder: Path, columns: dict[str, dict[str, object]], rows: int
                          ) -> dict[str, pd.Series]:
    """Each of `columns` as the run's Clean dataset in `folder` holds it, already cleaned, for
    its `rows` rows."""
    found = {}
    try:
        listed = clean_index_of(folder)["columns"]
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


def changed_files_of(study: Path, sources: dict[str, dict[str, str]]) -> list[str]:
    """Each Raw data file that is there and has changed since the run. `sources` holds each
    file's SHA-256 hash, a fingerprint that changes if one byte does."""
    changed = []
    for files in sources.values():
        for file, published in files.items():
            if (study / file).is_file():
                with (study / file).open("rb") as handle:
                    if hashlib.file_digest(handle, "sha256").hexdigest() != published:
                        changed.append(file)
    return changed


def added_files_of(study: Path, sources: dict[str, dict[str, str]]) -> list[str]:
    """Each CSV file added to a folder of `sources` since the run."""
    added = []
    for source, files in sources.items():
        for path in sorted((study / source).glob("*")):
            file = f"{source}/{path.name}"
            if path.suffix.lower() == ".csv" and file not in files:
                added.append(file)
    return added


def load_cleaning_scripts(packet: Path, split: dict[str, object], differences: list[str],
                          *, scripts: dict[str, dict[str, str]]) -> None:
    """Add to `split` the file and the function of the Cleaning script of each Raw data source
    in `scripts` (`clean_functions`), from the Data packet, and why each one that can't be run
    can't (`cleaning_stopped`). Name each that isn't as prepare ran it, by its hash."""
    split["clean_functions"], split["cleaning_stopped"] = {}, []
    for source, script in scripts.items():
        file = packet / script["file"]
        if not file.is_file():
            split["cleaning_stopped"].append(
                f"The Cleaning script {script['file']} was not found in the Data packet")
            continue
        if script_hash_of(file) != script["sha256"]:
            tell(differences, f"The Cleaning script {script['file']} has changed since prepare "
                              "ran it. This runs it as it is now.")
        try:
            split["clean_functions"][source] = (script["file"], clean_function_of(file))
        except Refused as refusal:
            why = "it has no function `clean`"
            if refusal.__context__ is not None:
                why = error_text_of(refusal.__context__)
            split["cleaning_stopped"].append(
                f"The Data packet's copy of the Cleaning script {script['file']} can't be run "
                f"({why})")


def say_which_files_changed(study: Path, differences: list[str],
                            sources: dict[str, dict[str, str]], clean_dataset: str
                            ) -> list[str]:
    """Say which Raw data files of `clean_dataset` have changed since the run, were added since
    or are the ones it read. Return those that are missing."""
    changed = changed_files_of(study, sources)
    for file in changed:
        tell(differences, f"Of the Raw data of {clean_dataset}, {file} has changed since the "
                          "run read it.")
    for file in added_files_of(study, sources):
        tell(differences, f"Of the Raw data of {clean_dataset}, {file} wasn't there when the "
                          "run read that folder, so this script leaves it out.")
    listed = []
    for files in sources.values():
        listed += files
    absent = [file for file in listed if not (study / file).is_file()]
    unchanged = len(listed) - len(changed) - len(absent)
    if unchanged == len(listed):
        print(f"Each Raw data file of {clean_dataset} is the one the run read.")
    elif unchanged:
        print(f"Raw data files of {clean_dataset} that are as the run read them: "
              f"{unchanged:,} of {len(listed):,}.")
    return absent


def read_columns(study: Path, split: dict[str, object], differences: list[str], *,
                 sources: dict[str, dict[str, str]], clean_dataset: str,
                 columns: dict[str, dict[str, object]]) -> dict[str, pd.Series]:
    """Read and clean `columns` from the Raw data of `clean_dataset`, and say of its files which
    are as the run read them, by each one's hash in `sources`. Where a file or a Cleaning script
    isn't found or can't be used, start from the Clean dataset instead."""
    stopped = []
    absent = say_which_files_changed(study, differences, sources, clean_dataset)
    if absent:
        stopped.append(f"Of the Raw data of {clean_dataset}, {', '.join(absent)} was not found "
                       "in the Study's folder")
    stopped += split.get("cleaning_stopped", [])
    if not stopped:
        try:
            return cleaned_raw_columns(study, split, sources, columns)
        except ValueError as error:
            stopped.append(str(error).removesuffix("."))
    why = ". ".join(stopped)
    if not (study / clean_dataset).is_dir():
        raise ValueError(f"{why}. This script looked in the folder {study.resolve()} for the "
                         f"Clean dataset {clean_dataset} instead, and it was not found there. "
                         "If the Study is somewhere else, run the script again with the "
                         "Study's folder after its name, in quotes.")
    tell(differences, f"{why}. So this makes the model again from the Clean dataset "
                      f"{clean_dataset}, and the cleaning wasn't checked, since it wasn't made "
                      "again.")
    return clean_dataset_columns(study / clean_dataset, columns, len(split["row"]))


# --- Reading another dataset onto the rows ----------------------------------------------------


def add_linked_columns(columns: dict[str, pd.Series], linked: dict[str, pd.Series], *,
                       dataset: str, keys: list[str], known_at: str | None,
                       rows_that_read: int, rows_on_a_date: int = 0,
                       outcome_time: str | None = None, earlier_cutoff: str | None = None,
                       last_values: dict[str, str] | None = None,
                       levels_kept: dict[str, dict[str, object]] | None = None,
                       summaries: dict[str, dict[str, str | None]] | None = None) -> None:
    """Add what the columns `linked` of another dataset, `dataset`, say of each row
    (`join_linked_columns`). Say how many rows read one, and how many read one of the cutoff's
    own day, beside the run's `rows_that_read` and `rows_on_a_date`."""
    if last_values is None:
        last_values = {}
    if levels_kept is None:
        levels_kept = {}
    if summaries is None:
        summaries = {}
    counts, is_on_a_date = join_linked_columns(
        columns, linked, keys=keys, known_at=known_at, outcome_time=outcome_time,
        earlier_cutoff=earlier_cutoff, last_values=last_values, levels_kept=levels_kept,
        summaries=summaries)
    counted = [name for name, made in summaries.items() if made["kind"] == COUNT_SUMMARY]
    gets = [f"0 in {name}" for name in counted]
    if last_values or len(summaries) > len(counted):
        gets = ["missing values", *gets]
    say_rows_matched(dataset, counts, int(is_on_a_date.sum()), gets, rows_that_read,
                     rows_on_a_date)


def join_linked_columns(columns: dict[str, pd.Series], linked: dict[str, pd.Series], *,
                        keys: list[str], known_at: str | None, outcome_time: str | None,
                        earlier_cutoff: str | None, last_values: dict[str, str],
                        levels_kept: dict[str, dict[str, object]],
                        summaries: dict[str, dict[str, str | None]]
                        ) -> tuple[np.ndarray, np.ndarray]:
    """Add what the columns `linked` of another dataset say of each row: of its rows with the
    same `keys`, known by `known_at` before the row's cutoff, or dated its own day where either
    has no hour, the value of each column of `last_values` in the last one, by the name to give
    it, and each of `summaries`, by its name, as its kind and the column it is of. With no
    `known_at`, its values never change. Return how many each row read, and whether the last of
    those is of the cutoff's own day."""
    codes = link_codes_of(columns, linked, keys)
    known = None if known_at is None else linked[known_at]
    times = [] if known_at is None else [known]
    cutoffs = np.zeros(len(codes.targets), dtype=SECONDS)
    earliest = cutoffs
    if outcome_time is not None:
        earliest, cutoffs = cutoff_bounds_of(columns, outcome_time, earlier_cutoff)
        times += [columns[name] for name in (outcome_time, earlier_cutoff) if name is not None]
    keyed = keyed_rows_of(codes.linked, codes.count,
                          None if known is None else known.to_numpy(dtype=SECONDS))
    matches = _matches_among(keyed, codes.targets, cutoffs)
    is_on_a_date = np.zeros(len(cutoffs), dtype=bool)
    if known is not None:
        is_on_a_date = rests_on_a_date(matches.last_rows, known, earliest)
    for source, name in last_values.items():
        columns[name] = rows_at(linked[source], matches.last_rows)
        if source in levels_kept:
            kept = levels_kept[source]
            columns[name] = with_top_levels(columns[name], kept["levels"], kept["other"])
    numbers = {made["column"]: numbers_of(linked[made["column"]])
               for made in summaries.values() if made["column"] is not None}
    # A date with no hour gives the time since the last row in whole days.
    found = {(each.kind, each.column): each.values for each in summaries_of(
        matches, numbers, known, cutoffs, in_days=any_holds_only_dates(times))}
    for name, made in summaries.items():
        columns[name] = pd.Series(found[made["kind"], made["column"]])
    return matches.counts, is_on_a_date


def say_rows_matched(dataset: str, counts: np.ndarray, on_a_date: int, gets: list[str],
                     rows_that_read: int, rows_on_a_date: int) -> None:
    """Say how many rows read a row of `dataset`, given how many each did (`counts`), and how
    many read one of the cutoff's own day (`on_a_date`), beside the run's numbers; and what a
    row that read none `gets`."""
    read = int((counts > 0).sum())
    print(f"{read:,} of {len(counts):,} rows read at least one row of {dataset}, "
          f"{beside_the_run_s(read, rows_that_read)}.")
    if on_a_date or rows_on_a_date:
        rows = "row" if on_a_date == 1 else "rows"
        print(f"  {on_a_date:,} {rows} read one dated the cutoff's own day, where either has "
              f"no hour, {beside_the_run_s(on_a_date, rows_on_a_date)}.")
    if read < len(counts):
        print(f"  A row that read none gets {', and '.join(gets)}.")


def beside_the_run_s(count: int, published: int) -> str:
    """How `count` compares with the run's own, `published`, as the end of a sentence."""
    if count == published:
        return "as many as in the run"
    return f"where the run had {published:,}"


# --- Making the features ----------------------------------------------------------------------


def targets_and_units_of(columns: dict[str, pd.Series], target: str, unit: str | None
                         ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Each row's `target`, as a number or its class's place; its Unit, each row its own where
    `unit` names no column; and whether it holds both."""
    values = columns[target]
    if isinstance(values.dtype, pd.CategoricalDtype):
        values = values.cat.codes.where(values.notna(), np.nan)
    values = values.to_numpy(dtype=np.float64)
    present = ~np.isnan(values)
    units = np.arange(len(values))
    if unit is not None:
        present &= columns[unit].notna().to_numpy()
        units = columns[unit].to_numpy()
        if isinstance(columns[unit].dtype, pd.CategoricalDtype):
            units = columns[unit].cat.codes.to_numpy()
    return values, units, present


def note_targets_and_units(columns: dict[str, pd.Series], split: dict[str, object], *,
                           target: str, unit: str | None, split_unit: str | None = None
                           ) -> None:
    """Add to `split` each row's Target, as a number or its class's place (`target`), its Unit
    by the column `unit` (`units`) and by the column the Split kept whole (`split_units`, which
    `read_split` has read already where the run kept a row's copies as one Unit), and whether a
    fill is learned from it (`is_filled_from`)."""
    values, units, present = targets_and_units_of(columns, target, unit)
    split["target"], split["units"] = values, unit_codes_of(units)
    if "split_units" not in split:
        split["split_units"] = unit_codes_for(columns, split_unit, len(values))
    split["is_filled_from"] = present & training_rows_of(split)


def training_rows_of(split: dict[str, object]) -> np.ndarray:
    """Which rows are in Training and weren't left out by the Split."""
    return (split["part"] == 0) & ~split["left_out"]


def training_numbers_of(columns: dict[str, pd.Series], split: dict[str, object],
                        source: str) -> np.ndarray:
    """The numbers of `source` that Training rows hold."""
    values = columns[source].to_numpy()[training_rows_of(split)]
    values = values[~np.isnan(values)]
    if not len(values):
        raise ValueError(f"{source} has no value on any Training row, so nothing can be "
                         "learned from it.")
    return values


def filled_numbers_of(columns: dict[str, pd.Series], split: dict[str, object], source: str,
                      fill: str | None) -> np.ndarray:
    """The numbers of `source`, those missing given its Training "mean", "median" or "mode" by
    `fill`, or left missing where it is None."""
    values = columns[source].to_numpy(dtype=np.float64)
    if fill is None:
        return values
    known = values[split["is_filled_from"] & ~np.isnan(values)]
    if not len(known):
        raise ValueError(f"{source} has no value on any Training row, so its missing values "
                         "can't be filled.")
    return np.where(np.isnan(values), _fill_value_of(known, fill), values)


def add_day_of_week(columns: dict[str, pd.Series], *, name: str, source: str) -> None:
    """Add the day of the week of the date `source`, as a category from Monday to Sunday."""
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    columns[name] = pd.Series(pd.Categorical(columns[source].dt.day_name(), categories=days))


def add_was_missing(columns: dict[str, pd.Series], *, name: str, source: str) -> None:
    """Add whether `source` is missing, as a yes/no column."""
    is_missing = columns[source].isna().to_numpy()
    columns[name] = pd.Series(pd.Categorical(is_missing, categories=[False, True]))


def add_box_cox(columns: dict[str, pd.Series], *, name: str, source: str, power: float) -> None:
    """Add the Box–Cox transform of the number `source`: its log for a `power` of 0, its square
    root for 0.5, 1 over it for -1, and (x^power - 1) / power for any other."""
    with np.errstate(divide="ignore", invalid="ignore"):
        columns[name] = pd.Series(_box_cox_of(columns[source].to_numpy(), power))


def add_yeo_johnson(columns: dict[str, pd.Series], *, name: str, source: str, power: float
                    ) -> None:
    """Add the Yeo–Johnson transform of the number `source`, which takes zeros and negatives
    too."""
    columns[name] = pd.Series(_yeo_johnson_of(columns[source].to_numpy(), power))


def add_days_since(columns: dict[str, pd.Series], *, name: str, source: str, first_date: str
                   ) -> None:
    """Add the whole days from `first_date` to the date `source`."""
    columns[name] = pd.Series(_days_since(columns[source], pd.Timestamp(first_date)))


def add_combination(columns: dict[str, pd.Series], *, name: str, numbers: list[str],
                    operation: str) -> None:
    """Add the "ratio", "difference", "product" or "sum" of the columns `numbers`, in order. A
    ratio is missing where it would divide by 0."""
    columns[name] = pd.Series(_arithmetic_combination_of(
        operation, [columns[number].to_numpy() for number in numbers]))


def add_date_part(columns: dict[str, pd.Series], *, name: str, source: str, part: str) -> None:
    """Add one `part` of the date `source` as a number, missing where the date is."""
    dates = columns[source].dt
    if part == "month":
        values = dates.month
    elif part == "quarter":
        values = dates.quarter
    elif part == "week of year":
        values = dates.isocalendar().week
    elif part == "hour":
        values = dates.hour
    else:
        values = dates.day_of_week >= 5
    numbers = pd.Series(values).astype("Float64").to_numpy(dtype=np.float64, na_value=np.nan)
    columns[name] = pd.Series(np.where(columns[source].isna(), np.nan, numbers))


def add_days_between(columns: dict[str, pd.Series], *, name: str, start: str, end: str) -> None:
    """Add the whole days from the date `start` to the date `end`, below 0 where `end` comes
    first."""
    days = columns[end].dt.normalize() - columns[start].dt.normalize()
    columns[name] = days.dt.days.astype(np.float64)


def add_holiday_mark(columns: dict[str, pd.Series], *, name: str, source: str,
                     dates: list[str]) -> None:
    """Add 1 where the date `source` is one of the holidays `dates`, and 0 elsewhere."""
    marked = columns[source].dt.normalize().isin(pd.to_datetime(dates))
    columns[name] = pd.Series(np.where(columns[source].isna(), np.nan, marked))


def add_missing_mark(columns: dict[str, pd.Series], *, name: str, source: str) -> None:
    """Add 1 where the number `source` is missing, and 0 elsewhere."""
    columns[name] = columns[source].isna().astype(np.float64)


def add_zero_flag(columns: dict[str, pd.Series], *, name: str, source: str) -> None:
    """Add 1 where the number `source` is zero, and 0 elsewhere."""
    columns[name] = pd.Series(flag_read_of(numbers_of(columns[source])))


def add_flag_above(columns: dict[str, pd.Series], *, name: str, source: str, cut: float
                   ) -> None:
    """Add 1 where the number `source` is above `cut`, and 0 elsewhere. A value equal to `cut`
    counts as not above it."""
    columns[name] = pd.Series(flag_read_of(numbers_of(columns[source]), cut))


def add_flags_together(columns: dict[str, pd.Series], *, name: str, sources: list[str],
                       cuts: dict[str, float]) -> None:
    """Add one category with a level for each way the yes/no columns and numbers `sources`
    meet, missing a side of its own. Each number is cut in two at its value in `cuts`, and one
    equal to it counts as not above it."""
    values = {source: numbers_of(columns[source]) for source in sources}
    columns[name] = pd.Series(flag_cells_of(sources, values, cuts))


def add_clipped(columns: dict[str, pd.Series], split: dict[str, object], *, name: str,
                source: str, fill: str | None = None) -> None:
    """Add the number `source` with its lowest 1 in 100 raised, and its highest 1 in 100
    lowered, to where those begin on Training rows."""
    low, high = exact_quantiles(training_numbers_of(columns, split, source),
                                list(CLIPPING_QUANTILES))
    columns[name] = pd.Series(np.clip(filled_numbers_of(columns, split, source, fill), low,
                                      high))


def add_quantile_bins(columns: dict[str, pd.Series], split: dict[str, object], *, name: str,
                      source: str, bins: int, fill: str | None = None) -> None:
    """Add which of `bins` equally filled ranges each number of `source` falls in. The ranges
    are cut on Training rows."""
    edges = exact_quantiles(training_numbers_of(columns, split, source),
                            np.linspace(0, 1, bins + 1).tolist())
    values = filled_numbers_of(columns, split, source, fill)
    codes = _bin_numbers(values, np.asarray(edges[1:-1]))
    columns[name] = pd.Series(pd.Categorical.from_codes(
        np.where(np.isnan(values), -1, codes), [str(number) for number in range(bins)],
        ordered=True))


def add_splines(columns: dict[str, pd.Series], split: dict[str, object], *,
                names: list[str], source: str, fill: str | None = None) -> None:
    """Add the columns `names`, whose mixes give any smooth curve of the number `source` that
    bends at its Training thirds."""
    knots = np.asarray(exact_quantiles(training_numbers_of(columns, split, source),
                                       np.linspace(0, 1, _SPLINE_KNOT_COUNT).tolist()))
    curves = _spline_basis(filled_numbers_of(columns, split, source, fill), knots, 100_000)
    # Each row's curves add up to 1, so the last says nothing the others don't.
    for place, name in enumerate(names):
        columns[name] = pd.Series(curves[:, place].copy())


def add_level_counts(columns: dict[str, pd.Series], split: dict[str, object], *, name: str,
                     source: str) -> None:
    """Add how many Training rows hold each row's level of `source`. Missing counts as a level
    of its own."""
    levels = pd.factorize(columns[source])[0] + 1
    training = training_rows_of(split)
    columns[name] = pd.Series(np.bincount(levels[training], minlength=levels.max() + 1)[levels]
                              .astype(np.float64))


def add_group_count(columns: dict[str, pd.Series], split: dict[str, object], *, name: str,
                    source: str) -> None:
    """Add how many Training rows are in each row's group of `source`, missing where the group
    is."""
    add_level_counts(columns, split, name=name, source=source)
    columns[name] = columns[name].mask(columns[source].isna())


def add_group_summaries(columns: dict[str, pd.Series], split: dict[str, object], *,
                        names: list[str], source: str, group: str, fill: str | None = None
                        ) -> None:
    """Add three columns `names`: the mean of `source` over the Training rows of each row's
    `group`, how far the row is above it, and the share of those rows that are below it."""
    fills = {}
    if fill is not None:
        missing = columns[source].isna().to_numpy()
        if missing.any():
            fills[source] = filled_numbers_of(columns, split, source, fill)[missing][0]
    made = group_aggregates(
        pd.DataFrame({name: columns[name] for name in (source, group)}), group=group,
        values=[source], training_rows=training_rows_of(split), include_proposed=True,
        application_fills=fills)
    for name, end in zip(names, ("mean", "deviation", "rank"), strict=True):
        columns[name] = made[f"{source}_by_{group}_{end}"]


def add_target_means(columns: dict[str, pd.Series], split: dict[str, object], *,
                     names: list[str], source: str, classes: list[int | None]) -> None:
    """Add the mean Target of the Training rows at each row's level of `source`, or for each
    class of `classes`, by its place, the share of them in it. A row's own Unit is left out,
    and a level no other Unit holds takes the mean over every level."""
    training = training_rows_of(split) & ~np.isnan(split["target"])
    for name, code in zip(names, classes, strict=True):
        columns[name] = pd.Series(target_encoding_of(
            columns[source], target_signal(split["target"], code), training,
            units=split["split_units"]))


def add_ordered_codes(columns: dict[str, pd.Series], *, name: str, source: str) -> None:
    """Add each row's place in the order of the levels of `source`, from 0, and -1 for
    missing."""
    columns[name] = pd.Series(columns[source].cat.codes.to_numpy(dtype=np.float64))


def add_threshold(columns: dict[str, pd.Series], *, name: str, source: str, level: str) -> None:
    """Add 1 where the ordered category `source` is at `level` or above it, and 0 below."""
    codes = columns[source].cat.codes.to_numpy()
    above = codes >= columns[source].cat.categories.get_loc(level)
    columns[name] = pd.Series(np.where(codes < 0, np.nan, above))


def add_text_length(columns: dict[str, pd.Series], *, name: str, source: str) -> None:
    """Add how many characters each value of `source` has."""
    lengths = identifier_length_of(columns[source])
    columns[name] = pd.Series(np.asarray(lengths, dtype=np.float64))


def add_prefix(columns: dict[str, pd.Series], *, name: str, source: str, length: int) -> None:
    """Add the first `length` characters of each value of `source`, as a category."""
    columns[name] = pd.Series(pd.Categorical(identifier_prefix_of(columns[source], length)))


# --- Reading free text ------------------------------------------------------------------------


def add_text_part(columns: dict[str, pd.Series], *, name: str, source: str, part: str) -> None:
    """Add one `part` of the text `source`: its number of "characters" or "words", or 1 where
    it is "empty or missing"."""
    parts = basic_features_of(columns[source].astype(object))
    columns[name] = parts[part.replace(" ", "_")].astype(np.float64)


def add_bag_of_words(columns: dict[str, pd.Series], split: dict[str, object], *,
                     source: str, most_terms: int, pairs: bool, stop_words: list[str]) -> None:
    """Add a column of 0 and 1 for each word the text `source` often holds on Training rows,
    named after it. The `most_terms` words in the most rows are taken, with pairs of words where
    `pairs`, without common English words and `stop_words`. A word that nearly always comes with
    words in more rows is left out."""
    text = columns[source].astype(object)
    training = np.flatnonzero(training_rows_of(split))
    bag = fit_bag_of_words(text, split["split_units"], training, terms=most_terms, pairs=pairs,
                           stop_words=tuple(stop_words))
    # Column 0 of these is a constant 1, and each term's comes after it.
    distinct = distinct_columns_of(term_cross_products_of(bag, text, training), [0],
                                   range(1, len(bag.terms) + 1))
    bag = replace(bag, terms=tuple(bag.terms[place - 1] for place in distinct[1:]))
    held = bag.transform(text)
    for term in bag.terms:
        columns[f"{source}_term_{term.replace(' ', '_')}"] = held[term].astype(np.float64)


def add_text_components(columns: dict[str, pd.Series], split: dict[str, object], *,
                        source: str, stop_words: list[str]) -> None:
    """Add a few mixes of the words of the text `source`, each word counting for more the fewer
    Training rows hold it (TF-IDF, then its main components), named `<source>_tfidf_1` on."""
    text = columns[source].astype(object).rename(source)
    fitted = fit_tfidf(text, split["split_units"], np.flatnonzero(training_rows_of(split)),
                       stop_words=tuple(stop_words))
    scores = fitted.transform({source: text}, np.arange(len(text)))
    for component in fitted.components:
        columns[f"{source}_{component}"] = scores[component]


# --- Reading places ---------------------------------------------------------------------------


def places_of(columns: dict[str, pd.Series], names: list[str]
              ) -> tuple[list[np.ndarray], np.ndarray]:
    """The degrees in the columns `names` of each row that holds them all, and which rows do."""
    degrees = [columns[name].to_numpy(dtype=np.float64) for name in names]
    present = np.logical_and.reduce([np.isfinite(values) for values in degrees])
    return [values[present] for values in degrees], present


def add_distance_between(columns: dict[str, pd.Series], *, name: str, lat: str, lon: str,
                         other_lat: str, other_lon: str) -> None:
    """Add the distance in km between each row's two places, over the Earth's surface."""
    places, present = places_of(columns, [lat, lon, other_lat, other_lon])
    columns[name] = _placed_values_filled_in(name, haversine_km(*places), present, None)


def add_nearest_site(columns: dict[str, pd.Series], *, names: list[str], lat: str, lon: str,
                     sites: list[list[str | float]]) -> None:
    """Add two columns `names`: which of `sites` (each a name, a latitude and a longitude) is
    nearest each row's place, and the distance to it in km."""
    places, present = places_of(columns, [lat, lon])
    named = pd.DataFrame(sites, columns=SITE_COLUMNS)
    nearest = nearest_sites(*places, named)
    for name, values in zip(names, (nearest.site, nearest.distance_km), strict=True):
        columns[name] = _placed_values_filled_in(name, values, present,
                                                 named["name"].tolist())


def add_sites_within(columns: dict[str, pd.Series], *, name: str, lat: str, lon: str,
                     radius_km: float, sites: list[list[str | float]]) -> None:
    """Add how many of `sites` (each a name, a latitude and a longitude) are within `radius_km`
    of each row's place."""
    places, present = places_of(columns, [lat, lon])
    nearest = nearest_sites(*places, pd.DataFrame(sites, columns=SITE_COLUMNS), radius_km)
    columns[name] = _placed_values_filled_in(name, nearest.within_radius, present, None)


def add_grid_cell(columns: dict[str, pd.Series], *, name: str, lat: str, lon: str) -> None:
    """Add which square of a grid over the Earth, about 50 km wide, each row's place is in."""
    places, present = places_of(columns, [lat, lon])
    cells = grid_cells(*places)
    columns[name] = _placed_values_filled_in(name, cells, present, sorted(set(cells)))


def add_place_cluster(columns: dict[str, pd.Series], split: dict[str, object], *, name: str,
                      lat: str, lon: str, clusters: int, seed: int) -> None:
    """Add which of `clusters` groups of near places each row's place is in. The groups are
    found on Training rows."""
    places, present = places_of(columns, [lat, lon])
    training = training_rows_of(split)[present]
    found = fit_location_clusters(*(values[training] for values in places), clusters, seed=seed)
    columns[name] = _placed_values_filled_in(
        name, found.assign(*places).astype(str), present,
        [str(number) for number in range(len(found.centres))])


# --- Reading a Unit's earlier rows ------------------------------------------------------------


def add_history(columns: dict[str, pd.Series], split: dict[str, object], *,
                names: list[str], source: str, unit: str, date: str, cuts: list[str]) -> None:
    """Add the columns `names` of what the row's Unit held before the row's date: its last value
    of `source`, then the mean, and the count, of its values in the 7 and the 28 days before.
    A row reads none from before the last of the dates `cuts` that it is past, where a part of
    the Split begins."""
    frame = pd.DataFrame({name: columns[name] for name in (source, unit, date)})
    earlier = lagged_features(frame, unit=unit, date=date, values=[source],
                              eligible_rows=(split["part"] >= 0) & ~split["left_out"],
                              cuts=[pd.Timestamp(cut) for cut in cuts])
    for name in names:
        columns[name] = earlier[name]


# --- Filling missing values -------------------------------------------------------------------


def with_missing_level(column: pd.Series, training: np.ndarray) -> pd.Series:
    """A category with its missing values as a level of their own, where a Training row holds
    one."""
    codes = column.cat.codes.to_numpy()
    if not (codes[training] < 0).any():
        return column
    levels = [*column.cat.categories, MISSING_LEVEL]
    return pd.Series(pd.Categorical.from_codes(np.where(codes < 0, len(levels) - 1, codes),
                                               levels))


def fill_missing(columns: dict[str, pd.Series], split: dict[str, object], *, name: str,
                 how: str, mark: bool = True) -> None:
    """Give the missing values of `name` its Training "mean", "median" or "mode" and, where
    `mark`, add a column that is 1 where one was missing, named after it with `_was_missing` at
    the end. By "missing_level", a category's missing values are a level of their own."""
    if how == MISSING_LEVEL_FILL:
        columns[name] = with_missing_level(columns[name], split["is_filled_from"])
        return
    if mark:
        columns[indicator_name(name)] = columns[name].isna().astype(np.float64)
    columns[name] = pd.Series(filled_numbers_of(columns, split, name, how))


def keep_top_levels(columns: dict[str, pd.Series], *, name: str, levels: list[str], other: str
                    ) -> None:
    """Read each level of the category `name` that isn't one of `levels` as `other`."""
    columns[name] = with_top_levels(columns[name], levels, other)


# --- Making the interactions ------------------------------------------------------------------


def interaction_rows_of(split: dict[str, object]) -> np.ndarray:
    """Which rows an interaction is fitted on: Training rows that hold the Target."""
    return training_rows_of(split) & ~np.isnan(split["target"])


def add_ratio(columns: dict[str, pd.Series], *, name: str, number: str, divided_by: str
              ) -> None:
    """Add the column `number` divided by the column `divided_by`, missing where that is 0."""
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        columns[name] = pd.Series(_arithmetic_combination_of(
            "ratio", [numbers_of(columns[number]), numbers_of(columns[divided_by])]))


def known_numbers_of(columns: dict[str, pd.Series], number: str) -> pd.Series:
    """The column `number` with each value that was filled missing again."""
    filled = columns.get(indicator_name(number))
    return columns[number] if filled is None else columns[number].mask(filled == 1)


def pair_powers_of(columns: dict[str, pd.Series], training: np.ndarray,
                   straightened: dict[str, dict[str, object] | None],
                   seed: int | None = None) -> dict[str, dict[str, object]]:
    """The power (a `transform` and its `lambda`) each column of `straightened` goes through:
    the one given, or, where that is None, the one that fits its values on the `training` rows
    best."""
    powers = {}
    for number, power in straightened.items():
        if power is None:
            power = fitted_power_of(numbers_of(known_numbers_of(columns, number))[training],
                                    seed)
        powers[number] = power
    return powers


def pair_columns_of(columns: dict[str, pd.Series], split: dict[str, object],
                    straightened: dict[str, dict[str, object] | None] | None,
                    seed: int | None = None) -> dict[str, pd.Series]:
    """`columns` with each that `straightened` names read through its power
    (`pair_powers_of`). Where `straightened` is None, every column stays as it is."""
    if straightened is None:
        return columns
    training = interaction_rows_of(split)
    return straightened_columns_of(
        columns, pair_powers_of(columns, training, straightened, seed), training)


def add_centered_product(columns: dict[str, pd.Series], split: dict[str, object], *,
                         name: str, numbers: list[str], centers: list[float] | None,
                         straightened: dict[str, dict[str, object] | None] | None = None,
                         seed: int | None = None) -> None:
    """Add the product of the columns `numbers`, once each has its own of `centers` taken from
    it, or, where that is None, its median over the Training rows that weren't filled. Those
    `straightened` names go through their powers first (`pair_columns_of`)."""
    read = pair_columns_of(columns, split, straightened, seed)
    if centers is None:
        known = {number: known_numbers_of(read, number) for number in numbers}
        centers = training_centers_of(known, tuple(numbers), interaction_rows_of(split))
    centered = [numbers_of(read[number]) - center
                for number, center in zip(numbers, centers, strict=True)]
    with np.errstate(over="ignore", invalid="ignore"):
        columns[name] = pd.Series(_arithmetic_combination_of("product", centered))


def add_slopes_by_level(columns: dict[str, pd.Series], split: dict[str, object], *,
                        name: str, number: str, category: str,
                        straightened: dict[str, dict[str, object] | None] | None = None,
                        seed: int | None = None) -> None:
    """Add a column for each of the levels of `category` that most Training rows hold, named
    `<name>=<level>`: the column `number` on its rows and 0 on the others. A last one,
    `<name>_other`, is for the levels left, where there are any. Where `straightened` names
    the number, it goes through its power first (`pair_columns_of`)."""
    codes, levels = pd.factorize(columns[category], sort=True)
    read = pair_columns_of(columns, split, straightened, seed)
    made = _slopes_by_level(name, numbers_of(read[number]), codes, levels,
                            interaction_rows_of(split))
    for column, values in made.items():
        columns[column] = pd.Series(values)


def add_deviation_from_group(columns: dict[str, pd.Series], split: dict[str, object], *,
                             name: str, number: str, category: str,
                             straightened: dict[str, dict[str, object] | None] | None = None,
                             seed: int | None = None) -> None:
    """Add how far the column `number` is above its mean over the Training rows of the same
    level of `category`. Where `straightened` names the number, it goes through its power first
    (`pair_columns_of`)."""
    codes, _ = pd.factorize(columns[category], sort=True)
    read = pair_columns_of(columns, split, straightened, seed)
    _, deviations = training_group_means_and_deviations(
        numbers_of(read[number]), codes, interaction_rows_of(split))
    columns[name] = pd.Series(deviations)


def add_combined(columns: dict[str, pd.Series], split: dict[str, object], *, name: str,
                 categories: list[str]) -> None:
    """Add the levels of `categories` a row holds, joined into one: each of the
    `COMBINED_LEVELS` commonest on Training rows, and "Other" for the rest."""
    sources = [columns[category] for category in categories]
    codes, count = _joint_codes_of(sources)
    ranked = ranked_training_levels_of(codes, count, interaction_rows_of(split))
    columns[name] = pd.Series(_commonest_joined_of(sources, codes, count, ranked))


def add_combined_means(columns: dict[str, pd.Series], split: dict[str, object], *,
                       name: str, categories: list[str]) -> None:
    """Add the mean Target of the Training rows that hold the same levels of `categories` as the
    row, those of its own Unit left out. Levels that no other Unit holds together take the mean
    over every such row."""
    training = interaction_rows_of(split)
    codes, _ = _joint_codes_of([columns[category] for category in categories])
    columns[name] = pd.Series(target_encoding_of(
        pd.Series(codes), np.where(training, split["target"], np.nan), training,
        units=split["units"]))


def add_rule(columns: dict[str, pd.Series], *, name: str,
             conditions: list[dict[str, object]]) -> None:
    """Add 1 where a row meets every one of `conditions`, and 0 elsewhere. Each is one side of a
    question a tree asked: is the number in `column` at or below `threshold`, or its level among
    `left_codes`? `left` says which side, and `missing_left` where a missing value goes, or a
    level not among `known_codes`, those the tree read."""
    values = {condition["column"]: numbers_of(columns[condition["column"]])
              for condition in conditions}
    columns[name] = pd.Series(rule_marks_of(conditions, values))


def rule_marks_of(conditions: list[dict[str, object]], values: dict[str, np.ndarray]
                  ) -> np.ndarray:
    """1 for each row whose `values` meet every one of `conditions`, and 0 for the others."""
    asked = []
    for condition in conditions:
        asked.append(RuleCondition(**{key: value for key, value in condition.items()
                                      if key != "category_levels"}))
    return rule_indicator_of(asked, values).astype(np.float64)


def add_rule_on_pooled_levels(columns: dict[str, pd.Series], split: dict[str, object], *,
                              name: str, conditions: list[dict[str, object]],
                              unpooled: list[str], features: bool) -> None:
    """`add_rule`, for a tree that read each category after its rare levels were pooled into
    one, as `prepare_rows` pools them. A condition's `category_levels` are the levels the tree
    read, in the order of its codes."""
    named = list(dict.fromkeys(condition["column"] for condition in conditions))
    values, levels, _ = _pooled_predictors_of(
        columns, named, split["is_read"] & training_rows_of(split), frozenset(unpooled),
        keep_missing=features)
    for condition in conditions:
        column = condition["column"]
        if "category_levels" in condition:
            values[column] = _saved_category_codes(values[column], levels[column],
                                                   condition["category_levels"])
            levels[column] = condition["category_levels"]
    columns[name] = pd.Series(rule_marks_of(conditions, values))


# --- The rows the model reads -----------------------------------------------------------------


def prepare_rows(columns: dict[str, pd.Series], split: dict[str, object], *, target: str,
                 target_type: str, unit: str | None, predictors: list[str],
                 unpooled: list[str], features: bool, tested: list[str] | None = None
                 ) -> dict[str, object]:
    """The rows and columns the model reads:

    - `target`, each row's number, or its class's place in `classes`, and `target_type`;
    - `part`, its part of the Split, or -1 for a row the run left out of this model;
    - `is_read_by_baseline`, whether it is a Training row the baseline read;
    - `units`, its Unit (`unit`, what a row is about, such as one order), and its `weight`;
    - `predictors`, each one's numbers, a category's as places in its `levels`, after the
      levels that few Training rows hold are pooled into one.

    A row whose own cell is missing here, as in a changed Raw data file, is left out too.
    `unpooled` are categories that keep every level, and `features` says whether the run made
    any Predictor, which changes how its models number the levels. `tested` are the
    interactions and sets of flags the search tried and kept, which keep every level too,
    numbered as they first appear."""
    values, units, present = targets_and_units_of(columns, target, unit)
    classes = []
    if isinstance(columns[target].dtype, pd.CategoricalDtype):
        classes = [str(level) for level in columns[target].cat.categories]
        if target_type == "boolean":
            classes = ["no", "yes"]
    training = present & training_rows_of(split)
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
    tested = tested or []
    numbers, levels, _ = _pooled_predictors_of(
        read, [name for name in predictors if name not in tested], part == 0,
        frozenset(unpooled), keep_missing=features)
    if tested:
        more_numbers, more_levels, _ = _pooled_predictors_of(
            read, tested, part == 0, frozenset(tested), keep_missing=True)
        numbers, levels = numbers | more_numbers, levels | more_levels
    return {"target": values, "target_type": target_type, "classes": classes, "part": part,
            "is_read_by_baseline": (present & split["is_read_by_baseline"]
                                    & (split["part"] == 0)),
            "units": units, "weight": split["weight"], "predictors": numbers, "levels": levels}


def straighten_columns(rows: dict[str, object], *, predictors: list[str],
                       seed: int | None = None) -> dict[str, object]:
    """`rows` with each number column of `predictors` read through the power that makes its
    Training values least skewed: Box-Cox where all of those are above zero, else Yeo-Johnson,
    each learned by maximum likelihood. Box-Cox raises any value below the smallest Training one
    to it first, a positive one too; Yeo-Johnson reads every value as it is."""
    training = rows["part"] == 0
    straightened = {}
    for name in predictors:
        values = rows["predictors"][name].astype(np.float64)
        straightened[name] = straightened_values_of(
            values, fitted_power_of(values[training], seed))
    return rows | {"predictors": rows["predictors"] | straightened}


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
    """`rows` with Training rows added until each class has as many as the largest. By the
    `method` "random_oversampling" each added row is a copy of one of its class, drawn at
    random. By SMOTE it lies between one and one of its `neighbours` nearest of the class, and
    takes the category most of those neighbours hold."""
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
    terms = _terms_in(columns, levels)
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
    terms = _terms_in(columns, levels)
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


def follow_units(columns: dict[str, pd.Series], split: dict[str, object], *,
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
                   status=rows["event"][at].astype(np.float64), ties=COX_TIES
                   ).fit(maxiter=COX_ITERATIONS)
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


# --- The counts and sums behind the scores ----------------------------------------------------


def raw_statistics_of(rows: dict[str, object], predictions: np.ndarray, *, parts: list[str]
                      ) -> dict[str, dict[str, object]]:
    """The counts and sums behind the scores on each of `parts`: how many `rows` were scored,
    with their summed weight where they have one, and the same totals twice, `raw`, each row
    counted once, and `weighted` by the rows' weights, None where they have none
    (`raw_totals_of`)."""
    found = {}
    for part, at in scored_parts_of(rows, parts).items():
        once = raw_totals_of(rows, predictions[at], at, np.ones(len(at)))
        counted, weighted = {"scored": len(at)}, None
        if rows["weight"] is not None:
            counted["scored_weight"] = float(rows["weight"][at].sum())
            weighted = raw_totals_of(rows, predictions[at], at, rows["weight"][at])
        found[part] = {"rows": counted, "raw": once, "weighted": weighted}
    return found


def raw_totals_of(rows: dict[str, object], predicted: np.ndarray, at: np.ndarray,
                  weights: np.ndarray) -> dict[str, object]:
    """The totals of the rows `at`, each counted by its weight.

    - Of a number: the summed `error` (actual less predicted), `absolute_error` and
      `squared_error`, the actual values' mean (`mean_actual`), and their summed squared
      distances from it (`variation`).
    - Of classes: `matrix`, a line for each actual class of how many rows were predicted as
      each, a chance of yes of 0.5 or more being a yes; and the summed `log_loss` and
      `squared_error` of the chances."""
    actual = rows["target"][at]
    if not rows["classes"]:
        error, mean = actual - predicted, np.average(actual, weights=weights)
        return {"error": float(weights @ error),
                "absolute_error": float(weights @ np.abs(error)),
                "squared_error": float(weights @ error ** 2), "mean_actual": float(mean),
                "variation": float(weights @ (actual - mean) ** 2)}
    places = actual.astype(int)
    names = range(len(rows["classes"]))
    if rows["target_type"] == "boolean":
        decided, squared = (predicted >= 0.5).astype(int), (actual - predicted) ** 2
        chances = np.column_stack([1 - predicted, predicted])
    else:
        decided, chances = np.argmax(predicted, axis=1), predicted
        squared = ((chances - np.eye(len(names))[places]) ** 2).sum(axis=1)
    matrix = np.zeros((len(names), len(names)))
    np.add.at(matrix, (places, decided), weights)
    return {"matrix": matrix.tolist(),
            "log_loss": float(weights @ _log_losses_of(chances, places)),
            "squared_error": float(weights @ squared)}


def raw_differences_of(published: dict[str, dict[str, object]],
                       again: dict[str, dict[str, object]], tolerance: float = 1e-6
                       ) -> list[str]:
    """A sentence for each count or sum that differs from the `published` one by more than
    `tolerance`, a share of it. The summed error can be near 0, so its difference is a share of
    the summed absolute error, and the mean's a share of the actual values' spread. A count that
    only one of the two holds, such as the rows left out, isn't compared."""
    named = {"scored": "the number of rows scored", "scored_weight": "their summed weight",
             "error": "the summed error", "absolute_error": "the summed absolute error",
             "squared_error": "the summed squared error",
             "mean_actual": "the mean actual value",
             "variation": "the summed squared distance of the actual values from their mean",
             "matrix": "the rows of each actual class by predicted class",
             "log_loss": "the summed log loss"}
    counted = {"rows": "", "raw": ", each row counted once,",
               "weighted": ", each row counted by its weight,"}
    sentences = []
    for part, held in published.items():
        if part not in again:
            sentences.append(f"The counts behind the {part.capitalize()} scores couldn't be "
                             "worked out again.")
            continue
        for kind in ("rows", "raw", "weighted"):
            totals, found = held[kind], again[part][kind]
            if totals is None or found is None:
                continue
            # The rows left out are counted by reason, which only the run's log knows.
            for name in [name for name in totals if name in found and name != "excluded"]:
                size = 0
                if name == "error":
                    size = totals["absolute_error"]
                elif name == "mean_actual":
                    size = math.sqrt(totals["variation"])
                if not np.allclose(found[name], totals[name], rtol=tolerance,
                                   atol=max(tolerance * size, 1e-9)):
                    sentences.append(f"On {part.capitalize()}, {named[name]} "
                                     f"({name}){counted[kind]} is {found[name]} here and was "
                                     f"published as {totals[name]}.")
    return sentences


def compare_raw_statistics(rows: dict[str, object], predictions: np.ndarray,
                           published: dict[str, dict[str, object]], differences: list[str]
                           ) -> None:
    """Work out the counts and sums behind the scores again, and tell of each that differs from
    the `published` ones."""
    again = raw_statistics_of(rows, predictions, parts=list(published))
    for sentence in raw_differences_of(published, again):
        tell(differences, sentence)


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


def replay_verdict_of(differences: list[str], apart: list[str], count: int,
                      noun: str = "scores") -> str:
    """The verdict in a few words, from what `differences` the data and software have, and the
    sentences of the scores that are `apart`, of `count` in all. `noun` is what they are
    called."""
    if apart:
        verdict = (f"doesn't match: {len(apart)} of {count} {noun} differ, counting each end "
                   f"of an interval as one. {apart[0]}")
        if len(apart) > 1:
            verdict += " The table shows how far off each one is."
        if differences:
            verdict += " What else differs from the run:"
    elif differences:
        verdict = "matches, but not everything could be checked or is as it was in the run."
    else:
        return "matches"
    return " ".join([verdict, *differences])


def report_result(path: Path, model: str, compared: list[dict[str, object]], verdict: str,
                  differences: list[str], noun: str = "scores", newer_weeks: str = "") -> None:
    """Print each published score beside the one made again, the largest difference and the
    verdict, and write the same to the file at `path`. `noun` is what the scores are called.
    `newer_weeks` is what a script that can forecast on from newer weeks says of those it was
    given, which the last line says after the verdict."""
    score = noun.removesuffix("s")
    print(f"\nEach difference is a share of the published {score}: 0.01 is 1% of it. A gap so "
          "small that it is only rounding counts as 0.")
    print(f"\n{'part':<16}{score:<30}{'published':>16}{'made again':>16}{'difference':>12}")
    # A Target of several classes has the scores of all of them first, under a heading too.
    named_class = None if any(row["class"] for row in compared) else ""
    for row in compared:
        if row["class"] != named_class:
            named_class = row["class"]
            print(f"{named_class or 'every class'}:")
        again, apart = "-", "-"
        if row["reproduced"] is not None:
            again, apart = f"{row['reproduced']:.8g}", f"{row['difference']:.1e}"
        print(f"{row['part']:<16}{row['measure']:<30}{row['published']:>16.8g}{again:>16}"
              f"{apart:>12}")
    found = [row for row in compared if row["difference"] is not None]
    largest = None
    if found:
        furthest = max(found, key=lambda row: row["difference"])
        largest = furthest["difference"]
        named = ""
        if largest > 0:
            named = f" ({score_name_of(furthest)})"
        print(f"\nLargest difference, as a share of the published {score}: {largest:.1e}"
              f"{named}")
    scores = []
    for row in compared:
        scores.append({name: row[name] for name in ("part", "class", "measure", "published",
                                                    "reproduced")})
    result = {"model": model, "verdict": verdict, "differences": differences,
              "largest_difference": largest, "scores": scores}
    last_line = verdict
    if newer_weeks:
        result["newer_weeks"] = newer_weeks
        last_line = f"{verdict.removesuffix('.')}. {newer_weeks}"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8",
                    newline="\n")
    print(f"This result is also in {path.name}.\n{last_line}")
