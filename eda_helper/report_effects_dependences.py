"""Whether an effect depends on another column, in effects' Report: the finds with the pairs
tried and what could have been missed, and what points an average effect to its finds.
"""

from __future__ import annotations

import pandas as pd

from . import page
from .artifacts import artifact_id_of
from .effects_models import EVERY_UNIT, dependences_table_of
from .graph import column_text
from .report import ReportLinks, citation_chips, guide_link
from .report_effects_read import _Read, _is_written, _reason_text, _unit_of, _written_cells
from .report_statements import claim_html
from .steps_effects import DEPENDENCE_CONFIRMATION_ID, DEPENDENCE_ENTRY, DEPENDENCE_ID
from .text import number_text, percent_text
from .wording import DETECTABLE_POWER, count_of, graph_conditional_sentence, joined_as_list

# How many of a list that grows with the columns a section writes out, such as its finds, its
# pairs not tried or its questions: the rest are left to their tables in the Data packet.
ITEMS_SHOWN = 20
# The heading of what a Target's section says of its pairs, which an estimate points to.
DEPENDENCE_HEADING = "Where an effect depends on another column"


def _dependences_html(read: _Read, target: str, links: ReportLinks) -> list[str]:
    """Whether an effect on `target` depends on another column: each find with the
    Confirmation part's figure first, how many pairs were tried and what could have been
    missed, and why any pair wasn't; that there was no pair to try, where the graph gives none;
    nothing where node_effects made no table of them."""
    table_id = artifact_id_of(DEPENDENCE_ID, target)
    if table_id not in read.artifacts:
        return []
    pairs = read.artifacts[table_id].data
    is_refused = _written_cells(pairs["note"])
    tried, refused = pairs[~is_refused], pairs[is_refused]
    shown = [f"<h3>{DEPENDENCE_HEADING}</h3>"]
    if not len(pairs):
        text = (f"The run tried no pair on {target}. A pair is an exposure and another column, "
                "both in Nodes before the Target's, and no drawn graph has two such columns. "
                "So this Report can't say whether an effect is larger for some Units than for "
                "others.")
        shown.append(f"<p>{page.escaped_text(text)} {guide_link(DEPENDENCE_ENTRY, links)}</p>")
    if len(tried):
        shown.append(_pairs_tried_html(read, tried, target, table_id, links))
        shown += _finds_html(read, tried, target, links)
    if len(refused):
        reasons = [f"<li>{page.escaped_text(_not_tried_text(read, row, tried, table_id))}</li>"
                   for row in refused.head(ITEMS_SHOWN).to_dict("records")]
        rest = _rest_of_items_html(len(refused), "pairs", table_id, links)
        shown.append(page.collapsed("Pairs that weren't tried, and why",
                                    f"<ul>{''.join(reasons)}</ul>{rest}"))
    return shown


def _pair_text(read: _Read, row: dict[str, object]) -> str:
    """A pair's `row` as a sentence names it, "temperature by grade", with its graph where the
    run read more than one."""
    drawn = {graph.version: graph for graph in read.graphs}[str(row["graph"])]
    pair = f"{column_text(drawn, row['exposure'])} by {column_text(drawn, row['modifier'])}"
    return f"{pair} under {row['graph']}" if len(read.graphs) > 1 else pair


def _not_tried_text(read: _Read, row: dict[str, object], tried: pd.DataFrame,
                    table_id: str) -> str:
    """Why the pair in `row` wasn't tried, under which graph, and, where the two columns were
    tried the other way round, among `tried`, that they were."""
    said = f"{_reason_text(row['note'], table_id)} (Under {row['graph']}.)"
    swapped = tried[(tried["graph"] == row["graph"]) & (tried["exposure"] == row["modifier"])
                    & (tried["modifier"] == row["exposure"])]
    for other_way in swapped.to_dict("records"):
        said += f" The other way round, {_pair_text(read, other_way)}, was tried."
    return said


def _pairs_tried_html(read: _Read, tried: pd.DataFrame, target: str, table_id: str,
                      links: ReportLinks) -> str:
    """How many pairs were tried on `target`, how many were found once adjusted for all of
    them, which weren't, and the difference that could have been missed."""
    pairs = count_of(len(tried), "pair")
    is_found = tried["found"].astype(bool)
    result = f"No dependence was found among the {pairs} tried"
    not_found = ""
    if is_found.any():
        found = graph_conditional_sentence(
            f"{number_text(int(is_found.sum()))} of the {pairs} tried on {target} showed a "
            "dependence").removesuffix(".")
        result = page.escaped_text(found)
        not_found = _pairs_without_find_text(read, tried[~is_found])
    least = tried.loc[tried["detectable"].astype(float).idxmax()].to_dict()
    units = _unit_of(least) or f"{target}'s own units"
    missed = number_text(float(least["detectable"]))
    missable = (f"The pair that needs the largest difference to be found is "
                f"{_pair_text(read, least)}. A true difference of {missed} (in {units}) "
                "between the two groups compared would be found at least "
                f"{percent_text(DETECTABLE_POWER, whole_bare=True)} of the time. One "
                f"smaller than {missed} could have been missed more often, so not finding one "
                "doesn't mean there is none.")
    return (f"<p>Each pair asks whether an exposure's effect is larger for some Units than for "
            "others, by a column settled before the exposure "
            f"({guide_link(DEPENDENCE_ENTRY, links)}). {result}, after Benjamini-Hochberg over "
            f"all of them. {page.escaped_text(not_found)}{page.escaped_text(missable)} Every "
            f"pair is in {citation_chips([table_id], links)}.</p>")


def _pairs_without_find_text(read: _Read, rows: pd.DataFrame) -> str:
    """Which of the pairs tried, `rows`, showed no dependence, or, past `ITEMS_SHOWN` of them,
    how many; "" where every pair did."""
    if not len(rows):
        return ""
    if len(rows) > ITEMS_SHOWN:
        return f"No dependence was found for the other {number_text(len(rows))}. "
    named = joined_as_list([_pair_text(read, row) for row in rows.to_dict("records")])
    return f"No dependence was found for {named}. "


def _finds_on(read: _Read, target: str) -> pd.DataFrame:
    """node_effects' rows of the dependences found on `target`, the strongest first, without
    those listed with a stronger one; no rows where it tried none."""
    artifact = read.artifacts.get(artifact_id_of(DEPENDENCE_ID, target))
    if artifact is None:
        return dependences_table_of([])
    pairs = artifact.data
    leads = pairs[pairs["found"].astype(bool) & ~_written_cells(pairs["listed_with"])]
    return leads.sort_values("p_value", kind="stable")


def _depends_on_text(read: _Read, row: dict[str, object]) -> str:
    """Where the change in an every-Unit estimate's `row` was found to depend on other columns,
    that it is one figure over Units that differ, and where the finds are; else ""."""
    finds = _finds_on(read, str(row["target"]))
    finds = finds[(finds["graph"] == row["graph"]) & (finds["node"] == row["node"])
                  & (finds["exposure"] == row["exposure"])]
    if row["segment"] != EVERY_UNIT or not len(finds):
        return ""
    drawn = {graph.version: graph for graph in read.graphs}[str(row["graph"])]
    modifiers = joined_as_list([column_text(drawn, name) for name in finds["modifier"]])
    return ("This is one figure for every Unit. On the Training and Validation parts, the "
            f"change was found to differ by {modifiers}: see \"{DEPENDENCE_HEADING}\", on the "
            "Effect estimation page.")


def _depends_on_html(read: _Read, row: dict[str, object]) -> list[str]:
    """`_depends_on_text` as a paragraph under an estimate's claim, none where it is ""."""
    text = _depends_on_text(read, row)
    return [f"<p>{page.escaped_text(text)}</p>"] if text else []


def _finds_html(read: _Read, tried: pd.DataFrame, target: str,
                links: ReportLinks) -> list[str]:
    """Each find among `tried` as its claim, made on the Confirmation part, finds listed as one
    sharing the strongest one's, after what a find can be mistaken for."""
    if not tried["found"].astype(bool).any():
        return []
    table_id = artifact_id_of(DEPENDENCE_CONFIRMATION_ID, target)
    made_again = read.artifacts[table_id].data
    leads = made_again[~_written_cells(made_again["listed_with"])]
    shown = ["<p>A find can be a look-alike. Where an exposure goes with two columns and its "
             "effect depends on one of them, the other can be found too.</p>"]
    for row in leads.head(ITEMS_SHOWN).to_dict("records"):
        shown.append(claim_html(read.claims[(table_id, row["claim"])], links))
        shown.append(_held_fixed_html(read, row))
    shown.append(_rest_of_items_html(len(leads), "finds", table_id, links))
    return shown


def _held_fixed_html(read: _Read, row: dict[str, object]) -> str:
    """The columns the graph calls for that a find's `row` was estimated with held fixed; ""
    where it wasn't estimated."""
    if not _is_written(row["held_fixed"]):
        return ""
    drawn = {graph.version: graph for graph in read.graphs}[str(row["graph"])]
    held = joined_as_list([column_text(drawn, name)
                           for name in str(row["held_fixed"]).split(", ")])
    return f"<p>{page.escaped_text(f'Held fixed for {_pair_text(read, row)}: {held}.')}</p>"


def _rest_of_items_html(count: int, noun: str, table_id: str, links: ReportLinks) -> str:
    """Where to read the rest of `count` items, such as "finds", when more than `ITEMS_SHOWN`;
    else ""."""
    if count <= ITEMS_SHOWN:
        return ""
    return (f"<p>These are the first {number_text(ITEMS_SHOWN)} of {number_text(count)} "
            f"{noun}. Every one is in {citation_chips([table_id], links)}.</p>")
