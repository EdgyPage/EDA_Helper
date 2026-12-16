"""The *Models* part of each Target's section in explore's Report: the Predictors each list
reads, each model's misses on the Validation part against the baseline (drawn), the
leaderboards with the settings the Run file changed, the scores and their confusion matrices
or error distributions, the interactions, the model and learning curves, the checks with their
Proposals, the fills, and each fit's details.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from . import interactions, intervals, page, report, search
from .artifacts import artifact_id_of
from .cache import Histogram
from .charts_distributions import Chart, histogram_chart_of, in_units_of
from .charts_findings import model_errors_chart
from .charts_models import (
    cost_curve_chart, learning_curve_chart, model_curve_chart, search_path_chart,
)
from .charts_winner import charts_from_tables
from .costs import reads_setting
from .records import (
    ArtifactData, CostCurve, LearningCurve, LineageEntry, ModelCurve, Proposal, SearchPath,
    StepInputs,
)
from .report_explore_features import _features_html
from .report_explore_shared import (
    CLASS_TYPES, CONFIRMATION_PART, MODELS, NOT_COMPARED_ROWS, VALIDATION_PART,
    YES_NO_TYPES, _View, _artifacts_from, _collapsed_table, _figure_drawn_from,
    _guide_links, _table_html, _with_columns_as_code,
)
from .run_file import SAMPLE_ROWS_SETTING, SETTINGS, ModelSetting
from .run_plan import BASELINE_ROW, FITTED_MODEL_NAME
from .segments import (BEST_MODELS_PREFIX, leaderboard_slots_of, ranking_measures_of,
                       ranking_rule_of)
from .steps_explore import (
    MODELS_PROFILE, SEARCH_PATH, SEARCH_PROFILE, SEARCH_RUNGS, SEARCH_STAGES,
)
from .steps_explore_interactions import (
    ACCEPTED_INTERACTIONS, INTERACTION_SCREEN, INTERACTION_TESTS,
    tried_with_interactions_sentence,
)
from .steps_explore_model_rows import WEIGHTS_SENTENCE
from .steps_explore_models import (
    COST_CURVE, COST_CURVE_GRAPH, COST_DECISION, FILL_WARNING, HORIZON_CALIBRATION,
    LEARNING_CURVE_DATA,
    MODEL_CURVE_DATA, SCORE_DETAIL_IDS, _pooled_levels_id, _cost_units_of,
)
from .suite_models import BAYESIAN_NETWORK_ROW, model_row
from .text import number_text, percent_text
from .winner_checks import WarningFacts, warnings_of
from .wording import count_of, joined_as_list, level_words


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
        return _time_to_event_models_html(inputs, links, target)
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
        shown.append(report.artifact_table_html(rows))
    if scores is not None:
        marks = _setting_marks_of(changed, fitted, target)
        shown += [_errors_figure(scores, view, links) for view in views]
        shown.append(_not_compared_sentence(scores))
        linked = _with_setting_links(scores.data, marks)
        shown.append(_table_html(replace(scores, data=linked)))
        shown += _leaderboards_html(inputs, links, target, views, marks)
    _add_winner_graphs(profile, links)
    warnings = _winner_warnings_of(target, links, inputs.run_file.get("suite", {}))
    shown += _winner_warnings_html(warnings, links)
    shown += _fit_details_html(inputs, target)
    return "\n".join(shown)


def _design_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    """Predictor changes used by the models."""
    shown = []
    for model in ("", BAYESIAN_NETWORK_ROW):
        pooled = links.artifacts.get(_pooled_levels_id(target, model))
        if pooled is not None:
            shown.append(_table_html(pooled))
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
        return f"<p>{page.escaped_text(horizons)}</p>{_table_html(calibration)}"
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
                               target: str) -> str:
    """A time-to-event Target's models: what they are and how Harrell's C scores them, the
    scores, the leaderboard with the winner read against the baseline and any warnings."""
    level = intervals.confidence_of(inputs.run_file)
    scores, board = (
        links.artifacts[artifact_id_of(prefix, target)]
        for prefix in ("table:model-scores", "table:leaderboard"))
    winner = board.data.iloc[0]
    shown = [f"<p>{page.escaped_text(TIME_TO_EVENT_OPENING)} "
             f"{_guide_links(TIME_TO_EVENT_ENTRIES, links)}</p>",
             _table_html(scores),
             f"<p>{page.escaped_text(_harrell_c_sentence(winner, level))}</p>",
             _table_html(board)]
    warned = links.artifacts.get(artifact_id_of("table:model-warnings", target))
    if warned is not None:
        shown.append(_table_html(warned))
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
    Validation Units without the event by then against the share they showed."""
    said = [f"at {number_text(row['horizon'])} days, {percent_text(row['predicted'])} "
            f"predicted against {percent_text(row['observed'])} observed "
            f"({intervals.level_text(level)} band {percent_text(row['lower'])} to "
            f"{percent_text(row['upper'])})"
            for row in calibration[calibration["model"] == model].to_dict("records")]
    return (f"How many of the Validation Units {model} predicts are still without the event, "
            f"against the Kaplan-Meier share they showed: {'; '.join(said)}. A prediction "
            "inside the band is as near as these Units can show.")


def _cost_decision_html(inputs: StepInputs, links: report.ReportLinks, step: str,
                        decision_id: str) -> list[str]:
    """A decision from the stated costs, as the step `step` assessed it on its part: its
    Claim, the expected cost per row against deciding by the most likely class, and its
    table; nothing where the step made none."""
    decision = links.artifacts.get(decision_id)
    if decision is None:
        return []
    claims = [claim for claim in inputs.earlier[step].claims if decision_id in claim.citations]
    shown = [report.claim_html(claim, links, effect_label="Expected cost per row")
             for claim in claims]
    shown.append(_table_html(decision))
    return shown


def _cost_curve_html(inputs: StepInputs, links: report.ReportLinks,
                     target: str) -> list[str]:
    """A yes/no Target's expected cost per row at each decision threshold, drawn with the
    threshold chosen on the Validation part; nothing where there is no curve."""
    source = links.artifacts.get(artifact_id_of(COST_CURVE, target))
    if source is None:
        return []
    (decision,) = links.artifacts[artifact_id_of(COST_DECISION, target)].data.to_dict("records")
    table = source.data
    curve = CostCurve(thresholds=table["threshold"].tolist(),
                      expected_costs=table["expected_cost"].tolist(),
                      intervals=list(zip(table["low"], table["high"], strict=True)),
                      chosen_threshold=float(decision["threshold"]),
                      units=_cost_units_of(inputs.run_file))
    chart = cost_curve_chart(curve, artifact_id_of(COST_CURVE_GRAPH, target),
                             drawn_for=report.drawn_from(links, source.id))
    return [_figure_drawn_from(chart, source, links)]


def _interactions_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    """Read the interaction comparison, its full packet evidence and Decisions."""
    tested = artifact_id_of(INTERACTION_TESTS, target)
    screen = artifact_id_of(INTERACTION_SCREEN, target)
    saved = artifact_id_of(ACCEPTED_INTERACTIONS, target)
    history = []
    setup = links.artifacts.get(artifact_id_of(MODELS_PROFILE, target))
    tried = "" if setup is None else tried_with_interactions_sentence(setup.data)
    if tried:
        history.append(f"<p>{page.escaped_text(tried)}</p>")
    if saved in links.artifacts:
        citation = report.citation_chips([saved], links)
        history.append(f"<p>Original evidence for accepted interactions. {citation}</p>")
    if tested not in links.artifacts:
        return history
    sample = page.escaped_text(links.artifacts[screen].caption)
    citations = report.citation_chips([screen, tested], links)
    opening = (f"<p>{sample} Each tested interaction is fitted beside its original "
               "Predictors on Training and compared on Validation. A positive gain means "
               f"a lower miss or log loss. {citations}</p>")
    models = inputs.earlier[MODELS]
    claims = [claim for claim in models.claims if tested in claim.citations]
    shown = [opening, *history]
    table = links.artifacts[tested].data
    skipped = table.loc[table["gain"].isna()]
    if not skipped.empty:
        notes = []
        for row in skipped.to_dict("records"):
            recipe = interactions.interaction_operation_of(row["operation"]) or "Candidate"
            columns = (row["first"], row["second"])
            pair = joined_as_list([column for column in columns if column])
            note = page.escaped_text(f"{recipe} for {pair}. {row['note']}")
            notes.append(f"<li>{note}</li>")
        title = f"{count_of(len(skipped), 'comparison')} with no measured Validation gain"
        shown.append(page.collapsed(title, f"<ul>{''.join(notes)}</ul>"))
    if claims:
        shown.extend(report.claim_html(
            replace(claim, guide_entries=[_interaction_guide(links)]), links,
            effect_label="Validation prediction gain") for claim in claims)
    proposals = [item for item in models.proposals
                 if item.id.startswith("interaction:") and tested in item.artifact_ids]
    if proposals:
        shown.append("<p>Accept or reject each fitted recipe. Accepting saves the recipe "
                     "under <code>combinations</code> in the Run file. Call "
                     "<code>run.go()</code> to rebuild its Predictors in Models using the "
                     "saved recipe. Write a separate combination to try a different one.</p>")
        for proposal in proposals:
            decision = report.decision_of(proposal.id, inputs)
            recipe = interactions.interaction_operation_of(proposal.change["operation"])
            displayed = replace(proposal, change={**proposal.change, "operation": recipe})
            shown.append(report.proposal_html(displayed, decision, links))
    return [page.collapsed("Interaction screen, tests and Decisions", "".join(shown))]


def _interaction_guide(links: report.ReportLinks) -> str:
    """Link the Guide's comparison method when the bundled Guide includes it."""
    if "interaction-features" in links.guide_titles:
        return "interaction-features"
    return "unit-resampled-interval"


def _model_curves_html(inputs: StepInputs, links: report.ReportLinks, target: str, *,
                       yes_no: bool) -> list[str]:
    """Draw the best model's saved prediction curves in their importance order."""
    figures = []
    for source in _artifacts_from(inputs, MODELS, artifact_id_of(MODEL_CURVE_DATA, target)):
        if source.data.get("target", target) != target:
            continue
        curve = ModelCurve(**source.data["curve"])
        graph_id = source.id.replace("test:", "graph:", 1)
        chart = model_curve_chart(
            curve, target, graph_id, drawn_for=report.drawn_from(links, source.id),
            rows_drawn=source.n, rows_left_out=source.data["population"] - source.n,
            yes_no=yes_no)
        caption = f"{chart.artifact.caption} Validation sample seed {source.data['seed']}."
        figures.append(report.add_figure(chart, links, sources=[source], caption=caption))
    if figures and "partial-dependence-and-ice" in links.guide_titles:
        figures.insert(0, f"<p>{_guide_links(('partial-dependence-and-ice',), links)}</p>")
    if figures:
        figures.insert(0, "<p>The points follow an evenly spaced grid. Some Predictor values "
                       "on that grid may be absent from the Validation rows.</p>")
    return figures


def _learning_curves_html(inputs: StepInputs, links: report.ReportLinks,
                          target: str) -> list[str]:
    """Draw saved Validation scores and read the last change in words."""
    figures = []
    for source in _artifacts_from(inputs, MODELS, artifact_id_of(LEARNING_CURVE_DATA, target)):
        if source.data.get("target", target) != target:
            continue
        if "unavailable_reason" in source.data:
            reason = source.data["unavailable_reason"]
            figures.append(f"<p>{page.escaped_text(reason)}</p>")
            continue
        curve = _learning_curve_from_json(source.data["curve"])
        drawn_for = report.drawn_from(links, source.id)
        measure = source.data["measure"]
        units = drawn_for.units.get(target, "") if measure == "median_error" else ""
        graph_id = source.id.replace("test:", "graph:", 1)
        chart = learning_curve_chart(curve, graph_id, drawn_for=drawn_for,
                                     score_title=_SCORE_TITLES[measure], score_units=units,
                                     validation_rows=source.data.get("validation_rows"))
        reading = f"{curve.model}. {_learning_reading(curve, source.data)}"
        figures.append(f"<p>{page.escaped_text(reading)}</p>")
        figures.extend(f"<p>{page.escaped_text(warning)}</p>"
                       for warning in source.data["warnings"])
        caption = _learning_caption(chart, source.data)
        figures.append(report.add_figure(chart, links, sources=[source], caption=caption))
    if figures and "learning-curves" in links.guide_titles:
        figures.insert(0, f"<p>{_guide_links(('learning-curves',), links)}</p>")
    if figures:
        figures.insert(0, _learning_request_html())
    return figures


def _learning_request_html() -> str:
    """Give the defaults and an exact Run file example for an added curve."""
    example = page.escaped_text('{"suite": {"add": ["learning_curve:shallow_tree"]}}')
    return ("<p>The default learning curves are for gradient boosting and the explanatory "
            "model, such as OLS for a Target typed numeric or Logit for a yes/no Target. "
            "For a shallow tree's learning curve, add "
            "<code>learning_curve:shallow_tree</code> to the Run file's <code>suite.add</code> "
            f"list. <code>{example}</code></p>")


def _learning_reading(curve: LearningCurve, saved: dict[str, object]) -> str:
    """Explain why only one score is shown when the saved rung counts tell us."""
    planned = saved.get("planned_training_rows", [])
    scored = [size for size, score in zip(curve.training_rows, curve.validation_scores,
                                          strict=True) if math.isfinite(score)]
    if len(scored) == 1 and planned:
        size = number_text(scored[0])
        if len(planned) == 1:
            return (f"Only one Training size was available, {size} rows. The curve shows its "
                    "Validation score. Comparing scores needs two sizes.")
        return (f"Only the fit on {size} Training rows produced a Validation score. "
                "Comparing scores needs two sizes.")
    if not scored and planned and saved.get("validation_rows", 0):
        return "None of the eligible Training sizes produced a Validation score."
    return saved["sentence"]


def _learning_curve_from_json(saved: dict[str, object]) -> LearningCurve:
    """Read saved scores and bounds using the float and tuple values the chart expects."""
    scores = [math.nan if score is None else float(score)
              for score in saved["validation_scores"]]
    bounds = []
    for low, high in saved["validation_intervals"]:
        limits = (math.nan if low is None else float(low),
                  math.nan if high is None else float(high))
        bounds.append(limits)
    return LearningCurve(model=saved["model"], training_rows=saved["training_rows"],
                          validation_scores=scores, validation_intervals=bounds)


def _learning_caption(chart: Chart, saved: dict[str, object]) -> str:
    """State the Validation n and how eligible Training rows supplied the nested samples."""
    if "validation_rows" not in saved:
        return chart.artifact.caption
    validation = number_text(saved["validation_rows"])
    training = number_text(saved["training_population"])
    planned = [number_text(size) for size in saved["planned_training_rows"]]
    caption = (f"{chart.artifact.caption} Scores use the same complete Validation rows "
               f"(n = {validation}). The Training part had {training} complete rows.")
    if planned:
        caption += (f"Eligible Training sizes were {joined_as_list(planned)} rows. "
                    "Each larger sample offered to the fitter contains the smaller one "
                    f"(seed {saved['training_seed']}).")
    return caption


# The sentence on choosing the best of many candidates on the Validation part.
WINNERS_CURSE = ("Choosing the best of {count} candidates on the Validation part flatters its "
                 "score there; the Confirmation part's score, checked once, is the fair one.")


def _search_path_html(links: report.ReportLinks, target: str) -> str:
    """The search's path for `target`, empty where the search didn't run: a table per stage
    of each option's Validation score for each stand-in model, its choice marked "(frozen)";
    the halving's rounds; the best Validation score so far by fits spent (drawn); the
    sentence on choosing the best of the candidates tried; and the past-budget warning."""
    searched = links.artifacts.get(artifact_id_of(SEARCH_PROFILE, target))
    if searched is None:
        return ""
    stages = links.artifacts[artifact_id_of(SEARCH_STAGES, target)]
    shown = [("<p>The search tried each stage's options with two stand-in models. It scored "
              "each option on the Validation part by the measure the leaderboard ranks first, "
              "counted so that a smaller score is better, and froze each stand-in's option "
              "with the smallest score before the next stage, even where the intervals "
              "overlap. Successive halving then tried settings for each model on a small "
              "Training sample. In each round, the best third of the candidates, rounded up, "
              "went on to be refitted on more Training rows. "
              f"{_guide_links(('guided-search', 'successive-halving'), links)}</p>")]
    for stage, rows in stages.data.groupby("stage", sort=False):
        name = str(stage).replace("_", " ")
        shown.append(_table_html(replace(
            stages, title=f"The {name} stage", data=_stage_as_shown(rows),
            caption=(f"Each {name} option's Validation score and interval for each stand-in "
                     "model; the option each chose is marked (frozen) and kept for the "
                     "stages after it."))))
    rungs = links.artifacts[artifact_id_of(SEARCH_RUNGS, target)]
    shown.append(_table_html(replace(rungs, data=rungs.data.rename(columns={
        "rung": "round", "entered": "candidates entered", "went_on": "went on"}))))
    shown.append(_search_path_figure(links, target))
    shown.append("<p>Fits spent counts every Validation score the search asked for: each "
                 "stand-in's score at each stage option and each candidate's score in each "
                 "round, a score read again from a fit already made counting once more. So it "
                 "can run past the candidates tried. The scores along the line come from "
                 "different models, Training sizes and Validation rows, so it shows where the "
                 "search found its best, not steady progress; compare scores within a round."
                 "</p>")
    count = int(searched.data["candidates"])
    if count > 1:
        shown.append(f"<p>{page.escaped_text(WINNERS_CURSE.format(count=number_text(count)))}"
                     "</p>")
    if searched.data["past_budget"] is not None:
        shown.append(f"<p>{page.escaped_text(searched.data['past_budget'])}</p>")
    return "\n".join(shown)


def _stage_as_shown(rows: pd.DataFrame) -> pd.DataFrame:
    """One stage's trials as its table shows them, each stand-in's choice marked "(frozen)"."""
    options = rows["option"].astype(str)
    # A stage's table holds one row a trial, a count the search's budget bounds.
    frozen = options.str.cat(others=[" (frozen)"] * len(options))
    options = options.where(~rows["chosen"].astype(bool), frozen)
    return pd.DataFrame({"stand-in model": rows["stand_in"].to_numpy(),
                         "option": options.to_numpy(),
                         "Validation score": rows["validation_score"].to_numpy(),
                         "interval low": rows["validation_low"].to_numpy(),
                         "interval high": rows["validation_high"].to_numpy()})


def _search_path_figure(links: report.ReportLinks, target: str) -> str:
    """The best Validation score so far by fits spent, drawn from the search's path."""
    source = links.artifacts[artifact_id_of(SEARCH_PATH, target)]
    path = SearchPath(
        fits_spent=source.data["fits_spent"].astype(int).tolist(),
        best_validation_scores=source.data["best_validation_score"].astype(float).tolist())
    chart = search_path_chart(path, artifact_id_of("graph:search-path", target),
                              drawn_for=report.drawn_from(links, source.id))
    return _figure_drawn_from(chart, source, links)


def _add_winner_graphs(profile: dict[str, object], links: report.ReportLinks) -> None:
    """Put the winner's graphs in the packet when publishing the comparison."""
    target = str(profile["target"])
    lead = links.artifacts.get(artifact_id_of("table:winner-lead", target))
    if lead is None:
        return
    stability = links.artifacts[artifact_id_of("table:winner-stability", target)]
    prediction = links.artifacts[artifact_id_of("table:winner-predictions", target)]
    for chart in charts_from_tables(lead.data, stability.data, prediction.data, target,
                                    target_type=profile["target_type"], rows=lead.n,
                                    drawn_for=report.drawn_from(links, lead.id)):
        report.add_packet_figure(chart, links)


def _winner_warnings_of(target: str, links: report.ReportLinks,
                        suite: dict[str, object]) -> list[str]:
    """Keep selection warnings visible even if the comparison page is omitted."""
    observed = links.artifacts.get(artifact_id_of("test:winner-check-facts", target))
    if observed is None:
        return []
    lead = links.artifacts[artifact_id_of("table:winner-lead", target)]
    facts = WarningFacts(**observed.data)
    return warnings_of(facts, lead.data, suite)


def _winner_warnings_html(warnings: list[str], links: report.ReportLinks) -> list[str]:
    """Link the last warning to the guide once per Target."""
    sentences = [page.escaped_text(sentence) for sentence in warnings]
    guide = "checking-the-winner"
    if sentences and guide in links.guide_titles:
        sentences[-1] += f" {report.guide_link(guide, links)}"
    return [f'<p class="warning">{sentence}</p>' for sentence in sentences]


# The lead-in to the lines of the settings a Run file changes, atop a Target's models part.
SETTINGS_LEAD_IN = ("Settings the Run file changes from their defaults, one a line; a † beside "
                    "a model's name in the tables below links to its line.")


@dataclass(frozen=True, kw_only=True)
class _ChangedSetting:
    """One setting the Run file's `suite.settings` changes from its default: the `model` it
    is of, or "sample_rows" for the setting every sampled model shares, the `setting` and the
    `value` it is set to."""

    model: str
    setting: ModelSetting
    value: object

    @property
    def sentence(self) -> str:
        """Its line: "Gradient boosting: 300 iterations (default 100), set in the Run file."."""
        whose = "Every sampled model"
        if self.model != SAMPLE_ROWS_SETTING.name:
            whose = model_row(self.model).title
        return (f"{whose}: {self.setting.shown_as(self.value)} (default "
                f"{self.setting.default_text}), set in the Run file.")


def _changed_settings_of(run_file: dict[str, object],
                         fitted: list[str]) -> list[_ChangedSetting]:
    """Each setting the Run file's `suite.settings` changes from its default, of the models
    `fitted` for a Target (by their rows' names), in the order written; `sample_rows` where a
    fitted model reads the stated sample."""
    changed = []
    for model, values in run_file["suite"]["settings"].items():
        if model == SAMPLE_ROWS_SETTING.name:
            if values != SAMPLE_ROWS_SETTING.default and any(
                    reads_setting(row, model) for row in fitted):
                changed.append(_ChangedSetting(model=model, setting=SAMPLE_ROWS_SETTING,
                                               value=values))
        elif model in fitted:
            changed += [_ChangedSetting(model=model, setting=SETTINGS[model][name], value=value)
                        for name, value in values.items()
                        if value != SETTINGS[model][name].default]
    return changed


def _setting_anchor(target: str, changed: _ChangedSetting) -> str:
    """The anchor of a changed setting's line in the Target's models part."""
    return f"{report.target_anchor_of(target)}-setting-{changed.model}-{changed.setting.name}"


def _settings_lines(changed: list[_ChangedSetting], target: str) -> list[str]:
    """A lead-in saying what the lines are and what † marks, then one line for each setting
    `changed`, each at its own anchor; nothing where none is changed."""
    if not changed:
        return []
    return [f"<p>{page.escaped_text(SETTINGS_LEAD_IN)}</p>",
            *[f'<p id="{_setting_anchor(target, each)}">{page.escaped_text(each.sentence)}</p>'
              for each in changed]]


def _setting_marks_of(changed: list[_ChangedSetting], fitted: list[str],
                      target: str) -> dict[str, str]:
    """The anchor each fitted model's mark links to, by its row's name: its first own setting
    changed, or the stated sample's where it reads it and only that is changed."""
    marks: dict[str, str] = {}
    for each in changed:
        if each.model != SAMPLE_ROWS_SETTING.name:
            marks.setdefault(each.model, _setting_anchor(target, each))
    for each in changed:
        if each.model == SAMPLE_ROWS_SETTING.name:
            for row in fitted:
                if reads_setting(row, each.model):
                    marks.setdefault(row, _setting_anchor(target, each))
    return marks


def _with_setting_links(table: pd.DataFrame, marks: dict[str, str]) -> pd.DataFrame:
    """`table` with each model whose settings changed marked in its `model` column by a link
    to its line (`marks`, by row name)."""
    if not marks:
        return table
    marked = table.copy()
    cells = {model: _name_linked_to_setting(str(model), marks)
             for model in table["model"].unique()}
    marked["model"] = table["model"].map(cells)
    return marked


def _name_linked_to_setting(model: str, marks: dict[str, str]) -> page.HtmlCell:
    """A fitted model's name as a table cell, with a mark linking to its settings' line where
    `marks` holds its row."""
    name = page.escaped_text(model)
    matched = FITTED_MODEL_NAME.match(model)
    anchor = marks.get(matched["row"]) if matched is not None else None
    if anchor is not None:
        name += (f' <a href="#{anchor}" title="A setting changed in the Run file, said at the '
                 'top of this part">†</a>')
    return page.HtmlCell(html=name)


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
    model whose settings changed carries a mark linking to its line (`marks`)."""
    table = board.data
    top = table[table["slot"] <= size]
    leading = ranking_measures_of(view.yes_no)[0]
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
        _lone_winner_sentence(top), _search_sentence(table)]
    opening = " ".join([
        f"{page.escaped_text(cited)} {report.citation_chips([board.id], links)} "
        f'(<span class="n">n = {number_text(board.n)}</span> Validation rows).',
        *(page.escaped_text(sentence) for sentence in after_citation if sentence)])
    family_bests = table[table["family_best"]]
    searched = "plain_fit" in table and not table["plain_fit"].astype(bool).all()
    top_shown = _with_setting_links(_board_as_shown(top, leading, searched), marks)
    bests_shown = _with_setting_links(_board_as_shown(family_bests, leading, searched), marks)
    return (f'<div class="numbers"><p>{opening} {_guide_links(("leaderboard",), links)}</p>'
            f'<div class="table-scroll">{page.data_table(top_shown)}</div>'
            f"<p>Each family's best, wherever it ranks, so no family hides behind the winner:"
            f'</p><div class="table-scroll">{page.data_table(bests_shown)}</div></div>')


def _board_as_shown(rows: pd.DataFrame, measure: str, searched: bool) -> pd.DataFrame:
    """Rows of a leaderboard as the page shows them: each slot, model and family, its leading
    `measure` with its interval, and its marks; where the board holds a search's candidates
    (`searched`), whether each is the plain fit or the search's, and its choice at each
    stage of the search."""
    marks = np.where(rows["slot"] == 1, "winner",
                     np.where(rows["tied_with_winner"], "tied with the winner", ""))
    shown = pd.DataFrame({
        "slot": rows["slot"].to_numpy(), "model": rows["model"].to_numpy(),
        "family": rows["family"].to_numpy(), measure: rows[measure].to_numpy(),
        "interval low": rows[f"{measure}_low"].to_numpy(),
        "interval high": rows[f"{measure}_high"].to_numpy(), "against the winner": marks,
        "Confirmation": np.where(rows["checked_on_confirmation"], "Checked on Confirmation",
                                 "")})
    if searched:
        shown["fit"] = np.where(rows["plain_fit"].astype(bool), "plain fit", "search")
        for stage in search.STAGES:
            if stage in rows:
                shown[stage.replace("_", " ")] = rows[stage].astype(str).to_numpy()
    return shown


def _search_sentence(table: pd.DataFrame) -> str:
    """What a leaderboard holding the search's candidates says of them: that the plain fit is
    ranked beside them and checked on the Confirmation part wherever it ranks; empty where
    every model is a plain fit."""
    if "plain_fit" not in table or table["plain_fit"].astype(bool).all():
        return ""
    return ("Beside each model's plain fit, fitted on the Run file's choices and the Proposals "
            "accepted, the board ranks the guided search's candidates, each marked with its "
            "choice at each stage of the search; the best plain fit is checked on the "
            "Confirmation part too, wherever it ranks, so the search's gain over it is "
            "measured there.")


def _ties_sentence(table: pd.DataFrame) -> str:
    """What a leaderboard's ties mean: the slots the Validation part can't rank; empty where no
    model is tied with the winner."""
    tied = table.loc[table["tied_with_winner"], "slot"].tolist()
    if not tied:
        return ""
    if tied == list(range(2, len(tied) + 2)):
        return (f"The top {number_text(len(tied) + 1)} are within each other's intervals; the "
                "Validation part can't rank them.")
    return (f"The winner and the {count_of(len(tied), 'model')} marked tied with the winner "
            "are within its interval; the Validation part can't rank them.")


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
    return ("<p>Every model is fitted on the Training part and scored on the Validation part, "
            f"each measure with a {level_words(links.level, 'interval')} resampling whole "
            "Units, all of a model's "
            f"measures read from the same resamples. {measures} Skill is measured against the "
            "baseline model. Full and pruned models are both shown, never picked between by a "
            f"p-value. {_guide_links(entries, links)}</p>")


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
    tables = "".join(report.artifact_table_html(matrix) for matrix in matrices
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
    shown.append(_table_html(percentiles))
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
    drawn = report.drawn_from(links, bins.id)
    chart = histogram_chart_of(
        histogram, histogram.n, f"{model}'s errors",
        artifact_id_of(SCORE_DETAIL_IDS[part_name.lower()].error_histogram, target, model),
        drawn_for=drawn,
        x_title=in_units_of(f"{target}'s actual less predicted value", target, drawn),
        added_caption=(f"Each error is {target}'s actual value less {model}'s prediction, on "
                       f"the {part_name} part: above 0 where the model predicts too low. "
                       f"Bins from {bins.id}, linked here after the graph's own files."))
    return report.add_figure(chart, links, sources=[bins])


def _model_lists_html(links: report.ReportLinks, lineage: list[LineageEntry],
                      target: str) -> list[str]:
    """Each list of Predictors the models read, full and pruned, saying which Predictors were
    transformed and why; and the models added beyond those always run."""
    setup = links.artifacts.get(artifact_id_of(MODELS_PROFILE, target))
    if setup is None:
        return []
    shown = []
    for name, predictors in setup.data["predictor_sets"].items():
        shown.append(f"<p>The {page.escaped_text(name)} models read "
                     f"{count_of(len(predictors), 'Predictor')}:</p>")
        shown.append(report.model_predictors_html([str(column) for column in predictors],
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
                               drawn_for=report.drawn_from(links, scores.id),
                               part=part)
    return _figure_drawn_from(chart, scores, links)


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
        shown.append(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
                                          links))
    shown.append(_collapsed_table(checks))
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
        shown.append(_table_html(fills))
    warning = links.artifacts.get(artifact_id_of(FILL_WARNING, target))
    if warning is not None:
        shown.append(f'<p class="warning">{page.escaped_text(warning.data["warning"])}</p>')
    for proposal in inputs.earlier[MODELS].proposals:
        if proposal.id == f"fill:{target}":
            shown.append(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
                                              links))
            shown += [_collapsed_table(links.artifacts[cited])
                      for cited in proposal.artifact_ids]
    if shown and FILL_ENTRY in links.guide_titles:
        shown.append(f"<p>{_guide_links((FILL_ENTRY,), links)}</p>")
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
        shown.append(report.artifact_table_html(artifact))
    details = []
    for prefix in ("table:coefficients", "table:tree", "table:elastic-net-intervals",
                   "table:calibration"):
        details += _artifacts_from(inputs, MODELS, artifact_id_of(prefix, target))
    if details:
        shown.append(report.how_computed("".join(report.artifact_table_html(artifact)
                                                 for artifact in details)))
    return shown


_SCORE_TITLES = {"median_error": "Median miss", "auc": "AUC", "log_loss": "Log loss"}
