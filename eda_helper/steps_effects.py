"""effects' steps, in the order its Workflow in `workflows.py` lists them: each a plain
function from `StepInputs` to `StepResult` that writes nothing; the runner writes what it
returns.

**What flows from step to step.** An effects run reads a list of Causal graphs, each by its
version, and the Clean dataset attached to each of their Nodes, and estimates how much each
Node's exposures change the Target at the last Node, under each graph side by side. There is
no Decision but the Run plan: the drawn graph is the Decision, naming each Node's data.

1. `run_plan_proposal`: the Run plan (`run_plan.run_plan_result`), counted from each Node's
   Clean dataset once the Run file lists them in `inputs.clean_datasets`.
2. `graphs_and_units` reads each graph by its version and keeps a copy of it in the Data
   packet (`record:graphs-read`), with the datasets, the Run file's `effects` options and the
   Targets. It builds one row per Unit (`units.unit_table_of`), each Node's columns named as
   the graph names them, and records each one's Lineage. Every later step builds the same
   table again from that record, since a run keeps no table between steps.
3. `graph_checks` tests the independences each graph implies on the Validation part
   (`graph_data.graph_check`), beside the Unit keys, coverage and time order the Unit table
   reports, and proposes a Calendar Node where a Node has no Unit key.
4. `graph_search` searches the Training part for a graph within the Run file's time limit and
   proposes it as the Causal graph's next version, for a later run. It also finds each Target's
   Markov blanket on Training, measures it on Validation and compares it with each drawn graph.
5. `adjustment_sets`: each exposure's adjustment set under each graph (`graph.adjustment_set`),
   or why its effect can't be estimated.
6. `node_effects`: one total-effect model per Node and exposure, per graph and per named
   Segment (`effects_models.node_effects_of`), on the Training and Validation parts. Where the
   graph says an exposure may change a Segment's column, the reason takes the estimate's place.
   It also tests whether each exposure's effect depends on each other column settled before it
   (`effects_models.effect_dependences_of`), in a table and a Test ledger family of their own.
   Where the data disagree with a drawn graph, a third table asks one question of each
   disagreement, the graph's estimate first and beside it the one that also holds the column
   in question fixed, where that column was settled before the exposure. Until the user
   answers, the graph's estimate is the one to use, with the other beside it, unless the times
   leave neither usable.
7. `robustness`: each estimate's E-value or robustness value, in one table.
8. `confirmation`: every estimate made again on the Confirmation part, over its earlier
   contrast, with a verdict on whether it is consistent with the earlier estimate: whether the
   interval of their difference, at the run's confidence level, holds 0, so the two differ by no
   more than chance gives (`effects_models.difference_from_earlier_of`). Under a graph the
   search found (one whose notes open as the search's Proposal writes them), the Training and
   Validation parts chose the graph, so its effects are estimated here only, with no verdict.
   Each dependence found is estimated again too, and its claim gives this part's figure first.

An estimate under a graph that draws no path from its Node to the Target is a check of that
graph, not an effect: its claim gives its number in its text only, its ledger note says so, and
the captions say how to read it.

**Pieces.** The runner calls a step that reads the Objective once per Target. The Unit table,
the graphs' copies and the adjustment sets are the same for every Target, so only the
Objective's first Target's piece returns them (the Run plan lists the Targets in order); that
piece also estimates "reached the end", the second Target every effects run offers.

**Columns.** A Node's date columns say when its events happened: the first orders each Node's
events (the Target's Node uses the Run file's `outcome_time_column`), and no date column is
held fixed in a model or tested in a check. A Node may also name what its events make
(`graph.event_columns_of`): how many a Unit had there, whether any happened, and the hours from
its first start to its last end, read from the two date columns the Node then attaches. Nothing
is made that no graph names. A keyless Node, one with no Unit key, gives each
Unit its value on the day the Unit was first at the earliest Node it points into.

**Links.** The Run file's `links` say which key columns link a Node's dataset, which of
its columns says when each row was known, and an earlier cutoff than the outcome, by the rules
explore reads them by (`links.reads_of_datasets`). A dataset it doesn't list is linked by its
Node's Unit key. One with no times is left out with a warning unless it is said to be
fixed, and its Node is then read as one that can't be measured.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, replace
from itertools import chain
from pathlib import Path

import numpy as np
import pandas as pd

from . import bayesian_network, graph_data, intervals, suite_models
from .artifacts import artifact_id_of, artifact_of, json_number_of
from .best_level import refuse_absent_spread_by
from .cache import DATE_TYPES, read_column_index, read_levels
from .clean_dataset import (CONFIRMATION, PART_COLUMN, PARTS, TRAINING, VALIDATION,
                            open_clean_dataset)
from .effects_models import (
    CONSISTENT,
    EVENT_CONTRASTS_TEXT,
    EVERY_UNIT,
    NOT_CONSISTENT,
    SENSITIVITY_FORMULAS_CHECKED,
    TIMES_AGAINST_ARROW,
    Contrast,
    EffectDependence,
    NodeEffect,
    change_from_earlier_of,
    decimals_for,
    dependences_again_of,
    dependences_found_in,
    dependences_table_of,
    difference_from_earlier_of,
    difference_text,
    differs_text,
    effect_dependences_of,
    effects_table_of,
    estimate_text,
    node_effects_of,
    units_by_order,
    verdict_of,
    verdict_sentence_of,
)
from .graph import (
    COUNT,
    DURATION,
    HAPPENED,
    AttachedDataset,
    CausalGraph,
    ImpliedIndependence,
    Node,
    adjustment_set,
    calendar_node_proposals,
    causal_graph_text,
    column_text,
    columns_of,
    comes_before,
    event_columns_among,
    event_columns_of,
    has_event_exposure,
    implied_independences,
    is_searched,
    reaches_target_without,
    read_causal_graph,
)
# The Dashboard reads SEARCHED_GRAPH_NOTES from here, so its import is a re-export.
from .graph import SEARCHED_GRAPH_NOTES as SEARCHED_GRAPH_NOTES
from .graphical_models import blanket_comparison_of, markov_blanket_of
from .links import (TARGET_DATASET, ColumnsWanted, Link, LinkableDataset, check_key_held,
                    cutoff_bounds_of, last_rows_of, link_named_for, reads_of_datasets)
from .paths import RUN_FILE, next_version_name
from .records import (
    ArtifactData,
    Claim,
    LedgerEntry,
    LogRow,
    Proposal,
    StepInputs,
    StepResult,
)
from .refusals import Refused, refuse
from .run_file import read_run_file, target_units_of
from .run_plan import column_types_of, run_plan_result
from .steps_effects_run_log import (
    log_adjustment_set, log_columns, log_data_warnings, log_dependences, log_effects,
    log_graph_checks, log_graph_question, log_graph_search, log_graphs, log_links, log_units,
)
from .steps_explore_run_log import log_clean_datasets
from .steps_prepare import LEFT_OUT_COLUMN
from .suite_tests import ledger_id_of, ledger_note_of
from .text import number_text, texts_at_one_precision
from .units import (
    EDGES_ARTIFACT_ID, REACHED_THE_END, SECONDS, SHARE_AGAINST_WARNED, LastRows,
    LastRowsBefore, NodeEvents, UnitTable, seconds_known_of, start_and_end_of, unit_table_of,
    without_end_text,
)
from .wording import (
    count_of,
    found_edge_sentence,
    graph_conditional_sentence,
    joined_as_list,
    not_contradicted_sentence,
    unsupported_edge_sentence,
)

# The Artifacts the steps make. The first keeps what the run read, for every later step.
GRAPHS_READ_ID = "record:graphs-read"
GRAPH_CHECKS_ID = "table:graph-checks"
GRAPH_SEARCH_ID = "record:graph-search"
SEARCH_LINKS_ID = "table:graph-search-links"
BLANKETS_ID = "record:markov-blankets"
_BLANKET_PREDICTORS_ID = "record:blanket-predictors"
ADJUSTMENT_SETS_ID = "table:adjustment-sets"
ROBUSTNESS_ID = "table:robustness"
NODE_EFFECTS_ID = "table:node-effects"
NETWORK_SCORE_ID = "table:bayesian-network"
NETWORK_CARD_ID = "model-card:bayesian-network"
WHAT_IF_ID = "table:what-if"
NETWORK_SEED = 41
CONFIRMATION_ID = "table:confirmation"
# The pairs of an exposure and another column its effect may depend on, as node_effects tests
# them, and the finds among them, as confirmation estimates them again.
DEPENDENCE_ID = "table:effect-dependence"
DEPENDENCE_CONFIRMATION_ID = "table:dependence-confirmation"
# What the data ask of each drawn graph where the two disagree: a table per Target, its
# columns, and the questions whose words don't name a column.
GRAPH_QUESTIONS_ID = "table:graph-questions"
GRAPH_QUESTION_COLUMNS = ["graph", "exposure", "node", "column", "question", "sentence",
                          "beside_estimate", "estimate", "low", "high",
                          "estimate_with_column", "low_with_column",
                          "high_with_column", "held_fixed_with_column",
                          "depends_on_answer", "note"]
ARROW_MISSING = "Is an arrow missing?"
# What a Causal graph's version name starts with, before its number (`graph.VERSION_PATTERN`).
GRAPH_VERSION_STEM = "causal-graph"
# A Causal graph's check, and the graph as effects' Report draws it, are named for its
# version, such as "check:causal-graph-1" and "graph:causal-graph-1": each prefix, then the
# version's number.
GRAPH_CHECK_ID = "check:causal-graph"
DRAWN_GRAPH_ID = "graph:causal-graph"
# The confirmation table's verdict on each estimate made again with an earlier one beside it:
# consistent where the interval of their difference, at the run's confidence level, holds 0;
# and what the verdict's sentence says chance gives.
# What the effects tables' captions say of an estimate under a graph with no path to the Target.
NO_PATH_CAPTION = ("Where a graph draws no path from a Node to the Target, the estimate under "
                   "it is not an effect but a check of that graph: if the graph is right, the "
                   "estimate should stay near 0 (reaches_target is False).")
# node_effects' every-Unit estimates, as the confirmation step reads them: each row a dict of
# its columns, by its graph, Node, exposure and Target.
EarlierEstimates = dict[tuple[str, str, str, str], dict[str, object]]
# Why a run refuses a Node naming its duration without exactly two date columns, `held` the
# ones it has. The Dashboard's Causal graph panel embeds it, to say so before a graph is saved.
DURATION_DATES = ('"{name}" names "{duration}", the hours from the first start to the last '
                  "end, so it needs exactly two date columns attached, the start and the end "
                  "(it has {held}). Attach those two dates and no other, or untick or remove "
                  "that name, then save the graph as its next version.")
# What the Dashboard's Causal graph panel says where it can't check that, as it hasn't read the
# dataset's columns.json.
DURATION_UNREAD = ("This page hasn't read the columns.json of {dataset}, so it can't check "
                   'that "{name}", which names a duration, has exactly two date columns. An '
                   "effects run refuses it otherwise. Open that file here to check.")
# The type of each column made from a Node's events, as a Clean dataset names types.
EVENT_TYPES = {COUNT: "integer", HAPPENED: "boolean", DURATION: "numeric"}
# A keyless Node's per-day table's day column, named so no Clean dataset column can share it.
DAY = "(day)"
# When each of a Node's events was known, while its datasets are joined.
KNOWN = "(known)"
# The earliest each may have been known, where a date has no hour.
KNOWN_FROM = "(known from)"
# The Statistics guide entries each effect links.
EFFECT_GUIDE_ENTRIES = ["total-effect-model", "if-the-drawn-graph-is-right", "adjustment-sets",
                        "percentile-contrast", "benjamini-hochberg"]
# The Statistics guide entry a category exposure's effect links in place of the contrast's:
# each level against the best level.
BEST_LEVEL_ENTRY = "comparison-with-the-best"
# The Statistics guide entry on whether an effect depends on another column.
DEPENDENCE_ENTRY = "guide-effect-dependence"
# How the Test ledger names that test: the exposure's total-effect model, with products added.
DEPENDENCE_METHOD = "total-effect model with a dependence on another column"
# The caption of each table of dependences made again.
DEPENDENCE_CONFIRMATION_CAPTION = (
    "Each pair whose effect was found to depend on another column, estimated "
    "again on the Confirmation part for the same two groups and the same step "
    "of the exposure, beside the difference on the Training and Validation "
    "parts (earlier_difference). The Confirmation part's figure is the one to "
    "read: a find picked from many pairs tends to look too large where it was "
    "picked. The verdict is the one the estimates themselves are given: "
    f"\"{CONSISTENT}\" where the interval of the change between the two differences "
    "(change_from_earlier, change_low to change_high) holds 0, and "
    f"\"{NOT_CONSISTENT}\" where it leaves out 0.")
CHECK_METHOD = "graph check (binned partial correlation)"
SEARCH_METHOD = "PC-stable search"


@dataclass(frozen=True, kw_only=True)
class _DatasetRead:
    """How the events of one Clean dataset attached to a Node before the Target's are read.

    - `keys`: the key columns the Run file links it by, None where it names none, so that it
      is linked by its Node's Unit key or, with none, read by day;
    - `known_at`: the column that says when each row was known, None where its values are fixed
      and it has no times, and for the Target's own dataset, whose rows are known at the date
      its Node attaches;
    - `is_known_at_named`: whether the Run file names that column. Where it doesn't, a later
      date the Node attaches counts too;
    - `is_fixed`: whether the Run file says that its values never change;
    - `is_left_out`: whether it isn't read, for having no times and not being fixed.
    """

    keys: list[str] | None = None
    known_at: str | None = None
    is_known_at_named: bool = False
    is_fixed: bool = False
    is_left_out: bool = False


@dataclass(frozen=True, kw_only=True)
class _Links:
    """How the Nodes' datasets are read before each Unit's outcome: the column of the `outcome`
    time (None for none), the earlier `cutoff_column` the Run file names, and each dataset, by
    its name, as `links.reads_of_datasets` says it is read."""

    outcome: str | None
    cutoff_column: str | None
    datasets: dict[str, _DatasetRead]


@dataclass(frozen=True, kw_only=True)
class _LinkWarnings:
    """What the links warn of: why each dataset `left_out` is, by its name, and each date read
    `later` than when its rows are read as known."""

    left_out: dict[str, str]
    later: list[str]


@dataclass(frozen=True, kw_only=True)
class _Read:
    """What `graphs_and_units` read, as its record keeps it for the later steps: the Causal
    graphs' versions, the Run file's `effects` options and how its links read each dataset."""

    versions: list[str]
    effects: dict[str, object]
    links: _Links


@dataclass(frozen=True, kw_only=True)
class _Units:
    """One row per Unit, as every step after the first reads it.

    - `table`: one row per Unit, each Node's columns named as the graph names them;
    - `parts`: each Unit's part of the Split, missing for a Unit left out;
    - `unit_table`: what `units.unit_table_of` returned, its warnings, Artifacts and Lineage
      among it;
    - `node_columns`: each measured Node's columns a check can read, in time order;
    - `node_times`: a column per Node with a Unit key and a time, before the Target's, holding
      when each Unit's values there were read; no columns where `_units_of` wasn't asked for
      them;
    - `day_columns`: each Node with no Unit key, and its column of the day each Unit took its
      values on, or of the row it read where the dataset has no times;
    - `keyless_days`: each keyless Node's columns, one row per day;
    - `nominal`: the columns that are categories with no order;
    - `spread_by`: the column of `table` whose periods each level's spread is read across, by
      the Target the Objective names one for (`spread_by`).
    """

    table: pd.DataFrame
    parts: pd.Categorical
    unit_table: UnitTable
    node_columns: dict[str, list[str]]
    node_times: pd.DataFrame
    day_columns: dict[str, str]
    keyless_days: dict[str, pd.DataFrame]
    nominal: list[str]
    spread_by: dict[str, str]


# --- The steps --------------------------------------------------------------------------------


def run_plan_proposal(inputs: StepInputs) -> StepResult:
    """The Run plan (a Decision); no later step runs before its Decision. It counts from each
    Node's Clean dataset the Run file lists in `inputs.clean_datasets`."""
    result = run_plan_result(inputs, "effects")
    predictors = {target["target"]: list(target["predictors"])
                  for target in inputs.run_file["objective"]["targets"]}
    artifact = ArtifactData(
        id=_BLANKET_PREDICTORS_ID, kind="test result",
        title="Predictors for the blanket search",
        caption="The Predictors the Objective offers for each Target's Markov blanket search.",
        n=len(predictors), data=predictors)
    return replace(result, artifacts=[*result.artifacts, artifact])


def graphs_and_units(inputs: StepInputs) -> StepResult:
    """Read the Causal graphs and their datasets, built into one row per Unit.

    Each graph is read by its version and a copy of it kept in the Data packet, with what
    later steps read the Unit table from. Refuses a run that names no graph, a graph whose
    dataset the Run file doesn't list, and a Target the last Node doesn't hold. Only the
    Objective's first Target's piece builds the table, which every Target shares."""
    target = _target_of(inputs)
    named = inputs.run_file["inputs"]
    versions = list(named["causal_graphs"])
    if not versions:
        refuse("This effects run names no Causal graph, so there is nothing to estimate "
               "under. Draw one in the Dashboard, save it, and name its version, such as "
               'causal-graph-1, in the Run file\'s inputs.causal_graphs; then call run.go() '
               "again.")
    graphs = _graphs_of(inputs.study_folder, versions)
    _check_datasets_named(graphs, list(named["clean_datasets"]))
    _check_target_held(graphs, target)
    if not _is_first_target(inputs, target):
        return StepResult(sizes={"u": 0})
    links, link_warnings = _links_of(inputs, graphs)
    _check_spread_by(inputs, graphs, links)
    read = _Read(versions=versions, effects=dict(inputs.run_file["effects"]), links=links)
    built = _units_of(inputs.study_folder, graphs, read)
    copies = {graph.version: json.loads(causal_graph_text(graph)) for graph in graphs}
    record = {"targets": _planned_targets(inputs.earlier), "causal_graphs": versions,
              "copies": copies, "clean_datasets": list(named["clean_datasets"]),
              "effects": read.effects, "links": asdict(links), "units": len(built.table),
              "dropped_out_share": round(built.unit_table.dropped_out_share, 4),
              "units_left_out": built.unit_table.units_left_out,
              "units_without_outcome_time": built.unit_table.units_without_outcome_time,
              "untimed_outcomes_warning": built.unit_table.untimed_outcomes_warning,
              "warnings": [*link_warnings.left_out.values(), *link_warnings.later,
                           *built.unit_table.warnings]}
    caption = (f"What this run read: a copy of each Causal graph as it was read "
               f"({', '.join(versions)}), the Clean datasets attached to its Nodes, the Run "
               f"file's effects options, how each dataset is linked and which column says when "
               f"its rows were known, and the Unit table built from them: "
               f"{count_of(len(built.table), 'Unit')}, with the share that has no "
               "outcome at the last Node, the Units left out, and each warning about the "
               "data's Unit keys and times.")
    artifact = ArtifactData(id=GRAPHS_READ_ID, kind="test result",
                            title="The Causal graphs and datasets this run read",
                            caption=caption, n=len(built.table), data=record)
    result = StepResult(artifacts=[artifact, *built.unit_table.artifacts],
                        lineage_entries=built.unit_table.lineage_entries,
                        sizes={"u": len(built.table)})
    _log_what_was_read(result.log_rows, inputs, graphs, links, record)
    log_data_warnings(result.log_rows, link_warnings.left_out,
                      [*link_warnings.later, *built.unit_table.warnings], record["targets"],
                      GRAPHS_READ_ID)
    return result


def _log_what_was_read(log: list[LogRow], inputs: StepInputs, graphs: list[CausalGraph],
                       links: _Links, record: dict[str, object]) -> None:
    """Add to the run `log` each Clean dataset, each of `graphs`, each of `links` and how the
    Unit table was built, as the step's `record` keeps them."""
    modelled = _modelled_graphs_of(inputs.study_folder, graphs, links)
    named = [entry["dataset"] for entry in inputs.run_file["links"]["datasets"]]
    log_clean_datasets(log, inputs)
    log_columns(log, inputs.study_folder, record, graphs,
                list(_spread_by_of(inputs.run_file["objective"]).values()))
    log_graphs(log, graphs, modelled, GRAPHS_READ_ID)
    log_links(log, record, modelled, named, GRAPHS_READ_ID)
    log_units(log, record, GRAPHS_READ_ID)


def graph_checks(inputs: StepInputs) -> StepResult:
    """Check each graph against the data on the Validation part: each pair of Nodes it leaves
    unjoined should be unrelated once the Nodes drawn into either are held fixed. The Unit
    keys, coverage and time order are the Unit table's Artifacts. A keyless Node is offered
    a Calendar Node. Each strength's interval is at the run's confidence level."""
    level = intervals.confidence_of(inputs.run_file)
    read = _read_of(inputs.earlier)
    graphs = _graphs_of(inputs.study_folder, read.versions)
    built = _units_of(inputs.study_folder, graphs, read)
    table = _cross_product_table_of(built, VALIDATION, level)
    rows = []
    artifacts = []
    ledger = []
    proposals = []
    log = []
    for graph in graphs:
        checked, untested, summary = _graph_check_of(graph, table)
        graph_rows = [_check_row(graph.version, claim) for claim in checked]
        log_graph_checks(log, graph.version, checked, untested, GRAPH_CHECKS_ID)
        rows += graph_rows
        artifacts.append(summary)
        ledger += [_check_ledger_entry(graph.version, row) for row in graph_rows
                   if not math.isnan(row["strength"])]
        proposals += [replace(proposal, artifact_ids=[GRAPHS_READ_ID])
                      for proposal in calendar_node_proposals(graph)]
    checks = pd.DataFrame(rows, columns=["graph", "first_node", "second_node", "given",
                                         "strength", "low", "high", "noise_floor",
                                         "threshold", "rows", "rows_are", "contradicted",
                                         "sentence"])
    caption = ("Each pair of Nodes a graph leaves unjoined, measured on the Validation part: "
               "how related the two stay once the Nodes drawn as pointing into either are "
               "held fixed, as a strength from 0 to 1 with its "
               f"{intervals.level_text(level)} interval, beside the noise "
               "floor (what chance alone reaches at this many rows) and the threshold it is "
               "judged against. A pair at or above its threshold contradicts the graph. A "
               "test with a Node that has no Unit key reads one row per day.")
    artifacts.insert(0, ArtifactData(id=GRAPH_CHECKS_ID, kind="table",
                                     title="Each graph checked against the data",
                                     caption=caption, n=len(built.table), data=checks))
    return StepResult(artifacts=artifacts, ledger_entries=ledger, proposals=proposals,
                      log_rows=log,
                      sizes={"u": len(built.table), "basis": _basis_of(table),
                             "independences": len(rows)})


def graph_search(inputs: StepInputs) -> StepResult:
    """Search the Training part for a graph, within the Run file's time limit, each link
    measured again on the Validation part, proposed as the Causal graph's next version for a
    later run. Each drawn edge the data don't support is said in the fixed sentence. Each
    strength's interval is at the run's confidence level. Reuse the two tables to
    find and measure each Target's Markov blanket once across the graph versions."""
    level = intervals.confidence_of(inputs.run_file)
    read = _read_of(inputs.earlier)
    graphs = _graphs_of(inputs.study_folder, read.versions)
    built = _units_of(inputs.study_folder, graphs, read)
    training = _cross_product_table_of(built, TRAINING, level)
    validation = _cross_product_table_of(built, VALIDATION, level)
    drawn = {graph.version: _drawn_edges_of(graph, training) for graph in graphs}
    limit_minutes = inputs.run_file["effects"]["search_time_limit_minutes"]
    limit = float(limit_minutes) * 60
    found = graph_data.graph_search(training, validation, drawn=drawn,
                                    time_limit_seconds=limit)
    found_pairs = {(link.cause, link.effect) for link in found.node_links}
    not_supported = {}
    for graph in graphs:
        checked = drawn[graph.version]
        if found.ran:
            checked = [edge for edge in checked if edge not in found_pairs]
        not_supported[graph.version] = _not_supported_sentences(graph, checked, validation,
                                                                found.ran)
    record = {"part": TRAINING, "ran": found.ran, "stopped_early": found.stopped_early,
              "largest_set_tested": found.largest_set_tested, "tests": found.tests,
              "seconds": round(found.seconds, 3), "time_limit_seconds": limit,
              "sentences": list(found.sentences),
              "found_edges": [_found_edge_text(link, level) for link in found.node_links],
              "not_supported": not_supported}
    artifacts = [ArtifactData(
        id=GRAPH_SEARCH_ID, kind="test result", title="The graph the search found",
        caption=("The graph search on the Training part: whether it ran, how deep it got "
                 "within its time limit, each link it found between Nodes, and each drawn "
                 "edge the data don't support."),
        n=len(built.table), data=record), _search_links_artifact(found, len(built.table))]
    blankets = _blankets_of(inputs, graphs, training, validation, len(built.table))
    if blankets is not None:
        artifacts.append(blankets)
    proposals = []
    if found.proposal is not None:
        proposals.append(_found_graph_proposal(found.proposal, inputs.study_folder))
    ledger = [LedgerEntry(method=SEARCH_METHOD, family="exploratory", shown=True,
                          n=len(built.table), artifact_id=GRAPH_SEARCH_ID,
                          note=f"{count_of(found.tests, 'test')} on the Training part, "
                               f"{count_of(len(found.node_links), 'link')} found between "
                               "Nodes.")]
    log = []
    log_graph_search(log, found, limit_minutes, GRAPH_SEARCH_ID)
    return StepResult(artifacts=artifacts, proposals=proposals, ledger_entries=ledger,
                      log_rows=log,
                      sizes={"u": len(built.table),
                             "basis": max(_basis_of(training), _basis_of(validation)),
                             "search_tests": found.tests})


def _blankets_of(inputs: StepInputs, graphs: list[CausalGraph],
                 training: graph_data.CrossProductTable,
                 validation: graph_data.CrossProductTable,
                 units: int) -> ArtifactData | None:
    """Save the Validation measurements once per Target and the lists for each drawn graph."""
    plan = inputs.earlier["run_plan_proposal"]
    offered = artifact_of(plan, _BLANKET_PREDICTORS_ID, missing_ok=True)
    if offered is None or not offered.data:
        return None
    drawn = [graph for graph in graphs if not is_searched(graph)]
    measured_columns: set[str] = set()
    for names in training.nodes.values():
        measured_columns.update(names)
    targets = {}
    for target, predictors in offered.data.items():
        if target not in measured_columns:
            targets[target] = {"why_not_searched": "The Target has no measured column "
                                                 "in the Training table."}
            continue
        candidates = [name for name in predictors if name in measured_columns]
        blanket = markov_blanket_of(training, validation, target=target, predictors=candidates)
        comparisons = {graph.version: asdict(blanket_comparison_of(
            graph, target=target, blanket=blanket)) for graph in drawn}
        measurements = [_blanket_measurement(name, measured)
                        for name, measured in blanket.validation.items()]
        missing = [name for name in predictors if name not in measured_columns]
        targets[target] = {"validation": measurements, "missing_predictors": missing,
                           "comparisons": comparisons}
    return ArtifactData(
        id=BLANKETS_ID, kind="test result",
        title="Markov blankets compared with the drawn graphs",
        caption=("The blanket found among each Target's measured Predictors on Training, "
                 "its strengths and confidence intervals on Validation, and the columns "
                 "it shares with each drawn graph's blanket."),
        n=units, data={"confidence": validation.level, "targets": targets})


def _blanket_measurement(name: str,
                         measured: graph_data.PartialCorrelation) -> dict[str, object]:
    """Keep the Validation strength, uncertainty, rows read and threshold verdict."""
    note = measured.why_not_testable
    if measured.falls_below_threshold:
        note = "The Validation strength is below its threshold."
    return {"column": name, "strength": json_number_of(measured.strength),
            "low": json_number_of(measured.low), "high": json_number_of(measured.high),
            "rows": measured.rows, "measured_on": graph_data.measured_on_text(measured),
            "note": note}


def adjustment_sets(inputs: StepInputs) -> StepResult:
    """Each Node's adjustment set: for each exposure under each graph, the columns its model
    holds fixed (the O-set, or the measured Nodes standing in for it, with a minimal set as a
    cross-check), or why its effect can't be estimated. The same for every Target, so only
    the first Target's piece returns it."""
    target = _target_of(inputs)
    if not _is_first_target(inputs, target):
        return StepResult(sizes={"nodes": 0})
    read = _read_of(inputs.earlier)
    graphs = _modelled_graphs_of(inputs.study_folder,
                                 _graphs_of(inputs.study_folder, read.versions), read.links)
    rows = []
    log = []
    for graph in graphs:
        for node in graph.nodes:
            rows += [_adjustment_row(graph, node, exposure, log) for exposure in node.exposures]
    table = pd.DataFrame(rows, columns=["graph", "node", "exposure", "held_fixed",
                                        "held_fixed_nodes", "minimal_held_fixed",
                                        "same_node_columns_left_out", "reaches_target",
                                        "why_not_estimated", "notes"])
    caption = ("For each exposure under each graph: the columns its model holds fixed (its "
               "adjustment set, the Nodes whose columns take out every other route linking "
               "the exposure and the Target), the smallest set the graph allows, beside it as "
               "a cross-check, the exposure's own Node's columns left out, and why an effect "
               "can't be estimated where it can't. Date columns order a Node's events and are "
               "never held fixed.")
    return StepResult(artifacts=[ArtifactData(
        id=ADJUSTMENT_SETS_ID, kind="table", title="What each estimate holds fixed",
        caption=caption, n=len(table), data=table)],
        log_rows=log,
        sizes={"nodes": max((len(graph.nodes) for graph in graphs), default=0)})


def node_effects(inputs: StepInputs) -> StepResult:
    """One total-effect model per Node and exposure, under each drawn graph, for every Unit
    and each named Segment (each level of a Grouping or Period column a Node holds), on the
    Training and Validation parts. A graph the search found is left to the confirmation
    step, on the Confirmation part only."""
    target = _target_of(inputs)
    read = _read_of(inputs.earlier)
    graphs = _graphs_of(inputs.study_folder, read.versions)
    built = _units_of(inputs.study_folder, graphs, read, with_times=True,
                      spread_by=_spread_by_of(inputs.run_file["objective"]))
    modelled = _modelled_graphs_of(inputs.study_folder, graphs, read.links)
    drawn = [graph for graph in modelled if not is_searched(graph)]
    rows = built.parts.isin([TRAINING, VALIDATION])
    named = _segment_columns_of(inputs.earlier)
    targets = _targets_estimated(inputs, target, built, rows)
    effects = _effects_of(built, drawn, targets, rows, named, inputs.run_file["objective"],
                          intervals.confidence_of(inputs.run_file))
    caption = _node_effects_caption(inputs, modelled, built, named, effects)
    artifacts = [ArtifactData(id=_node_effects_id_of(estimated), kind="table",
                              title=f"Each Node's estimate on {estimated}, by drawn graph",
                              caption=caption, n=int(rows.sum()),
                              data=_effects_table_of(_effects_on(effects, estimated)))
                 for estimated in targets]
    made = [effect for effect in effects if not effect.why_not_estimated]
    result = StepResult(
        artifacts=artifacts,
        claims=[_claim_of(effect, _node_effects_id_of(effect.target), "") for effect in made],
        ledger_entries=[_effect_ledger_entry(effect, _node_effects_id_of(effect.target), "")
                        for effect in made],
        sizes=_effects_sizes_of(made, built) | {"bayesian_network_fits": 0, "what_if_calls": 0})
    _log_estimates(result, targets, effects, inputs, [TRAINING, VALIDATION])
    if drawn:
        dependences = _add_dependences(result, inputs, drawn, targets, built, rows)
        _add_graph_questions(result, inputs, drawn, targets, built, rows, effects,
                             dependences)
    if drawn and _is_first_target(inputs, target):
        _add_network_results(result, inputs, drawn, built, rows)
    return result


def _node_effects_caption(inputs: StepInputs, graphs: list[CausalGraph], built: _Units,
                          named: list[str], effects: list[NodeEffect]) -> str:
    """The caption of `node_effects`' tables: how each of `effects` was made, for the Segments
    of the `named` columns, and which of `graphs` wait for confirmation or are contradicted."""
    searched = [graph.version for graph in graphs if is_searched(graph)]
    caption = ("If the drawn graph is right and complete, these are each exposure's effects "
               "on the Target under it: one model per exposure, holding fixed its adjustment "
               "set, for every Unit and then each named Segment, on the Training and "
               "Validation parts. Each estimate is the Target's change as the exposure moves "
               "from its 25th to its 75th percentile (or from no to yes), in the Target's "
               "units or in percentage points for a yes/no Target; for a category exposure, "
               "it is the difference between the best level (or, with no direction better, "
               "the level with the most rows) and the level furthest from it, each level "
               "compared with that level in the claim and its sentences, with no minimal-set "
               f"estimate, sensitivity or E-value. {NO_PATH_CAPTION}")
    if has_event_exposure([graph for graph in graphs if not is_searched(graph)]):
        caption += f" {EVENT_CONTRASTS_TEXT}"
    caption += _segments_caption(built.table, named)
    if any(effect.is_ruled_out_by_graph for effect in effects):
        caption += (" Where the drawn graph rules out estimating an exposure within a column's "
                    "levels, one row named for the column gives the reason in its note.")
    if searched:
        caption += (f" {', '.join(searched)} came from the graph search, so its estimates "
                    "are made on the Confirmation part only, in the confirmation step.")
    return caption + _contradicted_caption(inputs.earlier)


def _add_dependences(result: StepResult, inputs: StepInputs, graphs: list[CausalGraph],
                     targets: list[str], built: _Units, rows: np.ndarray
                     ) -> list[EffectDependence]:
    """Add to `result`, and return, whether each exposure's effect on each of `targets` depends
    on another column under each of `graphs`: a table and a Test ledger entry for every pair
    tried. The finds' claims wait for the confirmation step, whose figure leads them."""
    level = intervals.confidence_of(inputs.run_file)
    dependences = effect_dependences_of(
        _rows_table_of(built, targets, rows, []), graphs, targets=targets,
        day_columns=built.day_columns, node_times=built.node_times[rows], level=level,
        units_of=target_units_of(inputs.run_file["objective"]))
    caption = ("Whether each exposure's effect changes with another column that was settled "
               "before it, on the Training and Validation parts: one row for each pair, or, "
               "in its note, why the pair wasn't tested. Each pair has one model, which holds "
               "fixed the exposure's adjustment set and the other column. The p-value is one "
               "test of whether the effect changes at all, adjusted by Benjamini-Hochberg over "
               "every pair tried on this Target. The difference is between the two "
               "groups whose effects differ by the most of their difference's standard "
               "errors. The column detectable is the true difference between those two "
               "groups that the pair's test would find at least 80% of the time, and a smaller "
               "one could be missed more often.")
    for target in targets:
        on_target = [each for each in dependences if each.target == target]
        table_id = artifact_id_of(DEPENDENCE_ID, target)
        artifact = ArtifactData(
            id=table_id, kind="table",
            title=f"Whether an effect depends on another column, for {target}",
            caption=caption, n=int(rows.sum()),
            data=dependences_table_of(_with_graph_named(on_target)))
        result.artifacts.append(artifact)
        log_dependences(result.log_rows, artifact, on_target, parts=[TRAINING, VALIDATION],
                        level=level)
        result.ledger_entries.extend(_dependence_ledger_entry(each, table_id, "")
                                     for each in on_target if not each.why_not_tested)
    return dependences


def _with_graph_named(dependences: list[EffectDependence]) -> list[EffectDependence]:
    """`dependences`, each claim naming the Causal graph it is drawn under."""
    return [replace(each, claim=_claim_text(each)) if each.claim else each
            for each in dependences]


def _dependence_ledger_entry(dependence: EffectDependence, artifact_id: str,
                             part: str) -> LedgerEntry:
    """A tested pair's Test ledger entry, in its Target's family of pairs."""
    return LedgerEntry(method=f"{DEPENDENCE_METHOD}{part}", family="exploratory",
                       shown=True, target=dependence.target,
                       columns=[dependence.exposure, *dependence.adjustment], n=dependence.n,
                       estimate=dependence.difference, interval=dependence.interval,
                       p_value=json_number_of(dependence.p_value),
                       adjusted_p_value=json_number_of(dependence.adjusted_p_value),
                       artifact_id=artifact_id, note=_dependence_ledger_note(dependence))


def _dependence_ledger_note(dependence: EffectDependence) -> str:
    """Identify a pair within its Target's table by its graph, Node and two columns."""
    return ledger_note_of(dependence.graph, dependence.node, dependence.exposure,
                          dependence.modifier)


def _add_network_results(result: StepResult, inputs: StepInputs, graphs: list[CausalGraph],
                         built: _Units, rows: np.ndarray) -> None:
    """Fit each drawn graph once and return its scores, cards and requested scenarios."""
    targets = _planned_targets(inputs.earlier)
    questions = inputs.run_file["effects"].get("what_if", [])
    level = intervals.confidence_of(inputs.run_file)
    operations = peak_bytes = 0.0
    draws = []
    for graph in graphs:
        columns, types = _network_columns(inputs.study_folder, graph, built, rows)
        network = bayesian_network.fit_network(
            columns, graph, column_types=types, seed=NETWORK_SEED, level=level,
            keep_rows_for=targets[0],
        )
        operations += network.sizes["node_operations"]
        peak_bytes = max(peak_bytes, network.sizes["node_memory_bytes"])
        for target in targets:
            _add_network_target(result, graph, target, network, columns,
                                questions, level, draws)
        del network, columns
    result.sizes["bayesian_network_fits"] = len(graphs)
    # The stated-work rule multiplies operations by the graph count and takes one peak.
    result.sizes["node_operations"] = operations / len(graphs)
    result.sizes["node_memory_bytes"] = peak_bytes
    _add_what_if_sizes(result, draws)


def _network_columns(study_folder: Path, graph: CausalGraph, built: _Units,
                     used: np.ndarray) -> tuple[dict[str, pd.Series], dict[str, str]]:
    """Recover each measured type and supply only Training and Validation Units."""
    columns = {}
    types = {}
    for node in graph.nodes:
        for dataset in node.datasets:
            folder = study_folder / dataset.dataset
            held = set(dataset.columns).intersection(built.table.columns)
            for entry in read_column_index(folder)["columns"]:
                name, kind = entry["name"], entry["type"]
                if name in held and name not in columns:
                    types[name] = kind
                    columns[name] = _network_column(folder, name, kind, built.table[name][used])
            for name, holds in event_columns_among(node.name, held).items():
                types[name] = EVENT_TYPES[holds]
                columns[name] = _network_column(folder, name, EVENT_TYPES[holds],
                                                built.table[name][used])
    columns[PART_COLUMN] = pd.Series(built.parts[used])
    return columns, types


def _network_column(folder: Path, name: str, kind: str, values: pd.Series) -> pd.Series:
    """Keep a Unit column in the coding expected by the Model library."""
    values = values.reset_index(drop=True)
    if kind == "boolean":
        codes = values.fillna(-1).to_numpy(dtype=np.int8)
        return pd.Series(pd.Categorical.from_codes(codes, [False, True]), name=name)
    if kind in ("categorical", "ordinal"):
        levels = read_levels(folder, name)
        return pd.Series(pd.Categorical(values, categories=levels, ordered=kind == "ordinal"),
                         name=name)
    return values


def _add_network_target(result: StepResult, graph: CausalGraph, target: str,
                        network: bayesian_network.NetworkFit, columns: dict[str, pd.Series],
                        questions: list[dict[str, object]], level: float,
                        draws: list[dict[str, float]]) -> None:
    """Keep the evidence for one Target under one graph."""
    validation = _network_validation(network, target, columns, level)
    result.artifacts.append(_network_score_artifact(graph.version, target, validation))
    if target in network.fits:
        result.artifacts.append(_network_card_artifact(graph.version, target, network, level))
    if questions:
        result.artifacts.append(
            _what_if_artifact(graph, target, network, questions, level, draws))


def _network_validation(network: bayesian_network.NetworkFit, target: str,
                        columns: dict[str, pd.Series], level: float,
                        ) -> tuple[str, float | None, int, str]:
    """Measure one loss on Validation Units with observed direct parents."""
    fit = network.fits.get(target)
    if fit is None:
        return "", None, 0, "The network could not fit this Target on Training."
    rows = network.target_rows
    if rows is None or rows.target != target:
        kind = network.designs[target].target_type
        rows = bayesian_network.model_rows_for(columns, target, kind, fit.predictors,
                                              seed=NETWORK_SEED, level=level)
    positions = np.flatnonzero(rows.part == suite_models.VALIDATION)
    measure = "log loss"
    if rows.target_type in suite_models.NUMBER_TYPES:
        measure = "mean absolute error"
    if not len(positions):
        reason = "Validation has no complete Unit with the Target and its parents."
        return measure, None, 0, reason
    predicted = suite_models.predictions_of(fit, rows, positions)
    losses = suite_models.row_losses_of(rows.values[positions], predicted, rows.target_type)
    if not np.isfinite(losses).all():
        return measure, None, len(positions), "The Validation loss could not be calculated."
    return measure, float(losses.mean()), len(positions), ""


def _network_score_artifact(version: str, target: str,
                            validation: tuple[str, float | None, int, str]) -> ArtifactData:
    """One Validation score and its availability, in the Data packet."""
    measure, value, units, reason = validation
    return ArtifactData(
        id=artifact_id_of(NETWORK_SCORE_ID, version, target), kind="table",
        title=f"Bayesian network for {target} on Validation",
        caption="The Target was predicted from the observed columns of its parent Nodes.",
        n=units, data=pd.DataFrame([{"measure": measure, "score": value, "reason": reason}]),
    )


def _network_card_artifact(version: str, target: str, network: bayesian_network.NetworkFit,
                           level: float) -> ArtifactData:
    """The network Model card and fitting details, without its data rows."""
    fitted = []
    for column, fit in network.fits.items():
        sample = None
        if fit.sample is not None:
            sample = {name: getattr(fit.sample, name)
                      for name in ("size", "population", "seed", "method")}
        fitted.append({"column": column, "model": fit.row, "parents": fit.predictors,
                       "units": fit.rows_used, "sample": sample})
    return ArtifactData(
        id=artifact_id_of(NETWORK_CARD_ID, version, target), kind="test result",
        title=f"Bayesian network Model card for {target} under {version}",
        caption="Each fitted column's regression, parents, Training sample and fit warnings.",
        n=network.fits[target].rows_used,
        data={"target": target, "model": bayesian_network.MODEL, "causal_graph": version,
              "seed": NETWORK_SEED, "confidence": level, "fits": fitted,
              "warnings": network.warnings},
    )


def _what_if_artifact(graph: CausalGraph, target: str,
                      network: bayesian_network.NetworkFit, questions: list[dict[str, object]],
                      level: float, draws: list[dict[str, float]]) -> ArtifactData:
    """Keep each requested setting, with its interval or the reason no answer was drawn."""
    rows = []
    for question in questions:
        node, value = question["node"], question["value"]
        answer = bayesian_network.what_if_of(
            network, graph, target, node=node, value=value, seed=NETWORK_SEED, level=level,
        )
        sample = answer.sample
        if sample is not None:
            draws.append(answer.sizes)
        common = {"node": node, "value": value, "confidence": level,
                  "units": sample.size if sample is not None else 0,
                  "population": sample.population if sample is not None else 0,
                  "seed": sample.seed if sample is not None else None,
                  "warning": answer.warning}
        if answer.class_rates:
            for label, (mean, low, high) in answer.class_rates.items():
                rows.append(common | {"class": label, "mean": mean, "low": low, "high": high})
        else:
            low, high = answer.interval if answer.interval is not None else (None, None)
            rows.append(common | {"class": "", "mean": answer.mean, "low": low, "high": high})
    units = max(row["units"] for row in rows)
    kind = network.designs[target].target_type if target in network.designs else ""
    table = pd.DataFrame(rows)
    table["target_type"] = kind
    return ArtifactData(
        id=artifact_id_of(WHAT_IF_ID, graph.version, target), kind="table",
        title=f"What if for {target} under {graph.version}",
        caption="The same setting for every Unit, using draws from the fitted regressions. "
                "The interval resamples the simulated Units with the fitted regressions fixed.",
        n=units, data=table,
    )


def _add_what_if_sizes(result: StepResult, draws: list[dict[str, float]]) -> None:
    """Count completed scenarios and bound their per-question work and workspace."""
    result.sizes["what_if_calls"] = len(draws)
    for name in ("m_what_if", "what_if_draw_operations", "what_if_live_columns"):
        result.sizes[name] = max((draw[name] for draw in draws), default=0)


def robustness(inputs: StepInputs) -> StepResult:
    """Each estimate's sensitivity in one table: the E-value for a yes/no Target, the
    robustness value for a numeric one, for the estimate and for its interval, as
    `effects_models` measured them."""
    tables = [artifact.data for artifact in inputs.earlier["node_effects"].artifacts
              if artifact.id.startswith(NODE_EFFECTS_ID)]
    columns = ["graph", "node", "exposure", "target", "segment", "sensitivity_measure",
               "sensitivity", "interval_sensitivity"]
    held = [table[columns] for table in tables if not table.empty]
    table = pd.DataFrame(columns=columns)
    if held:
        table = pd.concat(held, ignore_index=True)
    table = table[table["sensitivity_measure"] != ""].reset_index(drop=True)
    table["formulas_checked"] = SENSITIVITY_FORMULAS_CHECKED
    caption = ("How strong something not measured would have to be to explain each estimate "
               "away: for a yes/no Target, the E-value, how many times as likely it would "
               "have to make the Target yes, and as strongly go with the exposure; for a "
               "numeric Target, the robustness value, the share of what the model leaves "
               "unexplained in both that it would have to explain. Each is given for the "
               "estimate and for its interval to reach no change. Larger is sturdier.")
    return StepResult(artifacts=[ArtifactData(
        id=ROBUSTNESS_ID, kind="table", title="How sturdy each estimate is",
        caption=caption, n=len(table), data=table)], sizes={"effects_fits": len(table)})


def confirmation(inputs: StepInputs) -> StepResult:
    """The effects confirmed on the Confirmation part, opened once per Target: every
    exposure under every graph, for every Unit, beside its estimate on the Training and
    Validation parts and over that estimate's contrast, so the two measure the same step of
    the exposure. Under a graph the search found, this is its only estimate. Every interval
    and verdict is at the run's confidence level."""
    level = intervals.confidence_of(inputs.run_file)
    target = _target_of(inputs)
    read = _read_of(inputs.earlier)
    graphs = _graphs_of(inputs.study_folder, read.versions)
    built = _units_of(inputs.study_folder, graphs, read,
                      spread_by=_spread_by_of(inputs.run_file["objective"]))
    rows = built.parts == CONFIRMATION
    targets = _targets_estimated(inputs, target, built, rows)
    earlier = _earlier_estimates_of(inputs.earlier, targets)
    contrasts = {key: _contrast_in(row) for key, row in earlier.items() if row["note"] == ""}
    effects = _effects_of(built, _modelled_graphs_of(inputs.study_folder, graphs, read.links),
                          targets, rows, [], inputs.run_file["objective"], level,
                          contrasts)
    searched = {graph.version for graph in graphs if is_searched(graph)}
    compared = [(effect, _confirmation_sentence(effect, earlier, searched, level))
                for effect in effects]
    caption = ("If the drawn graph is right and complete, these are each exposure's effects "
               "on the Target, estimated again on the Confirmation part for every Unit, "
               "beside its estimate on the Training and Validation parts (earlier_estimate, "
               "earlier_low and earlier_high, on earlier_n Units; 0 where a graph the search "
               "found has no earlier estimate). Each moves the exposure between the same two "
               "values as its earlier estimate did, or, for a category exposure, compares the "
               "same two levels, and says so where the Confirmation part lacks one of them. "
               "The Confirmation part is opened once, so "
               "it is a fair check of the estimates made before it. Its verdict says whether "
               f"each is {CONSISTENT}: \"{CONSISTENT}\" where the "
               f"{intervals.level_text(level)} interval of the "
               "difference (the Confirmation estimate less the earlier one, difference_low "
               "to difference_high) holds 0, so the two differ by no more than chance alone "
               f"gives with this many Units in each part; \"{NOT_CONSISTENT}\" where it "
               f"leaves out 0; and nothing where there is no earlier estimate. "
               f"{NO_PATH_CAPTION}")
    artifacts = [ArtifactData(
        id=_confirmation_id_of(estimated), kind="table",
        title=f"Each estimate on {estimated}, made again on the Confirmation part",
        caption=caption, n=int(rows.sum()),
        data=_confirmation_table_of(compared, estimated, earlier, level))
        for estimated in targets]
    made = [(effect, sentence) for effect, sentence in compared
            if not effect.why_not_estimated]
    result = StepResult(
        artifacts=artifacts,
        claims=[_claim_of(effect, _confirmation_id_of(effect.target), sentence)
                for effect, sentence in made],
        ledger_entries=[_effect_ledger_entry(effect, _confirmation_id_of(effect.target),
                                             ", Confirmation part") for effect, _ in made],
        sizes=_effects_sizes_of([effect for effect, _ in made], built))
    _log_estimates(result, targets, effects, inputs, [CONFIRMATION])
    _add_dependences_again(result, inputs, graphs, targets, built, rows)
    return result


def _add_dependences_again(result: StepResult, inputs: StepInputs, graphs: list[CausalGraph],
                           targets: list[str], built: _Units, rows: np.ndarray) -> None:
    """Add to `result` each dependence node_effects found on `targets`, estimated again on the
    Confirmation part: a table and a Test ledger entry for each, and one claim for each set of
    finds listed as one, this part's figure first."""
    tables = {artifact.id: artifact.data
              for artifact in inputs.earlier["node_effects"].artifacts}
    level = intervals.confidence_of(inputs.run_file)
    modelled = _modelled_graphs_of(inputs.study_folder, graphs,
                                   _read_of(inputs.earlier).links)
    for target in targets:
        found = tables.get(artifact_id_of(DEPENDENCE_ID, target))
        finds = [] if found is None else dependences_found_in(found)
        if not finds:
            continue
        again = _with_graph_named(dependences_again_of(
            _rows_table_of(built, [target], rows, []), modelled, finds,
            day_columns=built.day_columns, level=level))
        table = dependences_table_of(again)
        table["earlier_difference"] = [find.difference for find in finds]
        table["earlier_low"] = [find.interval[0] for find in finds]
        table["earlier_high"] = [find.interval[1] for find in finds]
        table["earlier_n"] = [find.n for find in finds]
        changes = [change_from_earlier_of(each, find, level)
                   for each, find in zip(again, finds)]
        table["change_from_earlier"] = [change for change, _ in changes]
        table["change_low"] = [interval[0] for _, interval in changes]
        table["change_high"] = [interval[1] for _, interval in changes]
        table["verdict"] = [verdict_of(interval) for _, interval in changes]
        table_id = artifact_id_of(DEPENDENCE_CONFIRMATION_ID, target)
        artifact = ArtifactData(
            id=table_id, kind="table",
            title=f"Each dependence found for {target}, made again on the Confirmation part",
            caption=DEPENDENCE_CONFIRMATION_CAPTION, n=int(rows.sum()), data=table)
        result.artifacts.append(artifact)
        log_dependences(result.log_rows, artifact, again, parts=[CONFIRMATION], level=level)
        result.claims.extend(_dependence_claim_of(each, find, table_id)
                             for each, find in zip(again, finds) if not each.listed_with)
        result.ledger_entries.extend(
            _dependence_ledger_entry(each, table_id, ", Confirmation part")
            for each in again if not each.why_not_tested)


def _dependence_claim_of(again: EffectDependence, find: EffectDependence,
                         artifact_id: str) -> Claim:
    """A find's claim, with the Confirmation part's difference, or, where that part couldn't
    give one, the earlier difference, as its text then says."""
    figures, ledger_id = again, ledger_id_of(artifact_id, _dependence_ledger_note(again))
    if again.why_not_tested:
        figures, ledger_id = find, None
    return Claim(text=again.claim, n=figures.n, primary=False, citations=[artifact_id],
                 target=again.target, estimate=figures.difference, interval=figures.interval,
                 effect_in_units=figures.difference, units=_claim_units_of(figures),
                 guide_entries=[DEPENDENCE_ENTRY, "if-the-drawn-graph-is-right",
                                "adjustment-sets", "benjamini-hochberg"],
                 ledger_id=ledger_id)


def _effects_sizes_of(made: list[NodeEffect], built: _Units) -> dict[str, float]:
    """The sizes of the effects models `made`, each on the Unit table `built`: the models
    (`effects_fits`), the most terms of one (`a`: the exposure, its adjustment set and the
    constant) and the Units (`u`)."""
    terms = max((2 + len(effect.adjustment) for effect in made), default=0)
    return {"effects_fits": len(made), "a": terms, "u": len(built.table)}


def _basis_of(table: graph_data.CrossProductTable) -> int:
    """The columns of the cross-product table `table`: its basis, the wider of its tables of
    Units and of days."""
    return max((products.products.shape[-1] for products in (table.units, table.days)
                if products is not None), default=0)


def _effects_on(effects: list[NodeEffect], target: str) -> list[NodeEffect]:
    """The effects of `effects` on `target`."""
    return [effect for effect in effects if effect.target == target]


def _log_estimates(result: StepResult, targets: list[str], effects: list[NodeEffect],
                   inputs: StepInputs, parts: list[str]) -> None:
    """Add each of `effects`, estimated on `parts`, to the run log of `result`, whose Artifacts
    are so far a table for each of `targets`, in order."""
    for artifact, target in zip(result.artifacts, targets, strict=True):
        log_effects(result.log_rows, artifact, _effects_on(effects, target), parts=parts,
                    level=intervals.confidence_of(inputs.run_file),
                    better=_better_of(inputs.run_file["objective"]))


def _confirmation_table_of(compared: list[tuple[NodeEffect, str]], target: str,
                           earlier: EarlierEstimates, level: float) -> pd.DataFrame:
    """The confirmation step's table of the effects in `compared` on `target`: each beside
    its earlier estimate, the difference between the two with its interval at confidence
    `level`, whether it held up, and the sentence `compared` pairs it with, which sets the two
    side by side."""
    on_target = [(effect, sentence) for effect, sentence in compared if effect.target == target]
    effects = [effect for effect, _ in on_target]
    table = _effects_table_of(effects)
    for column in ("estimate", "low", "high"):
        table[f"earlier_{column}"] = [_earlier_value(earlier, effect, column, math.nan)
                                      for effect in effects]
    table["earlier_n"] = [int(_earlier_value(earlier, effect, "n", 0)) for effect in effects]
    differences = [_difference_of(effect, earlier, level) for effect in effects]
    table["difference"] = [difference for difference, _ in differences]
    table["difference_low"] = [interval[0] for _, interval in differences]
    table["difference_high"] = [interval[1] for _, interval in differences]
    table["verdict"] = [verdict_of(interval) for _, interval in differences]
    table["sentence"] = [sentence for _, sentence in on_target]
    return table


def _node_effects_id_of(target: str) -> str:
    """The id of `node_effects`' Artifact for `target`, such as
    "table:node-effects-delivery_days"."""
    return artifact_id_of(NODE_EFFECTS_ID, target)


def _confirmation_id_of(target: str) -> str:
    """The id of `confirmation`'s Artifact for `target`."""
    return artifact_id_of(CONFIRMATION_ID, target)


def _graph_check_id_of(version: str) -> str:
    """The id of the check of the Causal graph `version`, such as "check:causal-graph-1"."""
    return artifact_id_of(GRAPH_CHECK_ID, version.removeprefix(f"{GRAPH_VERSION_STEM}-"))


# --- What the run read ------------------------------------------------------------------------


def _target_of(inputs: StepInputs) -> str:
    """The Target of this piece: the runner narrows the Objective to one Target per piece."""
    targets = inputs.run_file["objective"]["targets"]
    if not targets:
        refuse("This effects run's Objective names no Target, so there is nothing to "
               "estimate. Name the Target the last Node of each graph holds, in the Run "
               "file's objective.targets, and call run.go() again.")
    return targets[0]["target"]


def _planned_targets(earlier: dict[str, StepResult]) -> list[str]:
    """The Objective's Targets, in order, as the decided Run plan lists them."""
    return list(earlier["run_plan_proposal"].proposals[0].change["targets"])


def _is_first_target(inputs: StepInputs, target: str) -> bool:
    """Whether `target` is the Objective's first, whose piece returns what every Target
    shares."""
    return _planned_targets(inputs.earlier)[0] == target


def _read_of(earlier: dict[str, StepResult]) -> _Read:
    """What `graphs_and_units` read, from its record."""
    for artifact in earlier["graphs_and_units"].artifacts:
        if artifact.id == GRAPHS_READ_ID:
            data = artifact.data
            return _Read(versions=list(data["causal_graphs"]),
                         effects=dict(data["effects"]), links=_links_from(data["links"]))
    raise ValueError(f"graphs_and_units returned no {GRAPHS_READ_ID}, which every later "
                     "effects step reads.")


def _graphs_of(study_folder: Path, versions: list[str]) -> list[CausalGraph]:
    """Each Causal graph, by its version: a version is never changed once written."""
    return [read_causal_graph(study_folder, version) for version in versions]


def _links_from(recorded: dict[str, object]) -> _Links:
    """The links as the record keeps them."""
    datasets = {name: _DatasetRead(**read) for name, read in recorded["datasets"].items()}
    return _Links(**{**recorded, "datasets": datasets})


def _modelled_graphs_of(study_folder: Path, graphs: list[CausalGraph],
                        links: _Links) -> list[CausalGraph]:
    """Each of `graphs` as its models read it: each Node's date columns left out, since they
    order the Node's events and are never held fixed, and each dataset with the key `links`
    reads it by. A Node whose every dataset is left out can't be measured."""
    dates = _date_columns_of(study_folder, graphs)
    target_key = graphs[0].nodes[-1].datasets[0].unit_key
    modelled = []
    for graph in graphs:
        nodes = []
        for node in graph.nodes:
            datasets = [replace(_without_columns(dataset, dates),
                                unit_key=_key_read_by(dataset, links, target_key))
                        for dataset in node.datasets if not _is_left_out(dataset, links)]
            if node.datasets and not datasets:
                node = replace(node, can_be_measured=False, exposures=[],
                               recorded_before_exposure=[])
            nodes.append(replace(node, datasets=datasets))
        modelled.append(replace(graph, nodes=nodes))
    return modelled


def _key_read_by(dataset: AttachedDataset, links: _Links, target_key: str | None
                 ) -> str | None:
    """The key that says which rows of `dataset` are a Unit's: its Unit key, its own link's keys
    as one text, or None where it is read by day."""
    unit_key, link_keys = _keys_of(dataset, links, target_key)
    return ", ".join(link_keys) if link_keys else unit_key


def _without_columns(dataset: AttachedDataset, columns: set[str]) -> AttachedDataset:
    """`dataset` with each of `columns` left out of the columns it measures its Node by."""
    return replace(dataset, columns=[column for column in dataset.columns
                                     if column not in columns])


def _date_columns_of(study_folder: Path, graphs: list[CausalGraph]) -> set[str]:
    """The columns attached to any Node of `graphs` that its Clean dataset holds as dates."""
    dates = set()
    for graph in graphs:
        for node in graph.nodes:
            for dataset in node.datasets:
                index = read_column_index(study_folder / dataset.dataset)
                dates.update(entry["name"] for entry in index["columns"]
                             if entry["type"] in DATE_TYPES)
    return dates


def _check_datasets_named(graphs: list[CausalGraph], clean_datasets: list[str]) -> None:
    """Refuse a graph that attaches a Clean dataset the Run file's inputs don't list."""
    for graph in graphs:
        for node in graph.nodes:
            for dataset in node.datasets:
                if dataset.dataset not in clean_datasets:
                    refuse(f'{graph.version} attaches the Clean dataset {dataset.dataset} to '
                           f'the Node "{node.name}", but the Run file\'s '
                           "inputs.clean_datasets doesn't list it, so the Run plan didn't "
                           f"count it. Add {dataset.dataset} there and call run.go() again.")


def _check_target_held(graphs: list[CausalGraph], target: str) -> None:
    """Refuse a Target that isn't a column of each graph's last Node, which holds it."""
    for graph in graphs:
        last = graph.nodes[-1]
        if target not in columns_of(last):
            refuse(f'"{target}" isn\'t a column of "{last.name}", the last Node of '
                   f"{graph.version}, which holds the Target. Name one of its columns "
                   f"({', '.join(columns_of(last))}) as the Target in the Objective, or attach "
                   f'the dataset holding {target} to "{last.name}" in the next version of the '
                   "graph.")


# --- One row per Unit -------------------------------------------------------------------------


def _spread_by_of(objective: dict[str, object]) -> dict[str, str]:
    """The column each level's spread is read across, by each Target the Objective names one
    for (`spread_by`)."""
    return {str(entry["target"]): entry["spread_by"] for entry in objective["targets"]
            if "spread_by" in entry}


def _check_spread_by(inputs: StepInputs, graphs: list[CausalGraph], links: _Links) -> None:
    """Refuse a `spread_by` column that neither a Node the run reads nor the Target's datasets
    hold."""
    dates = _date_columns_of(inputs.study_folder, graphs)
    held = _node_columns_read(_nodes_read_of(graphs, links), dates)
    for target, column in _spread_by_of(inputs.run_file["objective"]).items():
        if column in held:
            continue
        for dataset in graphs[0].nodes[-1].datasets:
            if column not in column_types_of(
                    read_column_index(inputs.study_folder / dataset.dataset)):
                refuse_absent_spread_by(target, column, dataset.dataset)


def _links_of(inputs: StepInputs, graphs: list[CausalGraph]) -> tuple[_Links, _LinkWarnings]:
    """How the Run file's `links` read the dataset of each Node before the Target's, with a
    warning for each dataset left out and for each date of one later than when its rows are read
    as known. The Target's own dataset is linked to nothing, unless the Run file lists it."""
    nodes = _measured_nodes_of(graphs)
    target = nodes.pop(_target_node_of(graphs))
    home = _attached_linkable(inputs.study_folder, target.datasets[0])
    # The Unit key is the one the graph gives the Target's Node, not the Run file's Split's.
    run_file = inputs.run_file | {"split": {"unit_key": home.unit_key}}
    own = {dataset.dataset for dataset in target.datasets}
    own -= {entry["dataset"] for entry in run_file["links"]["datasets"]}
    wanted = []
    for node in nodes.values():
        for dataset in node.datasets:
            if dataset.dataset not in own:
                linkable = _attached_linkable(inputs.study_folder, dataset)
                _check_link_keys(run_file, linkable, home)
                attached_dates = [column for column in dataset.columns
                                  if linkable.types.get(column) in DATE_TYPES]
                wanted.append(ColumnsWanted(
                    dataset=linkable, date_read=_date_read_of(node, attached_dates),
                    columns=[column for column in dataset.columns
                             if column not in attached_dates]))
    found = reads_of_datasets(run_file, home, wanted, graphs)
    datasets = {name: _DatasetRead() for name in own}
    later: list[str] = []
    for each in found.left_out:
        datasets[each.dataset] = _DatasetRead(is_left_out=True)
    for read in found.reads:
        named = link_named_for(run_file, read.link.dataset)
        datasets[read.link.dataset] = _DatasetRead(
            keys=named["keys"], known_at=read.known_at, is_fixed=read.link.fixed,
            is_known_at_named=named["known_at"] is not None)
        later += [text for text in read.later_dates if text not in later]
    # The Report shows a warning as plain words, with no name set as code.
    return _Links(outcome=found.outcome, cutoff_column=found.cutoff_column,
                  datasets=datasets), _LinkWarnings(
                      left_out={each.dataset: each.warning.replace("`", "")
                                for each in found.left_out},
                      later=[text.replace("`", "") for text in later])


def _check_link_keys(run_file: dict[str, object], dataset: LinkableDataset,
                     home: LinkableDataset) -> None:
    """Refuse a key the Run file links `dataset` by that it, or `home`, the Target's dataset,
    lacks. The Unit key may go by another name in `home`."""
    for key in link_named_for(run_file, dataset.name)["keys"] or []:
        check_key_held(dataset.name, key, dataset.name, dataset.types)
        if key != dataset.unit_key:
            check_key_held(dataset.name, key, TARGET_DATASET, home.types)


def _attached_linkable(study_folder: Path, dataset: AttachedDataset) -> LinkableDataset:
    """`dataset` as its links are read, with only its dates to read."""
    folder = study_folder / dataset.dataset
    types = column_types_of(read_column_index(folder))
    dates = [name for name, kind in types.items() if kind in DATE_TYPES]
    columns = open_clean_dataset(folder, dates) if dates else {}
    return LinkableDataset(name=dataset.dataset, columns=columns, types=types,
                           prepare=read_run_file(folder / RUN_FILE), unit_key=dataset.unit_key)


def _date_read_of(node: Node, attached_dates: list[str]) -> str | None:
    """The date `node` attaches that its events are read as known no earlier than, unless the
    Run file names another: its first, or None where it has none or names the hours at it,
    whose end is then when they were known."""
    names_duration = event_columns_of(node.name)[DURATION] in columns_of(node)
    return attached_dates[0] if attached_dates and not names_duration else None


def _known_no_earlier_than(read: _DatasetRead, date_read: str | None) -> str | None:
    """`date_read` where a row read as `read` says is known no earlier than it: None where that
    is the column its rows are known at, or the Run file names one."""
    if read.known_at in (None, date_read) or read.is_known_at_named:
        return None
    return date_read


def _is_left_out(dataset: AttachedDataset, links: _Links) -> bool:
    """Whether `links` leaves `dataset` out; the Target's Node's own never is."""
    return dataset.dataset in links.datasets and links.datasets[dataset.dataset].is_left_out


def _keys_of(dataset: AttachedDataset, links: _Links, target_key: str | None
             ) -> tuple[str | None, list[str]]:
    """The Unit key that links `dataset`'s events, else None with the key columns of its own
    link, none where it is read by day. A link by the Unit key alone, `target_key` at the
    Target's Node, is the same as naming none."""
    read = links.datasets.get(dataset.dataset)
    if read is None or read.keys is None:
        return dataset.unit_key, []
    if len(read.keys) == 1 and read.keys[0] in (dataset.unit_key, target_key):
        return read.keys[0], []
    return None, read.keys


def _nodes_read_of(graphs: list[CausalGraph], links: _Links) -> dict[str, Node]:
    """Every measured Node of `graphs` by name (`_measured_nodes_of`), without the datasets that
    `links` leaves out."""
    target_node = _target_node_of(graphs)
    nodes = {}
    for name, node in _measured_nodes_of(graphs).items():
        datasets = [dataset for dataset in node.datasets
                    if name == target_node or not _is_left_out(dataset, links)]
        if datasets:
            nodes[name] = replace(node, datasets=datasets)
    return nodes


def _node_columns_read(nodes: dict[str, Node], dates: set[str]) -> set[str]:
    """Every column of `nodes` the Unit table holds: all but the `dates`."""
    return set(chain.from_iterable(map(columns_of, nodes.values()))) - dates


def _units_of(study_folder: Path, graphs: list[CausalGraph], read: _Read, *,
              with_times: bool = False, spread_by: dict[str, str] | None = None) -> _Units:
    """One row per Unit from every Node any of `graphs` measures, each Node's columns named
    as the graph names them, with each Unit's part of the Split; `with_times`, each Node's
    times too, which only the test of dependences reads; and, for each column of `spread_by`
    that no Node holds, its value on the row of the Unit's outcome."""
    links = read.links
    if spread_by is None:
        spread_by = {}
    target_node = _target_node_of(graphs)
    nodes = _nodes_read_of(graphs, links)
    dates = _date_columns_of(study_folder, graphs)
    held = _node_columns_read(nodes, dates)
    at_outcome = [column for column in dict.fromkeys(spread_by.values()) if column not in held]
    target_key = nodes[target_node].datasets[0].unit_key
    events = {name: _node_events_of(study_folder, node, dates, links, target_key)
              for name, node in nodes.items() if name != target_node}
    if with_times:
        events = {name: _with_its_time(node_events) for name, node_events in events.items()}
    target_events = _target_events_of(study_folder, nodes[target_node], dates, links,
                                      at_outcome)
    events[target_node] = target_events
    cutoffs = None
    if links.cutoff_column is not None:
        cutoffs = cutoff_bounds_of(target_events.events, links.outcome, links.cutoff_column)
    built = unit_table_of(list(events.values()), _unit_edges_of(graphs, events),
                          target_node=target_node,
                          targets=[column for column in columns_of(nodes[target_node])
                                   if column not in dates] + at_outcome,
                          outcome_time_column=links.outcome,
                          follow_up_days=read.effects["follow_up_days"],
                          keyless_lag_days=read.effects["keyless_lag_days"],
                          cutoffs=cutoffs, cutoff_column=links.cutoff_column)
    built, node_times = _times_taken_from(built, events)
    table = built.table
    node_columns = {}
    keyless_days = {}
    for name, node in nodes.items():
        columns = [column for column in columns_of(node) if column not in dates]
        if not events[name].is_read_by_day:
            node_columns[name] = [column for column in columns if column in table.columns]
        elif name in built.day_columns:
            node_columns[name] = columns
            keyless_days[name] = _days_of(events[name])
    nominal = _nominal_columns_of(table)
    for frame in keyless_days.values():
        nominal += _nominal_columns_of(frame)
    return _Units(table=table, parts=pd.Categorical.from_codes(built.part_codes, PARTS),
                  unit_table=built, node_columns=node_columns, node_times=node_times,
                  day_columns=built.day_columns, keyless_days=keyless_days, nominal=nominal,
                  spread_by=spread_by)


def _times_taken_from(built: UnitTable, events: dict[str, NodeEvents]
                      ) -> tuple[UnitTable, pd.DataFrame]:
    """`built` without the time column each Node's `events` carried as one of its measures
    (`_with_its_time`), and those times as a table of their own, a column per Node."""
    timed = {_time_name_of(name): name for name in events
             if _time_name_of(name) in built.table.columns}
    times = built.table[list(timed)].rename(columns=timed)
    return replace(built, table=built.table.drop(columns=list(timed)),
                   graph_names=[name for name in built.graph_names if name not in timed],
                   lineage_entries=[entry for entry in built.lineage_entries
                                    if entry.column not in timed]), times


def _time_name_of(node: str) -> str:
    """The name a Node's time goes by while the Unit table is built, unlike any column's."""
    return f"{node}: (time)"


def _with_its_time(events: NodeEvents) -> NodeEvents:
    """`events` with its time as one more of its columns, so the Unit table gives each Unit the
    time of the event its values are read from; as it is where the Node has no Unit key, whose
    day says nothing of the order within it, or no time."""
    if events.unit_key is None or events.time_column is None:
        return events
    name = _time_name_of(events.node)
    # The columns are shared, not copied: these are the whole datasets' events.
    columns = {column: events.events[column] for column in events.events.columns}
    columns[name] = events.events[events.time_column]
    return replace(events, events=pd.DataFrame(columns, copy=False),
                   columns=[*events.columns, name])


def _measured_nodes_of(graphs: list[CausalGraph]) -> dict[str, Node]:
    """Every measured Node of `graphs`, by name, in the order first drawn, the Target's Node
    last. Refuses a Node attached to other data in another graph, a Node whose datasets differ
    in their columns or Unit key, and a column attached to two Nodes."""
    nodes: dict[str, Node] = {}
    drawn_in: dict[str, str] = {}
    for graph in graphs:
        for node in graph.nodes:
            if not node.can_be_measured:
                continue
            if node.name in nodes and nodes[node.name].datasets != node.datasets:
                refuse(f'"{node.name}" is attached to other data in {graph.version} than in '
                       f"{drawn_in[node.name]}. Graphs are compared Node by Node, so a Node "
                       "attaches the same datasets and columns in every graph a run reads: "
                       "draw them alike, or read the graphs in separate runs.")
            if node.name not in nodes:
                _check_datasets_alike(node)
                nodes[node.name] = node
                drawn_in[node.name] = graph.version
    owner: dict[str, str] = {}
    for name, node in nodes.items():
        for column in columns_of(node):
            if column in owner:
                refuse(f'{column} is attached to two Nodes, "{owner[column]}" and "{name}". A '
                       "column measures one Node: in the Dashboard, attach it to one only "
                       "in each graph's next version, and name those versions in the Run "
                       "file.")
            owner[column] = name
    target_node = _target_node_of(graphs)
    ordered = {name: node for name, node in nodes.items() if name != target_node}
    ordered[target_node] = nodes[target_node]
    return ordered


def _check_datasets_alike(node: Node) -> None:
    """Refuse a Node whose datasets differ in their columns or Unit key: a Node's datasets are
    joined row by row, as more events of one kind."""
    first = node.datasets[0]
    for dataset in node.datasets[1:]:
        if dataset.columns != first.columns or dataset.unit_key != first.unit_key:
            refuse(f'"{node.name}" has datasets with different columns or Unit keys '
                   f"({first.dataset} and {dataset.dataset}). A Node's datasets are joined "
                   "row by row, as more events of one kind, so each attaches the same "
                   "columns and Unit key. Draw a Node for each instead.")


def _target_node_of(graphs: list[CausalGraph]) -> str:
    """The name of the last Node, which holds the Target, the same in every graph."""
    names = {graph.nodes[-1].name for graph in graphs}
    if len(names) > 1:
        refuse("The graphs this run reads end at different Nodes "
               f"({', '.join(sorted(names))}). Each graph's last Node holds the Target, so "
               "every graph a run reads ends at the same Node: redraw them to end at one "
               "Node, or read them in separate runs.")
    return graphs[0].nodes[-1].name


def _target_events_of(study_folder: Path, node: Node, dates: set[str], links: _Links,
                      at_outcome: list[str]) -> NodeEvents:
    """The Target's Node's events, its datasets joined row by row, at the outcome time, with the
    columns its Units' cutoffs and the other Nodes' links are read by, and those of
    `at_outcome`, which each Unit takes from the row of its outcome."""
    first = node.datasets[0]
    attached_dates = [column for column in first.columns if column in dates]
    time_column = links.outcome
    if time_column is None and attached_dates:
        time_column = attached_dates[0]
    keys_named = set()
    for read in links.datasets.values():
        keys_named.update(read.keys or [])
    # A Unit key the Run file names may go by another name here.
    held = read_column_index(study_folder / first.dataset)["columns"]
    link_keys = [entry["name"] for entry in held if entry["name"] in keys_named]
    wanted = [column for column in first.columns if column not in dates]
    wanted += [column for column in (time_column, links.cutoff_column) if column is not None]
    events = _joined_events_of(study_folder, node, [*wanted, *link_keys, *at_outcome], None,
                               time_column, links)
    return NodeEvents(node=node.name, events=events, unit_key=first.unit_key,
                      time_column=time_column,
                      key_folders=_key_folders_of(study_folder, node, first.unit_key),
                      part_codes=events.pop(PART_COLUMN).to_numpy())


def _node_events_of(study_folder: Path, node: Node, dates: set[str], links: _Links,
                    target_key: str | None) -> NodeEvents:
    """The events of `node`, one before the Target's, its datasets joined row by row: its Unit
    key or its own link's keys, its time (its first date column, else when its rows were known),
    when each event was known and its columns, measured or made from its events, with its start
    and end times where it names the hours between them."""
    first = node.datasets[0]
    unit_key, link_keys = _keys_of(first, links, target_key)
    for dataset in node.datasets[1:]:
        if _keys_of(dataset, links, target_key) != (unit_key, link_keys):
            refuse(f'The datasets of "{node.name}" are linked by different keys. They are '
                   "joined row by row, as more events of one kind: in the Run file's "
                   f"links.datasets, name the same keys for {first.dataset} and "
                   f"{dataset.dataset}.")
    attached_dates = [column for column in first.columns if column in dates]
    read = links.datasets[first.dataset]
    time_column = attached_dates[0] if attached_dates else read.known_at
    named = [column for column in first.columns
             if column not in dates and column not in (first.unit_key, unit_key)]
    from_events = event_columns_among(node.name, named)
    if from_events and unit_key is None:
        refuse(f'"{node.name}" names {joined_as_list(list(from_events))}, made from each '
               f"Unit's events, and the Run file links {first.dataset} by "
               f"{joined_as_list(link_keys)}, which doesn't say whose events its rows are. "
               "Link it by the Unit key, or take that name off the Node in the graph's next "
               "version.")
    wanted = [*(column for column in named if column not in from_events), *link_keys]
    duration = event_columns_of(node.name)[DURATION]
    has_duration = duration in from_events
    if has_duration:
        _check_start_and_end(node.name, duration, attached_dates)
        wanted += attached_dates
    elif time_column is not None:
        wanted.append(time_column)
    date_read = _date_read_of(node, attached_dates)
    events = _joined_events_of(study_folder, node, wanted, date_read, time_column, links)
    return _node_events_from(
        events, node=node.name, dataset=first.dataset, unit_key=unit_key, link_keys=link_keys,
        time_column=time_column, columns=named,
        start_and_end=attached_dates if has_duration else [], known_at=read.known_at,
        known_no_earlier_than=_known_no_earlier_than(read, date_read), is_fixed=read.is_fixed,
        key_folders=_key_folders_of(study_folder, node, unit_key))


def _node_events_from(events: pd.DataFrame, *, node: str, dataset: str, unit_key: str | None,
                      link_keys: list[str], time_column: str | None, columns: list[str],
                      start_and_end: list[str], known_at: str | None,
                      known_no_earlier_than: str | None, is_fixed: bool,
                      key_folders: list[Path]) -> NodeEvents:
    """The events of the Node `node` from its table `events` (`_events_of_columns`, with each
    row's part), of the dataset `dataset`: the rest is as `NodeEvents` holds it, and
    `start_and_end` are its two dates where it names the hours between them, else none."""
    known_from, known_times = _known_bounds_taken_from(events)
    start_column, end_column = None, None
    if start_and_end:
        start_column, end_column = start_and_end_of(events, start_and_end)
    last_rows_before = None
    if link_keys:
        last_rows_before = _last_rows_before_of(
            dataset, events, link_keys, known_times if known_from is None else known_from)
    return NodeEvents(node=node, events=events, unit_key=unit_key,
                      time_column=time_column, columns=columns,
                      start_column=start_column, end_column=end_column,
                      key_folders=key_folders,
                      part_codes=events.pop(PART_COLUMN).to_numpy(), known_times=known_times,
                      known_from=known_from, known_at=known_at,
                      known_no_earlier_than=known_no_earlier_than,
                      is_fixed=is_fixed, link_keys=link_keys,
                      last_rows_before=last_rows_before)


def _known_bounds_taken_from(events: pd.DataFrame
                             ) -> tuple[np.ndarray | None, np.ndarray | None]:
    """The earliest and the latest each of `events` may have been known, taken out of its
    columns: no latest where the dataset has no times, and no earliest where it is the same."""
    if KNOWN not in events:
        return None, None
    known = events.pop(KNOWN)
    if KNOWN_FROM not in events:
        return None, known.to_numpy()
    # A dataset whose times all have their hours gives no earliest of its own.
    return events.pop(KNOWN_FROM).fillna(known).to_numpy(), known.to_numpy()


def _last_rows_before_of(dataset: str, events: pd.DataFrame, keys: list[str],
                         known_from: np.ndarray | None) -> LastRowsBefore:
    """What reads the `events` of `dataset`, linked by `keys` and known no earlier than
    `known_from`, for other rows (`links.last_rows_of`)."""
    columns = {key: events[key] for key in keys}
    known_at = None
    if known_from is not None:
        columns[KNOWN] = known_from
        known_at = KNOWN
    linked = pd.DataFrame(columns, copy=False)
    # With no times it is read only where the Run file says that its values are fixed.
    link = Link(dataset=dataset, keys=keys, known_at=known_at, fixed=known_at is None)

    def last_rows_before(targets: pd.DataFrame, cutoffs: np.ndarray) -> LastRows:
        return last_rows_of(link, targets, linked, cutoffs)

    return last_rows_before


def _key_folders_of(study_folder: Path, node: Node, unit_key: str | None) -> list[Path]:
    """The datasets of `node` that its Unit key is read from; none where it has no Unit key."""
    if unit_key is None:
        return []
    return [study_folder / dataset.dataset for dataset in node.datasets]


def _joined_events_of(study_folder: Path, node: Node, wanted: list[str], date_read: str | None,
                      time_column: str | None, links: _Links) -> pd.DataFrame:
    """`node`'s datasets joined row by row, as `_events_table_of` reads each."""
    frames = [_events_table_of(study_folder, node.name, dataset, wanted, date_read, time_column,
                               links.datasets.get(dataset.dataset, _DatasetRead()))
              for dataset in node.datasets]
    return frames[0] if len(frames) == 1 else pd.concat(frames, ignore_index=True)


def _check_start_and_end(node_name: str, duration: str, attached_dates: list[str]) -> None:
    """Refuse a Node that names `duration`, the hours at it, and doesn't attach exactly two
    date columns, its start and its end."""
    if len(attached_dates) == 2:
        return
    held = "none"
    if attached_dates:
        held = ", ".join(attached_dates)
    refuse(DURATION_DATES.format(name=node_name, duration=duration, held=held))


def _events_table_of(study_folder: Path, node_name: str, dataset: AttachedDataset,
                     wanted: list[str], date_read: str | None, time_column: str | None,
                     read: _DatasetRead) -> pd.DataFrame:
    """One dataset's `wanted` columns, its `time_column`, its Split codes (-1 for a row left
    out) and, where `read` names a column for it, when each row was known: no earlier than its
    `date_read`, unless the Run file names that column; and, where a date has no hour, the
    earliest it may have been, that date from the start of its day. A yes/no column
    reads as 1 and 0. A Unit key used only for matching opens separately."""
    folder = study_folder / dataset.dataset
    from_events = event_columns_among(node_name, dataset.columns)
    needed = [column for column in [*dataset.columns, dataset.unit_key]
              if column is not None and column not in from_events]
    available = {entry["name"] for entry in read_column_index(folder)["columns"]}
    for column in from_events:
        if column in available:
            refuse(f'"{column}" is both a column of {dataset.dataset} and the name of what a '
                   f'run makes from the events of the Node "{node_name}", so the graph can\'t '
                   "say which it means. Rename the Node in the next version of the graph.")
    absent = [column for column in needed if column not in available]
    if absent:
        refuse(f'The Node "{node_name}" attaches {", ".join(absent)} of {dataset.dataset}, '
               f"which has no such column. Attach columns the dataset holds, in the next "
               "version of the graph.")
    # Each dataset may say when its rows were known in a column of its own.
    stands_in = time_column is not None and time_column not in available
    names = [name for name in dict.fromkeys([*wanted, read.known_at])
             if name is not None and not (stands_in and name == time_column)]
    opened = open_clean_dataset(folder, [*names, PART_COLUMN, LEFT_OUT_COLUMN])
    parts = opened.pop(PART_COLUMN).cat.codes
    if LEFT_OUT_COLUMN in opened:
        parts = parts.mask(opened.pop(LEFT_OUT_COLUMN).isin([True]), -1)
    columns = _events_of_columns(opened, [name for name in names if name in wanted],
                                 time_column=time_column, known_at=read.known_at,
                                 no_earlier_than=_known_no_earlier_than(read, date_read))
    columns[PART_COLUMN] = parts
    return pd.DataFrame(columns, copy=False)


def _events_of_columns(opened: dict[str, pd.Series], wanted: list[str], *,
                       time_column: str | None, known_at: str | None,
                       no_earlier_than: str | None) -> dict[str, pd.Series | np.ndarray]:
    """The columns of one dataset's events, from those `opened`: each of `wanted`, its
    `time_column`, which `known_at` stands in for where the dataset has none, and, where
    `known_at` names a column, when each row was known: no earlier than `no_earlier_than`, and,
    where a date has no hour, the earliest it may have been too."""
    columns = {name: _event_values_of(opened[name]) for name in wanted}
    if known_at is None:
        return columns
    if time_column is not None and time_column not in opened:
        columns[time_column] = opened[known_at]
    known_from = opened[known_at].to_numpy(dtype=SECONDS)
    known = seconds_known_of(opened[known_at])
    if no_earlier_than is not None:
        # A time missing on either side stays missing.
        known_from = np.maximum(known_from, opened[no_earlier_than].to_numpy(dtype=SECONDS))
        known = np.maximum(known, seconds_known_of(opened[no_earlier_than]))
    columns[KNOWN] = known
    if not np.array_equal(known_from, known, equal_nan=True):
        columns[KNOWN_FROM] = known_from
    return columns


def _event_values_of(series: pd.Series) -> pd.Series:
    """A Clean dataset's column as the Unit table takes it: a yes/no column as 1 and 0 (missing
    as NaN), so a model reads it as yes or no; any other as it opens."""
    dtype = series.dtype
    if isinstance(dtype, pd.CategoricalDtype) and list(dtype.categories) == [False, True]:
        return series.astype("float64")
    return series


def _unit_edges_of(graphs: list[CausalGraph],
                   events: dict[str, NodeEvents]) -> list[tuple[str, str]]:
    """Every edge drawn in any graph between two measured Nodes, once; for a Node read by day,
    only its edge into the earliest Node with a Unit key it points into, where each Unit
    takes its value."""
    order = list(events)
    edges: list[tuple[str, str]] = []
    for graph in graphs:
        for edge in graph.edges:
            if edge[0] in events and edge[1] in events and edge not in edges:
                edges.append(edge)
    kept = []
    for cause, effect in edges:
        if not events[cause].is_read_by_day:
            kept.append((cause, effect))
            continue
        keyed_effects = [into for source, into in edges
                         if source == cause and events[into].unit_key is not None]
        if keyed_effects and effect == min(keyed_effects, key=order.index):
            kept.append((cause, effect))
    return kept


def _nominal_columns_of(frame: pd.DataFrame) -> list[str]:
    """`frame`'s columns that are categories with no order."""
    return [column for column in frame.columns
            if isinstance(frame[column].dtype, pd.CategoricalDtype)
            and not frame[column].dtype.ordered]


def _days_of(node_events: NodeEvents) -> pd.DataFrame:
    """A keyless Node's columns, one row per day, its last row that day by time. The Unit
    table may give a Unit an earlier one, up to its outcome."""
    events = node_events.events
    days = events[node_events.time_column].to_numpy().astype("datetime64[D]")
    ordered = events.assign(**{DAY: days}).sort_values(node_events.time_column, kind="stable")
    last = ordered.drop_duplicates(DAY, keep="last").set_index(DAY)
    return last[node_events.columns]


# --- The check and the search -----------------------------------------------------------------


def _cross_product_table_of(built: _Units, part: str,
                            level: float) -> graph_data.CrossProductTable:
    """The cross-product table of one part of the Split, over every measured Node's columns:
    one row per Unit, and one per day where a Node has no Unit key, its days lined up with
    the Units by the first keyless Node's day column; each strength read off it has its
    interval at confidence `level`."""
    rows = np.flatnonzero(built.parts == part)
    columns = {}
    for node, names in built.node_columns.items():
        if node not in built.keyless_days:
            for name in names:
                columns[name] = _cached_form_of(built.table[name])
    keyless_columns = None
    keyless_days = None
    unit_days = None
    if built.keyless_days:
        days = np.unique(np.concatenate([frame.index.to_numpy()
                                         for frame in built.keyless_days.values()]))
        keyless_columns = {}
        for frame in built.keyless_days.values():
            for name in frame.columns:
                keyless_columns[name] = _cached_form_of(frame[name].reindex(days))
        keyless_days = days
        first_keyless = next(iter(built.keyless_days))
        unit_days = built.table[built.day_columns[first_keyless]].to_numpy()
    return graph_data.cross_product_table(
        columns, built.node_columns, nominal=built.nominal, part=part.capitalize(),
        level=level, rows=rows, unit_days=unit_days, keyless_columns=keyless_columns,
        keyless_days=keyless_days)


def _cached_form_of(series: pd.Series) -> np.ndarray:
    """A column as the column cache holds it: a category as its codes, -1 for missing; any
    other as float64, NaN for missing."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        return series.cat.codes.to_numpy().astype(np.int64)
    return series.to_numpy(dtype="float64", na_value=np.nan)


def _graph_check_of(graph: CausalGraph, table: graph_data.CrossProductTable
                    ) -> tuple[list[graph_data.CheckedIndependence],
                               list[tuple[ImpliedIndependence, str]], ArtifactData]:
    """`graph`'s check on `table`: each pair of Nodes it leaves unjoined that the data can test,
    each pair they can't, with why, and its summary, with the sentence on the whole graph."""
    independences = implied_independences(graph)
    testable = [claim for claim in independences
                if claim.why_not_testable is None
                and _is_in_table([claim.first_node, claim.second_node, *claim.given_nodes],
                                 table)]
    checked = graph_data.graph_check(
        table, [(claim.first_node, claim.second_node, claim.given_nodes) for claim in testable])
    untested = [(claim, _untested_sentence(claim)) for claim in independences
                if claim not in testable]
    contradicted = len([claim for claim in checked.independences if claim.contradicted])
    measured = len([claim for claim in checked.independences
                    if claim.measured.why_not_testable is None])
    sentence = _check_sentence(graph.version, len(independences), measured, contradicted)
    summary = {"graph": graph.version, "sentence": sentence, "pairs": len(independences),
               "tested": measured, "contradicted": contradicted,
               "independences": [claim.sentence for claim in checked.independences],
               "untested": [why for _, why in untested]}
    caption = (f"The check of {graph.version} against the Validation part: the sentence on "
               "the whole graph, and one for each pair of Nodes it leaves unjoined.")
    return checked.independences, untested, ArtifactData(
        id=_graph_check_id_of(graph.version), kind="test result",
        title=f"{graph.version} checked against the data", caption=caption,
        n=_table_rows(table), data=summary)


def _table_rows(table: graph_data.CrossProductTable) -> int:
    """The most rows any test on `table` can read: its Units, else its days."""
    if table.units is not None:
        return table.units.total_rows
    return table.days.total_rows


def _is_in_table(nodes: list[str], table: graph_data.CrossProductTable) -> bool:
    """Whether every one of `nodes` has columns in `table`."""
    return all(node in table.nodes for node in nodes)


def _check_row(version: str, claim: graph_data.CheckedIndependence) -> dict[str, object]:
    """One checked pair of Nodes as a row of the checks' table."""
    measured = claim.measured
    return {"graph": version, "first_node": claim.first_node,
            "second_node": claim.second_node, "given": ", ".join(claim.given_nodes),
            "strength": measured.strength, "low": measured.low, "high": measured.high,
            "noise_floor": measured.noise_floor, "threshold": measured.threshold,
            "rows": measured.rows, "rows_are": measured.rows_are,
            "contradicted": claim.contradicted, "sentence": claim.sentence}


def _untested_sentence(claim: ImpliedIndependence) -> str:
    """Why a pair a graph leaves unjoined wasn't tested."""
    if claim.why_not_testable is not None:
        return claim.why_not_testable
    return (f'"{claim.first_node}" and "{claim.second_node}" weren\'t tested: a Node among '
            "them has no column the data can test, such as one with no Unit key that no "
            "Unit's Node points into.")


def _check_sentence(version: str, pairs: int, tested: int, contradicted: int) -> str:
    """The check of a whole graph in words: not contradicted (the fixed sentence), or how many
    pairs the data contradict, or why nothing could be tested."""
    if pairs == 0:
        return (f"{version} joins every pair of its Nodes, so it implies no pair unrelated "
                "and the data have nothing to check it against.")
    if contradicted:
        return (f"The data contradict {version}: it leaves {count_of(pairs, 'pair')} of Nodes "
                f"unjoined, and for {count_of(contradicted, 'pair')} of them the data show a "
                "link as strong as the check's threshold, holding fixed the Nodes drawn as "
                "pointing into either one, where the graph draws none.")
    if tested == 0:
        return (f"{version} leaves {count_of(pairs, 'pair')} of Nodes unjoined, and the data "
                "couldn't test any, so the data can't say whether the graph fits.")
    sentence = not_contradicted_sentence(version, tested)
    if tested < pairs:
        sentence += f" {count_of(pairs - tested, 'pair')} more couldn't be tested."
    return sentence


def _check_ledger_entry(version: str, row: dict[str, object]) -> LedgerEntry:
    """A checked pair's Test ledger entry."""
    return LedgerEntry(method=CHECK_METHOD, family="exploratory", shown=True,
                       columns=[row["first_node"], row["second_node"]], n=int(row["rows"]),
                       estimate=float(row["strength"]),
                       interval=(float(row["low"]), float(row["high"])),
                       artifact_id=GRAPH_CHECKS_ID, note=f"{version}: {row['sentence']}")


def _drawn_edges_of(graph: CausalGraph,
                    table: graph_data.CrossProductTable) -> list[tuple[str, str]]:
    """`graph`'s edges between Nodes `table` holds columns of."""
    return [edge for edge in graph.edges if _is_in_table(list(edge), table)]


def _not_supported_sentences(graph: CausalGraph, edges: list[tuple[str, str]],
                             validation: graph_data.CrossProductTable,
                             search_ran: bool) -> list[str]:
    """A sentence for each drawn edge in `edges` the data don't support: measured on the
    Validation part given the graph's other edges into the same Node, below the threshold.
    Where the search ran, every edge in `edges` was dropped by it; one this test still finds
    at or above the threshold is said so."""
    sentences = []
    for cause, effect in edges:
        others = [other for other, into in graph.edges
                  if into == effect and other != cause and other in validation.nodes]
        given = []
        for other in others:
            given += validation.nodes[other]
        measured = graph_data.partial_correlation(validation, validation.nodes[cause],
                                                  validation.nodes[effect], given)
        if measured.why_not_testable is not None:
            sentences.append(f"The drawn edge from {cause} to {effect} couldn't be tested: "
                             f"{measured.why_not_testable}.")
        elif measured.strength < measured.threshold:
            sentence = unsupported_edge_sentence(
                cause, effect, number_text(measured.strength),
                (number_text(measured.low), number_text(measured.high)), others,
                number_text(measured.threshold), level=validation.level)
            sentences.append(f"{sentence} Measured "
                             f"{graph_data.measured_on_text(measured)}.")
        elif search_ran:
            sentences.append(
                f"Not kept by the search: the drawn edge from {cause} to {effect}. Given the "
                f"graph's other edges into {effect}, its "
                f"{graph_data.strength_text(measured)} reaches the threshold, but some set "
                "of columns the search tried brought every link between the two below it.")
    return sentences


def _found_edge_text(link: graph_data.NodeLink, level: float) -> str:
    """A link the search found, in the fixed sentence at confidence `level`, with its strength
    measured again on the Validation part."""
    weakest = link.strongest.weakest
    sentence = found_edge_sentence(link.cause, link.effect, number_text(weakest.strength),
                                   (number_text(weakest.low), number_text(weakest.high)),
                                   level=level)
    again = link.strongest.validation
    return (f"{sentence} Measured again on the Validation part, the "
            f"{graph_data.strength_text(again)}.")


def _search_links_artifact(found: graph_data.GraphSearch, units_count: int) -> ArtifactData:
    """Every link between two columns the search kept, as a table."""
    rows = []
    for link in found.column_links:
        rows.append({"first": link.first, "second": link.second,
                     "first_node": link.first_node, "second_node": link.second_node,
                     "between_nodes": link.directed, "strength": link.weakest.strength,
                     "low": link.weakest.low, "high": link.weakest.high,
                     "given": ", ".join(link.weakest.given),
                     "validation_strength": link.validation.strength,
                     "validation_low": link.validation.low,
                     "validation_high": link.validation.high})
    table = pd.DataFrame(rows, columns=["first", "second", "first_node", "second_node",
                                        "between_nodes", "strength", "low", "high", "given",
                                        "validation_strength", "validation_low",
                                        "validation_high"])
    return ArtifactData(
        id=SEARCH_LINKS_ID, kind="table", title="Each link the graph search kept",
        caption=("Each pair of columns the search kept linked on the Training part, at its "
                 "weakest strength over every set of other columns tried (with that set), and "
                 "the same test on the Validation part. A link inside one Node has no time "
                 "order, so it is information only and not proposed."),
        n=units_count, data=table)


def _found_graph_proposal(proposal: Proposal, study_folder: Path) -> Proposal:
    """The search's Proposal, named as the Causal graph's next version in the Study."""
    version = next_version_name(study_folder, GRAPH_VERSION_STEM)
    links = len(proposal.change["edges"])
    evidence = (f"The graph the data suggest, from the search on the Training part: "
                f"{count_of(links, 'link')} between Nodes. To use it, save it as {version}, "
                "with each Node's datasets attached, and name it in a later effects run, whose "
                "estimates under it read the Confirmation part only. It is never merged with "
                "the drawn graphs.")
    return replace(proposal, change={"version": version, **proposal.change},
                   evidence=evidence, artifact_ids=[GRAPH_SEARCH_ID, SEARCH_LINKS_ID])


# --- Adjustment sets and effects --------------------------------------------------------------


def _adjustment_row(graph: CausalGraph, node: Node, exposure: str,
                    log: list[LogRow]) -> dict[str, object]:
    """One exposure's adjustment set under `graph`, as a row of its table; one that allows an
    estimate is added to the run `log` too."""
    row = {"graph": graph.version, "node": node.name, "exposure": exposure, "held_fixed": "",
           "held_fixed_nodes": "", "minimal_held_fixed": "", "same_node_columns_left_out": "",
           "reaches_target": False, "why_not_estimated": "", "notes": ""}
    try:
        found = adjustment_set(graph, node.name, exposure)
    except Refused as refusal:
        row["why_not_estimated"] = str(refusal)
        return row
    row.update({"held_fixed": ", ".join(found.columns),
                "held_fixed_nodes": ", ".join(found.nodes),
                "minimal_held_fixed": ", ".join(found.minimal_columns),
                "same_node_columns_left_out": ", ".join(found.same_node_columns_left_out),
                "reaches_target": found.reaches_target,
                "notes": " ".join(found.notes)})
    if found.why_not_estimable is not None:
        row["why_not_estimated"] = found.why_not_estimable
    else:
        log_adjustment_set(log, graph, found, ADJUSTMENT_SETS_ID)
    return row


def _targets_estimated(inputs: StepInputs, target: str, built: _Units,
                       rows: np.ndarray) -> list[str]:
    """The Targets this piece estimates: its own, and for the first Target's piece, "reached
    the end" too, where the rows hold Units that reached it and Units that didn't."""
    targets = [target]
    reached = built.table[REACHED_THE_END].to_numpy()[rows]
    if _is_first_target(inputs, target) and 0 < reached.sum() < len(reached):
        targets.append(REACHED_THE_END)
    return targets


def _contradicted_caption(earlier: dict[str, StepResult]) -> str:
    """The caption's sentence on each graph the check found the data contradict, whose
    estimates rest on a graph the data disagree with; "" for none, or where no check ran."""
    contradicted = sorted(set(_contradicted_pairs_of(earlier)["graph"]))
    if not contradicted:
        return ""
    return (f" The data contradict {', '.join(contradicted)} (see its check), so its "
            "estimates rest on a graph the data disagree with.")


def _contradicted_pairs_of(earlier: dict[str, StepResult]) -> pd.DataFrame:
    """The rows of the checks' table whose two Nodes the data show related against their graph;
    no rows for none, or where no check ran."""
    checks = []
    if "graph_checks" in earlier:
        checks = [artifact.data for artifact in earlier["graph_checks"].artifacts
                  if artifact.id == GRAPH_CHECKS_ID]
    if not checks:
        return pd.DataFrame(columns=["graph", "first_node", "second_node"])
    return checks[0][checks[0]["contradicted"].astype(bool)]


# --- Where the data and a graph disagree ------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _Disagreement:
    """One thing the data show against a graph, beside one exposure's estimate `effect`.

    - `node`: the Node in question, and `columns` its columns a sentence names;
    - `observed`: what the graph draws and what the data show, a whole sentence;
    - `question`: the one question it asks;
    - `why_not_held`: why no second estimate holds the columns fixed, a whole sentence, or ""
      where the timing allows one;
    - `not_usable`: that no estimate can be relied on until the user answers, and for how many
      Units the times say so, a whole sentence, or "" where the graph's can be used;
    - `what_to_draw`: what the user would draw for each answer, "" where the question says it.
    """

    graph: CausalGraph
    effect: NodeEffect
    node: str
    columns: list[str]
    observed: str
    question: str
    why_not_held: str
    not_usable: str = ""
    what_to_draw: str = ""


@dataclass(frozen=True, kw_only=True)
class _TimesAgainst:
    """How many Units' times run against the Node `first` being drawn before `second`, of those
    with a time at both."""

    first: str
    second: str
    units_against: int
    units_with_both: int


def _add_graph_questions(result: StepResult, inputs: StepInputs, graphs: list[CausalGraph],
                         targets: list[str], built: _Units, rows: np.ndarray,
                         effects: list[NodeEffect],
                         dependences: list[EffectDependence]) -> None:
    """Add to `result` a table for each of `targets` of what the data ask of each of `graphs`:
    each disagreement beside each exposure's every-Unit estimate among `effects`, which stays as
    it is, and the estimate that also holds the columns in question fixed."""
    contradicted = _contradicted_pairs_of(inputs.earlier)
    node_times = built.node_times[rows]
    graph_named = {graph.version: graph for graph in graphs}
    level = intervals.confidence_of(inputs.run_file)
    disagreements = []
    for effect in effects:
        if effect.segment == EVERY_UNIT and not effect.why_not_estimated:
            disagreements += _disagreements_beside(effect, graph_named[effect.graph], built,
                                                   node_times, contradicted, dependences, level)
    second_estimates = _estimates_with_columns(disagreements, inputs, targets, built, rows)
    question_rows = [_question_row(each, second, level)
                     for each, second in zip(disagreements, second_estimates)]
    caption = ("Questions about each graph: one row for each place where the two "
               "disagree, beside each exposure's estimate it bears on. The graph's own "
               "estimate comes first (estimate, low, high). The columns ending _with_column "
               "give the estimate that also holds the column in question fixed, where the "
               "times allow it, and note says why there is none. The result depends on the "
               "answer (depends_on_answer) where the second estimate is outside the first's "
               "interval. "
               "The second estimate has no p-value and no Test ledger entry: it is there to be "
               "read beside the first. beside_estimate says which to use until the question is "
               "answered. A graph with no row can still be contradicted: a link between two "
               "Nodes that are neither the Target's nor an estimated exposure's gets no row, "
               "and the graph checks' own table lists it.")
    for target in targets:
        result.artifacts.append(ArtifactData(
            id=artifact_id_of(GRAPH_QUESTIONS_ID, target), kind="table",
            title=f"Questions about each graph, for {target}", caption=caption,
            n=int(rows.sum()),
            data=pd.DataFrame([row for row, each in zip(question_rows, disagreements)
                               if each.effect.target == target],
                              columns=GRAPH_QUESTION_COLUMNS)))
    for each, second, row in zip(disagreements, second_estimates, question_rows, strict=True):
        table_id = artifact_id_of(GRAPH_QUESTIONS_ID, each.effect.target)
        log_graph_question(result.log_rows, each.effect, each.columns, row, second,
                           each.observed, table_id)
    made = [each for each in second_estimates
            if each is not None and not each.why_not_estimated]
    sizes = _effects_sizes_of(made, built)
    result.sizes["effects_fits"] += sizes["effects_fits"]
    result.sizes["a"] = max(result.sizes["a"], sizes["a"])


def _disagreements_beside(effect: NodeEffect, graph: CausalGraph, built: _Units,
                          node_times: pd.DataFrame, contradicted: pd.DataFrame,
                          dependences: list[EffectDependence],
                          level: float) -> list[_Disagreement]:
    """What the data show against `graph` that bears on `effect`, one for each Node or modifier
    in question: times that run against an arrow, a relation with no arrow, then a modifier with
    no path to the Target. Where one leaves the estimate unusable, each says so."""
    found: dict[str, _Disagreement] = {}
    for node in graph.nodes[:-1]:
        if node.name == effect.node:
            each = _exposure_disagreement(effect, graph, built, contradicted, level)
        else:
            each = _node_disagreement(effect, graph, node, built, node_times, contradicted,
                                      level)
        if each is not None:
            found[node.name] = each
    modifiers = [_modifier_disagreement(effect, graph, node_times, each, level)
                 for each in dependences
                 if _is_find_without_path(each, effect, graph)
                 and each.modifier_node not in found]
    disagreements = [*found.values(), *modifiers]
    not_usable = [each.not_usable for each in disagreements if each.not_usable]
    if not not_usable:
        return disagreements
    return [replace(each, not_usable=each.not_usable or not_usable[0])
            for each in disagreements]


def _exposure_disagreement(effect: NodeEffect, graph: CausalGraph, built: _Units,
                           contradicted: pd.DataFrame, level: float) -> _Disagreement | None:
    """What the data show against the exposure's own arrow to the Target, or against there being
    none; None for nothing."""
    target_node = graph.nodes[-1].name
    against = _times_against_target(graph, built, effect.node)
    if against is not None:
        observed, question = _against_text(graph, against), TIMES_AGAINST_ARROW
    else:
        link = _contradiction_of(contradicted, graph.version, effect.node, target_node)
        if effect.target == REACHED_THE_END or link is None:
            return None
        observed = _no_arrow_text(graph, effect.node, [effect.exposure], target_node, link,
                                  level)
        question = ARROW_MISSING
    return _Disagreement(
        graph=graph, effect=effect, node=effect.node, columns=[effect.exposure],
        observed=observed, question=question,
        not_usable=_not_usable_text(graph, [effect.exposure], against),
        why_not_held=(f"The arrow in question is {column_text(graph, effect.exposure)}'s own, "
                      "so there is no other column to hold fixed."))


def _node_disagreement(effect: NodeEffect, graph: CausalGraph, node: Node, built: _Units,
                       node_times: pd.DataFrame, contradicted: pd.DataFrame,
                       level: float) -> _Disagreement | None:
    """What the data show against how `graph` draws `node`, another Node than the exposure's,
    to the exposure's or the Target's; None for nothing."""
    columns = [column for column in built.node_columns.get(node.name, [])
               if column in columns_of(node)]
    if not columns:
        return None
    why_unsettled = _why_unsettled(graph, node_times, node.name, columns, effect)
    against_target = _times_against_target(graph, built, node.name)
    against = _times_against(graph, node_times, node.name, effect.node) or against_target
    may_follow_target = against_target is not None
    not_usable = _not_usable_text(graph, columns, against)
    if against is not None:
        observed, question = _against_text(graph, against), TIMES_AGAINST_ARROW
    else:
        target_node = graph.nodes[-1].name
        others = [effect.node]
        if effect.target != REACHED_THE_END:
            others.append(target_node)
        links = {other: _contradiction_of(contradicted, graph.version, node.name, other)
                 for other in others}
        related = {other: link for other, link in links.items() if link is not None}
        if not related:
            return None
        other = next(iter(related))
        observed = _no_arrow_text(graph, node.name, columns, other, related[other], level)
        question = ARROW_MISSING
        if set(columns) <= set(effect.adjustment):
            not_usable = _held_though_later_text(graph, node_times, node.name, columns, effect)
        if (other == effect.node and why_unsettled
                and not comes_before(graph, effect.node, node.name)):
            question = (f"Did {column_text(graph, effect.exposure)} change "
                        f"{_columns_text(graph, columns)}?")
    return _Disagreement(graph=graph, effect=effect, node=node.name, columns=columns,
                         observed=observed, question=question, not_usable=not_usable,
                         why_not_held=_why_not_held(graph, columns, effect, why_unsettled,
                                                    may_follow_target=may_follow_target))


def _is_find_without_path(dependence: EffectDependence, effect: NodeEffect,
                          graph: CausalGraph) -> bool:
    """Whether `dependence` is a find on `effect`, not listed with a stronger one, whose
    modifier is at another Node with no path to the Target but through the exposure's."""
    return (dependence.is_found and not dependence.listed_with
            and (dependence.graph, dependence.node, dependence.exposure, dependence.target)
            == (effect.graph, effect.node, effect.exposure, effect.target)
            and dependence.modifier_node != effect.node
            and not reaches_target_without(graph, dependence.modifier_node, effect.node))


def _modifier_disagreement(effect: NodeEffect, graph: CausalGraph, node_times: pd.DataFrame,
                           dependence: EffectDependence, level: float) -> _Disagreement:
    """The disagreement of a find whose modifier has no path to the Target of its own: the one
    place that asks about it, with what to draw for each answer."""
    modifier = column_text(graph, dependence.modifier)
    why_unsettled = _why_unsettled(graph, node_times, dependence.modifier_node,
                               [dependence.modifier], effect)
    through = ""
    if comes_before(graph, dependence.modifier_node, graph.nodes[-1].name):
        through = f' but through "{effect.node}"'
    first, second = dependence.compared
    difference = difference_text(dependence.difference, dependence.interval, level=level,
                                 units=dependence.units)
    return _Disagreement(
        graph=graph, effect=effect, node=dependence.modifier_node,
        columns=[dependence.modifier],
        observed=(f"The change in {effect.target} with {column_text(graph, effect.exposure)} "
                  f"was found to differ by {modifier}: the change with {first} minus the "
                  f"change with {second} is {difference}. But {graph.version} draws no path "
                  f'from "{dependence.modifier_node}" to the Target{through}.'),
        question=f"Does {modifier} act on {effect.target}, or go with something that does?",
        what_to_draw=(f'If it acts on {effect.target} itself, draw an arrow from '
                      f'"{dependence.modifier_node}" to "{graph.nodes[-1].name}" in the next '
                      "version of the graph. If it goes with something else that does, add "
                      "that as a Node, even one that can't be measured."),
        why_not_held=_why_not_held(graph, [dependence.modifier], effect, why_unsettled))


def _contradiction_of(contradicted: pd.DataFrame, version: str, first: str,
                      second: str) -> dict[str, object] | None:
    """The row of the check that found the Nodes `first` and `second` related against
    `version`; None where it didn't."""
    under = contradicted[contradicted["graph"] == version]
    for row in under.to_dict("records"):
        if {row["first_node"], row["second_node"]} == {first, second}:
            return row
    return None


def _columns_text(graph: CausalGraph, columns: list[str]) -> str:
    """`columns` as a sentence about `graph` lists them."""
    return joined_as_list([column_text(graph, column) for column in columns])


def _no_arrow_text(graph: CausalGraph, first: str, columns: list[str], second: str,
                   link: dict[str, object], level: float) -> str:
    """The sentence on two Nodes the check found related with no arrow between them, `columns`
    the first's, with how strong the check's row `link` found it."""
    strength, low, high = texts_at_one_precision(link["strength"], link["low"], link["high"])
    return (f'{graph.version} draws no arrow between "{first}" '
            f'({_columns_text(graph, columns)}) and "{second}", but the two stay related in '
            f"the Validation part: strength {strength} on a scale from 0 to 1 "
            f"({intervals.level_text(level)} interval {low} to {high}).")


def _runs_against(units_against: int, units_with_both: int) -> bool:
    """Whether enough Units' times run against an arrow to ask about it."""
    return units_against > SHARE_AGAINST_WARNED * units_with_both


def _against_text(graph: CausalGraph, against: _TimesAgainst) -> str:
    """The sentence on times that run against how `graph` orders two Nodes."""
    return (f'{graph.version} draws "{against.first}" before "{against.second}", but the times '
            f"run the other way for {number_text(against.units_against)} of the "
            f"{number_text(against.units_with_both)} Units with both.")


def _not_usable_text(graph: CausalGraph, columns: list[str],
                     against: _TimesAgainst | None) -> str:
    """That neither estimate can be relied on while the times run `against` an arrow, "" where
    they don't."""
    if against is None:
        return ""
    return _neither_text(graph, columns, (
        f"the times run against the arrow for {number_text(against.units_against)} of the "
        f"{number_text(against.units_with_both)} Units with both times"))


def _neither_text(graph: CausalGraph, columns: list[str], why: str) -> str:
    """That neither estimate can be relied on until the question about `columns` is answered,
    and `why`."""
    return (f"Until you answer the question about {_columns_text(graph, columns)}, neither "
            f"{graph.version}'s estimate nor a second one can be relied on: {why}.")


def _held_though_later_text(graph: CausalGraph, node_times: pd.DataFrame, node: str,
                            columns: list[str], effect: NodeEffect) -> str:
    """That neither estimate can be relied on where the graph's holds `columns` fixed and the
    times put them after the exposure, which leaves out what goes through them; else ""."""
    timed = units_by_order(node_times, node, effect.node)
    if timed is None or not _runs_against(timed[1], timed[2]):
        return ""
    named = _columns_text(graph, columns)
    came_after = _came_after_text(graph, columns, effect, timed)
    return _neither_text(graph, columns, f"the first holds {named} fixed, and {came_after}")


def _came_after_text(graph: CausalGraph, columns: list[str], effect: NodeEffect,
                     timed: tuple[int, int, int]) -> str:
    """For how many Units the times, counted by `units_by_order`, put `columns` after the
    exposure."""
    return (f"{_columns_text(graph, columns)} came after {column_text(graph, effect.exposure)} "
            f"for {number_text(timed[1])} of the {number_text(timed[2])} Units with both times")


def _times_against(graph: CausalGraph, node_times: pd.DataFrame, node: str,
                   exposure_node: str) -> _TimesAgainst | None:
    """The times that run against the graph's path between `node` and the exposure's Node,
    whichever way it is drawn; None where none is drawn or the times allow it."""
    for first, second in ((node, exposure_node), (exposure_node, node)):
        if comes_before(graph, first, second):
            timed = units_by_order(node_times, first, second)
            if timed is None or not _runs_against(timed[1], timed[2]):
                return None
            return _TimesAgainst(first=first, second=second, units_against=timed[1],
                                 units_with_both=timed[2])
    return None


def _times_against_target(graph: CausalGraph, built: _Units, node: str) -> _TimesAgainst | None:
    """The times that run against the graph's arrow from `node` to the Target's Node, as the
    Unit table's check of each arrow counted them; None where none is drawn or the times allow
    it. `node_times` can't say: it leaves the Target's times out."""
    target_node = graph.nodes[-1].name
    if (node, target_node) not in [tuple(edge) for edge in graph.edges]:
        return None
    (orders,) = [artifact.data for artifact in built.unit_table.artifacts
                 if artifact.id == EDGES_ARTIFACT_ID]
    checked = orders[(orders["from"] == node) & (orders["to"] == target_node)]
    against = int(checked["Units at 'to' first, beyond the leeway"].sum())
    with_both = int(checked["Units with a time at both"].sum())
    if not _runs_against(against, with_both):
        return None
    return _TimesAgainst(first=node, second=target_node, units_against=against,
                         units_with_both=with_both)


def _why_unsettled(graph: CausalGraph, node_times: pd.DataFrame, node: str,
                   columns: list[str], effect: NodeEffect) -> str:
    """Why `columns`, at `node`, may have come after the exposure, by the graph or by the times;
    "" where they were settled before it."""
    exposure = column_text(graph, effect.exposure)
    named = _columns_text(graph, columns)
    if comes_before(graph, effect.node, node):
        return f"{graph.version} draws {named} after {exposure}"
    is_drawn_before = comes_before(graph, node, effect.node)
    timed = units_by_order(node_times, node, effect.node)
    if timed is None:
        return ("" if is_drawn_before
                else f"no times say whether {named} came before {exposure} or after")
    if _runs_against(timed[1], timed[2]):
        return _came_after_text(graph, columns, effect, timed)
    if is_drawn_before or not _runs_against(timed[2] - timed[0], timed[2]):
        return ""
    return (f"the times show {named} before {exposure} for {number_text(timed[0])} of the "
            f"{number_text(timed[2])} Units with both times, and don't say for the rest")


def _why_not_held(graph: CausalGraph, columns: list[str], effect: NodeEffect,
                  why_unsettled: str, *, may_follow_target: bool = False) -> str:
    """Why no second estimate holds `columns` fixed: the exposure may have changed them
    (`why_unsettled`, from `_why_unsettled`), so may the Target, or the graph's own
    estimate holds them already; "" where one can."""
    named = _columns_text(graph, columns)
    is_held = set(columns) <= set(effect.adjustment)
    changed_by, why = "", ""
    if why_unsettled:
        changed_by, why = column_text(graph, effect.exposure), why_unsettled
    elif may_follow_target:
        changed_by = effect.target
        why = f"the times put {named} after the Target for some Units"
    if why:
        note = (f"No second estimate holds {named} fixed, since {why}, so {changed_by} may "
                "have changed it.")
        if is_held:
            effect_of_it = f"leaves out the part of the change that goes through {named}"
            if not why_unsettled:
                effect_of_it = "can be biased"
            note += (f" The graph's estimate does hold {named} fixed, so if {changed_by} "
                     f"changed it, the estimate {effect_of_it}.")
        return note
    if is_held:
        return (f"The graph's estimate already holds {named} fixed, so a second one that does "
                "would be the same.")
    return ""


def _estimates_with_columns(disagreements: list[_Disagreement], inputs: StepInputs,
                            targets: list[str], built: _Units, rows: np.ndarray
                            ) -> list[NodeEffect | None]:
    """For each of `disagreements`, the estimate its graph would give were an arrow drawn from
    the Node in question to the Target's, which holds that Node's columns fixed too, over the
    same step of the exposure; None where the timing rules it out. No graph is written or
    changed."""
    if all(each.why_not_held for each in disagreements):
        return [None] * len(disagreements)
    table = _rows_table_of(built, targets, rows, [])
    objective = inputs.run_file["objective"]
    estimates = []
    for each in disagreements:
        if each.why_not_held:
            estimates.append(None)
            continue
        effect = each.effect
        contrasts = {}
        if not math.isnan(effect.contrast_values[0]):
            contrasts = {(effect.graph, effect.node, effect.exposure, effect.target):
                         effect.contrast_values}
        (estimate,) = node_effects_of(
            table, [_graph_with_arrow(each)], targets=[effect.target],
            day_columns=built.day_columns, dropped_out_share=built.unit_table.dropped_out_share,
            has_unmatched_units=built.unit_table.has_unmatched_units, segments={},
            level=intervals.confidence_of(inputs.run_file), earlier_contrasts=contrasts,
            units_of=target_units_of(objective), better_of=_better_of(objective),
            spread_by_of=built.spread_by)
        estimates.append(estimate)
    return estimates


def _graph_with_arrow(disagreement: _Disagreement) -> CausalGraph:
    """The graph as it would be with an arrow from the Node in question to the Target's Node,
    and the one exposure: read for one estimate, never written."""
    graph, effect = disagreement.graph, disagreement.effect
    nodes = []
    for node in graph.nodes:
        exposures = [effect.exposure] if node.name == effect.node else []
        nodes.append(replace(node, exposures=exposures))
    arrow = (disagreement.node, graph.nodes[-1].name)
    edges = [edge for edge in graph.edges if tuple(edge) != arrow]
    return replace(graph, nodes=nodes, edges=[*edges, arrow])


def _question_row(disagreement: _Disagreement, second: NodeEffect | None,
                  level: float) -> dict[str, object]:
    """One disagreement as a row of its Target's table: the question, the graph's estimate, the
    one that also holds the columns in question, and all of it in words."""
    effect = disagreement.effect
    note = why_none = disagreement.why_not_held
    estimate, interval, held_fixed = math.nan, (math.nan, math.nan), ""
    depends = False
    if second is not None and second.why_not_estimated:
        note = f"No second estimate could be made: {second.why_not_estimated}"
        why_none = ("No second estimate could be made: the note in this question's table says "
                    "why.")
    elif second is not None:
        estimate, interval = second.estimate, second.interval
        held_fixed = ", ".join(second.adjustment)
        depends = (not effect.interval[0] <= estimate <= effect.interval[1]
                   or _compares_other_levels(effect, second))
    beside = _beside_estimate_text(disagreement, second, depends, level)
    return {"graph": effect.graph, "exposure": effect.exposure, "node": disagreement.node,
            "column": ", ".join(disagreement.columns), "question": disagreement.question,
            "sentence": _question_sentence(disagreement, why_none, beside, level),
            "beside_estimate": beside, "estimate": effect.estimate,
            "low": effect.interval[0], "high": effect.interval[1],
            "estimate_with_column": estimate, "low_with_column": interval[0],
            "high_with_column": interval[1], "held_fixed_with_column": held_fixed,
            "depends_on_answer": depends, "note": note}


def _compares_other_levels(effect: NodeEffect, second: NodeEffect) -> bool:
    """Whether the two estimates of a category exposure each compare another two levels."""
    return math.isnan(effect.contrast_values[0]) and second.contrast != effect.contrast


def _question_sentence(disagreement: _Disagreement, why_none: str, beside: str,
                       level: float) -> str:
    """What a Report says of a disagreement: what the data show, the question, the graph's
    estimate, `why_none` where no second was made, then `beside`, which the Report also says
    beside the estimate itself."""
    graph, effect = disagreement.graph, disagreement.effect
    exposure = column_text(graph, effect.exposure)
    change = (f"on the Training and Validation parts, the change in {effect.target} with "
              f"{exposure} ({effect.contrast}) is {_amount_text(effect, level)}")
    sentences = [disagreement.observed, disagreement.question, disagreement.what_to_draw,
                 graph_conditional_sentence(change)]
    if not effect.reaches_target:
        sentences.append("That figure only checks the graph, which draws no path from "
                         f"{exposure} to the Target and so says it should stay near 0.")
    return " ".join(each for each in [*sentences, why_none, beside] if each)


def _beside_estimate_text(disagreement: _Disagreement, second: NodeEffect | None,
                          depends: bool, level: float) -> str:
    """The second estimate, where one was made, with how far it is from the graph's, then the
    one rule on which to use until the user answers: the graph's, with the other beside it,
    unless the times leave neither usable."""
    graph, effect = disagreement.graph, disagreement.effect
    if second is None or second.why_not_estimated:
        return disagreement.not_usable or (
            f"Until you answer, use {graph.version}'s estimate, and give the question beside "
            "it.")
    added = _columns_text(graph, [column for column in second.adjustment
                                  if column not in effect.adjustment])
    held_already = ""
    if effect.adjustment:
        held_already = f" as well as {_columns_text(graph, effect.adjustment)}"
    compares_others = _compares_other_levels(effect, second)
    levels = f" ({second.contrast})" if compares_others else ""
    if compares_others:
        apart = "The second estimate compares other levels"
    else:
        side = "outside" if depends else "inside"
        apart = (f"The second estimate is {_how_far_text(effect, second)} the first, {side} "
                 "the first's interval")
    if depends:
        apart += ", so the result depends on the answer."
    else:
        apart += ". Each is one figure for every Unit: groups of Units can still differ."
    rule = disagreement.not_usable or (f"Until you answer, use {graph.version}'s estimate, the "
                                       "first, and give the second beside it.")
    return (f"With {added} held fixed{held_already}, the change{levels} is "
            f"{_amount_text(second, level)}. {apart} {rule}")


def _how_far_text(effect: NodeEffect, second: NodeEffect) -> str:
    """How far the `second` estimate is from `effect`'s, to the decimals the first is written
    with: "0.46 below", or "less than 0.01 from"."""
    decimals = decimals_for(effect.interval)
    units = f" {effect.units}" if effect.units else ""
    apart = second.estimate - effect.estimate
    smallest = 10.0 ** -decimals
    if abs(apart) < smallest:
        return f"less than {number_text(smallest, decimals=decimals)}{units} from"
    direction = "above" if apart > 0 else "below"
    return f"{number_text(abs(apart), decimals=decimals)}{units} {direction}"


def _amount_text(effect: NodeEffect, level: float) -> str:
    """`effect`'s estimate with its interval at confidence `level` and its n, as its claim
    writes them."""
    return estimate_text(effect.estimate, effect.interval, n=effect.n, level=level,
                         units=effect.units, days=effect.days,
                         clustered_by=effect.clustered_by)


# --- The estimates and their claims -----------------------------------------------------------


def _segment_columns_of(earlier: dict[str, StepResult]) -> list[str]:
    """The Grouping and Period columns the decided Run plan names, whose levels are the named
    Segments."""
    change = earlier["run_plan_proposal"].proposals[0].change
    return [*change["grouping_columns"], *change["period_columns"]]


def _segments_of(table: pd.DataFrame, columns: list[str]
                 ) -> tuple[dict[str, np.ndarray], dict[str, str]]:
    """Each level of each of `columns` the Unit table holds, as a named Segment: each name,
    such as "site = north", with its rows, and each name with its column."""
    segments = {}
    column_of_segment = {}
    for column in columns:
        if column not in table.columns:
            continue
        values = table[column]
        for level in sorted(values.dropna().unique().tolist(), key=str):
            name = f"{column} = {level}"
            segments[name] = (values == level).to_numpy()
            column_of_segment[name] = column
    return segments, column_of_segment


def _segments_caption(table: pd.DataFrame, columns: list[str]) -> str:
    """The caption's sentence on each Grouping or Period column no Node holds, which makes no
    Segment."""
    absent = [column for column in columns if column not in table.columns]
    if not absent:
        return ""
    return (f" {', '.join(absent)} isn't a column of any Node, so it makes no Segment here: "
            "attach it to a Node to estimate within its levels.")


def _effects_of(built: _Units, graphs: list[CausalGraph], targets: list[str],
                rows: np.ndarray, segment_columns: list[str], objective: dict[str, object],
                level: float,
                earlier_contrasts: dict[tuple[str, str, str, str], Contrast]
                | None = None) -> list[NodeEffect]:
    """Every exposure's effect on each of `targets` under each of `graphs`, on the Units
    `rows` marks, for every Unit and each level of `segment_columns`, in the units
    and with the direction that is better the Run file's `objective` names for each Target,
    at confidence `level`, over `earlier_contrasts` where given (as
    `effects_models.node_effects_of` reads them)."""
    table = _rows_table_of(built, targets, rows, segment_columns)
    segments, column_of_segment = _segments_of(table, segment_columns)
    effects = node_effects_of(table, graphs, targets=targets, day_columns=built.day_columns,
                              dropped_out_share=built.unit_table.dropped_out_share,
                              has_unmatched_units=built.unit_table.has_unmatched_units,
                              segments=segments, column_of_segment=column_of_segment,
                              level=level, earlier_contrasts=earlier_contrasts,
                              units_of=target_units_of(objective),
                              better_of=_better_of(objective), spread_by_of=built.spread_by)
    unreached = table[table[REACHED_THE_END].to_numpy() == 0]
    compared = "the Units that did and the Units that didn't can't be compared on it."
    if built.unit_table.has_unmatched_units:
        compared = ("the Units that did can't be compared on it with the rest. The rest "
                    f"{without_end_text(True)}.")
    return [_with_reached_note(effect, unreached, graphs, compared) for effect in effects]


def _rows_table_of(built: _Units, targets: list[str], rows: np.ndarray,
                   segment_columns: list[str]) -> pd.DataFrame:
    """The Units `rows` marks, numbered from zero, with the columns a model of `targets`
    reads: each model takes rows from this copy, so the other Targets are left out of it."""
    needed = {*built.unit_table.graph_names, *built.day_columns.values(),
              *targets, REACHED_THE_END, *segment_columns, *built.spread_by.values()}
    columns = {name: series.array[rows] for name, series in built.table.items()
               if name in needed}
    return pd.DataFrame(columns, copy=False)


def _better_of(objective: dict[str, object]) -> dict[str, str]:
    """The direction that is better ("higher" or "lower") the Objective names for each Target
    that names one, such as {"delivery_days": "lower"}; a Target that names none is left
    out."""
    return {str(entry["target"]): str(entry["better"]) for entry in objective["targets"]
            if "better" in entry}


def _with_reached_note(effect: NodeEffect, unreached: pd.DataFrame,
                       graphs: list[CausalGraph], compared: str) -> NodeEffect:
    """`effect`, where it is on "reached the end" and couldn't be estimated because a column
    its model needs has a value only for Units that reached the end, saying so in place of
    the model's own refusal, and ending with `compared`, which Units can't be compared. A
    Segment the graph rules out keeps the graph's reason."""
    if (effect.target != REACHED_THE_END or not effect.why_not_estimated
            or effect.is_ruled_out_by_graph):
        return effect
    graph = {graph.version: graph for graph in graphs}[effect.graph]
    try:
        found = adjustment_set(graph, effect.node, effect.exposure)
    except Refused:
        return effect
    missing = [column for column in [effect.exposure, *found.columns]
               if column in unreached.columns and unreached[column].isna().all()]
    if not missing:
        return effect
    return replace(effect, why_not_estimated=(
        f"{', '.join(missing)} has a value only for Units that reached the end, so "
        f"{compared}"))


def _effects_table_of(effects: list[NodeEffect]) -> pd.DataFrame:
    """`effects_models.effects_table_of`, with each effect's model, its contrast's two ends or,
    for a category exposure, the level it is of and the one that is compared with, its claim
    and the sentences a Report shows after it."""
    table = effects_table_of(effects)
    table["model"] = [effect.model for effect in effects]
    table["contrast_low"] = [effect.contrast_values[0] for effect in effects]
    table["contrast_high"] = [effect.contrast_values[1] for effect in effects]
    levels = [effect.levels_compared or ("", "") for effect in effects]
    table["contrast_level"] = [level for level, _ in levels]
    table["contrast_reference"] = [reference for _, reference in levels]
    table["claim"] = [_claim_text(effect) for effect in effects]
    table["sentences"] = [_effect_notes(effect) for effect in effects]
    return table


def _effect_notes(effect: NodeEffect) -> str:
    """The notes after an estimate; the Claim carries the Test ledger link for its p-values."""
    if json_number_of(effect.p_value) is not None:
        return " ".join(effect.sentences[1:])
    return " ".join(effect.sentences)


def _claim_of(effect: NodeEffect, artifact_id: str, after: str) -> Claim:
    """An estimated effect's claim, inside "If the drawn graph is right and complete, …",
    naming its graph, with `after`, a sentence that follows it, where given. Where the graph
    draws no path from the Node to the Target, the claim is a check of the graph, and gives
    its number in its text only, not as an effect."""
    text = _claim_text(effect)
    if after:
        text = f"{text} {after}"
    if not effect.reaches_target:
        # A check of the graph: its number, in the claim's text, should stay near 0, and is
        # not an effect, so the claim gives none.
        return Claim(text=text, n=effect.n, primary=False, citations=[artifact_id],
                     target=effect.target, guide_entries=_guide_entries_of(effect))
    return Claim(text=text, n=effect.n, primary=False, citations=[artifact_id],
                 target=effect.target, estimate=effect.estimate, interval=effect.interval,
                 effect_in_units=effect.estimate, units=_claim_units_of(effect),
                 guide_entries=_guide_entries_of(effect),
                 ledger_id=_effect_ledger_id(effect, artifact_id))


def _guide_entries_of(effect: NodeEffect) -> list[str]:
    """The Statistics guide entries an effect's claim links: a category exposure's link the
    comparison with the best level in place of the percentile contrast."""
    if effect.comparison is None:
        return list(EFFECT_GUIDE_ENTRIES)
    return [BEST_LEVEL_ENTRY if entry == "percentile-contrast" else entry
            for entry in EFFECT_GUIDE_ENTRIES]


def _effect_ledger_id(effect: NodeEffect, artifact_id: str) -> str | None:
    """The row behind a tested effect, named by the columns identifying its estimate."""
    if json_number_of(effect.p_value) is None:
        return None
    return ledger_id_of(artifact_id, _effect_ledger_note(effect))


def _effect_ledger_note(effect: NodeEffect) -> str:
    """Identify an estimate within its Target's table by graph, Node, exposure and Segment."""
    return ledger_note_of(effect.graph, effect.node, effect.exposure, effect.segment)


def _claim_text(effect: NodeEffect | EffectDependence) -> str:
    """An effect's or a dependence's claim as its table and its Claim give it:
    `effects_models`' sentence, then which Causal graph it is drawn under, since an effects run
    sets several side by side."""
    return f"{effect.claim} The drawn graph is {effect.graph}."


def _claim_units_of(effect: NodeEffect | EffectDependence) -> str:
    """The units a claim's effect is given in: the effect's own (percentage points for a
    yes/no Target, or the units the Run file names), else the Target's units, named by the
    Target."""
    if effect.units != "":
        return effect.units
    return f"units of {effect.target}"


def _effect_ledger_entry(effect: NodeEffect, artifact_id: str, part: str) -> LedgerEntry:
    """An estimated effect's Test ledger entry, in its Target's family, adjusted by
    Benjamini-Hochberg; its note says where it is a check of the graph."""
    note = _effect_ledger_note(effect)
    if not effect.reaches_target:
        note += ", a check of the graph"
    return LedgerEntry(method=f"total-effect model ({effect.model}){part}",
                       family="exploratory", shown=True, target=effect.target,
                       columns=[effect.exposure, *effect.adjustment], n=effect.n,
                       estimate=effect.estimate, interval=effect.interval,
                       p_value=json_number_of(effect.p_value),
                       adjusted_p_value=json_number_of(effect.adjusted_p_value),
                       artifact_id=artifact_id, note=note)


def _earlier_estimates_of(earlier: dict[str, StepResult],
                          targets: list[str]) -> EarlierEstimates:
    """node_effects' every-Unit estimates on `targets`, this piece's, by graph, Node, exposure
    and Target, each row as a dict of its columns; where two rows share a key, the later."""
    found: EarlierEstimates = {}
    ids = [_node_effects_id_of(target) for target in targets]
    for artifact in earlier["node_effects"].artifacts:
        if artifact.id not in ids:
            continue
        table = artifact.data
        for row in table[table["segment"] == EVERY_UNIT].to_dict("records"):
            found[(row["graph"], row["node"], row["exposure"], row["target"])] = row
    return found


def _contrast_in(row: dict[str, object]) -> Contrast:
    """What an estimate of node_effects' table compared: a category's two levels, or the two
    values a number moved between."""
    if row["contrast_level"] != "":
        return row["contrast_level"], row["contrast_reference"]
    return float(row["contrast_low"]), float(row["contrast_high"])


def _earlier_value(earlier: EarlierEstimates, effect: NodeEffect, column: str,
                   missing: float) -> float:
    """`effect`'s value of `column` in node_effects' table, or `missing` where it has
    none (a graph the search found has no earlier estimate)."""
    key = (effect.graph, effect.node, effect.exposure, effect.target)
    if key not in earlier:
        return missing
    return float(earlier[key][column])


def _confirmation_sentence(effect: NodeEffect, earlier: EarlierEstimates,
                           searched: set[str], level: float) -> str:
    """How `effect` reads on the Confirmation part, beside its estimate on the Training and
    Validation parts, over the same contrast, each interval at confidence `level`."""
    if effect.why_not_estimated:
        return effect.why_not_estimated
    here = estimate_text(effect.estimate, effect.interval, n=effect.n, level=level,
                         units=effect.units)
    if effect.graph in searched:
        return (f"Estimated on the Confirmation part only, since the graph search found "
                f"{effect.graph} on the Training and Validation parts: {here}.")
    key = (effect.graph, effect.node, effect.exposure, effect.target)
    if key not in earlier or earlier[key]["note"] != "":
        return (f"Estimated on the Confirmation part: {here}; it has no estimate on the "
                "Training and Validation parts to set beside it.")
    row = earlier[key]
    earlier_interval = (float(row["low"]), float(row["high"]))
    before = estimate_text(float(row["estimate"]), earlier_interval, n=int(row["n"]),
                           level=level, units=effect.units)
    consistency = _consistency_sentence(effect, earlier_interval,
                                        _difference_of(effect, earlier, level), level)
    step = f"over the same step of {effect.exposure}"
    if effect.is_from_events:
        step = "over the same change"
    elif effect.levels_compared is not None:
        step = f"comparing the same two levels of {effect.exposure}"
    return (f"Estimated again on the Confirmation part, {step} as before "
            f"({row['contrast']}, on the Training and Validation "
            f"parts): {here}, against {before} there. {consistency}")


def _consistency_sentence(effect: NodeEffect, earlier_interval: tuple[float, float],
                          difference: tuple[float, tuple[float, float]], level: float) -> str:
    """Whether `effect` is consistent with the earlier estimate on the Confirmation part, from
    `difference`, its estimate there less the earlier one with that difference's interval at
    confidence `level`: consistent where the interval holds 0, within what chance alone gives
    with this many Units in each part. A check of the graph (no drawn path to the Target) says
    whether it shows a measurable change from before, and whether its interval here holds 0, as
    the graph says it should, since its estimate isn't an effect. Where a consistent effect's
    own interval holds 0 and the earlier one doesn't, that the Confirmation part alone can't
    tell it from 0."""
    amount, interval = difference
    consistent = verdict_of(interval) == CONSISTENT
    if not effect.reaches_target:
        differs = differs_text(amount, interval, level=level, units=effect.units)
        return _check_consistency_sentence(effect, consistent, differs)
    sentence = verdict_sentence_of(effect.estimate, amount, interval, level=level,
                                   units=effect.units)
    if (consistent and intervals.holds_zero(effect.interval)
            and not intervals.holds_zero(earlier_interval)):
        sentence += (" Its own interval here holds 0, though, so the Confirmation part alone "
                     "can't tell it from 0.")
    return sentence


def _check_consistency_sentence(effect: NodeEffect, consistent: bool, differs: str) -> str:
    """A check of the graph made again on the Confirmation part: whether it shows a
    measurable change from its estimate on the Training and Validation parts (`differs`
    saying by how much), and whether its interval here holds 0, as the graph says it
    should."""
    change = "a measurable change"
    if consistent:
        change = "no measurable change"
    zero = "leaves out 0, where the graph says it should hold 0"
    if intervals.holds_zero(effect.interval):
        zero = "holds 0, as the graph says it should"
    return (f"As a check of the graph, its estimate here shows {change} from its estimate on "
            f"the Training and Validation parts: {differs}. Its own interval here {zero}.")


def _difference_of(effect: NodeEffect, earlier: EarlierEstimates,
                   level: float) -> tuple[float, tuple[float, float]]:
    """`effect`'s estimate on the Confirmation part less its earlier one, and the interval at
    confidence `level` of that difference (`effects_models.difference_from_earlier_of`); NaN
    where it has no earlier estimate to set beside it."""
    key = (effect.graph, effect.node, effect.exposure, effect.target)
    if effect.why_not_estimated or key not in earlier or earlier[key]["note"] != "":
        return math.nan, (math.nan, math.nan)
    row = earlier[key]
    return difference_from_earlier_of(
        effect.estimate, effect.interval, effect.days, earlier_estimate=float(row["estimate"]),
        earlier_interval=(float(row["low"]), float(row["high"])),
        earlier_days=_clustered_days_of(row), level=level)


def _clustered_days_of(row: dict[str, object]) -> int | None:
    """The days a node_effects row's standard errors were clustered on, or None."""
    if row["standard_error_kind"] != "clustered":
        return None
    return int(row["days"])
