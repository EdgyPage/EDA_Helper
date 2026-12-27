"""What the tests of effects' and experiment's Replay scripts share (0.6 build ticket 34, part
2): the numbers a script makes again, by the run log's action and parameter, and the check that
a script made each of them again.

A script's result, `<name>-result.json`, has the shape of a model's (`test_replay_script.py`).
Each of its `scores` is one published number:

- `part` is "confirmation" for a number of the Confirmation part, and is any other word for a
  number that isn't;
- `measure` is the log's parameter the number is in, such as "estimate" or "group_effects"; for
  `effects` and `levels`, which hold several numbers of each term or level, it is the name
  inside, such as "lower" or "spread";
- `class` says what the number is about, in words of the builder's: the exposure, the graph, the
  Segment, the term. No two scores share a part, class and measure.
"""

from __future__ import annotations

import ast
import csv
import math
import re
from bisect import bisect_left
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path

import pytest

from eda_helper import replay_script, run_log
from eda_helper.artifacts import id_name_of
from eda_helper.records import LogRow
from eda_helper.run_log.log import standing_rows
from test_replay_models import TOOLBOX, functions_in, ran_without_the_toolbox
from test_replay_script import TOLERANCE, Replayed, functions_file_of

_CHANGE = ("change_from_earlier", "change_low", "change_high")
# The numbers each action's row publishes, which a script makes again and compares.
COMPARED = {
    "effect_estimated": ("estimate", "low", "high", "p_value", "adjusted_p_value",
                         "risk_ratio", "risk_ratio_low", "risk_ratio_high",
                         "minimal_estimate", "minimal_low", "minimal_high", "sensitivity",
                         "interval_sensitivity", *_CHANGE),
    "dependence_tested": ("difference", "low", "high", "p_value", "adjusted_p_value",
                          "group_effects", "detectable", *_CHANGE),
    "graph_question_asked": ("estimate_with_column", "low_with_column", "high_with_column"),
    "randomization_checked": ("p_value", "differences"),
    "design_fitted": ("effects", "lenth_pse", "lenth_margin"),
    "term_tested": ("p_value", "adjusted_p_value"),
    "levels_compared": ("levels",),
}
# The pairs a graph leaves unjoined: a script compares them, or says that it doesn't.
MAYBE_COMPARED = {"graph_checked": ("strength", "low", "high", "threshold")}
# The numbers that say how something was done, which a script takes as given.
TAKEN_AS_GIVEN = {
    "effect_estimated": ("contrast", "rows_read", "clusters", "confidence", "rows_left_out"),
    "dependence_tested": ("contrast", "cuts", "rows_read", "clusters", "confidence"),
    "randomization_checked": ("planned_shares", "rows"),
    "design_fitted": ("rows_read", "confidence"),
    "design_read": ("levels", "empty_cells"),
    # A level can be a number, such as a machine's setting.
    "levels_compared": ("rows_read", "best", "reference"),
    "graph_checked": ("rows_read",),
    "graph_searched": ("tests", "time_limit_minutes", "largest_set_tested"),
    "units_built": ("follow_up_days", "keyless_lag_days", "units", "units_left_out",
                    "units_without_outcome_time"),
}
# The parameters whose numbers go by the name inside, such as an effect's "lower".
_NAMED_INSIDE = ("effects", "levels")


def scripts_in(run_folder: Path) -> dict[str, Path]:
    """Each Replay script in the run's Data packet, by its name."""
    return {path.stem: path for path in sorted((run_folder / "packet" / "replay").glob("*.py"))
            if not path.stem.endswith("_functions")}


def rows_in(run_folder: Path) -> list[LogRow]:
    """The rows of the run's log that still hold."""
    rows = run_log.read_log(run_folder / "packet")
    assert rows is not None, "the run wrote no log"
    return standing_rows(rows)


def targets_estimated_in(run_folder: Path, named: Iterable[str]) -> list[str]:
    """The Targets an effects run gets a script for: those its Run file `named`, then any other
    the log holds an estimate of, such as "reached the end", which the run adds itself."""
    estimated = [row.target for row in rows_in(run_folder) if row.action == "effect_estimated"]
    return list(dict.fromkeys([*named, *estimated]))


def numbers_in(value: object, name: str = "") -> Iterator[tuple[str, float]]:
    """Each finite number inside `value`, with the name nearest it."""
    if isinstance(value, dict):
        for key, held in value.items():
            yield from numbers_in(held, key)
    elif isinstance(value, list):
        for held in value:
            yield from numbers_in(held, name)
    elif (isinstance(value, int | float) and not isinstance(value, bool)
          and math.isfinite(value)):
        yield name, float(value)


def numbers_of(rows: list[LogRow], compared: dict[str, tuple[str, ...]]
               ) -> Counter[tuple[bool, str, float]]:
    """How often `rows` hold each number of `compared`: whether it is Confirmation's, its
    measure and its value."""
    found = Counter()
    for row in rows:
        is_confirmation = row.parameters.get("parts") == ["confirmation"]
        for name in compared.get(row.action, ()):
            for inside, value in numbers_in(row.parameters.get(name)):
                measure = inside if name in _NAMED_INSIDE else name
                found[is_confirmation, measure, value] += 1
    return found


def unsorted_numbers_of(rows: list[LogRow]) -> set[tuple[str, str]]:
    """The action and parameter of each number in `rows` that no list above names: an estimate
    a run gained with no part of a script."""
    return {(row.action, name) for row in rows for name, value in row.parameters.items()
            if any(numbers_in(value)) and not any(
                name in listed.get(row.action, ())
                for listed in (COMPARED, MAYBE_COMPARED, TAKEN_AS_GIVEN))}


def scores_of(ran: Replayed) -> list[dict[str, object]]:
    """The published numbers in a script's result, each named once."""
    assert ran.result is not None, ran.printed
    scores = ran.result["scores"]
    names = Counter((score["part"], score["class"], score["measure"]) for score in scores)
    assert {name for name, count in names.items() if count > 1} == set()
    return scores


def assert_each_number_is_compared(rows: list[LogRow], ran: Replayed) -> None:
    """The script compared each number that `rows` publish, once for each time they do, and none
    that they don't."""
    compared = Counter((score["part"] == "confirmation", score["measure"], score["published"])
                       for score in scores_of(ran))
    published = numbers_of(rows, COMPARED)
    assert published
    assert published - compared == Counter(), "published, and not compared"
    assert compared - published - numbers_of(rows, MAYBE_COMPARED) == Counter(), (
        "compared, and not published")


def assert_each_number_is_made_again(ran: Replayed) -> None:
    """The script made each number it compared again, within the tolerance."""
    for score in scores_of(ran):
        assert score["reproduced"] is not None, score
        assert score["reproduced"] == pytest.approx(score["published"], rel=TOLERANCE,
                                                    abs=1e-9), score


def replayed_in(run_folder: Path, folder: Path) -> dict[str, Replayed]:
    """What each script of the run left, by its name, run in a Python with no Toolbox that
    starts in `folder`."""
    return ran_without_the_toolbox(scripts_in(run_folder).values(), folder)


def replay_problems(ran: dict[str, Replayed], expected: dict[str, list[LogRow]], *,
                    has_raw_data: bool = True) -> dict[str, str]:
    """What is wrong with what a run's scripts left, by name, where anything is: `expected`
    holds the rows of the log each script answers for. Each must say just that it matches, or,
    where the Study has no Raw data, that it matches from the Clean dataset."""
    problems = dict.fromkeys(sorted(set(expected) ^ set(ran)), "no script, or one too many")
    for name in sorted(set(expected) & set(ran)):
        if ran[name].result is None:
            problems[name] = ran[name].printed
            continue
        try:
            verdict = ran[name].result["verdict"]
            assert verdict.startswith("matches"), ran[name].result["differences"]
            assert (verdict == "matches") == has_raw_data, verdict
            assert has_raw_data or "cleaning wasn't checked" in verdict, verdict
            assert_each_number_is_compared(expected[name], ran[name])
            assert_each_number_is_made_again(ran[name])
        except AssertionError as error:
            problems[name] = str(error)
    return problems


def number_columns_of(path: Path) -> dict[str, list[float]]:
    """Each column of the packet's table at `path` that holds numbers with a fraction, with its
    finite values."""
    with path.open(encoding="utf-8", newline="") as opened:
        header, *rows = csv.reader(opened)
    columns = {}
    for name, cells in zip(header, zip(*rows, strict=True), strict=False):
        try:
            values = [float(cell) for cell in cells if cell not in ("", "True", "False")]
        except ValueError:
            continue
        finite = [value for value in values if math.isfinite(value)]
        if any(not value.is_integer() for value in finite):
            columns[name] = finite
    return columns


# The packet's tables a script answers for by their numbers, by how the file's name starts, and
# those it doesn't: what a run plans or measures of itself, and what the script names as not
# covered. A table in neither fails a test.
TABLES_COMPARED = ("node-effects-", "confirmation-", "effect-dependence-",
                   "dependence-confirmation-", "graph-questions-", "robustness",
                   "experiment-effects-", "experiment-anova-", "best-level-", "balance",
                   "sample-ratio")
TABLES_NOT_COMPARED = ("run-plan", "run-summary", "confirmation-openings", "adjustment-sets",
                       "units-", "graph-checks", "graph-search-links", "bayesian-network-",
                       "what-if-", "experiment-cells")
# The columns of those tables a script takes as given or only prints. `spread_low` and
# `spread_high` are here since the log may not hold them.
COLUMNS_NOT_COMPARED = {"contrast_low", "contrast_high", "cut_low", "cut_high", "level",
                        "subtracted", "planned_share", "sum_of_squares", "F", "spread_low",
                        "spread_high"}


def table_problems(run_folder: Path, rans: Iterable[Replayed]) -> list[str]:
    """Each table of the packet that no list names, and each column of numbers of a compared
    table that holds one no script of `rans` compared: an estimate the run publishes and no
    script knows of."""
    compared = sorted(score["published"] for ran in rans for score in scores_of(ran))
    problems = []
    for path in sorted((run_folder / "packet" / "table").glob("*.csv")):
        if path.name.startswith(TABLES_NOT_COMPARED):
            continue
        if not path.name.startswith(TABLES_COMPARED):
            problems.append(f"{path.name}: no list names this table")
            continue
        problems += [f"{path.name}: {name}" for name, values in number_columns_of(path).items()
                     if name not in COLUMNS_NOT_COMPARED
                     and not all(_is_among(value, compared) for value in values)]
    return problems


def _is_among(value: float, ordered: list[float]) -> bool:
    """Whether `value` is one of the `ordered` numbers, but for how a CSV file writes it."""
    place = bisect_left(ordered, value)
    return any(math.isclose(value, near, rel_tol=1e-9, abs_tol=1e-300)
               for near in ordered[max(place - 1, 0):place + 1])


def words_of(text: str) -> str:
    """`text` as one line of words, without the marks of a comment or a string, so a sentence
    is found however a script breaks it over lines."""
    return " ".join(re.sub(r"[#\"'\\]", " ", text).split())


def shape_problems(run_folder: Path) -> list[str]:
    """What isn't as D30 says of the run's scripts: each is its opening, its imports, its
    numbered steps and one call, beside a functions file that never imports the Toolbox and
    copies the Toolbox's code letter for letter; and its recipe builds the same two again."""
    originals = {}
    for path in TOOLBOX.rglob("*.py"):
        if path.name != "replay_functions.py":
            for name, source in functions_in(path.read_text(encoding="utf-8")).items():
                originals.setdefault(name, set()).add(source)
    problems = []
    scripts = scripts_in(run_folder)
    for name, script in scripts.items():
        text, beside = (path.read_text(encoding="utf-8")
                        for path in (script, functions_file_of(script)))
        kinds = [type(statement).__name__ for statement in ast.parse(text).body]
        if kinds != ["Expr", "ImportFrom", "ImportFrom", "FunctionDef", "If"]:
            problems.append(f"{name} holds more than its steps: {kinds}")
        problems += [f"{name} is too wide: {line}" for line in text.splitlines()
                     if len(line) > replay_script.LINE_WIDTH]
        if re.search(r"^\s*(?:from|import) eda_helper", beside, re.MULTILINE):
            problems.append(f"{name} imports the Toolbox")
        problems += [f"{name}: {function} isn't the Toolbox's"
                     for function, source in functions_in(beside).items()
                     if function in originals and source not in originals[function]]
        again = replay_script.write_script(script.with_suffix(".json"))
        if [path.read_text(encoding="utf-8") for path in again] != [text, beside]:
            problems.append(f"{name}'s recipe builds other files")
    return problems


def effects_problems(run_folder: Path, targets: list[str], away: Path) -> list[object]:
    """What is wrong with the scripts of an effects run, one for each of `targets`."""
    rows, ran = rows_in(run_folder), replayed_in(run_folder, away)
    expected = {f"effects-{id_name_of(target)}": [row for row in rows if row.target == target]
                for target in targets}
    # A pair of Nodes is checked under a graph, for every Target.
    pairs = [row for row in rows if row.action == "graph_checked"]
    found = replay_problems(ran, {name: held + pairs for name, held in expected.items()})
    return [found] if found else table_problems(run_folder, ran.values())


def experiment_problems(run_folder: Path, away: Path) -> list[object]:
    """What is wrong with the one script of an experiment run."""
    ran = replayed_in(run_folder, away)
    found = replay_problems(ran, {"experiment": rows_in(run_folder)})
    return [found] if found else table_problems(run_folder, ran.values())
