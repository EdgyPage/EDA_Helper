"""explore's `models` step (a Decision): the models on every Predictor offered ("full") and
on those the pruning Decisions keep ("pruned"), scored on the Validation part, with each
view's leaderboard, the checks that propose more models, the fills, each fit's details and
Model card, the curves, and the decision from the stated costs. Later steps read the models
back or fit them again on the same rows, lists and seed (`steps_explore` describes the
Workflow whole).
"""

from __future__ import annotations

import datetime
import math
import time
import warnings
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from contextlib import AbstractContextManager
from dataclasses import asdict, dataclass, field, replace
from itertools import chain
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tools.sm_exceptions import IterationLimitWarning

from . import bayesian_network, intervals, screens, search, survival, understanding
from .artifacts import artifact_id_of, artifact_of, json_number_of
from .augmentation import (
    OVERSAMPLING, balanced_row_count_of, validation_calibration_of,
)
from .cache import read_column_index
from .checkpoints import inner_part, rows_fingerprint, write_inner_line
from .clean_dataset import (CONFIRMATION, PART_COLUMN, PARTS, TRAINING, VALIDATION,
                            open_clean_dataset, unit_key_text_ranks_of)
from .conformal import (
    MIN_LEVEL_VALIDATION_ROWS, ConformalIntervals, ConformalSets, QuantileEnds,
    calibrate_intervals, calibrate_sets, quantile_ends_of,
)
from .costs import StatedCost, model_cost_of
from .error_costs import CostAssessment, CostDecision, DecisionRows, decisions_from_costs
from .graph import read_causal_graph
from .halving import (FIT_MEMORY_LIMIT, RUNG_TRAINING_ROWS, HalvingCandidate, candidates_of,
                      round_charges, round_samples, run_halving)
from .interactions import saved_interaction_of
from .lineage import decision_in, lineage_of, read_lineage, standing_ids_under, stands
from .missing_data import (
    FILL_PROPOSAL_PREFIX, Fill, fill_costs_of, fill_proposal_of, filled_n_text,
)
from .model_cards import (
    FittedWith, conformal_of, cox_card_of, decisions_of, design_record_of, feature_recipes_of,
    fitted_on_list, model_card_of, replay_rote_feature, with_interaction_columns,
)
from .predictor_record import (ListComparison, ModelReliance, PredictorRow,
                               predictor_record_of)
from .reduction import (NEIGHBOUR_COLUMNS_AS_IS, NEIGHBOUR_LISTS_CHANGE,
                        exceeds_neighbour_memory, fit_neighbour_space)
from .records import (
    ArtifactData, Claim, LineageEntry, ModelToWrite, Proposal, Sample, SearchCandidate,
    SearchStageResult, StageTrial, StepInputs, StepResult,
)
from .refusals import Refused, refuse
from .run_file import FILLS, OUT, SETTINGS, SHRINK_CYCLES, target_units_of
from .run_plan import (BASELINE_ROW, BEST, BLANKET_SOURCE, SCREEN_METHODS, add_result,
                       best_of_latest_run, column_types_of, has_rare_class,
                       interaction_options_of)
from .run_summary import NEIGHBOUR_LISTS, SEARCH_PROFILE, model_sizes_of
from .search import _loss_name_of
from .segments import (
    leaderboard_of, leaderboard_slots_of, ranked_rows_of, ranking_measures_of,
    ranking_rule_of, resampled_auc_of,
)
from .steps_explore import (
    MODELS_PROFILE, NOT_COMPARED_ROWS, PREDICTOR_RECORD, RULED_OUT, SEARCH_PATH,
    SEARCH_RUNGS, SEARCH_STAGES, SEED,
    TIME_TO_EVENT_TYPE,
    WITH_INTERACTIONS, _check_suite_names, _opened_columns, _every_predictor_in, _interval_of,
    _predictor_sets_of, _profile_of,
    _table_artifact, _targets_of, _whose_of,
)
from .steps_explore_features import (
    _rote_features_of, _rote_inputs, _with_rote_features,
)
from .steps_explore_interactions import (
    _check_plain_alongside, _kept_interaction_fits_again, _read_interaction_sources,
    _replayed_interactions, _with_interaction_fits, _without,
    tried_with_interactions_sentence,
)
from .steps_explore_model_rows import (
    DesignFingerprints, FitCheckpoints, TargetFits, _ExploreNetwork, _explore_network_of,
    _fit_model_rows, _generated_model_names,
    _left_out_column_of, _model_columns_of, _model_rows_from, _network_columns_of,
    _network_comparison_rows, _saved_feature_names, _unvarying_sentence, _weight_column_name,
    _weight_column_of, _weights_sentence_of,
)
from .suite_models import (
    CHANCE_TYPES, CLASS_TYPES, EXPLANATORY_ROWS, KERNEL_SVM, MODEL_PROPOSAL_PREFIX, MODELS,
    NUMBER_TYPES, QUANTILE_ROWS, TIME_TO_EVENT, FittedModel, ModelFits, ModelRows, ModelScores,
    ScoreRefusal,
    SkippedFitWarning, TimeToEventScores, _design_of, _neighbour_columns_of, _terms_of,
    chance_refusal_of,
    complete_follow_up_of,
    complete_rows_sentence, cox_pooled_levels_of,
    elastic_net_inference_of, fill_lineage_of, fill_training_rows_of, fills_table_of,
    effective_settings_of, fit_with_warnings, fitting_rows_of, kernel_column_cap,
    merged_fits, model_checks_of,
    model_name_of, model_proposals_of, model_row, pooled_levels_lineage_of, pooling_lineage_of,
    prediction_ranking_of, predictions_of,
    quantile_model_of, ranking_keys_of, settings_of, time_to_event_fits_of,
    time_to_event_scores_of, validation_scores_of,
)
from .target_gate import TARGET_GATE, TargetGate, target_gate_of
from .text import number_text, percent_text
from .wording import level_words


PRUNING_STEP = "collinearity_and_pruning"
GRID_STEP = "predictors_against_targets"
RUN_PLAN_STEP = "run_plan_proposal"
MODEL_CURVE_DATA = "test:model-curve"
LEARNING_CURVE_DATA = "test:learning-curve"
OPTIONAL_MODEL_PROPOSAL_PREFIXES = (MODEL_PROPOSAL_PREFIX, FILL_PROPOSAL_PREFIX)
# The table of the Training rows each Predictor costs, which a fill Proposal cites.
FILL_COSTS = "table:fill-costs"
# The warning naming each fill's indicator left out since it never varies on Training.
FILL_WARNING = "test:fill-warning"
# How the ids of a Target's decision from the stated costs (`objective.costs`) begin: chosen
# on the Validation part, with a yes/no Target's cost curve, then checked once on the
# Confirmation part with its confusion matrix redrawn at it.
COST_DECISION = "table:cost-decision"
COST_CURVE = "table:cost-curve"
COST_CURVE_GRAPH = "graph:cost-curve"
CONFIRMATION_COST_DECISION = "table:confirmation-cost-decision"
CONFIRMATION_COST_CONFUSION = "table:confirmation-cost-confusion"
# The Statistics guide entries of a decision's Claim, by its rule (`_cost_rule_of`).
COST_ENTRIES = {
    "threshold": ("threshold-from-costs", "cost-curve", "calibration-curve",
                  "unit-resampled-interval"),
    "cost-weighted": ("cost-weighted-rule", "unit-resampled-interval"),
}


# Each size group of models and the most Predictors one in it reads; more is MOST_PREDICTORS.
SIZE_GROUP_ENDS = {"1-2": 2, "3-4": 4, "5-8": 8, "9-16": 16}
MOST_PREDICTORS = "17+"
SIZE_GROUPS_TEXT = f"{', '.join(SIZE_GROUP_ENDS)} or {MOST_PREDICTORS}"
# Each leaderboard's best model of each size group, and each searched model's smallest list
# that scores about as well as its best.
SIZE_GROUPS = "table:size-groups"
SMALLEST_LISTS = "table:smallest-lists"


@dataclass(frozen=True, kw_only=True)
class ScoreDetailIds:
    """How the ids of what the scores' table can't show in one number begin, on one part,
    each followed by the Target (and a confusion matrix's model): each model's confusion
    matrix, its errors' percentiles and its histogram's bins, and the histogram explore's
    Report draws from those bins."""

    confusion: str
    error_percentiles: str
    error_bins: str
    error_histogram: str


# Each part the models are scored on, as `ModelScores.part` names it, and its score details'
# ids.
SCORE_DETAIL_IDS = {
    "validation": ScoreDetailIds(
        confusion="table:confusion", error_percentiles="table:error-percentiles",
        error_bins="table:error-bins", error_histogram="graph:error-bins"),
    "confirmation": ScoreDetailIds(
        confusion="table:confirmation-confusion",
        error_percentiles="table:confirmation-error-percentiles",
        error_bins="table:confirmation-error-bins",
        error_histogram="graph:confirmation-error-bins")}


def models(inputs: StepInputs) -> StepResult:
    """The full and pruned models, scored on the Validation part: every default, or only
    those the Run file's `suite.only` chooses."""
    result = StepResult()
    for _, found in _model_results_of(inputs, FitCheckpoints(run_folder=None)):
        add_result(result, found)
    return result


def _model_results_of(inputs: StepInputs, saved: FitCheckpoints
                      ) -> Iterator[tuple[str, StepResult]]:
    """Yield one Target's fits and scores at a time so the runner can release each fit. The
    plain fits and the search's read back each fit kept in `saved` under its design, and keep
    those they make (D13)."""
    _check_suite_names(inputs.run_file["suite"]["add"])
    only, best_from = _chosen_models_of(inputs)
    for target in _targets_of(inputs):
        yield target, _models_of(inputs, target, only=only, best_from=best_from, saved=saved)


# --- Models -----------------------------------------------------------------------------------


def _chosen_models_of(inputs: StepInputs) -> tuple[dict[str, list[str]] | None, str | None]:
    """The models the Run file's `suite.only` chooses for each Target, by their Run file
    names, and the earlier run "best" read them from: None and None where it is null, so every
    default runs. A list gives each Target the models it names that read the Target's type,
    and each that reads no Target of the run, which the fit leaves out with a warning."""
    only = inputs.run_file["suite"]["only"]
    if only is None:
        return None, None
    if only == BEST:
        best = best_of_latest_run(inputs.run_file, inputs.study_folder)
        return best.models, best.run
    types = {target: _library_type_of(_profile_of(inputs.earlier, target)["target_type"])
             for target in _targets_of(inputs)}
    chosen = {target: [] for target in types}
    for name in only:
        row = model_row(name)
        if row.tier == OUT:
            continue
        reads = set(row.target_types)
        reads_no_target = not reads & set(types.values())
        for target, target_type in types.items():
            if target_type in reads or reads_no_target:
                chosen[target].append(name)
    return chosen, None


def _library_type_of(target_type: str) -> str:
    """A Target's type as the Model library's rows name it: a time-to-event Target's is
    `suite_models.TIME_TO_EVENT`."""
    return TIME_TO_EVENT if target_type == TIME_TO_EVENT_TYPE else target_type


def _models_of(inputs: StepInputs, target: str, *, only: dict[str, list[str]] | None,
               best_from: str | None, saved: FitCheckpoints) -> StepResult:
    """One Target's models, on every Predictor offered and on those its pruning Decisions
    keep, scored on the Validation part, with their checks and Proposals: every default, or,
    where `only` gives the Target's list, only those (`best_from` naming the earlier run
    "best" read them from). A time-to-event Target's are the baseline and cox
    (`_time_to_event_models_of`). The plain fits and the search read back and keep their
    fits in `saved`."""
    profile = _profile_of(inputs.earlier, target)
    pruning = [proposal for proposal in inputs.earlier[PRUNING_STEP].proposals
               if proposal.id.startswith(f"prune:{target}:")]
    sets, entries = _predictor_sets_of(inputs, profile, pruning)
    chosen = None if only is None else only[target]
    if profile["time_to_event"] is not None:
        return _time_to_event_models_of(inputs, profile, sets, entries, chosen)
    added = _added_models_of(inputs.run_file, target)
    settings = inputs.run_file["suite"]["settings"]
    columns = _model_columns_of(inputs.study_folder, profile, sets)
    fill_proposal = _fill_proposal_of(inputs.run_file, profile, sets, columns)
    proposed_fill = None if fill_proposal is None else fill_proposal.proposal
    fills, filled_by = _fills_of(inputs.run_file, proposed_fill)
    made = _rote_features_of(inputs, profile, sets, columns, chosen=chosen, added=added,
                             fills=fills)
    sets = _with_rote_features(sets, made.features)
    saved_features = [feature.saved() for feature in made.features]
    unpooled = _saved_feature_names(saved_features, "quantile bins")
    level = intervals.confidence_of(inputs.run_file)
    network = _named_network_of(inputs.study_folder, profile, added, chosen, level, settings)
    rows = _model_rows_from(columns, profile, sets, level, settings, fills, seed=SEED,
                            generated=_saved_feature_names(saved_features), unpooled=unpooled)
    result = StepResult(lineage_entries=entries)
    add_result(result, made.result)
    setup = {"target": target, "predictor_sets": sets, "added": added, "only": chosen,
             "best_from": best_from, "weights": _weight_column_of(rows), "settings": settings,
             "fills": fills, "features": saved_features}
    records = TargetFits(saved)
    rows, plain = _with_interaction_fits(
        inputs, profile, columns, rows, setup, result, network, records)
    clusters = [proposal.columns for proposal in pruning]
    rows, fits, path, rounds = _with_search(inputs, rows, plain, setup, result.proposals,
                                            columns, saved, clusters)
    result.artifacts.extend(path)
    result.sizes.update(model_sizes_of(rows, fits.fits))
    result.sizes.update(network.sizes)
    if rows.graph_rows is not None:
        setup["causal_graph"] = network.version
    scored = _scored_models_of(inputs, profile, rows, (plain, fits), setup, result, clusters,
                               fill_proposal, filled_by, network, rounds)
    _keep_final_fits(records, scored, rows, setup, network)
    return scored


def _keep_final_fits(records: TargetFits, result: StepResult, rows: ModelRows,
                     setup: dict[str, object], network: _ExploreNetwork) -> None:
    """Keep the designs of the graph's fit and the searched fits that survived scoring,
    under their final names. The other fits were kept as they were made."""
    candidates = {item["name"]: item for item in setup["search"]["candidates"]}
    for item in result.study_items:
        if not isinstance(item, ModelToWrite):
            continue
        fit = item.fit
        candidate = candidates.get(fit.name)
        if fit.row == bayesian_network.MODEL:
            records.write(model_row(fit.row), rows.graph_rows, fit.predictor_set,
                          (fit, list(network.warnings)))
        elif candidate is not None:
            records.write(model_row(fit.row), rows, fit.predictor_set, (fit, []),
                          candidate=candidate)


def _with_refusals_recorded(fits: ModelFits, refusals: dict[str, str],
                            setup: dict[str, object], result: StepResult,
                            target: str) -> ModelFits:
    """Record the `refusals` in `setup`, and the candidates they drop in the Target's search
    path. Gives `fits`, with those candidates among its warnings where there is no path."""
    setup["refusals"] = refusals
    skipped = _drop_refused_candidates(setup["search"], refusals)
    path = artifact_of(result, artifact_id_of(SEARCH_PROFILE, target), missing_ok=True)
    if path is None:
        # A pinned model of a Target whose search the Target gate stopped has no path.
        return replace(fits, warnings=[*fits.warnings, *skipped])
    if skipped:
        path.data.setdefault("skipped", []).extend(skipped)
    return fits


def _scored_models_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                      plain_and_every: tuple[ModelFits, ModelFits], setup: dict[str, object],
                      result: StepResult, clusters: list[list[str]],
                      fill_proposal: _FillProposal | None, filled_by: str | None,
                      network: _ExploreNetwork, rounds: _Rounds | None) -> StepResult:
    """Score the surviving fits, the plain fit's and the search's together, and save the
    evidence and settings later steps replay. The coefficients, trees and learning curves are
    the plain fit's. A fit the search refused (`setup["refusals"]`) isn't scored. One its
    `rounds` ruled out (`setup["ruled_out"]`) is scored and shown, but has no rank, isn't
    saved and is left out of the later steps. Permutation importance is measured for the
    models in the leaderboards' shown slots and the fits the rounds read. Where the search
    ran with its rounds, what they ruled out and the record of every Predictor are saved
    too."""
    target = rows.target
    plain, fits = plain_and_every
    to_score = _without_refusals(fits, setup.get("refusals", {})).fits
    scores = validation_scores_of(to_score, rows, SEED, keep_ranking_draws=True)
    refusals = setup.get("refusals", {}) | scores.refusals
    if refusals:
        fits = _with_refusals_recorded(fits, refusals, setup, result, target)
    scored = _without_refusals(fits, refusals)
    scored_plain = _without_refusals(plain, refusals)
    ruled_out = {} if rounds is None else rounds.ruled_out
    if ruled_out:
        setup["ruled_out"] = ruled_out
    counts = _predictor_counts_of(fits.fits, rows.fills, setup)
    leaderboards = [_with_sizes(board, counts, _leading_measure_of(rows))
                    for board in _leaderboards_of(inputs, rows, plain, scores, setup)]
    setup["ranking_draws"] = _saved_ranking_draws(scores, _mapped_model_names_of(
        scores, [artifact.data for artifact in leaderboards]))
    ends, unfit = _fitted_quantile_ends(rows, float(inputs.run_file["suite"]["coverage"]))
    setup["quantile_ends"] = _quantile_ends_record(ends)
    result.artifacts.extend([
        _model_setup_artifact(rows, setup),
        _model_score_table_of(target, rows, scores, rows.predictor_sets),
        *_score_details_of(rows, scores), *leaderboards])
    add_result(result, _model_details_of(inputs.run_file, rows, scored, scores, scored_plain))
    decided = _cost_decision_result(inputs, profile, rows, scores, leaderboards)
    add_result(result, decided)
    add_result(result, _fills_result(rows, fill_proposal, filled_by))
    calibrated = _prediction_intervals_of(inputs, profile, rows, scored, scores, ends, unfit)
    result.artifacts.extend([calibrated, *_size_group_tables_of(rows, scores, leaderboards)])
    importances = {} if rounds is None else rounds.importances
    if rounds is not None:
        pick = str(leaderboards[0].data["model"].iloc[0])
        result.artifacts.extend(_ruled_out_artifacts(
            inputs, rows, rounds, scored, scores, clusters, pick=pick))
    result.artifacts.extend(_measure_model_evidence(
        inputs, profile, rows, fits, refusals=ruled_out | refusals, chosen=setup["only"],
        entries=result.lineage_entries, leaderboard=leaderboards[0], clusters=clusters,
        shown=_models_shown_of(inputs, leaderboards), importances=importances,
        fitted_with=_fitted_with_of(profile, setup, decided, calibrated),
        searched={item["name"]: item["settings"] for item in setup["search"]["candidates"]},
        network=network))
    result.artifacts.extend(_learning_evidence_of(inputs, profile, rows, scored_plain, network))
    result.study_items.extend(ModelToWrite(target=target, fit=fit)
                              for fit in _without_refusals(scored, ruled_out).fits)
    return result


def _leaderboards_of(inputs: StepInputs, rows: ModelRows, plain: ModelFits,
                     scores: ModelScores, setup: dict[str, object]) -> list[ArtifactData]:
    """Each view's leaderboard: the ranked models, with what the interactions added to which
    are checked, then the fits with no rank, those the search's rounds ruled out and those of
    the `plain` fits refused."""
    ruled_out = setup.get("ruled_out", {})
    choices = setup["search"]["choices"]
    candidates = _leaderboard_candidates_of(rows, scores, choices)
    leaderboards = _leaderboard_artifacts(leaderboard_slots_of(inputs.run_file), rows, scores,
                                          candidates, ruled_out)
    if setup.get("interaction_models"):
        leaderboards = [_check_plain_alongside(board, setup["interaction_models"])
                        for board in leaderboards]
    if setup.get("not_tried_with_interactions"):
        tried = tried_with_interactions_sentence(setup)
        leaderboards = [replace(board, caption=f"{board.caption} {tried}")
                        for board in leaderboards]
    _add_unranked_rows(leaderboards, list(candidates.values()), ruled_out,
                       _refused_rows_of(plain, setup.get("refusals", {}), choices))
    family_lists = setup["search"].get("family_lists", {})
    if family_lists:
        leaderboards = [_with_family_lists(board, family_lists) for board in leaderboards]
    return leaderboards


def _leading_measure_of(rows: ModelRows) -> str:
    """The measure the leaderboards of the Target of `rows` rank by first."""
    return ranking_measures_of(rows.target_type not in NUMBER_TYPES)[0]


def _size_group_of(count: int) -> str:
    """The size group of a model that reads `count` Predictors, each group twice as wide as
    the last; empty for one that reads none."""
    if count == 0:
        return ""
    for group, most in SIZE_GROUP_ENDS.items():
        if count <= most:
            return group
    return MOST_PREDICTORS


def _predictor_count_of(names: Iterable[str], sources: dict[str, list[str]],
                        fills: Iterable[Fill]) -> int:
    """How many Predictors a fit on `names` reads: each interaction counted by the ones it is
    made from (`sources`), and a missing indicator of `fills` as the Predictor it marks."""
    column_of = {fill.indicator: fill.column for fill in fills}
    return len({column_of.get(name, name) for name in _columns_read_by(names, sources)})


def _predictor_counts_of(fits: list[FittedModel], fills: Iterable[Fill],
                         setup: dict[str, object]) -> dict[str, int]:
    """How many Predictors each of `fits` reads, by its name: none for the baseline, whatever
    its list."""
    # A plain fit reads every accepted interaction or none, so each can stand for them all.
    accepted = list(chain.from_iterable(item["columns"]
                                        for item in setup.get("interactions", [])))
    sources = dict.fromkeys(setup.get("interaction_names", []), accepted)
    sources |= setup["search"].get("interaction_sources", {})
    return {fit.name: 0 if fit.row == BASELINE_ROW else
            _predictor_count_of(fit.predictors, sources, fills) for fit in fits}


def _with_sizes(board: ArtifactData, counts: dict[str, int], measure: str) -> ArtifactData:
    """A leaderboard with each model's count of Predictors (`counts`), its size group, and the
    best ranked model that reads fewer with its score, the leading `measure`."""
    data = board.data.copy()
    data["predictor_count"] = data["model"].map(counts).astype(int)
    data["size_group"] = [_size_group_of(count) for count in data["predictor_count"]]
    data["best_with_fewer"] = ""
    data["score_with_fewer"] = math.nan
    ranked = _ranked_with_predictors(data)
    # One row a compared model, of which a run has a few dozen.
    for place, count in ranked["predictor_count"].items():
        fewer = ranked[ranked["predictor_count"] < count]
        if len(fewer):
            best = fewer.iloc[0]
            data.loc[place, "best_with_fewer"] = best["model"]
            data.loc[place, "score_with_fewer"] = best[measure]
    return replace(board, data=data, caption=(
        f"{board.caption} predictor_count is how many Predictors the fit reads, an interaction "
        "counted by those it is made from and a missing indicator as the Predictor it marks; "
        "one the fit gave no weight still counts, and the baseline reads none. size_group is "
        f"the count's group: {SIZE_GROUPS_TEXT}. best_with_fewer is the best ranked model that "
        f"reads strictly fewer Predictors, and score_with_fewer its {measure}, both empty "
        "where none does; the baseline isn't one."))


def _ranked_with_predictors(board: pd.DataFrame) -> pd.DataFrame:
    """A leaderboard's ranked models that read a Predictor, best first: all but the baseline."""
    ranked = ranked_rows_of(board)
    return ranked[ranked["predictor_count"] > 0]


def _size_group_tables_of(rows: ModelRows, scores: ModelScores,
                          boards: list[ArtifactData]) -> list[ArtifactData]:
    """The best model of each size group on each of the leaderboards `boards`, with its loss
    less the best model's, paired on the Validation resamples (SIZE_GROUPS): none for a board
    that ranks only the baseline."""
    yes_no = rows.target_type not in NUMBER_TYPES
    labels = rows.classes if rows.target_type in CLASS_TYPES else [""]
    measure = _leading_measure_of(rows)
    # Each class of several is ranked against the rest, as a yes/no Target is.
    loss = _loss_name_of("boolean" if yes_no else rows.target_type)
    tables = []
    for label, board in zip(labels, boards, strict=True):
        ranked = _ranked_with_predictors(board.data)
        if ranked.empty:
            continue
        best = ranked.drop_duplicates("size_group")
        losses = -best[measure] if yes_no else best[measure]
        ends = _loss_less_best_intervals(rows, scores, label, best["model"].tolist())
        table = best[["size_group", "model", "predictor_count"]].reset_index(drop=True)
        table["loss_less_best"] = (losses - losses.iloc[0]).to_numpy()
        table[["loss_less_best_low", "loss_less_best_high"]] = ends
        table["within_best"] = table["loss_less_best_low"] <= 0
        tables.append(ArtifactData(
            id=artifact_id_of(SIZE_GROUPS, rows.target, label), kind="table",
            title=f"The best model of each size group for {_whose_of(rows.target, label)}",
            n=len(scores.positions), data=table, caption=(
                "Each row is the best ranked model of one size group, those that read "
                f"{SIZE_GROUPS_TEXT} Predictors, the best model overall first. The baseline, "
                "which reads none, and a group with no ranked model are left out. The loss "
                f"minus the best model's is the model's Validation loss (the {loss}) minus "
                f"the best model's, with its {intervals.level_text(rows.level)} interval, "
                "paired on the same resamples; above 0 is worse. Where the interval reaches 0 "
                "or below (within_best in the Data packet), these rows don't show the model "
                "to be worse than the best.")))
    return tables


def _loss_less_best_intervals(rows: ModelRows, scores: ModelScores, label: str,
                              models: list[str]) -> list[tuple[float, float]]:
    """The interval of each of `models`' leading loss less the first one's, both measured on
    the same Unit resamples of the Validation part: the class `label`'s AUC for a Target of
    several classes, whose saved ranking draws are of every class together. No interval where
    the part holds one Unit."""
    best, *others = models
    positions = scores.positions
    units = positions if rows.units is None else rows.units[positions]
    if len(np.unique(units)) < 2:
        return [(0.0, 0.0), *[(math.nan, math.nan)] * len(others)]
    if rows.target_type not in CLASS_TYPES:
        draws = {name: scores.ranking_draws[name][:, 0] for name in models}
        return [(0.0, 0.0), *(intervals.percentile_interval_of(draws[name] - draws[best],
                                                               rows.level) for name in others)]
    if not others:
        return [(0.0, 0.0)]
    code = rows.classes.index(label)
    is_class = (rows.values[positions] == code).astype(np.float64)
    weights = None if rows.weights is None else rows.weights[positions]
    aucs = {name: resampled_auc_of(is_class, scores.predictions[name][:, code], units, weights)
            for name in models}

    def losses(counts: np.ndarray) -> dict[str, np.ndarray]:
        best_auc = aucs[best](counts)
        return {name: best_auc - aucs[name](counts) for name in others}
    ends = intervals.unit_resampled_intervals_of(losses, units, SEED, rows.level)
    return [(0.0, 0.0), *(ends[name] for name in others)]


def _models_shown_of(inputs: StepInputs, leaderboards: list[ArtifactData]) -> set[str]:
    """The models in the slots the Report shows on any of a Target's `leaderboards`."""
    size = leaderboard_slots_of(inputs.run_file)
    shown = set()
    for board in leaderboards:
        ranked = ranked_rows_of(board.data)
        shown.update(ranked.loc[ranked["slot"] <= size, "model"].astype(str))
    return shown


def _with_family_lists(board: ArtifactData, family_lists: dict[str, dict[str, str]]
                       ) -> ArtifactData:
    """A leaderboard with its Families' `family_lists` (`_family_lists_of`) as columns, empty
    for a Family the search chose no list for."""
    data = board.data.copy()
    for name in ("family_list", "family_list_decided_by"):
        texts = {family: found[name] for family, found in family_lists.items()}
        data[name] = data["family"].map(texts).fillna("")
    return replace(board, data=data, caption=(
        f"{board.caption} family_list is the one Predictor list the search gave the models of "
        "the Family, which its candidates read unless the Run file pins them to another; a "
        "plain fit keeps its own. family_list_decided_by names the Family's best fits on the "
        "full list and on another, by Validation loss. The fit whose list was taken is named "
        "first."))


def _without_refusals(fits: ModelFits, refusals: dict[str, str]) -> ModelFits:
    """Keep only fits usable on Validation, also when later steps replay them."""
    if not refusals:
        return fits
    return replace(fits, fits=[fit for fit in fits.fits if fit.name not in refusals])


def _drop_refused_candidates(searched: dict[str, object], refusals: dict[str, str]
                             ) -> list[str]:
    """Drop from `searched`, a Target's saved search, each candidate in `refusals`, and return
    a sentence for each saying why: one can score on a sample yet fail when refitted on every
    Training row."""
    kept = []
    skipped = []
    for candidate in searched["candidates"]:
        name = candidate["name"]
        if name not in refusals:
            kept.append(candidate)
            continue
        del searched["choices"][name]
        skipped.append(f"{name} was skipped. {refusals[name]}")
    searched["candidates"] = kept
    return skipped


def _fitted_with_of(profile: dict[str, object], setup: dict[str, object], decided: StepResult,
                    calibrated: ArtifactData) -> dict[str, FittedWith]:
    """What each fit was fitted with, by its name, for its Model card: the Target's design,
    the fit's search choices and how its Predictor list was chosen, the decision rule from the
    stated costs where `decided` chose it, and its calibrated intervals or sets from the table
    `calibrated`."""
    design = design_record_of(profile, setup, setup["weights"])
    decision_id = artifact_id_of(COST_DECISION, str(setup["target"]))
    decision = artifact_of(decided, decision_id, missing_ok=True)
    decisions = {} if decision is None else decisions_of(decision.data)
    conformal = conformal_of(calibrated.data)
    list_choices = setup["search"].get("list_choices", {})
    return {name: FittedWith(dataset=str(profile["dataset"]), design=design, choices=choices,
                             decision=decisions.get(name), conformal=conformal.get(name),
                             list_choice=list_choices.get(name, ""))
            for name, choices in setup["search"]["choices"].items()}


# --- A time-to-event Target's models ----------------------------------------------------------

HORIZON_CALIBRATION = "table:horizon-calibration"


def _time_to_event_models_of(inputs: StepInputs, profile: dict[str, object],
                             sets: dict[str, list[str]], entries: list[LineageEntry],
                             chosen: list[str] | None) -> StepResult:
    """A time-to-event Target's models on each list of Predictors `sets`: Kaplan-Meier over
    every Training Unit, the baseline, and cox, unless the Run file's `suite.only` (`chosen`)
    leaves it out, fitted on the Training Units and scored on the Validation Units by
    Harrell's C and by their calibration at each horizon, with the leaderboard reading C.
    Each cox fit is saved with its Model card (`_cox_cards_of`) and the levels it pooled.
    One row per Unit is followed, its first, where the profile names a Unit key, and only
    the Units with every number Predictor present, so every model reads the same Units."""
    target = str(profile["target"])
    level = intervals.confidence_of(inputs.run_file)
    unit = profile["unit_key"]
    names = list(dict.fromkeys([*profile["time_to_event"].values(), *sets["full"]]))
    folder = inputs.study_folder / profile["dataset"]
    part = open_clean_dataset(folder, [PART_COLUMN])
    labels = np.asarray(part[PART_COLUMN].astype(str))
    positions = np.flatnonzero(np.isin(labels, [TRAINING, VALIDATION]))
    columns = _opened_columns(inputs.study_folder, profile, names, positions)
    if unit is not None:
        columns[unit] = unit_key_text_ranks_of(folder, unit, positions)
    durations = survival.durations_of(pd.DataFrame(columns), profile["time_to_event"],
                                      unit=unit)
    durations = durations.at(complete_follow_up_of(durations, columns, sets["full"],
                                                   profile["types"]))
    training = labels[positions][durations.rows] == TRAINING
    fits, warned = time_to_event_fits_of(durations, columns, sets, profile["types"], training,
                                         level=level, cox=chosen is None or "cox" in chosen)
    units = np.asarray(columns[unit]) if unit is not None else np.arange(len(positions))
    scores = time_to_event_scores_of(fits, durations.at(~training), units, level=level,
                                     seed=SEED)
    result = StepResult(lineage_entries=entries, sizes={
        "baseline_fits": len(sets), "cox_fits": sum(fit.row == "cox" for fit in fits)})
    result.artifacts.extend(_time_to_event_artifacts_of(
        target, scores, sets, level, int(training.sum()), int((~training).sum())))
    if warned:
        result.artifacts.append(_table_artifact(
            artifact_id_of("table:model-warnings", target),
            f"Warnings from fitting {target}'s models", pd.DataFrame({"warning": warned}),
            "Each fit refused or warned about, with what to do instead."))
    saved = [fit.saved for fit in fits if fit.saved is not None]
    _add_cox_pooling_evidence(result, target, saved)
    result.artifacts.extend(_cox_cards_of(inputs, profile, saved, level, chosen,
                                          result.lineage_entries))
    result.study_items.extend(ModelToWrite(target=target, fit=fit) for fit in saved)
    return result


def _add_cox_pooling_evidence(result: StepResult, target: str,
                              saved: list[FittedModel]) -> None:
    """Record the levels the cox fits `saved` pooled, the same on every list since each
    category's levels are kept on the same Training Units, and where that change came
    from, as the other models' are (`_add_pooling_evidence`)."""
    categories = {}
    for fit in saved:
        categories |= fit.estimator.terms.categories
    pooled = cox_pooled_levels_of(categories)
    if pooled.empty:
        return
    pooled_id = _pooled_levels_id(target, "cox")
    result.artifacts.append(_table_artifact(
        pooled_id, f"Levels pooled for {target}'s cox models", pooled,
        "The cox models read rare levels as one. The Clean dataset keeps every level."))
    result.lineage_entries.extend(pooled_levels_lineage_of(
        pooled, {name: category.other for name, category in categories.items()}, pooled_id,
        model_scope="the cox models", counted="Units"))


def _cox_cards_of(inputs: StepInputs, profile: dict[str, object], saved: list[FittedModel],
                  level: float, chosen: list[str] | None,
                  entries: list[LineageEntry]) -> list[ArtifactData]:
    """The Model card of each cox fit `saved` (`model_cards.cox_card_of`), each Predictor
    with its Lineage and transform."""
    lineage = [*read_lineage(inputs.study_folder / str(profile["dataset"]))[0], *entries]
    cards = []
    for fit in saved:
        steps = {}
        for name in fit.predictors:
            steps[name] = [entry.reason for entry in lineage_of(lineage, name)]
        cards.append(cox_card_of(
            fit, target=str(profile["target"]), dataset=str(profile["dataset"]), seed=SEED,
            level=level, chosen_by_only=chosen is not None and fit.row in chosen,
            lineage=steps, transforms=profile["transform_changes"]))
    return cards


def _time_to_event_artifacts_of(target: str, scores: TimeToEventScores,
                                sets: dict[str, list[str]], level: float, trained: int,
                                validation: int) -> list[ArtifactData]:
    """A time-to-event Target's scores, leaderboard and horizon calibration tables, from its
    models' `scores` on the `validation` Units after fitting on the `trained` Units."""
    fitting = (f"Each model fitted on the {number_text(trained)} Training Units and "
               f"scored on the {number_text(validation)} Validation Units with every number "
               f"Predictor present, with {intervals.level_text(level)} intervals resampling "
               f"whole Units ({number_text(intervals.resamples_of(level))} resamples, seed "
               f"{SEED}).")
    return [
        ArtifactData(
            id=artifact_id_of("table:model-scores", target), kind="table",
            title=f"Each model of {target}, scored on the Validation part by Harrell's C",
            caption=(f"{fitting} Harrell's C is the share of pairs of Units whose order of "
                     "events the model's risk gets right: 0.5 is a coin's toss, which the "
                     f"baseline scores by design. {_pruned_sentence_of(sets)}"),
            n=validation, data=scores.table),
        ArtifactData(
            id=artifact_id_of("table:leaderboard", target), kind="table",
            title=f"The leaderboard of {target}: every model, best first",
            caption=("Every model compared on the Validation part, best first by the "
                     "largest Harrell's C, each with its interval and its family. "
                     "tied_with_winner marks a model whose interval overlaps the winner's; "
                     "family_best, the best of each family."),
            n=validation, data=_time_to_event_leaderboard_of(scores.table)),
        ArtifactData(
            id=artifact_id_of(HORIZON_CALIBRATION, target), kind="table",
            title=f"Each model of {target}: its predicted share without the event at each "
                  "horizon, against the Validation Units'",
            caption=(f"At each horizon, in days, each model's mean predicted share of the "
                     "Validation Units without the event by then, against the share the "
                     "Kaplan-Meier curve of those Units observed, with its "
                     f"{intervals.level_text(level)} band. {fitting}"),
            n=validation, data=scores.calibration)]


def _time_to_event_leaderboard_of(table: pd.DataFrame) -> pd.DataFrame:
    """Every model of a time-to-event Target's scores `table`, best first by the largest
    Harrell's C (a tie goes to the model first in `table`, an undefined C last), each at its
    `slot` from 1, with its family, `tied_with_winner` where its interval overlaps the
    winner's (never the winner's own row) and `family_best`, the best of each family."""
    order = np.argsort(-table["harrell_c"].fillna(-np.inf).to_numpy(), kind="stable")
    board = table.iloc[order].reset_index(drop=True)
    board = pd.DataFrame({
        "slot": np.arange(1, len(board) + 1), "model": board["model"],
        "family": [model_row(row).family for row in board["row"]],
        "harrell_c": board["harrell_c"], "harrell_c_low": board["harrell_c_low"],
        "harrell_c_high": board["harrell_c_high"]})
    low, high = board["harrell_c_low"], board["harrell_c_high"]
    board["tied_with_winner"] = ((low <= high.iloc[0]) & (high >= low.iloc[0])
                                 & (board["slot"] > 1))
    board["family_best"] = ~board["family"].duplicated()
    return board


def _model_setup_artifact(rows: ModelRows, setup: dict[str, object]) -> ArtifactData:
    """The model and feature settings the later steps need to reproduce the fits, its n the
    real Training rows they were fitted on."""
    target = rows.target
    return ArtifactData(
        id=artifact_id_of(MODELS_PROFILE, target), kind="test result",
        title=f"The models of {target}: their Predictors and the models added",
        caption=("The Predictor lists, the settings for their features and missing value "
                 "fills, the model choices and settings, and the weight column when used. "
                 "Later steps use these to reproduce the fits and check the ranking using "
                 "the saved scores from Validation resamples."),
        n=int((rows.part == PARTS.index(TRAINING)).sum()), data=setup)


def _model_score_table_of(target: str, rows: ModelRows, scores: ModelScores,
                          sets: dict[str, list[str]]) -> ArtifactData:
    """The Validation scores and the row, weighting and Predictor choices behind them."""
    return ArtifactData(
        id=artifact_id_of("table:model-scores", target), kind="table",
        title=f"Each model of {target}, scored on the Validation part",
        caption=" ".join(sentence for sentence in [
            f"Each model scored on the Validation part's complete rows, with "
            f"{intervals.level_text(rows.level)} intervals resampling whole Units "
            f"({number_text(intervals.resamples_of(rows.level))} resamples, seed {SEED}).",
            complete_rows_sentence(rows), _filled_n_sentence_of(rows, scores),
            "Rows the Split left out are left out.",
            _weights_sentence_of(rows), _pruned_sentence_of(sets)] if sentence),
        n=len(scores.positions), data=scores.table)


def _measure_model_evidence(
        inputs: StepInputs, profile: dict[str, object], rows: ModelRows, fits: ModelFits, *,
        refusals: dict[str, str], chosen: list[str] | None, entries: list[LineageEntry],
        leaderboard: ArtifactData, shown: set[str], clusters: list[list[str]],
        fitted_with: dict[str, FittedWith], searched: dict[str, dict[str, object]],
        network: _ExploreNetwork, importances: dict[str, understanding.Importances]
        ) -> list[ArtifactData]:
    """Build the cards and best model's curves. The importance of each of the `shown` models is
    put in `importances`, by the fit's name, where the search's rounds didn't measure it;
    every other card says why it has none.
    Each card records what `fitted_with` holds for its fit, and a searched candidate's card
    its own settings, `searched` by its name."""
    lineage = [*read_lineage(inputs.study_folder / str(profile["dataset"]))[0], *entries]
    graph_pool = _pooled_levels_id(rows.target, bayesian_network.MODEL)
    suite_pool = _pooled_levels_id(rows.target)
    artifacts = []
    board = leaderboard.data
    best = "" if board.empty else str(board.iloc[0]["model"])
    for fit in fits.fits:
        if fit.name in refusals and fit.name not in fitted_with:
            continue
        fitted_rows, excluded, nodes = rows, graph_pool, None
        if fit.row == bayesian_network.MODEL:
            fitted_rows, excluded, nodes = rows.graph_rows, suite_pool, network.network
        steps = {}
        for name in fit.predictors:
            steps[name] = [entry.reason for entry in lineage_of(lineage, name)
                           if entry.artifact_id != excluded]
        refusal = refusals.get(fit.name)
        if refusal is None and fit.name in shown:
            _measure_importance(fit, rows, clusters, importances)
        importance = importances.get(fit.name)
        not_measured = None
        if refusal is None and importance is None:
            not_measured = (
                f"This fit ranks below the top {leaderboard_slots_of(inputs.run_file)} slots "
                f"on every leaderboard of {rows.target}, and the search didn't need its "
                "importance. To measure it, raise suite.leaderboard and run explore again.")
        card_rows = fitted_rows
        if fit.name in searched:
            card_rows = replace(fitted_rows, settings={**fitted_rows.settings,
                                                       fit.row: searched[fit.name]})
        artifacts.append(model_card_of(
            fit, card_rows, chosen_by_only=chosen is not None and fit.row in chosen,
            lineage=steps, transforms=profile["transform_changes"], importances=importance,
            fitted_with=fitted_with[fit.name], network=nodes, refusal=refusal,
            not_measured=not_measured))
        if fit.name == best and importance is not None:
            artifacts.extend(_model_curves_of(fit, fitted_rows, importance))
    return artifacts


def _model_curves_of(fit: FittedModel, rows: ModelRows,
                    importance: understanding.Importances) -> list[ArtifactData]:
    """Rank supported single Predictors by score drop, keeping their order on a tie."""
    if rows.target_type not in NUMBER_TYPES and rows.target_type != "boolean":
        return []
    ranked = importance.table.sort_values("importance", ascending=False, kind="stable")
    singles = ranked.loc[ranked["predictors"].str.len() == 1]
    eligible = [names[0] for names in singles["predictors"]]
    names = [name for name in eligible if name not in rows.levels]
    n = min(importance.sample.population, understanding.MODEL_CURVE_ROWS)
    curves = []
    for name in names[:understanding.MODEL_CURVE_PREDICTORS]:
        curve = understanding.model_curve_of(fit, rows, name)
        curves.append(ArtifactData(
            id=artifact_id_of(MODEL_CURVE_DATA, rows.target, fit.name, name),
            kind="test result",
            title=f"{fit.name}'s predictions by {name}",
            caption="Predictions on the same Validation sample at each Predictor value.",
            n=n, data={"target": rows.target, "curve": asdict(curve),
                       "population": importance.sample.population, "seed": rows.seed}))
    return curves


def _learning_evidence_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                          fits: ModelFits, network: _ExploreNetwork) -> list[ArtifactData]:
    """Use one existing fit per default or requested model, or fit just the named curve."""
    added = inputs.run_file["suite"]["add"]
    requested = [name.removeprefix("learning_curve:") for name in added
                 if name.startswith("learning_curve:")]
    defaults = [EXPLANATORY_ROWS[rows.target_type], "gradient_boosting"]
    wanted = dict.fromkeys([*defaults, *requested])
    selected = {}
    for fit in fits.fits:
        if fit.row in wanted and (fit.row not in selected or fit.predictor_set == "full"):
            selected[fit.row] = fit
    artifacts = []
    for name in wanted:
        fit = selected.get(name)
        if fit is not None and name != bayesian_network.MODEL:
            artifacts.append(_learning_curve_artifact(fit, rows, profile["units"]))
        elif name in requested:
            artifacts.append(_named_learning_curve(inputs, profile, rows, network, name))
    return artifacts


def _named_learning_curve(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                          network: _ExploreNetwork, name: str) -> ArtifactData:
    """Fit an extra curve on Training while leaving the compared models as chosen."""
    model = model_row(name)
    if model.out_reason is not None:
        return _unavailable_learning_curve(rows.target, name, model.out_reason)
    if rows.target_type not in model.target_types:
        reason = f"{model.title} does not fit Targets of type {rows.target_type}."
        return _unavailable_learning_curve(rows.target, name, reason)
    if name != bayesian_network.MODEL:
        return _learning_curve_artifact(name, rows, profile["units"])
    if network.fit is None and not network.warnings:
        network = _named_network_of(inputs.study_folder, profile, [name], None,
                                    rows.level, inputs.run_file["suite"]["settings"])
    if network.fit is None or network.rows is None:
        reason = " ".join(network.warnings) or "The graph's Target regression was unavailable."
        return _unavailable_learning_curve(rows.target, name, reason)
    fit = replace(network.fit, name=model_name_of(name, "full"))
    return _learning_curve_artifact(fit, network.rows, profile["units"])


def _unavailable_learning_curve(target: str, model: str, reason: str) -> ArtifactData:
    """Keep the reason a named curve could not be drawn with the requested Target."""
    title = f"Learning curve for {model}"
    return ArtifactData(id=artifact_id_of(LEARNING_CURVE_DATA, target, model),
                        kind="test result", title=title, caption=reason, n=0,
                        data={"target": target, "unavailable_reason": f"{title}. {reason}"})


def _learning_curve_artifact(fit: FittedModel | str, rows: ModelRows,
                             units: str) -> ArtifactData:
    """Save the scores and paired reading from refits, including unavailable intervals."""
    read = understanding.learning_curve_of(fit, rows, unit=units)
    curve = asdict(read.curve)
    curve["validation_intervals"] = [[json_number_of(low), json_number_of(high)]
                                     for low, high in read.curve.validation_intervals]
    curve["validation_scores"] = [
        json_number_of(score) for score in read.curve.validation_scores]
    interval = None
    if read.last_step_interval is not None:
        interval = [json_number_of(bound) for bound in read.last_step_interval]
    return ArtifactData(
        id=artifact_id_of(LEARNING_CURVE_DATA, rows.target, read.curve.model),
        kind="test result",
        title=f"{read.curve.model}'s Validation scores by Training size",
        caption="Validation scores and intervals from the Training sizes fitted.",
        n=read.validation_rows,
        data={"target": rows.target, "curve": curve, "measure": read.measure,
              "validation_rows": read.validation_rows,
              "training_population": read.training_population,
              "planned_training_rows": read.planned_training_rows, "training_seed": read.seed,
              "last_step_gain": json_number_of(read.last_step_gain),
              "last_step_interval": interval, "sentence": read.sentence,
              "warnings": read.warnings})


def _filled_n_sentence_of(rows: ModelRows, scores: ModelScores) -> str:
    """The scores' captions' sentence on their n, where any row they read holds a filled
    value: "The scores read n = 1,200 rows (80 with a filled value)."; empty where none
    does."""
    filled = int(rows.filled[scores.positions].sum())
    if filled == 0:
        return ""
    return f"The scores read {filled_n_text(len(scores.positions), filled)}."


def _replay_model_columns(study_folder: Path, profile: dict[str, object],
                          setup: dict[str, object], *, level: float
                          ) -> dict[str, pd.Series]:
    """Read the original columns and replay the feature settings saved by the models step."""
    columns = _model_columns_of(study_folder, profile, setup["predictor_sets"])
    made = feature_recipes_of(setup)
    if made:
        sources = []
        for feature in made:
            sources.extend(feature.sources)
        context = _rote_inputs(study_folder, profile, columns, sources)
        for feature in made:
            columns.update(replay_rote_feature(context, feature))
    named = setup.get("interactions", [])
    if named:
        _read_interaction_sources(study_folder, profile, columns, named)
        sets = {name: listed for name, listed in setup["predictor_sets"].items()
                if name != WITH_INTERACTIONS}
        saved = setup.get("features", [])
        unpooled = _saved_feature_names(saved, "quantile bins")
        plain = _model_rows_from(
            columns, profile, sets, level, setup["settings"], setup["fills"], seed=SEED,
            generated=_saved_feature_names(saved), unpooled=unpooled)
        replay = _replayed_interactions(columns, plain, named)
        missing = set(setup["interaction_names"]).difference(replay.columns)
        if missing:
            refuse(" ".join(["The fitted interactions could not be rebuilt.",
                             *replay.warnings]))
        columns.update(replay.columns)
    return columns


@dataclass(frozen=True, kw_only=True)
class _FillProposal:
    """A Target's fill Proposal and the table it cites, of the Training rows each
    Predictor costs its models (`missing_data.fill_costs_of`)."""

    proposal: Proposal
    costs: ArtifactData


def _fill_proposal_of(run_file: dict[str, object], profile: dict[str, object],
                      sets: dict[str, list[str]],
                      columns: dict[str, pd.Series]) -> _FillProposal | None:
    """The Target's fill Proposal (`missing_data.fill_proposal_of`), over the Predictors the
    Run file's `columns.fills` doesn't fill already, on the Training rows the models would
    read but for a missing Predictor (`suite_models.fill_training_rows_of`); with the table
    it cites. None where the complete rows keep enough."""
    target = profile["target"]
    named = run_file["columns"]["fills"]
    training = fill_training_rows_of(columns, target, unit_key=profile["unit_key"],
                                     left_out=_left_out_column_of(columns))
    unfilled = [name for name in _every_predictor_in(sets) if name not in named]
    costs_id = artifact_id_of(FILL_COSTS, target)
    proposal = fill_proposal_of(columns, target, unfilled, training, costs_id)
    if proposal is None:
        return None
    return _FillProposal(proposal=proposal, costs=_table_artifact(
        costs_id, f"The Training rows each Predictor costs {target}'s models",
        fill_costs_of(columns, unfilled, training),
        "Each number Predictor's count of the Training rows missing it, which a model would "
        "otherwise read, most first; a category costs none, as its missing values are read as "
        "their own level."))


def _fills_of(run_file: dict[str, object],
              proposal: Proposal | None) -> tuple[dict[str, str], dict[str, object] | None]:
    """The fills the models read: the Run file's `columns.fills`, and those of the fill
    Proposal its Decision accepted (its change) or changed (its new value, an object of
    columns each with its fill); with the Decision that added any, or None."""
    fills = dict(run_file["columns"]["fills"])
    if proposal is None:
        return fills, None
    if not stands(decision_in(run_file["decisions"], proposal.id)):
        return fills, None
    decision = run_file["decisions"][proposal.id]
    added = proposal.change["fills"]
    if decision["answer"] == "change":
        added = decision["new_value"]
        if isinstance(added, dict) and isinstance(added.get("fills"), dict):
            added = added["fills"]
        if not isinstance(added, dict) or not set(added.values()) <= set(FILLS):
            refuse(f"The Decision on {proposal.id} fills {added!r}, and a fill Decision names "
                   f"columns each with one of the fills: {', '.join(FILLS)}. Decide again "
                   f'with run.decide("{proposal.id}", {{...}}), such as '
                   f'{{"{proposal.columns[0]}": "median"}}.')
    return fills | added, {"id": proposal.id, "fills": added, **decision}


def _fills_result(rows: ModelRows, proposal: _FillProposal | None,
                  filled_by: dict[str, object] | None) -> StepResult:
    """The fills the models read, as a table and a Lineage entry for each filled
    Predictor, the Decision that added it named, and a warning naming each indicator left
    out since it never varies on Training; and the fill Proposal, citing the rows each
    Predictor costs, where one is made."""
    target = rows.target
    result = StepResult()
    if rows.fills:
        fills_id = artifact_id_of("table:model-fills", target)
        result.artifacts.append(_table_artifact(
                fills_id, f"The fills {target}'s models read", fills_table_of(rows),
                "Each Predictor's missing values filled for the models alone, worked out on "
                "the Training part only: its fill, the value it gives, the column marking the "
                "filled rows, and the rows it filled among those the models read in all three "
                "parts, Training, Validation and Confirmation. The Clean dataset keeps its "
                "missing values."))
        for entry in fill_lineage_of(rows, fills_id):
            if filled_by is not None and entry.column in filled_by["fills"]:
                entry = replace(entry, decision_id=str(filled_by["id"]),
                                accepted_in_bulk=bool(filled_by["made_in_bulk"]))
            result.lineage_entries.append(entry)
    if rows.unvarying_indicators:
        sentence = _unvarying_sentence(rows.unvarying_indicators)
        result.artifacts.append(ArtifactData(
            id=artifact_id_of(FILL_WARNING, target), kind="test result",
            title="A fill's indicator was left out", caption=sentence,
            n=int((rows.part == PARTS.index(TRAINING)).sum()), data={"warning": sentence}))
    if proposal is not None:
        result.artifacts.append(proposal.costs)
        result.proposals.append(proposal.proposal)
    return result


def _leaderboard_candidates_of(rows: ModelRows, scores: ModelScores,
                               choices: dict[str, dict[str, object]]
                               ) -> dict[str, pd.DataFrame]:
    """The models the Validation `scores` compare in each view, by the view's label: each with
    its family, its measures and their intervals, and its `plain_fit` mark and choice at each
    stage of the search, by its name in `choices`."""
    yes_no = rows.target_type not in NUMBER_TYPES
    measures = []
    for name in ranking_measures_of(yes_no):
        measures += [name, f"{name}_low", f"{name}_high"]
    table = scores.table
    classes = table["class"].fillna("").astype(str)
    compared = table[~table["row"].isin(NOT_COMPARED_ROWS)]
    labels = [label for label in dict.fromkeys(classes) if label]
    if not labels:
        labels = [""]
    views = {}
    for label in labels:
        view = compared[classes[compared.index] == label]
        candidates = pd.DataFrame({"model": view["model"].to_numpy(),
                                   "family": [model_row(row).family for row in view["row"]]})
        candidates[measures] = view[measures].to_numpy()
        chosen = pd.DataFrame([choices[name] for name in candidates["model"]])
        candidates[chosen.columns] = chosen.to_numpy()
        candidates["plain_fit"] = candidates["plain_fit"].astype(bool)
        views[label] = candidates
    return views


def _leaderboard_artifacts(size: int, rows: ModelRows, scores: ModelScores,
                           candidates: dict[str, pd.DataFrame],
                           ruled_out: dict[str, str]) -> list[ArtifactData]:
    """Each view's leaderboard (`segments.leaderboard_of`): its `candidates`
    (`_leaderboard_candidates_of`) but those `ruled_out`, best first, over the rows the
    `scores` read, and which of them the Confirmation part checks, the top `size` slots
    deciding how far down a family's best is checked. Its caption says how many of those rows
    hold a filled value, where any does."""
    yes_no = rows.target_type not in NUMBER_TYPES
    filled_sentence = _filled_n_sentence_of(rows, scores)
    artifacts = []
    for label, view in candidates.items():
        board = leaderboard_of(view[~view["model"].isin(ruled_out)], size=size, yes_no=yes_no)
        caption = (f"Every model compared on the Validation part, best first by "
                   f"{ranking_rule_of(yes_no)}, each with its "
                   f"{intervals.level_text(rows.level)} interval and its family. "
                   "tied_with_winner marks a model whose interval overlaps the winner's; "
                   "family_best, the best of each family; and "
                   "checked_on_confirmation, the winner and the best of each other family in "
                   f"the top {number_text(min(size, len(board)))}, with the best plain fit "
                   "wherever it ranks, which the Confirmation part scores. plain_fit marks "
                   "the models fitted on the Run file's choices and accepted Proposals; the "
                   "search's candidates beside them each give their choice at each stage of "
                   "the search.")
        if filled_sentence:
            caption = f"{caption} {filled_sentence}"
        artifacts.append(ArtifactData(
                id=artifact_id_of("table:leaderboard", rows.target, label), kind="table",
                title=f"The leaderboard of {_whose_of(rows.target, label)}: every compared "
                "model, best first", n=len(scores.positions), data=board, caption=caption))
    return artifacts


def _refused_rows_of(plain: ModelFits, refusals: dict[str, str],
                     choices: dict[str, dict[str, object]]) -> pd.DataFrame:
    """The leaderboard's rows of the plain fits in `refusals`, which have no score."""
    return pd.DataFrame([
        {"model": fit.name, "family": model_row(fit.row).family, **choices[fit.name],
         "refusal": refusals[fit.name]}
        for fit in plain.fits if fit.name in refusals and fit.row not in NOT_COMPARED_ROWS])


def _add_unranked_rows(boards: list[ArtifactData], candidates: list[pd.DataFrame],
                       ruled_out: dict[str, str], refused: pd.DataFrame) -> None:
    """Show below each board's ranked models, without a slot or a pick, those of its view's
    `candidates` that are `ruled_out`, with their scores, then the `refused` fits; `refusal`
    says why."""
    for index, (board, view) in enumerate(zip(boards, candidates, strict=True)):
        scored = view[view["model"].isin(ruled_out)]
        scored = scored.assign(refusal=scored["model"].map(ruled_out))
        unranked = [rows.assign(tied_with_winner=False, family_best=False,
                                checked_on_confirmation=False)
                    for rows in (scored, refused) if len(rows)]
        if not unranked:
            continue
        ranked = board.data.astype({"slot": "Int64"}).assign(refusal="")
        boards[index] = replace(board, data=pd.concat([ranked, *unranked], ignore_index=True))


def _score_details_of(rows: ModelRows, scores: ModelScores) -> list[ArtifactData]:
    """What the scores' table can't show in one number, on the part `scores` were scored on:
    each model's confusion matrix for a Target of classes, and for a number Target each
    model's error distribution, its percentiles and its histogram's bins, each named as
    `SCORE_DETAIL_IDS` names that part's."""
    target = rows.target
    part = scores.part.capitalize()
    ids = SCORE_DETAIL_IDS[scores.part]
    artifacts = []
    for model, matrix in scores.confusion.items():
        artifacts.append(ArtifactData(
            id=artifact_id_of(ids.confusion, target, model), kind="table",
            title=f"{model}'s confusion matrix for {target}, on the {part} part",
            caption=_confusion_caption_of(rows, model, part), n=int(matrix["rows"].sum()),
            data=matrix))
    if scores.error_percentiles.empty:
        return artifacts
    weighted = ""
    if rows.weights is not None:
        weighted = " Weighted by the Split's stratum weights, as the scores are."
    errors = (f"each error {target}'s actual value less its predicted value, above 0 where the "
              f"model predicts too low")
    artifacts.append(ArtifactData(
        id=artifact_id_of(ids.error_percentiles, target), kind="table",
        title=f"The distribution of each model's errors for {target}, on the {part} part",
        caption=(f"Each model's errors on the {part} part's complete rows, {errors}: their "
                 "5th, 25th, 50th, 75th and 95th percentiles, which show the spread and skew "
                 f"a single number hides.{weighted}"),
        n=len(scores.positions), data=scores.error_percentiles))
    artifacts.append(ArtifactData(
        id=artifact_id_of(ids.error_bins, target), kind="table",
        title=f"The bins of each model's histogram of errors for {target}, on the {part} part",
        caption=(f"Each model's errors on the {part} part's complete rows, {errors}, in the "
                 "bins of its histogram, as wide as the Freedman–Diaconis rule says (at most "
                 "100 of them); each bin counts rows as they are, unweighted."),
        n=len(scores.positions), data=scores.error_bins))
    return artifacts


def _confusion_caption_of(rows: ModelRows, model: str, part: str) -> str:
    """A confusion matrix's caption: what its rows and columns count, how a row's class is
    predicted, and that its counts are unweighted where the scores are weighted."""
    predicted = "the most likely class"
    if rows.target_type == "boolean":
        predicted = "the most likely class: yes where the chance of a yes is 0.5 or more"
    caption = (f"{model}'s predictions of {rows.target} on the {part} part's complete rows: "
               "each line of the table is one actual class: how many of the part's rows are "
               "of it, how many of those were predicted as each class, and each as a share of "
               "them, so the share predicted as itself is that class's recall. A row's "
               f"predicted class is {predicted}. Where the Objective states what each kind of "
               "miss costs, the decision chosen from those costs is shown in its own table.")
    if rows.weights is not None:
        caption += (" The counts are rows as they are, not weighted by the Split's stratum "
                    "weights as the scores are, so a recall here may differ a little from "
                    "the scores'.")
    return caption


# --- Decisions from the stated costs ----------------------------------------------------------


def _cost_matrix_of(run_file: dict[str, object],
                    rows: ModelRows) -> dict[str, dict[str, float | str]] | None:
    """The Target's stated costs of a decision (`objective.costs`), by actual class and then
    decided class, where the Objective states them for a yes/no or class Target; else None."""
    matrix = run_file["objective"]["costs"].get(rows.target)
    if matrix is None or rows.target_type not in CHANCE_TYPES:
        return None
    return matrix


def _cost_units_of(run_file: dict[str, object]) -> str:
    """The units the Objective states its costs in (`objective.costs.units`); "" where it
    states none."""
    return str(run_file["objective"]["costs"].get("units", ""))


def _cost_units_text(units: str) -> str:
    """The stated costs' units as a caption names them."""
    return units or "the units of your costs"


def _cost_classes_of(rows: ModelRows) -> list[str]:
    """The Target's classes as its stated costs name them: "no" and "yes" for a yes/no
    Target."""
    if rows.target_type == "boolean":
        return ["no", "yes"]
    return list(rows.classes)


def _cost_candidates_of(rows: ModelRows, scores: ModelScores,
                        leaderboards: list[ArtifactData]) -> list[str]:
    """The models a decision from the stated costs may read, best first, each one the
    Confirmation part checks: a yes/no Target's in its leaderboard's order; a Target of
    classes', whose leaderboards are by class, in order of whole-Target log loss."""
    if rows.target_type == "boolean":
        board = leaderboards[0].data
        return [str(model) for model in board.loc[board["checked_on_confirmation"], "model"]]
    checked = set()
    for board in leaderboards:
        checked.update(board.data.loc[board.data["checked_on_confirmation"], "model"])
    table = scores.table[scores.table["model"].isin(checked)].drop_duplicates("model")
    return [str(model) for model in table.sort_values("log_loss", kind="stable")["model"]]


def _decision_rows_of(study_folder: Path, profile: dict[str, object], rows: ModelRows,
                      matrix: dict[str, dict[str, float | str]], positions: np.ndarray,
                      predicted: np.ndarray) -> DecisionRows:
    """One part's rows at `positions` as a decision from the stated costs reads them: each
    row's actual class, the model's chances of each class (`predicted`), its Unit, and the
    columns the costs name for a cost row by row."""
    classes = np.asarray(_cost_classes_of(rows), dtype=object)
    chances = np.asarray(predicted, dtype=float)
    if rows.target_type == "boolean":
        chances = np.column_stack([1 - chances, chances])
    named = []
    for row in matrix.values():
        named += [value for value in row.values() if isinstance(value, str)]
    named = list(dict.fromkeys(named))
    columns = None
    if named:
        columns = {name: series.to_numpy(dtype=float) for name, series in
                   _opened_columns(study_folder, profile, named, positions).items()}
    return DecisionRows(actual=classes[rows.values[positions].astype(np.int64)],
                        chances=chances, units=_units_at(rows, positions), columns=columns)


def _units_at(rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """Each row's Unit at `positions`, each row its own where there is no Unit key."""
    return positions if rows.units is None else rows.units[positions]


def _cost_decision_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                      matrix: dict[str, dict[str, float | str]], positions: np.ndarray,
                      predicted: np.ndarray) -> CostDecision:
    """The decision from the stated costs, chosen on the Validation rows at `positions` from
    one model's chances (`predicted`): a yes/no Target's threshold, only where its chances
    pass the Validation calibration check, or a Target of classes' cost-weighted rule."""
    yes_no = rows.target_type == "boolean"
    validation = _decision_rows_of(inputs.study_folder, profile, rows, matrix, positions,
                                   predicted)
    calibration = None
    if yes_no:
        chances = validation.chances[:, 1]
        weights = None if rows.weights is None else rows.weights[positions]
        calibration = validation_calibration_of(
            rows.values[positions].astype(np.int64), chances, chances, validation.units,
            seed=SEED, level=rows.level, weights=weights)
    return decisions_from_costs(validation, matrix, classes=_cost_classes_of(rows),
                                units=_cost_units_of(inputs.run_file),
                                yes_no=yes_no, calibration=calibration, level=rows.level,
                                seed=SEED)


def _cost_decision_table_of(model: str, rule: str, decision: CostDecision,
                            assessed: CostAssessment | None) -> pd.DataFrame:
    """One row: the decision `rule` from the stated costs for `model`, its threshold where it
    has one, the expected cost per row of deciding by it and by the most likely class, each
    with its interval, as `assessed` on one part, and any warning."""
    missing = (float("nan"), float("nan"))
    threshold = float("nan") if decision.threshold is None else decision.threshold
    threshold_low, threshold_high = decision.threshold_interval or missing
    cost, (cost_low, cost_high) = float("nan"), missing
    most_likely, (most_likely_low, most_likely_high) = float("nan"), missing
    if assessed is not None:
        cost, (cost_low, cost_high) = assessed.cost, assessed.cost_interval
        most_likely = assessed.most_likely_cost
        most_likely_low, most_likely_high = assessed.most_likely_interval
    warning = " ".join(text for text in (decision.warning, *decision.warnings) if text)
    return pd.DataFrame([{
        "model": model, "rule": rule, "threshold": threshold, "threshold_low": threshold_low,
        "threshold_high": threshold_high, "cost": cost, "cost_low": cost_low,
        "cost_high": cost_high, "most_likely_cost": most_likely,
        "most_likely_low": most_likely_low, "most_likely_high": most_likely_high,
        "warning": warning}])


def _cost_rule_of(rows: ModelRows) -> str:
    """How a decision from the stated costs decides a row: by a threshold on the chance of a
    yes, or as the class of least expected cost."""
    return "threshold" if rows.target_type == "boolean" else "cost-weighted"


def _cost_caption_of(rows: ModelRows, model: str, units: str, part: str) -> str:
    """What a decision's table from the stated costs holds, on `part`."""
    if rows.target_type == "boolean":
        rule = ("the threshold on the chance of a yes whose expected cost is least, chosen on "
                "the Validation part, with its interval from choosing it again in each "
                "resample of whole Units")
    else:
        rule = ("each row decided as the class whose expected cost, from its chances, is "
                "least")
    reads = (f" {model} is the first model in the leaderboard's order whose chances pass "
             "the calibration check (the best model where none does)."
             if rows.target_type == "boolean" else "")
    return (f"The decision {model} makes from your costs of each kind of miss: {rule}; and "
            f"the expected cost per row, in {_cost_units_text(units)}, of deciding "
            f"by it and by the most likely class, on the {part} part's complete rows, each "
            f"with its {intervals.level_text(rows.level)} interval resampling whole Units "
            f"({number_text(intervals.resamples_of(rows.level))} resamples, seed {SEED}). "
            "The most_likely columns are the cost of deciding by the most likely class, and "
            "each _low and _high an interval's ends; a warning, where there is one, says why "
            f"the decision is in doubt. Each row counts once, with no weights.{reads}")


def _cost_decision_result(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                          scores: ModelScores, leaderboards: list[ArtifactData]) -> StepResult:
    """Where the Objective states the Target's costs: the decision chosen from them on the
    Validation part, from the best model the Confirmation part checks (a yes/no Target's,
    the best whose chances pass the calibration check), with a yes/no Target's cost curve,
    and its exploratory Claim, greyed where no decision could be chosen, such as when no
    model's chances pass the calibration check."""
    result = StepResult()
    matrix = _cost_matrix_of(inputs.run_file, rows)
    candidates = [] if matrix is None else _cost_candidates_of(rows, scores, leaderboards)
    if not candidates:
        return result
    target = rows.target
    units = _cost_units_of(inputs.run_file)
    model, decision = _cost_decision_chosen_of(inputs, profile, rows, matrix, scores,
                                               candidates)
    decision_id = artifact_id_of(COST_DECISION, target)
    result.artifacts.append(_table_artifact(
        decision_id,
        f"The decision from your costs for {target}, chosen on the Validation part",
        _cost_decision_table_of(model, _cost_rule_of(rows), decision, decision.validation),
        _cost_caption_of(rows, model, units, "Validation")))
    citations = [decision_id]
    if decision.curve is not None:
        curve = decision.curve
        lows, highs = zip(*curve.intervals, strict=True)
        curve_id = artifact_id_of(COST_CURVE, target)
        citations.append(curve_id)
        result.artifacts.append(_table_artifact(
            curve_id, f"The expected cost per row of {target} at each decision threshold",
            pd.DataFrame({"threshold": curve.thresholds, "expected_cost": curve.expected_costs,
                          "low": lows, "high": highs}),
            f"{model}'s expected cost per row on the Validation part, in "
            f"{_cost_units_text(units)}, at each threshold on the chance of a yes, "
            f"with its {intervals.level_text(rows.level)} interval resampling whole Units: "
            "one line at each percentile of the Validation chances from the 1st to the "
            "99th, at the threshold chosen and at 0.5."))
    result.claims.append(_cost_claim_of(rows, decision, decision.validation, citations, units,
                                        len(scores.positions)))
    return result


def _cost_decision_chosen_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                             matrix: dict[str, dict[str, float | str]], scores: ModelScores,
                             candidates: list[str]) -> tuple[str, CostDecision]:
    """The model a decision from the stated costs reads, and its decision on the Validation
    part: the first of `candidates` (best first) whose decision could be chosen, which for a
    yes/no Target means its chances pass the calibration check; where none could, the best
    model's, which holds the warning that greys it."""
    best = None
    for model in candidates:
        decision = _cost_decision_of(inputs, profile, rows, matrix, scores.positions,
                                     scores.predictions[model])
        if decision.validation is not None:
            return model, decision
        if best is None:
            best = (model, decision)
    return best


def _cost_claim_of(rows: ModelRows, decision: CostDecision, assessed: CostAssessment | None,
                   citations: list[str], units: str, n: int) -> Claim:
    """The exploratory Claim of a decision from the stated costs as `assessed` on one part,
    its estimate the expected cost per row; greyed, with the warning, where there is none."""
    entries = list(COST_ENTRIES[_cost_rule_of(rows)])
    if assessed is None:
        warning = decision.warning or "No decision could be chosen from the costs."
        return Claim(text=f"No decision was chosen from your costs for {rows.target}.", n=n,
                     primary=False, citations=citations, target=rows.target, units=units,
                     guide_entries=entries,
                     greyed_reason=f"{warning[0].lower()}{warning[1:]}")
    return Claim(text=decision.sentence, n=n, primary=False,
                 citations=citations, target=rows.target, estimate=assessed.cost,
                 interval=_interval_of(*assessed.cost_interval),
                 effect_in_units=assessed.cost, units=units,
                 guide_entries=entries)


def _pruned_sentence_of(sets: dict[str, list[str]]) -> str:
    """What the pruned models are, for the scores' caption."""
    if "pruned" in sets:
        return ("The pruned models leave out what the pruning Decisions drop: "
                f"{', '.join(name for name in sets['full'] if name not in sets['pruned'])}.")
    return ("No pruning Decision drops a Predictor, so the pruned models would be the full "
            "ones, and only the full ones are fitted.")


def _added_models_of(run_file: dict[str, object], target: str) -> list[str]:
    """The models added beyond those always run: each model `suite.add` names, and each model
    Proposal of this Target a Decision accepted."""
    names = [row.name for row in MODELS if row.tier != OUT]
    added = [name for name in run_file["suite"]["add"] if name in names]
    added += standing_ids_under(run_file["decisions"], f"{MODEL_PROPOSAL_PREFIX}{target}:",
                                ("accept",))
    return list(dict.fromkeys(added))


def _named_network_of(study_folder: Path, profile: dict[str, object], added: list[str],
                       chosen: list[str] | None, level: float,
                       settings: dict[str, object]) -> _ExploreNetwork:
    """Choose a graph only when the Run file names the Bayesian network."""
    if bayesian_network.MODEL not in (*added, *(chosen or [])):
        return _ExploreNetwork()
    types = column_types_of(read_column_index(study_folder / profile["dataset"]))
    graph = bayesian_network.latest_graph_of(study_folder, types)
    if graph is None:
        return _ExploreNetwork(warnings=(
            f"The Bayesian network was skipped for {profile['target']!r}. The Study has no "
            "drawn Causal graph with all its columns in this Clean dataset.",))
    return _explore_network_of(study_folder, profile, graph, types, level, settings)


def _saved_network_of(study_folder: Path, profile: dict[str, object],
                      setup: dict[str, object], level: float,
                      reader: TargetFits | None = None) -> _ExploreNetwork:
    """Read the saved Target regression for the recorded graph. Fit the network again
    only if the step cannot recover a matching fit."""
    version = setup.get("causal_graph")
    if version is None:
        return _ExploreNetwork()
    if reader is not None and reader.saved.load is not None:
        try:
            rows = _network_curve_rows_of(study_folder, profile, setup, version,
                                          seed=SEED, level=level)
        except Refused:
            # Let the full network fit give its usual warning for an unavailable Node.
            pass
        else:
            read_back = reader.read(model_row(bayesian_network.MODEL), rows, "full")
            if read_back is not None and read_back[0] is not None:
                fit, messages = read_back
                return _ExploreNetwork(version=version, rows=rows, fit=fit.estimator,
                                       warnings=tuple(messages))
    types = column_types_of(read_column_index(study_folder / profile["dataset"]))
    graph = read_causal_graph(study_folder, version)
    return _explore_network_of(study_folder, profile, graph, types, level, setup["settings"])


def _model_rows_again_of(study_folder: Path, profile: dict[str, object],
                         setup: dict[str, object], *, seed: int, level: float,
                         model: str | None = None) -> ModelRows:
    """The rows and original Predictor sets and settings of a saved model."""
    if model == bayesian_network.MODEL:
        network = _saved_network_of(study_folder, profile, setup, level)
        if network.rows is None:
            refuse("The saved Causal graph's Target regression could not be fitted again.")
        return replace(network.rows, graph_regression=network.fit)
    sets = setup["predictor_sets"]
    columns = _replay_model_columns(study_folder, profile, setup, level=level)
    saved = setup.get("features", [])
    rows = _model_rows_from(columns, profile, sets, level, setup["settings"], setup["fills"],
                            seed=seed, generated=_generated_model_names(setup),
                            unpooled=_saved_feature_names(saved, "quantile bins"))
    return _searched_again(rows, columns, setup, reader=None)[0]


def _curve_rows_again_of(study_folder: Path, profile: dict[str, object],
                         setup: dict[str, object], *, seed: int, level: float,
                         model: str) -> ModelRows:
    """Replay the rows the models step used for curves without running a fit."""
    version = setup.get("causal_graph")
    if version is None:
        if model == bayesian_network.MODEL:
            refuse("The record of this fit does not name its Causal graph. "
                   "Restore the Data packet or use a new Explore run.")
        return _model_rows_again_of(study_folder, profile, setup, seed=seed, level=level)
    local = _network_curve_rows_of(study_folder, profile, setup, version,
                                  seed=seed, level=level)
    if model == bayesian_network.MODEL:
        return local
    rows = _model_rows_again_of(study_folder, profile, setup, seed=seed, level=level)
    compared = _network_comparison_rows(rows, local)
    if compared is None:
        refuse("The fitted models and the drawn graph have no shared Validation rows.")
    return compared


def _network_curve_rows_of(study_folder: Path, profile: dict[str, object],
                           setup: dict[str, object], version: str, *, seed: int,
                           level: float) -> ModelRows:
    """Rebuild only the graph Target and its direct parents' model rows."""
    types = column_types_of(read_column_index(study_folder / profile["dataset"]))
    graph = read_causal_graph(study_folder, version)
    target = profile["target"]
    parents = bayesian_network.parent_columns_of(graph).get(target)
    if parents is None or target not in types:
        refuse(f"Causal graph {version} has no measured column for {target!r}.")
    columns = _network_columns_of(study_folder, profile, [target, *parents], types)
    rows = bayesian_network.model_rows_for(
        columns, target, types[target], parents, seed=seed, level=level,
        unit_key=profile["unit_key"], left_out=_left_out_column_of(columns),
        weights=_weight_column_name(columns), settings=setup["settings"])
    return replace(rows, graph_version=version)


def _model_details_of(run_file: dict[str, object], rows: ModelRows, fits: ModelFits,
                      scores: ModelScores, plain: ModelFits) -> StepResult:
    """What the models show beside their scores: the rows read, the levels pooled, the checks
    and their Proposals, the warnings, each plain fit's coefficients or tree, the
    combinations its trees suggest, the calibration curves, and the samples fitted on."""
    target = rows.target
    result = StepResult(samples=_samples_of(rows, fits))
    result.artifacts.append(_table_artifact(
            artifact_id_of("table:model-rows", target),
            f"The rows {target}'s models read", rows.counts,
            complete_rows_sentence(rows)))
    _add_pooling_evidence(result, rows)
    if rows.graph_rows is not None:
        _add_pooling_evidence(result, rows.graph_rows, model=bayesian_network.MODEL)
    checks_id = artifact_id_of("table:model-checks", target)
    result.artifacts.append(_table_artifact(
            checks_id,
            f"The checks that propose more models of {target}",
            _checks_without_named(model_checks_of(rows, fits, scores),
                                 run_file["suite"]["add"]),
            "Each proposed model's check, its measure and why it was "
            "or wasn't proposed."))
    result.proposals.extend(model_proposals_of(result.artifacts[-1].data, checks_id))
    tables, table_warnings = _fit_tables_and_warnings_of(rows, plain)
    warnings = [*fits.warnings, *table_warnings]
    if warnings:
        result.artifacts.append(_table_artifact(
                artifact_id_of("table:model-warnings", target),
                f"Warnings from fitting {target}'s models",
                pd.DataFrame({"warning": warnings}),
                "Each fit refused or warned about, with what to do "
                "instead."))
    result.artifacts.extend(tables)
    result.artifacts.extend(_combination_artifacts(run_file, target, plain))
    for name, curve in scores.calibration.items():
        result.artifacts.append(_table_artifact(
                artifact_id_of("table:calibration", target, name),
                f"Calibration of {name}", curve,
                "Each band of predicted chances against the share of "
                "yes in it, on the Validation part."))
    return result


def _pooled_levels_id(target: str, model: str = "") -> str:
    """The Artifact id of the common or graph-specific pooled levels."""
    return artifact_id_of("table:pooled-levels", target, model)


def _add_pooling_evidence(result: StepResult, rows: ModelRows, *, model: str = "") -> None:
    """Record the levels pooled for a design and where that change came from."""
    if rows.pooled.empty:
        return
    pooled_id = _pooled_levels_id(rows.target, model)
    scope = "the models" if not model else f"the {model_row(model).title}"
    title = f"Levels pooled for {rows.target}'s models"
    if model:
        title = f"Levels pooled for {rows.target}'s Bayesian network"
    result.artifacts.append(_table_artifact(
        pooled_id, title, rows.pooled,
        f"{scope.capitalize()} read rare levels as one. The Clean dataset keeps every level."))
    result.lineage_entries.extend(pooling_lineage_of(rows, pooled_id, model_scope=scope))


def _checks_without_named(checks: pd.DataFrame, named: list[str]) -> pd.DataFrame:
    """The model checks' table (`model_checks_of`), with no model proposed that the Run file's
    `suite.add` names, `named`: that model is fitted already, so its Proposal would wait for
    a Decision that changes nothing. Its row says so before what its check found."""
    checks = checks.copy()
    already = checks["proposed"].astype(bool) & checks["model"].isin(named)
    checks.loc[already, "reason"] = [
        f"Named in the Run file's suite.add, so it is fitted already and isn't proposed. "
        f"What its check found: {reason}"
        for reason in checks.loc[already, "reason"]]
    checks.loc[already, "proposed"] = False
    return checks


def _samples_of(rows: ModelRows, fits: ModelFits) -> list[Sample]:
    """The samples the models were fitted on, each stated once: the Training rows' sample and
    each fit's own."""
    samples = {}
    for sample in [rows.sample, *[fit.sample for fit in fits.fits]]:
        if sample is not None:
            samples.setdefault((sample.population, sample.size, sample.method, sample.seed),
                               sample)
    return list(samples.values())


def _fit_tables_and_warnings_of(rows: ModelRows, fits: ModelFits
                                ) -> tuple[list[ArtifactData], list[str]]:
    """Each explanatory model's coefficients, each shallow tree's nodes, and the elastic
    net's intervals from the Validation part, with a warning for each intervals table that
    part can't give: a term kept on the Training part can be a combination of the others, or
    never vary, on the Validation part."""
    target = rows.target
    artifacts = []
    warnings = []
    for fit in fits.fits:
        if fit.coefficients is not None:
            artifacts.append(_table_artifact(
                    artifact_id_of("table:coefficients", target, fit.name),
                    f"{fit.name}'s coefficients for {target}", fit.coefficients,
                    "Each term's coefficient with its standard error, p-value and "
                    f"{intervals.level_text(rows.level)} interval, fitted on the Training "
                    "part."))
        if fit.tree is not None:
            artifacts.append(_table_artifact(
                    artifact_id_of("table:tree", target, fit.name),
                    f"{fit.name}'s splits for {target}", fit.tree,
                    "Each node of the shallow tree, fitted on the Training "
                    "part."))
        if fit.row == "elastic_net":
            try:
                inference = elastic_net_inference_of(fit, rows)
            except Refused:
                warnings.append(
                    f"{fit.name}'s intervals table for {target} was left out. The "
                    "least-squares fit on the Validation part couldn't give intervals. This "
                    "can happen if elastic net kept no terms or a term never varies there. "
                    "The model, its scores and its place on the Leaderboard are unaffected, "
                    "so nothing needs to change.")
                continue
            artifacts.append(_table_artifact(
                    artifact_id_of("table:elastic-net-intervals", target, fit.name),
                    f"Intervals for the terms {fit.name} kept", inference,
                    "The terms elastic net kept, refitted by least squares on "
                    "the Validation part, which played no part in picking "
                    "them, with HC3 standard errors."))
    return artifacts, warnings


def _combination_artifacts(run_file: dict[str, object], target: str,
                           fits: ModelFits) -> list[ArtifactData]:
    """The pairs of columns a shallow tree splits on one below the other, as candidates for a
    combination, each marked where the Run file already combines them."""
    combined = [set(entry["columns"]) for entry in run_file["combinations"]]
    rows = []
    for fit in fits.fits:
        for first, second in fit.split_pairs:
            rows.append({"model": fit.name, "first": first, "second": second,
                         "already_combined": {first, second} in combined})
    if not rows:
        return []
    return [_table_artifact(
            artifact_id_of("table:combination-candidates", target),
            f"Pairs of {target}'s Predictors a tree splits on together",
            pd.DataFrame(rows),
            "Each pair a shallow tree splits on one below the other: a candidate for a "
            "combination in the Run file's combinations.")]


def _rows_and_fits_again_of(inputs: StepInputs, profile: dict[str, object],
                            saved: FitCheckpoints | None = None) -> tuple[ModelRows, ModelFits]:
    """The Target's rows and models from the models step's lists of Predictors and settings.
    Read back each fit the runner can verify, fitting the others again or rebuilding a
    quantile model from its coefficients. The fits are one line inside the calling step's
    piece, and each plain fit one more (`fitted_models_of`)."""
    models_result = inputs.earlier["models"]
    setup = artifact_of(models_result, artifact_id_of(MODELS_PROFILE, profile["target"])).data
    features = setup.get("features", [])
    level = intervals.confidence_of(inputs.run_file)
    columns = _replay_model_columns(inputs.study_folder, profile, setup, level=level)
    quantile_coefficients = _quantile_coefficients_of(
        models_result, profile["target"], setup["predictor_sets"])
    rows = _model_rows_from(columns, profile, setup["predictor_sets"], level,
                            setup["settings"], setup["fills"], seed=SEED,
                            generated=_generated_model_names(setup),
                            unpooled=_saved_feature_names(features, "quantile bins"))
    if saved is None:
        saved = FitCheckpoints(run_folder=None)
    reader = TargetFits(replace(saved, save=None))
    with inner_part(rows.target, reader.progress, 1, 1):
        network = _saved_network_of(inputs.study_folder, profile, setup, level, reader)
        return _fitted_again(rows, columns, setup, quantile_coefficients, network, reader)


def _fitted_again(rows: ModelRows, columns: dict[str, pd.Series], setup: dict[str, object],
                  quantile_coefficients: dict[str, pd.DataFrame], network: _ExploreNetwork,
                  reader: TargetFits
                  ) -> tuple[ModelRows, ModelFits]:
    """Recover the models step's fits on `rows` from their designs and files, fitting
    them again or using `quantile_coefficients` when a check fails."""
    left_out = _left_out_of(setup)
    # Set aside the interaction list until the eligible plain fits are ready. The lists are
    # the rows' own, which carry each fill's indicator where it varies, as the fits read.
    sets = rows.predictor_sets
    plain = {name: listed for name, listed in sets.items() if name != WITH_INTERACTIONS}
    plain_rows, fits = _fit_model_rows(replace(rows, predictor_sets=plain), setup["added"],
                                       setup["only"], quantile_coefficients, network, reader,
                                       refused=frozenset(left_out))
    rows = replace(plain_rows, predictor_sets=sets)
    augmented = _kept_interaction_fits_again(rows, setup, quantile_coefficients, reader)
    fits = merged_fits(fits, augmented)
    rows, searched = _searched_again(rows, columns, setup, reader=reader)
    fits = replace(fits, fits=[*fits.fits, *searched])
    return rows, _without_refusals(fits, left_out)


def _left_out_of(setup: dict[str, object]) -> dict[str, str]:
    """Why the later steps leave each fit out, by its name, from the models step's `setup`:
    the search refused it or couldn't score it, or its rounds ruled it out."""
    return setup.get("refusals", {}) | setup.get("ruled_out", {})


def _quantile_coefficients_of(models_result: StepResult, target: str,
                              sets: dict[str, list[str]]) -> dict[str, pd.DataFrame]:
    """Each quantile model's coefficients table that the models step made for `target`, by model
    name, on each list of Predictors `sets`; a model whose fit failed made none."""
    tables = {}
    for set_name in sets:
        for row in QUANTILE_ROWS:
            name = model_name_of(row, set_name)
            found = artifact_of(models_result,
                                artifact_id_of("table:coefficients", target, name),
                                missing_ok=True)
            if found is not None:
                tables[name] = found.data
    return tables


def _mapped_model_names_of(scores: ModelScores, boards: list[pd.DataFrame]) -> set[str]:
    """The models each leaderboard chose for Confirmation and the plain fit."""
    names = set(scores.table.loc[scores.table["row"] == BASELINE_ROW, "model"])
    for board in boards:
        names.update(board.loc[board["checked_on_confirmation"], "model"])
    return names


def _saved_ranking_draws(scores: ModelScores, names: set[str]) -> dict[str, object]:
    """A small checkpoint of the mapped models' ranking keys, with missing keys as JSON null."""
    saved = {}
    for name, draws in scores.ranking_draws.items():
        if name in names:
            values = draws.astype(object)
            values[~np.isfinite(draws)] = None
            saved[name] = values.tolist()
    return saved


# --- The guided search ------------------------------------------------------------------------

# How a searched candidate's list of Predictors is named, numbered from 1: "ols (searched 1)".
SEARCHED_SET = "searched"
# The search's class balance stage, which only a Target of classes has. Its options are the
# oversampling methods, each only when named in `suite.add`: balanced weights and the
# rare-class sample need a fit that reads row weights.
CLASS_BALANCE = search.CLASS_BALANCE_STAGE
# Each stage `suite.pin` names by its key (`search.STAGE_PINS` turned round).
PINNED_STAGES = {key: stage for stage, key in search.STAGE_PINS.items()}


# The search's last part inside the models step, after its stages.
HALVING_PART = "halving"
# What the screens' lists changed, as the stage's table and the Model cards say it.
SCREENS_CHANGE = (
    "New in version 0.5, the search also tries the Predictors kept by four screens, each list "
    "after VIF pruning: grid (the one-Predictor tests), mutual_information (each Predictor's "
    "mutual information with the Target), relief (ReliefF) and stability (stability "
    "selection).")
# The four screens' lists, by the name each is given at the predictors stage.
SCREEN_LISTS = tuple(SCREEN_METHODS)
# kNN's own comparison's reason, in the search's profile, beside every comparison's.
NEIGHBOUR_REASON = "neighbour_reason"
# The Predictor lists the search had none of, each with why, in the search's profile.
MISSING_LISTS = "missing_lists"


@dataclass(frozen=True, kw_only=True)
class _ScoredList:
    """One Predictor list a model was scored on: the list's `option` name, how many Predictors
    the fit reads, its Validation `loss` with its `interval`, and the `fit`, or for a stage's
    fit, None and the stage `choices` that find it (`_loss_draws_of`)."""

    option: str
    predictor_count: int
    loss: float
    interval: tuple[float, float]
    fit: FittedModel | None = None
    choices: dict[str, str] = field(default_factory=dict)


class _SearchLines:
    """The search's lines inside the models step for `target` (D03): one for each stage the
    search fitted, written as the next stage or the halving begins or the search ends, then
    one for the halving; `parts`, the stages it may run, in order, then the halving, which
    the lines count. A stage the search read back from its Checkpoints fits nothing and has
    no line. `open_stage` is the stage being fitted and its start, None between stages, its
    fits taking `seconds` so far."""

    def __init__(self, *, target: str, parts: list[str]) -> None:
        self.target, self.parts = target, parts
        self.open_stage: tuple[str, datetime.datetime] | None = None
        self.seconds = 0.0

    def add_stage(self, stage: str) -> None:
        """Count `stage` too, the last before the halving."""
        self.parts.insert(self.parts.index(HALVING_PART), stage)

    def fitted(self, stage: str, fit: Callable[[], object]) -> object:
        """`fit`'s result, one fit of `stage`, its seconds counted to the stage's line."""
        if self.open_stage is None or self.open_stage[0] != stage:
            self.end_stage()
            self.open_stage = stage, datetime.datetime.now(datetime.UTC)
        started = time.perf_counter()
        try:
            return fit()
        finally:
            self.seconds += time.perf_counter() - started

    def end_stage(self) -> None:
        """Write the line of the stage being fitted, if any."""
        if self.open_stage is not None:
            stage, start = self.open_stage
            write_inner_line(self.target, f"search {stage}", self.parts.index(stage) + 1,
                             len(self.parts), start=start, seconds=self.seconds)
        self.open_stage, self.seconds = None, 0.0

    def halving(self) -> AbstractContextManager[None]:
        """The halving's part, its line written as it ends, the last stage's first."""
        self.end_stage()
        return inner_part(self.target, f"search {HALVING_PART}", len(self.parts),
                          len(self.parts))


@dataclass(frozen=True, kw_only=True)
class _SearchRows:
    """What one Target's search reads: `rows`, the plain fit's rows with each interaction the
    search may add held as a Predictor; `plain`, the plain fit's choice at each stage;
    `options`, each stage's options the search tries (two or more); `features`, the rote
    features the plain fit made; `interactions`, each interaction's columns, best first by
    the screen; `lists`, each Predictor list by name (`_predictor_lists_of`), and
    `missing_lists`, why each other one isn't there, by name; `screen_notes`, what to
    know of how the screens ran; `pin`, each pinned model's choices by stage; `training` and
    `validation`, their rows' positions; and `losses`, each Validation loss measured, by
    what it was fitted on (`_score_on_validation`), so a fit the search asks for again, as
    halving's rounds do when every Training row fits under their row limits, is fitted once;
    `neighbour_refusals`, why the search refused kNN (`_neighbour_check_of`), or none;
    `current`, the one candidate whose runner-up choices are being
    checked, fitted once for all its checks; and `best_fits`, each model's best fit on every
    Training row so far, with what tells it apart and its loss, so the search's winner of each
    model isn't fitted again: one fit for each model, however many candidates the budget buys;
    `path_losses`, each Validation loss the stages and the halving asked for, in order (None
    where it had none), and `entered`, how many candidates tried each round by model;
    `skipped`, the fits without scores and why; `lines`, the search's lines inside the models
    step; `balanced`, each sample's row count after class balance; `memory_notes`, the sentence
    on the settings the memory limit left out of the kernel SVM's draw, or none; `plain_fits`,
    the plain fits the search can read, by what they were fitted on; `fits_to_compare`, at
    most two of each stand-in's stage fits with their losses, those its comparison of Predictor
    lists may read (`_keep_to_compare`), until the halving begins; and `component_counts`, how
    many principal components each of kNN's stage fits read, None for one on its columns;
    `loss_draws`, each stage fit's Validation loss on every Unit resample, by what it was
    fitted on, for the paired interval of its model's smallest list (`_loss_draws_of`): a few
    thousand numbers a fit, however many rows;
    `stages`, the stand-ins' stages once chosen, for each Family's choice of a list
    (`_family_fits`);
    `screened`, what each Predictor screen that ran found; `interaction_sources`, the columns
    each interaction's column is made from, by its name; and `cycle`, which of the search's
    cycles this is, from 1."""

    rows: ModelRows
    plain: dict[str, str]
    options: dict[str, list[str]]
    features: frozenset[str]
    interactions: list[list[str]]
    lists: dict[str, list[str]]
    missing_lists: dict[str, str]
    screen_notes: list[str]
    pin: dict[str, dict[str, str]]
    training: np.ndarray
    validation: np.ndarray
    lines: _SearchLines
    losses: dict[tuple[object, ...],
                 tuple[float, tuple[float, float]] | ScoreRefusal | None] = field(
        default_factory=dict)
    neighbour_refusals: list[str] = field(default_factory=list)
    current: dict[tuple[object, ...], FittedModel | None] = field(default_factory=dict)
    best_fits: dict[str, tuple[tuple[object, ...], float, FittedModel]] = field(
        default_factory=dict)
    path_losses: list[float | None] = field(default_factory=list)
    entered: dict[str, Counter[int]] = field(default_factory=dict)
    skipped: list[str] = field(default_factory=list)
    balanced: dict[tuple[int, str], int] = field(default_factory=dict)
    memory_notes: list[str] = field(default_factory=list)
    plain_fits: dict[tuple[object, ...], FittedModel] = field(default_factory=dict)
    fits_to_compare: dict[str, dict[tuple[object, ...], tuple[float, FittedModel]]] = field(
        default_factory=dict)
    component_counts: dict[tuple[object, ...], int | None] = field(default_factory=dict)
    loss_draws: dict[tuple[object, ...], np.ndarray] = field(default_factory=dict)
    stages: list[SearchStageResult] = field(default_factory=list)
    screened: dict[str, screens.Screen] = field(default_factory=dict)
    interaction_sources: dict[str, list[str]] = field(default_factory=dict)
    cycle: int = 1

    def balanced_rows(self, training: np.ndarray, balance: str) -> int:
        """A fit's Training rows, including any added by class balance. Halving samples
        are nested, so equal counts mean identical rows. Count each sample once."""
        key = len(training), balance
        if key not in self.balanced:
            self.balanced[key] = balanced_row_count_of(self.rows.values[training], balance)
        return self.balanced[key]

    def design(self) -> str:
        """The fingerprint of what the search's fits read (`DesignFingerprints.of`): every
        Predictor `rows` holds, its lists, the models' settings, and the stages' `plain`
        choices, `options`, `features`, `interactions`, `lists` and `pin`, the fields
        above that the search reads (`training` and `validation` are `rows`' parts; the rest
        are what it has fitted). Its budget is not one: a changed budget reads back every
        stage fit."""
        return DesignFingerprints().of(self.rows, sorted(self.rows.predictors), {
            "predictor_sets": self.rows.predictor_sets, "settings": self.rows.settings,
            "plain": self.plain, "options": self.options, "features": sorted(self.features),
            "interactions": self.interactions, "lists": self.lists,
            "pin": self.pin})

    def model_inputs(self, model: str, choices: dict[str, str]
                     ) -> dict[str, int | float | str] | None:
        """A class kernel pin's settings if they differ from its old defaults, or the
        column limit for a narrowed search. The runner-up check keeps the same balance."""
        if model != KERNEL_SVM or self.rows.target_type not in CHANCE_TYPES:
            return None
        balance = choices.get(CLASS_BALANCE, "none")
        count = self.balanced_rows(self.training, balance)
        if model not in self.pin:
            cap = kernel_column_cap(count)
            if cap < SETTINGS[KERNEL_SVM]["components"].high:
                return {"components": cap}
            return None
        requested = settings_of(self.rows, model)
        effective = effective_settings_of(self.rows, model, count)
        if (requested != settings_of(self.rows, model, requested={})
                or effective["components"] != requested["components"]):
            return effective
        return None

    def listed(self, choices: dict[str, str]) -> list[str]:
        """The Predictors a candidate with stage `choices` reads, the plain fit's at any stage
        the choices leave out. Rote features "off" leaves them out of the list; a list that
        held only rote features, as elastic net's may, is then every Predictor offered but
        them, as no model is fitted on none."""
        choices = self.plain | choices
        named = choices[search.PREDICTORS_STAGE]
        # The reduced list is every Predictor, read through its principal components.
        base = self.lists[search.EVERY_PREDICTOR if named == search.REDUCED_LIST else named]
        if choices.get("rote_features") == "off":
            base = ([name for name in base if name not in self.features]
                    or [name for name in self.lists[search.EVERY_PREDICTOR]
                        if name not in self.features])
        added = []
        for columns in self.interactions[:int(choices["interactions"])]:
            added += [name for name in columns if name not in base]
        return list(dict.fromkeys([*base, *added]))

    def distinct_lists(self, choices: dict[str, str]) -> list[str]:
        """The lists a stand-in with stage `choices` tries, no two the same Predictors
        (`names_by_list`), for `search.run_search`."""
        return list(self.names_by_list(choices))

    def names_by_list(self, choices: dict[str, str]) -> dict[str, list[str]]:
        """The different Predictor lists a model with stage `choices` can read, each by its
        first name, with its other names: two lists are one where those choices make them the
        same Predictors. The list only a pin names isn't among them."""
        return _with_duplicates_grouped({
            name: self.listed(choices | {search.PREDICTORS_STAGE: name})
            for name in self.lists if name != search.PINNED_LIST})


def _with_duplicates_grouped(lists: dict[str, list[str]]) -> dict[str, list[str]]:
    """Each different list of Predictors in `lists` by its first name, with its others."""
    names_of_list = {}
    for name, listed in lists.items():
        names_of_list.setdefault(frozenset(listed), []).append(name)
    return {first: others for first, *others in names_of_list.values()}


def _with_search(inputs: StepInputs, rows: ModelRows, fits: ModelFits,
                 setup: dict[str, object], proposals: list[Proposal],
                 columns: dict[str, pd.Series], saved: FitCheckpoints,
                 clusters: list[list[str]]
                 ) -> tuple[ModelRows, ModelFits, list[ArtifactData], _Rounds | None]:
    """The plain fit's `fits` with the guided search's candidates beside them, on `rows` with
    each candidate's list of Predictors, the search's path (`_search_path_artifacts`), and
    what its rounds found (`_Rounds`): no path or rounds where the Run file's `suite.search`
    is "off", and no rounds where `suite.rounds` is. Unless `suite.rounds` is "off", the
    Target gate (`_target_gate_of`) comes first, its record beside the path. For a Target it
    refuses only the pinned models are fitted, with no path. Where every model is pinned there
    is no search to stop, so it doesn't look.
    Each model the plain fit fitted is searched: its stages (`search.run_search`) choose the
    interactions, Predictor list, rote features and class balance on the Validation part, two
    stand-in models trying each option and kNN its own lists (`_neighbour_lists_of`), each
    Family takes the one list its own fits show better (`_family_fits`), then
    successive halving tries its settings within the `suite.budget`, and the best candidate of
    each model is fitted on every Training row. kNN is refused before the halving where the
    nearest rows on its list show nothing (`_neighbour_check_of`), and its plain fits then
    join `setup["refusals"]`. A
    pinned model (`suite.pin`) skips the stages, its omitted choices the plain fit's, and is
    fitted whether or not `suite.only` names it. At "shrink" the search repeats on shorter
    lists (`_search_cycles_of`; `clusters` are the Predictors importance also shuffles
    together). The
    choices are saved in `setup["search"]`, which the later steps replay. The stages,
    runner-up checks and pinned fits read the fits saved in `saved` under the same design
    (`_SearchRows.design`) and save those they make."""
    suite = inputs.run_file["suite"]
    level = suite["rounds"]
    plain = _plain_choices_of(rows, setup)
    setup["search"] = _unsearched_record_of(fits, plain, setup)
    if suite["search"] == "off":
        return rows, fits, [], None
    not_searched = (BASELINE_ROW, *NOT_COMPARED_ROWS, bayesian_network.MODEL)
    searched = [fit.row for fit in fits.fits if fit.row not in not_searched]
    search_artifacts = []
    refused = False
    all_pinned = bool(searched) and set(searched) <= set(suite["pin"])
    if level != "off" and not all_pinned:
        gate = _target_gate_of(inputs, rows)
        search_artifacts.append(_target_gate_artifact(rows, gate))
        refused = gate.refused
    if refused and not suite["pin"]:
        judged = _judged_models_of(rows, fits.fits, level)
        return rows, fits, search_artifacts, _rounds_of(level, fits.fits, [judged], [], {})
    if refused:
        # Only the pinned models, added below, are left to fit.
        searched = []
    fitted_at_pins = _models_at_pins(suite["pin"], rows.target_type)
    tries_lists = not set(searched) <= set(suite["pin"])
    found, warnings = _search_rows_of(
        inputs, rows, setup, proposals, columns, plain,
        listed_by_pins=None if tries_lists else [suite["pin"][model].get("predictors")
                                                 for model in fitted_at_pins])
    searched += fitted_at_pins
    models = {model: model_row(model).family for model in dict.fromkeys(searched)}
    importances = {}
    cycles = _search_cycles_of(
        inputs, found, fits.fits, models, saved, clusters=clusters, importances=importances,
        most=SHRINK_CYCLES if level == "shrink" and tries_lists else 1)
    last = cycles[-1]
    kept = _keep_last_fits(setup["search"], cycles)
    _add_neighbour_refusals(setup, last.found, fits.fits)
    warnings += chain.from_iterable(cycle.warnings for cycle in cycles)
    if refused:
        # There is no path to name a skipped pinned model, so the warnings do.
        warnings += last.found.skipped
    else:
        search_artifacts += _search_path_artifacts(cycles, tried_lists=tries_lists)
    search_artifacts += _smallest_lists_tables(cycles)
    fits = ModelFits(fits=[*fits.fits, *kept], warnings=[*fits.warnings, *warnings])
    rounds = None
    if level != "off":
        usable = _without_refusals(fits, setup.get("refusals", {})).fits
        rounds = _rounds_of(level, usable, [cycle.judged for cycle in cycles], cycles,
                            importances, stopped=refused)
    return _with_lists(last.found.rows, setup), fits, search_artifacts, rounds


def _unsearched_record_of(fits: ModelFits, plain: dict[str, str], setup: dict[str, object]
                          ) -> dict[str, object]:
    """The search's saved record (`setup["search"]`) before it adds a candidate: the plain
    `fits`' choices, `plain` but for the list and interactions each reads."""
    choices = {fit.name: {**plain, "predictors": _plain_list_of(fit.predictor_set),
                          "interactions": _plain_interactions_of(fit, setup),
                          "plain_fit": True} for fit in fits.fits}
    return {"interactions": [], "lists": {}, "candidates": [], "choices": choices}


def _models_at_pins(pin: dict[str, object], target_type: str) -> list[str]:
    """The models `pin` names that fit a Target of `target_type`: each is fitted at its pins
    whether or not `suite.only` names it."""
    return [model for model in pin if model_row(model).tier != OUT
            and target_type in model_row(model).target_types]


def _add_neighbour_refusals(setup: dict[str, object], found: _SearchRows,
                            plain: list[FittedModel]) -> None:
    """Refuse kNN's `plain` fits too, in `setup`, where the search refused kNN."""
    for refusal in found.neighbour_refusals:
        setup["refusals"] = {fit.name: refusal for fit in plain
                             if fit.row == search.NEIGHBOUR_MODEL}


def _target_gate_of(inputs: StepInputs, rows: ModelRows) -> TargetGate:
    """The Target gate's check of the Target of `rows`, on the plain fit's design of every
    Predictor offered, each missing cell filled."""
    predictors = rows.predictor_sets["full"]

    def designs(training: np.ndarray, validation: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return (_design_of(rows, predictors, training, constant=False),
                _design_of(rows, predictors, validation, constant=False))
    return _shuffle_check_of(inputs, rows, designs)


def _neighbour_check_of(inputs: StepInputs, found: _SearchRows, choices: dict[str, str]
                        ) -> TargetGate:
    """kNN's check on the space it would read at its stage `choices`: every column of its
    Predictor list, or their principal components."""
    predictors = found.listed(choices)

    def designs(training: np.ndarray, validation: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        columns = _neighbour_columns_of(found.rows, predictors,
                                        np.concatenate([training, validation]))
        # `columns` holds the Training rows first, then the Validation rows.
        in_training = np.arange(len(training))
        in_validation = len(training) + np.arange(len(validation))
        space = fit_neighbour_space(columns, in_training, seed=SEED,
                                    reduce=search.reads_reduced(choices))
        return (space.transform(columns, in_training).to_numpy(),
                space.transform(columns, in_validation).to_numpy())
    return _shuffle_check_of(inputs, found.rows, designs, neighbours_alone=True)


def _shuffle_check_of(inputs: StepInputs, rows: ModelRows,
                      designs_of: Callable[[np.ndarray, np.ndarray],
                                           tuple[np.ndarray, np.ndarray]], *,
                      neighbours_alone: bool = False) -> TargetGate:
    """The Target of `rows` checked by its shuffles (`target_gate_of`), on the Training
    and Validation rows the search's first round of successive halving reads
    (`halving.round_samples`), and none of the Confirmation part. `designs_of` gives both
    parts' designs at their positions."""
    training_offered, validation_offered = [
        np.flatnonzero(rows.part == PARTS.index(part)) for part in (TRAINING, VALIDATION)]
    training, validation = next(round_samples(training_offered, validation_offered,
                                              rows.units, SEED))
    training_design, validation_design = designs_of(training, validation)
    return target_gate_of(
        rows.target, rows.target_type, neighbours_alone=neighbours_alone,
        training_design=training_design, training_values=rows.values[training],
        validation_design=validation_design, validation_values=rows.values[validation],
        seed=SEED, units=None if rows.units is None else rows.units[training],
        unit=target_units_of(inputs.run_file["objective"]).get(rows.target, ""),
        training_offered=len(training_offered), validation_offered=len(validation_offered))


def _target_gate_artifact(rows: ModelRows, gate: TargetGate) -> ArtifactData:
    """The gate's record: its scores, and each shuffle's count and p or why it couldn't run
    (TARGET_GATE)."""
    return ArtifactData(
        id=artifact_id_of(TARGET_GATE, rows.target), kind="test result",
        title=f"The Target gate of {rows.target}", caption=gate.sentences,
        n=gate.validation_rows, data=asdict(gate))


def _add_list_choices(record: dict[str, object], found: _SearchRows,
                      stages: list[SearchStageResult],
                      pinned: dict[str, dict[str, str]]) -> None:
    """Save in the search's `record` how each searched candidate's list was chosen, for its
    Model card, where the search compared any: its Family's choice, or kNN's own. A pinned
    model skips the stages."""
    reasons = _comparison_reasons_of(stages)
    if not reasons:
        return
    knn_compared_lists = any(stage.stage == search.NEIGHBOUR_STAGE for stage in stages)
    changes = search.PREDICTOR_LIST_CHANGE
    if not found.lists.keys().isdisjoint(SCREEN_LISTS):
        changes = f"{changes} {SCREENS_CHANGE}"
    list_choices = {}
    for candidate in record["candidates"]:
        model = candidate["model"]
        without_rote = ""
        if (found.features and record["choices"][candidate["name"]].get(
                "rote_features") == "off"):
            without_rote = (" The search turned the rote features (Predictors made from a "
                            "column, such as a category's frequency) off for this model, so "
                            "here every Predictor means every one but those.")
        if model == search.NEIGHBOUR_MODEL and knn_compared_lists:
            if model not in pinned and model in reasons:
                list_choices[candidate["name"]] = (
                    f"{reasons[model]}{without_rote} {search.PREDICTOR_LIST_RULE} "
                    f"{NEIGHBOUR_LISTS_CHANGE}")
            continue
        if model not in pinned:
            family = model_row(model).family
            reason = reasons.get(family) or _kept_full_reason(family, stages)
            if len(found.training) > search.STAGE_TRAINING_ROWS:
                reason = f"{reason} {search.FAMILY_SAMPLE_NOTE}"
            list_choices[candidate["name"]] = (
                f"{reason}{without_rote} {search.PREDICTOR_LIST_RULE} {changes}")
    if list_choices:
        record["list_choices"] = list_choices


def _kept_full_reason(family: str, stages: list[SearchStageResult]) -> str:
    """Why a Family kept the full list where the search compared no two of its fits."""
    tried_another = False
    for stage in stages:
        if stage.stage == search.FAMILY_STAGE:
            others = [trial for trial in stage.trials if trial.option != search.EVERY_PREDICTOR]
            tried_another = any(model_row(trial.stand_in).family == family for trial in others)
    why = ("no fit of its models on another list had a smaller Validation loss"
           if tried_another else
           "the search had no scored fit of its models on another list to compare it with")
    return f"The {family} Family kept the full list (every Predictor): {why}."


def _family_lists_of(stages: list[SearchStageResult]) -> dict[str, dict[str, str]]:
    """Each Family's Predictor list ("family_list") and its best fits on the full list and on
    another, the fit whose list was taken named first ("family_list_decided_by"), for the
    leaderboard's columns of those names. kNN's own comparison is its Family's."""
    found = {}
    for stage in stages:
        if stage.stage == search.FAMILY_STAGE:
            choices = stage.choices
        elif stage.stage == search.NEIGHBOUR_STAGE:
            choices = {model_row(model).family: option
                       for model, option in stage.choices.items()}
        else:
            continue
        for family, option in choices.items():
            best = search.best_on_full_and_another([
                trial for trial in stage.trials if model_row(trial.stand_in).family == family])
            decided_by = sorted((trial for trial in best if trial is not None),
                                key=lambda trial: trial.option != option)
            found[family] = {
                "family_list": option,
                "family_list_decided_by": ", against ".join(
                    f"{trial.stand_in} on the {trial.option} list" for trial in decided_by)}
    return found


def _comparison_reasons_of(stages: list[SearchStageResult]) -> dict[str, str]:
    """The reason for the Predictor list of each stand-in, of kNN and of each Family, by its
    name, where two lists were compared."""
    reasons = {}
    for stage in stages:
        reasons |= {comparison.stand_in: comparison.reason for comparison in stage.comparisons}
    return reasons


def _searched_with_budget(inputs: StepInputs, found: _SearchRows, models: dict[str, str],
                          pinned: dict[str, dict[str, str]], saved: FitCheckpoints
                          ) -> tuple[list[SearchStageResult], list[SearchCandidate],
                                     str | None]:
    """`search.run_search`'s stages and candidates for `models`, with the warning it gave
    where it went past its budget (`search.past_budget_warning`), or None. The stages'
    losses and skipped fits go on the search's path and other warnings are given again. Its
    Checkpoints are under the Target's name and the search's design (`_SearchRows.design`)."""
    if search.NEIGHBOUR_MODEL in models and search.NEIGHBOUR_MODEL not in pinned:
        found.lines.add_stage(search.NEIGHBOUR_STAGE)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        stages, candidates = search.run_search(
            found.rows.target_type, found.options, found.training, found.validation,
            models=models, fit_stage=partial(_stage_loss, found),
            compare_lists=partial(_list_gain, found), halve=partial(_halve, inputs, found),
            check_runner_up=partial(_runner_up, found),
            pinned=pinned, fit_pinned=partial(_pinned_candidate, found), seed=SEED,
            run_folder=saved.run_folder, input_fingerprint=found.design(),
            checkpoint_scope=_checkpoint_scope_of(found), model_inputs=found.model_inputs,
            neighbour_lists=partial(_neighbour_lists_of, found),
            distinct_lists=found.distinct_lists, keep_stages=found.stages.extend,
            family_fits=partial(_family_fits, found),
            compare_family=partial(_family_gain, found),
            budget_minutes=search.budget_minutes_of(inputs.run_file["suite"]["budget"]))
    found.path_losses[:0] = search.stage_fit_losses(found.rows.target_type, stages,
                                                    found.distinct_lists)
    past_budget = None
    for given in caught:
        if isinstance(given.message, SkippedFitWarning):
            found.skipped.append(str(given.message))
            continue
        warnings.warn_explicit(given.message, given.category, given.filename, given.lineno)
        if _PAST_BUDGET in str(given.message):
            past_budget = str(given.message)
    return stages, candidates, past_budget


def _checkpoint_scope_of(found: _SearchRows) -> str:
    """The name of the search's Checkpoints: the Target's, each cycle after the first with its
    own, so none replaces an earlier cycle's."""
    if found.cycle == 1:
        return found.rows.target
    return f"{found.rows.target} cycle {found.cycle}"


# The past-budget warning's sentences after its first, which tell it apart: taken from
# `search.past_budget_warning` itself, so its wording is written in one place.
_PAST_BUDGET = search.past_budget_warning(0.0, 1.0).partition(". ")[2]


def _search_path_artifacts(cycles: list[_SearchCycle], *, tried_lists: bool
                           ) -> list[ArtifactData]:
    """The search's path for its Report: its stages (`_search_stages_table`), the halving's
    rounds (`_search_rungs_table`), the best Validation score so far by fits spent
    (`_search_path_table`), and how many candidates the halving tried, with the past-budget
    warning or None, any fits the search skipped, `memory_limit`'s sentence where the limit
    left settings out, what to know of how the screens ran, the reason for each comparison of
    Predictor lists the search made, the lists kNN compared by its own scores and the reason
    for its choice, and, where a stand-in `tried_lists`, why the search lacked the others
    (SEARCH_PROFILE). The stages and the halving's rounds are the last of the search's
    `cycles`; the scores by fits spent, the candidates and the skipped fits are all of them,
    their count under "cycles" where there are several."""
    found, stages = cycles[-1].found, cycles[-1].stages
    target = found.rows.target
    # Only the first round a model enters can introduce candidates.
    entered = chain.from_iterable(cycle.found.entered.values() for cycle in cycles)
    tried = sum(max(rounds.values()) for rounds in entered)
    past_budget = [cycle.past_budget if len(cycles) == 1 else
                   f"Cycle {number}: {cycle.past_budget}"
                   for number, cycle in enumerate(cycles, start=1)
                   if cycle.past_budget is not None]
    profile = {"candidates": tried, "past_budget": " ".join(past_budget) or None}
    skipped = found.skipped
    if len(cycles) > 1:
        profile["cycles"] = len(cycles)
        skipped = list(dict.fromkeys(chain.from_iterable(cycle.found.skipped
                                                         for cycle in cycles)))
    if skipped:
        profile["skipped"] = skipped
    if found.memory_notes:
        profile["memory_limit"] = found.memory_notes[0]
    if found.screen_notes:
        profile["screens"] = found.screen_notes
    reasons = _comparison_reasons_of(stages)
    if reasons:
        profile["comparisons"] = list(reasons.values())
    for stage in stages:
        if stage.stage == search.NEIGHBOUR_STAGE:
            profile[NEIGHBOUR_LISTS] = stage.options
            if search.NEIGHBOUR_MODEL in reasons:
                profile[NEIGHBOUR_REASON] = reasons[search.NEIGHBOUR_MODEL]
    if tried_lists and found.missing_lists:
        profile[MISSING_LISTS] = found.missing_lists
    return [
        _search_stages_table(found, stages),
        _search_rungs_table(target, found.entered),
        _search_path_table(target, list(chain.from_iterable(cycle.found.path_losses
                                                            for cycle in cycles))),
        ArtifactData(id=artifact_id_of(SEARCH_PROFILE, target), kind="test result",
                     title=f"The search of {target}",
                     caption="How many candidates the halving tried, and the warning where the "
                             "search went past its budget.",
                     n=len(found.validation), data=profile)]


def _search_stages_table(found: _SearchRows, stages: list[SearchStageResult]) -> ArtifactData:
    """Each option of the `stages`, kNN's own last, with each stand-in's Validation score and
    interval, whether the stand-in chose it, and, for a Predictor list, the Predictors it has
    that stand-in read, their count, whether its choices leave the rote features out of them,
    how many components kNN's reduced list reads them through, and its other names, a list the
    same as an earlier one having no row of its own (SEARCH_STAGES). The Families' choices read
    these fits and the plain ones, so they have no rows; the leaderboard names them."""
    target = found.rows.target
    trials = []
    for stage, choices_so_far in _stages_with_choices(found, stages):
        if stage.stage == search.FAMILY_STAGE:
            continue
        for trial in stage.trials:
            other_names, listed, count, components, left_out = [], [], None, None, False
            if stage.stage in (search.PREDICTORS_STAGE, search.NEIGHBOUR_STAGE):
                choices = choices_so_far.get(trial.stand_in, {})
                names_by_list = found.names_by_list(choices)
                if trial.option not in [*names_by_list, search.REDUCED_LIST]:
                    continue
                other_names = names_by_list.get(trial.option, [])
                choices = choices | {search.PREDICTORS_STAGE: trial.option}
                listed = found.listed(choices)
                count = len(listed)
                left_out = bool(found.features) and choices.get("rote_features") == "off"
                if trial.option == search.REDUCED_LIST:
                    components = _component_count_of(found, choices)
            low, high = trial.validation_interval
            trials.append({"stage": stage.stage, "option": trial.option,
                           "stand_in": trial.stand_in,
                           "validation_score": trial.validation_score,
                           "validation_low": low, "validation_high": high,
                           "chosen": stage.choices.get(trial.stand_in) == trial.option,
                           "predictor_count": count,
                           "predictors": ", ".join(listed),
                           "rote_features_left_out": left_out, "components": components,
                           "same_list_as": ", ".join(other_names)})
    table = pd.DataFrame(trials, columns=["stage", "option", "stand_in", "validation_score",
                                          "validation_low", "validation_high", "chosen",
                                          "predictor_count", "predictors",
                                          "rote_features_left_out", "components",
                                          "same_list_as"])
    return _table_artifact(
        artifact_id_of(SEARCH_STAGES, target), f"The search's stages for {target}", table,
        _search_stages_caption(found, stages, table))


def _stages_with_choices(found: _SearchRows, stages: list[SearchStageResult]
                         ) -> Iterator[tuple[SearchStageResult, dict[str, dict[str, str]]]]:
    """Each of `stages` with the choices each stand-in, and kNN, had made before it."""
    choices_so_far: dict[str, dict[str, str]] = {}
    for stage in stages:
        if stage.stage == search.NEIGHBOUR_STAGE:
            # kNN starts from its stand-in's choices.
            stand_in = search.stand_in_of(model_row(search.NEIGHBOUR_MODEL).family,
                                          found.rows.target_type)
            choices_so_far[search.NEIGHBOUR_MODEL] = choices_so_far.get(stand_in, {})
        yield stage, choices_so_far
        for stand_in, option in stage.choices.items():
            choices_so_far.setdefault(stand_in, {})[stage.stage] = option


def _component_count_of(found: _SearchRows, choices: dict[str, str]) -> int | None:
    """How many principal components kNN's reduced list had in its stage fit at `choices`. A
    stage read back from its Checkpoint keeps no fit, so only then is it made again."""
    settings = _stand_in_settings(search.NEIGHBOUR_MODEL)
    training = search.stage_rows_of(found.training, SEED)
    key = _fit_key(found, search.NEIGHBOUR_MODEL, choices, settings, training,
                   found.validation)
    if key in found.component_counts:
        return found.component_counts[key]
    fit, _ = _fitted_choice(found, search.NEIGHBOUR_MODEL, "search", choices, settings,
                            training)
    return None if fit is None else fit.neighbour_space.kept_components


def _search_stages_caption(found: _SearchRows, stages: list[SearchStageResult],
                           table: pd.DataFrame) -> str:
    """The caption of the `table` of the search's `stages`, saying only what it holds."""
    caption = ("Each option of each stage, the Validation score each stand-in model had with "
               "it and its interval (smaller is better), and the option each stand-in chose, "
               "frozen for the stages after it.")
    stand_in_stages = [stage for stage in stages if stage.stage != search.NEIGHBOUR_STAGE]
    stand_in_losses = search.stage_fit_losses(found.rows.target_type, stand_in_stages,
                                              found.distinct_lists)
    if None in stand_in_losses:
        caption = ("Each option a stand-in model could score, its Validation score and "
                   "interval (smaller is better), and the option it chose for later stages.")
    if any(stage.comparisons for stage in stages):
        caption = f"{caption} {search.PREDICTOR_LIST_RULE}"
    if table["predictor_count"].notna().any():
        if not found.lists.keys().isdisjoint(SCREEN_LISTS):
            caption = f"{caption} {SCREENS_CHANGE}"
        caption = (f"{caption} predictor_count is how many Predictors the model reads "
                   "from the list, and predictors names them.")
    if table["rote_features_left_out"].any():
        caption = (f"{caption} rote_features_left_out marks each list that leaves out the rote "
                   "features (Predictors made from a column, such as a category's frequency), "
                   "since the model's choice at that stage turned them off.")
    if table["components"].notna().any():
        caption = (f"{caption} components is how many principal components the reduced list "
                   "reads its Predictors through.")
    if table["same_list_as"].ne("").any():
        caption = (f"{caption} Where several lists give a model the same Predictors, it is "
                   "fitted on them once: same_list_as gives the list's other names.")
    if table["stage"].eq(search.NEIGHBOUR_STAGE).any():
        caption = (f"{caption} The stage {search.NEIGHBOUR_STAGE} is k-nearest neighbours' own "
                   "comparison of Predictor lists, by its own scores.")
    return caption


def _search_rungs_table(target: str, entered: dict[str, Counter[int]]) -> ArtifactData:
    """How many of each model's halving candidates entered each round and how many went on
    (SEARCH_RUNGS)."""
    rungs = []
    for model, rounds in entered.items():
        rungs += [{"model": model, "rung": rung, "entered": count, "went_on": rounds[rung + 1]}
                  for rung, count in rounds.items()]
    return _table_artifact(
        artifact_id_of(SEARCH_RUNGS, target), f"The halving's rounds for {target}",
        pd.DataFrame(rungs, columns=["model", "rung", "entered", "went_on"]),
        "How many of each model's candidates entered each round of successive halving, and how "
        "many went on to the next.")


def _search_path_table(target: str, losses: list[float | None]) -> ArtifactData:
    """The best of `losses` so far at each count of fits spent where it improved, and at the
    last (SEARCH_PATH)."""
    path = []
    for spent, loss in enumerate(losses, start=1):
        if loss is not None and (not path or loss < path[-1]["best_validation_score"]):
            path.append({"fits_spent": spent, "best_validation_score": loss})
    if path and path[-1]["fits_spent"] < len(losses):
        path.append({"fits_spent": len(losses),
                     "best_validation_score": path[-1]["best_validation_score"]})
    return _table_artifact(
        artifact_id_of(SEARCH_PATH, target),
        f"The search's best Validation score so far for {target}",
        pd.DataFrame(path, columns=["fits_spent", "best_validation_score"]),
        "The best Validation score the stages and the halving had found after each count of "
        "fits, where it improved and at the last fit.")


def _plain_choices_of(rows: ModelRows, setup: dict[str, object]) -> dict[str, str]:
    """The plain fit's choice at each stage of the search, as the stage's options name it
    where one does: its fills, its rote features, no interactions beyond those accepted, every
    Predictor offered, and no class balance."""
    fills = sorted(set(setup["fills"].values())) or ["none"]
    choices = {"missing_values": fills[0] if len(fills) == 1 else "per column",
               "rote_features": "on" if setup["features"] else "off",
               "interactions": "0", "predictors": "full", CLASS_BALANCE: "none"}
    return {stage: choices[stage] for stage in search.stage_options_of(rows.target_type)}


def _plain_list_of(set_name: str) -> str:
    """The Predictor list a plain fit's `set_name` is, as the search's stage names it."""
    return "pruned" if set_name == "pruned" else "full"


def _plain_interactions_of(fit: FittedModel, setup: dict[str, object]) -> str:
    """How many interactions a plain fit reads: those accepted, on the list with them."""
    if fit.predictor_set != WITH_INTERACTIONS:
        return "0"
    return str(len(setup.get("interaction_names", [])))


def _search_rows_of(inputs: StepInputs, rows: ModelRows, setup: dict[str, object],
                    proposals: list[Proposal], columns: dict[str, pd.Series],
                    plain: dict[str, str], *, listed_by_pins: list[str | None] | None
                    ) -> tuple[_SearchRows, list[str]]:
    """What the search reads for the Target of `rows`: the interactions the screen kept that
    no Decision rejected (accepted ones too), each added to the rows as a Predictor, and each
    stage's options; with a warning for each pinned choice it can't fit. Every Predictor
    screen runs, or, where every model is pinned and so no stage tries their lists, only those
    among `listed_by_pins`, the lists the pins name."""
    decisions = inputs.run_file["decisions"]
    items = []
    for proposal in proposals:
        decision = decision_in(decisions, proposal.id)
        if proposal.id.startswith("interaction:") and (decision is None or stands(decision)):
            items.append(saved_interaction_of(asdict(proposal)))
    rows, interactions, kept = with_interaction_columns(rows, columns, items)
    sources = {}
    for names, item in zip(interactions, kept, strict=True):
        sources.update(dict.fromkeys(names, list(item["columns"])))
    setup["search"]["interactions"] = kept
    if sources:
        setup["search"]["interaction_sources"] = sources
    features = frozenset(_saved_feature_names(setup["features"]))
    lists = _predictor_lists_of(rows)
    screens_to_run = set(SCREEN_LISTS)
    if listed_by_pins is not None:
        screens_to_run.intersection_update(listed_by_pins)
    screened, screen_notes = {}, []
    if screens_to_run:
        screened, screen_notes = _screen_lists_of(inputs, rows, screens_to_run)
        lists |= {name: list(screen.pruned) for name, screen in screened.items()
                  if screen.pruned}
    options = _list_options_of(lists, features, interactions)
    if CLASS_BALANCE in plain and _has_rare_class(rows):
        options[CLASS_BALANCE] = ["none", *(method for method in OVERSAMPLING
                                            if method in inputs.run_file["suite"]["add"])]
    missing_lists = _missing_lists_of(inputs, rows, lists, screens_to_run)
    if any(choices.get("predictors") == search.PINNED_LIST
           for choices in inputs.run_file["suite"]["pin"].values()):
        blanket, why = _blanket_list_of(inputs, rows)
        if blanket:
            lists[search.PINNED_LIST] = blanket
        else:
            missing_lists[search.PINNED_LIST] = why
    # A pin may name a list by any of its names.
    pinnable = options | {search.PREDICTORS_STAGE: list(lists)}
    options = {stage: listed for stage, listed in options.items() if len(listed) > 1}
    found = _SearchRows(
        rows=rows, plain=plain, options=options, lines=_search_lines_of(rows.target, options),
        screened=screened, interaction_sources=sources,
        features=features, interactions=interactions, lists=lists,
        missing_lists=missing_lists,
        screen_notes=screen_notes, pin={},
        training=np.flatnonzero(rows.part == PARTS.index(TRAINING)),
        validation=np.flatnonzero(rows.part == PARTS.index(VALIDATION)))
    pin, warnings = _pinned_choices_of(found, inputs.run_file["suite"]["pin"], pinnable)
    return replace(found, pin=pin), warnings


def _list_options_of(lists: dict[str, list[str]], features: frozenset[str],
                     interactions: list[list[str]]) -> dict[str, list[str]]:
    """The options of each stage that chooses Predictors, from the `lists` it has, the rote
    `features` among them and the `interactions`."""
    offered = set(lists[search.EVERY_PREDICTOR])
    # Rote features "off" is offered where a Predictor is left without them.
    has_both = bool(offered & features) and bool(offered - features)
    return {"rote_features": ["off", "on"] if has_both else [],
            "interactions": interaction_options_of(len(interactions)),
            search.PREDICTORS_STAGE: list(_with_duplicates_grouped(lists))}


def _search_lines_of(target: str, options: dict[str, list[str]]) -> _SearchLines:
    """The lines of a search of `target` that tries the stages in `options`."""
    parts = [*(stage for stage in search.STAGES if stage in options), HALVING_PART]
    return _SearchLines(target=target, parts=parts)


def _predictor_lists_of(rows: ModelRows) -> dict[str, list[str]]:
    """The Predictor lists the search has without a screen, by name: every Predictor offered,
    those the pruning Decisions keep, where they drop any, and those elastic net keeps, where
    it keeps any."""
    lists = {search.EVERY_PREDICTOR: rows.predictor_sets["full"],
             "pruned": rows.predictor_sets.get("pruned", []),
             "elastic_net": _elastic_net_list_of(rows)}
    return {name: listed for name, listed in lists.items() if listed}


def _missing_lists_of(inputs: StepInputs, rows: ModelRows, lists: dict[str, list[str]],
                      screens_run: set[str]) -> dict[str, str]:
    """Why each Predictor list that isn't among `lists` isn't, by its name, as a sentence: of
    the screens, only those among `screens_run`."""
    missing = {
        "pruned": "pruned isn't tried: no accepted pruning Decision drops a Predictor.",
        "elastic_net": "elastic_net has no list: the elastic net kept no Predictors or "
                       "couldn't be fitted."}
    if rows.target_type not in NUMBER_TYPES:
        missing["elastic_net"] = ("elastic_net didn't run: an elastic net fits only a number "
                                  "Target here.")
    missing |= {name: f"{name} kept no Predictors." for name in SCREEN_LISTS
                if name in screens_run}
    if "grid" in missing and _grid_ranking_of(inputs, rows.target) is None:
        missing["grid"] = ("grid didn't run: this run holds no one-Predictor tests of the "
                           "Target from the test grid.")
    return {name: why for name, why in missing.items() if name not in lists}


def _blanket_list_of(inputs: StepInputs, rows: ModelRows) -> tuple[list[str], str]:
    """The Predictors offered that are in the Markov blanket the Run plan found on Training
    for the Target of `rows`, and, where there are none, why, as a sentence."""
    planned = inputs.earlier.get(RUN_PLAN_STEP)
    source = None
    if planned is not None:
        source = artifact_of(planned, artifact_id_of(BLANKET_SOURCE, rows.target),
                             missing_ok=True)
    if source is None:
        return [], "This run's Run plan holds no Markov blanket for the Target."
    if source.data["why_not_searched"]:
        return [], source.data["why_not_searched"]
    found = set(source.data["selected_predictors"])
    return ([name for name in rows.predictor_sets["full"] if name in found],
            "The Target's Markov blanket holds none of the Predictors offered.")


def _screen_lists_of(inputs: StepInputs, rows: ModelRows, screens_to_run: set[str]
                     ) -> tuple[dict[str, screens.Screen], list[str]]:
    """What each Predictor screen among `screens_to_run` found, by its name (its `pruned` is
    the search's list), and what to know of how stability selection ran: the sample it read,
    and its fits that didn't converge."""
    found = {}
    ranking = _grid_ranking_of(inputs, rows.target)
    if "grid" in screens_to_run and ranking is not None:
        found["grid"] = screens.grid(rows, ranking)
    if "mutual_information" in screens_to_run:
        found["mutual_information"] = screens.mutual_information(rows)
    if "relief" in screens_to_run:
        found["relief"] = screens.relief(rows)
    notes = []
    if "stability" in screens_to_run:
        found["stability"] = screens.stability(rows)
        notes = _stability_notes_of(rows, found["stability"])
    return found, notes


def _stability_notes_of(rows: ModelRows, stability: screens.Screen) -> list[str]:
    """What to know of how stability selection ran: the sample it read, where it read one,
    and its fits that didn't converge, where any didn't."""
    notes = []
    training_rows = int((rows.part == PARTS.index(TRAINING)).sum())
    if training_rows > screens.STABILITY_ROWS:
        notes.append(f"Stability selection read a random sample of "
                     f"{number_text(screens.STABILITY_ROWS)} of the "
                     f"{number_text(training_rows)} Training rows (seed {rows.seed}).")
    if stability.unconverged_fits:
        notes.append("Stability selection's fits that reached their limit of "
                     f"{number_text(screens.MOST_ITERATIONS)} iterations before they "
                     f"converged: {number_text(stability.unconverged_fits)}. Their choices "
                     "of Predictors count as they stood, so what it kept, or that it kept "
                     "nothing, is less certain.")
    return notes


def _grid_ranking_of(inputs: StepInputs, target: str) -> pd.DataFrame | None:
    """The test grid's adjusted p-value for each Predictor of `target`, those a declared
    hypothesis names from their own table; None where the grid's result isn't there."""
    tested = inputs.earlier.get(GRID_STEP)
    if tested is None:
        return None
    ranked_id = artifact_id_of("table:tests-ranked", target)
    tables = [artifact_of(tested, table_id, missing_ok=True)
              for table_id in (ranked_id, artifact_id_of(ranked_id, "declared"))]
    rankings = [table.data[["predictor", "adjusted p-value"]] for table in tables
                if table is not None]
    if not rankings:
        return None
    return pd.concat(rankings, ignore_index=True)


def _neighbour_lists_of(found: _SearchRows, choices: dict[str, str]) -> list[str]:
    """The Predictor lists kNN compares by its own scores at its stage `choices`: every
    Predictor, each other list the predictors stage offers that reads different ones, and,
    where the full design is wide, that design's principal components. A design too wide to
    reduce keeps the others, which `found.skipped` says."""
    lists = {}
    for option in dict.fromkeys([search.EVERY_PREDICTOR,
                                 *found.options.get(search.PREDICTORS_STAGE, [])]):
        listed = found.listed(choices | {search.PREDICTORS_STAGE: option})
        if listed not in lists.values():
            lists[option] = listed
    refusal = _reduced_refusal_of(found, choices)
    if refusal is None:
        return [*lists, search.REDUCED_LIST]
    if refusal.is_too_wide:
        found.skipped.append(
            "The search didn't try k-nearest neighbours' reduced list, its principal "
            f"components. {refusal.reason} The model is still fitted on its other Predictor "
            "lists.")
    return list(lists)


def _elastic_net_list_of(rows: ModelRows) -> list[str]:
    """The Predictors elastic net keeps from every one offered, those with a term it doesn't
    set to 0; none where it doesn't fit this Target or keeps none."""
    if rows.target_type not in NUMBER_TYPES:
        return []
    fit, _ = fit_with_warnings(model_row("elastic_net"), rows, "full")
    if fit is None:
        return []
    table = fit.coefficients
    kept = set(table.loc[(table["term"] != "constant") & (table["coefficient"] != 0), "term"])
    # A category's terms are named "<column>=<level>".
    kept |= {term.partition("=")[0] for term in kept}
    return [name for name in rows.predictor_sets["full"] if name in kept]


def _has_rare_class(rows: ModelRows) -> bool:
    """Whether the Training part's smallest class is under `augmentation.RARE_CLASS_SHARE` of
    its rows."""
    training = rows.values[rows.part == PARTS.index(TRAINING)]
    counts = np.bincount(training.astype(int), minlength=len(rows.classes))
    return has_rare_class(counts)


def _pinned_choices_of(found: _SearchRows, pin: dict[str, dict[str, object]],
                       options: dict[str, list[str]]
                       ) -> tuple[dict[str, dict[str, str]], list[str]]:
    """Each pinned model's choices by the stage each `suite.pin` key names, and a warning for
    each pinned choice this search can't fit, which leaves the plain fit's: one outside the
    stage's `options` here, a Predictor list the search has none of or kNN can't reduce, with
    why, or a reduction or encoding, which no stage fits yet."""
    pins = {}
    warnings = []
    plain = found.plain
    for model, choices in pin.items():
        pins[model] = {}
        for key, value in choices.items():
            stage = PINNED_STAGES.get(key)
            if stage in plain and str(value) in {plain[stage], *options.get(stage, [])}:
                pins[model][stage] = str(value)
        # The rest come second: whether kNN has a reduced list depends on its other choices.
        for key, value in choices.items():
            stage = PINNED_STAGES.get(key)
            if stage in pins[model]:
                continue
            why = _missing_reason_of(found, stage, value, pins[model])
            if value == search.REDUCED_LIST and not why:
                pins[model][stage] = value
            elif str(value) != "none":
                warning = (f"{model_row(model).title} is pinned to {value} at "
                           f"{(stage or key).replace('_', ' ')}, which this run's search "
                           "can't fit, so it keeps the plain fit's choice there.")
                warnings.append(f"{warning} {why}".rstrip())
    return pins, warnings


def _missing_reason_of(found: _SearchRows, stage: str | None, value: object,
                       choices: dict[str, str]) -> str:
    """Why the search has no Predictor list `value` for a model pinned to it and to its other
    stage `choices`, as a sentence; "" where it has one or `stage` picks no list."""
    if stage != search.PREDICTORS_STAGE:
        return ""
    if value == search.REDUCED_LIST:
        refusal = _reduced_refusal_of(found, choices)
        return "" if refusal is None else refusal.reason
    return found.missing_lists.get(value, "")


@dataclass(frozen=True, kw_only=True)
class _ReducedRefusal:
    """Why kNN has no reduced list: the `reason`, as a sentence, and whether its design
    `is_too_wide` to reduce, not too narrow to need it."""

    reason: str
    is_too_wide: bool


def _reduced_refusal_of(found: _SearchRows, choices: dict[str, str]) -> _ReducedRefusal | None:
    """Why kNN has no reduced list at its other stage `choices`, or None where it has one."""
    listed = found.listed(choices | {search.PREDICTORS_STAGE: search.REDUCED_LIST})
    columns = len(_terms_of(found.rows, listed)) - 1
    if columns <= NEIGHBOUR_COLUMNS_AS_IS:
        return _ReducedRefusal(is_too_wide=False, reason=(
            f"Its Predictors make {number_text(columns)} columns here, and "
            f"{NEIGHBOUR_COLUMNS_AS_IS} or fewer are read as they are, not reduced."))
    if exceeds_neighbour_memory(columns):
        return _ReducedRefusal(is_too_wide=True, reason=(
            f"Working out the principal components of its {number_text(columns)} columns "
            "would pass the fit memory limit."))
    return None


def _fitted_choice(found: _SearchRows, model: str, set_name: str, choices: dict[str, str],
                   settings: dict[str, object], training: np.ndarray
                   ) -> tuple[FittedModel | None, list[str]]:
    """`model` fitted with stage `choices` and its `settings` on the Training rows at
    `training`, its list named `set_name`; None, with the reason, where it can't be."""
    rows = replace(found.rows, reduce_neighbours=search.reads_reduced(choices))
    return fitted_on_list(rows, model, set_name, found.listed(choices),
                          (found.plain | choices).get(CLASS_BALANCE, "none"), settings,
                          training)


def _validation_keys(rows: ModelRows, positions: np.ndarray, fits: list[FittedModel]
                     ) -> Callable[[np.ndarray], dict[str, np.ndarray]] | ScoreRefusal:
    """Each of `fits`' leading ranking key (smaller better, as the leaderboards rank) on the
    rows at `positions`, by its place, as one function of a batch of Unit resamples."""
    actual = rows.values[positions]
    units = positions if rows.units is None else rows.units[positions]
    weights = None if rows.weights is None else rows.weights[positions]
    statistics = []
    for fit in fits:
        predicted = predictions_of(fit, rows, positions)
        refusal = chance_refusal_of(rows.target_type, predicted)
        if refusal is not None:
            return refusal
        statistics.append(prediction_ranking_of(actual, predicted, units,
                                                rows.target_type, weights))

    def keys(counts: np.ndarray) -> dict[str, np.ndarray]:
        return {str(place): ranking_keys_of(each(counts), rows.target_type)[:, 0]
                for place, each in enumerate(statistics)}
    return keys


def _loss_of(rows: ModelRows, positions: np.ndarray, fits: list[FittedModel], *,
             draws: list[np.ndarray] | None = None
             ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """The leading ranking key of `fits[0]` on the rows at `positions`, or, given two fits,
    the first's less the second's (above 0 where the second is better), each with its
    interval resampling whole Units. Missing chances give a ScoreRefusal, a nonfinite
    score or interval gives None. `draws`, where given, gains the loss on each batch of
    resamples, the same resamples for every fit scored on the same rows."""
    keys = _validation_keys(rows, positions, fits)
    if isinstance(keys, ScoreRefusal):
        return keys

    def loss(counts: np.ndarray) -> dict[str, np.ndarray]:
        measured = keys(counts)
        if len(fits) == 1:
            return {"loss": measured["0"]}
        return {"loss": measured["0"] - measured["1"]}

    def keep_draws(measured: dict[str, np.ndarray]) -> None:
        draws.append(measured["loss"])

    units = positions if rows.units is None else rows.units[positions]
    point = _loss_on_every_unit(rows, positions, loss, "loss")
    observe = None if draws is None else keep_draws
    low, high = intervals.unit_resampled_intervals_of(loss, units, SEED, rows.level,
                                                      observe=observe)["loss"]
    if not all(np.isfinite([point, low, high])):
        return None
    return point, (low, high)


def _loss_on_every_unit(rows: ModelRows, positions: np.ndarray,
                        keys: Callable[[np.ndarray], dict[str, np.ndarray]], name: str = "0"
                        ) -> float:
    """The key `name` of `keys` on the rows at `positions`, every Unit counted once."""
    units = positions if rows.units is None else rows.units[positions]
    every_unit = np.ones((1, len(np.unique(units))), dtype=np.int32)
    return float(keys(every_unit)[name][0])


def _stage_loss(found: _SearchRows, stage: str, stand_in: str, choices: dict[str, str],
                settings: dict[str, int], training: np.ndarray, validation: np.ndarray
                ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """A stand-in's Validation loss at one option of a stage, or kNN's with one of its own
    lists (`search.run_search`'s `fit_stage`), its settings the search's stand-in's where they
    are this model's."""
    keep = None
    # The class balance stage comes after the stand-ins' comparison of Predictor lists.
    if stage != CLASS_BALANCE:
        every_predictor = choices | {search.PREDICTORS_STAGE: search.EVERY_PREDICTOR}
        keep = partial(_keep_to_compare, found, stand_in,
                       _fit_key(found, stand_in, every_predictor,
                                _stand_in_settings(stand_in), training, validation))
    return found.lines.fitted(stage, partial(
        _score_on_validation, found, stand_in, choices, _stand_in_settings(stand_in), training,
        validation, keep=keep))


def _stand_in_settings(stand_in: str) -> dict[str, int]:
    """A stand-in's settings by this step's names, the tree stand-in's its own."""
    if stand_in == search.TREE_STAND_IN:
        return dict(search.TREE_STAND_IN_SETTINGS)
    return {}


def _keep_to_compare(found: _SearchRows, stand_in: str, full_key: tuple[object, ...],
                     key: tuple[object, ...], fit: FittedModel) -> None:
    """Keep the stage fit `fit`, told apart by `key`, where the stand-in's comparison of
    Predictor lists may read it: the one on every Predictor at its choices so far
    (`full_key`) and the best of the others. The best of a stage is the next stage's fit at
    the choices so far, so the comparison needs no fit of its own. A kNN fit's count of
    components is kept too, for the stages table (`_component_count_of`)."""
    if fit.neighbour_space is not None:
        found.component_counts[key] = fit.neighbour_space.kept_components
    loss = found.losses[key]
    if not isinstance(loss, tuple):
        return
    scored_fits = {**found.fits_to_compare.get(stand_in, {}), key: (loss[0], fit)}
    other_keys = [fit_key for fit_key in scored_fits if fit_key != full_key]
    best_key = min(other_keys, key=lambda fit_key: scored_fits[fit_key][0], default=None)
    found.fits_to_compare[stand_in] = {
        fit_key: scored_fit for fit_key, scored_fit in scored_fits.items()
        if fit_key in (full_key, best_key)}


def _list_gain(found: _SearchRows, stand_in: str, current: dict[str, str],
               alternative: dict[str, str], _settings: dict[str, int], training: np.ndarray,
               validation: np.ndarray
               ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """How much a stand-in's `alternative` choices lower its Validation loss from its
    `current` ones, with the paired interval (`search.run_search`'s `compare_lists`). It reads
    the stage's own fits (`_held_stage_fit`)."""
    def fits_on_both() -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
        fits = [_held_stage_fit(found, stand_in, choices, training, validation)
                for choices in (current, alternative)]
        return None if None in fits else _loss_of(found.rows, validation, fits)
    return found.lines.fitted(search.list_stage_of(stand_in), fits_on_both)


def _held_stage_fit(found: _SearchRows, stand_in: str, choices: dict[str, str],
                    training: np.ndarray, validation: np.ndarray) -> FittedModel | None:
    """A stand-in's stage fit at `choices`, fitted again only where a stopped search no longer
    holds it; None where it can't be."""
    key = _fit_key(found, stand_in, choices, _stand_in_settings(stand_in), training, validation)
    scored_fits = found.fits_to_compare.get(stand_in, {})
    if key in scored_fits:
        return scored_fits[key][1]
    if key in found.plain_fits:
        return found.plain_fits[key]
    fit, _ = _fitted_choice(found, stand_in, "search", choices, _stand_in_settings(stand_in),
                            training)
    return fit


def _plain_trials_of(found: _SearchRows, models: Iterable[str]
                     ) -> list[tuple[StageTrial, FittedModel]]:
    """Each scored plain fit of `models` on a list the search still has, as a trial of that
    list, beside the fit: a later cycle's shorter lists leave out the fits on the longer."""
    trials = []
    for key, fit in found.plain_fits.items():
        loss = found.losses.get(key)
        if (fit.row in models and isinstance(loss, tuple) and fit.predictor_set in found.lists
                and found.listed({search.PREDICTORS_STAGE: fit.predictor_set})
                == list(fit.predictors)):
            trials.append((StageTrial(option=fit.predictor_set, stand_in=fit.row,
                                      validation_score=loss[0], validation_interval=loss[1]),
                           fit))
    return trials


def _family_fits(found: _SearchRows, _family: str, choices: dict[str, dict[str, str]]
                 ) -> list[StageTrial]:
    """The scored fits already made of a Family's models, those of `choices`, on each Predictor
    list (`search.run_search`'s `family_fits`): their plain fits, and the predictors stage's of
    one that is a stand-in."""
    trials = [trial for trial, _ in _plain_trials_of(found, choices)]
    for stage in found.stages:
        if stage.stage == search.PREDICTORS_STAGE:
            trials += [trial for trial in stage.trials if trial.stand_in in choices]
    # A stand-in's plain fit can be its stage fit too.
    return list(dict.fromkeys(trials))


def _choices_before_lists(stages: list[SearchStageResult], stand_in: str) -> dict[str, str]:
    """What `stand_in` had chosen when the predictors stage began."""
    choices = {}
    for stage in stages:
        if stage.stage == search.PREDICTORS_STAGE:
            break
        if stand_in in stage.choices:
            choices[stage.stage] = stage.choices[stand_in]
    return choices


def _family_gain(found: _SearchRows, _family: str, full: StageTrial, alternative: StageTrial
                 ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """How much a Family's best fit on another list, `alternative`, lowers the Validation loss
    from its best on every Predictor, `full`, with the paired interval (`search.run_search`'s
    `compare_family`)."""
    plain_fits = dict(_plain_trials_of(found, [full.stand_in, alternative.stand_in]))
    fits = []
    for trial in (full, alternative):
        if trial in plain_fits:
            fits.append(plain_fits[trial])
            continue
        choices = _choices_before_lists(found.stages, trial.stand_in)
        choices[search.PREDICTORS_STAGE] = trial.option
        fits.append(_held_stage_fit(found, trial.stand_in, choices,
                                    search.stage_rows_of(found.training, SEED),
                                    found.validation))
    return None if None in fits else _loss_of(found.rows, found.validation, fits)


def _halve(inputs: StepInputs, found: _SearchRows,
           choices: dict[str, dict[str, str]]) -> list[SearchCandidate]:
    """Successive halving over the settings of each model the stages gave `choices`, as many
    as the `suite.budget` buys (`_candidates_bought`). The kernel SVM's settings stay
    within the memory limit, and `found.memory_notes` says what that left out. kNN is checked
    first (`_neighbour_check_of`), and one refused is never tried. Counts every
    attempt for the path and returns eligible scores."""
    found.fits_to_compare.clear()
    models = {model: model_row(model).family for model in choices}
    candidates = _candidates_bought(found, inputs.run_file["suite"]["budget"], len(models))
    first = min(len(found.training), RUNG_TRAINING_ROWS[0])
    ranges = {}
    defaults = {}
    samples = None
    fit_memory = None
    if KERNEL_SVM in models:
        balance = (found.plain | choices[KERNEL_SVM]).get(CLASS_BALANCE, "none")
        fit_memory = partial(_kernel_memory, found,
                             found.balanced_rows(found.training, balance))
    if KERNEL_SVM in models and found.rows.target_type in CHANCE_TYPES:
        columns, rows = (SETTINGS[KERNEL_SVM][name] for name in ("components", "rows"))
        sample_rows, samples = _kernel_rounds(found, balance)
        cap = kernel_column_cap(sample_rows)
        if cap < columns.high:
            # The cap binds only below 6,000 Training rows. Even the smallest rows setting
            # reads them all, so only the columns are drawn.
            ranges[KERNEL_SVM] = {"components": (columns.low, cap),
                                  "rows": (rows.default, rows.default)}
            # A mixed search reserves the other models' turns at the original prices.
            if len(models) == 1:
                first = sample_rows
                defaults[KERNEL_SVM] = {"components": min(columns.default, cap)}
    default_costs = {model: _fit_cost(found, model, defaults.get(model, {}), first).operations
                     for model in models}

    def default_fits(model: str, settings: dict[str, int | float | str]) -> float:
        """A candidate's stated cost counted in fits of its model at its defaults, so a
        setting that costs more buys fewer candidates."""
        return _fit_cost(found, model, settings, first).operations / default_costs[model]
    memory_limited = set()
    planned = candidates_of(models, choices, fit_cost=default_fits, allowance=candidates,
                            seed=SEED, setting_ranges=ranges, fit_memory=fit_memory,
                            memory_limited=memory_limited)
    if KERNEL_SVM in memory_limited:
        found.memory_notes.append(_memory_limit_sentence(fit_memory, planned))
    if search.NEIGHBOUR_MODEL in choices:
        # Dropped after the draw, so every other model's candidates are as they were.
        planned = _without_refused_neighbours(inputs, found, choices, planned)
    # Every planned candidate may reach every round: the allowance the rounds spend within.
    most = sum(_fit_cost(found, candidate.model, candidate.settings,
                         len(found.training)).operations for candidate in planned)
    with found.lines.halving():
        return run_halving(
            planned, found.training, found.validation,
            fit=partial(_settings_loss, found), fit_cost=partial(_rung_operations, found),
            allowance=most * len(RUNG_TRAINING_ROWS), units=found.rows.units, seed=SEED,
            entered=found.entered, samples=samples)


def _without_refused_neighbours(inputs: StepInputs, found: _SearchRows,
                                choices: dict[str, dict[str, str]],
                                planned: list[HalvingCandidate]) -> list[HalvingCandidate]:
    """The `planned` candidates, without kNN's where its check at its stage `choices` refuses
    it, which `found.neighbour_refusals` then says. Where `suite.rounds` is "off", nothing is
    checked before the search."""
    if inputs.run_file["suite"]["rounds"] == "off":
        return planned
    check = _neighbour_check_of(inputs, found, choices[search.NEIGHBOUR_MODEL])
    if not check.refused:
        return planned
    found.neighbour_refusals.append(check.neighbour_refusal)
    return [candidate for candidate in planned if candidate.model != search.NEIGHBOUR_MODEL]


def _candidates_bought(found: _SearchRows, budget: str | None, model_count: int) -> float:
    """How many candidates `budget` buys the halving after the stages' fits, read as fits of
    each model at its defaults (`search.allowance_of`'s fits: no seconds per operation is
    read here yet), at least one for each of the `model_count` models. kNN's own few list fits
    are not taken off, so they leave every other model's candidates as they were."""
    allowance = search.allowance_of(budget, None)
    stage_fits = 2 * sum(len(options) for options in found.options.values())
    fits_per_candidate = sum(round_charges(len(found.training), len(found.validation)))
    return max((allowance.fits - stage_fits) / fits_per_candidate, model_count)


def _kernel_rounds(found: _SearchRows, balance: str
                   ) -> tuple[int, Iterator[tuple[np.ndarray, np.ndarray]]]:
    """Count the first usable round's Training rows after class balance. Hand the same
    samples on to halving, preserving skipped rounds and drawing later ones on demand."""
    samples = round_samples(found.training, found.validation, found.rows.units, SEED)
    prefix = []
    count = 0
    for training, validation in samples:
        prefix.append((training, validation))
        if len(training) and len(validation):
            count = found.balanced_rows(training, balance)
            break
    return count, chain(iter(prefix), samples)


def _kernel_memory(found: _SearchRows, training_rows: int, model: str,
                   settings: dict[str, int | float | str]) -> float:
    """The stated bytes of one kernel SVM fit at `settings` where `training_rows` are offered
    (`halving.candidates_of`'s `fit_memory`), and 0 for any other model, as only the kernel
    SVM's draw is limited."""
    if model != KERNEL_SVM:
        return 0
    return _fit_cost(found, model, settings, training_rows).memory_bytes


def _memory_limit_sentence(fit_memory: Callable[[str, dict[str, int | float | str]], float],
                           planned: list[HalvingCandidate]) -> str:
    """What the memory limit left out of the kernel SVM's draw, where it left any out."""
    limit = f"{number_text(FIT_MEMORY_LIMIT / 2**30)} GB of memory"
    if not any(candidate.model == KERNEL_SVM for candidate in planned):
        return (f"The search tried no settings of {KERNEL_SVM}, because even its smallest fit "
                f"would need more than {limit}. The limit does not apply to its plain fit.")
    # The stated memory grows with the rows read times the components alone.
    most_cells = int(FIT_MEMORY_LIMIT // fit_memory(KERNEL_SVM, {"rows": 1, "components": 1}))
    return (f"The search tried only settings of {KERNEL_SVM} whose fit is estimated to need at "
            f"most {limit}. That is at most {number_text(most_cells)} rows times components "
            "(the kernel columns the fit makes). The rows here are the rows setting or all the "
            "Training rows, counting any that class balancing adds, whichever is fewer. The "
            "search left out larger pairs of the rows and components settings.")


def _fit_cost(found: _SearchRows, model: str, settings: dict[str, int | float | str],
              training_rows: int) -> StatedCost:
    """The stated cost of one fit of `model` at `settings` on `training_rows`."""
    listed = found.rows.predictor_sets["full"]
    terms = 1 + sum(max(1, len(found.rows.levels.get(name, ())) - 1) for name in listed)
    validation = len(found.validation)
    confirmation = int(found.rows.counts.at[PARTS.index(CONFIRMATION), "complete"])
    sizes = {"n": training_rows + validation + confirmation, "n_tv": training_rows + validation,
             "n_tr": training_rows, "n_v": validation, "n_c": confirmation, "c": len(listed),
             "p": len(listed), "q": terms, "K": max(1, len(found.rows.classes))}
    return model_cost_of(model, sizes, {model: dict(settings)})


def _rung_operations(found: _SearchRows, model: str, settings: dict[str, int | float | str],
                     training_rows: int, _validation_rows: int) -> float:
    """A halving round's stated operations for one fit (`halving.run_halving`'s
    `fit_cost`), which its Training rows set."""
    return _fit_cost(found, model, settings, training_rows).operations


def _settings_loss(found: _SearchRows, model: str, choices: dict[str, str],
                   settings: dict[str, int | float | str], training: np.ndarray,
                   validation: np.ndarray
                   ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """A halving candidate's Validation loss: `model` at `settings` with stage `choices`,
    put on `found.path_losses`, the search's path counting each loss asked for, measured or
    read, as a fit spent, as the halving charges it."""
    loss = _score_on_validation(found, model, choices, settings, training, validation)
    found.path_losses.append(loss[0] if isinstance(loss, tuple) else None)
    return loss


def _search_settings(found: _SearchRows, model: str, settings: dict[str, int | float | str],
                     balance: str = "none", training: np.ndarray | None = None
                     ) -> dict[str, int | float | str]:
    """Settings used on the Training rows, so a capped default reuses the plain fit."""
    if training is None:
        training = found.training
    return effective_settings_of(found.rows, model, found.balanced_rows(training, balance),
                                 requested=settings)


def _choice_key(found: _SearchRows, model: str, choices: dict[str, str],
                settings: dict[str, int | float | str], training: np.ndarray | None = None
                ) -> tuple[object, ...]:
    """What tells two of the search's fits apart: the model, its Predictors, its class
    balance, its settings and whether kNN reads its reduced list."""
    balance = (found.plain | choices).get(CLASS_BALANCE, "none")
    read = _search_settings(found, model, settings, balance, training)
    return (model, tuple(found.listed(choices)), balance,
            tuple(sorted((name, str(value)) for name, value in read.items())),
            search.reads_reduced(choices))


def _fit_key(found: _SearchRows, model: str, choices: dict[str, str],
             settings: dict[str, int | float | str], training: np.ndarray,
             validation: np.ndarray) -> tuple[object, ...]:
    """What tells a fit and its loss apart in `found.losses`: its `_choice_key` and the
    Training and Validation rows."""
    return (*_choice_key(found, model, choices, settings, training),
            rows_fingerprint(training), rows_fingerprint(validation))


def _score_on_validation(found: _SearchRows, model: str, choices: dict[str, str],
                        settings: dict[str, int | float | str], training: np.ndarray,
                        validation: np.ndarray, *,
                        keep: Callable[[tuple[object, ...], FittedModel], None] | None = None
                        ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
    """`model`'s loss on the Validation rows at `validation` (`_loss_of`), fitted at
    `settings` with stage `choices` on the Training rows at `training`: measured once for
    each list of Predictors, class balance, settings and rows, and read from `found.losses`
    after. `keep` is given what tells the fit apart and the fit, one just made or a plain
    fit; a fit it is given has its loss on each resample held in `found.loss_draws` too."""
    key = _fit_key(found, model, choices, settings, training, validation)
    fit = found.plain_fits.get(key)
    if key not in found.losses:
        fit, _ = _fitted_choice(found, model, "search", choices, settings, training)
        draws = []
        found.losses[key] = None if fit is None else _loss_of(found.rows, validation, [fit],
                                                              draws=draws)
        if fit is not None:
            _keep_if_best(found, key, fit)
        if keep is not None and draws:
            found.loss_draws[key] = np.concatenate(draws)
    if keep is not None and fit is not None:
        keep(key, fit)
    return found.losses[key]


def _keep_if_best(found: _SearchRows, key: tuple[object, ...], fit: FittedModel) -> None:
    """Keep `fit` as its model's best in `found.best_fits` where it read every Training row
    and was scored on every Validation row with a smaller loss than the best kept."""
    loss = found.losses.get(key)
    training, validation = key[-2:]
    if (not isinstance(loss, tuple) or training != rows_fingerprint(found.training)
            or validation != rows_fingerprint(found.validation)):
        return
    kept = found.best_fits.get(fit.row)
    if kept is None or loss[0] < kept[1]:
        found.best_fits[fit.row] = (key[:-2], loss[0], fit)


def _seed_plain_losses(found: _SearchRows, plain: list[FittedModel]) -> None:
    """Score each plain fit of a model on every Predictor offered or the pruned list as the
    search's candidate at the plain fit's choices, with the Run file's settings, so the
    search reads its loss rather than fitting it again."""
    for fit in plain:
        if fit.predictor_set not in ("full", "pruned"):
            continue
        settings = found.rows.settings.get(fit.row, {})
        choices = {"predictors": fit.predictor_set}
        key = _fit_key(found, fit.row, choices, settings, found.training, found.validation)
        if key[1] != tuple(fit.predictors):
            continue
        found.losses[key] = _loss_of(found.rows, found.validation, [fit])
        found.plain_fits[key] = fit
        _keep_if_best(found, key, fit)


def _runner_up(found: _SearchRows, candidate: SearchCandidate, alternative: dict[str, str]
               ) -> tuple[SearchCandidate, tuple[float, float]] | ScoreRefusal | None:
    """`candidate` refitted with a stage's runner-up `alternative`, scored on Validation,
    with the paired interval of how much it lowers the loss (`search.run_search`'s
    `check_runner_up`)."""
    key = _choice_key(found, candidate.model, candidate.stage_choices, candidate.settings)
    kept = found.best_fits.get(candidate.model)
    if key not in found.current:
        found.current.clear()
        found.current[key] = kept[2] if kept is not None and kept[0] == key else (
            _fitted_choice(found, candidate.model, "current", candidate.stage_choices,
                           candidate.settings, found.training)[0])
    fits = [found.current[key], _fitted_choice(found, candidate.model, "runner-up",
                                               alternative, candidate.settings,
                                               found.training)[0]]
    if None in fits:
        return None
    alone = _loss_of(found.rows, found.validation, [fits[1]])
    if not isinstance(alone, tuple):
        return alone
    gain = _loss_of(found.rows, found.validation, fits)
    if not isinstance(gain, tuple):
        return gain
    score, interval = alone
    return replace(candidate, stage_choices=alternative, validation_score=score,
                   validation_interval=interval), gain[1]


def _scored_lists_of(found: _SearchRows, stages: list[SearchStageResult], model: str,
                     fits: list[FittedModel], record: dict[str, object]) -> list[_ScoredList]:
    """Each Predictor list `model` was scored on over every Validation row: by its plain fits,
    by its candidates among the search's `fits` (their choices and settings in `record`), and,
    for a stand-in or kNN, by the fits of the one of `stages` that compares its lists."""
    count = partial(_predictor_count_of, sources=found.interaction_sources,
                    fills=found.rows.fills)
    scored = [_ScoredList(option=trial.option, loss=trial.validation_score,
                          interval=trial.validation_interval, fit=fit,
                          predictor_count=count(fit.predictors))
              for trial, fit in _plain_trials_of(found, [model])]
    for candidate, fit in zip(record["candidates"], fits, strict=True):
        if fit.row != model:
            continue
        choices = record["choices"][fit.name]
        key = _fit_key(found, model, choices, candidate["settings"], found.training,
                       found.validation)
        loss = found.losses.get(key) or _loss_of(found.rows, found.validation, [fit])
        if isinstance(loss, tuple):
            scored.append(_ScoredList(
                option=choices[search.PREDICTORS_STAGE], loss=loss[0], interval=loss[1],
                fit=fit, predictor_count=count(fit.predictors)))
    for stage, choices_so_far in _stages_with_choices(found, stages):
        if stage.stage != search.list_stage_of(model):
            continue
        for trial in stage.trials:
            if trial.stand_in == model:
                choices = choices_so_far.get(model, {}) | {
                    search.PREDICTORS_STAGE: trial.option}
                scored.append(_ScoredList(
                    option=trial.option, loss=trial.validation_score,
                    interval=trial.validation_interval, choices=choices,
                    predictor_count=count(found.listed(choices))))
    return scored


def _loss_draws_of(found: _SearchRows, model: str, scored: _ScoredList) -> np.ndarray | None:
    """The Validation loss of `model`'s fit on the list `scored` on each Unit resample, the
    same resamples for every fit. A stage's fit is made again only where a stopped search no
    longer holds its losses; None where they can't be measured."""
    fit = scored.fit
    if fit is None:
        training = search.stage_rows_of(found.training, SEED)
        key = _fit_key(found, model, scored.choices, _stand_in_settings(model), training,
                       found.validation)
        if key in found.loss_draws:
            return found.loss_draws[key]
        fit = _held_stage_fit(found, model, scored.choices, training, found.validation)
        if fit is None:
            return None
    draws = []
    _loss_of(found.rows, found.validation, [fit], draws=draws)
    return np.concatenate(draws) if draws else None


def _smallest_lists_of(found: _SearchRows, stages: list[SearchStageResult],
                       models: Iterable[str], fits: list[FittedModel],
                       record: dict[str, object]) -> list[dict[str, object]]:
    """For each of the searched `models` with a score, the row of SMALLEST_LISTS: its best list
    (`_scored_lists_of`), and the smallest whose loss is within one standard error of it, with
    the paired interval of the two losses' difference. The standard error is the best loss's
    interval's width over twice a normal interval's reach. No list is picked by it."""
    table = []
    for model in models:
        scored = _scored_lists_of(found, stages, model, fits, record)
        if not scored or (model == search.NEIGHBOUR_MODEL and found.neighbour_refusals):
            continue
        best = min(scored, key=lambda made: (made.loss, made.predictor_count))
        low, high = best.interval
        standard_error = (high - low) / (2 * intervals.normal_reach_of(found.rows.level))
        within = [made for made in scored if made.loss <= best.loss + standard_error]
        smallest = min(within, key=lambda made: (made.predictor_count, made.loss))
        difference, ends = 0.0, (0.0, 0.0)
        if smallest.predictor_count == best.predictor_count:
            smallest = best
        else:
            difference, ends = smallest.loss - best.loss, (math.nan, math.nan)
            draws, best_draws = (_loss_draws_of(found, model, made)
                                 for made in (smallest, best))
            if draws is not None and best_draws is not None:
                ends = intervals.percentile_interval_of(draws - best_draws, found.rows.level)
        table.append({
            "model": model, "best_list": best.option, "best_count": best.predictor_count,
            "best_loss": best.loss, "smallest_list": smallest.option,
            "smallest_count": smallest.predictor_count, "smallest_loss": smallest.loss,
            "loss_less_best": difference, "loss_less_best_low": ends[0],
            "loss_less_best_high": ends[1]})
    return table


def _smallest_lists_tables(cycles: list[_SearchCycle]) -> list[ArtifactData]:
    """Each searched model's row of SMALLEST_LISTS from the last of `cycles` that searched it,
    as one table; none where no model had a score."""
    found = cycles[-1].found
    by_model = {}
    for cycle in cycles:
        by_model |= {row["model"]: row for row in cycle.smallest_lists}
    if not by_model:
        return []
    caption = (
        f"The loss is the {_loss_name_of(found.rows.target_type)}. Each row gives a searched "
        "model's best Predictor list, the one its fit with the smallest Validation loss reads, "
        "and its smallest list: the one with the fewest Predictors whose loss is within one "
        "standard error of the best list's. Each count is how many Predictors the fit reads, "
        "after the search's other choices. The loss minus the best list's is the smallest "
        "list's loss minus the best list's, above 0 where it is worse, with its "
        f"{intervals.level_text(found.rows.level)} interval, paired on the same "
        "resamples; all are 0 where the best list is the smallest too. The smallest list is "
        "shown beside the best and is never picked.")
    if len(found.training) > search.STAGE_TRAINING_ROWS:
        caption = (f"{caption} The search's fits on each list read a sample of "
                   f"{number_text(search.STAGE_TRAINING_ROWS)} Training rows and the plain "
                   "fits read them all, which can favour the full list.")
    return [ArtifactData(
        id=artifact_id_of(SMALLEST_LISTS, found.rows.target), kind="table",
        title=f"Each model's smallest list for {found.rows.target}", caption=caption,
        n=len(found.validation), data=pd.DataFrame(list(by_model.values())))]


def _pinned_candidate(found: _SearchRows, model: str, family: str, choices: dict[str, str]
                      ) -> SearchCandidate | ScoreRefusal | None:
    """A pinned model fitted at its pinned `choices`, the plain fit's at any stage the pin
    leaves out, with the Run file's settings, as the plain fit reads them, scored on
    Validation."""
    settings = settings_of(found.rows, model)
    fit, _ = _fitted_choice(found, model, "pinned", choices, settings, found.training)
    scored = None if fit is None else _loss_of(found.rows, found.validation, [fit])
    if not isinstance(scored, tuple):
        return scored
    return SearchCandidate(model=model, family=family, stage_choices=found.plain | choices,
                           settings=settings, rung=0, validation_score=scored[0],
                           validation_interval=scored[1])


def _best_of_each_model(candidates: list[SearchCandidate]) -> list[SearchCandidate]:
    """Each model's best candidate: from the last round it reached, the smallest loss."""
    best: dict[str, SearchCandidate] = {}
    for candidate in candidates:
        current = best.get(candidate.model)
        if current is None or ((-candidate.rung, candidate.validation_score)
                               < (-current.rung, current.validation_score)):
            best[candidate.model] = candidate
    return list(best.values())


def _searched_fits_of(found: _SearchRows, best: list[SearchCandidate],
                      plain: list[FittedModel], record: dict[str, object]
                      ) -> tuple[list[FittedModel], list[str]]:
    """Each model's best candidate fitted on every Training row, its list of Predictors
    named "searched 1" and on, saved in the search's `record` for the later steps; an unpinned
    candidate the plain fit already is (its list, read column by column, default settings and
    no class balance) adds nothing."""
    lists = record["lists"]
    warnings = []
    fitted = []
    plain_lists = {(fit.row, tuple(fit.predictors)) for fit in plain}
    for candidate in best:
        choices = found.plain | candidate.stage_choices
        listed = found.listed(choices)
        requested = found.rows.settings.get(candidate.model, {})
        if (candidate.rung > 0 and (candidate.model, tuple(listed)) in plain_lists
                and choices.get(CLASS_BALANCE, "none") == "none"
                and not search.reads_reduced(choices)
                and _search_settings(found, candidate.model, candidate.settings)
                == _search_settings(found, candidate.model, requested)):
            continue
        named = [name for name, held in lists.items() if held == listed]
        set_name = named[0] if named else f"{SEARCHED_SET} {len(lists) + 1}"
        kept = found.best_fits.get(candidate.model)
        if kept is not None and kept[0] == _choice_key(found, candidate.model, choices,
                                                       candidate.settings):
            fit, fit_warnings = replace(kept[2], name=model_name_of(candidate.model, set_name),
                                        predictor_set=set_name), []
        else:
            fit, fit_warnings = _fitted_choice(found, candidate.model, set_name, choices,
                                               candidate.settings, found.training)
        warnings += fit_warnings
        if fit is None:
            continue
        lists[set_name] = listed
        saved = {"name": fit.name, "model": candidate.model, "set": set_name,
                 "class_balance": choices.get(CLASS_BALANCE, "none"),
                 "settings": dict(candidate.settings)}
        if search.reads_reduced(choices):
            saved["reduced"] = True
        if candidate.model in QUANTILE_ROWS:
            # A later step can rebuild a missing quantile model from its terms.
            saved["coefficients"] = {
                "term": fit.coefficients["term"].tolist(),
                "coefficient": [float(value) for value in fit.coefficients["coefficient"]]}
        record["candidates"].append(saved)
        record["choices"][fit.name] = {**choices, "plain_fit": False}
        fitted.append(fit)
    return fitted, warnings


def _with_lists(rows: ModelRows, setup: dict[str, object]) -> ModelRows:
    """`rows` with each searched candidate's list of Predictors beside the plain fit's."""
    return replace(rows, predictor_sets={**rows.predictor_sets,
                                         **setup["search"]["lists"]})


def _searched_again(rows: ModelRows, columns: dict[str, pd.Series], setup: dict[str, object],
                    *, reader: TargetFits | None) -> tuple[ModelRows, list[FittedModel]]:
    """Rebuild the search's rows, interactions and lists. With a reader, also recover each
    searched fit, using its saved settings and class balance or quantile coefficients where
    the fit file is unavailable."""
    saved = setup.get("search", {})
    if not saved.get("candidates"):
        return rows, []
    rows, _, kept = with_interaction_columns(rows, columns, saved["interactions"])
    if len(kept) != len(saved["interactions"]):
        refuse("The search's interactions could not be rebuilt.")
    rows = _with_lists(rows, setup)
    if reader is None:
        return rows, []
    training = None
    fitted = []
    left_out = _left_out_of(setup)
    for item in saved["candidates"]:
        if item["name"] in left_out:
            continue
        read_back = reader.read(model_row(item["model"]), rows, item["set"], candidate=item)
        if read_back is not None and read_back[0] is not None:
            fitted.append(read_back[0])
            continue
        if training is None:
            training = np.flatnonzero(rows.part == PARTS.index(TRAINING))
        if "coefficients" in item:
            fitting = fitting_rows_of(replace(rows, settings={**rows.settings,
                                                              item["model"]: item["settings"]}),
                                      training)
            table = pd.DataFrame({"class": "", **item["coefficients"]})
            fitted.append(quantile_model_of(item["model"], fitting, item["set"], table))
            continue
        fitting = replace(rows, reduce_neighbours=item.get("reduced", False))
        again, _ = fitted_on_list(fitting, item["model"], item["set"],
                                  rows.predictor_sets[item["set"]], item["class_balance"],
                                  item["settings"], training)
        if again is not None:
            fitted.append(again)
    return rows, fitted


# --- The search's rounds ----------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _JudgedModel:
    """One `model`'s best fit on Validation, `best`, and round 3's answer: the paired `gain` of
    the baseline's loss less its own, with its `interval`, both None where the two weren't or
    couldn't be compared, and the `reason` it was dropped, empty where it wasn't."""

    model: str
    best: FittedModel
    gain: float | None = None
    interval: tuple[float, float] | None = None
    reason: str = ""


@dataclass(frozen=True, kw_only=True)
class _SearchCycle:
    """One time the search fitted its lists: what it `found`, its `stages`, the `models` it
    searched, their `fits` with their saved records in `saved` (`setup["search"]`'s fields),
    each model's row of SMALLEST_LISTS in `smallest_lists`, each compared model
    `judged`, the `warnings` it gave, its past-budget warning or None, and the Predictors
    round 4 `removed` after it. Once a later cycle runs, only the fits and
    judged models that cycle doesn't replace are left (`_without_replaced_fits`)."""

    found: _SearchRows
    stages: list[SearchStageResult]
    models: dict[str, str]
    fits: list[FittedModel]
    saved: dict[str, object]
    smallest_lists: list[dict[str, object]]
    judged: list[_JudgedModel]
    warnings: list[str]
    past_budget: str | None
    removed: list[str] = field(default_factory=list)


@dataclass(frozen=True, kw_only=True)
class _Rounds:
    """What a Target's rounds found at the Run file's `level`: each model `compared` with the
    baseline (none at "gate"), `cycles`, the lists each cycle tried and the Predictors it
    `removed`, `ruled_out`, why each fit has no rank, by its name, and what the record of every
    Predictor reads: `best_fits`, each surviving model's best, with the `importances` measured
    so far by the fit's name, what the screens found (`screened`), the paired `comparisons` of
    lists, and the columns each interaction is made from (`interaction_sources`)."""

    level: str
    compared: list[_JudgedModel]
    cycles: list[dict[str, object]]
    ruled_out: dict[str, str]
    best_fits: list[FittedModel]
    importances: dict[str, understanding.Importances] = field(default_factory=dict)
    screened: dict[str, screens.Screen] = field(default_factory=dict)
    comparisons: list[ListComparison] = field(default_factory=list)
    interaction_sources: dict[str, list[str]] = field(default_factory=dict)


def _search_cycles_of(inputs: StepInputs, found: _SearchRows, plain: list[FittedModel],
                      models: dict[str, str], saved: FitCheckpoints, *,
                      clusters: list[list[str]],
                      importances: dict[str, understanding.Importances],
                      most: int) -> list[_SearchCycle]:
    """The search of `models` on the lists `found` holds, repeated up to `most` times. After
    each cycle but the last, round 4 takes out of every list the Predictors no surviving model
    needs (`_unneeded_predictors_of`), and the surviving models are searched again on what is
    left, a pinned model's list shortened too. It stops where nothing is left out. The
    importance it reads is kept in `importances`."""
    cycles: list[_SearchCycle] = []
    lists: dict[str, list[str]] = {}
    removed: set[str] = set()
    while True:
        # No local name holds a cycle, so `_without_replaced_fits` lets its fits go.
        cycles.append(_search_cycle_of(inputs, found, plain, models, saved, lists, removed))
        if len(cycles) == most:
            return cycles
        models, unneeded = _survivors_of(cycles[-1], clusters, importances)
        if not unneeded:
            return cycles
        cycles[-1] = _without_replaced_fits(cycles[-1], models, unneeded)
        removed.update(unneeded)
        found = _shortened(found, removed)


def _search_cycle_of(inputs: StepInputs, found: _SearchRows, plain: list[FittedModel],
                     models: dict[str, str], saved: FitCheckpoints,
                     lists: dict[str, list[str]], removed: set[str]) -> _SearchCycle:
    """One search of `models` on `found`'s lists, with each compared model judged unless the
    rounds are off: a fit that reads a Predictor `removed` in an earlier cycle isn't. `lists`
    holds every cycle's searched lists by name, so no two cycles give one name to different
    lists."""
    _seed_plain_losses(found, plain)
    pinned = {model: found.pin[model] for model in models if model in found.pin}
    stages, candidates, past_budget = _searched_with_budget(inputs, found, models, pinned,
                                                            saved)
    found.lines.end_stage()
    record = {"lists": lists, "candidates": [], "choices": {},
              "family_lists": _family_lists_of(stages)}
    fits, fit_warnings = _searched_fits_of(found, _best_of_each_model(candidates), plain,
                                           record)
    _add_list_choices(record, found, stages, pinned)
    smallest_lists = _smallest_lists_of(found, stages, models, fits, record)
    level = inputs.run_file["suite"]["rounds"]
    judged = []
    if level != "off":
        refused = {search.NEIGHBOUR_MODEL} if found.neighbour_refusals else set()
        eligible = [fit for fit in [*plain, *fits] if fit.row not in refused
                    and not removed & _columns_read_by(fit.predictors,
                                                       found.interaction_sources)]
        judged = _judged_models_of(found.rows, eligible, level)
    return _SearchCycle(found=found, stages=stages, models=models, fits=fits, saved=record,
                        smallest_lists=smallest_lists, judged=judged,
                        warnings=fit_warnings, past_budget=past_budget)


def _survivors_of(cycle: _SearchCycle, clusters: list[list[str]],
                  importances: dict[str, understanding.Importances]
                  ) -> tuple[dict[str, str], list[str]]:
    """The models `cycle` searched that weren't dropped, each with its family, and the
    Predictors none of the surviving models needs (`_unneeded_predictors_of`): none where no
    searched model is left. The importance it reads is kept in `importances`."""
    best = {judged.model: judged.best for judged in cycle.judged if not judged.reason}
    models = {model: family for model, family in cycle.models.items() if model in best}
    if not models:
        return models, []
    for fit in best.values():
        _measure_importance(fit, cycle.found.rows, clusters, importances)
    return models, _unneeded_predictors_of(cycle.found, list(best.values()), importances)


def _without_replaced_fits(cycle: _SearchCycle, models: dict[str, str], removed: list[str]
                           ) -> _SearchCycle:
    """`cycle` with the Predictors `removed` after it, and without the fits of the `models` the
    next cycle searches again, so the rounds hold one searched fit of each model however many
    cycles they run."""
    cycle.found.best_fits.clear()
    cycle.found.current.clear()
    kept = [(candidate, fit) for candidate, fit in zip(cycle.saved["candidates"], cycle.fits,
                                                       strict=True) if fit.row not in models]
    return replace(
        cycle, removed=removed, fits=[fit for _, fit in kept],
        saved=cycle.saved | {"candidates": [candidate for candidate, _ in kept]},
        judged=[judged for judged in cycle.judged if judged.reason])


def _keep_last_fits(saved: dict[str, object], cycles: list[_SearchCycle]
                    ) -> list[FittedModel]:
    """Each searched model's fit from the last of `cycles` that searched it, the only one
    `_without_replaced_fits` leaves, its records put in `saved` (`setup["search"]`)."""
    kept = []
    list_choices = {}
    family_lists = {}
    for cycle in cycles:
        family_lists |= cycle.saved["family_lists"]
        for candidate, fit in zip(cycle.saved["candidates"], cycle.fits, strict=True):
            kept.append(fit)
            saved["candidates"].append(candidate)
            saved["choices"][fit.name] = cycle.saved["choices"][fit.name]
            saved["lists"][candidate["set"]] = cycle.saved["lists"][candidate["set"]]
            if fit.name in cycle.saved.get("list_choices", {}):
                list_choices[fit.name] = cycle.saved["list_choices"][fit.name]
    if list_choices:
        saved["list_choices"] = list_choices
    if family_lists:
        saved["family_lists"] = family_lists
    return kept


def _judged_models_of(rows: ModelRows, fits: list[FittedModel], level: str
                      ) -> list[_JudgedModel]:
    """Each compared model's best of `fits` on Validation. At a `level` past "gate" this is
    round 3 too: a model is dropped unless the interval of its best fit's gain over the
    baseline, paired on the same rows, lies wholly above 0. A fit with no usable chances isn't
    compared."""
    positions = np.flatnonzero(rows.part == PARTS.index(VALIDATION))
    best: dict[str, tuple[float, FittedModel]] = {}
    for fit in fits:
        if fit.row in (BASELINE_ROW, *NOT_COMPARED_ROWS):
            continue
        keys = _validation_keys(rows, positions, [fit])
        if isinstance(keys, ScoreRefusal):
            continue
        # A score that isn't finite is the worst, and round 3 can't compare it.
        loss = float(np.nan_to_num(_loss_on_every_unit(rows, positions, keys), nan=np.inf))
        if fit.row not in best or loss < best[fit.row][0]:
            best[fit.row] = loss, fit
    if level == "gate":
        return [_JudgedModel(model=model, best=fit) for model, (_, fit) in best.items()]
    baseline = next(fit for fit in fits if fit.row == BASELINE_ROW)
    judged = []
    for model, (_, fit) in best.items():
        measured = _loss_of(rows, positions, [baseline, fit])
        if not isinstance(measured, tuple):
            judged.append(_JudgedModel(model=model, best=fit, reason=(
                f"The search dropped {model}: its best fit, {fit.name}, couldn't be "
                "compared with the baseline on Validation.")))
            continue
        gain, (low, high) = measured
        reason = ""
        if not low > 0:
            reason = (
                f"The search dropped {model}: its best fit, {fit.name}, wasn't "
                "shown to beat the baseline, which reads no Predictor. Its gain on Validation "
                f"was {number_text(gain)} ({level_words(rows.level, 'interval')} "
                f"{number_text(low)} to {number_text(high)}), and a model stays only where the "
                "whole interval is above 0.")
        judged.append(_JudgedModel(model=model, best=fit, gain=gain, interval=(low, high),
                                   reason=reason))
    return judged


def _measure_importance(fit: FittedModel, rows: ModelRows, clusters: list[list[str]],
                        importances: dict[str, understanding.Importances]) -> None:
    """Put `fit`'s permutation importance in `importances`, by its name, where it isn't yet."""
    if fit.name in importances:
        return
    fitted_rows = rows.graph_rows if fit.row == bayesian_network.MODEL else rows
    importances[fit.name] = understanding.permutation_importances_of(fit, fitted_rows,
                                                                     clusters=clusters)


def _columns_read_by(names: Iterable[str], sources: dict[str, list[str]]) -> set[str]:
    """The columns a fit on the list `names` reads, each interaction read as the ones it is
    made from (`sources`)."""
    return set(chain.from_iterable(sources.get(name, [name]) for name in names))


def _unneeded_predictors_of(found: _SearchRows, fits: list[FittedModel],
                            importances: dict[str, understanding.Importances]) -> list[str]:
    """Round 4: the Predictors of the full list that no screen kept and none of `fits`, each
    surviving model's best, needs. A fit needs a Predictor, or one its interaction is made
    from, unless the interval of its importance reaches 0 or below. A Predictor and its missing
    indicator are one. None where that would leave no Predictor."""
    column_of = {fill.indicator: fill.column for fill in found.rows.fills}
    needed = set(chain.from_iterable(screen.kept for screen in found.screened.values()))
    for fit in fits:
        table = importances[fit.name].table
        for names, low in zip(table["predictors"], table["interval_low"], strict=True):
            # An interval that couldn't be measured doesn't show a Predictor isn't needed.
            if len(names) == 1 and not low <= 0:
                needed.update(names, found.interaction_sources.get(names[0], ()))
    needed = {column_of.get(name, name) for name in needed}
    offered = found.lists[search.EVERY_PREDICTOR]
    unneeded = [name for name in offered if column_of.get(name, name) not in needed]
    return [] if len(unneeded) == len(offered) else unneeded


def _shortened(found: _SearchRows, removed: set[str]) -> _SearchRows:
    """What the next cycle reads: `found` with every Predictor `removed` out of its lists, and
    each interaction made from one out too. The losses measured so far are kept."""
    lists = {name: _without(listed, removed) for name, listed in found.lists.items()}
    emptied = {name: f"{name} isn't tried again: the search removed every Predictor in it."
               for name, listed in lists.items() if not listed}
    lists = {name: listed for name, listed in lists.items() if listed}
    # An interaction's columns are all made from the same Predictors.
    interactions = [names for names in found.interactions
                    if not removed.intersection(found.interaction_sources[names[0]])]
    stage_lists = {name: listed for name, listed in lists.items() if name != search.PINNED_LIST}
    options = found.options | _list_options_of(stage_lists, found.features, interactions)
    options = {stage: listed for stage, listed in options.items() if len(listed) > 1}
    # A model pinned to a list with nothing left reads the full one.
    pin = {}
    for model, choices in found.pin.items():
        pin[model] = dict(choices)
        if choices.get(search.PREDICTORS_STAGE) in emptied:
            del pin[model][search.PREDICTORS_STAGE]
    return replace(
        found, lists=lists, missing_lists=found.missing_lists | emptied,
        interactions=interactions, options=options, pin=pin, cycle=found.cycle + 1,
        lines=_search_lines_of(found.rows.target, options), current={}, best_fits={},
        path_losses=[], entered={}, skipped=[], memory_notes=[], fits_to_compare={},
        component_counts={}, stages=[])


def _rounds_of(level: str, fits: list[FittedModel], judged_by_cycle: list[list[_JudgedModel]],
               cycles: list[_SearchCycle],
               importances: dict[str, understanding.Importances], *,
               stopped: bool = False) -> _Rounds:
    """What the rounds found of `fits`, every fit the search didn't refuse, from the models
    judged in each cycle and the `cycles` themselves, none where the Target gate `stopped` the
    search and only its pinned models were fitted. A dropped model's every fit is ruled out, as
    is each fit that reads a Predictor round 4 removed: the shorter lists replaced it."""
    last = judged_by_cycle[-1]
    dropped = {judged.model: judged for judged in chain.from_iterable(judged_by_cycle)
               if judged.reason}
    judged_by_model = {judged.model: judged for judged in last} | dropped
    sources = {} if not cycles else cycles[0].found.interaction_sources
    removed = set(chain.from_iterable(cycle.removed for cycle in cycles))
    ruled_out = {}
    for fit in fits:
        if fit.row in (BASELINE_ROW, *NOT_COMPARED_ROWS):
            continue
        if fit.row in dropped:
            why = (f"{dropped[fit.row].reason} It has no importance intervals and no Segment "
                   "tables.")
            # At "shrink" an earlier cycle can have measured a fit of a model dropped later.
            if fit.name in importances:
                why = (f"{why} An earlier cycle measured its importance to decide which "
                       "Predictors to remove, and its Model card leaves that "
                       "measurement out.")
            ruled_out[fit.name] = why
        elif removed & _columns_read_by(fit.predictors, sources):
            ruled_out[fit.name] = (
                "This fit reads Predictors the search removed from every list, so "
                "fits on the shorter lists are ranked in its place.")
    return _Rounds(
        level=level, compared=[] if level == "gate" else list(judged_by_model.values()),
        cycles=[] if stopped else [{"lists": _different_lists_of(cycle.found),
                                    "removed": cycle.removed} for cycle in cycles],
        ruled_out=ruled_out, best_fits=[judged.best for judged in last if not judged.reason],
        importances={fit.name: importances[fit.name] for fit in fits
                     if fit.name in importances and fit.row not in dropped},
        screened={} if not cycles else cycles[0].found.screened,
        comparisons=list(chain.from_iterable(_list_comparisons_of(cycle.found, cycle.stages)
                                             for cycle in cycles)),
        interaction_sources=sources)


def _different_lists_of(found: _SearchRows) -> dict[str, list[str]]:
    """Each different Predictor list a stage can try, by its first name."""
    tried = {name: listed for name, listed in found.lists.items()
             if name != search.PINNED_LIST}
    return {name: tried[name] for name in _with_duplicates_grouped(tried)}


def _list_comparisons_of(found: _SearchRows, stages: list[SearchStageResult]
                         ) -> Iterator[ListComparison]:
    """Each paired comparison of two Predictor lists in `stages`, with the Predictors the
    model read from each. A Family's isn't one: two models can have made its fits."""
    for stage, choices_so_far in _stages_with_choices(found, stages):
        if stage.stage == search.FAMILY_STAGE:
            continue
        for made in stage.comparisons:
            if made.gain is None or made.interval is None:
                continue
            before, after = (tuple(found.listed(choices_so_far.get(made.stand_in, {})
                                                | {search.PREDICTORS_STAGE: option}))
                             for option in (made.current, made.alternative))
            yield ListComparison(model=made.stand_in, before=before, after=after,
                                 gain=made.gain, interval=made.interval)


def _ruled_out_artifacts(inputs: StepInputs, rows: ModelRows, rounds: _Rounds,
                         fits: ModelFits, scores: ModelScores, clusters: list[list[str]],
                         *, pick: str) -> list[ArtifactData]:
    """What the Target's `rounds` ruled out (RULED_OUT), and the record of every Predictor
    beside the list the chosen model `pick` reads, one of `fits` (PREDICTOR_RECORD). `pick` is
    chosen for the Target, or for the first of the several classes its `scores` name. Each
    surviving model's importance not measured yet is put in `rounds.importances`."""
    target = rows.target
    classes = [label for label in scores.table["class"].fillna("").astype(str) if label]
    whose = _whose_of(target, classes[0] if classes else "")
    for fit in rounds.best_fits:
        _measure_importance(fit, rows, clusters, rounds.importances)
    models = []
    for judged in rounds.compared:
        low, high = (None, None) if judged.interval is None else judged.interval
        models.append({"model": judged.model, "fit": judged.best.name, "gain": judged.gain,
                       "gain_low": low, "gain_high": high, "dropped": bool(judged.reason)})
    chosen = next(fit for fit in fits.fits if fit.name == pick)
    grid, mutual_information = _association_screens_of(inputs, rows, rounds.screened)
    record = predictor_record_of(
        rows, offered=rows.predictor_sets["full"],
        pick=sorted({*chosen.predictors,
                     *_columns_read_by(chosen.predictors, rounds.interaction_sources)}),
        grid=grid, mutual_information=mutual_information, comparisons=rounds.comparisons,
        reliance=[ModelReliance(model=fit.name, predictors=tuple(fit.predictors),
                                importances=rounds.importances[fit.name].table)
                  for fit in rounds.best_fits])
    table = pd.DataFrame([asdict(row) for row in record.rows])
    table["reliance"] = [_reliance_text(row) for row in record.rows]
    caption = (f"Every Predictor offered for {target}, whether {pick}, the chosen model for "
               f"{whose}, reads it (in_pick in the Data packet), and for each it leaves out "
               "one class (kind in the Data packet) with its evidence.")
    if whose != target:
        caption = (f"{caption} Another class can have another chosen model. Association, "
                   f"contribution and reliance are measured on the whole of {target}, its "
                   "classes together.")
    if record.copies:
        caption = (f"{caption} {record.shuffle} The largest interaction information possible "
                   f"for the Target {target} is {number_text(record.most_information)}.")
    return [
        ArtifactData(
            id=artifact_id_of(RULED_OUT, target), kind="test result",
            title=f"What the search's rounds ruled out for {target}",
            caption=("Each model compared with the baseline on Validation, its best fit's gain "
                     f"with its {level_words(rows.level, 'interval')}, and whether the search "
                     "dropped it; then the lists of each cycle, one pass of the search over "
                     "its lists, and the Predictors it removed after that cycle."),
            n=int((rows.part == PARTS.index(VALIDATION)).sum()),
            data={"rounds": rounds.level, "models": models, "cycles": rounds.cycles}),
        ArtifactData(
            id=artifact_id_of(PREDICTOR_RECORD, target), kind="table",
            title=f"The record of every Predictor of {target}", caption=caption,
            n=int((rows.part == PARTS.index(TRAINING)).sum()), data=table)]


def _reliance_text(row: PredictorRow) -> str:
    """The sentences of a Predictor's record on whether each model relied on it."""
    return " ".join(reading.sentence for reading in row.reliance)


def _association_screens_of(inputs: StepInputs, rows: ModelRows,
                            screened: dict[str, screens.Screen]
                            ) -> tuple[screens.Screen | None, screens.Screen | None]:
    """What the test grid and mutual information found of each Predictor on its own: from
    `screened`, or run here where the search didn't run them. The grid's is None where the
    run holds no test of the Target."""
    missing = {"grid", "mutual_information"} - screened.keys()
    if missing:
        ranking = _grid_ranking_of(inputs, rows.target)
        screened = dict(screened)
        if "grid" in missing and ranking is not None:
            screened["grid"] = screens.grid(rows, ranking)
        if "mutual_information" in missing:
            screened["mutual_information"] = screens.mutual_information(rows)
    return screened.get("grid"), screened.get("mutual_information")


# --- Prediction intervals ---------------------------------------------------------------------


PREDICTION_INTERVALS = "table:prediction-intervals"
# The Split shapes that cut by time, where a Segment short of its coverage may have drifted.
TIME_SPLITS = ("forward_cycles", "blocked_season")
QUANTILE_ENDS_UNFIT = ("The Target is skewed, but the two quantile regressions fitting its low "
                       "and high ends on the Training rows didn't converge, so each interval "
                       "is the model's own prediction plus or minus a half width calibrated "
                       "from its absolute misses on the Validation part.")
# The prediction intervals table's columns before its value column.
PREDICTION_INTERVAL_COLUMNS = ["model", "grouping_column", "level", "validation_rows",
                               "uses_pooled"]


def _interval_kind(target_type: str) -> str:
    """What a Target's models predict for a new row: an interval for a number Target, a set
    of classes for a Target of classes."""
    if target_type in NUMBER_TYPES:
        return "interval"
    return "set"


def _prediction_intervals_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                             fits: ModelFits, scores: ModelScores,
                             quantile_ends: QuantileEnds | None, unfit: str) -> ArtifactData:
    """Each compared model's prediction interval or set, calibrated on the Validation part:
    pooled, and by each level of each Grouping column. The Model cards and the prediction
    table read them. `quantile_ends` are a skewed Target's two quantile fits, or None;
    `unfit` says why, where they were tried and didn't converge."""
    coverage = float(inputs.run_file["suite"]["coverage"])
    names = _interval_grouping_of(inputs, profile)
    columns = _opened_columns(inputs.study_folder, profile, names, scores.positions)
    grouping = _grouping_table(pd.DataFrame(columns), names)
    ends = _predicted_ends_of(quantile_ends, rows, scores.positions)
    compared = {fit.name for fit in fits.fits if fit.row not in NOT_COMPARED_ROWS}
    predictions = {name: predicted for name, predicted in scores.predictions.items()
                   if name in compared}
    calibrations = _calibrations_of(rows, predictions, scores.positions, grouping, coverage,
                                    ends)
    return _prediction_intervals_artifact(rows, calibrations, grouping, coverage,
                                          validation_rows=len(scores.positions),
                                          uses_ends=ends is not None, unfit=unfit)


def _interval_grouping_of(inputs: StepInputs, profile: dict[str, object]) -> list[str]:
    """The Run file's Grouping columns the Target's Clean dataset holds, whose levels each
    get their own calibration."""
    index = read_column_index(inputs.study_folder / str(profile["dataset"]))
    held = {entry["name"] for entry in index["columns"]}
    return [name for name in inputs.run_file["columns"]["grouping_columns"] if name in held]


def _grouping_table(table: pd.DataFrame, names: list[str]) -> pd.DataFrame | None:
    """The Grouping columns of one part's rows, or None where the run names none."""
    if not names:
        return None
    return table[names].reset_index(drop=True)


def _fitted_quantile_ends(rows: ModelRows, coverage: float
                          ) -> tuple[QuantileEnds | None, str]:
    """For a skewed number Target, the two quantile fits on Training rows that every model
    shares; None otherwise, with the sentence saying why where the fits were tried and didn't
    converge."""
    with warnings.catch_warnings():
        warnings.filterwarnings("error", category=IterationLimitWarning)
        try:
            return quantile_ends_of(rows, "full", coverage=coverage), ""
        except IterationLimitWarning:
            return None, QUANTILE_ENDS_UNFIT


def _quantile_ends_record(ends: QuantileEnds | None) -> dict[str, list[float]] | None:
    """The quantile fits' coefficients, every digit, for the Confirmation step to rebuild
    them from without fitting again."""
    if ends is None:
        return None
    return {"lower": ends.lower.estimator.tolist(), "upper": ends.upper.estimator.tolist()}


def _saved_quantile_ends_of(rows: ModelRows, setup: dict[str, object]
                            ) -> QuantileEnds | None:
    """The quantile fits the models step saved in `setup`, rebuilt from their coefficients."""
    saved = setup.get("quantile_ends")
    if saved is None:
        return None
    return QuantileEnds(**{
        end: quantile_model_of(f"quantile_{end}", rows, "full",
                                pd.DataFrame({"coefficient": saved[end]}))
        for end in ("lower", "upper")})


def _predicted_ends_of(ends: QuantileEnds | None, rows: ModelRows, positions: np.ndarray
                       ) -> tuple[np.ndarray, np.ndarray] | None:
    """The quantile fits' two ends predicted on the rows at `positions`, or None."""
    if ends is None:
        return None
    return ends.predict(rows, positions)


def _calibrations_of(rows: ModelRows, predictions: dict[str, np.ndarray],
                     positions: np.ndarray, grouping: pd.DataFrame | None, coverage: float,
                     ends: tuple[np.ndarray, np.ndarray] | None
                     ) -> dict[str, ConformalIntervals | ConformalSets]:
    """Each model's calibration on the Validation rows at `positions`, where `predictions`
    are its predictions: an interval for a number Target, a set for a Target of classes."""
    actual = rows.values[positions]
    if rows.target_type in NUMBER_TYPES:
        return {name: calibrate_intervals(actual, predicted, coverage=coverage,
                                          grouping=grouping, quantile_ends=ends)
                for name, predicted in predictions.items()}
    labels = np.asarray(rows.classes, dtype=object)[actual.astype(np.intp)]
    return {name: calibrate_sets(labels, _chances_of(rows.classes, predicted),
                                 coverage=coverage, grouping=grouping)
            for name, predicted in predictions.items()}


def _coverage_hits_of(calibration: ConformalIntervals | ConformalSets, actual: np.ndarray,
                      predicted: np.ndarray, classes: list[str],
                      grouping: pd.DataFrame | None,
                      ends: tuple[np.ndarray, np.ndarray] | None) -> np.ndarray:
    """Whether each row's actual outcome falls in its calibrated interval or set. An interval
    whose lower end passes its upper end is empty and holds nothing. A class is in a row's
    set where its chance reaches the row's calibrated threshold, as `prediction_sets` keeps
    it; `actual` holds each row's class by its position in `classes`."""
    if isinstance(calibration, ConformalIntervals):
        bounds = calibration.intervals(predicted, grouping=grouping, quantile_ends=ends)
        return (bounds["lower"].to_numpy() <= actual) & (actual <= bounds["upper"].to_numpy())
    thresholds, _ = calibration.calibration.scores_for(len(actual), grouping)
    chances = _chances_of(classes, predicted).to_numpy()
    return chances[np.arange(len(actual)), actual.astype(np.intp)] >= -thresholds


def _chances_of(classes: list[str], predicted: np.ndarray) -> pd.DataFrame:
    """A model's chances of each class as columns named by class: a yes/no model predicts
    the chance of yes alone."""
    if predicted.ndim == 1:
        return pd.DataFrame({classes[0]: 1 - predicted, classes[1]: predicted})
    return pd.DataFrame(predicted, columns=classes)


def _prediction_intervals_artifact(rows: ModelRows,
                                   calibrations: dict[str, ConformalIntervals | ConformalSets],
                                   grouping: pd.DataFrame | None, coverage: float, *,
                                   validation_rows: int, uses_ends: bool,
                                   unfit: str) -> ArtifactData:
    """One row per model pooled, then one per level of each Grouping column. Each row gives
    the Validation rows, whether the level uses the pooled value for having too few, and the
    value. For a number Target the value is a half width, or a widening of the fitted
    quantile ends; for a Target of classes it is a chance threshold. `unfit` says why a
    skewed Target's quantile fits weren't used."""
    number = rows.target_type in NUMBER_TYPES
    value = "half_width" if number else "threshold"
    sign = 1 if number else -1
    counts = {} if grouping is None else {name: _level_counts_of(grouping[name])
                                          for name in grouping}
    tables = []
    for model, calibrated in calibrations.items():
        calibration = calibrated.calibration
        pooled = sign * calibration.pooled
        tables.append(pd.DataFrame({"model": [model], "grouping_column": [""], "level": [""],
                                    "validation_rows": [validation_rows],
                                    "uses_pooled": [False], value: [pooled]}))
        for name, scores in calibration.by_group.items():
            labels = _level_labels_of(pd.Series(scores.index))
            small = scores.isna().to_numpy()
            tables.append(pd.DataFrame({
                "model": model, "grouping_column": name, "level": labels.to_numpy(),
                "validation_rows": counts[name].reindex(labels, fill_value=0).to_numpy(),
                "uses_pooled": small,
                value: np.where(small, pooled, sign * scores.to_numpy(dtype=float))}))
    table = (pd.concat(tables, ignore_index=True) if tables
             else pd.DataFrame(columns=[*PREDICTION_INTERVAL_COLUMNS, value]))
    table.insert(5, "target_coverage", coverage)
    if number:
        table["quantile_ends"] = uses_ends
    kind = _interval_kind(rows.target_type)
    how = "each model's chance of the actual class"
    if uses_ends:
        how = ("the misses from two quantile fits on the Training rows, shared by every "
               "model, since the Target is skewed")
    elif number:
        how = "each model's absolute misses"
    caption = (f"Each model's prediction {kind}, calibrated on the Validation part from {how} "
               f"to cover {percent_text(coverage)} of outcomes: pooled, and for each level of "
               "each Grouping column with at least "
               f"{number_text(MIN_LEVEL_VALIDATION_ROWS)} Validation rows, the pooled value "
               f"otherwise. {unfit}").strip()
    return _table_artifact(artifact_id_of(PREDICTION_INTERVALS, rows.target),
                           f"The prediction {kind}s of {rows.target}'s models", table, caption)


def _level_counts_of(values: pd.Series) -> pd.Series:
    """Each level's Validation rows, indexed by its label."""
    return _level_labels_of(values).value_counts()


def _level_labels_of(levels: pd.Series) -> pd.Series:
    """Each level as a Segment names it, a missing value as "missing"."""
    return levels.astype(str).where(levels.notna(), "missing")


def _time_blocked(profile: dict[str, object]) -> bool:
    """Whether the Split cut by time, so a Confirmation shortfall may be drift."""
    method = profile["split_method"]
    if method in TIME_SPLITS:
        return True
    return method == "auto" and profile["split_date"] is not None
