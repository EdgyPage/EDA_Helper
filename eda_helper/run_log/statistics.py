"""The raw statistics of a run's fits and sets, as its log holds them (`statistics_of`), and the
predictions they were worked out from (`kept_predictions_of`), which the Data packet holds for
the fits that have a Model card. Any other fit's aren't kept: its row of the register says how
to fit it again, and the hash of the rows it was scored on and its own totals check the new
fit."""

from __future__ import annotations

import csv
from itertools import batched
from pathlib import Path

import pandas as pd

from ..artifacts import artifact_id_of, packet_files_of
from ..records import LogRow
from ..refusals import refuse
from .actions import ACTIONS
from .log import standing_rows

# How the ids of the tables of kept predictions start, before the Target's name: the Validation
# rows', and the Confirmation rows'.
KEPT_PREDICTIONS = "table:kept-predictions"
CONFIRMATION_PREDICTIONS = "table:confirmation-kept-predictions"
# That of a category's leading model, before the branch's label.
CATEGORY_PREDICTIONS = "table:category-kept-predictions"
# How many lines of a table of predictions are held as text at once.
_LINES_AT_ONCE = 10_000


def statistics_of(rows: list[LogRow]) -> pd.DataFrame | None:
    """The raw statistics in the `rows` of a run's log that still stand, a row for each fit or
    set, on each part, route and policy, with a column for each parameter of `statistics_kept`,
    which `run-log-actions.csv` explains, and the `target`. None for a log from before them.
    `run_log.read_log(packet)` gives the rows, from a run's `packet` folder.
    `raw_statistics.statistics_of` is another function: it works them out from predictions."""
    held = [row for row in standing_rows(rows) if row.action == "statistics_kept"]
    if not held:
        return None
    action = ACTIONS["statistics_kept"]
    found = {"target": [row.target for row in held]}
    for name in (*action.parameters, *action.may_fill):
        found[name] = [row.parameters.get(name) for row in held]
    # A set's rows have no fit, and a fit's number stays whole beside them. Only a yes/no Target
    # names a positive class: pandas 3 would read the others' None as NaN beside its text.
    return pd.DataFrame(found | {"fit": pd.Series(found["fit"], dtype="Int64"),
                                 "positive": pd.Series(found["positive"], dtype=object)})


def kept_predictions_of(packet: Path, target: str, *, branch: str = "") -> pd.DataFrame:
    """The predictions of `target` in `packet`, the folder of that name inside the run's or the
    Report's folder, a line for each row scored on Validation, then on Confirmation where that
    was opened: its `row` in the Clean dataset, from 0, `part`, `unit`, `actual` value and
    `weight`, and a column `fit-<number>` for each fit that has a Model card (`fit-8` is
    `model-8`), `fit-<number> <class>` for each class of a Target of several. A fit not scored
    on a part is empty there. With `branch`, such as "branch-2", the predictions are those of
    the model picked for that category's own search, on its rows of Validation."""
    if branch:
        files = packet_files_of(artifact_id_of(CATEGORY_PREDICTIONS, target, branch), packet)
    else:
        files = [*packet_files_of(artifact_id_of(KEPT_PREDICTIONS, target), packet),
                 *packet_files_of(artifact_id_of(CONFIRMATION_PREDICTIONS, target), packet)]
    if not files:
        refuse(f'This Data packet holds no predictions of "{target}". Give the name of a '
               "Target of an explore run made with EDA Helper 0.7 or later. A time-to-event "
               "Target has none.")
    return pd.concat([_table_in(file) for file in files], ignore_index=True)


def _table_in(file: Path) -> pd.DataFrame:
    """The table of predictions in the CSV `file`, each number to the last digit it was written
    with, NaN where its cell is empty. Its text is read some lines at a time, so that memory
    holds the numbers alone."""
    pieces = []
    with file.open(encoding="utf-8", newline="") as opened:
        lines = csv.reader(opened)
        header = next(lines)
        numbers = [name for name in header if name not in ("row", "part", "unit")]
        for some in batched(lines, _LINES_AT_ONCE):
            piece = pd.DataFrame(some, columns=header)
            piece[numbers] = piece[numbers].replace("", "nan").astype(float)
            pieces.append(piece.astype({"row": int, "unit": int, "part": "category"}))
    # A file is of one part.
    return pd.concat(pieces, ignore_index=True).astype({"part": str})
