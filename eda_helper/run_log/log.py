"""The run log: `run-log.csv` in the Data packet, one row for each decision a step or the runner
logs, by the person or by the Toolbox, step after step. Which choices each Workflow logs, and
which it doesn't, is in `actions.about_the_log`.

- A step records each choice it makes with `record_action`, in its result's `log_rows`. A row's
  action and what it must fill are in the dictionary, `actions.ACTIONS`.
- The runner adds a step's rows to the log once the step is done (`with_step_rows`), and each of
  the person's Decisions once it reads it (`with_answers`), and writes both files
  (`write_log`). It only adds rows. Where a step runs again and chooses something else, or an
  answer changed, the new row `replaces` the old one's number.
- `read_log` reads the log back, and `follow_model` and `follow_column` give the rows that made
  one.

A row holds no row of the data and no time, so the same run gives the same log."""

from __future__ import annotations

import csv
import json
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import numpy as np

from ..records import Decision, LogRow, Proposal
from ..refusals import refuse
from ..wording import joined_as_list
from .actions import ACTIONS, COLUMNS, OF_ONE_SEARCH, PERSON, SEARCH_STEPS, TOOLBOX
from .lineage import decision_in

LOG_FILE = "run-log.csv"
ACTIONS_FILE = "run-log-actions.csv"
# The action of each of a person's answers to a Proposal.
ANSWERS = {"accept": "proposal_accepted", "change": "proposal_changed",
           "reject": "proposal_rejected"}
# How a person settled a Proposal, by their answer, as the end of a sentence.
_SETTLED = {"accept": "accepted {what}{in_bulk} as it was made",
            "change": "accepted {what}{in_bulk} with another value",
            "reject": "rejected {what}"}
# The parameters that say, with a row's columns, which choice it is about.
_WHICH_CHOICE = ("proposal", "check", "part", "stage", "stand_in", "model", "family", "graph",
                 "node", "segment", "modifier_node", "modifier", "first_node", "second_node",
                 "branch", "set", "factor", "term", "search", "earlier", "later", "measure",
                 "first", "second", "population", "route")
WITHDRAWN = "choice_withdrawn"


def record_action(rows: list[LogRow], action: str, *, by: str = TOOLBOX, reason: str,
                  parameters: dict[str, object] | None = None, replaces: int | None = None,
                  **columns: str) -> LogRow:
    """Add the next row to `rows` and return it: the `action` taken `by` the person or the
    Toolbox, with its `reason`, its `parameters`, as JSON keeps them, the number of the earlier
    row it `replaces`, and the text of its other `columns`. Refuses an action the dictionary
    doesn't hold, anyone who can't take it, and a row without something it must fill."""
    if action not in ACTIONS:
        refuse(f'The run log has no action "{action}". Add it to run_log/actions.py first.')
    entry = ACTIONS[action]
    if by not in entry.by:
        refuse(f'A {by} can\'t take the action "{action}": only the {joined_as_list(entry.by)} '
               "can.")
    given = {**columns, "replaces": replaces}
    parameters = {} if parameters is None else _as_json_keeps(parameters)
    missing = [name for name in entry.columns if given.get(name) in (None, "")]
    missing += [name for name in entry.parameters if name not in parameters]
    reason = " ".join(reason.split())
    if not reason:
        missing.append("reason")
    if missing:
        refuse(f'A row of the action "{action}" must fill {joined_as_list(missing)}.')
    number = len(rows) + 1
    if replaces is not None and not 1 <= replaces < number:
        refuse(f"Row {number} of the run log can't replace row {replaces}: a row replaces only "
               "an earlier one.")
    row = LogRow(number=number, action=action, by=by, reason=reason, parameters=parameters,
                 replaces=replaces, **columns)
    rows.append(row)
    return row


def _as_json_keeps(parameters: dict[str, object]) -> dict[str, object]:
    """`parameters` as they read back from the log: a tuple as a list, a NumPy number as a plain
    one, and a number that isn't finite as None."""
    text = json.dumps(parameters, ensure_ascii=False, default=np.generic.item)
    return json.loads(text, parse_constant=_no_number)


def _no_number(_: str) -> None:
    """What JSON has in place of a number that isn't finite."""


def settled_text(decision: Decision, what: str = "its Proposal") -> str:
    """How a person's `decision` settled `what`, as a sentence for a row's reason."""
    in_bulk = " in bulk," if decision.made_in_bulk else ""
    return f"A person {_SETTLED[decision.answer].format(what=what, in_bulk=in_bulk)}."


# --- The runner's part ------------------------------------------------------------------------


def with_step_rows(rows: list[LogRow], step: str, made: list[LogRow],
                   proposals: list[Proposal], targets: list[str]) -> list[LogRow]:
    """`rows` with what `step` decided in its last pass: the rows it `made` and its `proposals`,
    each about one of `targets` where its id names it. A choice the log already holds adds no
    row. One that changed replaces its earlier row, and one no longer made is withdrawn."""
    found = [replace(row, step=step) for row in [*made, *_proposal_rows(proposals, targets)]]
    earlier = [row for row in standing_rows(rows)
               if row.step == step and row.action not in ANSWERS.values()]
    unchanged = _taken_in_order(earlier, found, _content_of)
    new = [row for row, same in zip(found, unchanged, strict=True) if same is None]
    unchanged_numbers = {row.number for row in unchanged if row is not None}
    changed = [row for row in earlier if row.number not in unchanged_numbers]
    replaced = _taken_in_order(changed, new, _choice_of)
    added = list(rows)
    for row, old in zip(new, replaced, strict=True):
        added.append(replace(row, number=len(added) + 1,
                             replaces=None if old is None else old.number))
    replaced_numbers = {row.number for row in replaced if row is not None}
    for old in changed:
        if old.number not in replaced_numbers:
            _withdraw(added, old, "The step ran again, and its later rows hold what it chose "
                                  "then. This undoes no answer you gave.")
    return added


def _taken_in_order(earlier: list[LogRow], rows: list[LogRow], key_of: Callable[[LogRow], str]
                    ) -> list[LogRow | None]:
    """For each of `rows`, the first of the `earlier` rows with the same `key_of` that none
    before it took, or None."""
    waiting: dict[str, list[LogRow]] = {}
    for row in earlier:
        waiting.setdefault(key_of(row), []).append(row)
    taken = []
    for row in rows:
        same = waiting.get(key_of(row))
        taken.append(same.pop(0) if same else None)
    return taken


def with_answers(rows: list[LogRow], proposals: list[Proposal],
                 decisions: dict[str, dict[str, object]], targets: list[str]) -> list[LogRow]:
    """`rows` with each of the Run file's `decisions` on one of `proposals` the log holds, where
    it isn't there yet or was changed since. An answer the Run file no longer holds is
    withdrawn, and one to a Proposal that has since changed is until it is given again."""
    added = list(rows)
    standing = standing_rows(rows)
    made = {row.parameters["proposal"] for row in standing if row.action == "proposal_made"}
    answers = {row.parameters["proposal"]: row for row in standing
               if row.action in ANSWERS.values()}
    for proposal in proposals:
        decision = decision_in(decisions, proposal.id)
        if proposal.id not in made:
            continue
        answered = answers.get(proposal.id)
        if decision is None:
            if answered is not None:
                _withdraw(added, answered, "The Run file no longer holds this answer.")
            continue
        if decision.stale:
            if answered is not None:
                _withdraw(added, answered,
                          "The Proposal changed after this answer, so it is asked again.")
            continue
        parameters = {"proposal": proposal.id}
        if decision.answer == "change":
            parameters["new_value"] = decision.new_value
        dropped = proposal.change.get("drop")
        # A pruning Proposal's id names its whole group, those it keeps among them.
        if decision.answer == "accept" and isinstance(dropped, list):
            parameters["columns_dropped"] = dropped
        no_reason = ("Accepted in bulk, with no reason given." if decision.made_in_bulk
                     else "No reason was given.")
        reason = decision.reason.strip() or no_reason
        row = record_action([], ANSWERS[decision.answer], by=PERSON, reason=reason,
                            answer=decision.answer, parameters=parameters, step=proposal.step,
                            **_target_and_column_of(proposal, targets))
        if answered is None or _content_of(answered) != _content_of(row):
            number = None if answered is None else answered.number
            added.append(replace(row, number=len(added) + 1, replaces=number))
    return added


def _proposal_rows(proposals: list[Proposal], targets: list[str]) -> list[LogRow]:
    """A row for each of `proposals`. It names the Proposal and not its change, which can hold
    a value of the data, such as where a bin starts."""
    rows = []
    for proposal in proposals:
        evidence = proposal.artifact_ids[0] if proposal.artifact_ids else ""
        record_action(rows, "proposal_made", evidence=evidence,
                      parameters={"proposal": proposal.id, "columns": proposal.columns},
                      reason="The Run file, under this Proposal's id, gives what would change "
                             "and the evidence for it.",
                      **_target_and_column_of(proposal, targets))
    return rows


def _target_and_column_of(proposal: Proposal, targets: list[str]) -> dict[str, str]:
    """The Target of `targets` that a Proposal's id names after its kind, and its column where
    it is about one."""
    rest = proposal.id.partition(":")[2]
    named = [target for target in targets if rest == target or rest.startswith(f"{target}:")]
    target = max(named, key=len, default="")
    column = proposal.columns[0] if len(proposal.columns) == 1 else ""
    # A Proposal to add a model is about its Target, not about one more column.
    return {"target": target, "column": "" if column == target else column}


def _withdraw(rows: list[LogRow], old: LogRow, reason: str) -> None:
    """Add to `rows` that the row `old` no longer holds."""
    record_action(rows, "choice_withdrawn", reason=reason, step=old.step, target=old.target,
                  model=old.model, column=old.column, dataset=old.dataset, replaces=old.number)


def standing_rows(rows: list[LogRow]) -> list[LogRow]:
    """The `rows` that still hold: none a later row replaces, and none that only withdraws
    one."""
    replaced = {row.replaces for row in rows}
    return [row for row in rows if row.number not in replaced and row.action != WITHDRAWN]


def _content_of(row: LogRow) -> str:
    """All a row says, without its place in the log, as text."""
    return json.dumps([getattr(row, name) for name in COLUMNS
                       if name not in ("number", "replaces")])


def _choice_of(row: LogRow) -> str:
    """Which choice a row is about, whatever was chosen."""
    # The model picked is what was chosen, not what the choice is about.
    model = "" if row.action == "model_picked" else row.model
    return json.dumps([row.by, row.target, model, row.column, row.dataset, row.evidence,
                       *(row.parameters.get(name) for name in _WHICH_CHOICE)])


# --- The files --------------------------------------------------------------------------------


def write_log(packet: Path, rows: list[LogRow]) -> None:
    """Add to the log in `packet` each of `rows` it doesn't hold yet, and write the dictionary
    of actions beside it."""
    written = read_log(packet)
    count = 0 if written is None else len(written)
    if len(rows) == count:
        return
    packet.mkdir(parents=True, exist_ok=True)
    with (packet / LOG_FILE).open("a", encoding="utf-8", newline="") as opened:
        writer = csv.writer(opened, lineterminator="\n")
        if count == 0:
            writer.writerow(COLUMNS)
        for row in rows[count:]:
            cells = {name: getattr(row, name) for name in COLUMNS}
            cells["parameters"] = json.dumps(row.parameters, ensure_ascii=False)
            writer.writerow(cells.values())
    with (packet / ACTIONS_FILE).open("w", encoding="utf-8", newline="") as opened:
        writer = csv.writer(opened, lineterminator="\n")
        writer.writerow(["action", "meaning", "taken_by", "columns_always_filled",
                         "parameters_always_filled", "parameters_sometimes_filled"])
        for name, action in ACTIONS.items():
            writer.writerow([name, action.meaning, " or ".join(action.by),
                             ", ".join(action.columns), _explained(action.parameters),
                             _explained(action.may_fill)])


def _explained(parameters: dict[str, str]) -> str:
    """Each of `parameters` with what it holds, as one text."""
    return "; ".join(f"{name}: {held}" for name, held in parameters.items())


def read_log(packet: Path) -> list[LogRow] | None:
    """The rows of the log in `packet`, or None where it holds none. Runs before EDA Helper
    0.6 wrote none."""
    log_file = packet / LOG_FILE
    if not log_file.is_file():
        return None
    # A recipe's cell can be longer than the csv module's own limit.
    csv.field_size_limit(max(csv.field_size_limit(), log_file.stat().st_size))
    with log_file.open(encoding="utf-8", newline="") as opened:
        return [LogRow(**cells | {
                    "number": int(cells["number"]),
                    "parameters": json.loads(cells["parameters"]),
                    "replaces": int(cells["replaces"]) if cells["replaces"] else None})
                for cells in csv.DictReader(opened)]


# --- Following --------------------------------------------------------------------------------


def follow_model(rows: list[LogRow], model: str) -> list[LogRow]:
    """The `rows` that made the model `model`, by its number or its identifier, in order: its
    own, that of its fit, those about
    a column it reads or one that column was made from, and those about its whole Target or the
    whole run. Of the search's steps and the sets, only those that name its fit are. What the
    search of every row made or chose isn't about a model of a category's own search, whose
    rows name it. A row a later one replaced is left out."""
    standing = standing_rows(rows)
    fitted = [row for row in standing if row.action == "model_fitted"
              and model in (row.model, *_numbered_names_in(row))]
    if not fitted:
        refuse(f'The run log holds no fit of a model "{model}". Give the number its Model card '
               'has, or the card\'s "model_id".')
    names = (fitted[0].model, *_numbered_names_in(fitted[0]), "")
    target = fitted[0].target
    about = [row for row in standing if row.target in (target, "")]
    columns = _columns_behind(about, fitted[0].parameters["predictors"])
    for row in about:
        # The Target, and the columns that say which Unit a row is and when it was followed.
        if row.action == "target_read":
            columns.update([target, row.parameters["unit_key"]])
            if row.parameters["time_to_event"] is not None:
                columns.update(row.parameters["time_to_event"].values())
    if "branch" in fitted[0].parameters:
        about = [row for row in about if row.model or row.action not in OF_ONE_SEARCH]
    return [row for row in about if row.model in names
            and (not row.column or row.column in columns)
            and _may_be_about_fit(row, fitted[0].parameters.get("fit"))]


def _may_be_about_fit(row: LogRow, number: int | None) -> bool:
    """Whether `row` can be about the fit `number`: any row but a step of the search, a set or a
    set's statistics, that doesn't name it."""
    if row.action in (*SEARCH_STEPS, "statistics_kept"):
        return number is not None and row.parameters.get("fit") == number
    return row.action != "set_frozen" or number in row.parameters["fits"]


# How the name of a numbered fit's files starts.
_NUMBERED = "model-"


def numbered_name_of(number: int) -> str:
    """The name of the files of the fit `number`: its saved model's, its weights' and its
    scripts'."""
    return f"{_NUMBERED}{number}"


def number_in_name(name: str) -> str:
    """The number in a `name` that `numbered_name_of` made."""
    return name.removeprefix(_NUMBERED)


def number_and_name_of(number: int, full_name: str) -> str:
    """A fit's `number` with its `full_name` beside it, as a page names it."""
    return f"Model {number}: {full_name}"


def _numbered_names_in(row: LogRow) -> list[str]:
    """What the model of a `model_fitted` row can be called by its number; nothing in the log of
    a run from before fits had them."""
    if "fit" not in row.parameters:
        return []
    return [str(row.parameters["fit"]), numbered_name_of(row.parameters["fit"])]


def follow_column(rows: list[LogRow], column: str) -> list[LogRow]:
    """The `rows` about `column` and each column it was made from, in order. A row a later one
    replaced is left out."""
    standing = standing_rows(rows)
    if not any(row.column == column for row in standing):
        refuse(f'The run log has no row about a column "{column}".')
    columns = _columns_behind(standing, [column])
    return [row for row in standing if row.column in columns]


def _columns_behind(rows: list[LogRow], columns: list[str]) -> set[str]:
    """`columns` and every column `rows` say one of them was made from: a feature learned by
    Unit is made from its Unit's column too, a fill's indicator from the column filled, and one
    read from another dataset from those that match the rows of the two."""
    sources: dict[str, list[str]] = {}
    for row in rows:
        if row.column:
            made_from = sources.setdefault(row.column, [])
            made_from.extend(row.parameters.get("sources", []))
            if row.action == "feature_made" and row.parameters["settings"].get("unit"):
                made_from.append(row.parameters["settings"]["unit"])
            if row.parameters.get("indicator"):
                sources.setdefault(row.parameters["indicator"], []).append(row.column)
        if row.action == "link_used":
            matching = [*columns_matched_by(row.parameters),
                        *linked_columns_matched_by(row.parameters)]
            for name, source in sources_of_link(row.parameters).items():
                sources.setdefault(name, []).extend(
                    matching if source is None else [source, *matching])
    return set(names_behind(columns, sources))


def sources_of_link(link: dict[str, object]) -> dict[str, str | None]:
    """The linked dataset's column that each column read by `link`, the parameters of a
    `link_used` row, comes from, by the name it has on the Target's rows; None for a summary of
    the rows themselves. effects lists its columns, which keep their own names."""
    columns = link["columns"]
    if not isinstance(columns, dict):
        return {name: name for name in columns}
    sources = {name: source for source, name in columns.items()}
    return sources | {name: made["column"]
                      for name, made in link.get("summaries", {}).items()}


def columns_matched_by(link: dict[str, object]) -> list[str]:
    """The columns of the Target's dataset by which `link` matches its rows: the keys, and those
    that give each row's cutoff."""
    times = [link.get("outcome_time"), link.get("earlier_cutoff")]
    return [*link["keys"], *(name for name in times if name is not None)]


def linked_columns_matched_by(link: dict[str, object]) -> list[str]:
    """The columns of the linked dataset by which `link` matches its rows: the keys, and the one
    that says when each row was known, where one does."""
    known_at = link.get("known_at")
    return [*link["keys"], *([] if known_at is None else [known_at])]


def names_behind(names: list[str], sources: dict[str, list[str]]) -> list[str]:
    """`names`, then each column one of them was made from, in turn, once each. `sources` gives
    the columns each made one was made from."""
    found = dict.fromkeys(names)
    to_follow = list(found)
    while to_follow:
        behind = []
        for name in to_follow:
            behind += sources.get(name, [])
        to_follow = [name for name in dict.fromkeys(behind) if name not in found]
        found |= dict.fromkeys(to_follow)
    return list(found)
