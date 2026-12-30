"""What the Replay scripts of forecast, periods and describe share, kept here as ordinary code
so it can be read and tested. `replay_script.write_script` copies what a script needs into its
functions file, as it copies the functions of `replay_functions`.

The run log holds few of these runs' numbers, and the Data packet's tables hold the rest. So
such a script hands on `numbers`, each number of the log by its part and what it is about, and
`tables`, each table it made again by the name of the packet's file. It writes the tables beside
itself and compares each with the packet's own.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import pandas as pd

# How far a cell may be from the published one and still be the same: as a share of it, and for
# a cell near 0.
CELL_TOLERANCE = 1e-6
CELL_ROUNDING = 1e-9
# The Data packet's folder of tables, and of its scripts.
TABLE_FOLDER = "table"
SCRIPT_FOLDER = "replay"


def start_results() -> tuple[dict[str, dict[str, dict[str, float]]], dict[str, pd.DataFrame]]:
    """An empty place for the numbers and one for the tables."""
    return {}, {}


def add_numbers(numbers: dict[str, dict[str, dict[str, float]]], part: str, about: str,
                found: dict[str, float]) -> None:
    """Add the numbers `found` of one thing, `about`, worked out on `part`."""
    numbers.setdefault(part, {}).setdefault(about, {}).update(found)


def write_tables(packet: Path, numbers: dict[str, dict[str, dict[str, float]]],
                 tables: dict[str, pd.DataFrame], *, folder: str
                 ) -> dict[str, dict[str, dict[str, float]]]:
    """Write each of `tables` to `folder` beside this script, in place of those an earlier run
    of it left there, and return the `numbers`."""
    written = packet / SCRIPT_FOLDER / folder
    written.mkdir(exist_ok=True)
    for old in written.glob("*.csv"):
        old.unlink()
    for name, table in tables.items():
        table.to_csv(written / name, index=False, encoding="utf-8", lineterminator="\n")
    return numbers


def cells_of(path: Path) -> dict[str, list[str]]:
    """The cells of the CSV file at `path`, by column."""
    with path.open(encoding="utf-8", newline="") as opened:
        header, *rows = csv.reader(opened)
    cells = {}
    for place, name in enumerate(header):
        cells[name] = [row[place] for row in rows]
    return cells


def is_same_cell(made: str, published: str) -> bool:
    """Whether two cells hold the same text, or the same number but for rounding."""
    if made == published:
        return True
    try:
        numbers = float(made), float(published)
    except ValueError:
        return False
    return math.isclose(*numbers, rel_tol=CELL_TOLERANCE, abs_tol=CELL_ROUNDING)


def table_differences_of(made: Path, published: Path) -> list[str]:
    """How each table in the folder `made` differs from the one of its name in the folder
    `published`, a sentence for each column that does. Say which tables were compared, and which
    the packet has none of."""
    sentences = []
    compared = []
    for path in sorted(made.glob("*.csv")):
        if not (published / path.name).is_file():
            print(f"The Data packet has no table {path.name}, so the one made again wasn't "
                  "compared.")
            continue
        compared.append(path.name)
        ours, theirs = cells_of(path), cells_of(published / path.name)
        for column, cells in ours.items():
            others = theirs.get(column)
            if others is None or len(others) != len(cells):
                sentences.append(f"The table {path.name} has other rows or columns here than "
                                 f"in the Data packet ({column}).")
                break
            same = [is_same_cell(*pair) for pair in zip(cells, others, strict=True)]
            apart = [row for row, is_same in enumerate(same, start=1) if not is_same]
            if apart:
                first = apart[0]
                sentences.append(
                    f"In the table {path.name}, {column} differs in {len(apart)} of "
                    f"{len(cells)} rows. In row {first} it is {cells[first - 1] or 'empty'} "
                    f"here and {others[first - 1] or 'empty'} in the Data packet.")
    if compared:
        print(f"\nTables compared with the Data packet's: {', '.join(compared)}. Those made "
              f"again are in the folder {made.name}.")
    for sentence in sentences:
        print(sentence)
    return sentences


def verdict_with_tables(verdict: str, apart: list[str]) -> str:
    """The `verdict` on the numbers once the tables' differences, `apart`, are counted too."""
    if not apart:
        return verdict
    tables = (f"Of the tables' columns, {len(apart)} differ from the Data packet's. {apart[0]}")
    if verdict.startswith("matches"):
        return f"doesn't match: every number of the run log does, but not every table. {tables}"
    return f"{verdict} {tables}"
