"""How a script that predicts new rows reads the other datasets its model reads, such as a
customer's visits beside the orders it predicts. Its text is copied into the script's functions
file with `predict_functions`, whose steps these add to, for a model that reads one.

The rows of a linked dataset come from a file of its newer rows, from the Study's own rows of
it, or from both: `LinkedFiles`, which the script hands on, says which (`predict_with_linked`).
They are matched to the new rows by the run's one rule, `replay_functions.join_linked_columns`:
the rows with the same keys that were known before the new row's cutoff, and those dated the
cutoff's own day where either has no hour. Where neither gives a dataset any row, its values are
missing, and the script predicts what it still can.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .cache import holds_only_dates
from .data_quality import (duplicate_groups, duplicate_rows, read_rule, repeated_keys,
                           rule_failures)
from .links import NUMBER_SUMMARIES
from .predict_functions import (NOT_A_NUMBER_WORDS, absent_columns_of, columns_with_no_row,
                                predict_file, rows_of_file, study_columns_of)
from .predict_notes import GAP, Note, note_unusual
from .refusals import Refused
from .replay_functions import join_linked_columns, read_linked_rows
from .replay_script import ROWS_FILE
from .units import SECONDS
from .wording import count_of, joined_as_list

# The argument that reads the files given of other datasets without the Study's rows of them.
WITHOUT_STUDY_ROWS = "--without-study-rows"
# How the name of a Clean dataset starts.
DATASET_START = "clean-"

# --- Which rows are asked for -----------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class LinkedFiles:
    """The file of newer rows of each linked dataset (`files`), by the dataset's name, None
    where there is none; and whether to read the Study's rows with a file's
    (`add_study_rows`)."""

    files: dict[str, Path | None]
    add_study_rows: bool


def predict_with_linked(predict: Callable[..., dict[str, np.ndarray]], script: str,
                        new_rows: str, predictions: str, run: dict[str, object],
                        named_files: dict[str, str], add_study_rows: bool) -> None:
    """`predict_file` for a model that reads other datasets. `named_files` names the file of
    each one's newer rows, unless the command line does with `<dataset>=<file>`, and
    `add_study_rows` says whether the Study's rows are read with them, unless the command line
    has `--without-study-rows`. Both go in any place among the other arguments."""
    options, places = [], []
    for argument in sys.argv[1:]:
        name, equals, _ = argument.partition("=")
        is_named = equals and (name in named_files or name.startswith(DATASET_START))
        (options if is_named or argument.startswith("--") else places).append(argument)

    def predict_rows_of(source: Path, folders: dict[str, Path], unusual: list[Note]
                        ) -> dict[str, np.ndarray]:
        linked_files = linked_files_asked_for(options, named_files, add_study_rows)
        return predict(source, folders, unusual, linked_files)

    predict_file(predict_rows_of, script, new_rows, predictions, run, places)


def linked_files_asked_for(options: list[str], named_files: dict[str, str],
                           add_study_rows: bool) -> LinkedFiles:
    """What the command line's `options` ask for, and where they don't say, the names at the
    script's top (`named_files`). A file named there that doesn't exist counts as none."""
    files: dict[str, Path | None] = {}
    for dataset, file in named_files.items():
        files[dataset] = Path(file) if Path(file).is_file() else None
    for option in options:
        dataset, equals, file = option.partition("=")
        if option == WITHOUT_STUDY_ROWS:
            add_study_rows = False
        elif equals and dataset in files:
            files[dataset] = Path(file)
        else:
            raise ValueError(f"This script doesn't know the argument {option}. It takes "
                             f"{WITHOUT_STUDY_ROWS}, and a file for each of "
                             f"{joined_as_list(list(files))}, such as {list(files)[0]}=<file>.")
    return LinkedFiles(files=files, add_study_rows=add_study_rows)


# --- Reading another dataset's rows -----------------------------------------------------------


def read_linked_dataset(folders: dict[str, Path], linked_files: LinkedFiles, *,
                        dataset: str, columns: dict[str, dict[str, object]], known: list[str],
                        sources: dict[str, dict[str, str]], scripts: dict[str, dict[str, str]],
                        fixed_by: list[str] | None = None,
                        left_out: dict[str, object] | None = None,
                        others: dict[str, dict[str, object]] | None = None
                        ) -> dict[str, pd.Series]:
    """The `columns` of the rows of `dataset`: those of the file `linked_files` names for it,
    cleaned as the run cleaned its own, with the Study's where they are asked for, or the
    Study's alone where the file gives none. A row that both have counts once. Where `fixed_by`
    gives the keys of a dataset whose values never change, a row of the file takes the place of
    the Study's of the same keys. `known`, `sources` and `scripts` are as `read_new_rows` takes
    them. `left_out` says which rows prepare left out (`left_out_rows_of`), and `others` gives
    the dataset's other columns, which that can depend on."""
    path = linked_files.files[dataset]
    if others is None:
        others = {}
    from_file = from_study = None
    if path is None:
        print(f"A file of newer rows of {dataset} wasn't given, so its rows in the Study are "
              "read.")
    else:
        from_file = given_rows_of(path, folders, dataset=dataset, columns=columns,
                                  known=known, sources=list(sources), scripts=scripts,
                                  left_out=left_out, others=others)
    if from_file is None or linked_files.add_study_rows:
        from_study = study_rows_of(folders, dataset, columns, sources, scripts)
    if from_file is None and from_study is None:
        print(f"No row of {dataset} was read, so what the model reads of it is missing on "
              "every new row.")
        return columns_with_no_row(columns)
    if from_file is None:
        return from_study
    if from_study is None:
        return from_file
    both = with_given_rows(from_study, from_file, fixed_by)
    tell_rows_in_both(from_study, from_file, both, path.name, dataset, fixed_by)
    return both


def given_rows_of(path: Path, folders: dict[str, Path], *, dataset: str,
                  columns: dict[str, dict[str, object]], known: list[str], sources: list[str],
                  scripts: dict[str, dict[str, str]], left_out: dict[str, object] | None,
                  others: dict[str, dict[str, object]]) -> dict[str, pd.Series] | None:
    """The `columns` of the rows in the file at `path`, given for `dataset`, but those a
    Cleaning script or prepare would leave out. Where it gives none, None, and why is
    printed."""
    instead = f"so the rows of {dataset} in the Study are read"
    if not path.is_file():
        print(f"The file {path}, given for {dataset}, was not found, {instead}.")
        return None
    try:
        read = rows_of_file(path, folders, columns | others, known, sources, scripts)
        file_columns = {name: column[read["kept"]].reset_index(drop=True)
                        for name, column in read["columns"].items()}
        if file_columns and left_out:
            is_left_out = left_out_rows_of(file_columns, **left_out)
            file_columns = {name: column[~is_left_out].reset_index(drop=True)
                            for name, column in file_columns.items()}
    except (ValueError, Refused, OSError) as error:
        print(f"The file {path.name}, given for {dataset}, can't be used, {instead}. {error}")
        return None
    if not file_columns or not len(file_columns[next(iter(columns))]):
        print(f"The file {path.name}, given for {dataset}, has no row to read, {instead}.")
        return None
    if read["why_not_cleaned"]:
        print(f"No Cleaning script cleaned the rows of {path.name}, since "
              f"{read['why_not_cleaned']}.")
    for name in absent_columns_of(read, columns):
        print(f"The file {path.name} has no column {name}, which the model needs of {dataset}, "
              "so it is missing on that file's rows.")
    for name, column in columns.items():
        if len(read["unread"][name]):
            what = NOT_A_NUMBER_WORDS.get(column["type"], "a number")
            print(f"In {path.name}, {count_of(len(read['unread'][name]), 'value')} of {name} "
                  f"can't be read as {what}, and count as missing.")
    return {name: file_columns[name] for name in columns}


def left_out_rows_of(columns: dict[str, pd.Series], *, copies: bool, repeated: list[str],
                     failing: list[str]) -> np.ndarray:
    """Which rows prepare would leave out of a dataset, all of whose `columns` are given: where
    `copies`, each that repeats an earlier row in every column; each that holds a key of one of
    `repeated` that an earlier row holds; and each that fails one of the rules `failing`."""
    is_copy = duplicate_rows(columns)
    is_left_out = rule_failures([read_rule(rule) for rule in failing], columns).rows
    if copies:
        is_left_out = is_left_out | is_copy
    for name in repeated:
        repeats = np.zeros(len(is_copy), dtype=bool)
        repeats[~is_copy] = repeated_keys(columns[name][~is_copy])
        is_left_out = is_left_out | repeats
    return is_left_out


def study_rows_of(folders: dict[str, Path], dataset: str,
                  columns: dict[str, dict[str, object]], sources: dict[str, dict[str, str]],
                  scripts: dict[str, dict[str, str]]) -> dict[str, pd.Series] | None:
    """The `columns` of the rows of `dataset` that the run read, from its Raw data, or from its
    Clean dataset where that can't be used. Where neither can, None, and why is printed."""
    packet = folders["data_packet"]
    try:
        places = read_linked_rows(packet / ROWS_FILE, sources=list(sources),
                                  clean_dataset=dataset)
        return study_columns_of(folders["study"], packet, places, sources, dataset, columns,
                                scripts, what=f"rows of {dataset}")
    except (ValueError, Refused) as error:
        print(f"The rows of {dataset} in the Study weren't read. {error}")
        return None


def with_given_rows(from_study: dict[str, pd.Series], from_file: dict[str, pd.Series],
                    fixed_by: list[str] | None) -> dict[str, pd.Series]:
    """The rows of `from_study`, then those of `from_file` that it doesn't have: the
    same in every one of these columns, of several alike as many as there are. Where `fixed_by`
    names keys, every row of `from_file`, and none of `from_study` with the same keys as one of
    them."""
    both = {}
    for name, column in from_study.items():
        pieces = [column, from_file[name]]
        if isinstance(column.dtype, pd.CategoricalDtype):
            levels = dict.fromkeys([*column.cat.categories,
                                    *from_file[name].cat.categories])
            pieces = [piece.cat.set_categories(list(levels)) for piece in pieces]
        both[name] = pd.concat(pieces, ignore_index=True)
    count, rows = len(next(iter(from_study.values()))), len(next(iter(both.values())))
    names = fixed_by if fixed_by else list(both)
    # Only a row of the Study with a value of the file's in each column can be one of its rows.
    # Looking those up first leaves few to compare whole.
    at = np.arange(count)
    for name in names:
        values = both[name]
        if isinstance(values.dtype, pd.CategoricalDtype):
            values = values.cat.codes
        at = at[values.iloc[at].isin(values.iloc[count:]).to_numpy()]
    compared = np.append(at, np.arange(count, rows))
    alike = duplicate_groups({name: both[name].iloc[compared] for name in names})
    of_study, of_given = alike[:len(at)], alike[len(at):]
    is_kept = np.ones(rows, dtype=bool)
    if fixed_by:
        is_kept[at] = np.bincount(of_given, minlength=len(alike))[of_study] == 0
    else:
        turn = pd.Series(of_given).groupby(of_given).cumcount().to_numpy()
        is_kept[count:] = turn >= np.bincount(of_study, minlength=len(alike))[of_given]
    return {name: column[is_kept].reset_index(drop=True) for name, column in both.items()}


def tell_rows_in_both(from_study: dict[str, pd.Series], from_file: dict[str, pd.Series],
                      both: dict[str, pd.Series], file: str, dataset: str,
                      fixed_by: list[str] | None) -> None:
    """Print how many rows `with_given_rows` left out of `both`, since the Study and the `file`
    given for `dataset` have them. Only the columns the model reads are compared, so two events
    that differ in another column alone count once too."""
    name = next(iter(both))
    count = len(from_study[name]) + len(from_file[name]) - len(both[name])
    if not count:
        return
    if fixed_by:
        print(f"{count_of(count, 'row')} of {dataset} in the Study gave way to those of {file} "
              f"with the same {joined_as_list(fixed_by)}.")
    else:
        print(f"{count_of(count, 'row')} of {file} counted once with the Study's of {dataset}, "
              "being the same in every column the model reads.")


# --- Joining them to the new rows -------------------------------------------------------------


def add_linked_rows(columns: dict[str, pd.Series], linked: dict[str, pd.Series],
                    unusual: list[Note], *, dataset: str, keys: list[str],
                    known_at: str | None, outcome_time: str | None = None,
                    earlier_cutoff: str | None = None,
                    last_values: dict[str, str] | None = None,
                    levels_kept: dict[str, dict[str, object]] | None = None,
                    summaries: dict[str, dict[str, str | None]] | None = None,
                    only_dates: list[str] | None = None, is_told: bool = True) -> None:
    """Add what the columns `linked` of `dataset` say of each row, by the run's rule and under
    its names (`join_linked_columns`). `only_dates` says which of `known_at`, `outcome_time` and
    `earlier_cutoff` held dates with no hour in the run. Where `is_told`, print how many rows
    read one, and note each that lacks a value."""
    if last_values is None:
        last_values = {}
    if levels_kept is None:
        levels_kept = {}
    if summaries is None:
        summaries = {}
    if only_dates is None:
        only_dates = []
    count, cutoffs = len(columns[keys[0]]), {"outcome_time": outcome_time,
                                             "earlier_cutoff": earlier_cutoff}
    is_date = {role: role in only_dates for role in ("known_at", *cutoffs)}
    own = columns | with_a_row_more(columns, keys, {
        name: is_date[role] for role, name in cutoffs.items() if name is not None})
    others = linked | with_a_row_more(
        linked, keys, {} if known_at is None else {known_at: is_date["known_at"]})
    counts, is_on_a_date = join_linked_columns(
        own, others, keys=keys, known_at=known_at, last_values=last_values,
        levels_kept=levels_kept, summaries=summaries, **cutoffs)
    for name in (*last_values.values(), *summaries):
        columns[name] = own[name].iloc[:count]
    if not is_told:
        return
    has_read = counts[:count] > 0
    print(f"{int(has_read.sum()):,} of {count_of(count, 'row')} read at least one row of "
          f"{dataset}.")
    on_a_date = int(is_on_a_date[:count].sum())
    if on_a_date:
        print(f"For {count_of(on_a_date, 'row')}, the last row of {dataset} read is dated the "
              "cutoff's own day. That row or the cutoff has no hour, so nothing shows that the "
              "row came before the cutoff.")
    times = [name for name in cutoffs.values() if name is not None]
    if known_at is not None:
        tell_times_with_no_hour(columns, times, is_date, cutoffs)
    note_no_linked_values(columns, unusual, has_read, dataset=dataset, keys=keys,
                          times=[] if known_at is None else times, last_values=last_values,
                          summaries=summaries)


def with_a_row_more(columns: dict[str, pd.Series], keys: list[str], times: dict[str, bool]
                    ) -> dict[str, pd.Series]:
    """The `keys` and `times` of `columns` with one row more, which has no key and so is matched
    to none. `times` says of each whether it held dates with no hour in the run. If it did, any
    hour is taken off; if not, the row added has one. The rule asks a whole column whether it
    holds only dates, and a few new rows could answer otherwise than the run's did."""
    longer = {name: columns[name].reset_index(drop=True).reindex(range(len(columns[name]) + 1))
              for name in (*keys, *times)}
    for name, is_date in times.items():
        if is_date:
            longer[name] = longer[name].dt.floor("D")
        else:
            longer[name].iloc[-1] = pd.Timestamp("1970-01-01 00:00:01")
    return longer


def tell_times_with_no_hour(columns: dict[str, pd.Series], times: list[str],
                            is_date: dict[str, bool], cutoffs: dict[str, str | None]) -> None:
    """Print which of the cutoffs `times` has no hour on any new row, though the run's did."""
    dates_in_run = [name for role, name in cutoffs.items() if is_date[role]]
    for name in times:
        values = columns[name].to_numpy(dtype=SECONDS)
        if (name not in dates_in_run and not np.isnat(values).all()
                and holds_only_dates(values)):
            print(f"No new row has an hour in {name}, and the run's rows had one. Each is read "
                  "as midnight, so nothing known later that day is read.")


def note_no_linked_values(columns: dict[str, pd.Series], unusual: list[Note],
                          has_read: np.ndarray, *, dataset: str, keys: list[str],
                          times: list[str], last_values: dict[str, str],
                          summaries: dict[str, dict[str, str | None]]) -> None:
    """Note each row that read no row of `dataset` (`has_read`), and each that read some with no
    value to give. `times` are the columns that give its cutoff, none where a row of the dataset
    holds whenever it was known."""
    before = ""
    if len(times) == 1:
        before = f" known before its {times[0]}"
    elif times:
        before = f" known before the earlier of its {joined_as_list(times)}"
    note_unusual(unusual, GAP, f"{dataset} has no row of the same {joined_as_list(keys)}"
                 f"{before}", ~has_read, about=(dataset, *last_values.values(), *summaries))
    for source, name in last_values.items():
        note_unusual(unusual, GAP, f"the last row of {dataset} it reads has no {source}",
                     has_read & columns[name].isna().to_numpy(), about=(name,))
    for source in dict.fromkeys(made["column"] for made in summaries.values()
                                if made["kind"] in NUMBER_SUMMARIES):
        about = [name for name, made in summaries.items() if made["column"] == source]
        note_unusual(unusual, GAP, f"no row of {dataset} it reads has a {source}",
                     has_read & columns[about[0]].isna().to_numpy(), about=tuple(about))
