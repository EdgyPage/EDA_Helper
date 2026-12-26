"""What explore leaves out, in its Report. The *Collinearity and pruning* part of each Target's
section has the VIFs and condition indices, with each pruning Proposal. *What explore left
out*, in Model selection, has what the search's rounds removed and why.
"""

from __future__ import annotations

from dataclasses import replace
from itertools import chain

import numpy as np
import pandas as pd

from . import page, predictor_record, report
from .report_figures import LONG_TABLE_ROWS, table_or_collapsed_html
from .report_results import decision_of
from .report_statements import proposal_html
from .artifacts import artifact_id_of, packet_path_of
from .intervals import level_text
from .links import SUMMARY_LISTS
from .model_cards import card_id_of
from .paths import PACKET_FOLDER
from .records import ArtifactData, StepInputs
from .report_explore_leaderboards import (
    LISTED_PREDICTORS, _paragraphs, _poor_chances_text,
)
from .report_explore_shared import YES_NO_TYPES, _View
from .run_plan import SCREEN_METHODS
from .steps_explore import PREDICTOR_RECORD, PROFILE, RULED_OUT, SEARCH_STAGES
from .suite_models import NUMBER_TYPES
from .target_gate import TARGET_GATE, TargetGate
from .text import number_text, p_value_text
from .wording import count_of, joined_as_list, level_words


# explore's step, by its function's name, whose results this part reads.
PRUNING = "collinearity_and_pruning"
# The Statistics guide's entries this part links.
COLLINEARITY_ENTRIES = ("vif", "gvif", "condition-indices", "vif-pruning")
# What each class of a Predictor the chosen model leaves out means, for the record's table.
CLASS_MEANINGS = (
    "The classes: noise, no relation was found, which doesn't mean there is none; redundant, "
    "related to the Target on its own but a near-copy of a Predictor the chosen model reads, "
    "named beside it; interaction-only, a relation to the Target was shown together with the "
    "partner named beside it and none was found alone, which doesn't mean there is none; and "
    "uncertain, anything else, such as where evidence is missing.")
CLASS_ENTRIES = ("redundant-predictor", "interaction-information", "permutation-importance")
# The entries on the rounds and on the Target gate's p.
ROUNDS_ENTRIES = ("guided-search", "target-gate")
# What the search does at each level of the Run file's suite.rounds and what it leaves out.
ROUNDS_MEANINGS = {
    "gate": ("the Target gate alone, which only warns and drops no model, though "
             "k-nearest neighbours still has no rank where its own check finds no evidence"),
    "one": ("the Target gate, one search, then dropping each model not shown to beat the "
            "baseline"),
    "shrink": ("the Target gate, a search, dropping each model not shown to beat the baseline, "
               "then searching again on shorter Predictor lists")}
# How the rounds changed the result, said where it is read.
ROUNDS_CHANGE = (
    "This changed in version 0.5: a model not shown to beat the baseline has no rank and no "
    "importance intervals, so the chosen model can differ from version 0.4's. {beating} So the "
    "chosen model can differ from 0.5's too. "
    'Set suite.rounds to "off" in the Run file for the search without its rounds.')
# What version 0.6 changed in beating the baseline, for each type of Target.
_NUMBER_CHANGE = (
    "Version 0.6 changed what beating it means for a number Target. The whole interval of a "
    "model's gain must still be above 0, but the gain is now in the mean absolute miss, where "
    "0.5 read the median miss.")
_YES_NO_CHANGE = (
    "Version 0.6 changed what beating it means for a yes/no Target. The whole interval of a "
    "model's gain in AUC must still be above 0, but the interval is now wider where the run "
    "compared more than one fit, since each is one more chance to pass by luck.")
_CLASSES_CHANGE = (
    "Version 0.6 changed which fits can lead for a Target of several classes. Only a fit whose "
    "whole interval of its gain in log loss is above 0 can now be a class's chosen model.")
# What "shrink" changes beside it.
SHRINK_CHANGE = (
    "At \"shrink\" a fit that reads a Predictor the search removed has no rank either, even "
    "where its score is better, so the chosen model can be one fitted on a shorter list.")


def _collinearity_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> str:
    """How much the Predictors overlap, and each pruning Proposal with its Decision: the
    pruned models leave out what an accepted one drops, and the full models keep it."""
    shown = ["<p>How much the Predictors overlap, for the models: each one's variance "
             "inflation factor, and the combinations that nearly cancel out. A Proposal "
             "prunes a group that overlaps, dropping the highest in turn; the models are "
             "fitted on every Predictor (full) and on those the Decision keeps (pruned), and "
             f"both are shown. {report.guide_links(COLLINEARITY_ENTRIES, links)}</p>"]
    return "\n".join(shown + _pruning_html(inputs, links, target))


def _overlap_html(links: report.ReportLinks, target: str) -> str:
    shown = [f"<p>Predictor overlap on Training rows. "
             f"{report.guide_links(COLLINEARITY_ENTRIES, links)}</p>"]
    for prefix in ("table:collinearity", "table:condition-indices"):
        artifact = links.artifacts.get(artifact_id_of(prefix, target))
        if artifact is not None:
            shown.append(table_or_collapsed_html(artifact))
    return "\n".join(shown)


def _pruning_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    shown = []
    pruning = [proposal for proposal in inputs.earlier[PRUNING].proposals
               if proposal.id.startswith(f"prune:{target}:")]
    if not pruning:
        shown.append("<p>No group of Predictors overlaps enough to propose pruning.</p>")
    for proposal in pruning:
        shown.append(proposal_html(proposal, decision_of(proposal.id, inputs),
                                   links))
    return shown


def _ruled_out_html(links: report.ReportLinks, target: str, view: _View) -> str:
    """What the search's rounds left out for `target`: the Target gate's p, the models round 3
    compared with the baseline, each cycle's Predictor lists with their sizes, and the record
    of every Predictor beside the best model of the Target's first `view`; empty where the
    rounds were off or there was no search."""
    ruled_out = links.artifacts.get(artifact_id_of(RULED_OUT, target))
    if ruled_out is None:
        return ""
    level = ruled_out.data["rounds"]
    shown = [f"<h3>{page.escaped_text(target)}</h3>",
             "<p>The search can start with a check, the Target gate, which only warns. Each "
             "round after it only removes. The Run file's suite.rounds was "
             f'"{page.escaped_text(level)}": {ROUNDS_MEANINGS[level]}. '
             "These aren't the halving rounds, in which successive halving fits models again "
             f"on larger samples. {report.citation_chips([ruled_out.id], links)} "
             f"{report.guide_links(ROUNDS_ENTRIES, links)}</p>"]
    shown += _paragraphs([_gate_p_text(links, target)])
    profile = links.artifacts[artifact_id_of(PROFILE, target)].data
    shown += _dropped_models_html(ruled_out, str(profile["target_type"]))
    shown += _paragraphs([_poor_chances_text(target, links)])
    shown += _tried_lists_html(ruled_out)
    shown += _predictor_record_html(links, target, view, ruled_out)
    if level != "gate":
        shown += _paragraphs([_rounds_change_text(str(profile["target_type"]))])
    if level == "shrink":
        shown += _paragraphs([SHRINK_CHANGE])
    return "\n".join(shown)


def _rounds_change_text(target_type: str) -> str:
    """How the rounds changed the result of a Target of `target_type`."""
    beating = _CLASSES_CHANGE
    if target_type in NUMBER_TYPES:
        beating = _NUMBER_CHANGE
    elif target_type in YES_NO_TYPES:
        beating = _YES_NO_CHANGE
    return ROUNDS_CHANGE.format(beating=beating)


def _gate_p_text(links: report.ReportLinks, target: str) -> str:
    """The Target gate's answer for `target` with the p of each kind of shuffle it made; empty
    where it didn't look."""
    record = links.artifacts.get(artifact_id_of(TARGET_GATE, target))
    if record is None:
        return ""
    gate = TargetGate(**record.data)
    measured = [f"{p_value_text(p)} {whose}".strip() for p, whose in (
        (gate.p, "for whole Units swapped" if gate.by_unit else ""),
        (gate.p_within, "for rows shuffled inside each Unit")) if p is not None]
    if not measured:
        return "Before the search, the Target gate couldn't check this Target."
    outcome = (", evidence that something predicts this Target. The search runs whatever the "
               "gate finds.")
    if gate.failed:
        outcome = (", weak evidence that anything predicts this Target, and the search ran "
                   "anyway.")
    return (f"Before the search, the Target gate gave {joined_as_list(measured)}"
            f"{outcome} The search's path gives its scores.")


def _dropped_models_html(ruled_out: ArtifactData, target_type: str) -> list[str]:
    """Round 3's comparison of each model with the baseline, and which it dropped; none where
    the run compared none."""
    compared = pd.DataFrame(ruled_out.data["models"])
    if compared.empty:
        return []
    dropped = compared.loc[compared["dropped"].astype(bool), "model"].tolist()
    outcome = "The search's rounds dropped no model."
    if dropped:
        outcome = (f"The search's rounds dropped {joined_as_list(dropped)}. The leaderboard "
                   "still shows each one's score, without a rank.")
    table = pd.DataFrame({
        "model": compared["model"], "its best fit": compared["fit"],
        "gain over the baseline": compared["gain"], "interval low": compared["gain_low"],
        "interval high": compared["gain_high"],
        "interval level": ["" if level is None else level_text(level)
                           for level in compared["gain_level"]],
        "outcome": np.where(compared["dropped"].astype(bool), "dropped", "kept")})
    also_called = " (the scores table's mean absolute error)" * (target_type in NUMBER_TYPES)
    return [*_paragraphs([outcome]), _ruled_out_table_html(
        ruled_out, title="Each model against the baseline", table=table,
        caption=("The gain is how much better the model's best fit is than the baseline on "
                 "Validation, paired on the same rows. It is measured in "
                 f"{ruled_out.data['measure']}{also_called}. A model stays only where the "
                 f"whole interval is above 0.{_judging_text(target_type)}"))]


def _judging_text(target_type: str) -> str:
    """What a reader needs beside the measure a Target of `target_type` has its models judged
    by, starting with a space."""
    if target_type in NUMBER_TYPES:
        return (" The leaderboard ranks by the median miss instead, which a few far-off rows "
                "hardly change, so the two can put models in a different order, and the "
                "baseline can rank first above a model kept here.")
    if target_type in YES_NO_TYPES:
        return (" The baseline's AUC is 0.5, so a gain of 0.1 is an AUC of 0.6. A fit that "
                "learned nothing can land above 0.5 by luck, and each fit compared is one more "
                "chance. So all the fits compared share the run's chance of a wrong pass: with "
                "one fit the interval has the run's level, and with more, a higher one.")
    return (" The leaderboard of each class ranks by AUC. A kept model can have more than one "
            "fit. On each class's leaderboard, any other fit of that model has a rank only "
            "where it too is shown to beat the baseline by log loss.")


def _ruled_out_table_html(ruled_out: ArtifactData, *, title: str, table: pd.DataFrame,
                          caption: str) -> str:
    """`table`, a part of what `ruled_out` holds, folded where it is long. `ruled_out` is no
    table itself, so its Data packet file, linked here, is named from it and not from
    `table`."""
    data_file = packet_path_of(ruled_out, PACKET_FOLDER)[0]
    shown = (f'<div class="artifact-table numbers"><p><b>{page.escaped_text(title)}</b>. '
             f'<span class="n">n = {number_text(ruled_out.n)}</span> Validation rows. '
             f"{page.escaped_text(caption)} Data packet: {page.packet_link(data_file)}</p>"
             f'<div class="table-scroll">{page.data_table(table)}</div></div>')
    if len(table) > LONG_TABLE_ROWS:
        return page.collapsed(f"{title}: {count_of(len(table), 'table row')}, open to read",
                              shown)
    return shown


def _tried_lists_html(ruled_out: ArtifactData) -> list[str]:
    """Each cycle's different Predictor lists with their sizes, and what round 4 removed after
    it; none where the search tried no list."""
    cycles = ruled_out.data["cycles"]
    if not cycles:
        return []
    sizes = []
    tried = set(chain.from_iterable(cycle["lists"] for cycle in cycles))
    summaries = [name for name in SUMMARY_LISTS if name in tried]
    about_summaries = ""
    if summaries:
        about_summaries = (" Each of these adds one kind of summary of a linked dataset's rows "
                           f"to full: {joined_as_list(summaries)}.")
    for number, cycle in enumerate(cycles, start=1):
        sizes += [{"cycle": number, "list": name, "Predictors": len(listed)}
                  for name, listed in cycle["lists"].items()]
    shown = [_ruled_out_table_html(
        ruled_out, title="The Predictor lists the search tried", table=pd.DataFrame(sizes),
        caption=("A cycle is one pass of the search over its lists. Each different list "
                 "once, by the name it has at the predictors stage, and how many Predictors "
                 "it holds. Here full is every Predictor still in the "
                 f"lists. The Predictor screens' lists are "
                 f"{joined_as_list(list(SCREEN_METHODS))}.{about_summaries}"))]
    for number, cycle in enumerate(cycles, start=1):
        removed = cycle["removed"]
        if removed:
            named = joined_as_list(removed[:LISTED_PREDICTORS])
            if len(removed) > LISTED_PREDICTORS:
                named = f"{', '.join(removed[:LISTED_PREDICTORS])} and more"
            shown += _paragraphs([
                f"After cycle {number}, the search removed "
                f"{count_of(len(removed), 'Predictor')} from every list: {named}. No Predictor "
                "screen kept them and no model the search kept was shown to need them."])
    return shown


def _predictor_record_html(links: report.ReportLinks, target: str, view: _View,
                           ruled_out: ArtifactData) -> list[str]:
    """The record of every Predictor of `target`: a sentence of its classes' counts, where the
    evidence for each of its three questions is, and its table, folded where it is long.
    `ruled_out` has the models compared with the baseline."""
    record = links.artifacts[artifact_id_of(PREDICTOR_RECORD, target)]
    rows = record.data
    left_out = rows[~rows["in_pick"].astype(bool)]
    counted = (f"Of the {count_of(len(rows), 'Predictor')} offered, the chosen model for "
               f"{view.whose} reads "
               f"{number_text(len(rows) - len(left_out))}.")
    if len(left_out):
        counts = left_out["kind"].value_counts()
        classes = [f"{number_text(counts[kind])} {kind}" for kind in (
            predictor_record.NOISE, predictor_record.REDUNDANT,
            predictor_record.INTERACTION_ONLY, predictor_record.UNCERTAIN) if kind in counts]
        counted = f"{counted} Those it leaves out are classed: {joined_as_list(classes)}."
        if predictor_record.NOISE in counts:
            counted = (f"{counted} Noise means no relation was found, which doesn't mean there "
                       "is none.")
    summaries = _summaries_read_by_pick(links, target, view)
    if summaries:
        counted = (f"{counted} The chosen model also reads {joined_as_list(summaries)}, made "
                   "from a linked dataset's rows for the search alone, so not counted among "
                   "the Predictors offered and not in the record below.")
    table = pd.DataFrame({
        "Predictor": rows["predictor"],
        "chosen model": np.where(rows["in_pick"].astype(bool), "reads it", "leaves it out"),
        "class": rows["kind"].fillna(""), "with": rows["partner"].fillna(""),
        "why": rows["evidence"], "association on its own": rows["association"],
        "contribution beyond the others": rows["contribution"],
        "model reliance": rows["reliance"].replace(
            "", "Unavailable: no model's importance was measured.")})
    return [
        *_paragraphs([counted, _shared_comparisons_text(ruled_out, links.level)]),
        f"<p>{_evidence_links_html(links, target, view, ruled_out)}</p>",
        table_or_collapsed_html(replace(record, data=table, caption=(
            f"{CLASS_MEANINGS} {record.caption}"))),
        f"<p>{report.guide_links(CLASS_ENTRIES, links)}</p>"]


def _pick_of(links: report.ReportLinks, target: str, view: _View) -> str:
    """The chosen model of `view`, the first on its leaderboard."""
    board = links.artifacts[artifact_id_of("table:leaderboard", target, view.label)]
    return str(board.data["model"].iloc[0])


def _summaries_read_by_pick(links: report.ReportLinks, target: str, view: _View) -> list[str]:
    """The summaries of linked rows that the chosen model of `view` reads, by its Model card."""
    profile = links.artifacts[artifact_id_of(PROFILE, target)].data
    summaries = set(chain.from_iterable(profile.get("summary_lists", {}).values()))
    card = links.artifacts.get(card_id_of(target, _pick_of(links, target, view)))
    if card is None or not summaries:
        return []
    return [str(entry["name"]) for entry in card.data["predictors"]
            if entry["name"] in summaries]


def _shared_comparisons_text(ruled_out: ArtifactData, level: float) -> str:
    """Each comparison of two Predictor lists that differ in several Predictors, said once for
    all of them; empty where there was none."""
    shared = [made for made in ruled_out.data["list_comparisons"]
              if made["differing_predictor_count"] > 1]
    if not shared:
        return ""
    compared = [
        f"In cycle {made['cycle']}, {made['model']}'s gain on the "
        f"{made['alternative_list']} list over the {made['current_list']} "
        f"list was {number_text(made['gain'])} (paired "
        f"{level_words(level, 'interval')} "
        f"{number_text(made['gain_low'])} to {number_text(made['gain_high'])}), and the two "
        f"lists differ in {number_text(made['differing_predictor_count'])} Predictors."
        for made in shared]
    return (f"{' '.join(compared)} A gain above 0 means the first list scored better. It "
            "belongs to the whole change of list, not to any one Predictor, so a row that "
            "rests on these comparisons names them and says \"not isolated\", "
            "without a number.")


def _evidence_links_html(links: report.ReportLinks, target: str, view: _View,
                         ruled_out: ArtifactData) -> str:
    """Where the evidence behind the record's three questions is: for model reliance, the card
    of the chosen model and of the best fit of each model the search kept. The first two are
    Citations: only a link to the Evidence library or the Data packet is resolved from any
    page, and the ranking is on another Topic's."""
    pick = _pick_of(links, target, view)
    ranked_id = artifact_id_of("table:tests-ranked", target)
    rankings = [ranking for ranking in (artifact_id_of(ranked_id, "declared"), ranked_id)
                if ranking in links.artifacts]
    association = "the run ranked no Predictor by effect size"
    if rankings:
        association = ("see the Predictors ranked by effect size "
                       f"{report.citation_chips(rankings, links)}")
    stages = artifact_id_of(SEARCH_STAGES, target)
    contribution = "the search compared no two Predictor lists by a paired interval"
    if ruled_out.data["list_comparisons"]:
        contribution = f"see the search's path {report.citation_chips([stages], links)}"
    kept = [str(model["fit"]) for model in ruled_out.data["models"] if not model["dropped"]]
    cards = [page.link_html(f"#card:{card_id_of(target, name)}", f"{name}'s Model card")
             for name in dict.fromkeys([pick, *kept])]
    reliance = f"see {joined_as_list(cards)}, with each model's permutation importance"
    if ruled_out.data["rounds"] == "gate":
        reliance = f"{reliance}, and the card of each other model in a shown slot"
    elif not kept:
        reliance = f"no model was kept, so none was measured; see {cards[0]}"
    return (f"The record keeps three questions apart. Association on its own: "
            f"{association}. Contribution beyond the other Predictors: {contribution}. "
            f"Model reliance: {reliance}. The baseline reads no Predictor, so its card has "
            "no importance.")
