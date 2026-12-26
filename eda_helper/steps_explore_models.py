"""explore's `models` step (a Decision): the models on every Predictor offered ("full") and
on those the pruning Decisions keep ("pruned"), scored on the Validation part, with each
view's leaderboard, the checks that propose more models, the fills, each fit's details and
Model card, the curves, and the decision from the stated costs. This module holds the order
of that work; each part of it is in its own `steps_explore_model_*` module, and the guided
search is in `steps_explore_search`. Later steps read the models back or fit them again on
the same rows, lists and seed (`steps_explore_model_replay`; `steps_explore` describes the
Workflow whole).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace

from . import bayesian_network, intervals
from .artifacts import artifact_id_of, artifact_of
from .clean_dataset import TRAINING
from .conformal import QuantileEnds
from .run_log.lineage import standing_ids_under
from .missing_data import FILL_PROPOSAL_PREFIX
from .records import ArtifactData, ModelToWrite, StepInputs, StepResult
from .run_file import OUT
from .run_plan import BEST, BLANKET_SOURCE, add_result, best_of_latest_run
from .run_summary import SEARCH_PROFILE, model_sizes_of
from .steps_explore import (
    MODELS_PROFILE, SEED, TIME_TO_EVENT_TYPE, _check_suite_names, _predictor_sets_of,
    _profile_of, _targets_of,
)
from .steps_explore_features import _rote_features_of, _with_rote_features
from .steps_explore_interactions import _with_interaction_fits
from .steps_explore_model_cards import (
    _fitted_with_of, _learning_evidence_of, _measure_model_evidence,
)
from .steps_explore_model_costs import _cost_decision_result
from .steps_explore_model_details import (
    _model_details_of, _model_score_table_of, _score_details_of,
)
from .steps_explore_model_fills import (
    _FillProposal, _fill_proposal_of, _fills_of, _fills_result,
)
from .steps_explore_model_intervals import (
    _fitted_quantile_ends, _prediction_intervals_of, _quantile_ends_record,
)
from .steps_explore_model_leaderboards import (
    _leaderboards_of, _mapped_model_names_of, _models_shown_of, _saved_ranking_draws,
)
from .steps_explore_model_rows import (
    FitCheckpoints, TargetFits, _ExploreNetwork, _model_columns_of, _model_rows_from,
    _named_network_of, _part_positions_of, _saved_feature_names, _weight_column_of,
    _without_refusals,
)
from .steps_explore_model_sizes import (
    _leading_measure_of, _predictor_counts_of, _size_group_tables_of, _with_sizes,
)
from .steps_explore_model_time_to_event import _time_to_event_models_of
from .steps_explore_node_gains import _node_gains_of
from .steps_explore_run_log import log_models
from .steps_explore_search import _with_search
from .steps_explore_search_rounds import _Rounds, _ruled_out_artifacts
from .suite_models import (
    MODELS, MODEL_PROPOSAL_PREFIX, TIME_TO_EVENT, FittedModel, ModelFits, ModelRows,
    model_row, validation_scores_of,
)


PRUNING_STEP = "collinearity_and_pruning"
RUN_PLAN_STEP = "run_plan_proposal"
OPTIONAL_MODEL_PROPOSAL_PREFIXES = (MODEL_PROPOSAL_PREFIX, FILL_PROPOSAL_PREFIX)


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
                                            columns, saved, clusters,
                                            blanket_source=_blanket_source_of(inputs, target))
    result.artifacts.extend(path)
    result.sizes.update(model_sizes_of(rows, fits.fits))
    result.sizes.update(network.sizes)
    if rows.graph_rows is not None:
        setup["causal_graph"] = network.version
    scored = _scored_models_of(inputs, profile, rows, (plain, fits), setup, result, clusters,
                               fill_proposal, filled_by, network, rounds)
    _keep_final_fits(records, scored, rows, setup, network)
    log_models(inputs, profile, rows, setup, scored)
    return scored


def _blanket_source_of(inputs: StepInputs, target: str) -> ArtifactData | None:
    """What the Run plan recorded of the `target`'s Markov blanket, None where it holds none."""
    planned = inputs.earlier.get(RUN_PLAN_STEP)
    if planned is None:
        return None
    return artifact_of(planned, artifact_id_of(BLANKET_SOURCE, target), missing_ok=True)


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


def _added_models_of(run_file: dict[str, object], target: str) -> list[str]:
    """The models added beyond those always run: each model `suite.add` names, and each model
    Proposal of this Target a Decision accepted."""
    names = [row.name for row in MODELS if row.tier != OUT]
    added = [name for name in run_file["suite"]["add"] if name in names]
    added += standing_ids_under(run_file["decisions"], f"{MODEL_PROPOSAL_PREFIX}{target}:",
                                ("accept",))
    return list(dict.fromkeys(added))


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
    # Before the scores, only k-nearest neighbours' own check has refused a fit.
    refused_by_neighbour_check = set(setup.get("refusals", {}))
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
    ends, unfit = _record_quantile_ends(inputs, rows, network, setup)
    result.artifacts.extend([
        _model_setup_artifact(rows, setup), _model_score_table_of(rows, scores),
        *_score_details_of(rows, scores), *leaderboards])
    add_result(result, _model_details_of(inputs.run_file, rows, scored, scores, scored_plain))
    decided = _cost_decision_result(inputs, profile, rows, scores, leaderboards)
    add_result(result, decided)
    add_result(result, _fills_result(rows, fill_proposal, filled_by))
    calibrated = _prediction_intervals_of(inputs, profile, rows, scored, scores, ends, unfit)
    result.artifacts.extend([calibrated, *_size_group_tables_of(rows, scores, leaderboards),
                             *_node_gains_of(inputs, profile, rows, scored.fits, scores,
                                             leaderboards, setup, result.lineage_entries)])
    importances = {} if rounds is None else rounds.importances
    if rounds is not None:
        pick = str(leaderboards[0].data["model"].iloc[0])
        result.artifacts.extend(_ruled_out_artifacts(
            inputs, rows, rounds, scored, scores, clusters, pick=pick))
    searched = {item["name"]: item["settings"] for item in setup["search"]["candidates"]}
    result.artifacts.extend(_measure_model_evidence(
        inputs, profile, rows, fits, refusals=ruled_out | refusals, chosen=setup["only"],
        entries=result.lineage_entries, leaderboard=leaderboards[0], clusters=clusters,
        shown=_models_shown_of(inputs, leaderboards), importances=importances,
        fitted_with=_fitted_with_of(profile, setup, decided, calibrated),
        searched=searched, network=network,
        measured_then_dropped=set() if rounds is None else rounds.measured_then_dropped,
        refused_by_neighbour_check=refused_by_neighbour_check))
    result.artifacts.extend(_learning_evidence_of(inputs, profile, rows, scored_plain, network))
    result.study_items.extend(_models_to_write_of(
        _without_refusals(scored, ruled_out).fits, rows, searched))
    return result


def _record_quantile_ends(inputs: StepInputs, rows: ModelRows, network: _ExploreNetwork,
                          setup: dict[str, object]) -> tuple[QuantileEnds | None, str]:
    """Keep a skewed Target's two quantile fits in `setup`. Return them, and why there are none
    where they didn't converge. A Bayesian network has its own two in `setup` beside them, since
    the Toolbox measures its interval on a new file from lines of the columns it reads."""
    coverage = float(inputs.run_file["suite"]["coverage"])
    ends, unfit = _fitted_quantile_ends(rows, coverage)
    setup["quantile_ends"] = _quantile_ends_record(ends, rows)
    if ends is not None and network.rows is not None:
        own_ends, _ = _fitted_quantile_ends(network.rows, coverage)
        setup["network_quantile_ends"] = _quantile_ends_record(own_ends, network.rows)
    return ends, unfit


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
        # A pinned model of a Target whose search the Target gate stopped has no path.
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
