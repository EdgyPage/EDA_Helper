"""explore's `confirmation` step: the checked models scored once on the Confirmation part,
together on one set of resamples, with their confusion matrices or error distributions, the
found and worst-looking Segments scored there again, and, with three years or more, the Leads,
whose persistence the Confirmation part tests (`steps_explore` describes the Workflow
whole).
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import asdict, dataclass, replace
from functools import partial
from itertools import chain

import numpy as np
import pandas as pd

from . import intervals
from .artifacts import artifact_id_of, artifact_of, json_number_of
from .cache import exact_quantiles
from .checkpoints import inner_parts
from .charts_winner import prediction_points_of
from .clean_dataset import CONFIRMATION, VALIDATION
from .conformal import coverage_by_segment
from .leads import Lead, leads_of
from .model_cards import card_id_of
from .records import ArtifactData, Claim, StepInputs, StepResult
from .run_file import smallest_difference_of
from .run_plan import BASELINE_ROW, add_result
from .run_summary import gathered_sizes, segment_sizes_of
from .segments import (
    BEST_MODELS_PREFIX, Segment, leaderboard_of, naive_segments_of, ranking_measures_of,
    rows_meeting, segment_table_of, segment_tables_of, segment_tests_of,
)
from .steps_explore import (
    MODELS_PROFILE, SEED, SEGMENTS_PROFILE,
    YEARS_TO_TEST_PERSISTENCE, _branch_of, _for_each_target, _interval_of, _profile_of,
    _table_artifact, _targets_of, _whose_of,
)
from .steps_explore_dataset import _persistence_profile
from .steps_explore_model_rows import (
    FitCheckpoints, _part_positions_of, _shared_scoring_rows, _weights_at, _weights_sentence_of,
)
from .error_costs import CostAssessment, decision_with_confirmation
from .steps_explore_model_costs import (
    CONFIRMATION_COST_CONFUSION, CONFIRMATION_COST_DECISION, COST_DECISION, _cost_caption_of,
    _cost_claim_of, _cost_classes_of, _cost_decision_of, _cost_decision_table_of,
    _cost_matrix_of, _cost_rule_of, _cost_units_of, _decision_rows_of,
)
from .steps_explore_model_details import _score_details_of, calibration_caption_of
from .steps_explore_model_intervals import (
    NETWORK, PREDICTION_INTERVALS, _calibrations_of, _coverage_hits_of, _ends_key_of,
    _grouping_table, _interval_kind, _predicted_ends_of, _saved_quantile_ends_of,
    _time_blocked,
)
from .steps_explore_model_leaderboards import _mapped_model_names_of
from .steps_explore_model_replay import _rows_and_fits_again_of
from .steps_explore_model_rows import _filled_n_sentence_of
from .steps_explore_model_statistics import add_confirmation_statistics
from .steps_explore_run_log import log_confirmation
from .steps_explore_run_log_search import cards_of
from .steps_explore_segments import (
    _PartRows, _View, _class_views_of, _compared_predictions_of,
    _found_segments_of, _leads_artifact, _models_in_fit_order, _part_rows_of,
    _ranked_leaderboard_of, _segments_part, _time_to_event_segments_of, _unusual_row_numbers,
    _views_from_predictions_of, _worst_segment_sentence,
)
from .suite_models import (
    CLASS_TYPES, NUMBER_TYPES, ModelRows, ModelScores, ModelFits, confirmation_scores_of,
    confusion_matrix_of, predictions_of, search_gain_of,
)
from .text import number_text
from .winner_checks import PartPredictions, checks_of
from .wording import count_of, joined_as_list


# The Artifact of the search's gain over the plain fit on the Confirmation part, by Target.
SEARCH_GAIN = "table:search-gain"
MOST_LEAD_PREDICTORS = 5
LEAD_PREDICTOR_BINS = 5
# What the Confirmation part's scores say of its openings, which a step can't count: the
# runner counts each, and explore's Report says how many there were.
OPENINGS_SENTENCE = ("The Confirmation part is meant to be opened once, after every choice is "
                     "made on the Validation part; the runner counts each opening, and the "
                     "Report says how many there were.")
# Which rows are compared for first place: the table also holds models scored only as a
# Segment's best or for the Leads, some with smaller errors.
RANKED_SENTENCE = ("The compared_for_first column marks the models compared for first place "
                   "on each part: each leaderboard's winner, the best of each other kind of "
                   "model (family) in its top slots, the best plain fit where a guided search "
                   "ran, and the baseline. Where the two parts' winners differ, the sentence "
                   "saying which comes first ranks these. A model scored here for another "
                   "reason, such as a Segment's best, is not compared for first place.")
# Why each model of a long history is scored, in the table's why_scored column.
CHOSEN, FOR_LEADS, BASELINE = "chosen", "for the Leads", "baseline"
WHY_SCORED_SENTENCE = ("The why_scored column says why each model is scored here: "
                       f"\"{CHOSEN}\" for a model picked on the Validation part, to be "
                       "compared for first place or as a Segment's best; "
                       f"\"{FOR_LEADS}\" for a model not picked that has a Segment table; and "
                       f"\"{BASELINE}\" for the baseline where it is neither.")
# The Statistics guide entries of a Confirmation score's claim.
CONFIRMATION_ENTRIES = ["skill-against-baseline", "unit-resampled-interval"]


def confirmation(inputs: StepInputs, *, saved: FitCheckpoints | None = None) -> StepResult:
    """The chosen models scored once on the Confirmation part."""
    result = _for_each_target(inputs, partial(_confirmation_of, saved=saved))
    for target in _targets_of(inputs):
        log_confirmation(target, inputs, result)
    return result


# --- Confirmation -----------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _Candidates:
    """The models one Target's Confirmation part needs, by name: those `chosen` on the
    Validation part and, in a history long enough to test persistence, those with Segment
    tables (`for_leads`, None in a shorter history). `scored` lists each once, in the order
    they are scored. `boards` holds each ranked Leaderboard."""

    chosen: list[str]
    for_leads: list[str] | None
    scored: list[str]
    boards: list[pd.DataFrame]

    @property
    def tests_persistence(self) -> bool:
        """Whether the history is long enough to test the Leads' persistence."""
        return self.for_leads is not None

    def why_scored(self, model: str) -> str:
        """Why a long history scores `model`."""
        if model in self.chosen:
            return CHOSEN
        return FOR_LEADS if model in self.for_leads else BASELINE

    def left_out_count_of(self, scores: ModelScores) -> int:
        """How many models were compared on Validation and not needed here."""
        compared = set(chain.from_iterable(board["model"] for board in self.boards))
        return len(compared - {*self.scored, *scores.predictions})


def _segment_parts_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                      held_out: ModelRows
                      ) -> tuple[dict[str, object], tuple[_PartRows, _PartRows]]:
    """The saved grouping columns, discovery and comparison models, and both parts' rows."""
    segment_profile = artifact_of(inputs.earlier["segments_and_leads"],
                                  artifact_id_of(SEGMENTS_PROFILE, rows.target)).data
    grouping = segment_profile["grouping"]
    period_columns = segment_profile.get("period_columns", {})
    unusual_rows = _unusual_row_numbers(inputs, profile)
    parts = (_part_rows_of(inputs.study_folder, profile, rows, VALIDATION, grouping,
                           period_columns, unusual_rows=unusual_rows),
             _part_rows_of(inputs.study_folder, profile, held_out, CONFIRMATION, grouping,
                           period_columns, unusual_rows=unusual_rows))
    return segment_profile, parts


def _confirmation_of(inputs: StepInputs, target: str, *, saved: FitCheckpoints | None
                     ) -> StepResult:
    """The chosen models scored once on the Confirmation part, the decision from the stated
    costs checked there, the found and worst-looking Segments scored there again, and, with
    three years or more, the Leads. A time-to-event Target has no model to score: its
    Segments are read again on the Confirmation part by how long until the event happens."""
    profile = _profile_of(inputs.earlier, target)
    if profile["time_to_event"] is not None:
        grouping = artifact_of(inputs.earlier["segments_and_leads"],
                               artifact_id_of(SEGMENTS_PROFILE, target)).data["grouping"]
        return StepResult(artifacts=[
            _time_to_event_segments_of(inputs, profile, CONFIRMATION, grouping)])
    profile = _persistence_profile(inputs, profile)
    rows, fits = _rows_and_fits_again_of(inputs, profile, saved)
    persistence = profile["years_of_history"] >= YEARS_TO_TEST_PERSISTENCE
    candidates = _confirmation_candidates_of(inputs, rows, fits, persistence)
    boards = candidates.boards
    held_out, scored, unavailable = _confirmation_scope(rows, fits, candidates)
    scores = confirmation_scores_of(fits.fits, scored, held_out, SEED, keep_ranking_draws=True)
    result = _confirmation_scores_result(target, held_out, scores, candidates,
                                          ranked=_mapped_model_names_of(scores, boards),
                                          unavailable=unavailable,
                                          rows_before_network=rows)
    result.artifacts.extend(_search_gain_artifacts(held_out, scores, boards))
    met = [{"chosen_fits": len(scored), "K": max(1, len(rows.classes))}]
    segment_profile, parts = _segment_parts_of(inputs, profile, rows, held_out)
    grouping = segment_profile["grouping"]
    later_views = {view.label: view for view in _later_views_of(rows, scores)}
    validation_predictions = _compared_predictions_of(fits, rows, parts[0].positions)
    result.artifacts.append(_coverage_of(inputs, rows, held_out, scores,
                                         validation_predictions, parts))
    add_result(result, _cost_check_of(inputs, profile, fits, rows, held_out, scores))
    add_confirmation_statistics(inputs, profile, _branch_of(profile), held_out, scores,
                                cards_of(inputs.earlier["models"]), result)
    segment_rules, no_positions = {}, np.empty(0, dtype=np.intp)
    views = _views_from_predictions_of(rows, parts[0].positions, validation_predictions)
    for view in inner_parts(target, f"{_segments_part(rows)} again", views):
        compared = segment_profile["compared_models"][view.label]
        if compared[0] not in later_views[view.label].predicted:
            continue
        discovery = segment_profile["discovery_models"][view.label]
        found, _ = _found_segments_of(parts[0], view, discovery, profile, grouping)
        segment_rules.update({segment.name: replace(segment, rows=no_positions)
                              for segment in found if segment.kind != "cluster"})
        segments_later = _segments_again(inputs, profile, parts, found,
                                         (view, later_views[view.label]), grouping,
                                         rows.level, compared)
        add_result(result, segments_later)
        met.append(segments_later.sizes)
        del found
    if not unavailable:
        reformable = _winner_reformed_segments_of(parts[1], segment_rules, grouping)
        result.artifacts.extend(_winner_artifacts_of(
            inputs, rows, scores, boards, validation_predictions, parts, reformable))
    return replace(result, sizes=gathered_sizes(met))


def _coverage_of(inputs: StepInputs, rows: ModelRows, held_out: ModelRows,
                 scores: ModelScores, validation_predictions: dict[str, np.ndarray],
                 parts: tuple[_PartRows, _PartRows]) -> ArtifactData:
    """How often each scored model's prediction interval or set held the actual outcome on
    the Confirmation part's rows of this one opening, overall and in each Segment of a
    Grouping column.

    Each is calibrated on the Validation part as the models step calibrated it, with the
    coverage share and Grouping columns read from that step's table. Each share's interval
    resamples whole Units, and a share short of its coverage is warned."""
    validation_part, confirmation_part = parts
    profile = _profile_of(inputs.earlier, rows.target)
    calibrated = artifact_of(inputs.earlier["models"],
                             artifact_id_of(PREDICTION_INTERVALS, rows.target)).data
    coverage = float(calibrated["target_coverage"].iloc[0])
    names = list(dict.fromkeys(name for name in calibrated["grouping_column"]
                               if isinstance(name, str) and name))
    ends = _saved_quantile_ends_of(rows, artifact_of(
        inputs.earlier["models"], artifact_id_of(MODELS_PROFILE, rows.target)).data)
    calibrations = _calibrations_of(
        rows, {name: validation_predictions[name] for name in scores.predictions
               if name in validation_predictions},
        validation_part.positions, _grouping_table(validation_part.table, names), coverage,
        _predicted_ends_of(ends, rows, validation_part.positions))
    actual = held_out.values[confirmation_part.positions]
    grouping = _grouping_table(confirmation_part.table, names)
    confirmation_ends = _predicted_ends_of(ends, held_out, confirmation_part.positions)
    segments = naive_segments_of(confirmation_part.table, names, None)
    tables = []
    for model, calibration in calibrations.items():
        hits = _coverage_hits_of(calibration, actual, scores.predictions[model],
                                 held_out.classes, grouping,
                                 confirmation_ends[_ends_key_of(model)])
        table = coverage_by_segment(hits, confirmation_part.units, segments,
                                    coverage=coverage, level=rows.level, seed=SEED,
                                    time_blocked=_time_blocked(profile))
        table.insert(0, "model", model)
        tables.append(table.rename(columns={"coverage": "measured_coverage"}))
    kind = _interval_kind(rows.target_type)
    return _table_artifact(
        artifact_id_of("table:confirmation-coverage", rows.target),
        f"How often {rows.target}'s prediction {kind}s held the outcome on the Confirmation "
        "part", pd.concat(tables, ignore_index=True),
        f"Each scored model's prediction {kind}, calibrated on the Validation part, checked on "
        "the Confirmation part's rows of the same opening as the scores: the share of "
        f"outcomes it held, with its {intervals.level_text(rows.level)} interval resampling "
        "whole Units, overall and in each Segment of a Grouping column, warned where that "
        "interval falls wholly below the promised share.")
def _cost_check_of(inputs: StepInputs, profile: dict[str, object], fits: ModelFits,
                   rows: ModelRows, held_out: ModelRows, scores: ModelScores) -> StepResult:
    """The decision the models step chose from the stated costs, checked once on the
    Confirmation part: its expected cost per row beside the most likely class's, its
    confusion matrix redrawn at it, and its Claim, marked "Checked on Confirmation". Nothing
    where the models step chose no decision. `rows` are the model rows the decision was
    chosen on and `held_out` the Confirmation part's. `fits` holds the models reused from
    verified fits, rebuilt from quantile coefficients or fitted again as needed."""
    result = StepResult()
    target = rows.target
    matrix = _cost_matrix_of(inputs.run_file, rows)
    chosen = artifact_of(inputs.earlier["models"], artifact_id_of(COST_DECISION, target),
                         missing_ok=True)
    if matrix is None or chosen is None:
        return result
    (row,) = chosen.data.to_dict("records")
    model = str(row["model"])
    if json_number_of(row["cost"]) is None or model not in scores.predictions:
        return result
    (fit,) = [fit for fit in fits.fits if fit.name == model]
    positions = _part_positions_of(rows, VALIDATION)
    decision = _cost_decision_of(inputs, profile, rows, matrix, positions,
                                 predictions_of(fit, rows, positions))
    confirmed = decision_with_confirmation(decision, _decision_rows_of(
        inputs.study_folder, profile, held_out, matrix, scores.positions,
        scores.predictions[model]))
    if confirmed.confirmation is None:
        return result
    units = _cost_units_of(inputs.run_file)
    checked_id = artifact_id_of(CONFIRMATION_COST_DECISION, target)
    caption = _cost_caption_of(rows, model, units, "Confirmation")
    result.artifacts.append(_table_artifact(
        checked_id, f"The decision from your costs for {target}, checked on the Confirmation "
        "part", _cost_decision_table_of(model, _cost_rule_of(rows), confirmed,
                                        confirmed.confirmation),
        f"Checked on Confirmation: the decision chosen on the Validation part, applied once "
        f"to the Confirmation part. {caption}"))
    confusion = _cost_confusion_of(held_out, scores.positions, model, confirmed.confirmation)
    result.artifacts.append(confusion)
    claim = _cost_claim_of(rows, confirmed, confirmed.confirmation, [checked_id, confusion.id],
                           units, len(scores.positions))
    result.claims.append(replace(claim, checked_on_confirmation=True))
    return result


def _cost_confusion_of(rows: ModelRows, positions: np.ndarray, model: str,
                       checked: CostAssessment) -> ArtifactData:
    """`model`'s confusion matrix on the Confirmation part's rows at `positions`, redrawn at
    the decision chosen from the stated costs, as `checked` decides each row."""
    classes = _cost_classes_of(rows)
    decided = pd.Index(classes).get_indexer(checked.decisions)
    table = confusion_matrix_of(rows.values[positions].astype(np.int64), decided, classes)
    return ArtifactData(
        id=artifact_id_of(CONFIRMATION_COST_CONFUSION, rows.target), kind="table",
        title=f"{model}'s confusion matrix for {rows.target} at the decision from your costs, "
        "on the Confirmation part",
        caption=("Checked on Confirmation: each line of the table is one actual class: how "
                 "many of the Confirmation part's complete rows are of it, how many of those "
                 "the decision chosen from your costs on the Validation part decided as each "
                 "class, and each as a share of them, so each predicted column counts the rows "
                 "decided as that class. Each row counts once, with no weights."),
        n=int(table["rows"].sum()), data=table)


def _confirmation_scope(rows: ModelRows, fits: ModelFits, candidates: _Candidates
                        ) -> tuple[ModelRows, list[str], bool]:
    """The rows to score on, the models to score, and whether the Bayesian network's score is
    unavailable because it shares no complete Confirmation row with the other models. Scoring
    the network limits every model to the rows it can predict too. A long history treats a
    fitted network the same way even where the network itself isn't scored, so leaving it out
    changes no other model's result."""
    scored = candidates.scored
    network_limits_rows = NETWORK in scored
    if candidates.tests_persistence:
        network_limits_rows = NETWORK in {fit.name for fit in fits.fits}
    if rows.graph_rows is None or not network_limits_rows:
        return rows, scored, False
    shared = _shared_scoring_rows(rows, rows.graph_rows, CONFIRMATION)
    if shared is not None:
        return shared, scored, False
    return rows, [model for model in scored if model != NETWORK], True


def _confirmation_candidates_of(inputs: StepInputs, rows: ModelRows, fits: ModelFits,
                                persistence: bool) -> _Candidates:
    """The Validation choices and each Leaderboard, with the models that have Segment tables
    where the history is long enough to test the Leads' persistence. A long history's models
    keep the order they were fitted in, which breaks ties between their scores."""
    labels = list(rows.classes) if rows.target_type in CLASS_TYPES else [""]
    chosen = []
    boards = []
    for label in labels:
        board = _ranked_leaderboard_of(inputs, rows.target, label)
        best = artifact_of(inputs.earlier["segments_and_leads"],
                           artifact_id_of(BEST_MODELS_PREFIX, rows.target, label)).data
        chosen.extend(board.loc[board["checked_on_confirmation"], "model"].to_list())
        chosen.extend(best["best_model"].to_list())
        boards.append(board)
    chosen = list(dict.fromkeys(chosen))
    scored = chosen
    for_leads = None
    if persistence:
        compared = artifact_of(inputs.earlier["segments_and_leads"],
                               artifact_id_of(SEGMENTS_PROFILE, rows.target)
                               ).data["compared_models"]
        for_leads = list(dict.fromkeys(chain.from_iterable(compared.values())))
        scored = [fit.name for fit in fits.fits if fit.name in {*chosen, *for_leads}]
    return _Candidates(chosen=chosen, for_leads=for_leads, scored=scored, boards=boards)


def _winner_artifacts_of(inputs: StepInputs, rows: ModelRows, scores: ModelScores,
                         boards: list[pd.DataFrame],
                         validation: dict[str, np.ndarray],
                         parts: tuple[_PartRows, _PartRows], segments: Iterator[Segment]
                         ) -> list[ArtifactData]:
    """The three graph tables and the observed facts for Report warnings."""
    names = _mapped_model_names_of(scores, boards)
    validation_scores = artifact_of(inputs.earlier["models"],
                                    artifact_id_of("table:model-scores", rows.target)).data
    model_profile = artifact_of(inputs.earlier["models"],
                                artifact_id_of(MODELS_PROFILE, rows.target)).data
    first = _scored_part_of(rows, parts[0], validation, names, _ranking_draws_of(model_profile))
    later = _scored_part_of(rows, parts[1], scores.predictions, names, scores.ranking_draws)
    winner, runner_up, confirmation_winner = _ranked_pair_of(
        rows, validation_scores, scores, boards, names)
    predictors = _lead_predictors_of(inputs, rows, winner)
    groups = _winner_groups_of(rows, parts[1], segments, predictors)
    checks = checks_of(first, later, target_type=rows.target_type, winner=winner,
                       runner_up=runner_up, groups=groups, level=rows.level, seed=SEED,
                       confirmation_winner=confirmation_winner)
    points = prediction_points_of(later, rows.target_type, checks.facts.distinct_predictions,
                                 calibration=scores.calibration, classes=rows.classes)
    tables = [("table:winner-lead", "Where the winning model leads", checks.lead),
              ("table:winner-stability", "How often the models rank first", checks.stability),
              ("table:winner-predictions", "Predicted against actual", points)]
    artifacts = [ArtifactData(id=artifact_id_of(prefix, rows.target), kind="table",
                              title=f"{title} for {rows.target}", data=table,
                              caption="The data drawn in the Data packet graph.",
                              n=len(later.actual)) for prefix, title, table in tables]
    artifacts.append(ArtifactData(
        id=artifact_id_of("test:winner-check-facts", rows.target), kind="test result",
        title="Observations from checking the winning model", data=asdict(checks.facts),
        caption="The Report compares these observations with the Run file's warning limits.",
        n=checks.facts.rows))
    return artifacts


def _ranking_draws_of(profile: dict[str, object]) -> dict[str, np.ndarray] | None:
    """Read draw scores from a Models checkpoint, with no saved draws in earlier runs."""
    if "ranking_draws" not in profile:
        return None
    return {name: np.asarray(values, dtype=float).reshape(-1, 2)
            for name, values in profile["ranking_draws"].items()}


def _scored_part_of(rows: ModelRows, part: _PartRows, predictions: dict[str, np.ndarray],
                    names: set[str], ranking_draws: dict[str, np.ndarray] | None
                    ) -> PartPredictions:
    """The complete rows, predictions and weights used for scores on one part."""
    weights = _weights_at(rows, part.positions)
    if ranking_draws is not None:
        ranking_draws = {name: draws for name, draws in ranking_draws.items() if name in names}
    return PartPredictions(actual=rows.values[part.positions], units=part.units,
                           weights=weights, ranking_draws=ranking_draws,
                           predictions={name: values for name, values in predictions.items()
                                        if name in names})


def _ranked_pair_of(rows: ModelRows, validation: pd.DataFrame, scores: ModelScores,
                    boards: list[pd.DataFrame],
                    names: set[str]) -> tuple[str, str, str]:
    """The usual Validation comparison pair and the first model by the same held-out rule.

    For a Target with several classes, the usual leaderboard has no single whole-Target
    winner. The checks choose their comparison pair from whole-Target log loss.
    """
    if rows.target_type in CLASS_TYPES:
        ordered = _whole_target_order_of(validation, names)
        later = _whole_target_order_of(scores.table, names)
        return ordered[0], ordered[1] if len(ordered) > 1 else "", later[0]
    board = boards[0]
    ordered = board.loc[board["model"].isin(names), "model"].to_list()
    ordered += sorted(names - set(ordered))
    later = scores.table[scores.table["model"].isin(names)].assign(family="")
    held_out = leaderboard_of(later, size=len(names),
                              yes_no=rows.target_type not in NUMBER_TYPES)
    runner_up = ordered[1] if len(ordered) > 1 else ""
    return ordered[0], runner_up, str(held_out["model"].iloc[0])


def _whole_target_order_of(table: pd.DataFrame, names: set[str]) -> list[str]:
    """The mapped models in order of whole-Target log loss, with scored order breaking ties."""
    scored = table[table["model"].isin(names)].drop_duplicates("model")
    return scored.sort_values("log_loss", kind="stable")["model"].to_list()


def _lead_predictors_of(inputs: StepInputs, rows: ModelRows, winner: str) -> list[str]:
    """Up to five Predictors from the winner's importance table, or its fitted list."""
    card = artifact_of(inputs.earlier["models"], card_id_of(rows.target, winner),
                       missing_ok=True)
    if card is None or not card.data["predictors"]:
        return rows.predictor_sets["full"][:MOST_LEAD_PREDICTORS]
    importances = card.data.get("importances", {}).get("table", [])
    finite = [item for item in importances if isinstance(item["predictor"], str)
              and item["importance"] is not None and math.isfinite(item["importance"])]
    chosen = [item["predictor"] for item in
              sorted(finite, key=lambda item: -item["importance"])]
    chosen += [item["name"] for item in card.data["predictors"]]
    return list(dict.fromkeys(chosen))[:MOST_LEAD_PREDICTORS]


def _winner_groups_of(rows: ModelRows, later: _PartRows, segments: Iterator[Segment],
                      predictors: list[str]) -> Iterator[tuple[str, str, np.ndarray]]:
    """The top Predictor bins, re-formed Segments and calendar periods."""
    for name in predictors:
        yield from _lead_predictor_groups(rows, later.positions, name)
    for segment in segments:
        yield "Segment", segment.name, segment.positions
    periods = naive_segments_of(later.table, [], None, period_columns=later.period_columns)
    if later.time_column is not None:
        periods += naive_segments_of(later.table, [later.time_column], None)
    for period in periods:
        yield "Period", period.name, period.positions


def _lead_predictor_groups(rows: ModelRows, positions: np.ndarray,
                           name: str) -> Iterator[tuple[str, str, np.ndarray]]:
    """Quintile bins for a measure and the fitted levels for a category."""
    values = rows.predictors[name][positions]
    if name in rows.levels:
        labels = rows.levels[name]
        codes = values.astype(int)
    else:
        probabilities = np.linspace(0.0, 1.0, LEAD_PREDICTOR_BINS + 1)
        edges = np.unique(exact_quantiles(values, probabilities))
        codes = np.searchsorted(edges[1:-1], values, side="right")
        labels = [f"{number_text(low)} to {number_text(high)}"
                  for low, high in zip(edges, edges[1:])]
        if not labels:
            labels = [number_text(edges[0])]
    ordered = np.argsort(codes, kind="stable")
    counts = np.bincount(codes, minlength=len(labels))
    stops = np.cumsum(counts)
    for label, count, stop in zip(labels, counts, stops):
        if count:
            yield name, label, ordered[stop - count:stop]


def _later_views_of(rows: ModelRows, scores: ModelScores) -> list[_View]:
    """`_views_of` on the Confirmation part, from the models scored there."""
    actual = rows.values[scores.positions]
    if rows.target_type not in CLASS_TYPES:
        return [_View(label="", actual=actual, predicted=scores.predictions,
                      yes_no=rows.target_type not in NUMBER_TYPES)]
    return _class_views_of(rows, actual, scores.predictions)


def _confirmation_scores_result(target: str, rows: ModelRows, scores: ModelScores,
                                candidates: _Candidates, *, ranked: set[str],
                                unavailable: bool = False,
                                rows_before_network: ModelRows | None = None) -> StepResult:
    """The Confirmation part's scores as an Artifact, its calibration curves, its confusion
    matrices or error distributions, and a claim for each chosen model, marked as checked on
    the Confirmation part: exploratory, never primary, since the run chose the model itself.
    With three or more years of history the models with Segment tables are scored too, for
    the Leads' persistence, and the table's `why_scored` column says why each model is there.
    Its `compared_for_first` column marks the `ranked` models, those compared for first place
    on each part, where any model was checked. The caption says what the Bayesian network did
    to the rows: how many of `rows_before_network` `rows` leaves out, or, where
    `unavailable`, that it shares none."""
    chosen = candidates.chosen
    scores_id = artifact_id_of("table:confirmation-scores", target)
    checked = [name for name in chosen if name in scores.predictions]
    is_score_missing = unavailable and NETWORK in candidates.scored
    sentences = [_scored_models_text_of(checked, rows.level), _scored_rows_sentence_of(rows),
                 _network_rows_sentence_of(rows, rows_before_network, unavailable,
                                           is_score_missing),
                 _filled_n_sentence_of(rows, scores), _weights_sentence_of(rows),
                 OPENINGS_SENTENCE]
    table = scores.table.copy()
    if checked:
        sentences.append(RANKED_SENTENCE)
        table.insert(1, "compared_for_first", table["model"].isin(ranked))
    if candidates.tests_persistence:
        sentences.append(WHY_SCORED_SENTENCE)
        if not is_score_missing:
            sentences.append("Where at least two models have Segment tables, Confirmation "
                             "checks whether each Lead's gap shows again for those same "
                             "models, picked or not.")
        left_out_count = candidates.left_out_count_of(scores)
        if left_out_count:
            verb = "was" if left_out_count == 1 else "were"
            sentences.append(f"{count_of(left_out_count, 'other model')} {verb} compared on "
                             "Validation only: neither picked nor given a Segment table.")
        reasons = {model: candidates.why_scored(model) for model in table["model"].unique()}
        table.insert(2 if checked else 1, "why_scored", table["model"].map(reasons))
    caption = " ".join(sentence for sentence in sentences if sentence)
    shown = "chosen models and those for the Leads" if candidates.tests_persistence \
        else "chosen models"
    result = StepResult(artifacts=[_table_artifact(
            scores_id, f"{target}'s {shown} on the Confirmation part", table, caption)])
    result.artifacts.extend(_score_details_of(rows, scores))
    for name, curve in scores.calibration.items():
        result.artifacts.append(_table_artifact(
                artifact_id_of("table:confirmation-calibration", target, name),
                f"Calibration of {name} on the Confirmation part",
                curve, calibration_caption_of("Confirmation")))
    for row in scores.table.to_dict("records"):
        if row["model"] in chosen:
            result.claims.append(_confirmation_claim(target, row, scores_id, rows.level))
    return result


def _scored_models_text_of(checked: list[str], level: float) -> str:
    """Which models the Confirmation table scores: those `checked`, how each was picked, and
    what their intervals at confidence `level` resample. The baseline is what they are set
    beside, never one of them."""
    picked = [name for name in checked if not name.startswith(f"{BASELINE_ROW} (")]
    if not picked:
        return "The baseline was scored on the Confirmation part."
    return ("This table scores, on the Confirmation part, the models picked on the Validation "
            f"part, beside the baseline. The models picked are {joined_as_list(picked)}: each "
            "leaderboard's winner, the best of each other kind of model (family) in its top "
            "slots, the best plain fit where a guided search ran, and the best model of each "
            f"Segment. The {intervals.level_text(level)} intervals resample whole Units, the "
            f"same resamples for every model (seed {SEED}).")


def _scored_rows_sentence_of(rows: ModelRows) -> str:
    """How many of the Confirmation part's rows every model is scored on, and which."""
    counts = rows.counts.set_index("part").loc[CONFIRMATION]
    present = "present or filled" if rows.fills else "present"
    return (f"Every model is scored on the same {number_text(counts['complete'])} of "
            f"{number_text(counts['rows'])} Confirmation rows: those the Split didn't leave "
            f"out, with {rows.target} and the Unit key present and every Predictor on any of "
            f"the models' Predictor lists {present}.")


def _network_rows_sentence_of(rows: ModelRows, rows_before_network: ModelRows | None,
                              shares_no_row: bool, is_score_missing: bool) -> str:
    """What the Bayesian network did to `rows`, the ones every model is scored on: how many of
    `rows_before_network` they leave out for it, or, where it `shares_no_row`, that it limits
    none; "" where it changed nothing."""
    if is_score_missing:
        return ("The Bayesian network shares no complete Confirmation rows with the other "
                "models, so its Confirmation score is unavailable.")
    if shares_no_row:
        return ("The Bayesian network shares no complete Confirmation rows with these models, "
                "so it is set aside and doesn't limit the rows they are scored on.")
    if rows_before_network is None or rows_before_network is rows:
        return ""
    before, after = [int(part.counts.set_index("part").at[CONFIRMATION, "complete"])
                     for part in (rows_before_network, rows)]
    return (f"The {number_text(after)} also leave out {count_of(before - after, 'row')} "
            "meeting those conditions that the Bayesian network can't predict, whether or not "
            "this table lists the network.")


def _search_gain_artifacts(rows: ModelRows, scores: ModelScores,
                           boards: list[pd.DataFrame]) -> list[ArtifactData]:
    """The search's gain on the Confirmation part (`suite_models.search_gain_of`): for each
    view whose leaderboard's winner is a search's candidate, how much better it scores than
    the best plain fit, both chosen on the Validation part and scored here on the same
    resamples; none where every winner is a plain fit or the Target has several classes."""
    if rows.target_type not in (*NUMBER_TYPES, "boolean"):
        return []
    measure = ranking_measures_of(rows.target_type == "boolean")[0]
    gains = []
    for board in boards:
        if "plain_fit" not in board or bool(board["plain_fit"].iloc[0]):
            continue
        winner = str(board["model"].iloc[0])
        plain = str(board.loc[board["plain_fit"].astype(bool), "model"].iloc[0])
        if winner not in scores.ranking_draws or plain not in scores.ranking_draws:
            continue
        gain, (low, high) = search_gain_of(scores, winner, plain, rows.target_type)
        gains.append({"winner": winner, "plain_fit": plain, "measure": measure, "gain": gain,
                      "gain_low": low, "gain_high": high})
    if not gains:
        return []
    better = ("how far its median error is below" if measure == "median_error"
              else "how far its AUC is above")
    return [ArtifactData(
        id=artifact_id_of(SEARCH_GAIN, rows.target), kind="table",
        title=f"The search's gain over the plain fit for {rows.target}, on the Confirmation "
              "part",
        caption=(f"The leaderboard's winner, a candidate of the search, against the best plain "
                 f"fit, both chosen on the Validation part: the gain is {better} the plain "
                 f"fit's, above 0 where the winner does better, with its "
                 f"{intervals.level_text(rows.level)} interval from the paired difference on "
                 "each of the Confirmation part's Unit resamples, which scored both together. "
                 "Where the interval holds 0, the search's gain wasn't confirmed."),
        n=len(scores.positions), data=pd.DataFrame(gains))]


def _confirmation_claim(target: str, row: dict[str, object], scores_id: str,
                        level: float) -> Claim:
    """A chosen model's score on the Confirmation part, its interval at confidence `level`, as
    an exploratory claim marked as checked there: the run chose the model on the Validation
    part, so its score is never primary. A step can't know how many times the run has opened
    that part, which the runner counts: explore's Report says it beside the claim."""
    measure = "median_error"
    if "auc" in row and json_number_of(row["auc"]) is not None:
        measure = "auc"
    whose = _whose_of(target, row["class"])
    text = (f"On the Confirmation part, {row['model']} predicts {whose} with "
            f"{measure.replace('_', ' ')} {number_text(row[measure])} "
            f"({intervals.level_text(level)} interval "
            f"{number_text(row[f'{measure}_low'])} to {number_text(row[f'{measure}_high'])}) "
            f"over {count_of(int(row['rows']), 'row')}, and skill against the baseline model "
            f"{number_text(row['skill_against_baseline'])} (0 is no better than the baseline, "
            "1 is no miss at all).")
    return Claim(text=text, n=int(row["rows"]), primary=False, checked_on_confirmation=True,
                 citations=[scores_id],
                 target=target, estimate=json_number_of(row[measure]),
                 interval=_interval_of(row[f"{measure}_low"], row[f"{measure}_high"]),
                 guide_entries=list(CONFIRMATION_ENTRIES))


def _segments_again(inputs: StepInputs, profile: dict[str, object],
                    parts: tuple[_PartRows, _PartRows], found: list[Segment],
                    views: tuple[_View, _View], grouping: list[str],
                    level: float, compared: list[str]) -> StepResult:
    """The ranked Segments found by the tree or scan, any ranked unusual rows and the worst one,
    re-formed on the Confirmation part and scored there with the Validation Leaderboard winner,
    the first of `compared`. With three years of history, check the Leads' persistence for
    the models in `compared` that had Segment tables on Validation. Each interval and test is
    at confidence `level`, and each Segment is marked against the Objective's smallest
    difference."""
    view, later = views
    best = compared[0]
    target = profile["target"]
    smallest_difference = smallest_difference_of(inputs.run_file["objective"], target)
    earlier = inputs.earlier["segments_and_leads"]
    tables = {name: artifact_of(earlier, artifact_id_of("table:segments", target, view.label,
                                                        name)).data
              for name in _models_in_fit_order(view, compared)}
    best_table = tables[best]
    later_kinds = best_table["kind"].isin(["tree", "scan", "unusual"])
    picked = best_table[best_table["ranked"] & (later_kinds | best_table["worst_looking"])]
    reformed = _reformed_segments_of(found, set(picked["segment"]), parts, grouping)
    scored = segment_table_of(reformed, later.actual, later.predicted[best], parts[1].units,
                              parts[1].periods, yes_no=view.yes_no, seed=SEED, level=level,
                              smallest_difference=smallest_difference, part="Confirmation")
    reformed_names = {segment.name for segment in reformed}
    not_reformed = [str(name) for name in picked["segment"] if name not in reformed_names]
    table_id = artifact_id_of("table:segments-confirmation", target, view.label)
    result = StepResult(sizes=segment_sizes_of(reformed, 0), artifacts=[_table_artifact(
            table_id,
            f"The found Segments of {target}, scored again on the Confirmation part", scored,
            " ".join(sentence for sentence in [
                "The ranked Segments the tree and scan found on Validation, any ranked "
                "unusual rows and the worst-looking Segment, re-formed on Confirmation "
                "by the same "
                f"rule and scored there with {best}, first on the Validation Leaderboard. "
                "A found Segment's gap tends to shrink on fresh rows.",
                _worst_segment_sentence(best_table, best, _whose_of(target, view.label)),
                _not_reformed_sentence(len(picked), not_reformed)] if sentence))])
    add_result(result, segment_tests_of(scored, table_id, target, best, "Confirmation"))
    if (len(tables) < 2 or profile["years_of_history"] < YEARS_TO_TEST_PERSISTENCE
            or not tables.keys() <= later.predicted.keys()):
        return result
    leads = _persisting_leads(found, tables, parts, views, best, profile, grouping, level,
                              smallest_difference)
    result.artifacts.append(_leads_artifact(profile, view, leads, compared))
    return result


def _not_reformed_sentence(picked: int, not_reformed: list[str]) -> str:
    """What the Confirmation part's Segment table leaves out, and why: no Segment to score
    again, or those picked that hold no row of that part (a month it doesn't hold)."""
    if picked == 0:
        return ("No Segment the tree or the scan found is ranked, and none is worst-looking, "
                "so only the overall row is scored here.")
    if not not_reformed:
        return ""
    return (f"These Segments hold no row of the Confirmation part (such as a month it doesn't "
            f"cover), so they aren't scored there: {joined_as_list(not_reformed)}.")


def _persisting_leads(found: list[Segment], tables: dict[str, pd.DataFrame],
                      parts: tuple[_PartRows, _PartRows], views: tuple[_View, _View],
                      best: str, profile: dict[str, object], grouping: list[str],
                      level: float, smallest_difference: float | None) -> list[Lead]:
    """The Leads among the Segments that can be re-formed on the Confirmation part, the
    latest year, where their persistence is tested at confidence `level`, each Segment marked
    against the Objective's `smallest_difference`."""
    view, later = views
    every_name = {segment.name for segment in found}
    reformable = _reformed_segments_of(found, every_name, parts, grouping)
    names = {segment.name for segment in reformable} | {"overall"}
    kept = [segment for segment in found if segment.name in names]
    shown = {model: table[table["segment"].isin(names)] for model, table in tables.items()}
    later_tables = segment_tables_of(
        reformable, later.actual,
        {model: later.predicted[model] for model in tables},
        parts[1].units, parts[1].periods, yes_no=view.yes_no, seed=SEED, level=level,
        smallest_difference=smallest_difference, part="Confirmation")
    return leads_of(kept, shown, parts[0].table, view.actual, view.predicted[best],
                    parts[0].units, profile["predictors"],
                    years_of_history=profile["years_of_history"], later_tables=later_tables,
                    seed=SEED, level=level)


def _reformed_segments_of(found: list[Segment], names: set[str],
                          parts: tuple[_PartRows, _PartRows],
                          grouping: list[str]) -> list[Segment]:
    """Each Segment of `found` named in `names` re-formed on the Confirmation part's rows, as
    a Segment of those rows by the same name: a naive Segment of a Grouping column's value,
    or of a value in a month, and a tree's or scan's Segment by its rule
    (`segments.rows_meeting`), a measured Predictor's range or category values. A cluster
    can't be, and a Segment that holds no row of the Confirmation part (a month it doesn't
    hold) isn't."""
    if not names:
        return []
    later = parts[1]
    naive = {segment.name: segment for segment in naive_segments_of(
        later.table, grouping, later.time_column, period_columns=later.period_columns)}
    reformed = []
    seen = set()
    for segment in found:
        if segment.name not in names or segment.name in seen:
            continue
        seen.add(segment.name)
        if segment.kind == "naive" and segment.name in naive:
            reformed.append(naive[segment.name])
        else:
            found_again = _segment_from_rule(segment, later)
            if found_again is not None:
                reformed.append(found_again)
    return reformed


def _segment_from_rule(segment: Segment, later: _PartRows) -> Segment | None:
    """Re-form a tree, scan or unusual-row Segment on Confirmation."""
    if segment.kind == "unusual":
        return later.unusual
    if segment.kind not in ("tree", "scan"):
        return None
    positions = rows_meeting(later.table, segment.conditions)
    if len(positions) == 0:
        return None
    return replace(segment, rows=positions)


def _winner_reformed_segments_of(later: _PartRows, rules: dict[str, Segment],
                                 grouping: list[str]) -> Iterator[Segment]:
    """Re-form overlapping rules separately, keeping only one naive grouping's rows at once."""
    for column in grouping:
        for segment in naive_segments_of(later.table, [column], later.time_column):
            if segment.name in rules:
                yield segment
    for segment in rules.values():
        found_again = _segment_from_rule(segment, later)
        if found_again is not None:
            yield found_again
