"""The parts of explore's Report on a Target's Nodes: which columns the Causal graph lets it
use and which Nodes its chosen model reads; and, in its *Models* section, what each Node adds in
turn to the chosen model's prediction (`steps_explore_node_gains`): what set the order, what a
gain does and doesn't claim, each Node's gain in words, the figure and the table. For a
time-to-event Target, why there is none.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import intervals, page, report
from .artifacts import artifact_id_of
from .charts_models import node_gains_chart
from .links import SECONDS_AN_HOUR, time_text
from .records import StepInputs
from .report_explore_curves import _SCORE_TITLES
from .report_figures import drawn_from, figure_drawn_from, table_or_collapsed_html
from .steps_explore import GRAPH_COLUMNS, GRAPH_NODES, NODE_GAINS
from .steps_explore_dataset import LINKS_RECORD
from .steps_explore_node_gains import ORDERED_BY_TIME, nodes_of_predictors
from .text import number_text
from .wording import count_of, joined_as_list, level_words


# The Statistics guide's entry on what each Node adds.
NODE_GAINS_ENTRY = "what-each-node-adds"


def _graph_columns_html(links: report.ReportLinks, target: str) -> str:
    """Which of the columns offered for `target` the Causal graph lets it use, and why it
    leaves out each other one; empty where the Run file names no graph."""
    table = links.artifacts.get(artifact_id_of(GRAPH_COLUMNS, target))
    if table is None:
        return ""
    left_out = int((table.data["used"] == "no").sum())
    text = f"The run reads every column offered to predict {target}."
    if left_out:
        text = (f"The run leaves out {count_of(left_out, 'column')} for {target}, so its tests "
                "and models read none of them. The table says why.")
    return (f"<p>{page.escaped_text(text)} {report.guide_links((NODE_GAINS_ENTRY,), links)}</p>"
            f"{table_or_collapsed_html(table)}")


def _graph_nodes_html(links: report.ReportLinks, target: str) -> list[str]:
    """Which Nodes of the Causal graph the chosen model of `target` reads, and which are shown
    to help it, as the lines of a page; none where no graph limits its columns."""
    table = links.artifacts.get(artifact_id_of(GRAPH_NODES, target))
    if table is None:
        return []
    measured = ""
    if (table.data["helped"] != "not measured").any():
        measured = (" A Node is shown to help where the model's score on that part gets worse "
                    "once what it reads there is shuffled, and the interval of how much worse "
                    "is all above 0.")
    items = []
    for row in table.data.to_dict("records"):
        said = f"{row['node']} is not shown to help."
        if row["helped"] == "yes":
            said = f"{row['node']} is shown to help."
        elif row["helped"] == "not measured":
            said = f"Whether {row['node']} helps wasn't measured."
        reads = f"There, {row['model']} reads {row['read']}."
        if not row["read"]:
            reads = f"{row['model']} reads none of its columns."
        items.append(f"<li>{page.escaped_text(f'{said} {reads}')}</li>")
    text = (f"The models of {target} may read the columns of its own Node in the Causal graph "
            "and of the Nodes upstream of it. In this section, a Node is one of that graph's, "
            "not one dataset. The list is of the model chosen on the Validation "
            f"part.{measured}")
    return [f"<h4>The Nodes the model reads</h4><p>{page.escaped_text(text)} "
            f"{report.guide_links((NODE_GAINS_ENTRY,), links)}</p>"
            f"<ul>{''.join(items)}</ul>{table_or_collapsed_html(table)}"]


def _node_gains_html(inputs: StepInputs, links: report.ReportLinks,
                     profile: dict[str, object]) -> str:
    """What each Node adds in turn to the chosen model's prediction: how it was measured, what
    set the order, what a gain does and doesn't claim, each Node's gain in words, the figure and
    the table; empty where the models step made no such table."""
    target = str(profile["target"])
    gains = links.artifacts.get(artifact_id_of(NODE_GAINS, target))
    if gains is None:
        return ""
    record = links.artifacts[artifact_id_of(LINKS_RECORD, str(profile["dataset"]))].data
    table = gains.data
    model = table["model"].iloc[0]
    added = list(table["dataset"])
    offered = dict.fromkeys(nodes_of_predictors(profile, record).values())
    unread = [name for name in offered if name not in added]
    not_read = ""
    if unread:
        not_read = f" {model} reads no column of {joined_as_list(unread)}."
    heading = "<h4>What each Node adds in turn</h4>"
    if len(added) == 1:
        text = (f"The Predictors offered for {target} are in {count_of(len(offered), 'Node')}, "
                f"each one dataset.{not_read} It reads {added[0]} alone, so there is nothing "
                "to add in turn.")
        return f"{heading}<p>{page.escaped_text(text)}</p>{table_or_collapsed_html(gains)}"
    measure = table["measure"].iloc[0]
    chosen = f"{model} is the model chosen on the Validation part."
    if measure == "log_loss":
        chosen = (f"Each class of {target} has a model chosen for it. This reads {model}, the "
                  "ranked model with the smallest log loss, which scores every class at once.")
    how = (f"In this section, a Node is one dataset. {chosen} To show what each Node adds, "
           "explore fitted it again at the same settings on the first Node's columns, then on "
           "the first two Nodes', and so on, and scored each fit on the same Validation rows. "
           "The last fit is the chosen model itself. The other fits had no say in which model "
           f"was chosen.{not_read}")
    linked = {link["dataset"]: link for link in record["links"]}
    order = _node_order_sentence(table["order_set_by"].iloc[0],
                                 inputs.run_file["inputs"]["causal_graphs"],
                                 [linked[name] for name in added if name in linked],
                                 record["cutoff_column"])
    units = links.units.get(target, "") if measure == "median_error" else ""
    title = _SCORE_TITLES[measure]
    items = "".join(f"<li>{page.escaped_text(sentence)}</li>"
                    for sentence in _node_gain_sentences(table, title, units, links.level))
    chart = node_gains_chart(table, target, gains.id.replace("table:", "graph:", 1),
                             score_title=title, score_units=units,
                             drawn_for=drawn_from(links, gains.id))
    return (f"{heading}<p>{page.escaped_text(how)}</p>"
            f"<p>{page.escaped_text(f'{order} {_claims_text(target)}')} "
            f"{report.guide_links((NODE_GAINS_ENTRY,), links)}</p><ul>{items}</ul>"
            f"{figure_drawn_from(chart, gains, links)}{table_or_collapsed_html(gains)}")


def _no_node_gains_html(profile: dict[str, object], links: report.ReportLinks) -> str:
    """Why a time-to-event Target has no gains to show, where its Predictors are in several
    Nodes; empty where one Node holds them all."""
    if "linked_columns" not in profile:
        return ""
    record = links.artifacts[artifact_id_of(LINKS_RECORD, str(profile["dataset"]))].data
    if len(set(nodes_of_predictors(profile, record).values())) < 2:
        return ""
    text = ("What each Node adds in turn isn't shown for a time-to-event Target: a gain needs "
            "both fits scored on the same resamples, and this version doesn't yet compare two "
            "fits that way by Harrell's C.")
    return (f"<p>{page.escaped_text(text)} "
            f"{report.guide_links((NODE_GAINS_ENTRY,), links)}</p>")


def _claims_text(target: str) -> str:
    """What a gain in the prediction of `target` does and doesn't claim."""
    return ("A gain depends on its place in the order: where two Nodes tell the same thing, "
            "the first may get the gain, and the second may then seem to add little. Above 0 "
            "is better, whichever way the score runs. Each gain is what the Validation rows "
            "show. Those rows also chose the model, so it may be smaller on new rows. A gain "
            "is in prediction alone. It doesn't say that changing anything at a Node would "
            f"change {target}.")


def _node_order_sentence(set_by: str, graphs: list[str], linked: list[dict[str, object]],
                         cutoff_column: str | None) -> str:
    """What set the order in which the Nodes are added: `set_by`, a Causal graph or time. For
    time, with when the values of each of `linked`, the records of the Nodes' links in order,
    were typically known: before the outcome, or before the row's cutoff where the Run file
    names an earlier `cutoff_column`."""
    if set_by != ORDERED_BY_TIME:
        return (f"The order is the one drawn in {set_by}. Where its arrows put neither of two "
                "Nodes first, the one whose values were known earlier comes first.")
    why = ""
    if graphs:
        why = (f" {joined_as_list(graphs)} didn't set it, since no graph the Run file names "
               "has a Node for every dataset that the model reads.")
    return ("The order is the one in which the Nodes' values were known: those that never "
            "change, then those typically known the longest before the row's cutoff (its "
            "outcome time, or the earlier time the Run file names), then the Target's own "
            f"dataset. {_known_times_sentence(linked, cutoff_column)}{why}")


def _known_times_sentence(linked: list[dict[str, object]], cutoff_column: str | None) -> str:
    """When each linked Node's values were typically known, from the records of their links
    (`linked`), so that a reader can check time's order against the process."""
    fixed, timed, same_day, unread = [], [], [], []
    before = "the outcome" if cutoff_column is None else "the row's cutoff"
    for link in linked:
        name, hours = link["dataset"], link["typical_lead_hours"]
        if link["known_at"] is None:
            fixed.append(f"{name} never changes")
        elif hours is None:
            unread.append(f"no Training row reads a value of {name}")
        elif hours == 0:
            # Only a date can put the two at one time: a value is read from before the cutoff.
            same_day.append(f"{name} was typically dated the day of {before}, with no hour to "
                            "say how long before it")
        elif not timed:
            timed.append(f"{name} was typically known {time_text(hours * SECONDS_AN_HOUR)} "
                         f"before {before}")
        else:
            timed.append(f"{name} {time_text(hours * SECONDS_AN_HOUR)} before it")
    said = fixed
    if timed:
        said.append(f"{joined_as_list(timed)} (each the median over the Training rows that "
                    "read a value)")
    said += [*same_day, *unread]
    return f"Here, {'; '.join(said)}. Check that against how your process runs."


def _node_gain_sentences(table: pd.DataFrame, title: str, units: str,
                         level: float) -> list[str]:
    """Each Node's gain in words: the first one's score, then what each later one adds, that
    it isn't shown to add, or that it changes no prediction, with the score before and after."""
    in_units = f" {units}" if units else ""
    interval = level_words(level, "interval")
    measure = title if title.isupper() else title.lower()
    sentences = []
    before = np.nan
    for place, row in enumerate(table.to_dict("records")):
        name = row["dataset"]
        gain = (f"its gain is {number_text(row['gain'])}{in_units} ({interval} "
                f"{number_text(row['gain_low'])} to {number_text(row['gain_high'])})")
        change = (f"The {measure} goes from {number_text(before)} to "
                  f"{number_text(row['score'])}{in_units}.")
        before = row["score"]
        if place == 0 and np.isfinite(row["score"]):
            sentences.append(f"{name} comes first. {title} on its columns alone: "
                             f"{number_text(row['score'])}{in_units} ({interval} "
                             f"{number_text(row['score_low'])} to "
                             f"{number_text(row['score_high'])}).")
        elif place == 0:
            sentences.append(f"{name} comes first. The model has no score on its columns "
                             "alone.")
        elif not np.isfinite(row["gain_low"]):
            sentences.append(f"{name} has no gain to read, since a score or an interval is "
                             "missing.")
        elif row["changes_predictions"] == "no":
            sentences.append(f"{name} changes no prediction: with its columns or without them, "
                             "the model predicts the same on every Validation row. The likely "
                             "reason is the model's settings, which can leave it no room to "
                             "use this Node. A tree of one split, for example, reads one "
                             "column. So this doesn't say that the Node is of no use.")
        elif intervals.holds_zero((row["gain_low"], row["gain_high"])):
            sentences.append(f"{name} is not shown to add to the prediction: {gain}, and "
                             f"that interval holds 0. {change}")
        elif row["gain"] > 0:
            sentences.append(f"{name} is shown to add to the prediction on the Validation "
                             f"rows: {gain}. {change}")
        else:
            sentences.append(f"{name} makes the prediction worse on these rows: {gain}. "
                             f"{change}")
    return sentences
