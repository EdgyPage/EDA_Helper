"""The *Models* part of each Target's section in explore's Report: the Predictors each list
reads, each model's misses on the Validation part against the baseline (drawn), the scores
and their confusion matrices or error distributions, the checks with their Proposals, the
fills, and each fit's details. The leaderboards, the settings and interactions, and the curves
are written by their siblings `report_explore_leaderboards`, `report_explore_settings` and
`report_explore_curves`.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from . import intervals, page, report
from .report_figures import (
    add_figure, artifact_table_html, collapsed_table, drawn_from, figure_drawn_from,
    source_sentence, table_or_collapsed_html,
)
from .report_results import TRANSFORM_PROPOSAL_PREFIX, decision_of
from .report_statements import proposal_html
from .artifacts import artifact_id_of
from .cache import Histogram
from .charts_distributions import histogram_chart_of, in_units_of
from .charts_findings import model_errors_chart
from .records import ArtifactData, LineageEntry, Proposal, StepInputs
from .report_explore_curves import (
    _cost_curve_html, _cost_decision_html, _learning_curves_html, _model_curves_html,
)
from .report_explore_features import _features_html
from .report_explore_leaderboards import (
    _add_winner_graphs, _leaderboards_html, _winner_warnings_html, _winner_warnings_of,
)
from .report_explore_node_gains import (
    _graph_nodes_html, _no_node_gains_html, _node_gains_html,
)
from .report_explore_settings import (
    _changed_settings_of, _interactions_html, _setting_marks_of, _settings_lines,
    _with_model_links, identifiers_of,
)
from .report_explore_shared import (
    CLASS_TYPES, CONFIRMATION_PART, MODELS, NOT_COMPARED_ROWS, VALIDATION_PART, YES_NO_TYPES,
    _View, _artifacts_from, _with_columns_as_code, how_computed,
)
from .run_plan import BASELINE_ROW
from .segments import BEST_MODELS_PREFIX
from .steps_explore import MODELS_PROFILE, RULED_OUT
from .steps_explore_model_rows import WEIGHTS_SENTENCE
from .steps_explore_model_costs import COST_DECISION
from .steps_explore_model_details import SCORE_DETAIL_IDS, _pooled_levels_id
from .steps_explore_model_fills import FILL_WARNING
from .steps_explore_model_sizes import SIZE_GROUPS, SMALLEST_LISTS
from .steps_explore_model_time_to_event import HORIZON_CALIBRATION
from .suite_models import BAYESIAN_NETWORK_ROW
from .text import number_text, percent_text
from .wording import count_of, level_words, noun_of_list


# The Statistics guide entry on the fills a model reads, which the fills link once the guide
# page holds it.
FILL_ENTRY = "filling-missing-values"
# The Statistics guide's entries this part links.
MODEL_ENTRIES = ("baseline-model", "skill-against-baseline", "unit-resampled-interval",
                 "why-no-stepwise")
# The entries of the measures beside the misses' spread: a number Target's, with its error
# distribution's, and a Target of classes'.
NUMBER_SCORE_ENTRIES = ("mae-and-rmse", "r-squared", "why-no-mean-for-skewed-data",
                        "error-distribution", "freedman-diaconis-bins")
CLASS_SCORE_ENTRIES = ("confusion-matrix", "accuracy-and-balanced-accuracy",
                       "precision-recall-f1", "log-loss")
# The start of the id of the Confirmation part's scores table.
CONFIRMATION_SCORES = "table:confirmation-scores-"


# --- Models -----------------------------------------------------------------------------------


def _models_html(inputs: StepInputs, links: report.ReportLinks, lineage: list[LineageEntry],
                 profile: dict[str, object], views: list[_View]) -> str:
    """Compare candidate scores and fit settings on Validation."""
    target = str(profile["target"])
    if profile["time_to_event"] is not None:
        return _time_to_event_models_html(inputs, links, profile)
    scores = links.artifacts.get(artifact_id_of("table:model-scores", target))
    fitted = [] if scores is None else [str(row) for row in scores.data["row"].unique()]
    changed = _changed_settings_of(inputs.run_file, fitted)
    shown = _settings_lines(changed, target)
    shown.append(_models_opening_html(profile, links))
    shown += _model_lists_html(links, lineage, target)
    setup = links.artifacts.get(artifact_id_of(MODELS_PROFILE, target))
    if setup is not None and setup.data["weights"] is not None:
        shown.append(f"<p>{page.escaped_text(WEIGHTS_SENTENCE)}</p>")
    rows = links.artifacts.get(artifact_id_of("table:model-rows", target))
    if rows is not None:
        shown.append(artifact_table_html(rows))
    if scores is not None:
        marks = _setting_marks_of(changed, fitted, target)
        shown += [_errors_figure(scores, view, links) for view in views]
        shown.append(_not_compared_sentence(scores))
        linked = _with_model_links(scores.data, marks)
        shown.append(table_or_collapsed_html(replace(scores, data=linked)))
        shown += _leaderboards_html(inputs, links, target, views, marks)
        shown += [_size_groups_html(links, target, view) for view in views]
        shown.append(_smallest_lists_html(links, target))
        shown.append(_graph_nodes_html(links, target))
        shown.append(_node_gains_html(inputs, links, profile))
    _add_winner_graphs(profile, links)
    warnings = _winner_warnings_of(target, links, inputs.run_file.get("suite", {}))
    shown += _winner_warnings_html(warnings, links)
    shown += _fit_details_html(inputs, target)
    return "\n".join(shown)


def _size_groups_html(links: report.ReportLinks, target: str, view: _View) -> str:
    """The best model of each size group on one view's leaderboard; empty where the run saved
    none."""
    groups = links.artifacts.get(artifact_id_of(SIZE_GROUPS, target, view.label))
    if groups is None:
        return ""
    table = groups.data
    shown = pd.DataFrame({
        "size group": table["size_group"], "best model": table["model"],
        "Predictors": table["predictor_count"], **_differences_shown(table, "model"),
        "against the best": np.where(table["within_best"], "not shown worse",
                                     "shown worse on these rows")})
    # The first row is the best model itself.
    shown.loc[0, "against the best"] = "the best"
    # One Unit gives no interval, so nothing to judge by.
    shown.loc[table["loss_less_best_low"].isna(), "against the best"] = "no interval"
    return table_or_collapsed_html(replace(groups, data=shown))


def _differences_shown(table: pd.DataFrame, compared: str) -> dict[str, pd.Series]:
    """A table's loss less that of the best model or list (`compared`), with its interval,
    under the headers the page shows."""
    return {f"loss minus the best {compared}'s": table["loss_less_best"],
            "interval low": table["loss_less_best_low"],
            "interval high": table["loss_less_best_high"]}


def _smallest_lists_html(links: report.ReportLinks, target: str) -> str:
    """Each searched model's smallest list that scores about as well as its best, with the rule;
    empty where the search scored none."""
    lists = links.artifacts.get(artifact_id_of(SMALLEST_LISTS, target))
    if lists is None:
        return ""
    table = lists.data
    shown = pd.DataFrame({
        "model": table["model"], "best list": table["best_list"],
        "Predictors in best": table["best_count"], "best loss": table["best_loss"],
        "best loss plus one standard error": table["cutoff_loss"],
        "smallest list": table["smallest_list"],
        "Predictors in smallest": table["smallest_count"],
        "smallest list's loss": table["smallest_loss"],
        **_differences_shown(table, "list"),
        "to have the smallest list, in suite.pin": table["pin"]})
    rule = page.escaped_text(
        "A model's smallest list is the one with the fewest Predictors whose Validation "
        "loss is within one standard error (how far a score tends to move by chance alone) "
        "of its best list's. The best list is the one with the smallest loss here, which "
        "need not be the list the search kept. The smallest list shows how few Predictors "
        "scored about as well on these rows, and it is never the pick. It need not be the "
        "shortest list tried: a shorter one whose loss is more than one standard error "
        "above the best list's is passed over. In trials on 160 made-up samples, gradient "
        "boosting's smallest list was shorter than its best one in 55, and in 14 of those "
        "it did worse on new rows than one standard error allows. For k-nearest neighbours "
        "that was 11 of 31. A model not named here isn't shown to be safer. The table "
        "includes fits the search tried and the leaderboard doesn't rank, so a list here "
        "can score better than every ranked model. One list's name can have two counts, "
        "since the search's other choices can add columns to a list or leave some out, such"
        " as the columns the Toolbox made from its Predictors. The last column names those "
        "choices too, to copy into the Run file's suite.pin. There, \"features\" is the "
        "choice on rote features and \"fills\" the one on missing values. A cell that names "
        "only \"predictors\" is complete: a pin takes the plain fit's choice for anything it "
        "leaves out.")
    every_list = ""
    if artifact_id_of(RULED_OUT, target) in links.artifacts:
        link = page.link_html("#ruled-out", "What explore left out")
        every_list = (f" {link} gives every list with how many Predictors it holds, in its "
                      "table \"The Predictor lists the search tried\".")
    return (f"<p>{rule}{every_list} {report.guide_links(('one-se-rule',), links)}</p>"
            f"{table_or_collapsed_html(replace(lists, data=shown))}")


def _design_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    """Predictor changes used by the models."""
    shown = []
    for model in ("", BAYESIAN_NETWORK_ROW):
        pooled = links.artifacts.get(_pooled_levels_id(target, model))
        if pooled is not None:
            shown.append(table_or_collapsed_html(pooled))
    shown += _fills_html(inputs, links, target)
    shown += _features_html(inputs, links, target)
    shown += _interactions_html(inputs, links, target)
    return shown


def _evaluation_html(inputs: StepInputs, links: report.ReportLinks,
                     profile: dict[str, object], views: list[_View]) -> str:
    """Validation errors and calibration, with selection left to the comparison."""
    target = str(profile["target"])
    if profile["time_to_event"] is not None:
        calibration = links.artifacts[artifact_id_of(HORIZON_CALIBRATION, target)]
        board = links.artifacts[artifact_id_of("table:leaderboard", target)]
        winner = board.data.iloc[0]
        horizons = _horizons_sentence(calibration.data, winner["model"], links.level)
        return f"<p>{page.escaped_text(horizons)}</p>{table_or_collapsed_html(calibration)}"
    shown = [_models_opening_html(profile, links)]
    scores = links.artifacts.get(artifact_id_of("table:model-scores", target))
    if scores is not None:
        models = [str(model) for model in scores.data["model"].unique()]
        shown += _score_details_html(links, target, VALIDATION_PART, models,
                                     _chosen_models_of(links, target, views))
        shown += _cost_decision_html(inputs, links, MODELS,
                                     artifact_id_of(COST_DECISION, target))
        shown += _cost_curve_html(inputs, links, target)
    shown += _model_curves_html(inputs, links, target,
                                yes_no=profile["target_type"] == "boolean")
    shown += _learning_curves_html(inputs, links, target)
    return "\n".join(shown)


# --- A time-to-event Target's models ----------------------------------------------------------

# The Statistics guide's entries a time-to-event Target's models part links.
TIME_TO_EVENT_ENTRIES = ("cox", "concordance", "baseline-model", "kaplan-meier",
                         "unit-resampled-interval")
TIME_TO_EVENT_OPENING = (
    "explore fits the Cox proportional hazards model on each list of Predictors, on the "
    "Training part, beside the baseline: one Kaplan-Meier curve over every Training Unit, "
    "which gives each Unit the same risk. Each is scored on the Validation part by Harrell's "
    "C, the share of pairs of Units whose order of events the model's risk gets right: 0.5 is "
    "a coin's toss, which the baseline scores by design, and 1 orders every pair.")


def _time_to_event_models_html(inputs: StepInputs, links: report.ReportLinks,
                               profile: dict[str, object]) -> str:
    """A time-to-event Target's models: what they are and how Harrell's C scores them, the
    scores, the leaderboard with the winner read against the baseline, any warnings, the Nodes
    of a Causal graph it reads and why it doesn't show what each Node adds."""
    target = str(profile["target"])
    level = intervals.confidence_of(inputs.run_file)
    scores, board = (
        links.artifacts[artifact_id_of(prefix, target)]
        for prefix in ("table:model-scores", "table:leaderboard"))
    winner = board.data.iloc[0]
    shown = [f"<p>{page.escaped_text(TIME_TO_EVENT_OPENING)} "
             f"{report.guide_links(TIME_TO_EVENT_ENTRIES, links)}</p>",
             table_or_collapsed_html(scores),
             f"<p>{page.escaped_text(_harrell_c_sentence(winner, level))}</p>",
             table_or_collapsed_html(replace(board, data=_with_model_links(
                 board.data, {}, identifiers_of(board.data))))]
    warned = links.artifacts.get(artifact_id_of("table:model-warnings", target))
    if warned is not None:
        shown.append(table_or_collapsed_html(warned))
    shown.append(_graph_nodes_html(links, target))
    shown.append(_no_node_gains_html(profile, links))
    return "\n".join(shown)


def _harrell_c_sentence(winner: pd.Series, level: float) -> str:
    """The leaderboard's winner, by Harrell's C, read against the baseline's 0.5."""
    c = (f"Harrell's C of {number_text(winner['harrell_c'])} "
         f"({intervals.level_text(level)} interval {number_text(winner['harrell_c_low'])} to "
         f"{number_text(winner['harrell_c_high'])})")
    if winner["harrell_c_low"] > 0.5:
        return (f"{winner['model']} scores the highest {c}, above "
                "the baseline's 0.5: its Predictors order which Units have the event sooner "
                "better than chance.")
    return (f"The best model, {winner['model']}, scores a {c}, an interval that reaches the "
            "baseline's 0.5, so its Predictors don't show which Units have the event sooner.")


def _horizons_sentence(calibration: pd.DataFrame, model: str, level: float) -> str:
    """The calibration of `model` at each horizon, in words: its predicted share of the
    Validation Units without the event by then against the share they showed, and why there is
    no share past the last day followed."""
    said = []
    for row in calibration[calibration["model"] == model].to_dict("records"):
        day = f"at {number_text(row['horizon'])} days"
        if np.isnan(row["predicted"]) and np.isnan(row["observed"]):
            said.append(f"{day}, no share, as neither the Training nor the Validation Units "
                        "were followed that long")
            continue
        if np.isnan(row["predicted"]):
            predicted = ("no share predicted, as that is past the last day a Training Unit was "
                         "followed,")
        else:
            predicted = f"{percent_text(row['predicted'])} predicted"
        if np.isnan(row["observed"]):
            observed = ("no share observed, as that is past the last day a Validation Unit "
                        "was followed")
        else:
            level_words = intervals.level_text(level)
            observed = (f"{percent_text(row['observed'])} observed ({level_words} band "
                        f"{percent_text(row['lower'])} to {percent_text(row['upper'])})")
        said.append(f"{day}, {predicted} against {observed}")
    return (f"How many of the Validation Units {model} predicts are still without the event, "
            f"against the Kaplan-Meier share they showed: {'; '.join(said)}. Where a "
            "band is given, these Units don't show a prediction inside it to be wrong.")


def _models_opening_html(profile: dict[str, object], links: report.ReportLinks) -> str:
    """What the models are scored by, the misses' spread leading, and why; the measures
    beside it for the Target's type; and the guide entries of each."""
    entries = MODEL_ENTRIES + CLASS_SCORE_ENTRIES
    measures = ("The scores lead with each model's AUC and calibration, for each class "
                "against the rest where there are several, never one mean score alone. Beside "
                "them sit accuracy, balanced accuracy and each class's precision, recall and "
                "F1, read from each row's predicted class, its most likely class (yes where "
                "the chance of a yes is 0.5 or more), which each model's confusion matrix "
                "shows; and log loss, read from the chances themselves.")
    if str(profile["target_type"]) not in (*CLASS_TYPES, *YES_NO_TYPES):
        entries = MODEL_ENTRIES + NUMBER_SCORE_ENTRIES
        measures = ("The scores lead with the spread of each model's misses, its median and "
                    "90th-percentile miss, never one mean score alone. Beside them sit the "
                    "mean absolute error, the root mean squared error and R², the share of the "
                    "Target's spread the model explains. A few large misses, which a skewed "
                    "Target has, pull those three, so the medians lead. Each model's errors, "
                    "actual less predicted, are shown whole too: their percentiles, and a "
                    "histogram for each model chosen on the Validation part.")
    opening = "Every model is fitted on the Training part and scored on the Validation part"
    setup = links.artifacts.get(artifact_id_of(MODELS_PROFILE, str(profile["target"])))
    if setup is not None and setup.data.get("refusals"):
        opening = ("Every model is fitted on the Training part. The comparison leaves out "
                   "fits the search refused, or whose predicted chances are missing. The "
                   "remaining fits are scored on "
                   "the Validation part")
    return (f"<p>{opening}, "
            f"each measure with a {level_words(links.level, 'interval')} resampling whole "
            "Units, all of a model's "
            f"measures read from the same resamples. {measures} Skill is measured against the "
            "baseline model. Full and pruned models are both shown, never picked between by a "
            f"p-value. {report.guide_links(entries, links)}</p>")


def _chosen_models_of(links: report.ReportLinks, target: str, views: list[_View]) -> list[str]:
    """The models chosen on the Validation part, the best overall and in each Segment, for
    every view, each once, as the best-models tables name them; none where they aren't
    written."""
    chosen = []
    for view in views:
        best = links.artifacts.get(artifact_id_of(BEST_MODELS_PREFIX, target, view.label))
        if best is not None:
            chosen += [str(model) for model in best.data["best_model"]]
    return list(dict.fromkeys(chosen))


def _score_details_html(links: report.ReportLinks, target: str, part_name: str,
                        matrix_models: list[str], chosen: list[str]) -> list[str]:
    """What the scores' table can't show in one number, on the part `part_name`: the
    confusion matrix of each of `matrix_models`, collapsed on the Validation part, where
    every model's is shown, or the error distribution, its percentiles and a histogram of
    each of the `chosen` models."""
    ids = SCORE_DETAIL_IDS[part_name.lower()]
    matrices = [links.artifacts.get(artifact_id_of(ids.confusion, target, model))
                for model in matrix_models]
    tables = "".join(artifact_table_html(matrix) for matrix in matrices
                     if matrix is not None)
    shown = []
    if tables and part_name == VALIDATION_PART:
        shown.append(page.collapsed(f"Each model's confusion matrix on the {part_name} part: "
                                    "open to read", tables))
    elif tables:
        shown.append(tables)
    percentiles = links.artifacts.get(artifact_id_of(ids.error_percentiles, target))
    if percentiles is None:
        return shown
    shown.append(table_or_collapsed_html(percentiles))
    bins = links.artifacts[artifact_id_of(ids.error_bins, target)]
    shown += [_error_histogram(bins, target, model, links, part_name) for model in chosen]
    return shown


def _error_histogram(bins: ArtifactData, target: str, model: str, links: report.ReportLinks,
                     part_name: str) -> str:
    """The histogram of `model`'s errors for `target` on the part `part_name`, drawn with
    the histogram chart from the bins the step counted, whose file its caption links; nothing
    where the bins hold none for the model."""
    rows = bins.data[bins.data["model"].astype(str) == model]
    if len(rows) == 0:
        return ""
    edges = np.append(rows["bin start"].to_numpy(dtype=float), float(rows["bin end"].iloc[-1]))
    counts = rows["rows"].to_numpy(dtype=np.int64)
    histogram = Histogram(edges=edges, counts=counts, n=int(counts.sum()),
                          rule=str(rows["bins"].iloc[0]))
    drawn = drawn_from(links, bins.id)
    chart = histogram_chart_of(
        histogram, histogram.n, f"error from {model}",
        artifact_id_of(SCORE_DETAIL_IDS[part_name.lower()].error_histogram, target, model),
        drawn_for=drawn,
        x_title=in_units_of(f"{target}'s actual less predicted value", target, drawn),
        added_caption=(f"Each error is {target}'s actual value less {model}'s prediction, on "
                       f"the {part_name} part: above 0 where the model predicts too low. "
                       f"{source_sentence('Bins', bins.id)}"))
    return add_figure(chart, links, sources=[bins])


def _model_lists_html(links: report.ReportLinks, lineage: list[LineageEntry],
                      target: str) -> list[str]:
    """Each list of Predictors the models read, full and pruned, saying which Predictors were
    transformed and why; and the models added beyond those always run."""
    setup = links.artifacts.get(artifact_id_of(MODELS_PROFILE, target))
    if setup is None:
        return []
    shown = []
    for name, predictors in setup.data["predictor_sets"].items():
        shown.append(f"<p>The {page.escaped_text(noun_of_list('models', name))} read "
                     f"{count_of(len(predictors), 'Predictor')}:</p>")
        shown.append(model_predictors_html([str(column) for column in predictors],
                                           lineage, links))
    if "pruned" not in setup.data["predictor_sets"]:
        sentence = "No pruning Decision drops a Predictor"
        if len(setup.data["predictor_sets"]) == 1:
            sentence += ", so only the full models are fitted"
        shown.append(f"<p>{sentence}.</p>")
    added = setup.data["added"]
    if added:
        shown.append("<p>Models added beyond those always run, by name in the Run file's "
                     "suite or by an accepted model Proposal: "
                     f"{page.escaped_text(', '.join(str(name) for name in added))}.</p>")
    return shown


def model_predictors_html(predictors: list[str], lineage: list[LineageEntry],
                          links: report.ReportLinks) -> str:
    """A model's Predictors, each linking its Lineage, saying which were transformed and
    which were left as they were, and why, from each Predictor's own Lineage entries on a
    transform's Proposal; a model on a mix of the two says so first."""
    items = []
    kinds = set()
    for predictor in predictors:
        kind, reason = _transform_of(predictor, lineage, predictors)
        kinds.add(kind)
        items.append(f"<li>{report.predictor_link(predictor)} ({kind}): "
                     f"{page.escaped_text(reason)}</li>")
    opening = "This model's Predictors, and whether each was transformed:"
    if "transformed" in kinds and len(kinds) > 1:
        opening = ("Some of this model's Predictors were transformed (such as by a log) and "
                   "some were not, so their coefficients are in different units and can't be "
                   "compared by size. Which is which, and why:")
    return f'<div class="model-predictors"><p>{opening}</p><ul>{"".join(items)}</ul></div>'


def _transform_of(predictor: str, lineage: list[LineageEntry],
                  predictors: list[str]) -> tuple[str, str]:
    """Whether `predictor` was "transformed", "left as it was" when a transform was offered,
    or read as it was, with the reason its Lineage gives. A transform's column is made beside
    the column it was offered for, which stays: that column's reason names the one made and says
    whether the model, which reads `predictors`, reads it too."""
    proposal_id = f"{TRANSFORM_PROPOSAL_PREFIX}{predictor}"
    for entry in reversed(lineage):
        on_a_transform = (entry.decision_id is not None
                          and entry.decision_id.startswith(TRANSFORM_PROPOSAL_PREFIX))
        if entry.column == predictor and on_a_transform:
            if entry.left_as_it_was:
                return "left as it was", entry.reason
            return "transformed", entry.reason
        if entry.decision_id == proposal_id and not entry.left_as_it_was:
            is_read = "reads too" if entry.column in predictors else "doesn't read"
            return ("used as it was read", "its transform is a column of its own, "
                    f"{entry.column}, which this model {is_read}")
    return "used as it was read", "no transform was offered for it"


def _errors_figure(scores: ArtifactData, view: _View, links: report.ReportLinks) -> str:
    """Each compared model's misses for one view, drawn with `charts_findings`' model errors
    from the scores table `scores` (the Validation part's, or the Confirmation part's): each
    model's spread beside the baseline's, never one mean score; empty where the table holds no
    baseline."""
    table = scores.data
    shown = table[(table["class"].astype(str) == view.label)
                  & ~table["row"].isin(NOT_COMPARED_ROWS)]
    # Each model's row as the one row of a table, as a Segment table's overall row reads.
    tables = {str(row["model"]): pd.DataFrame([row]).drop(columns="model")
              for row in shown.to_dict("records")}
    baselines = [str(row["model"]) for row in shown.to_dict("records")
                 if row["row"] == BASELINE_ROW]
    if not tables or not baselines:
        return ""
    graph_id = artifact_id_of(scores.id.replace("table:", "graph:", 1), view.label)
    part = VALIDATION_PART
    if scores.id.startswith(CONFIRMATION_SCORES):
        part = CONFIRMATION_PART
    chart = model_errors_chart(tables, baselines[0], view.whose, graph_id, yes_no=view.yes_no,
                               drawn_for=drawn_from(links, scores.id),
                               part=part)
    return figure_drawn_from(chart, scores, links)


def _not_compared_sentence(scores: ArtifactData) -> str:
    """Which scored models no view compares, and why; empty where none was scored."""
    names = [str(name) for name in scores.data.loc[scores.data["row"].isin(NOT_COMPARED_ROWS),
                                                   "model"].drop_duplicates()]
    if not names:
        return ""
    return (f"<p>{page.escaped_text(', '.join(names))} aim at the 90th percentile of the "
            "Target, above its middle on purpose, so they aren't drawn or compared with the "
            "rest; their scores are in the table.</p>")


def _checks_html(inputs: StepInputs, links: report.ReportLinks,
                 profile: dict[str, object]) -> list[str]:
    """The checks that propose more models: each one not proposed with its reason, the
    column names in it set as code, then each model Proposal with its evidence and Decision,
    and the checks' table."""
    target = str(profile["target"])
    checks = links.artifacts.get(artifact_id_of("table:model-checks", target))
    if checks is None:
        return []
    columns = [target, *profile["predictors"]]
    shown = ["<p>Each check that can propose a model beyond those a default run fits: a model "
             "is added only once a Decision accepts its Proposal, never switched "
             "silently.</p>"]
    items = [f"<li><b>{page.escaped_text(str(row['model']))}</b>, not proposed: "
             f"{_with_columns_as_code(str(row['reason']), columns)}</li>"
             for row in checks.data.to_dict("records") if not row["proposed"]]
    if items:
        shown.append(f"<ul>{''.join(items)}</ul>")
    for proposal in _model_proposals_of(inputs, target):
        shown.append(proposal_html(proposal, decision_of(proposal.id, inputs),
                                   links))
    shown.append(collapsed_table(checks))
    warnings = links.artifacts.get(artifact_id_of("table:model-warnings", target))
    if warnings is not None:
        items = "".join(f"<li>{_with_columns_as_code(str(warning), columns)}</li>"
                        for warning in warnings.data["warning"])
        shown.append(f"<p>Warnings from fitting the models:</p><ul>{items}</ul>"
                     f"<p>Evidence: {report.citation_chips([warnings.id], links)}</p>")
    return shown


def _fills_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    """The fills the models read, as a table with the warning naming each indicator left out
    since it never varies on Training, and the fill Proposal with its evidence and
    Decision, then the table of the rows each Predictor costs, which it cites, where the step
    made one; nothing where it did neither. Either links the Statistics guide's entry on
    fills where the guide page holds it, since a link to an entry it lacks would open
    nothing."""
    shown = []
    fills = links.artifacts.get(artifact_id_of("table:model-fills", target))
    if fills is not None:
        shown.append(table_or_collapsed_html(fills))
    warning = links.artifacts.get(artifact_id_of(FILL_WARNING, target))
    if warning is not None:
        shown.append(f'<p class="warning">{page.escaped_text(warning.data["warning"])}</p>')
    for proposal in inputs.earlier[MODELS].proposals:
        if proposal.id == f"fill:{target}":
            shown.append(proposal_html(proposal, decision_of(proposal.id, inputs),
                                       links))
            shown += [collapsed_table(links.artifacts[cited])
                      for cited in proposal.artifact_ids]
    if shown and FILL_ENTRY in links.guide_titles:
        shown.append(f"<p>{report.guide_links((FILL_ENTRY,), links)}</p>")
    return shown


def _model_proposals_of(inputs: StepInputs, target: str) -> list[Proposal]:
    """The model Proposals of `target`, `model:<target>:<row>`."""
    return [proposal for proposal in inputs.earlier[MODELS].proposals
            if proposal.id.startswith(f"model:{target}:")]


def _fit_details_html(inputs: StepInputs, target: str) -> list[str]:
    """Each fit's details, collapsed: the coefficients, the trees' splits, the elastic net's
    intervals, the calibration bands; and the pairs a tree splits on together, as candidates
    for a combination."""
    shown = []
    candidates = _artifacts_from(inputs, MODELS, artifact_id_of("table:combination-candidates",
                                                               target))
    for artifact in candidates:
        shown.append("<p>Pairs of Predictors a shallow tree splits on one below the other: "
                     "candidates for a combination you may write in the Run file's "
                     "combinations, which prepare would make.</p>")
        shown.append(artifact_table_html(artifact))
    details = []
    for prefix in ("table:coefficients", "table:tree", "table:elastic-net-intervals",
                   "table:calibration"):
        details += _artifacts_from(inputs, MODELS, artifact_id_of(prefix, target))
    if details:
        shown.append(how_computed(details))
    return shown


