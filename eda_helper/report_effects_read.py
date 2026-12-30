"""What effects' Report reads from the steps' results, gathered once for every part: the
Artifacts, the graphs and Targets read, the effects' and confirmation's tables, the Claims, and
each Causal graph's version.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .artifacts import artifact_id_of
from .effects_models import EVENT_CONTRASTS_TEXT, effects_table_of
from .graph import CausalGraph, has_event_exposure, read_causal_graph
from .records import ArtifactData, Claim, StepInputs
from .report import ReportLinks
from .report_results import claims_of
from .steps_effects import (CONFIRMATION_ID, DEPENDENCE_ID, GRAPH_QUESTIONS_ID,
                            GRAPH_VERSION_STEM, GRAPHS_READ_ID, NODE_EFFECTS_ID)
from .units import NODES_ARTIFACT_ID, REACHED_THE_END, UNITS_WRITTEN_ANOTHER_WAY
from .wording import banned_phrases_in, count_of


# The Nodes' Artifact's column of the Units each Node had, from units.py.
UNITS_COUNTED = "Units with an event counted"


@dataclass(frozen=True, kw_only=True)
class _Read:
    """What the Report reads from the steps' results, gathered once.

    - `artifacts`: every Artifact, by its id;
    - `record`: what `graphs_and_units` read (`record:graphs-read`);
    - `graphs`: each Causal graph the run read, in the Run file's order;
    - `targets`: the Objective's Targets, then "reached the end" where it was estimated;
    - `effects`: every row of node_effects' tables, one under another, each with its
      Artifact's id in `artifact_id`; `confirmation`: the same of confirmation's; `pairs`:
      the same of the pairs asked whether an effect depends on another column; `questions`:
      the same of what the data ask of each graph;
    - `claims`: every claim, keyed by its Test ledger ID where present, and by its Artifact
      and text for older and untested Claims."""

    artifacts: dict[str, ArtifactData]
    record: dict[str, object]
    graphs: list[CausalGraph]
    targets: list[str]
    effects: pd.DataFrame
    confirmation: pd.DataFrame
    pairs: pd.DataFrame
    questions: pd.DataFrame
    claims: dict[str | tuple[str, str], Claim]


def _read_of(inputs: StepInputs, links: ReportLinks) -> _Read:
    """Gather the saved evidence for a Topic."""
    artifacts = links.artifacts
    record = artifacts[GRAPHS_READ_ID].data
    effects = _tables_of(artifacts, NODE_EFFECTS_ID)
    targets = list(record["targets"])
    if REACHED_THE_END in set(effects["target"]):
        targets.append(REACHED_THE_END)
    claims = {}
    for claim in claims_of(inputs):
        claims[(claim.citations[0], claim.text)] = claim
        if claim.ledger_id is not None:
            claims[claim.ledger_id] = claim
    return _Read(artifacts=artifacts, record=record,
                 graphs=[read_causal_graph(inputs.study_folder, version)
                         for version in record["causal_graphs"]],
                 targets=targets, effects=effects,
                 confirmation=_tables_of(artifacts, CONFIRMATION_ID),
                 pairs=_tables_of(artifacts, DEPENDENCE_ID),
                 questions=_tables_of(artifacts, GRAPH_QUESTIONS_ID),
                 claims=claims)


def _tables_of(artifacts: dict[str, ArtifactData], prefix: str) -> pd.DataFrame:
    """Every table Artifact whose id opens with `prefix`, one under another, each row with its
    Artifact's id in `artifact_id`; an empty table with the effects' columns where none has a
    row."""
    tables = [artifact.data.assign(artifact_id=artifact_id)
              for artifact_id, artifact in artifacts.items()
              if artifact_id.startswith(prefix) and len(artifact.data)]
    if not tables:
        return effects_table_of([]).assign(artifact_id="", claim="", sentences="")
    names = {}
    for table in tables:
        names |= dict.fromkeys(table.columns)
    # A column with no value in one table, such as a category's ratio, says nothing of its type.
    return pd.concat([table.dropna(axis="columns", how="all") for table in tables],
                     ignore_index=True).reindex(columns=list(names))


def _event_contrasts_text(read: _Read) -> str:
    """How an exposure made from a Node's events moves, after a space, to follow the words on
    how the others move; "" where no graph the run read names one."""
    if not has_event_exposure(read.graphs):
        return ""
    return f" {EVENT_CONTRASTS_TEXT}"


def _graph_version_id_of(prefix: str, version: str) -> str:
    """The id of an Artifact named for the Causal graph `version`: `prefix`, `DRAWN_GRAPH_ID`
    or `GRAPH_CHECK_ID`, then the version's number, such as "check:causal-graph-1"."""
    return artifact_id_of(prefix, version.removeprefix(f"{GRAPH_VERSION_STEM}-"))


def _keys_are_written_two_ways(read: _Read) -> bool:
    """Whether any two Nodes seem to write the same Units' keys two ways."""
    return UNITS_WRITTEN_ANOTHER_WAY in read.artifacts[NODES_ARTIFACT_ID].data.columns


def _some_units_are_unmatched(read: _Read) -> bool:
    """Whether some Units seem to be at the last Node under another spelling of their key, so
    having no event there doesn't mean that they never reached it."""
    return (_keys_are_written_two_ways(read)
            and bool(read.artifacts[NODES_ARTIFACT_ID].data[UNITS_WRITTEN_ANOTHER_WAY].any()))


def _unmatched_units_seem(read: _Read) -> str:
    """The words that open "2,851 Units seem to be there": how many Units seem to be at the
    last Node under another spelling, with their verb, or "at least" that many where several
    Nodes have some, which may be the same Units."""
    counts = read.artifacts[NODES_ARTIFACT_ID].data[UNITS_WRITTEN_ANOTHER_WAY]
    most = int(counts.max())
    seem = "seems" if most == 1 else "seem"
    at_least = "at least " if (counts > 0).sum() > 1 else ""
    return f"{at_least}{count_of(most, 'Unit')} {seem}"


def _late_starters_text(count: int) -> str:
    """That `count` Units started too late to be followed, with no full stop."""
    return f"{count_of(count, 'Unit')} started too late to be followed for the whole follow-up"


def _rows_dropped_of(read: _Read, links: ReportLinks) -> list[tuple[str, int, int, str]]:
    """The Units left out of the run, for starting too late to follow or for an outcome with no
    time, where there are any; then those with no event counted at the last Node, which no
    estimate on a Target holds: they never reached it or, where keys are written two ways, may
    not have been matched."""
    last = read.graphs[0].nodes[-1].name
    nodes = read.artifacts[NODES_ARTIFACT_ID].data
    reached = int(nodes.loc[nodes["Node"] == last, UNITS_COUNTED].iloc[0])
    step = links.step_titles.get("graphs_and_units", "graphs and units")
    why = f"Units that hadn't reached {last}, the last Node, have no Target value"
    if _some_units_are_unmatched(read):
        why = (f"Units that hadn't reached {last}, the last Node, or weren't matched to it "
               f"because their keys seem to be written another way there, have no Target value")
    units = int(read.record["units"])
    too_late = int(read.record["units_left_out"])
    untimed = int(read.record["units_without_outcome_time"])
    whys = []
    if too_late:
        whys.append(_late_starters_text(too_late))
    if untimed:
        whys.append(f"{count_of(untimed, 'Unit')} whose outcome has no time, as the Units "
                    "section says")
    drops = [(step, units, reached,
              f"{why}; {REACHED_THE_END} is estimated for every Unit left")]
    if whys:
        drops.insert(0, (step, units + too_late + untimed, units,
                         f"left out of every estimate: {'; '.join(whys)}"))
    return drops


def _unit_of(row: dict[str, object]) -> str:
    """The units of an estimate's row, "" where it has none: a table read back from its file
    holds NaN where the units were ""."""
    units = row["units"]
    return units if isinstance(units, str) else ""


def _reason_text(reason: str, artifact_id: str) -> str:
    """A step's reason why an effect wasn't estimated, as the page shows it: as written, or,
    where it holds wording banned outside "If the drawn graph is right" (graph.py's
    refusals may describe the drawn graph in causal words), where to read it instead."""
    if banned_phrases_in(reason, is_effects=True, inside_conditional=False):
        return f"its reason is in {artifact_id}, in the Data packet."
    return reason


def _is_written(text: object) -> bool:
    """Whether `text`, a table's cell read back from its file, holds words: NaN where it was
    ""."""
    return isinstance(text, str) and text != ""


def _written_cells(cells: pd.Series) -> pd.Series:
    """Whether each of `cells`, a table's column read back from its file, holds words, as
    `_is_written` reads one cell."""
    return cells.notna() & cells.astype(str).ne("")
