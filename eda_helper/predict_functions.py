"""The functions a script that predicts new rows is built from, kept here as ordinary code so
they can be read and tested. `predict_script.write_predict_script` copies the text of those a
script needs into the functions file beside it, with all they read in turn, as
`replay_functions` says of its own. Where a step is the same for a new row as for the run's,
such as the month of a date, the script calls `replay_functions` itself.

No function here learns anything. What the run learned from the Training rows, such as the value
a gap is filled with, is given to it.

A script hands these on from step to step:

- `folders`, where the script looks: its own folder (`script`), the Data packet
  (`data_packet`), the run's folder (`run`) and the Study's (`study`);
- `columns`, each cleaned column of the new rows by name;
- `kept`, which rows the Cleaning script left in;
- `earlier`, the Study's own rows, where a Predictor needs them (`read_earlier_rows`);
- `unusual`, what was unusual, each under the words it is counted by: a text for each row it is
  true of, by the row's place in the file;
- `weights`, `rows` and `predictions`, each under the function that returns it.

A step that can't go on raises a ValueError whose message is one plain sentence.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections.abc import Callable, Iterator
from itertools import islice
from pathlib import Path

import numpy as np
import pandas as pd

from .encodings import target_encoding_of
from .features import _bin_numbers, _spline_basis
from .group_features import group_aggregates, lagged_features
from .locations import LocationClusters
from .missing_data import indicator_name
from .model_cards import _placed_values_filled_in, target_signal
from .model_weights import predict_linear
from .read import (ASSUMED_FREE_BYTES, _average_line_bytes, _chunks_of_one_csv,
                   _mark_missing_values, rows_per_chunk)
from .refusals import Refused
from .replay_functions import (add_nearest_site, add_sites_within, clean_dataset_columns,
                               cleaned_raw_columns, csv_blocks_of, error_text_of,
                               finished_column_of, load_cleaning_scripts, places_of,
                               raw_differences_of, read_split, rule_marks_of,
                               starting_codes_of, targets_and_units_of, typed_values_of,
                               version_differences_of)
from .replay_script import REPORT_PREFIX, ROWS_FILE
from .suite_transforms import _arithmetic_combination_of, _slope_of, numbers_of
from .text_features import _vectorizer, masked_text_of
from .wording import count_of

# The predictions file's last column.
UNUSUAL_COLUMN = "uncertain_because"
# What a row that a Cleaning script takes out is counted under.
TAKEN_OUT = "no prediction, since a Cleaning script takes the row out"
# How many rows are predicted, and how many are written, at a time.
PREDICTED_AT_ONCE = 100_000
WRITTEN_AT_ONCE = 20_000

# --- Running the script -----------------------------------------------------------------------


def predict_file(predict: Callable[[Path, dict[str, Path], dict[str, pd.Series]],
                                   dict[str, np.ndarray]],
                 script: str, new_rows: str, predictions: str, run: dict[str, object]) -> None:
    """Predict each row of a file with the `predict` of the file `script`, and write the file
    again with the predictions beside each row. `new_rows` and `predictions` name the two files,
    unless the command line does. `run` holds the `model`, the `versions` of the run's software
    and the `packages` to compare with yours."""
    if hasattr(sys.stdout, "reconfigure"):
        # A name this screen has no letters for is printed as its code, never an error.
        sys.stdout.reconfigure(errors="backslashreplace")
    asked = dict(enumerate(sys.argv))
    source, written = Path(asked.get(1, new_rows)), Path(asked.get(2, predictions))
    folders = folders_of(Path(script).resolve(), asked.get(3))
    print(f"Predicting with {run['model']}.")
    for sentence in version_differences_of(run["versions"], run["packages"]):
        print(f"Differs from the run: {sentence}")
    unusual = {}
    try:
        if not source.is_file():
            raise ValueError(f"The file of new rows, {source}, was not found.")
        if source.resolve() == written.resolve():
            raise ValueError("The predictions would be written over the new rows. Give them a "
                             "file of their own.")
        predicted = predict(source, folders, unusual)
        unusual = without_rows_taken_out(unusual)
        write_predictions(source, written, predicted, unusual)
    except (ValueError, Refused) as error:
        print(f"Nothing was predicted: {error}")
        sys.exit(1)
    except OSError as error:
        print(f"Nothing was predicted: The file {error.filename} couldn't be opened.")
        sys.exit(1)
    tell_what_was_unusual(written, predicted, unusual)


def folders_of(script: Path, study: str | None) -> dict[str, Path]:
    """Where the script at the path `script` looks for what it needs. `study` names the Study's
    folder where the packet isn't in it."""
    packet = script.parents[1]
    # The packet is in the run's folder, or in a Report's folder inside it.
    run_folder = packet.parent
    if run_folder.name.startswith(REPORT_PREFIX):
        run_folder = run_folder.parent
    folders = {"script": script.parent, "data_packet": packet, "run": run_folder,
               "study": run_folder.parent}
    if study is not None:
        folders["study"] = Path(study)
    return folders


def note_unusual(unusual: dict[str, pd.Series], words: str, rows: np.ndarray,
                 texts: np.ndarray | pd.Series | None = None) -> None:
    """Add to `unusual`, under `words`, the `rows` it is true of, each with its own text of
    `texts`, or with `words` where that is None."""
    at = np.flatnonzero(rows)
    if not len(at):
        return
    own = words if texts is None else np.asarray(texts, dtype=object)[at]
    unusual[words] = pd.Series(own, index=at, dtype=object)


def without_rows_taken_out(unusual: dict[str, pd.Series]) -> dict[str, pd.Series]:
    """`unusual`, where a row that a Cleaning script takes out is told nothing else."""
    if TAKEN_OUT not in unusual:
        return unusual
    taken_out = unusual[TAKEN_OUT].index
    left = {words: texts if words == TAKEN_OUT else texts.drop(taken_out, errors="ignore")
            for words, texts in unusual.items()}
    return {words: texts for words, texts in left.items() if len(texts)}


def data_lines_of(lines: Iterator[list[str]]) -> Iterator[list[str]]:
    """The `lines` of a CSV file that are its header and its rows. A blank line is neither."""
    return (line for line in lines if line and not (len(line) == 1 and line[0].isspace()))


def write_predictions(source: Path, written: Path, predictions: dict[str, np.ndarray],
                      unusual: dict[str, pd.Series]) -> None:
    """Write to `written` each row of the file `source` as it is, in its order, then its
    `predictions` and what was unusual about it."""
    count = len(next(iter(predictions.values())))
    reasons = np.full(count, "", dtype=object)
    for texts in unusual.values():
        at = texts.index.to_numpy()
        joined = np.where(reasons[at] == "", "", " | ")
        reasons[at] = reasons[at] + joined + texts.to_numpy()
    unfinished = written.with_name(f"{written.name}.part")
    longer = 0
    # The two loops over a block's rows are here because Python's csv module gives and takes a
    # row at a time. It keeps each cell's text as it was, and reads a row with too many cells,
    # where pandas stops.
    with (source.open(encoding="utf-8-sig", newline="") as read,
          unfinished.open("w", encoding="utf-8", newline="") as opened):
        lines = data_lines_of(csv.reader(read))
        writer = csv.writer(opened, lineterminator="\n")
        header = list(islice(lines, 1))[0]
        writer.writerow([*header, *predictions, UNUSUAL_COLUMN])
        for first in range(0, count, WRITTEN_AT_ONCE):
            block = list(islice(lines, WRITTEN_AT_ONCE))
            longer += sum(len(line) > len(header) for line in block)
            added = {}
            for name, values in predictions.items():
                numbers = pd.Series(values[first:first + WRITTEN_AT_ONCE])
                added[name] = numbers.astype(object).where(numbers.notna(), "")
            added[UNUSUAL_COLUMN] = reasons[first:first + WRITTEN_AT_ONCE]
            cells = pd.DataFrame(added).to_numpy(dtype=object).tolist()
            blank = [""] * len(header)
            writer.writerows([*(line + blank)[:len(header)], *own]
                             for line, own in zip(block, cells, strict=True))
    unfinished.replace(written)
    if longer:
        print(f"{count_of(longer, 'row')} had more cells than the header has names. The cells "
              "past the last name aren't in the predictions file.")


def tell_what_was_unusual(written: Path, predictions: dict[str, np.ndarray],
                          unusual: dict[str, pd.Series]) -> None:
    """Print how many rows were written and predicted, then how many each thing in `unusual` is
    true of."""
    first = next(iter(predictions.values()))
    print(f"Wrote {count_of(len(first), 'row')} to {written}. "
          f"{count_of(np.count_nonzero(~np.isnan(first)), 'row')} got a prediction.")
    if unusual:
        print(f"What was unusual, by how many rows. The column {UNUSUAL_COLUMN} says it for "
              "each row, and a row can count on several of these lines:")
    for words, texts in unusual.items():
        print(f"  {count_of(len(texts), 'row')} with {words}.")


# --- Reading the weights and the new rows -----------------------------------------------------


def load_weights(folders: dict[str, Path], *, folder: str, files: dict[str, str]
                 ) -> dict[str, dict[str, object]]:
    """The model's weights, the numbers it predicts from (`arrays`), and their names, settings
    and levels (`facts`). Each of `files`, with its hash in the run, is looked for beside the
    script, then in the run's `folder`."""
    weights = {}
    for name, published in files.items():
        places = [folders["script"] / name, folders["run"] / folder / name]
        found = [path for path in places if path.is_file()]
        if not found:
            raise ValueError(f"The file {name}, which holds the model's weights, was not "
                             f"found. Copy {' and '.join(files)} beside this script from the "
                             f"run's {folder}.")
        with found[0].open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != published:
                print(f"Differs from the run: {name} has changed since the run wrote it.")
        if name.endswith(".npz"):
            with np.load(found[0], allow_pickle=False) as arrays:
                weights["arrays"] = dict(arrays)
        else:
            weights["facts"] = json.loads(found[0].read_text(encoding="utf-8"))
    return weights


def read_new_rows(path: Path, folders: dict[str, Path], unusual: dict[str, pd.Series], *,
                  columns: dict[str, dict[str, object]], known: list[str],
                  sources: list[str], scripts: dict[str, dict[str, str]]
                  ) -> tuple[dict[str, pd.Series], np.ndarray]:
    """The `columns` of the file of new rows at `path`, cleaned as the run cleaned its own, and
    which rows the Cleaning script kept. `known` are the columns the run saw, `sources` its Raw
    data, and `scripts` the Cleaning script of each source that had one. A column the file
    doesn't have is missing throughout."""
    try:
        header = header_of(path)
        never_seen = [name for name in header if name not in known]
        if never_seen:
            print("The run never saw these columns of the new file. They are kept, and no "
                  f"prediction reads them: {', '.join(never_seen)}")
        script, why_not = cleaning_of(path, folders, sources, scripts)
        stopped = []
        try:
            read = typed_rows_of(new_tables_of(path, list(columns), header, known, script,
                                               stopped), columns)
        except ValueError:
            if not stopped:
                raise
            script, why_not = None, stopped[0]
            read = typed_rows_of(new_tables_of(path, list(columns), header, known, None, []),
                                 columns)
    except (UnicodeDecodeError, csv.Error):
        raise ValueError(f"{path.name} can't be read as CSV text. Save it as a CSV file in "
                         "UTF-8, then run this again.")
    kept = read["kept"]
    if not len(kept):
        raise ValueError(f"{path.name} has no rows under its header, so there is nothing to "
                         "predict.")
    if why_not:
        note_unusual(unusual, f"no cleaning by a Cleaning script, since {why_not}",
                     np.ones(len(kept), dtype=bool))
    if script is not None:
        note_unusual(unusual, TAKEN_OUT, ~kept, np.full(
            len(kept), f"no prediction, since the Cleaning script {Path(script[0]).name} takes "
                       "this row out", dtype=object))
    note_missing_values(path, read, columns, header, unusual)
    return read["columns"], kept


def header_of(path: Path) -> list[str]:
    """The names of the columns of the CSV file at `path`."""
    csv.field_size_limit(2**31 - 1)
    with path.open(encoding="utf-8-sig", newline="") as opened:
        for line in data_lines_of(csv.reader(opened)):
            return line
    raise ValueError(f"{path.name} is empty, so there is nothing to predict.")


def cleaning_of(path: Path, folders: dict[str, Path], sources: list[str],
                scripts: dict[str, dict[str, str]]
                ) -> tuple[tuple[str, Callable[[pd.DataFrame], pd.DataFrame]] | None, str]:
    """The file and the function of the Cleaning script for the new rows at `path`, or None,
    and why there is none where the run had one. Where the run read several sources, the new
    file's name says which it is like."""
    if not scripts:
        return None, ""
    alike = [source for source in sources if Path(source).stem == path.stem]
    if len(sources) == 1:
        alike = sources
    if len(alike) != 1:
        return None, (f"the name {path.name} doesn't say which of the run's sources it is like "
                      f"({', '.join(sources)})")
    if alike[0] not in scripts:
        return None, ""
    found = {}
    load_cleaning_scripts(folders["data_packet"], found, [],
                          scripts={alike[0]: scripts[alike[0]]})
    if found["cleaning_stopped"]:
        return None, found["cleaning_stopped"][0]
    return found["clean_functions"][alike[0]], ""


def new_tables_of(path: Path, names: list[str], header: list[str], known: list[str],
                  script: tuple[str, Callable[[pd.DataFrame], pd.DataFrame]] | None,
                  stopped: list[str]) -> Iterator[tuple[pd.DataFrame, np.ndarray]]:
    """The columns `names` of the CSV file at `path` as text, a block of rows at a time as
    prepare read its own, each with which rows the function of `script` kept. The function gets
    each column of `known` the file lacks as missing values. Where it stops with an error, why
    is added to `stopped`."""
    with path.open("rb") as handle:
        rows = rows_per_chunk(_average_line_bytes(handle), ASSUMED_FREE_BYTES)
        if script is None:
            present = [name for name in names if name in header]
            if not present:
                present = header[:1]
            for block in csv_blocks_of(handle, path.name, present, rows):
                table = pd.DataFrame(block, dtype=object)
                _mark_missing_values(table)
                yield table.reindex(columns=names), np.ones(len(table), dtype=bool)
            return
        file, clean = script
        for table in _chunks_of_one_csv(path.name, handle, rows):
            places = table.index
            _mark_missing_values(table)
            for name in known:
                if name not in table:
                    table[name] = None
            try:
                cleaned = clean(table)
                kept = np.asarray(places.isin(cleaned.index))
                cleaned = cleaned.reindex(places).reindex(columns=names)
            except Exception as error:
                stopped.append(f"{Path(file).name} stopped with an error on these rows "
                               f"({error_text_of(error)})")
                raise ValueError(stopped[-1])
            yield cleaned, kept


def typed_rows_of(tables: Iterator[tuple[pd.DataFrame, np.ndarray]],
                  columns: dict[str, dict[str, object]]) -> dict[str, object]:
    """The `columns` of the blocks `tables`, cleaned (`columns`), which rows were kept (`kept`),
    and each column's text that can't be read as its type, by the row's place (`unread`)."""
    codes = {name: starting_codes_of(column) for name, column in columns.items()}
    values = {name: [] for name in columns}
    unread = {name: [] for name in columns}
    all_kept = [np.zeros(0, dtype=bool)]
    first = 0
    for table, kept in tables:
        for name, column in columns.items():
            text = table[name].to_numpy(dtype=object)
            typed = typed_values_of(text, column, codes[name])
            values[name].append(typed)
            is_missing = typed < 0 if typed.dtype.kind == "i" else pd.isna(typed)
            markers = column.get("missing", [])
            has_text = pd.notna(text) & ~pd.Series(text, dtype=object).isin(markers).to_numpy()
            at = np.flatnonzero(is_missing & has_text & kept)
            unread[name].append(pd.Series(text[at], index=first + at, dtype=object))
        all_kept.append(kept)
        first += len(table)
    if not first:
        return {"columns": {}, "kept": all_kept[0], "unread": {}}
    return {"columns": {name: finished_column_of(np.concatenate(values[name]), column,
                                                 list(codes[name]))
                        for name, column in columns.items()},
            "kept": np.concatenate(all_kept),
            "unread": {name: pd.concat(texts) for name, texts in unread.items()}}


def note_missing_values(path: Path, read: dict[str, object],
                        columns: dict[str, dict[str, object]], header: list[str],
                        unusual: dict[str, pd.Series]) -> None:
    """Note each value of the new rows that is missing or can't be read, by its column, and each
    column that isn't in the file. A file with no column the model reads is refused."""
    absent = [name for name in columns
              if name not in header and read["columns"][name].isna().all()]
    if columns and len(absent) == len(columns):
        raise ValueError(f"{path.name} has none of the columns the model reads: "
                         f"{', '.join(absent)}.")
    for name, column in columns.items():
        is_missing = read["columns"][name].isna().to_numpy() & read["kept"]
        if name in absent:
            note_unusual(unusual, f"{name} missing, since the file has no such column",
                         is_missing)
            continue
        texts = read["unread"][name]
        is_missing[texts.index] = False
        note_unusual(unusual, f"{name} missing", is_missing)
        if len(texts):
            what = {"date": "a date", "timestamp": "a time", "boolean": "yes or no",
                    "ordinal": "one of its levels"}.get(column["type"], "a number")
            shown = f"{name} '" + texts.astype("string") + f"', which can't be read as {what}"
            unusual[f"{name} that can't be read as {what}"] = shown.astype(object)


# --- Reading the Study's earlier rows ---------------------------------------------------------


def read_earlier_rows(folders: dict[str, Path], *, sources: dict[str, dict[str, str]],
                      clean_dataset: str, columns: dict[str, dict[str, object]],
                      scripts: dict[str, dict[str, str]], split: dict[str, object]
                      ) -> dict[str, object]:
    """The `columns` of the Study's own rows, cleaned, with which rows count as earlier ones
    (`is_eligible`: those in a part of the Split and not left out by it) and which are Training
    rows (`is_training`). They come from the Raw data files of `sources`, or from the Clean
    dataset where one isn't found. `is_read` is False, with no rows, where neither can be read.
    `split` says how to read each row's place and part from the packet's file of them."""
    study = folders["study"]
    try:
        places = read_split(folders["data_packet"] / ROWS_FILE, **split)
        found = earlier_columns_of(study, folders["data_packet"], places, sources,
                                   clean_dataset, columns, scripts)
    except (ValueError, Refused) as error:
        print(f"The Study's earlier rows weren't read. {error} What a row's earlier rows held "
              "is missing.")
        none = np.zeros(0, dtype=bool)
        empty = {name: finished_column_of(
                     typed_values_of(np.zeros(0, dtype=object), column, {}), column, [])
                 for name, column in columns.items()}
        return {"columns": empty, "is_eligible": none, "is_training": none, "is_read": False}
    is_eligible = (places["part"] >= 0) & ~places["left_out"]
    return {"columns": found, "is_eligible": is_eligible,
            "is_training": is_eligible & (places["part"] == 0), "is_read": True}


def earlier_columns_of(study: Path, packet: Path, places: dict[str, object],
                       sources: dict[str, dict[str, str]], clean_dataset: str,
                       columns: dict[str, dict[str, object]],
                       scripts: dict[str, dict[str, str]]) -> dict[str, pd.Series]:
    """The `columns` of the Study's rows at `places`, from the Raw data, or from the Clean
    dataset where the Raw data can't be read as the run read it."""
    for sentence in raw_differences_of(study, sources):
        print(f"Differs from the run: {sentence} The earlier rows are read as they are now.")
    listed = []
    for files in sources.values():
        listed += files
    absent = [file for file in listed if not (study / file).is_file()]
    stopped = [f"{file} was not found in the Study's folder" for file in absent]
    load_cleaning_scripts(packet, places, [], scripts=scripts)
    stopped += places["cleaning_stopped"]
    if not stopped:
        try:
            return cleaned_raw_columns(study, places, sources, columns)
        except (ValueError, Refused) as error:
            stopped.append(str(error).removesuffix("."))
    if not (study / clean_dataset).is_dir():
        raise ValueError(f"{'. '.join(stopped)}. The Clean dataset {clean_dataset} was not "
                         f"found in {study} either. If the Study is somewhere else, give its "
                         "folder after the two files' names.")
    print(f"{'. '.join(stopped)}. The earlier rows come from the Clean dataset {clean_dataset} "
          "instead.")
    return clean_dataset_columns(study / clean_dataset, columns, len(places["row"]))


def places_among(own: pd.DataFrame, others: pd.DataFrame) -> np.ndarray:
    """The place in `others` of each row of `own` that is there too, with the same value in
    every column, or -1. Of several alike, the first is matched with the first, and so on."""
    both = pd.concat([others, own], ignore_index=True)
    alike = both.groupby(list(both), dropna=False, sort=False).ngroup()
    is_own = np.arange(len(both)) >= len(others)
    turn = alike.groupby([alike, is_own]).cumcount()
    keys = (alike * len(both) + turn).to_numpy()
    return pd.Index(keys[~is_own]).get_indexer(keys[is_own])


def joined_with_earlier(columns: dict[str, pd.Series], earlier: dict[str, object],
                        names: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The columns `names` of the new rows and of the Study's, a category as its text."""
    tables = []
    for held in (columns, earlier["columns"]):
        table = pd.DataFrame({name: held[name] for name in names})
        for name in names:
            if isinstance(table[name].dtype, pd.CategoricalDtype):
                table[name] = table[name].astype(object)
        tables.append(table)
    return tables[0], tables[1]


def note_no_earlier_rows(columns: dict[str, pd.Series], unusual: dict[str, pd.Series],
                         names: list[str], count: int) -> None:
    """Make the columns `names` missing on all `count` rows, since the Study's rows weren't
    read."""
    for name in names:
        columns[name] = pd.Series(np.full(count, np.nan))
    note_unusual(unusual, f"{', '.join(names)} missing, since the Study's earlier rows weren't "
                 "read", np.ones(count, dtype=bool))


def add_history_with_earlier(columns: dict[str, pd.Series], earlier: dict[str, object],
                             unusual: dict[str, pd.Series], *, names: list[str], source: str,
                             unit: str, date: str, cuts: list[str]) -> None:
    """Add the columns `names` of what the row's `unit` held before the row's `date`, in the
    Study's rows and the new ones: its last value of `source`, then the mean, and the count, of
    its values in the 7 and the 28 days before. A row reads none from before the last of `cuts`
    that it is past, as in the run. A new row that the Study has too, with the same unit, date
    and value, counts once."""
    if not earlier["is_read"]:
        note_no_earlier_rows(columns, unusual, names, len(columns[source]))
        return
    own, others = joined_with_earlier(columns, earlier, [source, unit, date])
    places = places_among(own, others)
    is_new = places < 0
    both = pd.concat([others, own[is_new]], ignore_index=True)
    both[unit] = both[unit].astype("category")
    made = lagged_features(
        both, unit=unit, date=date, values=[source],
        eligible_rows=np.append(earlier["is_eligible"], np.ones(is_new.sum(), dtype=bool)),
        cuts=[pd.Timestamp(cut) for cut in cuts])
    places[is_new] = len(others) + np.arange(is_new.sum())
    for name in names:
        columns[name] = pd.Series(made[name].to_numpy()[places])


def leave_own_unit_out(columns: dict[str, pd.Series], earlier: dict[str, object],
                       unusual: dict[str, pd.Series], *, names: list[str],
                       categories: list[str], unit: str, target: str,
                       classes: list[int | None]) -> None:
    """Take the row's own `unit` out of each mean Target of `names`, by the levels of
    `categories`, where Training rows hold that unit: a mean the run gave a row never counted
    its own unit's rows. `classes` gives the place of the class each is the share of, or
    None."""
    if not earlier["is_read"]:
        note_unusual(unusual, f"{', '.join(names)} that may count rows of the same {unit}, "
                     "since the Study's earlier rows weren't read",
                     np.ones(len(columns[unit]), dtype=bool))
        return
    own, others = joined_with_earlier(columns, earlier, [*categories, unit])
    targets, _, has_target = targets_and_units_of(earlier["columns"], target, None)
    is_training = earlier["is_training"] & has_target
    others = others[is_training]
    is_known = (own[unit].notna() & own[unit].isin(others[unit])).to_numpy()
    if not is_known.any():
        return
    both = pd.concat([others, own[is_known]], ignore_index=True)
    levels = both.groupby(categories, sort=False).ngroup().fillna(-1).astype(np.int64)
    training = np.arange(len(both)) < len(others)
    for name, code in zip(names, classes, strict=True):
        signal = np.full(len(both), np.nan)
        signal[training] = target_signal(targets[is_training], code)
        means = target_encoding_of(levels, signal, training,
                                   units=pd.factorize(both[unit])[0])
        values = columns[name].to_numpy(dtype=np.float64, copy=True)
        values[is_known] = means[len(others):]
        columns[name] = pd.Series(values)


def add_group_summaries_with_earlier(columns: dict[str, pd.Series], earlier: dict[str, object],
                                     unusual: dict[str, pd.Series], *, names: list[str],
                                     source: str, group: str, fill: float | None = None
                                     ) -> None:
    """Add three columns `names`: the mean of `source` over the Study's Training rows of each
    row's `group`, how far the row is above it, and the share of those rows that are below it.
    A missing number is read as `fill`, where given."""
    if not earlier["is_read"]:
        note_no_earlier_rows(columns, unusual, names, len(columns[source]))
        return
    own, others = joined_with_earlier(columns, earlier, [source, group])
    training = others[earlier["is_training"]]
    both = pd.concat([training, own], ignore_index=True)
    fills = {} if fill is None else {source: fill}
    made = group_aggregates(both, group=group, values=[source],
                            training_rows=np.arange(len(both)) < len(training),
                            include_proposed=True, application_fills=fills)
    for name, end in zip(names, ("mean", "deviation", "rank"), strict=True):
        columns[name] = pd.Series(
            made[f"{source}_by_{group}_{end}"].to_numpy()[len(training):])


# --- Making the features from what Training gave ----------------------------------------------


def level_texts_of(column: pd.Series) -> np.ndarray:
    """Each row's level of a category as text, None where it is missing."""
    levels = column.cat.categories.astype(str).to_numpy(dtype=object)
    return np.append(levels, None)[column.cat.codes.to_numpy()]


def values_at_levels(column: pd.Series, by_level: dict[str, float], otherwise: float | None,
                     missing: float | None) -> pd.Series:
    """The number `by_level` gives each row's level of a category, `otherwise` for a level it
    doesn't hold, and `missing` for a missing one."""
    levels = column.cat.categories.astype(str)
    held = pd.Series(by_level, dtype=np.float64)
    numbers = held.reindex(levels).to_numpy(copy=True)
    if otherwise is not None:
        numbers[~levels.isin(held.index)] = otherwise
    return pd.Series(np.append(numbers, np.nan if missing is None else missing)[
        column.cat.codes.to_numpy()])


def numbers_filled_with(column: pd.Series, fill: float | None) -> np.ndarray:
    """A column's numbers, those missing given `fill` where it isn't None."""
    values = column.to_numpy(dtype=np.float64)
    return values if fill is None else np.where(np.isnan(values), fill, values)


def add_level_values(columns: dict[str, pd.Series], *, name: str, source: str,
                     by_level: dict[str, float], otherwise: float | None,
                     missing: float | None) -> None:
    """Add the number the run learned for each row's level of `source` (`values_at_levels`)."""
    columns[name] = values_at_levels(columns[source], by_level, otherwise, missing)


def add_clipped_at(columns: dict[str, pd.Series], *, name: str, source: str, low: float,
                   high: float, fill: float | None = None) -> None:
    """Add the number `source` with a value under `low` raised to it and one over `high` lowered
    to it."""
    columns[name] = pd.Series(np.clip(numbers_filled_with(columns[source], fill), low, high))


def add_bins_cut_at(columns: dict[str, pd.Series], *, name: str, source: str,
                    cuts: list[float], fill: float | None = None) -> None:
    """Add which range each number of `source` falls in, the ranges parted at `cuts`."""
    values = numbers_filled_with(columns[source], fill)
    codes = np.where(np.isnan(values), -1, _bin_numbers(values, np.asarray(cuts)))
    levels = [str(number) for number in range(len(cuts) + 1)]
    columns[name] = pd.Series(pd.Categorical.from_codes(codes, levels, ordered=True))


def add_splines_through(columns: dict[str, pd.Series], *, names: list[str], source: str,
                        knots: list[float], fill: float | None = None) -> None:
    """Add the columns `names`, whose mixes give any smooth curve of the number `source` that
    bends at `knots`."""
    curves = _spline_basis(numbers_filled_with(columns[source], fill), np.asarray(knots),
                           100_000)
    for place, name in enumerate(names):
        columns[name] = pd.Series(curves[:, place].copy())


def add_words_held(columns: dict[str, pd.Series], *, source: str, words: dict[str, str],
                   pairs: bool, stop_words: list[str]) -> None:
    """Add a column of 0 and 1 for each of `words`, by the column's name: whether the text
    `source` holds the word, or the pair of words where `pairs`."""
    reader = _vectorizer(tuple(stop_words), pairs, vocabulary=tuple(words.values()),
                         binary=True)
    held = reader.transform(masked_text_of(columns[source].astype(object)))
    for place, name in enumerate(words):
        columns[name] = pd.Series(held[:, [place]].toarray().ravel().astype(np.float64))


def add_word_mixes(columns: dict[str, pd.Series], *, names: list[str], source: str,
                   words: list[str], word_weights: list[float], mixes: list[list[float]],
                   stop_words: list[str]) -> None:
    """Add the columns `names`, each a mix of how often the text `source` holds each of `words`.
    A word counts for its own weight of `word_weights`, each text's counts are scaled to a
    length of 1, and each of `mixes` gives every word's part in one column."""
    reader = _vectorizer(tuple(stop_words), False, vocabulary=tuple(words))
    counts = reader.transform(masked_text_of(columns[source].astype(object)))
    weighted = counts.multiply(np.asarray(word_weights)).tocsr()
    lengths = np.sqrt(np.asarray(weighted.multiply(weighted).sum(axis=1)).ravel())
    mixed = (weighted @ np.asarray(mixes).T) / np.where(lengths == 0, 1, lengths)[:, None]
    for place, name in enumerate(names):
        columns[name] = pd.Series(mixed[:, place].copy())


def add_nearest_cluster(columns: dict[str, pd.Series], *, name: str, lat: str, lon: str,
                        centres: list[list[float]]) -> None:
    """Add which of `centres`, points on a globe of radius 1, is nearest each row's place."""
    places, present = places_of(columns, [lat, lon])
    clusters = LocationClusters(centres=np.asarray(centres))
    columns[name] = _placed_values_filled_in(
        name, clusters.assign(*places).astype(str), present,
        [str(number) for number in range(len(centres))])


def has_no_place(columns: dict[str, pd.Series], lat: str, lon: str) -> bool:
    """Whether no row says where it is."""
    return not (columns[lat].notna() & columns[lon].notna()).any()


def add_nearest_site_if_placed(columns: dict[str, pd.Series], *, names: list[str], lat: str,
                               lon: str, sites: list[list[str | float]]) -> None:
    """Add two columns `names`: which of `sites` (each a name, a latitude and a longitude) is
    nearest each row's place, and the distance to it in km. Both are missing throughout where no
    row has a place."""
    if has_no_place(columns, lat, lon):
        nowhere = np.full(len(columns[lat]), np.nan)
        site, distance = names
        columns[site] = pd.Series(pd.Categorical(nowhere, [str(each[0]) for each in sites]))
        columns[distance] = pd.Series(nowhere)
        return
    add_nearest_site(columns, names=names, lat=lat, lon=lon, sites=sites)


def add_sites_within_if_placed(columns: dict[str, pd.Series], *, name: str, lat: str, lon: str,
                               radius_km: float, sites: list[list[str | float]]) -> None:
    """Add how many of `sites` (each a name, a latitude and a longitude) are within `radius_km`
    of each row's place, missing throughout where no row has a place."""
    if has_no_place(columns, lat, lon):
        columns[name] = pd.Series(np.full(len(columns[lat]), np.nan))
        return
    add_sites_within(columns, name=name, lat=lat, lon=lon, radius_km=radius_km, sites=sites)


# --- Filling missing values and noting new levels ---------------------------------------------


def note_new_levels(columns: dict[str, pd.Series], unusual: dict[str, pd.Series], *,
                    seen: dict[str, list[str]]) -> None:
    """Note each row that holds a level that no Training row held, by the levels `seen` there in
    each category."""
    for name, levels in seen.items():
        texts = pd.Series(level_texts_of(columns[name]), dtype=object)
        is_new = (texts.notna() & ~texts.isin(levels)).to_numpy()
        note_unusual(unusual, f"a level of {name} that no Training row held", is_new,
                     "level '" + texts.astype("string") + f"' of {name}, which no Training row "
                     "held")


def fill_with(columns: dict[str, pd.Series], unusual: dict[str, pd.Series], *, name: str,
              value: float, how: str, mark: bool = True) -> None:
    """Give the missing values of `name` the `value` the run gave its own, the Training rows'
    `how`, and note each. Where `mark`, add a column that is 1 where one was missing."""
    is_missing = columns[name].isna().to_numpy()
    note_unusual(unusual, f"{name}'s missing value filled with {value:,.6g}, "
                 f"the Training {how}", is_missing)
    if mark:
        columns[indicator_name(name)] = pd.Series(is_missing.astype(np.float64))
    columns[name] = pd.Series(numbers_filled_with(columns[name], value))


def fill_with_level(columns: dict[str, pd.Series], *, name: str, level: str) -> None:
    """Read the missing values of the category `name` as the level `level`."""
    texts = level_texts_of(columns[name])
    levels = [*columns[name].cat.categories.astype(str), level]
    columns[name] = pd.Series(pd.Categorical(np.where(pd.isna(texts), level, texts), levels))


# --- Making the interactions from what Training gave ------------------------------------------


def add_product_about(columns: dict[str, pd.Series], *, name: str, numbers: list[str],
                      centers: list[float]) -> None:
    """Add the product of the columns `numbers`, once each has its own of `centers` taken from
    it."""
    centered = [numbers_of(columns[number]) - center
                for number, center in zip(numbers, centers, strict=True)]
    with np.errstate(over="ignore", invalid="ignore"):
        columns[name] = pd.Series(_arithmetic_combination_of("product", centered))


def add_slopes_at_levels(columns: dict[str, pd.Series], *, name: str, number: str,
                         category: str, levels: dict[str, str], others: bool) -> None:
    """Add a column for each of `levels`, by its name: the column `number` on the rows of that
    level of `category`, and 0 on the others. Where `others`, a last one, `<name>_other`, is for
    every other level; else a row of another level is missing."""
    numbers, texts = numbers_of(columns[number]), level_texts_of(columns[category])
    is_named = pd.Series(texts, dtype=object).isin(list(levels.values())).to_numpy()
    present = np.isfinite(numbers) & pd.notna(texts)
    if not others:
        present &= is_named
    for column, level in levels.items():
        columns[column] = pd.Series(_slope_of(numbers, texts == level, present))
    if others:
        columns[f"{name}_other"] = pd.Series(_slope_of(numbers, ~is_named, present))


def add_deviation_from_mean(columns: dict[str, pd.Series], *, name: str, number: str,
                            category: str, means: dict[str, float]) -> None:
    """Add how far the column `number` is above the one of `means` for the row's level of
    `category`, missing for a level with none."""
    columns[name] = numbers_of(columns[number]) - values_at_levels(columns[category], means,
                                                                   None, None)


def values_at_joined_levels(columns: dict[str, pd.Series], categories: list[str],
                            joined: list[list[object]]) -> tuple[pd.Series, np.ndarray]:
    """What `joined` gives each row for the levels of `categories` it holds together, missing
    where it gives nothing, and which rows hold a level of each. Each item of `joined` is a list
    of the levels, then the value."""
    texts = pd.DataFrame({str(place): level_texts_of(columns[category])
                          for place, category in enumerate(categories)}, dtype=object)
    held = pd.DataFrame(joined, columns=[*texts, "value"]).astype(dict.fromkeys(texts, object))
    found = texts.merge(held, on=list(texts), how="left")["value"]
    return found, texts.notna().all(axis=1).to_numpy()


def add_joined_levels(columns: dict[str, pd.Series], *, name: str, categories: list[str],
                      joined: list[list[str]], other: str) -> None:
    """Add the levels of `categories` a row holds, joined into one: the level `joined` gives
    them, or `other`."""
    found, is_whole = values_at_joined_levels(columns, categories, joined)
    levels = [*(item[-1] for item in joined), other]
    columns[name] = pd.Series(pd.Categorical(found.fillna(other).where(is_whole), levels))


def add_joined_means(columns: dict[str, pd.Series], *, name: str, categories: list[str],
                     joined: list[list[object]], otherwise: float, missing: float) -> None:
    """Add the mean Target `joined` gives for the levels of `categories` a row holds together,
    `otherwise` where it gives none, and `missing` where the row lacks one of them."""
    found, is_whole = values_at_joined_levels(columns, categories, joined)
    columns[name] = found.astype(np.float64).fillna(otherwise).where(is_whole, missing)


def levels_as_read(column: pd.Series, levels: list[str], other: str | None, as_first: list[str],
                   missing: str | None) -> np.ndarray:
    """Each row's level of a category as the model reads it: one of `levels`, `other` for any
    level left, None where the model has no such level, and `missing` for a missing value. The
    run read those of `as_first`, which no Training row held, as the first of `levels`."""
    own = column.cat.categories.astype(str)
    read = np.full(len(own), other, dtype=object)
    read[own.isin(as_first)] = levels[0] if levels else None
    is_known = own.isin(levels)
    read[is_known] = own[is_known]
    return np.append(read, np.array([missing], dtype=object))[column.cat.codes.to_numpy()]


def add_rule_by_levels(columns: dict[str, pd.Series], *, name: str,
                       conditions: list[dict[str, object]],
                       categories: dict[str, dict[str, object]]) -> None:
    """Add 1 where a row meets every one of `conditions`, and 0 elsewhere. Each is one side of a
    question a tree asked: is the number in `column` at or below `threshold`, or its level among
    `left_codes`? A level's code is its place in the condition's `category_levels`, or in the
    `levels` of `categories`, which says how the tree read each category. `left` says which
    side, and `missing_left` where a missing value goes, or a level not among `known_codes`."""
    values = {}
    for condition in conditions:
        column = condition["column"]
        if column not in categories:
            values[column] = numbers_of(columns[column])
            continue
        texts = levels_as_read(columns[column], **categories[column])
        places = pd.Index(condition.get("category_levels", categories[column]["levels"]))
        values[column] = places.get_indexer(pd.Index(texts, dtype=object))
    columns[name] = pd.Series(rule_marks_of(conditions, values))


# --- Predicting -------------------------------------------------------------------------------


def group_labels_of(columns: dict[str, pd.Series], *, names: list[str]
                    ) -> dict[str, np.ndarray]:
    """Each row's level of the categories `names`, before any level is cut or filled, a missing
    one as "missing"."""
    labels = {}
    for name in names:
        column = columns[name]
        if isinstance(column.dtype, pd.CategoricalDtype):
            texts = level_texts_of(column)
        else:
            texts = column.astype(str).to_numpy(dtype=object)
        labels[name] = np.where(column.isna(), "missing", texts)
    return labels


def rows_as_read(columns: dict[str, pd.Series], kept: np.ndarray,
                 unusual: dict[str, pd.Series], *, predictors: list[str],
                 categories: dict[str, dict[str, object]], ranges: dict[str, list[float]]
                 ) -> dict[str, object]:
    """The `predictors` as the model reads them, a category's levels as text (`values`), and
    which rows hold a value of every one (`is_whole`), which alone get a prediction.
    `categories` says how each category's levels are read (`levels_as_read`), and `ranges` gives
    the lowest and highest Training value of a number."""
    values, is_whole = {}, kept.copy()
    for name in predictors:
        if name in categories:
            values[name] = levels_as_read(columns[name], **categories[name])
            has_none = pd.isna(values[name])
            why = f"the model has no way to read the row's {name}"
        else:
            values[name] = numbers_of(columns[name])
            has_none = ~np.isfinite(values[name])
            why = f"the row has no number for {name} that the model can use"
        if name in ranges:
            note_outside(unusual, name, values[name], *ranges[name])
        note_unusual(unusual, f"no prediction, since {why}", has_none & kept)
        is_whole &= ~has_none
    return {"values": values, "is_whole": is_whole}


def note_outside(unusual: dict[str, pd.Series], name: str, values: np.ndarray, low: float,
                 high: float) -> None:
    """Note each of `values` under `low` or over `high`, the ends of the Training rows' own."""
    for rows, side, end in ((values < low, "below", low), (values > high, "above", high)):
        if rows.any():
            note_unusual(unusual, f"{name} {side} every Training row's", rows,
                         f"{name} " + pd.Series(values).astype("string")
                         + f", {side} every Training row's ({end:,.6g})")


def predict_rows(weights: dict[str, dict[str, object]], rows: dict[str, object], *,
                 by: Callable[[dict[str, np.ndarray], dict[str, object],
                               dict[str, np.ndarray]], np.ndarray]) -> dict[str, np.ndarray]:
    """The model's prediction of each whole row, `by` the way of predicting its weights take,
    and NaN for the others: a number, the chance of each class, or the share of rows like it
    still without the event after some days."""
    facts, count = weights["facts"], len(rows["is_whole"])
    names = [f"chance_{label}" for label in facts["classes"]]
    if not names:
        names = facts.get("outputs", ["prediction"])
    predictions = np.full((count, len(names)), np.nan)
    whole = np.flatnonzero(rows["is_whole"])
    for first in range(0, len(whole), PREDICTED_AT_ONCE):
        at = whole[first:first + PREDICTED_AT_ONCE]
        # A model that reads no Predictor still has to be told how many rows there are.
        columns = {"": at}
        for name in facts["predictors"]:
            columns[name] = rows["values"][name][at]
        answers = by(weights["arrays"], facts, columns)
        if facts["target_type"] == "boolean":
            answers = np.column_stack([1 - answers, answers])
        predictions[at] = answers.reshape(len(at), len(names))
    return {name: predictions[:, place] for place, name in enumerate(names) if name != "risk"}


def tell_no_interval(predictions: dict[str, np.ndarray], *, why: str) -> None:
    """Print that the `predictions` have no interval, and `why`, unless no row was predicted."""
    if np.isfinite(predictions["prediction"]).any():
        print(f"The predictions have no interval, since {why}.")


def add_intervals(predictions: dict[str, np.ndarray], rows: dict[str, object],
                  groups: dict[str, np.ndarray], unusual: dict[str, pd.Series], *,
                  half_width: float | None, by_group: dict[str, dict[str, object]],
                  ends: dict[str, object] | None = None) -> None:
    """Add each prediction's interval, as wide as the run found it had to be on the Validation
    rows: `half_width` either side, None for no end. `by_group` gives each category of `groups`
    its own half width at each level (`levels`), the widest of a row's own counting, and the
    levels with too few Validation rows for one (`few`). Where `ends` is given, the width is
    added to the two straight lines it holds in place of the prediction."""
    at = np.flatnonzero(rows["is_whole"])
    low = high = predictions["prediction"][at]
    if ends is not None:
        columns = {name: rows["values"][name][at] for name in ends["predictors"]}
        lines = []
        for end in ("lower", "upper"):
            line = {"intercept": np.asarray(ends[end][0]),
                    "coefficients": np.asarray(ends[end][1:])}
            lines.append(predict_linear(line, ends | {"link": "identity"}, columns)
                         if len(at) else low)
        low, high = np.minimum(*lines), np.maximum(*lines)
    pooled = np.inf if half_width is None else half_width
    width = np.full(len(at), -np.inf if by_group else pooled)
    for name, group in by_group.items():
        labels = pd.Series(groups[name][at], dtype=object)
        widths = pd.Series(group["levels"], dtype=np.float64).fillna(np.inf)
        own = widths.reindex(labels.to_numpy()).fillna(pooled).to_numpy()
        width = np.maximum(width, own)
        is_new = np.zeros(len(rows["is_whole"]), dtype=bool)
        is_new[at[~labels.isin([*group["levels"], *group["few"]]).to_numpy()]] = True
        note_unusual(unusual, f"a level of {name} that no Validation row held, so the interval "
                     "is the one for all levels", is_new)
        if group["few"]:
            print(f"The interval is the one for all levels at each level of {name} with too "
                  "few Validation rows for its own.")
    for name, values in (("prediction_interval_low", low - width),
                         ("prediction_interval_high", high + width)):
        predictions[name] = np.full(len(rows["is_whole"]), np.nan)
        predictions[name][at] = values
