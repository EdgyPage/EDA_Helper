"""explore's `models` step (a Decision): for each Target, the search of every row of the Clean
dataset (`steps_explore_search.search_branch`), whose models are then scored on the Validation
part, with each view's leaderboard, the checks that propose more models, the fills, each fit's
details and Model card, the curves, and the decision from the stated costs. This module holds
the order of that work; each part of it is in its own `steps_explore_model_*` module, and the
search is in `steps_explore_search`. Later steps read the models back or fit them again on the
same rows, lists and seed (`steps_explore_model_replay`; `steps_explore` describes the Workflow
whole).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace

from . import bayesian_network
from .artifacts import artifact_id_of, artifact_of
from .branch import Branch
from .clean_dataset import TRAINING
from .fit_numbers import numbered_fits
from .missing_data import FILL_PROPOSAL_PREFIX
from .records import ArtifactData, ModelToWrite, StepInputs, StepResult
from .run_plan import add_result
from .run_summary import SEARCH_PROFILE
from .steps_explore import (
    MODELS_PROFILE, SEED, _branch_of, _check_suite_names, _predictor_sets_of, _profile_of,
    _targets_of,
)
from .steps_explore_model_cards import (
    _fitted_with_of, _learning_evidence_of, _measure_model_evidence,
)
from .steps_explore_model_costs import _cost_decision_result
from .steps_explore_model_details import (
    _model_details_of, _model_score_table_of, _score_details_of,
)
from .steps_explore_model_fills import _fills_result
from .steps_explore_model_intervals import _ends_fitted_on, _prediction_intervals_of
from .steps_explore_model_leaderboards import (
    _leaderboards_of, _mapped_model_names_of, _models_shown_of, _saved_ranking_draws,
)
from .steps_explore_model_rows import FitCheckpoints, _part_positions_of, _without_refusals
from .steps_explore_model_sizes import (
    _leading_measure_of, _predictor_counts_of, _size_group_tables_of, _with_sizes,
)
from .steps_explore_model_statistics import add_model_statistics
from .steps_explore_model_time_to_event import _time_to_event_models_of
from .steps_explore_node_gains import _graph_nodes_of, _node_gains_of
from .steps_explore_run_log import log_models
from .steps_explore_run_log_search import cards_of
from .steps_explore_search import (
    SearchedBranch, chosen_models_of, pruning_of, search_branch,
)
from .steps_explore_search_fits import keep_final_losses
from .steps_explore_search_rounds import _ruled_out_artifacts
from .suite_models import (
    MODEL_PROPOSAL_PREFIX, FittedModel, ModelFits, ModelRows, ModelScores, model_row,
    validation_scores_of,
)


OPTIONAL_MODEL_PROPOSAL_PREFIXES = (MODEL_PROPOSAL_PREFIX, FILL_PROPOSAL_PREFIX)


def models(inputs: StepInputs) -> StepResult:
    """The full and pruned models, scored on the Validation part: every default, or only
    those the Run file's `suite.only` chooses."""
    result = StepResult()
    with numbered_fits():
        for _, found in _model_results_of(inputs, FitCheckpoints(run_folder=None)):
            add_result(result, found)
    return result


def _model_results_of(inputs: StepInputs, saved: FitCheckpoints
                      ) -> Iterator[tuple[str, StepResult]]:
    """Yield one Target's fits and scores at a time so the runner can release each fit. The
    plain fits and the search's read back each fit kept in `saved` under its design, and keep
    those they make (D13)."""
    _check_suite_names(inputs.run_file["suite"]["add"])
    for target in _targets_of(inputs):
        yield target, _models_of(inputs, target, saved=saved)


def _models_of(inputs: StepInputs, target: str, *, saved: FitCheckpoints) -> StepResult:
    """`_branch_models_of` the Target's one branch, each fit of it numbered as the branch's."""
    branch = _branch_of(_profile_of(inputs.earlier, target))
    with numbered_fits(saved.run_folder, branch):
        return _branch_models_of(inputs, branch, saved)


def _branch_models_of(inputs: StepInputs, branch: Branch, saved: FitCheckpoints) -> StepResult:
    """One Target's models: the search of every row (`search_branch`), reading the columns the
    Causal graphs let the Target use, where the Run file names any, scored on the Validation
    part, with their checks and Proposals. A time-to-event Target has no search:
    its models are the baseline and cox (`_time_to_event_models_of`). The plain fits and the
    search read back and keep their fits in `saved`."""
    target = branch.target
    profile = _profile_of(inputs.earlier, target)
    if profile["time_to_event"] is not None:
        sets, entries = _predictor_sets_of(inputs, profile, pruning_of(inputs, target), branch)
        chosen, _ = chosen_models_of(inputs, branch)
        return _time_to_event_models_of(inputs, profile, sets, entries, chosen)
    searched = search_branch(inputs, branch, saved)
    scores = _add_scores(inputs, profile, searched)
    keep_final_losses(searched.rows, searched.fits.fits, scores)
    _keep_final_fits(searched)
    log_models(inputs, profile, searched)
    add_model_statistics(inputs, profile, searched.rows, scores, searched.fits.fits,
                         cards_of(searched.result), searched.result)
    return searched.result


def _keep_final_fits(searched: SearchedBranch) -> None:
    """Keep the designs of the graph's fit and the searched fits that survived scoring,
    under their final names. The other fits were kept as they were made."""
    rows, records = searched.rows, searched.kept_fits
    candidates = {item["name"]: item for item in searched.record["search"]["candidates"]}
    for item in searched.result.study_items:
        if not isinstance(item, ModelToWrite):
            continue
        fit = item.fit
        candidate = candidates.get(fit.name)
        if fit.row == bayesian_network.MODEL:
            records.write(model_row(fit.row), rows.graph_rows, fit.predictor_set,
                          (fit, list(searched.network.warnings)))
        elif candidate is not None:
            records.write(model_row(fit.row), rows, fit.predictor_set, (fit, []),
                          candidate=candidate)


def _add_scores(inputs: StepInputs, profile: dict[str, object],
                searched: SearchedBranch) -> ModelScores:
    """Add the scores of a searched branch's fits, and what is read from them, to its `result`,
    and the settings later steps replay to its `record`. The surviving fits, the plain fit's
    and the search's, are scored together. The coefficients, trees and learning curves are the
    plain fit's. A fit the search refused (`refusals` of its record) isn't scored. One its
    `rounds` ruled out (the record's `ruled_out`) is scored and shown, but has no rank, isn't
    saved and is left out of the later steps. Permutation importance is measured for the models
    in the leaderboards' shown slots and the fits the rounds read. Where the search ran with
    its rounds, what they ruled out and the record of every Predictor are saved too. Gives the
    scores."""
    rows, setup, result = searched.rows, searched.record, searched.result
    fits, rounds = searched.fits, searched.rounds
    refused = setup.get("refusals", {})  # so far, only by k-nearest neighbours' own check
    scores = validation_scores_of(_without_refusals(fits, refused).fits, rows, SEED,
                                  keep_ranking_draws=True)
    refusals = refused | scores.refusals
    if refusals:
        fits = _with_refusals_recorded(fits, refusals, setup, result, rows.target)
    scored = _without_refusals(fits, refusals)
    scored_plain = _without_refusals(searched.plain_fits, refusals)
    ruled_out = {} if rounds is None else rounds.ruled_out
    if ruled_out:
        setup["ruled_out"] = ruled_out
    leaderboards = _sized_leaderboards_of(inputs, searched, fits, scores)
    setup["ranking_draws"] = _saved_ranking_draws(scores, _mapped_model_names_of(
        scores, [artifact.data for artifact in leaderboards]))
    ends, unfit = _ends_fitted_on(rows, float(inputs.run_file["suite"]["coverage"]), setup)
    result.artifacts.extend([
        _model_setup_artifact(rows, setup), _model_score_table_of(rows, scores),
        *_score_details_of(rows, scores), *leaderboards])
    add_result(result, _model_details_of(inputs.run_file, rows, scored, scores, scored_plain))
    decided = _cost_decision_result(inputs, profile, rows, scores, leaderboards)
    add_result(result, decided)
    add_result(result, _fills_result(rows, searched.fill_proposal, searched.filled_by))
    calibrated = _prediction_intervals_of(inputs, profile, rows, scored, scores, ends, unfit)
    result.artifacts.extend([calibrated, *_size_group_tables_of(rows, scores, leaderboards),
                             *_node_gains_of(inputs, profile, rows, scored.fits, scores,
                                             leaderboards, setup, result.lineage_entries)])
    importances = {} if rounds is None else rounds.importances
    if rounds is not None:
        pick = str(leaderboards[0].data["model"].iloc[0])
        result.artifacts.extend(_ruled_out_artifacts(
            inputs, rows, rounds, scored, scores, searched.clusters, pick=pick))
    settings_of = {item["name"]: item["settings"] for item in setup["search"]["candidates"]}
    result.artifacts.extend(_measure_model_evidence(
        inputs, profile, rows, fits, refusals=ruled_out | refusals, chosen=setup["only"],
        entries=result.lineage_entries, leaderboard=leaderboards[0], clusters=searched.clusters,
        shown=_models_shown_of(inputs, leaderboards), importances=importances,
        fitted_with=_fitted_with_of(profile, setup, decided, calibrated),
        searched=settings_of, network=searched.network,
        measured_then_dropped=set() if rounds is None else rounds.measured_then_dropped,
        refused_by_neighbour_check=set(refused)))
    # The cards measured the importance of every model that could be the chosen one.
    result.artifacts.extend([
        *_graph_nodes_of(profile, rows, scored.fits, scores, leaderboards, setup,
                         result.lineage_entries, importances),
        *_learning_evidence_of(inputs, profile, rows, scored_plain, searched.network)])
    result.study_items.extend(_models_to_write_of(
        _without_refusals(scored, ruled_out).fits, rows, settings_of))
    return scores


def _sized_leaderboards_of(inputs: StepInputs, searched: SearchedBranch, fits: ModelFits,
                           scores: ModelScores) -> list[ArtifactData]:
    """The leaderboards of a searched branch's `scores`, each with the number of Predictors
    every one of its `fits` reads."""
    rows, setup = searched.rows, searched.record
    counts = _predictor_counts_of(fits.fits, rows.fills, setup)
    return [_with_sizes(board, counts, _leading_measure_of(rows))
            for board in _leaderboards_of(inputs, rows, searched.plain_fits, fits, scores,
                                          setup)]


def _models_to_write_of(fits: list[FittedModel], rows: ModelRows,
                        searched: dict[str, dict[str, object]]) -> list[ModelToWrite]:
    """Each of `fits` with the rows it was fitted on, for the runner to save. A searched fit's
    rows hold its own settings, which `searched` gives by its name."""
    written = []
    for fit in fits:
        fitted_rows = rows
        if fit.name in searched:
            fitted_rows = replace(rows, settings={**rows.settings, fit.row: searched[fit.name]})
        written.append(ModelToWrite(target=rows.target, fit=fit, rows=fitted_rows))
    return written


def _with_refusals_recorded(fits: ModelFits, refusals: dict[str, str],
                            setup: dict[str, object], result: StepResult,
                            target: str) -> ModelFits:
    """Record the `refusals` in `setup`, and the candidates they drop in the Target's search
    path. Gives `fits`, with those candidates among its warnings where there is no path."""
    setup["refusals"] = refusals
    skipped = _drop_refused_candidates(setup["search"], refusals)
    path = artifact_of(result, artifact_id_of(SEARCH_PROFILE, target), missing_ok=True)
    if path is None:
        # A pinned model of a Target that had no search has no path.
        return replace(fits, warnings=[*fits.warnings, *skipped])
    if skipped:
        path.data.setdefault("skipped", []).extend(skipped)
    return fits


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
        searched["taken"].pop(name, None)
        skipped.append(f"{name} was skipped. {refusals[name]}")
    searched["candidates"] = kept
    return skipped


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
        n=len(_part_positions_of(rows, TRAINING)), data=setup)
