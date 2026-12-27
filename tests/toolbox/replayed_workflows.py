"""What the tests of forecast's, periods' and describe's Replay scripts share (0.6 build ticket
35, part 2), beside `replayed_estimates.py`: the tables a script makes again.

A run of each leaves one script, named for its Workflow: `forecast.json`, its recipe,
`forecast.py` and its functions file. A run that published no number one can make again, such
as a periods run with too few weeks to search, leaves none, and the packet's README says why.

A script's result has the shape of effects' (`replayed_estimates.py`): each of its `scores` is
one number of the run log. The packet's tables hold more than the log. So the script also
writes each table it makes again (`TABLES`) to the folder `<name>-tables` beside itself, as a
CSV file under the name of the packet's own, with the same rows in the same order and at least
its columns of numbers. It compares the two, and a cell that differs is in the result's
`differences`, by the name of the table's file, so "matches" is said of the tables too. A
packet with no such table is said to have none, and stops nothing.

What the script doesn't make again it names, as every script does.
"""

from __future__ import annotations

import csv
import math
import re
from pathlib import Path

from replayed_estimates import (COMPARED, numbers_of, replay_problems, replayed_in, rows_in,
                                scripts_in, words_of)
from test_replay_script import TOLERANCE, Replayed

# The packet's tables each script makes again, by how the file's name starts.
TABLES = {
    "forecast": ("weekly-series-", "forecast-ahead-"),
    "periods": ("in-sample-effects-", "held-out-effects-", "leads-"),
    "describe": ("quantiles", "fits-", "levels", "missing-by-column", "missing-patterns",
                 "associations", "collinearity", "condition-indices", "collinear-clusters",
                 "row-groups", "psi-between-parts", "psi-between-years", "control-chart-",
                 "capability-"),
}
# The tables a script may leave, each with what the script then calls it where it says what it
# doesn't make again: a pattern, or None for one that is no result of the data's.
NOT_COVERED = {
    "forecast": {"forecast-methods-": "other methods?|methods? not kept",
                 "forecast-read": None},
    "periods": {"period-search-": "search", "distances-": "distance|search",
                "bands-": "bands|each week s (?:values|spread)",
                "control-chart-": "control chart",
                "segment-misses-": "misses|missed",
                "targets-by-period-": "target", "grid-": None, "dated-data": None,
                "period-columns": None},
    "describe": {"unusual-rows": "unusual rows", "unusual-row-differences": "unusual rows",
                 "gaussian-graphical-model": "adjusted graph",
                 "adversarial-validation": "adversarial validation",
                 "top-terms-": "terms|words"},
}
OF_THE_RUN = ("run-plan", "run-summary", "confirmation-openings")


def table_at(path: Path) -> dict[str, list[str]]:
    """The cells of the CSV file at `path`, by column."""
    with path.open(encoding="utf-8", newline="") as opened:
        header, *rows = csv.reader(opened)
    return {name: [row[place] for row in rows] for place, name in enumerate(header)}


def tables_of(run_folder: Path) -> list[Path]:
    """The packet's tables that hold a result of the run's, and a row."""
    return [path for path in sorted((run_folder / "packet" / "table").glob("*.csv"))
            if not path.name.startswith(OF_THE_RUN) and any(table_at(path).values())]


def tables_to_make_again(run_folder: Path, workflow: str) -> list[Path]:
    """The packet's tables the script of `workflow` must make again."""
    return [path for path in tables_of(run_folder)
            if path.name.startswith(TABLES[workflow])]


def _number_of(cell: str) -> float | None:
    """The number a cell holds, a yes or no as 1 or 0; None for none."""
    if cell in ("True", "False"):
        return float(cell == "True")
    try:
        return float(cell)
    except ValueError:
        return None


def _is_alike(published: str, made: str) -> bool:
    """Whether two cells hold the same text, or the same number within the tolerance."""
    if published == made:
        return True
    numbers = _number_of(published), _number_of(made)
    if None in numbers:
        return False
    return math.isclose(*numbers, rel_tol=TOLERANCE, abs_tol=1e-9)


def table_differences(published: Path, made: Path) -> list[str]:
    """How the table a script made at `made` differs from the packet's at `published`: a column
    of numbers it lacks, or a column of both whose cells differ."""
    if not made.is_file():
        return [f"{published.name} wasn't made again"]
    ours, theirs = table_at(published), table_at(made)
    problems = []
    for name, cells in ours.items():
        if name not in theirs:
            held = [cell for cell in cells if cell]
            if held and all(_number_of(cell) is not None for cell in held):
                problems.append(f"{published.name} lacks {name}")
            continue
        if len(cells) != len(theirs[name]):
            return [f"{published.name} has {len(theirs[name])} rows, not {len(cells)}"]
        differing = [pair for pair in zip(cells, theirs[name], strict=True)
                     if not _is_alike(*pair)]
        # Text can say a number in words, which the script needn't write again.
        if differing and name not in ("sentence", "description", "parameters"):
            problems.append(f"{published.name}: {name} differs, first {differing[0]}")
    return problems


def said_in(script: Path) -> str:
    """The words of the script at `script`, in small letters."""
    return words_of(script.read_text(encoding="utf-8")).lower()


def table_problems(run_folder: Path, workflow: str) -> list[str]:
    """Each table of the packet the script didn't make again as published, each it leaves and
    doesn't name, and each that no list above knows of."""
    [script] = scripts_in(run_folder).values()
    said = said_in(script)
    to_make = tables_to_make_again(run_folder, workflow)
    problems = []
    for path in to_make:
        problems += table_differences(path, tables_folder_of(script) / path.name)
    for path in set(tables_of(run_folder)) - set(to_make):
        names = [name for start, name in NOT_COVERED[workflow].items()
                 if path.name.startswith(start)]
        if not names:
            problems.append(f"{path.name}: no list names this table")
        elif names[0] is not None and re.search(names[0], said) is None:
            problems.append(f"{path.name}: the script doesn't say it leaves this out")
    return problems


def tables_folder_of(script: Path) -> Path:
    """The folder of the tables the script at `script` made again."""
    return script.with_name(f"{script.stem}-tables")


def has_a_number(run_folder: Path) -> bool:
    """Whether the run published a number a script makes again."""
    return bool(numbers_of(rows_in(run_folder), COMPARED))


def workflow_problems(run_folder: Path, workflow: str, away: Path, *,
                      has_raw_data: bool = True) -> list[object]:
    """What is wrong with the one script of a run of `workflow`, run from the folder `away`: a
    number or a table it didn't make again, or a script where there is nothing to make."""
    if not has_a_number(run_folder):
        readme = (run_folder / "packet" / "README.md").read_text(encoding="utf-8")
        says_why = "no Replay script" in " ".join(readme.split())
        return [] if says_why and not scripts_in(run_folder) else [
            "the run has no number to make again, and its README doesn't say so"]
    ran: dict[str, Replayed] = replayed_in(run_folder, away)
    found = replay_problems(ran, {workflow: rows_in(run_folder)}, has_raw_data=has_raw_data)
    return [found] if found else table_problems(run_folder, workflow)
