"""The part of each Target's *Models* section in explore's Report on what each Node adds in turn
to the chosen model's prediction (`steps_explore_node_gains`): what set the order, what a gain
does and doesn't claim, each Node's gain in words, the figure and the table.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import intervals, page, report
from .artifacts import artifact_id_of
from .charts_models import node_gains_chart
from .records import StepInputs
from .report_explore_curves import _SCORE_TITLES
from .report_figures import drawn_from, figure_drawn_from, table_or_collapsed_html
from .steps_explore_dataset import LINKS_RECORD
from .steps_explore_node_gains import NODE_GAINS, ORDERED_BY_TIME, nodes_of_predictors
from .text import number_text
from .wording import count_of, joined_as_list, level_words


# The Statistics guide's entry on what each Node adds.
NODE_GAINS_ENTRY = "what-each-node-adds"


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
    order = _node_order_sentence(table["order_set_by"].iloc[0],
                                 inputs.run_file["inputs"]["causal_graphs"])
    claims = ("A gain depends on its place in the order: where two Nodes tell the same thing, "
              "the first gets the gain and the second seems to add little. Above 0 is "
              "better, whichever way the score runs. A gain is in prediction alone. It doesn't "
              f"say that changing anything at a Node would change {target}.")
    units = links.units.get(target, "") if measure == "median_error" else ""
    title = _SCORE_TITLES[measure]
    items = "".join(f"<li>{page.escaped_text(sentence)}</li>"
                    for sentence in _node_gain_sentences(table, title, units, links.level))
    chart = node_gains_chart(table, target, gains.id.replace("table:", "graph:", 1),
                             score_title=title, score_units=units,
                             drawn_for=drawn_from(links, gains.id))
    return (f"{heading}<p>{page.escaped_text(how)}</p>"
            f"<p>{page.escaped_text(f'{order} {claims}')} "
            f"{report.guide_links((NODE_GAINS_ENTRY,), links)}</p><ul>{items}</ul>"
            f"{figure_drawn_from(chart, gains, links)}{table_or_collapsed_html(gains)}")


def _node_order_sentence(set_by: str, graphs: list[str]) -> str:
    """What set the order in which the Nodes are added: `set_by`, a Causal graph or time."""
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
            f"dataset.{why}")


def _node_gain_sentences(table: pd.DataFrame, title: str, units: str,
                         level: float) -> list[str]:
    """Each Node's gain in words: the first one's score, then what each later one adds, or
    that it isn't shown to add, with the score before it and after."""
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
        elif intervals.holds_zero((row["gain_low"], row["gain_high"])):
            sentences.append(f"{name} is not shown to add to the prediction: {gain}, and "
                             f"that interval holds 0. {change}")
        elif row["gain"] > 0:
            sentences.append(f"{name} adds to the prediction: {gain}. {change}")
        else:
            sentences.append(f"{name} makes the prediction worse on these rows: {gain}. "
                             f"{change}")
    return sentences
