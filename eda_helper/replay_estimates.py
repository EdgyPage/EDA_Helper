"""What the Replay scripts of effects and experiment are made from, read from the run log alone:
one script for each Target of effects (`effects-<Target>`), and one for an experiment
(`experiment`), whatever its Targets.

`estimates_in` reads the log's rows. For each script it gives what is read of each Clean dataset
and the steps around that, the numbers the run published, and what the script leaves out.
`replay_recipe` puts them together as a recipe, with the steps that read the data, as it does a
model's. A value the log lacks is refused by name.

How a Node's rows are read is worked out by the rules of the effects step itself
(`steps_effects`), from the graphs, links and column types the log holds.
"""

from __future__ import annotations

import itertools
import json
import re
from dataclasses import dataclass, field
from typing import NoReturn

from .artifacts import id_name_of
from .cache import DATE_TYPES
from .designs import term_name
from .effects_models import EVERY_UNIT, OLS
from .graph import (DURATION, AttachedDataset, CausalGraph, Node, columns_of,
                    event_columns_among, event_columns_of)
from .records import LogRow
from .refusals import made_or_reason, refuse
from .replay_effects import (CONFIRMED, EARLIER, dependence_name_of, effect_name_of,
                             question_name_of)
from .replay_experiment import (EVERY_ROW, LEVEL_NUMBERS, balance_name_of, effect_name_in,
                                level_name_of, term_name_in)
from .run_log.actions import ACTIONS
from .run_log.log import standing_rows
from .steps_effects import (_date_read_of, _DatasetRead, _keys_of, _known_no_earlier_than,
                            _Links, _nodes_read_of, _unit_edges_of)
from .steps_experiment import ANOVA_PREFIX, EFFECTS_PREFIX
from .units import REACHED_THE_END, NodeEvents
from .wording import joined_as_list

EXPERIMENT = "experiment"
# The Workflows whose estimates have a Replay script.
WORKFLOWS_ESTIMATING = ("effects", EXPERIMENT)
_CONFIRMATION = ["confirmation"]
# Steps of a recipe, and the numbers the run published that they make again.
_StepsAndNumbers = tuple[list[dict[str, object]], list[dict[str, object]]]
# What a script needs of the log's row of each Clean dataset, and of each column read.
_READ_OF_A_DATASET = ("sources", "is_one_of_several", "has_left_out", "cleaning_scripts")
_READ_OF_A_COLUMN = ("sources", "read_as", "type", "changes", "is_in_dataset")
# The numbers each kind of row publishes, by their names in the log.
_CHANGE = ("change_from_earlier", "change_low", "change_high")
_EFFECT_NUMBERS = ("estimate", "low", "high", "p_value", "adjusted_p_value", "risk_ratio",
                   "risk_ratio_low", "risk_ratio_high", "minimal_estimate", "minimal_low",
                   "minimal_high", "sensitivity", "interval_sensitivity", *_CHANGE)
_DEPENDENCE_NUMBERS = ("difference", "low", "high", "p_value", "adjusted_p_value", "detectable",
                       *_CHANGE)
_QUESTION_NUMBERS = ("estimate_with_column", "low_with_column", "high_with_column")
# What a script of each kind says of itself in its opening.
_EFFECTS_GIVEN = (
    "It takes as given what the run was told and chose: the Split, how to read each column, "
    "how datasets are linked, what the graphs say to hold fixed, what each exposure moves "
    "between and the kind of model. It works out again the row for each Unit, each fit, and "
    "each estimate, interval and p-value. An estimate is an effect only if the graph is right, "
    "and the script can't check that.")
_EFFECTS_PARTS = (
    "\"earlier\" is the Training and Validation parts of the Split, and \"confirmation\" is "
    "the Confirmation part, on which each estimate is made again. In a step, `compared` gives, "
    "for every Unit or for a Segment, the two values the exposure moves between. For a "
    "category it gives two of its levels: each level is compared with one of them, the best or "
    "the one with the most Units. The model is least squares for a number Target, and a Logit "
    "for yes or no, whose estimates are in percentage points. `sensitivity` and "
    "`interval_sensitivity` are the robustness value for a number, a share from 0 to 1, and "
    "the E-value for yes or no, a ratio from 1 up. Where `shares_values_at` names a Node, "
    "Units take the values of one day or row there, so the standard errors are clustered by "
    "it, except those of a category exposure, which aren't clustered.")
_REACHED_THE_END_PART = (
    f"\"{REACHED_THE_END}\" isn't a column of the data. It is whether a Unit got to the last "
    "Node, a Target the run adds itself.")
_EFFECTS_NOT_COVERED = (
    "how a graph was checked against the data, on each pair of Nodes it leaves unjoined",
    "the graph search, and the links it found",
    "the Bayesian network, its what-if answers and the Markov blankets",
    "of a category's levels, the ones other than the two each estimate names")
_EXPERIMENT_GIVEN = (
    "It takes as given what the run was told: how to read each column, the Factors, what was "
    "assigned at random, the planned shares and the hypotheses. It works out again the "
    "checks of the groups, each fit, and each effect, interval and p-value.")
_EXPERIMENT_PARTS = ("\"every row\" is each row with the values a number needs, whatever part "
                     "of the Split it is in.")
_ANOVA_NOT_COVERED = (
    "the ANOVA table's sums of squares and F: they are printed beside the published ones, and "
    "aren't part of the verdict")
_SPREAD_NOT_COVERED = (
    "the interval of a spread, for a yes/no Target: a share's spread follows from the share, "
    "so the run gives none")
_UNPLANNED_NOTE = (
    "In the run, the groups' sizes didn't look like the planned assignment. So a difference "
    "between the groups below may not be a Factor's doing.")
_CELLS_NOT_COVERED = "how many rows ran each combination of the Factors' levels"


@dataclass(frozen=True, kw_only=True)
class DatasetNeeded:
    """What a script reads of one Clean dataset: its `name`, the parameters of its
    `dataset_used` row (`used`) and of each column's row (`columns`), the columns `wanted`, and
    the `steps` that use them; whether it can add a file of newer rows (`takes_newer_rows`); and
    whether it reads the Unit the Split kept each row with (`has_split_units`)."""

    name: str
    used: dict[str, object]
    columns: dict[str, dict[str, object]]
    wanted: list[str]
    steps: list[dict[str, object]] = field(default_factory=list)
    takes_newer_rows: bool = False
    has_split_units: bool = False


@dataclass(frozen=True, kw_only=True)
class Estimates:
    """What one script's recipe is made from: its `name`, the steps `before` the data is read,
    each of its `datasets`, the steps `after`, each number `published`, the software `versions`
    and what the script says `about` itself."""

    name: str
    before: list[dict[str, object]]
    datasets: list[DatasetNeeded]
    after: list[dict[str, object]]
    published: list[dict[str, object]]
    versions: dict[str, str]
    about: dict[str, object]


def estimates_in(rows: list[LogRow]) -> dict[str, Estimates | str]:
    """What each script of the run log's `rows` is made from, by the script's name, or why it
    can't be made, as the end of a sentence. None for a run of another Workflow."""
    standing = standing_rows(rows)
    if any(row.action == "design_read" for row in standing):
        return {EXPERIMENT: made_or_reason(_experiment_of, standing)}
    found = {}
    for target in dict.fromkeys(row.target for row in standing
                                if row.action == "effect_estimated"):
        found[script_name_of(target)] = made_or_reason(_effects_of_target, standing, target)
    return found


def script_name_of(target: str) -> str:
    """The name of the script of effects' estimates on `target`."""
    return f"effects-{id_name_of(target)}"


# --- Reading the log --------------------------------------------------------------------------


# What each action whose row a script can't do without says, in words.
_ROWS_NEEDED = {
    "constants_used": "which numbers and software versions the fits used",
    "dataset_used": "how the run read its Clean dataset",
    "design_fitted": "how the design was fitted",
    "design_read": "what the design of the experiment is",
    "graph_read": "which Causal graph the run read",
    "model_fitted": "how the model was fitted",
    "target_read": "how the run read the Target",
    "units_built": "how the row of each Unit was built"}


def _step(function: str, note: str = "", **parameters: object) -> dict[str, object]:
    """One step of a recipe, its comment opened by `note` where one is given."""
    step: dict[str, object] = {"function": function, "parameters": parameters}
    if note:
        step["note"] = note
    return step


def _required_of(row: LogRow, *names: str) -> list[object]:
    """Each of the parameters `names` of `row`, refused where the row lacks one."""
    for name in names:
        if name not in row.parameters:
            _refuse_short_log(_words_for(name, row.action), f"{name}, in {row.action}")
    return [row.parameters[name] for name in names]


def _words_for(name: str, action: str) -> str:
    """What the value `name` of a row of `action` holds, in the first words of the log's own
    dictionary."""
    held = ACTIONS[action].parameters | ACTIONS[action].may_fill
    return re.split(r"[;:]|\. ", held.get(name, "a value the script needs"))[0]


def _refuse_short_log(what: str, name: str) -> NoReturn:
    """Refuse a script whose run log doesn't say `what`, which the log calls `name`. It names no
    model, so that the models of one reason are named together."""
    refuse(f"The run log doesn't say {what} ({name}).")


def _rows_of(rows: list[LogRow], action: str) -> list[LogRow]:
    """The rows of `action`."""
    return [row for row in rows if row.action == action]


def _first_row(rows: list[LogRow], action: str) -> LogRow:
    """The first row of `action`, refused where there is none."""
    found = _rows_of(rows, action)
    if not found:
        _refuse_short_log(_ROWS_NEEDED[action], action)
    return found[0]


def _versions_in(rows: list[LogRow]) -> dict[str, str]:
    """The software the run used."""
    (versions,) = _required_of(_first_row(rows, "constants_used"), "versions")
    return versions


def _columns_in(rows: list[LogRow]) -> dict[str, dict[str, dict[str, object]]]:
    """How each column was read, by its Clean dataset and its name. The rows of each Target say
    the same of a column they share."""
    columns: dict[str, dict[str, dict[str, object]]] = {}
    for row in _rows_of(rows, "column_read"):
        _required_of(row, *_READ_OF_A_COLUMN)
        columns.setdefault(row.dataset, {})[row.column] = row.parameters
    return columns


def _datasets_used_in(rows: list[LogRow]) -> dict[str, dict[str, object]]:
    """What the run says of each Clean dataset it read, by the dataset's name."""
    used = {}
    for row in _rows_of(rows, "dataset_used"):
        _required_of(row, *_READ_OF_A_DATASET)
        used[row.dataset] = row.parameters
    return used


def _published(values: dict[str, object], names: tuple[str, ...], part: str, about: str
               ) -> list[dict[str, object]]:
    """Each of `names` that `values` holds a number for, as a recipe's published score."""
    return [{"part": part, "class": about, "measure": name, "value": values[name]}
            for name in names if values.get(name) is not None]


# --- effects ----------------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _Drawn:
    """What the log says of the graphs and of how their Nodes are read: the `graphs`, each
    measured Node (`nodes`), the Target's last, the `dates` among the columns, the `links`, and
    each Node's rows as they are read (`events`), with none in them."""

    graphs: list[CausalGraph]
    nodes: dict[str, Node]
    dates: set[str]
    links: _Links
    events: dict[str, NodeEvents]

    @property
    def target_node(self) -> str:
        return self.graphs[0].nodes[-1].name

    def shares_values_at(self, exposure: str, held_fixed: list[str]) -> str | None:
        """The Node whose values Units share in a model of `exposure` with `held_fixed`: the
        exposure's own, else the first Node held fixed, where one has no Unit key."""
        for columns in ([exposure], held_fixed):
            for name, node in self.nodes.items():
                if self.events[name].unit_key is None and set(columns) & set(columns_of(node)):
                    return name
        return None


def _drawn_in(rows: list[LogRow], columns: dict[str, dict[str, dict[str, object]]]) -> _Drawn:
    """The graphs the log's `rows` hold, and how each Node's rows are read."""
    _first_row(rows, "graph_read")
    graphs = [_graph_in(row) for row in _rows_of(rows, "graph_read")]
    dates = set()
    for held in columns.values():
        dates.update(name for name, read in held.items() if read["read_as"] in DATE_TYPES)
    links = _links_in(rows, graphs)
    target_node = graphs[0].nodes[-1].name
    nodes = _nodes_read_of(graphs, links)
    target_key = nodes[target_node].datasets[0].unit_key
    events = {name: _events_as_read(node, dates, links, target_key,
                                    is_target_node=name == target_node)
              for name, node in nodes.items()}
    return _Drawn(graphs=graphs, nodes=nodes, dates=dates, links=links, events=events)


def _graph_in(row: LogRow) -> CausalGraph:
    """The Causal graph that `row` holds."""
    version, nodes, edges = _required_of(row, "graph", "nodes", "edges")
    drawn = []
    for node in nodes:
        datasets = [AttachedDataset(**each) for each in node["datasets"]]
        drawn.append(Node(**node | {"datasets": datasets}))
    return CausalGraph(version=version, nodes=drawn, edges=[tuple(edge) for edge in edges])


def _links_in(rows: list[LogRow], graphs: list[CausalGraph]) -> _Links:
    """How the log's `rows` say each Node's dataset is read before a Unit's outcome. A dataset
    of the `graphs` with no row of a link is the Target's own, or was left out."""
    outcome, cutoff = _required_of(_first_row(rows, "units_built"), "outcome_time",
                                   "cutoff_column")
    own = {each.dataset for each in graphs[0].nodes[-1].datasets}
    datasets = {}
    for graph in graphs:
        for node in graph.nodes:
            for each in node.datasets:
                datasets[each.dataset] = _DatasetRead(is_left_out=each.dataset not in own)
    for row in _rows_of(rows, "link_used"):
        keys, known_at, is_named = _required_of(row, "keys", "known_at", "is_known_at_named")
        datasets[row.dataset] = _DatasetRead(
            keys=keys if keys else None, known_at=known_at, is_known_at_named=is_named,
            is_fixed=known_at is None)
    return _Links(outcome=outcome, cutoff_column=cutoff, datasets=datasets)


def _events_as_read(node: Node, dates: set[str], links: _Links, target_key: str | None, *,
                    is_target_node: bool) -> NodeEvents:
    """How `node`'s rows are read, by the rules of `steps_effects`, with no row in them."""
    first = node.datasets[0]
    attached_dates = [column for column in first.columns if column in dates]
    if is_target_node:
        time_column = links.outcome
        if time_column is None and attached_dates:
            time_column = attached_dates[0]
        return NodeEvents(node=node.name, events=None, unit_key=first.unit_key,
                          time_column=time_column)
    unit_key, link_keys = _keys_of(first, links, target_key)
    read = links.datasets[first.dataset]
    time_column = attached_dates[0] if attached_dates else read.known_at
    measures = [column for column in first.columns
                if column not in dates and column not in (first.unit_key, unit_key)]
    return NodeEvents(node=node.name, events=None, unit_key=unit_key, time_column=time_column,
                      columns=measures, link_keys=link_keys, is_fixed=read.is_fixed)


def _effects_of_target(rows: list[LogRow], target: str) -> Estimates:
    """What the script of effects' estimates on `target` is made from."""
    columns = _columns_in(rows)
    drawn = _drawn_in(rows, columns)
    own = [row for row in rows if row.target == target]
    follow_up_days, lag_days, units = _required_of(
        _first_row(rows, "units_built"), "follow_up_days", "keyless_lag_days", "units")
    estimated = _rows_of(own, "effect_estimated")
    (confidence,) = _required_of(estimated[0], "confidence")
    held_column = None if target == REACHED_THE_END else target
    after = [_step("build_units", target=held_column, outcome_time=drawn.links.outcome,
                   cutoff=drawn.links.cutoff_column, follow_up_days=follow_up_days,
                   days_earlier=lag_days, units_in_the_run=units,
                   segment_columns=_segment_columns_in(estimated, drawn))]
    reasons = _adjustment_reasons_in(rows)
    published = []
    for part in (EARLIER, CONFIRMED):
        effects = [row for row in estimated if _part_of(row) == part]
        pairs = [row for row in _rows_of(own, "dependence_tested") if _part_of(row) == part]
        after += _effect_steps_of(effects, drawn, reasons, part)
        after += _dependence_steps_of(pairs, drawn, part)
        published += _effect_numbers_of(effects, part) + _dependence_numbers_of(pairs, part)
        if part == EARLIER:
            asked = [row for row in _rows_of(own, "graph_question_asked")
                     if _required_of(row, "estimate_with_column") != [None]]
            after += _question_steps_of(asked, effects, drawn)
            published += _question_numbers_of(asked)
    after.append(_step("numbers_of_effects", confidence=confidence))
    arrows = [list(edge) for edge in _unit_edges_of(drawn.graphs, drawn.events)]
    named, parts = target, _EFFECTS_PARTS
    if held_column is None:
        named, parts = f'"{target}"', f"{_REACHED_THE_END_PART} {_EFFECTS_PARTS}"
    return Estimates(
        name=script_name_of(target),
        before=[_step("list_nodes", nodes=list(drawn.nodes), arrows=arrows)],
        datasets=_effects_datasets_of(rows, columns, drawn, held_column), after=after,
        published=published, versions=_versions_in(rows),
        about={"makes": f"Make each estimate of an effect on {named} listed below again, "
                        "and compare it with the run's:",
               "given": _EFFECTS_GIVEN, "parts": parts,
               "covered": _effects_covered_in(own),
               "not_covered": [*_EFFECTS_NOT_COVERED, *_spreads_left_out(estimated)]})


def _spreads_left_out(estimated: list[LogRow]) -> list[str]:
    """What the script of the effects `estimated` says of each level's spread, which it doesn't
    make again: a line for each column of periods one was read across."""
    across = dict.fromkeys(row.parameters.get("spread_by") for row in estimated)
    return [f"each level's spread across the periods of {column}" for column in across
            if column is not None]


def _effects_covered_in(own: list[LogRow]) -> list[str]:
    """What the script of the Target whose rows are `own` makes again, a line each."""
    estimated, tested = _rows_of(own, "effect_estimated"), _rows_of(own, "dependence_tested")
    units = "every Unit"
    if any(_required_of(row, "segment") != [EVERY_UNIT] for row in estimated):
        units = "every Unit and for each Segment"
    covered = [f"each exposure's estimate under each graph, for {units}, with its interval and "
               "p-value, and the one that holds the fewest columns fixed, where there is one"]
    if tested:
        covered.append("each test of whether an effect depends on another column")
    if any(_required_of(row, "estimate_with_column") != [None]
           for row in _rows_of(own, "graph_question_asked")):
        covered.append("the second estimate beside a question about a graph")
    if any(_part_of(row) == CONFIRMED for row in [*estimated, *tested]):
        covered.append("the estimates and tests the run made again on the Confirmation part")
    return covered


def _effect_numbers_of(effects: list[LogRow], part: str) -> list[dict[str, object]]:
    """The numbers published of each of `effects`, estimated on `part`."""
    published = []
    for row in effects:
        graph, segment = _required_of(row, "graph", "segment")
        published += _published(row.parameters, _EFFECT_NUMBERS, part,
                                effect_name_of(row.column, graph, segment))
    return published


def _dependence_numbers_of(pairs: list[LogRow], part: str) -> list[dict[str, object]]:
    """The numbers published of each test of `pairs`, made on `part`."""
    published = []
    for row in pairs:
        graph, modifier, groups = _required_of(row, "graph", "modifier", "group_effects")
        name = dependence_name_of(row.column, modifier, graph)
        published += _published(row.parameters, _DEPENDENCE_NUMBERS, part, name)
        for group, effect in groups.items():
            published += _published({"group_effects": effect}, ("group_effects",), part,
                                    f"{name}: {group}")
    return published


def _question_numbers_of(asked: list[LogRow]) -> list[dict[str, object]]:
    """The numbers published of the second estimate of each question `asked`."""
    published = []
    for row in asked:
        graph, about = _required_of(row, "graph", "columns")
        published += _published(row.parameters, _QUESTION_NUMBERS, EARLIER,
                                question_name_of(row.column, graph, about))
    return published


def _part_of(row: LogRow) -> str:
    """The group of parts whose Units the estimate of `row` reads."""
    (parts,) = _required_of(row, "parts")
    return CONFIRMED if parts == _CONFIRMATION else EARLIER


def _segment_columns_in(estimated: list[LogRow], drawn: _Drawn) -> list[str]:
    """The columns whose levels are the named Segments of the rows `estimated`."""
    segments = tuple({_required_of(row, "segment")[0] for row in estimated} - {EVERY_UNIT})
    found = []
    for node in drawn.nodes.values():
        for column in columns_of(node):
            if any(segment.startswith(f"{column} = ") for segment in segments):
                found.append(column)
    return found


def _adjustment_reasons_in(rows: list[LogRow]) -> dict[tuple[str, str], str]:
    """What each graph says to hold fixed for each exposure, as the log says it: why, then a
    line for each column with its reason."""
    reasons = {}
    for row in _rows_of(rows, "adjustment_set_chosen"):
        graph, node, held = _required_of(row, "graph", "node", "reasons")
        lines = [f"Under {graph}, the effect of {row.column}, at the Node {node}. {row.reason}"]
        lines += [f"- {column}: {why}" for column, why in held.items()]
        reasons[graph, row.column] = _with_list(lines)
    return reasons


def _with_list(lines: list[str]) -> str:
    """A step's note: its first of `lines`, then the others as a list with a gap after it."""
    return "\n".join([*lines, "", ""] if len(lines) > 1 else lines)


def _effect_steps_of(effects: list[LogRow], drawn: _Drawn,
                     reasons: dict[tuple[str, str], str], part: str) -> list[dict[str, object]]:
    """The steps that make each of `effects` again on `part`: one for the Segments of an
    exposure that hold the same columns fixed, then the one that adjusts their p-values."""
    if not effects:
        return []
    steps: dict[str, dict[str, object]] = {}
    for row in effects:
        graph, segment, held, fewest, confidence = _required_of(
            row, "graph", "segment", "held_fixed", "minimal_held_fixed", "confidence")
        compared, levels, better = _required_of(row, "contrast", "levels_compared", "better")
        key = json.dumps([graph, row.column, held, fewest])
        if key not in steps:
            note = reasons.get((graph, row.column), "")
            if row.parameters.get("change_from_earlier") is not None:
                note = (f"Under {graph}, the effect of {row.column}, made again on the "
                        "Confirmation part between the same values.")
            # A Segment's own column takes one value there, so the columns held can be fewer,
            # and the Node whose values are shared is that of the whole set.
            whole = _columns_fixed_for_every_unit(effects, row)
            steps[key] = _step("estimate_effects", note, parts=part, graph=graph,
                               exposure=row.column, target=row.target, held_fixed=held,
                               fewest_held_fixed=fewest, compared={}, confidence=confidence,
                               **_only_given(better=better if levels is not None else None,
                                             shares_values_at=drawn.shares_values_at(
                                                 row.column, whole)))
        steps[key]["parameters"]["compared"][segment] = compared if levels is None else levels
    return [*steps.values(), _step("adjust_effects", parts=part)]


def _columns_fixed_for_every_unit(effects: list[LogRow], row: LogRow) -> list[str]:
    """The columns held fixed for every Unit where `row` is of one Segment, else its own."""
    graph, held = _required_of(row, "graph", "held_fixed")
    for each in effects:
        is_whole = _required_of(each, "graph", "segment") == [graph, EVERY_UNIT]
        if is_whole and each.column == row.column:
            return _required_of(each, "held_fixed")[0]
    return held


def _only_given(**parameters: object) -> dict[str, object]:
    """Those of `parameters` that say something."""
    return {name: value for name, value in parameters.items() if value is not None}


def _dependence_steps_of(pairs: list[LogRow], drawn: _Drawn, part: str
                         ) -> list[dict[str, object]]:
    """The steps that make each test of `pairs` again on `part`, then the one that adjusts their
    p-values."""
    if not pairs:
        return []
    steps = []
    for row in pairs:
        graph, modifier, held, ends, confidence = _required_of(
            row, "graph", "modifier", "held_fixed", "contrast", "confidence")
        found_before = {}
        if part == CONFIRMED:
            groups, cuts = _required_of(row, "groups", "cuts")
            found_before = {"groups": groups, "cuts": cuts}
        steps.append(_step("try_dependence", _held_in_a_test_text(held), parts=part,
                           graph=graph, exposure=row.column, modifier=modifier,
                           target=row.target, held_fixed=held,
                           moves_between=ends, confidence=confidence, **found_before,
                           **_only_given(shares_values_at=drawn.shares_values_at(row.column,
                                                                                 held))))
    return [*steps, _step("adjust_dependences", parts=part, confidence=confidence)]


def _held_in_a_test_text(held: list[str]) -> str:
    """What a test of whether an effect depends on another column holds fixed, in words."""
    if not held:
        return "This test's estimate holds nothing fixed."
    return (f"This test's estimate holds {joined_as_list(held)} fixed. That list is its own, "
            "from the graph, and can differ from what the exposure's other estimates hold.")


def _question_steps_of(asked: list[LogRow], effects: list[LogRow], drawn: _Drawn
                       ) -> list[dict[str, object]]:
    """The steps that make the second estimate of each question `asked` again, over the step of
    the exposure that its first estimate, among `effects`, took."""
    first = {}
    for row in effects:
        graph, segment = _required_of(row, "graph", "segment")
        if segment == EVERY_UNIT:
            first[graph, row.column] = row
    steps = []
    for row in asked:
        graph, columns, held = _required_of(row, "graph", "columns", "held_fixed_with_column")
        if (graph, row.column) not in first:
            _refuse_short_log(f"what the effect of {row.column} is under {graph}, to compare "
                              "with the one a question about that graph asks for",
                              "effect_estimated")
        ends, better, confidence = _required_of(first[graph, row.column], "contrast", "better",
                                                "confidence")
        steps.append(_step("estimate_with_columns", graph=graph, exposure=row.column,
                           target=row.target, columns=columns, held_fixed=held, compared=ends,
                           confidence=confidence, **_only_given(
                               better=better if ends is None else None,
                               shares_values_at=drawn.shares_values_at(row.column, held))))
    return steps


def _effects_datasets_of(rows: list[LogRow], columns: dict[str, dict[str, dict[str, object]]],
                         drawn: _Drawn, target: str | None) -> list[DatasetNeeded]:
    """What is read of each Clean dataset the Nodes are attached to, the Target's last, and the
    steps that add its rows to each Node it measures. `target` is None where no column is read
    for it."""
    used = _datasets_used_in(rows)
    wanted: dict[str, dict[str, None]] = {}
    steps: dict[str, list[dict[str, object]]] = {}
    for name, node in drawn.nodes.items():
        for dataset in node.datasets:
            if name == drawn.target_node:
                step, needed = _target_step_of(dataset, drawn, target,
                                               columns.get(dataset.dataset, {}))
            else:
                step, needed = _node_step_of(node, dataset, drawn)
            steps.setdefault(dataset.dataset, []).append(step)
            wanted.setdefault(dataset.dataset, {}).update(dict.fromkeys(needed))
    read_anywhere = set().union(*columns.values())
    datasets = []
    for name, own_steps in steps.items():
        if name not in used:
            _refuse_short_log(f"how {name} was read", "dataset_used")
        held = columns.get(name, {})
        for each in wanted[name]:
            if each is not None and each not in read_anywhere:
                _refuse_short_log(f"how the column {each} of {name} was read", "column_read")
        # A date read as known can be another dataset's of the same Node.
        datasets.append(DatasetNeeded(name=name, used=used[name], columns=held, steps=own_steps,
                                      wanted=[each for each in wanted[name] if each in held]))
    return datasets


def _target_step_of(dataset: AttachedDataset, drawn: _Drawn, target: str | None,
                    held: dict[str, dict[str, object]]
                    ) -> tuple[dict[str, object], list[str | None]]:
    """The step that adds the rows of `dataset`, whose columns are those `held`, to the Target's
    Node, and the columns it reads."""
    keys_named = set()
    for read in drawn.links.datasets.values():
        if read.keys is not None:
            keys_named.update(read.keys)
    # A Unit key a link names may go by another name here.
    keys = [key for key in held if key in keys_named]
    time, cutoff = drawn.events[drawn.target_node].time_column, drawn.links.cutoff_column
    step = _step("add_target_node", node=drawn.target_node, target=target,
                 unit_key=dataset.unit_key, keys=keys, time=time, cutoff=cutoff)
    return step, [target, time, cutoff, dataset.unit_key, *keys]


def _node_step_of(node: Node, dataset: AttachedDataset, drawn: _Drawn
                  ) -> tuple[dict[str, object], list[str | None]]:
    """The step that adds the rows of `dataset` to `node`, one before the Target's, and the
    columns it reads."""
    read_as = drawn.events[node.name]
    read = drawn.links.datasets[dataset.dataset]
    attached_dates = [column for column in dataset.columns if column in drawn.dates]
    from_events = event_columns_among(node.name, read_as.columns)
    start_and_end = []
    if event_columns_of(node.name)[DURATION] in from_events:
        start_and_end = attached_dates
    no_earlier_than = _known_no_earlier_than(read, _date_read_of(node, attached_dates))
    step = _step("add_node", node=node.name, dataset=dataset.dataset, measures=read_as.columns,
                 unit_key=read_as.unit_key, keys=read_as.link_keys, time=read_as.time_column,
                 start_and_end=start_and_end, known_at=read.known_at,
                 known_no_earlier_than=no_earlier_than, never_changes=read.is_fixed)
    needed = [*(name for name in read_as.columns if name not in from_events),
              read_as.unit_key, *read_as.link_keys, read_as.time_column, *start_and_end,
              read.known_at, no_earlier_than]
    return step, needed


# --- experiment -------------------------------------------------------------------------------


def _experiment_of(rows: list[LogRow]) -> Estimates:
    """What the script of an experiment is made from."""
    columns = _columns_in(rows)
    dataset = _first_row(rows, "dataset_used").dataset
    (factors,) = _required_of(_first_row(rows, "design_read"), "factors")
    (confidence,) = _required_of(_first_row(rows, "design_fitted"), "confidence")
    checks = _rows_of(rows, "randomization_checked")
    fits = _rows_of(rows, "design_fitted")
    compared = _rows_of(rows, "levels_compared")
    after = [_step("build_design", factors=factors)]
    published = []
    for steps, numbers in (
            _check_steps_and_numbers_of(checks), _fit_steps_and_numbers_of(fits, factors),
            _test_steps_and_numbers_of(_rows_of(rows, "term_tested"), confidence),
            _level_steps_and_numbers_of(compared, confidence)):
        after += steps
        published += numbers
    after.append(_step("numbers_by_part"))
    wanted = [*factors, *(row.column for row in checks), *(row.target for row in fits),
              *(_required_of(row, "randomized_by")[0] for row in fits),
              *(row.parameters.get("spread_by") for row in compared)]
    return Estimates(
        name=EXPERIMENT, before=[], datasets=[DatasetNeeded(
            name=dataset, used=_datasets_used_in(rows)[dataset],
            columns=columns.get(dataset, {}),
            wanted=[name for name in dict.fromkeys(wanted) if name])],
        after=after, published=published, versions=_versions_in(rows),
        about={"makes": "Make each number of an experiment listed below again, and compare it "
                        "with the run's:",
               "given": _EXPERIMENT_GIVEN, "parts": _EXPERIMENT_PARTS,
               "covered": _experiment_covered_in(checks),
               "not_covered": _left_out_of(fits, compared)})


def _experiment_covered_in(checks: list[LogRow]) -> list[str]:
    """What the script of an experiment with these `checks` makes again, a line each."""
    covered = ["the check of the groups' sizes"]
    if any(row.column for row in checks):
        covered.append("how alike the groups were before treatment")
    return [*covered, "each effect with its interval, and each term's p-value",
            "each level's mean, its difference from the level it is compared with, and its "
            "spread"]


def _check_steps_and_numbers_of(checks: list[LogRow]) -> _StepsAndNumbers:
    """The step that makes each of the `checks` of the randomization again, and what each
    published."""
    steps, published = [], []
    for row in checks:
        if _required_of(row, "check") == ["sample_ratio"]:
            planned, warnings = _required_of(row, "planned_shares", "warnings")
            steps.append(_step("check_group_sizes", _UNPLANNED_NOTE if warnings else "",
                               planned_shares=planned))
            published += _published(row.parameters, ("p_value",), EVERY_ROW, "group sizes")
            continue
        factor, differences = _required_of(row, "factor", "differences")
        steps.append(_step("check_balance", factor=factor, column=row.column))
        for compared, difference in differences.items():
            published += _published({"differences": difference}, ("differences",), EVERY_ROW,
                                    balance_name_of(row.column, factor, compared))
    return steps, published


def _fit_steps_and_numbers_of(fits: list[LogRow], factors: list[str]) -> _StepsAndNumbers:
    """The step that makes each Target's model of `fits` again, and each effect published."""
    steps, published = [], []
    for row in fits:
        terms, left_out, assigned, confidence, effects = _required_of(
            row, "terms", "terms_left_out", "randomized_by", "confidence", "effects")
        steps.append(_step(
            "fit_design", _terms_note_of(row.target, terms, left_out), target=row.target,
            three_way=_three_way_in(factors, [*terms, *left_out]), randomized_by=assigned,
            confidence=confidence, anova_table=_anova_file_of(row)))
        for name, numbers in effects.items():
            published += _published(numbers, ("effect", "lower", "upper"), EVERY_ROW,
                                    effect_name_in(row.target, name))
        published += _published(row.parameters, ("lenth_pse", "lenth_margin"), EVERY_ROW,
                                row.target)
    return steps, published


def _test_steps_and_numbers_of(tested: list[LogRow], confidence: float
                               ) -> _StepsAndNumbers:
    """The one step that tests every term again, since the declared ones are adjusted together,
    and each p-value published in the rows `tested`."""
    declared: dict[str, list[str]] = {}
    published = []
    for row in tested:
        term, is_declared = _required_of(row, "term", "declared")
        if is_declared:
            declared.setdefault(row.target, []).append(term)
        published += _published(row.parameters, ("p_value", "adjusted_p_value"), EVERY_ROW,
                                term_name_in(row.target, term))
    return [_step("add_tests_of_terms", declared=declared, confidence=confidence)], published


def _level_steps_and_numbers_of(compared: list[LogRow], confidence: float
                                ) -> _StepsAndNumbers:
    """The step that compares the Factors' levels on each Target again, and each number of a
    level published in the rows `compared`."""
    settings_of = {}
    published = []
    for row in compared:
        better, levels = _required_of(row, "better", "levels")
        settings_of[row.target] = {"better": better, "confidence": confidence} | _only_given(
            spread_by=row.parameters.get("spread_by"))
        for level, numbers in levels.items():
            published += _published(numbers, LEVEL_NUMBERS, EVERY_ROW,
                                    level_name_of(row.target, row.column, level))
    steps = [_step("compare_levels", target=target, **settings)
             for target, settings in settings_of.items()]
    return steps, published


def _left_out_of(fits: list[LogRow], compared: list[LogRow]) -> list[str]:
    """What the script of an experiment with these `fits` and levels `compared` doesn't make
    again."""
    across_periods = {row.target for row in compared if row.parameters.get("spread_by")}
    left_out = []
    for row in fits:
        model, pse = _required_of(row, "model", "lenth_pse")
        if model != OLS:
            if row.target not in across_periods:
                left_out.append(_SPREAD_NOT_COVERED)
        elif pse is None:
            left_out.append(_ANOVA_NOT_COVERED)
    return [*dict.fromkeys(left_out), _CELLS_NOT_COVERED]


def _anova_file_of(fitted: LogRow) -> str:
    """The Data packet's file of the ANOVA table beside the effects table that the row `fitted`
    names as its evidence."""
    name = fitted.evidence.replace(EFFECTS_PREFIX, ANOVA_PREFIX, 1)
    return f"{name.replace(':', '/', 1)}.csv"


def _terms_note_of(target: str, terms: list[str], left_out: dict[str, str]) -> str:
    """What the model of `target` fits, and why it leaves out each term it does, as lines."""
    lines = [f"{target}: the model fits {', '.join(terms)}."]
    lines += [f"- {term} is left out. {why}" for term, why in left_out.items()]
    return _with_list(lines)


def _three_way_in(factors: list[str], terms: list[str]) -> list[list[str]]:
    """The interactions of three of `factors` among the names `terms`."""
    return [list(three) for three in itertools.combinations(factors, 3)
            if term_name(three) in terms]
