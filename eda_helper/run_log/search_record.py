"""A run's searches as its log tells them (`search_of`): each Target's tree of branches, what
was offered, refused, scored and taken on each, in the order it ran, and the sets of fits it
ended with. It is made from the log's rows alone, so a page or a later step that draws the
search needs nothing else."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from itertools import chain

from ..records import LogRow
from .actions import SEARCH_STEPS
from .log import standing_rows

# What a log with no row of a search can't tell.
_UNAVAILABLE = (
    "This log has no row for a branch of a search, so it can't say which rows, columns and "
    "models each search had. A run from before EDA Helper 0.7 wrote none.",
    "It doesn't say what each stage of a search offered, or what was refused before a fit.",
    "It names no set of fits, so it can't say which fit serves which rows.")


@dataclass(frozen=True, kw_only=True)
class LoggedBranch:
    """One branch of a Target's search: its `identifier`, the `parent` it was split from ("" for
    a first one), how many splits are above it (`depth`), the `cycle` it was opened in, its
    `rule`, and its `rows` in each part of the Split. `not_searched` says why the search passed
    it by, and `taken_away` why a later choice took it out of the answer, each "" where neither
    happened."""

    identifier: str
    target: str
    parent: str
    depth: int
    cycle: int
    rule: str
    rows: dict[str, int]
    not_searched: str = ""
    taken_away: str = ""


@dataclass(frozen=True, kw_only=True)
class SearchRecord:
    """The searches of one run: their `branches`, each Target's in the order they were opened;
    the parameters of each of the `sets` by its id; and, a sentence each, what is `unavailable`
    in a log from before searches were written down."""

    branches: tuple[LoggedBranch, ...]
    sets: dict[str, dict[str, object]]
    unavailable: tuple[str, ...]
    _steps: dict[str, list[LogRow]] = field(default_factory=dict, repr=False)

    def steps_at(self, branch: str) -> list[LogRow]:
        """The log's rows about `branch` after the one that opened it, in the order the search
        ran."""
        return list(self._steps.get(branch, []))

    def path_to(self, branch: str) -> list[str]:
        """The ids of the branches from the first one down to `branch`."""
        parents = {each.identifier: each.parent for each in self.branches}
        path = [branch]
        while parents[path[-1]]:
            path.append(parents[path[-1]])
        return path[::-1]


def search_of(rows: list[LogRow]) -> SearchRecord:
    """The searches that the `rows` of a run's log tell of, from those that still stand.
    `run_log.read_log(packet)` gives the rows, from a run's `packet` folder. For example, where
    `found = run_log.search_of(run_log.read_log(packet))`, `found.branches` lists each branch,
    and `found.steps_at(found.branches[0].identifier)` gives the first one's steps in order."""
    standing = standing_rows(rows)
    by_target: dict[str, list[LogRow]] = {}
    for row in standing:
        if row.action in SEARCH_STEPS:
            by_target.setdefault(row.target, []).append(row)
    opened: list[LogRow] = []
    steps: dict[str, list[LogRow]] = {}
    for searched in by_target.values():
        # A run that goes on after a change adds its changed rows at the log's end.
        for row in sorted(searched, key=lambda row: row.parameters["place"]):
            if row.action == "branch_opened":
                opened.append(row)
            else:
                steps.setdefault(row.parameters["branch"], []).append(row)
    taken_away = _taken_away_in(opened, steps.values())
    return SearchRecord(
        branches=tuple(_branch_of(row, taken_away) for row in opened),
        sets={row.parameters["set"]: row.parameters for row in standing
              if row.action == "set_frozen"},
        unavailable=() if opened else _UNAVAILABLE, _steps=steps)


def _branch_of(row: LogRow, taken_away: dict[str, str]) -> LoggedBranch:
    """The branch that `row` opened."""
    opened = row.parameters
    return LoggedBranch(
        identifier=opened["branch"], target=row.target, parent=opened["parent"],
        depth=opened["depth"], cycle=opened["cycle"], rule=opened["rule"], rows=opened["rows"],
        not_searched=row.reason if opened.get("not_searched") else "",
        taken_away=taken_away.get(opened["branch"], ""))


def _taken_away_in(opened: list[LogRow], steps: Iterable[list[LogRow]]) -> dict[str, str]:
    """Why each branch that a later choice took away went, by its id: those it names and every
    one under them. The first choice to take a branch away gives its reason."""
    children_of: dict[str, list[str]] = {}
    for row in opened:
        children_of.setdefault(row.parameters["parent"], []).append(row.parameters["branch"])
    closing = [row for row in chain.from_iterable(steps) if row.parameters.get("closes")]
    reasons: dict[str, str] = {}
    for row in sorted(closing, key=lambda row: row.parameters["place"]):
        waiting = list(row.parameters["closes"])
        while waiting:
            branch = waiting.pop()
            if branch not in reasons:
                reasons[branch] = row.reason
                waiting += children_of.get(branch, [])
    return reasons
