"""explore's `models` step (a Decision): the models on every Predictor offered ("full") and
on those the pruning Decisions keep ("pruned"), scored on the Validation part, with each
view's leaderboard, the checks that propose more models, the fills, each fit's details and
Model card, and the curves; and the models fitted again, with the same rows, lists and seed,
for the steps after it (`steps_explore` describes the Workflow whole).
"""

from __future__ import annotations

import warnings
from collections.abc import Iterator
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tools.sm_exceptions import IterationLimitWarning

from . import bayesian_network, intervals, understanding
from .artifacts import artifact_id_of, artifact_of, json_number_of
from .cache import read_column_index
from .conformal import (
    MIN_LEVEL_VALIDATION_ROWS, ConformalIntervals, ConformalSets, QuantileEnds,
    calibrate_intervals, calibrate_sets, quantile_ends_of,
)
from .graph import read_causal_graph
from .lineage import decision_in, lineage_of, read_lineage, standing_ids_under, stands
from .missing_data import FILL_PROPOSAL_PREFIX, fill_costs_of, fill_proposal_of, filled_n_text
from .model_cards import model_card_of
from .records import (
    ArtifactData, LineageEntry, ModelToWrite, Proposal, Sample, StepInputs, StepResult,
)
from .refusals import refuse
from .run_file import FILLS, OUT
from .run_plan import BASELINE_ROW, BEST, add_result, best_of_latest_run, column_types_of
from .run_summary import model_sizes_of
from .segments import leaderboard_of, leaderboard_slots_of, ranking_measures_of, ranking_rule_of
from .steps_explore import (
    MODELS_PROFILE, NOT_COMPARED_ROWS, SEED, WITH_INTERACTIONS, _check_suite_names,
    _columns_at, _every_predictor_in, _predictor_sets_of, _profile_of, _table_artifact,
    _targets_of, _whose_of,
)
from .steps_explore_features import (
    _replay_rote_feature, _rote_features_of, _rote_inputs, _saved_feature_recipes,
    _with_rote_features,
)
from .steps_explore_interactions import (
    _check_plain_alongside, _keep_interaction_models, _read_interaction_sources,
    _replayed_interactions, _with_interaction_fits,
)
from .steps_explore_model_rows import (
    _ExploreNetwork, _explore_network_of, _fit_model_rows, _generated_model_names,
    _left_out_column_of, _model_columns_of, _model_rows_from, _network_columns_of,
    _network_comparison_rows, _saved_feature_names, _weight_column_name, _weight_column_of,
    _weights_sentence_of,
)
from .suite_models import (
    EXPLANATORY_ROWS, MODEL_PROPOSAL_PREFIX, MODELS, NUMBER_TYPES, QUANTILE_ROWS,
    FittedModel, ModelFits, ModelRows, ModelScores, complete_rows_sentence,
    elastic_net_inference_of, fill_lineage_of, fill_training_rows_of, fills_table_of,
    _quantile_model_of, model_checks_of, model_name_of, model_proposals_of, model_row,
    pooling_lineage_of, validation_scores_of,
)
from .text import number_text, percent_text


PRUNING_STEP = "collinearity_and_pruning"
MODEL_CURVE_DATA = "test:model-curve"
LEARNING_CURVE_DATA = "test:learning-curve"
OPTIONAL_MODEL_PROPOSAL_PREFIXES = (MODEL_PROPOSAL_PREFIX, FILL_PROPOSAL_PREFIX)
# The table of the Training rows each Predictor costs, which a fill Proposal cites.
FILL_COSTS = "table:fill-costs"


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
    for _, found in _model_results_of(inputs):
        add_result(result, found)
    return result


def _model_results_of(inputs: StepInputs) -> Iterator[tuple[str, StepResult]]:
    """Yield one Target's fits and scores at a time so the runner can release each fit."""
    _check_suite_names(inputs.run_file["suite"]["add"])
    only, best_from = _chosen_models_of(inputs)
    for target in _targets_of(inputs):
        yield target, _models_of(inputs, target, only=only, best_from=best_from)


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
    types = {target: _profile_of(inputs.earlier, target)["target_type"]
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


def _models_of(inputs: StepInputs, target: str, *, only: dict[str, list[str]] | None,
               best_from: str | None) -> StepResult:
    """One Target's models, on every Predictor offered and on those its pruning Decisions
    keep, scored on the Validation part, with their checks and Proposals: every default, or,
    where `only` gives the Target's list, only those (`best_from` naming the earlier run
    "best" read them from)."""
    profile = _profile_of(inputs.earlier, target)
    pruning = [proposal for proposal in inputs.earlier[PRUNING_STEP].proposals
               if proposal.id.startswith(f"prune:{target}:")]
    sets, entries = _predictor_sets_of(inputs, profile, pruning)
    added = _added_models_of(inputs.run_file, target)
    chosen = None if only is None else only[target]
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
    rows, fits = _with_interaction_fits(
        inputs, profile, columns, rows, setup, result, network)
    result.sizes.update(model_sizes_of(rows, fits.fits))
    result.sizes.update(network.sizes)
    if rows.graph_rows is not None:
        setup["causal_graph"] = network.version
    return _scored_models_of(inputs, profile, rows, fits, setup, result, pruning,
                             fill_proposal, filled_by, network)


def _scored_models_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                      fits: ModelFits, setup: dict[str, object], result: StepResult,
                      pruning: list[Proposal], fill_proposal: _FillProposal | None,
                      filled_by: str | None, network: _ExploreNetwork) -> StepResult:
    """Score the surviving fits and save the evidence and settings later steps replay."""
    target = rows.target
    scores = validation_scores_of(fits.fits, rows, SEED, keep_ranking_draws=True)
    leaderboards = _leaderboard_artifacts(leaderboard_slots_of(inputs.run_file), rows, scores)
    if setup.get("interaction_models"):
        leaderboards = [_check_plain_alongside(board, setup["interaction_models"])
                        for board in leaderboards]
    mapped = _mapped_model_names_of(scores, [artifact.data for artifact in leaderboards])
    setup["ranking_draws"] = _saved_ranking_draws(scores, mapped)
    ends, unfit = _fitted_quantile_ends(rows, float(inputs.run_file["suite"]["coverage"]))
    setup["quantile_ends"] = _quantile_ends_record(ends)
    result.artifacts.append(_model_setup_artifact(rows, setup))
    result.artifacts.append(_model_score_table_of(target, rows, scores, rows.predictor_sets))
    result.artifacts.extend(_score_details_of(rows, scores))
    result.artifacts.extend(leaderboards)
    add_result(result, _model_details_of(inputs.run_file, rows, fits, scores))
    add_result(result, _fills_result(rows, fill_proposal, filled_by))
    result.artifacts.append(_prediction_intervals_of(inputs, profile, rows, fits, scores,
                                                     ends, unfit))
    result.artifacts.extend(_model_evidence_of(
        inputs, profile, rows, fits, chosen=setup["only"], entries=result.lineage_entries,
        leaderboard=leaderboards[0], clusters=[proposal.columns for proposal in pruning]))
    result.artifacts.extend(_learning_evidence_of(inputs, profile, rows, fits, network))
    result.study_items.extend(ModelToWrite(target=target, fit=fit) for fit in fits.fits)
    return result


def _model_setup_artifact(rows: ModelRows, setup: dict[str, object]) -> ArtifactData:
    """The model and feature settings the later steps need to reproduce the fits."""
    target = rows.target
    return ArtifactData(
        id=artifact_id_of(MODELS_PROFILE, target), kind="test result",
        title=f"The models of {target}: their Predictors and the models added",
        caption=("The Predictor lists, the settings for their features and missing value "
                 "fills, the model choices and settings, and the weight column when used. "
                 "Later steps use these to reproduce the fits and check the ranking using "
                 "the saved scores from Validation resamples."),
        n=int((rows.part >= 0).sum()), data=setup)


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


def _model_evidence_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                       fits: ModelFits, *, chosen: list[str] | None,
                       entries: list[LineageEntry], leaderboard: ArtifactData,
                       clusters: list[list[str]]) -> list[ArtifactData]:
    """Build the cards and best model's curves, reading one model's importance at a time."""
    lineage = [*read_lineage(inputs.study_folder / str(profile["dataset"]))[0], *entries]
    graph_pool = _pooled_levels_id(rows.target, bayesian_network.MODEL)
    suite_pool = _pooled_levels_id(rows.target)
    artifacts = []
    board = leaderboard.data
    best = "" if board.empty else str(board.iloc[0]["model"])
    for fit in fits.fits:
        fitted_rows, excluded = rows, graph_pool
        if fit.row == bayesian_network.MODEL:
            fitted_rows, excluded = rows.graph_rows, suite_pool
        steps = {}
        for name in fit.predictors:
            steps[name] = [entry.reason for entry in lineage_of(lineage, name)
                           if entry.artifact_id != excluded]
        importance = understanding.permutation_importances_of(
            fit, fitted_rows, clusters=clusters)
        artifacts.append(model_card_of(
            fit, fitted_rows, chosen_by_only=chosen is not None and fit.row in chosen,
            lineage=steps, transforms=profile["transform_changes"], importances=importance))
        if fit.name == best:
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
    made = _saved_feature_recipes(setup)
    if made:
        sources = []
        for feature in made:
            sources.extend(feature.sources)
        context = _rote_inputs(study_folder, profile, columns, sources)
        for feature in made:
            columns.update(_replay_rote_feature(context, feature))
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
            refuse("The fitted interactions could not be rebuilt. " + " ".join(replay.warnings))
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
    Predictor, the Decision that added it named; and the fill Proposal, citing the rows each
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
    if proposal is not None:
        result.artifacts.append(proposal.costs)
        result.proposals.append(proposal.proposal)
    return result


def _leaderboard_artifacts(size: int, rows: ModelRows,
                           scores: ModelScores) -> list[ArtifactData]:
    """Each view's leaderboard (`segments.leaderboard_of`): every model the Validation
    `scores` compare, best first, over the rows they read, with its family, its measures and
    their intervals, and which of them the Confirmation part checks, the top `size` slots
    deciding how far down a family's best is checked; its caption says how many of those rows
    hold a filled value, where any does."""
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
    filled_sentence = _filled_n_sentence_of(rows, scores)
    artifacts = []
    for label in labels:
        view = compared[classes[compared.index] == label]
        candidates = pd.DataFrame({"model": view["model"].to_numpy(),
                                   "family": [model_row(row).family for row in view["row"]]})
        candidates[measures] = view[measures].to_numpy()
        board = leaderboard_of(candidates, size=size, yes_no=yes_no)
        caption = (f"Every model compared on the Validation part, best first by "
                   f"{ranking_rule_of(yes_no)}, each with its "
                   f"{intervals.level_text(rows.level)} interval and its family. "
                   "tied_with_winner marks a model whose interval overlaps the winner's; "
                   "family_best, the best of each family; and "
                   "checked_on_confirmation, the winner and the best of each other family in "
                   f"the top {number_text(min(size, len(board)))}, which the Confirmation "
                   "part scores.")
        if filled_sentence:
            caption = f"{caption} {filled_sentence}"
        artifacts.append(ArtifactData(
                id=artifact_id_of("table:leaderboard", rows.target, label), kind="table",
                title=f"The leaderboard of {_whose_of(rows.target, label)}: every compared "
                "model, best first", n=len(scores.positions), data=board, caption=caption))
    return artifacts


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
               f"predicted class is {predicted}. Choosing it from what each kind of miss costs "
               "isn't done yet: that comes in a later version of the Toolbox.")
    if rows.weights is not None:
        caption += (" The counts are rows as they are, not weighted by the Split's stratum "
                    "weights as the scores are, so a recall here may differ a little from "
                    "the scores'.")
    return caption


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
                      setup: dict[str, object], level: float) -> _ExploreNetwork:
    """Refit the graph recorded by the models step, even if a newer version now exists."""
    version = setup.get("causal_graph")
    if version is None:
        return _ExploreNetwork()
    types = column_types_of(read_column_index(study_folder / profile["dataset"]))
    graph = read_causal_graph(study_folder, version)
    return _explore_network_of(study_folder, profile, graph, types, level, setup["settings"])


def _rows_and_fits_of(columns: dict[str, pd.Series], profile: dict[str, object],
                      sets: dict[str, list[str]], added: list[str], level: float,
                      quantile_coefficients: dict[str, pd.DataFrame] | None = None, *,
                      only: list[str] | None = None, settings: dict[str, object],
                      fills: dict[str, str], generated: frozenset[str] = frozenset(),
                      unpooled: frozenset[str] = frozenset(),
                      network: _ExploreNetwork | None = None
                      ) -> tuple[ModelRows, ModelFits]:
    """The rows the Target's models read from `columns` (`_model_columns_of`), every
    part's, their missing values filled as `fills` says, with the rows the Split left out
    (`split_left_out`, where the Clean dataset has it) taken out and counted apart, each
    row's stratum weight (`split_stratum_weight`, where it has it) weighting every overall
    score, and the models fitted on them: the same each time, given the same lists. Where
    `quantile_coefficients` is given, each quantile model is rebuilt from its table there, not
    fitted again. Every interval on the rows is at confidence `level`. Where `only` lists the
    models suite.only chose, only those, the models `added` and the baseline are kept. Each
    fit reads its settings from `settings`, the Run file's `suite.settings`."""
    rows = _model_rows_from(columns, profile, sets, level, settings, fills, seed=SEED,
                            generated=generated, unpooled=unpooled)
    return _fit_model_rows(rows, added, only, quantile_coefficients, network)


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
    return _model_rows_from(columns, profile, sets, level, setup["settings"], setup["fills"],
                            seed=seed, generated=_generated_model_names(setup),
                            unpooled=_saved_feature_names(saved, "quantile bins"))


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
                      scores: ModelScores) -> StepResult:
    """What the models show beside their scores: the rows read, the levels pooled, the checks
    and their Proposals, the warnings, each model's coefficients or tree, the combinations
    the trees suggest, the calibration curves, and the samples fitted on."""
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
    if fits.warnings:
        result.artifacts.append(_table_artifact(
                artifact_id_of("table:model-warnings", target),
                f"Warnings from fitting {target}'s models",
                pd.DataFrame({"warning": fits.warnings}),
                "Each fit refused or warned about, with what to do "
                "instead."))
    result.artifacts.extend(_fit_tables_of(rows, fits))
    result.artifacts.extend(_combination_artifacts(run_file, target, fits))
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


def _fit_tables_of(rows: ModelRows, fits: ModelFits) -> list[ArtifactData]:
    """Each explanatory model's coefficients, each shallow tree's nodes, and the elastic
    net's intervals from the Validation part."""
    target = rows.target
    artifacts = []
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
            artifacts.append(_table_artifact(
                    artifact_id_of("table:elastic-net-intervals", target, fit.name),
                    f"Intervals for the terms {fit.name} kept",
                    elastic_net_inference_of(fit, rows),
                    "The terms elastic net kept, refitted by least squares on "
                    "the Validation part, which played no part in picking "
                    "them, with HC3 standard errors."))
    return artifacts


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


def _rows_and_fits_again_of(inputs: StepInputs, profile: dict[str, object]) -> tuple[ModelRows,
                                                                           ModelFits]:
    """The Target's models fitted again from the models step's lists of Predictors and models
    added, at the run's confidence level; each quantile model, the slowest to fit, is
    rebuilt from the coefficients the models step fitted, which gives the same predictions,
    since a prediction reads only the coefficients."""
    setup = artifact_of(inputs.earlier["models"],
                        artifact_id_of(MODELS_PROFILE, profile["target"])).data
    saved = setup.get("features", [])
    level = intervals.confidence_of(inputs.run_file)
    network = _saved_network_of(inputs.study_folder, profile, setup, level)
    rows, fits = _rows_and_fits_of(
                             _replay_model_columns(inputs.study_folder, profile, setup,
                                                   level=level),
                             profile, setup["predictor_sets"],
                             setup["added"], level,
                             _quantile_coefficients_of(inputs.earlier["models"],
                                                       profile["target"],
                                                       setup["predictor_sets"]),
                             only=setup["only"], settings=setup["settings"],
                             fills=setup["fills"], generated=_generated_model_names(setup),
                             unpooled=_saved_feature_names(saved, "quantile bins"),
                             network=network)
    return rows, _keep_interaction_models(fits, setup)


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


# --- Prediction intervals ---------------------------------------------------------------------


PREDICTION_INTERVALS = "table:prediction-intervals"
# The Split shapes that cut by time, where a Segment short of its coverage may have drifted.
TIME_SPLITS = ("forward_cycles", "blocked_season")
QUANTILE_ENDS_UNFIT = ("The Target is skewed, but the two quantile regressions fitting its low "
                       "and high ends on the Training rows didn't converge, so each interval is "
                       "the model's own prediction plus or minus a half width calibrated from "
                       "its absolute misses on the Validation part.")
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
    grouping = _grouping_table(pd.DataFrame(_columns_at(inputs.study_folder, profile, names,
                                                        scores.positions)), names)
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
        end: _quantile_model_of(f"quantile_{end}", rows, "full",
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
    value = "quantile" if number else "threshold"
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
    table.insert(5, "coverage", coverage)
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
