"""The leaderboards of each Target's *Models* part in explore's Report, the search path that
chose the winner, and the winner's graphs and warnings.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace

import numpy as np
import pandas as pd

from . import moves, page, report, search
from .report_figures import (
    add_figure, drawn_from, figure_drawn_from, register_drawing, table_or_collapsed_html,
)
from .artifacts import artifact_id_of, packet_path_of
from .charts_distributions import Chart
from .charts_models import search_path_chart
from .charts_winner import PREDICTIONS_PREFIX, WINNER_PREFIXES, charts_from_tables
from .collinearity import PRUNE_VIF
from .halving import RUNG_TRAINING_ROWS
from .links import COUNT_SUMMARY, NUMBER_SUMMARIES, TIME_SUMMARY
from .model_cards import CARD_PREFIX, card_id_of
from .paths import PACKET_FOLDER
from .predict_script import no_script_text
from .records import ArtifactData, SearchPath, StepInputs
from .report_decided import life_link
from .report_explore_settings import _with_model_links, identifiers_of
from .report_explore_shared import (CLASS_TYPES, YES_NO_TYPES, _View, _escaped_with_code,
                                    _measure_words)
from .run_log.log import number_and_name_of
from .run_summary import SEARCH_PROFILE
from .segments import (leaderboard_slots_of, ranked_rows_of, ranking_rule_of,
                       shown_rows_of)
from .run_plan import BASELINE_ROW
from .steps_explore import PROFILE, RULED_OUT, SEARCH_PATH, SEARCH_RUNGS, SEARCH_STAGES
from .steps_explore_model_sizes import SIZE_GROUPS_TEXT
from .steps_explore_search_path import (EMPTIED_LISTS, MISSING_LISTS, NEIGHBOUR_REASON,
                                        PREPARATION_REASONS)
from .target_gate import TARGET_GATE, TargetGate
from .text import number_text
from .winner_checks import OTHERS_AS_GOOD, SEVERAL_AS_GOOD, WarningFacts, warnings_of
from .wording import count_of, inside_sentence, joined_as_list, level_words


# What each Predictor list's name means, as the captions of the tables of lists say it, and
# the guide's entries on them.
_LISTS = [f"{name}: {words}" for name, words in search.LIST_WORDS.items()]
LIST_MEANINGS = (
    f"The lists are {'; '.join(_LISTS[:-1])}; and {_LISTS[-1]}. The last four "
    f"leave out Predictors that repeat others (VIF pruning, cutoff {PRUNE_VIF}).")
SUMMARY_ENTRY = "columns-from-linked-datasets"
# The Statistics guide's entries on how a skewed column is straightened.
PREPARATION_ENTRIES = ("box-cox", "yeo-johnson")
LIST_ENTRIES = ("vif-pruning", "elastic-net", "benjamini-hochberg", "mutual-information",
                "relieff", "stability-selection")
# How many Predictors of each list the page names; the Data packet's table names them all.
LISTED_PREDICTORS = 20
# What a list without the rote features is, where a model's choices leave them out.
ROTE_FEATURES_LEFT_OUT = (
    "Where the rote features column says left out, the model's choice at that stage turned "
    "them off (they are Predictors made from a column, such as a category's frequency). Each "
    "of its lists is then without them, full too, and a list that held only rote features has "
    "nothing left to try.")
# The guide's entries on the lists k-nearest neighbours compares for itself.
NEIGHBOUR_ENTRIES = ("k-nearest-neighbours", "principal-component-analysis",
                     "intrinsic-dimension")
# The sentence on choosing the best of many candidates on the Validation part.
WINNERS_CURSE = ("Choosing the best of {count} candidates on the Validation part flatters its "
                 "score there; the Confirmation part's score, checked once, is the fair one.")

# What the leaderboard's columns on a model's size say.
SIZES_SENTENCE = (
    "The Predictors column counts the Predictors each model reads: an interaction counts as "
    "the ones it is made from. A Predictor whose coefficient is 0 still counts, since the fit "
    "reads its column. The "
    f"size group is the group that count falls in: {SIZE_GROUPS_TEXT}. The rows stay in order "
    "of score. The two columns on a model with fewer Predictors name the best ranked model of "
    "any kind that reads strictly fewer Predictors than the row's model, which can be a "
    "different kind and score better or worse, with its score. The baseline reads no "
    "Predictor, so it has no size group and no model with fewer.")


def _search_path_html(links: report.ReportLinks, target: str) -> str:
    """The search's path for `target`, empty where the search didn't run: a table per stage
    of each option's Validation score for each stand-in model, its choice marked "(frozen)";
    the halving's rounds; the best Validation score so far by scores asked for (drawn); the
    sentence on choosing the best of the candidates tried; the past-budget warning; and what
    the memory limit left out."""
    searched = links.artifacts.get(artifact_id_of(SEARCH_PROFILE, target))
    if searched is None:
        return ""
    stages = links.artifacts[artifact_id_of(SEARCH_STAGES, target)]
    compared = searched.data.get("comparisons", [])
    # A comparison that couldn't be made is said once, below its stage's table.
    skipped = [message for message in searched.data.get("skipped", [])
               if message not in compared]
    shown = [f"<p>{_search_description(links, target, bool(skipped), bool(compared))} "
             f"{report.guide_links(('guided-search', 'successive-halving'), links)}</p>"]
    if "cycles" in searched.data:
        count = number_text(searched.data["cycles"])
        shown.append(f"<p>The search fitted its lists {count} times, on shorter lists each "
                     "time. The stages and the halving's rounds below are the last time's; the "
                     "scores asked for count all of them.</p>")
    shown += _stage_tables(stages, searched.data, links, skipped=bool(skipped))
    rungs = links.artifacts[artifact_id_of(SEARCH_RUNGS, target)]
    shown.append(table_or_collapsed_html(replace(rungs, data=rungs.data.rename(columns={
        "rung": "round", "entered": "candidates entered", "went_on": "went on"}))))
    shown.append(_search_path_figure(links, target))
    shown.append("<p>The graph counts every Validation score the search asked for: each "
                 "stand-in's score at each stage option and each candidate's score in each "
                 "round, a score read again from a fit already made counting once more. So it "
                 "can run past the candidates tried. The search's budget counts fits instead. "
                 f"{_budget_case_text(int(searched.data['training_rows']))} The scores along "
                 "the line come from different models, Training sizes and Validation rows, so "
                 "it shows where the search found its best, not steady progress; compare "
                 "scores within a round.</p>")
    count = int(searched.data["candidates"])
    if skipped and count:
        shown.append(f"<p>Successive halving tried {count_of(count, 'candidate')}.</p>")
        if count > 1:
            shown.append("<p>Choosing among several candidates can flatter the winner's "
                         "Validation score. Compare it with the score on Confirmation.</p>")
    elif count > 1:
        shown.append(f"<p>{page.escaped_text(WINNERS_CURSE.format(count=number_text(count)))}"
                     "</p>")
    if searched.data["past_budget"] is not None:
        shown.append(f"<p>{page.escaped_text(searched.data['past_budget'])}</p>")
    if searched.data.get("memory_limit") is not None:
        shown.append(f"<p>{page.escaped_text(searched.data['memory_limit'])}</p>")
    for message in skipped:
        shown.append(f"<p>{page.escaped_text(message)}</p>")
    return "\n".join(shown)


def _budget_case_text(training_rows: int) -> str:
    """Whether a Target with `training_rows` has later rounds that read an earlier round's rows
    again, and so how the search's budget counts them."""
    has = f"This Target has {number_text(training_rows)} Training rows"
    limit = number_text(RUNG_TRAINING_ROWS[0])
    if training_rows <= RUNG_TRAINING_ROWS[0]:
        return (f"{has}, no more than the {limit} the first round can read, so later rounds "
                "use the same Training rows. The budget counts no fit where a round only reads "
                "a score again.")
    return (f"{has}, more than the {limit} the first round can read, so later rounds fit each "
            "model again on more rows, and the budget counts each of those fits.")


def _target_gate_html(links: report.ReportLinks, target: str) -> str:
    """What the Target gate found for `target` and its decision, empty where it didn't look."""
    record = links.artifacts.get(artifact_id_of(TARGET_GATE, target))
    if record is None:
        return ""
    gate_html = _escaped_with_code(TargetGate(**record.data).sentences)
    return f"<p>{gate_html} {report.guide_links(('target-gate',), links)}</p>"


def summary_lists_text(options: Iterable[str]) -> str:
    """What each list among the `options` tried that adds a summary of a linked dataset's rows
    holds, as a sentence naming those alone; "" where none was tried."""
    tried = set(options)
    held = []
    numbers = [name for name in NUMBER_SUMMARIES if name in tried]
    if numbers:
        held.append(f"{joined_as_list(numbers)}, of each number column")
    if COUNT_SUMMARY in tried:
        held.append(f"{COUNT_SUMMARY}, how many rows there are")
    if TIME_SUMMARY in tried:
        held.append(f"{TIME_SUMMARY}, how long before the cutoff the last one was known")
    if not held:
        return ""
    return ("The search also tried lists that hold every Predictor, the last values of the "
            "linked columns among them, and one kind of summary of the linked rows: "
            f"{'; '.join(held)}. A summary reads the linked rows known before the cutoff, or, "
            "from a dataset set to fixed in the Run file's links, every row with the key.")


def _stage_tables(stages: ArtifactData, profile: dict[str, object],
                  links: report.ReportLinks, *, skipped: bool) -> list[str]:
    """Each stage's table of trials. Below a table of Predictor lists come the reason for each
    choice, from the search's `profile`, as below the table of each model's own preparation,
    what to know of the lists (how many the choice was
    made from, those that score alike, those with no row, and how the screens ran), and each
    list's Predictors, collapsed."""
    reasons = [reason for reason in profile.get("comparisons", [])
               if reason != profile.get(NEIGHBOUR_REASON)]
    notes = [*profile[EMPTIED_LISTS], *profile.get(MISSING_LISTS, {}).values(),
             *profile.get("screens", [])]
    shown = []
    for stage, rows in stages.data.groupby("stage", sort=False):
        if stage == search.NEIGHBOUR_STAGE:
            shown += _neighbour_lists_html(stages, rows, profile, links, skipped=skipped)
            continue
        if stage == moves.PREPARATION_STAGE:
            shown += _preparation_html(stages, rows, profile, links, skipped=skipped)
            continue
        name = str(stage).replace("_", " ")
        caption = (f"Each {name} option's Validation score and interval for each stand-in "
                   "model; the option each chose is marked (frozen) and kept for the "
                   "stages after it.")
        if skipped:
            caption = (f"Validation scores and intervals for the {name} options each "
                       "stand-in model could score. The option it chose for later stages "
                       "is marked (frozen).")
        if stage == moves.ZERO_FLAGS_STAGE:
            caption = f"{caption} {moves.ZERO_FLAGS_MEANING}"
        if stage == search.PREDICTORS_STAGE:
            about_summaries = summary_lists_text(rows["option"])
            meanings = LIST_MEANINGS
            if about_summaries:
                meanings = f"{meanings} {about_summaries}"
            caption = (f"{caption} {meanings} The Predictors column counts those the "
                       "model reads from the list, after its choices at the stages before. A "
                       "list that comes to the same Predictors as another has no row of its "
                       "own: the other's row names it, in the column \"same list as\". A "
                       "frozen list serves only the stand-in's later stages. Each Family's "
                       "list is chosen after them, from its own models' best fits, and the "
                       "leaderboard names it. A model's plain fit can score differently from "
                       "its stand-in's fit on the same list.")
            caption = _with_rote_features_text(caption, rows)
        shown.append(table_or_collapsed_html(replace(
            stages, title=f"The {name} stage", data=_stage_as_shown(rows), caption=caption)))
        if stage == search.PREDICTORS_STAGE:
            shown += _paragraphs([*reasons, *_list_choice_notes(rows), *notes])
            shown.append(_listed_predictors_html(stages, rows))
            entries = (*LIST_ENTRIES, SUMMARY_ENTRY) if about_summaries else LIST_ENTRIES
            shown.append(f"<p>{report.guide_links(entries, links)}</p>")
    if notes and not (stages.data["stage"] == search.PREDICTORS_STAGE).any():
        shown += _paragraphs(["The predictors stage has no table: every list it had was the "
                              "full list (every Predictor).", *notes])
    return shown


def _paragraphs(sentences: list[str]) -> list[str]:
    """Each of `sentences` that says something, as a paragraph."""
    return [f"<p>{page.escaped_text(sentence)}</p>" for sentence in sentences if sentence]


def _neighbour_lists_html(stages: ArtifactData, rows: pd.DataFrame,
                          profile: dict[str, object], links: report.ReportLinks, *,
                          skipped: bool) -> list[str]:
    """The table of the lists kNN compared, its own stage's `rows` of the `stages`, with the
    reason for its choice, from the search's `profile`, and each list's Predictors."""
    caption = _with_rote_features_text(_neighbour_caption(skipped=skipped), rows)
    table = replace(stages, title="k-nearest neighbours' own Predictor lists",
                    data=_stage_as_shown(rows), caption=caption)
    return [table_or_collapsed_html(table),
            *_paragraphs([profile.get(NEIGHBOUR_REASON, ""), *_list_choice_notes(rows)]),
            _listed_predictors_html(stages, rows),
            f"<p>{report.guide_links(NEIGHBOUR_ENTRIES, links)}</p>"]


def _neighbour_caption(*, skipped: bool) -> str:
    """The caption of the table of the lists kNN compares."""
    scored = " it could score" if skipped else ""
    return (f"Each Predictor list{scored} that k-nearest neighbours (knn) compared by its own "
            "Validation score, with its interval, in place of a stand-in's choice; its choice "
            "is marked (frozen). The names mean what they do at the predictors stage, and "
            "reduced is every Predictor read through a few principal components (combined "
            "scores) in place of the columns; the components column counts those.")


def _preparation_html(stages: ArtifactData, rows: pd.DataFrame, profile: dict[str, object],
                      links: report.ReportLinks, *, skipped: bool) -> list[str]:
    """The table of the preparations each model compared, the preparation stage's `rows` of
    the `stages`, with each one's reason, from the search's `profile`, and the rule."""
    scored = " it could score" if skipped else ""
    caption = (f"Each preparation{scored} that a model compared by its own Validation score, "
               "with its interval; its choice is marked (frozen). as_is reads each number "
               "column as it is, which a model that scales then scales by its mean and spread. "
               "straightened first puts each skewed one through a power, such as a log, which "
               "draws in its long tail. OLS, Logit, the median regression, elastic net, the "
               "linear SVM, the linear SVR and kNN compare them, each only where it reads a "
               "skewed column. A tree doesn't: a single or boosted tree splits a column at the "
               "same rows either way, and a forest at almost the same.")
    table = replace(stages, title="Each model's preparation of its number columns",
                    data=_stage_as_shown(rows), caption=caption)
    return [table_or_collapsed_html(table),
            *_paragraphs([*profile.get(PREPARATION_REASONS, []), moves.PREPARATION_RULE]),
            f"<p>{report.guide_links(PREPARATION_ENTRIES, links)}</p>"]


def _with_rote_features_text(caption: str, rows: pd.DataFrame) -> str:
    """The `caption` of a table of lists, saying what a list without the rote features is where
    any of its `rows` is one."""
    if not rows["rote_features_left_out"].any():
        return caption
    return f"{caption} {ROTE_FEATURES_LEFT_OUT}"


def _list_choice_notes(rows: pd.DataFrame) -> list[str]:
    """What to know of each model's choice among the Predictor lists in `rows`, a stage's
    trials: which lists score alike, who kept every Predictor for its smallest score, and that
    the best of several flatters itself, where a shorter list was taken."""
    notes = []
    took: dict[str, int] = {}
    for model, tried in rows.groupby("stand_in", sort=False):
        notes += _alike_scores_notes(str(model), tried)
        chosen = tried[tried["chosen"].astype(bool)]
        if len(tried) < 2 or chosen.empty:
            continue
        if chosen["option"].iloc[0] != search.EVERY_PREDICTOR:
            took[str(model)] = len(tried)
        elif chosen["validation_score"].iloc[0] == tried["validation_score"].min():
            notes.append(f"{model} kept the full list (every Predictor), which had the "
                         "smallest Validation score.")
    return [*notes, _best_of_lists_text(took)]


def _alike_scores_notes(model: str, tried: pd.DataFrame) -> list[str]:
    """A sentence for each score, as the table shows it, that several of the lists `model`
    `tried` share. The reduced list is left out: it holds the full list's Predictors."""
    lists = tried[tried["option"] != search.REDUCED_LIST]
    names_by_score: dict[str, list[str]] = {}
    for option, score in zip(lists["option"], lists["validation_score"], strict=True):
        names_by_score.setdefault(number_text(score), []).append(str(option))
    return [f"For {model}, the lists {joined_as_list(names)} score the same, to the "
            "digits shown, though they hold different Predictors. That compares whole "
            "lists. It doesn't show that a Predictor only one of them holds has no use, "
            "since others can stand in for it."
            for names in names_by_score.values() if len(names) > 1]


def _listed_predictors_html(stages: ArtifactData, rows: pd.DataFrame) -> str:
    """The Predictors of each list in `rows`, one stage's trials of `stages`, behind a line
    that opens them: the first LISTED_PREDICTORS of each, with a link to the Data packet's
    file, which names them all. A list longer than that also names those of the model's full
    list it leaves out."""
    full_lists = {trial["stand_in"]: str(trial["predictors"]).split(", ")
                  for trial in rows.to_dict("records")
                  if trial["option"] == search.EVERY_PREDICTOR}
    items = []
    # A stage's table holds one row a trial, a count the search's budget bounds.
    for trial in rows.to_dict("records"):
        names = str(trial["predictors"]).split(", ")
        shown = ", ".join(names[:LISTED_PREDICTORS])
        if len(names) > LISTED_PREDICTORS:
            shown = f"{shown} and more"
            left_out = [name for name in full_lists.get(trial["stand_in"], [])
                        if name not in names]
            if left_out:
                more = " and more" if len(left_out) > LISTED_PREDICTORS else ""
                shown = (f"{shown}; it leaves out "
                         f"{', '.join(left_out[:LISTED_PREDICTORS])}{more}")
        items.append(f"<li>{page.escaped_text(trial['stand_in'])}, "
                     f"<code>{page.escaped_text(trial['option'])}</code>: "
                     f"{page.escaped_text(shown)}</li>")
    data_file = packet_path_of(stages, PACKET_FOLDER)[0]
    return page.collapsed(
        "The Predictors of each list: open to read",
        f"<p>Up to {number_text(LISTED_PREDICTORS)} are named for each list. The predictors "
        f"column of {page.packet_link(data_file)}, in the Data packet, names them all.</p>"
        f"<ul>{''.join(items)}</ul>")


def _best_of_lists_text(took: dict[str, int]) -> str:
    """The sentence on choosing the best of several Predictor lists, for the models that `took`
    another list than every Predictor, each with how many it tried; "" where none did."""
    if not took:
        return ""
    counts = list(took.values())
    tried = f"{number_text(counts[0])} different lists"
    if len(set(counts)) > 1:
        each = joined_as_list([f"{number_text(count)} for {model}"
                               for model, count in took.items()])
        tried = f"several different lists ({each})"
    return (f"The list {joined_as_list(list(took))} took was chosen from {tried}, and the best "
            "of several looks better than it is on the rows that chose it, so the check "
            "is the score on Confirmation, in the Report's Confirmation section. The paired "
            "interval doesn't allow for how many lists were tried.")


def _search_description(links: report.ReportLinks, target: str, skipped: bool,
                        compared: bool) -> str:
    """How the search compared options, including what the tables leave out and, where it
    `compared` Predictor lists, the predictors stage's own rule."""
    exception = ""
    if compared:
        exception = (f"{search.PREDICTOR_LIST_RULE} The paired interval is a "
                     f"{level_words(links.level, 'interval')} for the difference between the "
                     "two lists, not either list's own interval in the stage's table. The loss "
                     "is the Validation score that table shows. The models of a Family then "
                     "share one list by the same rule, from the Family's own best fits in "
                     "place of the stand-ins'. ")
    if skipped:
        but_predictors = ", except at the predictors stage" if compared else ""
        target_type = links.artifacts[artifact_id_of(PROFILE, target)].data["target_type"]
        measure = "The search score is the median miss."
        if target_type in CLASS_TYPES:
            measure = ("The search score is log loss across all classes. Each class's "
                       "leaderboard ranks models by the highest AUC for that class.")
        elif target_type in YES_NO_TYPES:
            measure = ("The search score is the negative of AUC, so a lower score means "
                       "a higher AUC.")
        return ("The search uses two stand-in models to compare a stage's options. "
                "The stage tables show only options each stand-in could score on Validation. "
                f"{measure} If a stand-in scores any options, it keeps the one with the "
                f"lowest score for later stages{but_predictors}. {exception}"
                "Even if the search skips a fit, the model's plain fit can still rank on "
                "its own Validation score. "
                "The successive halving counts include candidates without a score. Only "
                "the best third of those scored in a round, rounded up, could go on.")
    freezing_text = (
        "froze each stand-in's option with the smallest score before the next stage, "
        "even where the intervals overlap. ")
    if compared:
        freezing_text = (
            "froze one option for each stand-in before the next stage. At every "
            "stage but the predictors stage, that is the one with the smallest score, even "
            f"where the intervals overlap. {exception}")
    return ("The search tried each stage's options with two stand-in models. It scored "
            "each option on the Validation part by the measure the leaderboard ranks first, "
            f"counted so that a smaller score is better, and {freezing_text}"
            "Successive halving then tried settings for each model the search didn't leave "
            "out, on a small Training sample. "
            "In each round, the best third of the candidates, rounded up, "
            "went on to the next round, refitted on more Training rows where the Target "
            "had more to give.")


def _stage_as_shown(rows: pd.DataFrame) -> pd.DataFrame:
    """One stage's trials as its table shows them, each stand-in's choice marked "(frozen)",
    and for a stage of Predictor lists how many Predictors each holds, the components kNN reads
    them through, whether the rote features are left out of it, and its other names."""
    options = rows["option"].astype(str)
    # A stage's table holds one row a trial, a count the search's budget bounds.
    frozen = options.str.cat(others=[" (frozen)"] * len(options))
    options = options.where(~rows["chosen"].astype(bool), frozen)
    model = "stand-in model"
    if rows["stage"].isin([search.NEIGHBOUR_STAGE, moves.PREPARATION_STAGE]).all():
        model = "model"
    table = pd.DataFrame({model: rows["stand_in"].to_numpy(),
                          "option": options.to_numpy(),
                          "Validation score": rows["validation_score"].to_numpy(),
                          "interval low": rows["validation_low"].to_numpy(),
                          "interval high": rows["validation_high"].to_numpy()})
    if rows["predictor_count"].notna().all():
        table["Predictors"] = rows["predictor_count"].astype(int).to_numpy()
        if rows["components"].notna().any():
            table["components"] = ["" if np.isnan(count) else number_text(count)
                                   for count in rows["components"].astype(float)]
        if rows["rote_features_left_out"].any():
            table["rote features"] = np.where(rows["rote_features_left_out"].astype(bool),
                                              "left out", "")
        table["same list as"] = rows["same_list_as"].to_numpy()
    return table


def _search_path_figure(links: report.ReportLinks, target: str) -> str:
    """The best Validation score so far by scores asked for, drawn from the search's path."""
    source = links.artifacts[artifact_id_of(SEARCH_PATH, target)]
    path = SearchPath(
        fits_spent=source.data["fits_spent"].astype(int).tolist(),
        best_validation_scores=source.data["best_validation_score"].astype(float).tolist())
    chart = search_path_chart(path, artifact_id_of("graph:search-path", target),
                              drawn_for=drawn_from(links, source.id))
    return figure_drawn_from(chart, source, links)


def _winner_charts(profile: dict[str, object], links: report.ReportLinks,
                   prefixes: tuple[str, ...] = WINNER_PREFIXES) -> list[Chart]:
    """The winner's graphs `prefixes` names, drawn from the tables the Confirmation step
    saved: where it leads the runner-up, how often each model ranks first, and its
    predictions against the actual values; none where the step saved none."""
    target = str(profile["target"])
    lead = links.artifacts.get(artifact_id_of("table:winner-lead", target))
    if lead is None:
        return []
    stability = links.artifacts[artifact_id_of("table:winner-stability", target)]
    prediction = links.artifacts[artifact_id_of("table:winner-predictions", target)]
    return charts_from_tables(lead.data, stability.data, prediction.data, target,
                              target_type=profile["target_type"], rows=lead.n,
                              drawn_for=drawn_from(links, lead.id), prefixes=prefixes)


def _add_winner_graphs(profile: dict[str, object], links: report.ReportLinks) -> None:
    """Put the winner's graphs in the packet when publishing the comparison, but the
    predictions graph where the Diagnostics page draws it: a graph is drawn by one Topic."""
    prefixes = WINNER_PREFIXES
    if _predictions_diagnosed(profile, links):
        prefixes = tuple(prefix for prefix in prefixes if prefix != PREDICTIONS_PREFIX)
    for chart in _winner_charts(profile, links, prefixes):
        register_drawing(chart, links.drawn)


def _predictions_diagnosed(profile: dict[str, object], links: report.ReportLinks) -> bool:
    """Whether the Diagnostics page shows the winner's predictions graph, beside the Target's
    model checks: not where the run checked none of its models."""
    return artifact_id_of("table:model-checks", str(profile["target"])) in links.artifacts


def _winner_predictions_figure(profile: dict[str, object], links: report.ReportLinks) -> str:
    """The winner's predictions against the actual values, as a figure, for the Diagnostics
    page; empty where it shows no model checks of the Target or the step saved no graph."""
    if not _predictions_diagnosed(profile, links):
        return ""
    charts = _winner_charts(profile, links, (PREDICTIONS_PREFIX,))
    if not charts:
        return ""
    return add_figure(charts[0], links)


def _winner_warnings_of(target: str, links: report.ReportLinks,
                        suite: dict[str, object]) -> list[str]:
    """`target`'s selection warnings, each naming it, since the overview shows every Target's
    together; kept visible even if the comparison page is omitted."""
    poor_chances = _poor_chances_text(target, links)
    warnings = [poor_chances] if poor_chances else []
    observed = links.artifacts.get(artifact_id_of("test:winner-check-facts", target))
    if observed is None:
        return warnings
    lead = links.artifacts[artifact_id_of("table:winner-lead", target)]
    facts = WarningFacts(**observed.data)
    for warning in warnings_of(facts, lead.data, suite):
        # Any other warning opens on a name, kept as it is written.
        if warning.startswith((SEVERAL_AS_GOOD, OTHERS_AS_GOOD)):
            warning = inside_sentence(warning)
        warnings.append(f"For {target}, {warning}")
    return warnings


def _poor_chances_text(target: str, links: report.ReportLinks, card_id: str = "") -> str:
    """For a yes/no `target`, whose models are ranked by AUC, the warning that the chosen
    model's chances scored no better than the baseline's: its log loss on Validation isn't
    smaller. Empty where it is, where the baseline is the chosen model, for any other Target,
    and where `card_id` is given and isn't the chosen model's Model card."""
    board = links.artifacts.get(artifact_id_of("table:leaderboard", target))
    scored = links.artifacts.get(artifact_id_of("table:model-scores", target))
    if board is None or scored is None or "log_loss" not in scored.data:
        return ""
    pick = str(board.data["model"].iloc[0])
    if card_id and card_id != card_id_of(target, pick):
        return ""
    scores = scored.data.set_index("model")
    lost = float(scores.loc[pick, "log_loss"])
    baseline = float(scores.loc[scores["row"] == BASELINE_ROW, "log_loss"].iloc[0])
    if scores.loc[pick, "row"] == BASELINE_ROW or not lost >= baseline:
        return ""
    ruled_out = links.artifacts.get(artifact_id_of(RULED_OUT, target))
    kept = [] if ruled_out is None else [
        model["fit"] for model in ruled_out.data["models"] if not model["dropped"]]
    ranks = ("ranks rows better than chance on Validation, but the chances it predicts "
             "scored no better there")
    use = "Use it to put rows in order, and don't read"
    if pick not in kept:
        ranks = "predicts chances that scored no better on Validation"
        use = ("This run didn't test whether the order it puts rows in beats chance either. "
               "Don't read")
    return (f"For {target}, {pick}, the chosen model, {ranks} than {target}'s own shares, the "
            "shares of yes and no among the Training rows, which the baseline gives every "
            f"row. {use} its chances as probabilities, meaning how often such rows come out "
            "that way. Its log loss on Validation (how far the chances are from what "
            f"happened, so lower is better) was {number_text(lost)}, against the baseline's "
            f"{number_text(baseline)}.")


def _winner_warnings_html(warnings: list[str], links: report.ReportLinks) -> list[str]:
    """Link the last warning to the guide once per Target."""
    sentences = [page.escaped_text(sentence) for sentence in warnings]
    guide = "checking-the-winner"
    if sentences and guide in links.guide_titles:
        sentences[-1] += f" {report.guide_link(guide, links)}"
    return [f'<p class="warning">{sentence}</p>' for sentence in sentences]


def _leaderboards_html(inputs: StepInputs, links: report.ReportLinks, target: str,
                       views: list[_View], marks: dict[str, str]) -> list[str]:
    """Each view's leaderboard, showing as many slots as the Run file's `suite.leaderboard`
    names, each model whose settings changed marked (`marks`); none where the run wrote
    none."""
    size = leaderboard_slots_of(inputs.run_file)
    boards = [(links.artifacts.get(artifact_id_of("table:leaderboard", target, view.label)),
               view) for view in views]
    return [_leaderboard_html(board, view, size, links, marks) for board, view in boards
            if board is not None]


def _leaderboard_html(board: ArtifactData, view: _View, size: int,
                      links: report.ReportLinks, marks: dict[str, str]) -> str:
    """One view's leaderboard: its top `size` models with their intervals, families and marks,
    each family's best wherever it ranks, and what the ranking can't tell: the models tied
    with the winner, and a winner alone of its family among slots another family holds. A
    model whose settings changed carries a mark linking to its line (`marks`), and one that
    lacks a script says which. Each model's name links its life in the run log."""
    table = ranked_rows_of(board.data)
    top = shown_rows_of(board.data, size=size)
    leading = view.leading_measure
    cited = (f"The leaderboard of {view.whose}: the top {number_text(len(top))} of "
             f"{count_of(len(table), 'compared model')}, best first by "
             f"{ranking_rule_of(view.yes_no)}, each with its "
             f"{level_words(links.level, 'interval')} and its family (the kind of model it "
             "is); every model is in the Data packet")
    after_citation = [
        f"A model whose interval overlaps the winner's is marked as tied. The winner and the "
        f"best of each other family in the top {number_text(len(top))} are scored on the "
        'Confirmation part, on one set of resamples, and marked "Checked on Confirmation"; '
        "the winner stays the one chosen on the Validation part.", _ties_sentence(table),
        _lone_winner_sentence(top), _search_sentence(table), SIZES_SENTENCE]
    if "refusal" in board.data:
        refused = board.data[board.data["slot"].isna()]
        for reason, fits in refused.groupby("refusal", sort=False)["model"]:
            has = "has" if len(fits) == 1 else "have"
            after_citation.append(f"{joined_as_list(fits.tolist())} {has} no rank. {reason}")
    opening = " ".join([
        f"{page.escaped_text(cited)} {report.citation_chips([board.id], links)} "
        f'(<span class="n">n = {number_text(board.n)}</span> Validation rows).',
        *(page.escaped_text(sentence) for sentence in after_citation if sentence)])
    family_bests = table[table["family_best"]]
    searched = "plain_fit" in table and not table["plain_fit"].astype(bool).all()
    family_lists = _paragraphs([family_lists_sentence(board.data, searched)])
    named = identifiers_of(board.data)
    lacking = {name: _script_mark(identifier, links) for name, identifier in named.items()
               if no_script_text(links, identifier)}
    if lacking:
        opening += (" The scripts column marks each model that lacks a script in the Data "
                    "packet, and each mark links to the reason.")
    top_shown, bests_shown = (
        _with_model_links(_with_script_marks(_board_as_shown(rows, leading, searched),
                                             lacking), marks, named)
        for rows in (top, family_bests))
    return (f'<div class="numbers"><p>{opening} '
            f"{report.guide_links(('leaderboard',), links)}</p>"
            f'<div class="table-scroll">{page.data_table(top_shown)}</div>'
            f"{''.join(family_lists)}"
            f"<p>Each family's best, wherever it ranks, so no family hides behind the winner:"
            f'</p><div class="table-scroll">{page.data_table(bests_shown)}</div></div>')


def _script_mark(identifier: str, links: report.ReportLinks) -> page.HtmlCell:
    """Which scripts the model `identifier` lacks, linked to the reason: on its Model card, or
    where it has none, in its life in the run log."""
    text = no_script_text(links, identifier)
    card = f"{CARD_PREFIX}:{identifier}"
    if card in links.artifacts:
        return page.HtmlCell(html=page.link_html(f"#card:{card}", text))
    return page.HtmlCell(html=life_link(identifier, text))


def _with_script_marks(shown: pd.DataFrame, lacking: dict[str, page.HtmlCell]) -> pd.DataFrame:
    """The rows `shown` of a leaderboard, each model of `lacking` with its mark. The same rows
    where none lacks a script."""
    if not shown["model"].isin(lacking).any():
        return shown
    return shown.assign(
        scripts=shown["model"].map(lacking).fillna("has both"))


def family_lists_sentence(board: pd.DataFrame, searched: bool) -> str:
    """Which Predictor list each Family's searched models share and the fits that decided it;
    empty where the search chose none. Only a board that ranks a search's candidate
    (`searched`) has the column the sentence names."""
    if "family_list" not in board:
        return ""
    chosen = board[board["family_list"] != ""].drop_duplicates("family")
    if chosen.empty:
        return ""
    # One row a Family, of which the Model library has a few.
    each = [f"{row['family']}, the {row['family_list']} list (decided by "
            f"{row['family_list_decided_by']})" if row["family_list_decided_by"] else
            f"{row['family']}, the {row['family_list']} list (no fit had a score)"
            for row in chosen.to_dict("records")]
    where = ("The column \"family's list\" shows it, blank for a Family the search chose no "
             "list for." if searched else
             "This leaderboard ranks none of the models the search tried.")
    return (f"The search gave each Family one Predictor list. {where} "
            "Every model the search tried reads its Family's list, unless the Run file pins "
            "the model to another. A plain fit keeps the list it was fitted on. To choose, the "
            "search compared the Family's best fit on the full list (every Predictor) with its "
            "best fit on any other list. It kept the full list unless the other was shown "
            "better, or had the smaller loss where the two couldn't be compared. Where only "
            "one of the two had a score, it took that fit's list, and only that fit is named. "
            "Where another list had the smaller loss, \"The search's path\" gives the "
            f"comparison. {search.FAMILY_SAMPLE_NOTE} The lists: {'; '.join(each)}.")


def _board_as_shown(rows: pd.DataFrame, measure: str, searched: bool) -> pd.DataFrame:
    """Rows of a leaderboard as the page shows them: each slot, model and family, with the
    model's number in the run and its full name (none before EDA Helper 0.7), its leading
    `measure` with its interval, how many Predictors it reads, its size group and the best model
    that reads fewer with its score, and its marks; where the board holds a search's candidates
    (`searched`), whether each is the plain fit or the search's, and its choice at each
    stage of the search."""
    marks = np.where(rows["slot"] == 1, "winner",
                     np.where(rows["tied_with_winner"], "tied with the winner", ""))
    shown = pd.DataFrame({
        "slot": rows["slot"].to_numpy(), "model": rows["model"].to_numpy(),
        "family": rows["family"].to_numpy(), "Predictors": rows["predictor_count"].to_numpy(),
        "size group": rows["size_group"].to_numpy(), measure: rows[measure].to_numpy(),
        "interval low": rows[f"{measure}_low"].to_numpy(),
        "interval high": rows[f"{measure}_high"].to_numpy(), "against the winner": marks,
        "Confirmation": np.where(rows["checked_on_confirmation"], "Checked on Confirmation",
                                 ""),
        "best model with fewer Predictors": np.where(
            (rows["predictor_count"] > 0) & (rows["best_with_fewer"] == ""),
            "none used fewer", rows["best_with_fewer"]),
        f"{_measure_words(measure)} of that model with fewer Predictors":
            rows["score_with_fewer"].to_numpy()})
    if searched:
        shown["fit"] = np.where(rows["plain_fit"].astype(bool), "plain fit", "search")
        for stage in moves.STAGE_PINS:
            if stage in rows:
                # "Predictors" is the count's header.
                header = ("Predictor list" if stage == search.PREDICTORS_STAGE else
                          stage.replace("_", " "))
                shown[header] = rows[stage].astype(str).to_numpy()
        if "family_list" in rows:
            shown["family's list"] = rows["family_list"].to_numpy()
    if "number" in rows:
        shown["number and full name"] = list(
            map(number_and_name_of, rows["number"], rows["full_name"]))
    return shown


def _search_sentence(table: pd.DataFrame) -> str:
    """What a leaderboard holding the search's candidates says of them: that the plain fit is
    ranked beside them and checked on the Confirmation part wherever it ranks; empty where
    every model is a plain fit."""
    if "plain_fit" not in table or table["plain_fit"].astype(bool).all():
        return ""
    return ("Beside each model's plain fit, fitted on the Run file's choices and the Proposals "
            "accepted, the board ranks the guided search's candidates, each marked with its "
            "choice at each stage of the search. A plain fit competes on its own score, "
            "whichever Predictor list the search kept, so a list the search didn't keep can "
            "still rank first here. The best plain fit is checked on the "
            "Confirmation part too, wherever it ranks, so the search's gain over it is "
            "measured there.")


def _ties_sentence(table: pd.DataFrame) -> str:
    """What a leaderboard's ties mean: the slots the Validation part can't rank; empty where no
    model is tied with the winner."""
    tied = table.loc[table["tied_with_winner"], "slot"].tolist()
    if not tied:
        return ""
    if tied == list(range(2, len(tied) + 2)):
        return (f"In the top {number_text(len(tied) + 1)}, each model's interval overlaps the "
                "winner's; the Validation part can't rank them.")
    return (f"The intervals of the {count_of(len(tied), 'model')} marked tied with the winner "
            "overlap the winner's; the Validation part can't rank them.")


def _lone_winner_sentence(top: pd.DataFrame) -> str:
    """Where the winner is the only one of its family in the leaderboard's `top` slots and
    another family holds most of them, that said plainly; empty otherwise."""
    winner, others = top.iloc[0], top.iloc[1:]
    if others.empty or (others["family"] == winner["family"]).any():
        return ""
    family = others["family"].value_counts().index[0]
    slots = others.loc[others["family"] == family, "slot"].astype(int).tolist()
    if len(slots) <= len(top) / 2:
        return ""
    held = f"slots {joined_as_list([number_text(slot) for slot in slots])}"
    if slots == list(range(slots[0], slots[-1] + 1)):
        held = f"slots {number_text(slots[0])} to {number_text(slots[-1])}"
    return (f"The {family} family holds {held}; the winner, {winner['model']}, of the "
            f"{winner['family']} family, is the only one of its family in the top "
            f"{number_text(len(top))}, and may be tuned to these rows.")
