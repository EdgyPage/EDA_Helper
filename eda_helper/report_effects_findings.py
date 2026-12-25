"""What leads effects' Report: each every-Unit estimate and each dependence found, as the
Principal findings the overview opens with and the Headlines of the Targets' sections.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import report_claims
from .artifacts import artifact_id_of, packet_path_of
from .effects_models import EVERY_UNIT
from .graph import CausalGraph, column_text, comes_before, event_column_named, is_searched
from .paths import PACKET_FOLDER
from .records import ArtifactData
from .report import ReportLinks
from .report_claims import MOST_FINDINGS, HowSure, NumberClaim, Pointer
from .report_effects_dependences import _depends_on_text, _finds_on
from .report_effects_read import (
    _Read, _graph_version_id_of, _is_written, _reason_text, _unit_of, _written_cells,
)
from .report_effects_targets import _every_unit_row, _nearly_alike_warnings_of
from .report_overview import Finding
from .steps_effects import (
    CONSISTENT, DEPENDENCE_CONFIRMATION_ID, DEPENDENCE_ID, GRAPH_CHECK_ID,
)
from .text import texts_at_one_precision

# Why an estimate on the Training and Validation parts wasn't checked on the rows set aside.
WHY_NOT_CHECKED = ("it wasn't estimated again on the Confirmation part, the rows set aside for "
                  "checking")
# Why the figure from the rows set aside is the one to read for a dependence.
PICKED_LIMITATION = ("A dependence picked from many pairs tends to look too large where it was "
                     "picked, so read the figure from the rows set aside.")


def _principal_findings(read: _Read, links: ReportLinks) -> list[Finding]:
    """The overview's Principal findings, the first `MOST_FINDINGS`: each dependence found
    (`_dependences_found`) after the every-Unit estimate it splits, then the other every-Unit
    estimates under the drawn graphs (`_estimates_found`), those made again on the Confirmation
    part first. Each states what that part gave; however few, the overview says so under 1 or 2
    (D44). This is effects' side of the seam where what leads a Report is chosen (D45)."""
    estimates = [estimated.finding for estimated in _estimates_found(read, links)]
    finds = _dependences_found(read, links)
    findings = []
    for split in dict.fromkeys((find.targets, find.measure) for find in finds):
        findings += [finding for finding in [*estimates, *finds]
                     if (finding.targets, finding.measure) == split]
    findings += [estimate for estimate in estimates if estimate not in findings]
    return findings[:MOST_FINDINGS]


@dataclass(frozen=True, kw_only=True)
class _Estimated:
    """An exposure's every-Unit estimate on a Target under a drawn graph: as a Principal
    finding (`finding`), with what the Confirmation part gave where the estimate was made
    again there; and that estimate on the Confirmation part (`again`), the Headline of the
    Target's Confirmation section, None where it wasn't made again."""

    finding: Finding
    again: NumberClaim | None


def _first_on_target(estimates: list[_Estimated], target: str) -> _Estimated | None:
    """The first of `estimates` on `target`, None where none is."""
    for estimated in estimates:
        if estimated.finding.targets == (target,):
            return estimated
    return None


def _estimates_found(read: _Read, links: ReportLinks) -> list[_Estimated]:
    """Each exposure's every-Unit estimate on each Target, under the first drawn graph that
    made it with its interval, as `_Estimated`: those made again on the Confirmation part
    first, then the rest, each in the order of the Targets read, then of node_effects. A
    check of a graph, an estimate under a graph the search found, and one within a Segment
    are left out."""
    drawn = [graph.version for graph in read.graphs if not is_searched(graph)]
    rows = read.effects[(read.effects["segment"] == EVERY_UNIT)
                        & read.effects["graph"].isin(drawn)
                        & read.effects["reaches_target"].astype(bool)
                        & ~_written_cells(read.effects["note"])]
    found = {}
    for row in rows.to_dict("records"):
        key = (row["target"], row["node"], row["exposure"])
        if key not in found and _has_interval(row):
            found[key] = _estimate_of(read, row, links)
    return sorted(found.values(), key=lambda estimated: (
        estimated.again is None, read.targets.index(estimated.finding.targets[0])))


def _has_interval(row: dict[str, object]) -> bool:
    """Whether an estimate's `row` holds an estimate and interval that pass
    `report_claims.check_estimate`, so a finding can state them."""
    return report_claims.is_stateable(float(row["estimate"]),
                                      (float(row["low"]), float(row["high"])))


def _estimate_of(read: _Read, row: dict[str, object], links: ReportLinks) -> _Estimated:
    """The node_effects `row`'s estimate as `_Estimated`, a change, pointing at its own row,
    the figure it states: checked by its estimate made again on the Confirmation part, where
    one was, that estimate pointing at its own result; else not checked."""
    unit = _unit_of(row)
    drawn = {graph.version: graph for graph in read.graphs}[str(row["graph"])]
    pointer = _row_pointer(read.artifacts[str(row["artifact_id"])], row)
    how_sure = report_claims.not_checked(WHY_NOT_CHECKED)
    again = None
    made_again = _every_unit_row(read.confirmation, row)
    if (made_again is not None and _is_written(made_again["verdict"])
            and _has_interval(made_again)):
        number = float(made_again["estimate"])
        interval = (float(made_again["low"]), float(made_again["high"]))
        checked = (report_claims.held if made_again["verdict"] == CONSISTENT
                   else report_claims.did_not_hold)
        how_sure = checked(number, interval)
        again = NumberClaim(what=_estimate_clause_of(row, drawn, "on the Confirmation part"),
                            number=number, interval=interval, unit=unit, level=links.level,
                            pointer=_row_pointer(read.artifacts[str(made_again["artifact_id"])],
                                                 made_again),
                            how_sure=report_claims.measured(number, interval))
    warnings = _nearly_alike_warnings_of(row) + _contradicted_warnings_of(read, row)
    depends_on = _depends_on_text(read, row)
    if depends_on:
        warnings += (depends_on,)
    finding = Finding(
        topic="effect_estimation", evidence=str(row["artifact_id"]),
        targets=(str(row["target"]),), measure=_measure_of(row, drawn), difference=True,
        what=_estimate_clause_of(row, drawn, "on the Training and Validation parts"),
        number=float(row["estimate"]), interval=(float(row["low"]), float(row["high"])),
        unit=unit, level=links.level, pointer=pointer, how_sure=how_sure, warnings=warnings)
    return _Estimated(finding=finding, again=again)


def _measure_of(row: dict[str, object], drawn: CausalGraph) -> str:
    """The exposure of an estimate's or a pair's `row`, with its Node, as the overview's index
    lists it."""
    return f"{column_text(drawn, row['exposure'])} (Node \"{row['node']}\")"


def _contradicted_warnings_of(read: _Read, row: dict[str, object]) -> tuple[str, ...]:
    """The warning on an estimate's or a pair's `row` made under a graph the data contradict,
    none where they don't."""
    version = str(row["graph"])
    if not read.artifacts[_graph_version_id_of(GRAPH_CHECK_ID, version)].data["contradicted"]:
        return ()
    return (f"The data contradict {version}, so this estimate rests on a graph the "
            "data disagree with: read it as a check of the graph.",)


def _dependences_found(read: _Read, links: ReportLinks) -> list[Finding]:
    """Each dependence found on each Target, as a Principal finding under the first drawn graph
    that found it, in the order of the Targets read, the strongest first; not one listed with a
    stronger, nor one under a graph that draws no path from the exposure to the Target."""
    found = {}
    for target in read.targets:
        for row in _finds_on(read, target).to_dict("records"):
            drawn = {graph.version: graph for graph in read.graphs}[str(row["graph"])]
            key = (target, row["node"], row["exposure"], row["modifier"])
            if key not in found and comes_before(drawn, row["node"], drawn.nodes[-1].name):
                found[key] = _dependence_finding_of(read, row, drawn, links)
    return list(found.values())


def _dependence_finding_of(read: _Read, row: dict[str, object], drawn: CausalGraph,
                           links: ReportLinks) -> Finding:
    """The dependence in a node_effects `row` as a Principal finding: the difference between two
    groups' changes, pointing at its own row, with whether it held up on the Confirmation part
    by the verdict confirmation gave it, or why it wasn't made again there."""
    table = read.artifacts[artifact_id_of(DEPENDENCE_ID, str(row["target"]))]
    changes = " minus ".join(texts_at_one_precision(float(row["effect_in_group"]),
                                                    float(row["effect_in_other_group"])))
    part = (f"with {row['group']} minus with {row['other_group']} ({changes}), on the Training "
            "and Validation parts")
    return Finding(
        topic="effect_estimation", evidence=table.id, targets=(str(row["target"]),),
        measure=_measure_of(row, drawn), group=f"by {column_text(drawn, row['modifier'])}",
        difference=True, what=_estimate_clause_of(row, drawn, part),
        number=float(row["difference"]), interval=(float(row["low"]), float(row["high"])),
        unit=_unit_of(row), level=links.level,
        pointer=Pointer(file=packet_path_of(table, PACKET_FOLDER)[-1],
                        row=f"{row['graph']}, {row['node']}, {row['exposure']}, "
                            f"{row['modifier']}"),
        how_sure=_dependence_how_sure_of(read, row),
        warnings=_contradicted_warnings_of(read, row),
        limitations=(PICKED_LIMITATION,))


def _dependence_how_sure_of(read: _Read, row: dict[str, object]) -> HowSure:
    """Whether the dependence in a node_effects `row` held up on the Confirmation part."""
    table_id = artifact_id_of(DEPENDENCE_CONFIRMATION_ID, str(row["target"]))
    made_again = read.artifacts[table_id].data
    names = ["graph", "node", "exposure", "modifier"]
    again = made_again[(made_again[names] == [row[name] for name in names]).all(axis=1)
                       ].iloc[0]
    if _is_written(again["note"]):
        return report_claims.not_checked(
            f"it couldn't be made again there: {_reason_text(again['note'], table_id)}")
    checked = (report_claims.held if again["verdict"] == CONSISTENT
               else report_claims.did_not_hold)
    return checked(float(again["difference"]), (float(again["low"]), float(again["high"])))


def _estimate_clause_of(row: dict[str, object], drawn: CausalGraph, part: str) -> str:
    """What an every-Unit estimate's `row` under the graph `drawn` measures, on the `part` it
    was made on, inside the clause every effects claim sits in. The contrast of an exposure
    made from its Node's events names it in plain words already."""
    moved = f"{row['exposure']} (Node \"{row['node']}\") {row['contrast']}"
    if event_column_named(drawn, row["exposure"]) is not None:
        moved = row["contrast"]
    return (f"if the drawn graph is right and complete ({row['graph']}), the change in "
            f"{row['target']} with {moved}, {part}")


def _row_pointer(table: ArtifactData, row: dict[str, object]) -> Pointer:
    """Where an estimate's detail is: its row of `table`'s file in the Data packet, named by
    its graph, Node and exposure."""
    return Pointer(file=packet_path_of(table, PACKET_FOLDER)[-1],
                   row=f"{row['graph']}, {row['node']}, {row['exposure']}")
