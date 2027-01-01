"""The search of one branch (`search_branch`): any rows of a Clean dataset, the columns it may
read and the models it may fit (`branch.Branch`), from the fills and rote features its models
read to the guided search of them. The guided search (`_with_search`) holds, in order, the
Target gate, the lists it reads, its cycles, its path and what its rounds ruled out. `search`
holds its stages, which know nothing of explore; the `steps_explore_search_*` modules hold
what explore gives it.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import chain

import pandas as pd

from . import bayesian_network, intervals
from .artifacts import artifact_id_of, artifact_of
from .branch import Branch
from .fit_numbers import numbered_fits
from .moves import Record, Start
from .records import ArtifactData, Proposal, StepInputs, StepResult
from .run_file import OUT, SHRINK_CYCLES
from .run_log.lineage import standing_ids_under
from .run_plan import (
    BASELINE_ROW, BEST, BLANKET_SOURCE, add_result, best_of_latest_run,
)
from .run_summary import model_sizes_of
from .steps_explore import (
    NOT_COMPARED_ROWS, SEED, TIME_TO_EVENT_TYPE, WITH_INTERACTIONS, _predictor_sets_of,
    _profile_of, _targets_of,
)
from .steps_explore_features import _rote_features_of, _with_rote_features
from .steps_explore_interactions import _with_interaction_fits
from .steps_explore_model_fills import _FillProposal, _fill_proposal_of, _fills_of
from .steps_explore_model_rows import (
    FitCheckpoints, TargetFits, _ExploreNetwork, _model_columns_of, _model_rows_from,
    _named_network_of, _saved_feature_names, _weight_column_of, _with_lists, _without_refusals,
)
from .steps_explore_model_sizes import _smallest_lists_tables
from .steps_explore_search_gate import _target_gate_artifact, _target_gate_of
from .steps_explore_search_lists import _search_rows_of
from .steps_explore_search_moves import (
    GRID_STEP, ClassBalance, FlagsTogether, Interactions, MedianFlags, MissingValues,
    PredictorLists, Preparation, RoteFeatures, ZeroFlags,
)
from .steps_explore_search_neighbours import _add_neighbour_refusals
from .steps_explore_search_path import _search_path_artifacts
from .steps_explore_search_rounds import (
    _Rounds, _keep_last_fits, _rounds_of, _search_cycles_of,
)
from .suite_models import (
    MODELS, MODEL_PROPOSAL_PREFIX, TIME_TO_EVENT, FittedModel, ModelFits, ModelRows, model_row,
)


# The moves the search tries, in order. A new one is a class of `moves.Move` and its place here:
# the search, its Report, the Run log and Replay read this when they run. This order is the one
# in which columns are made: the columns as they are, the flags beside them, what is made of
# several, then a column's own curve. Each model that scales does so last, inside its fit.
MOVES = (MissingValues(), RoteFeatures(), ZeroFlags(), MedianFlags(), FlagsTogether(),
         Interactions(), PredictorLists(), ClassBalance(), Preparation())
# The rows of the plain fit the search leaves as they are.
NOT_SEARCHED = (BASELINE_ROW, *NOT_COMPARED_ROWS, bayesian_network.MODEL)
PRUNING_STEP = "collinearity_and_pruning"
RUN_PLAN_STEP = "run_plan_proposal"


@dataclass(frozen=True, kw_only=True)
class SearchedBranch:
    """What the search of `branch` found: its `rows`, with no model reading a row outside the
    branch in any part, every fit made on them (`fits`, the plain ones, `plain_fits`, first),
    and the `record` of its lists, features, settings and choices, which the later steps
    replay (the models step's `setup`). `tried` is the search's own record: what it offered,
    fitted and chose, in order, and why. `result` holds the evidence and Proposals of its
    features, interactions and search, `rounds` what its rounds ruled out, `network` the drawn
    graph's fit, `clusters` the collinear groups importance also shuffles together,
    `fill_proposal` and `filled_by` the fill Proposal and the Decision that accepted one, and
    `kept_fits` its fits on disk. Which fit is the branch's model is the leaderboard's to
    say."""

    branch: Branch
    rows: ModelRows
    fits: ModelFits
    record: dict[str, object]
    tried: Record
    plain_fits: ModelFits
    result: StepResult
    rounds: _Rounds | None
    network: _ExploreNetwork
    clusters: list[list[str]]
    fill_proposal: _FillProposal | None
    filled_by: dict[str, object] | None
    kept_fits: TargetFits


def search_branch(inputs: StepInputs, branch: Branch, saved: FitCheckpoints) -> SearchedBranch:
    """`_searched`, each fit it begins numbered as the `branch`'s (`fit_numbers`)."""
    with numbered_fits(saved.run_folder, branch):
        return _searched(inputs, branch, saved)


def _searched(inputs: StepInputs, branch: Branch, saved: FitCheckpoints) -> SearchedBranch:
    """Search `branch` for its Target's models: the fills, rote features and interactions
    learned on its own Training rows, the plain fits on every Predictor it may read ("full")
    and on those the pruning Decisions keep ("pruned"), and the guided search beside them
    (`_with_search`). It gets what a run gets whose Clean dataset holds the branch's rows
    alone and whose Run file names its columns and models alone. The plain fits and the
    search read back and keep their fits in `saved`, each under what it reads, so no branch
    reads back a fit of other rows."""
    inputs = _inputs_within(inputs, branch)
    run_file, target = inputs.run_file, branch.target
    profile = _profile_of(inputs.earlier, target)
    chosen, best_from = chosen_models_of(inputs, branch)
    added = _added_models_of(run_file, branch)
    pruning = pruning_of(inputs, target)
    sets, entries = _predictor_sets_of(inputs, profile, pruning, branch)
    columns = branch.marked_columns_of(_model_columns_of(inputs.study_folder, profile, sets))
    fill_proposal = _fill_proposal_of(run_file, profile, sets, columns)
    fills, filled_by = _fills_of(
        run_file, None if fill_proposal is None else fill_proposal.proposal)
    made = _rote_features_of(inputs, profile, branch, sets, columns, chosen=chosen,
                             added=added, fills=fills)
    sets = _with_rote_features(sets, made.features)
    features = [feature.saved() for feature in made.features]
    level, settings = intervals.confidence_of(run_file), run_file["suite"]["settings"]
    network = _named_network_of(inputs.study_folder, profile, added, chosen, level, settings,
                                branch)
    rows = _model_rows_from(columns, profile, sets, level, settings, fills, seed=SEED,
                            generated=_saved_feature_names(features),
                            unpooled=_saved_feature_names(features, "quantile bins"))
    result = StepResult(lineage_entries=entries)
    add_result(result, made.result)
    record = {"target": target, "predictor_sets": sets, "added": added, "only": chosen,
              "best_from": best_from, "weights": _weight_column_of(rows), "settings": settings,
              "fills": fills, "features": features}
    kept_fits = TargetFits(saved)
    rows, plain_fits = _with_interaction_fits(
        inputs, profile, columns, rows, record, result, network, kept_fits)
    clusters = [proposal.columns for proposal in pruning]
    rows, fits, path, rounds, tried = _with_search(inputs, branch, rows, plain_fits, record,
                                            result.proposals, columns, saved, clusters)
    result.artifacts.extend(path)
    result.sizes.update(model_sizes_of(rows, fits.fits))
    result.sizes.update(network.sizes)
    if rows.graph_rows is not None:
        record["causal_graph"] = network.version
    return SearchedBranch(
        branch=branch, rows=rows, fits=fits, record=record, tried=tried,
        plain_fits=plain_fits, result=result, rounds=rounds, network=network, clusters=clusters,
        fill_proposal=fill_proposal, filled_by=filled_by, kept_fits=kept_fits)


def _inputs_within(inputs: StepInputs, branch: Branch) -> StepInputs:
    """`inputs` without what `branch` may not use: a combination of a column it may not read,
    a pin of a model it may not fit, and, where it has only some of the rows, what the test
    grid and the Run plan found on every Training row."""
    suite = inputs.run_file["suite"]
    pins = {model: choices for model, choices in suite["pin"].items() if branch.may_fit(model)}
    combinations = [item for item in inputs.run_file["combinations"]
                    if len(branch.readable_of(item["columns"])) == len(item["columns"])]
    earlier = inputs.earlier
    if branch.rows is not None:
        earlier = {step: found for step, found in earlier.items()
                   if step not in (GRID_STEP, RUN_PLAN_STEP)}
    return replace(inputs, earlier=earlier, run_file={
        **inputs.run_file, "combinations": combinations, "suite": {**suite, "pin": pins}})


def pruning_of(inputs: StepInputs, target: str) -> list[Proposal]:
    """The pruning step's Proposals for `target`, one for each collinear group."""
    return [proposal for proposal in inputs.earlier[PRUNING_STEP].proposals
            if proposal.id.startswith(f"prune:{target}:")]


def chosen_models_of(inputs: StepInputs, branch: Branch) -> tuple[list[str] | None, str | None]:
    """The models chosen for `branch` by their Run file names, those of the Run file's
    `suite.only` it may fit, and the earlier run "best" read them from: None and None where
    neither names any, so every default runs. Of a list, a Target gets the models that read
    its type, and those that read no Target of the run, which the fit leaves out with a
    warning."""
    only = inputs.run_file["suite"]["only"]
    if only == BEST:
        best = best_of_latest_run(inputs.run_file, inputs.study_folder)
        return [name for name in best.models[branch.target] if branch.may_fit(name)], best.run
    if only is None:
        only = branch.models
    if only is None:
        return None, None
    types = {target: _library_type_of(_profile_of(inputs.earlier, target)["target_type"])
             for target in _targets_of(inputs)}
    chosen = []
    for name in only:
        row = model_row(name)
        if row.tier == OUT or not branch.may_fit(name):
            continue
        if (types[branch.target] in row.target_types
                or not set(row.target_types) & set(types.values())):
            chosen.append(name)
    return chosen, None


def _library_type_of(target_type: str) -> str:
    """A Target's type as the Model library's rows name it: a time-to-event Target's is
    `suite_models.TIME_TO_EVENT`."""
    return TIME_TO_EVENT if target_type == TIME_TO_EVENT_TYPE else target_type


def _added_models_of(run_file: dict[str, object], branch: Branch) -> list[str]:
    """The models added beyond those always run, of those `branch` may fit: each model
    `suite.add` names, and each model Proposal of its Target a Decision accepted."""
    names = [row.name for row in MODELS if row.tier != OUT]
    added = [name for name in run_file["suite"]["add"] if name in names]
    added += standing_ids_under(run_file["decisions"],
                                f"{MODEL_PROPOSAL_PREFIX}{branch.target}:", ("accept",))
    return [name for name in dict.fromkeys(added) if branch.may_fit(name)]


def _blanket_source_of(inputs: StepInputs, target: str) -> ArtifactData | None:
    """What the Run plan recorded of the `target`'s Markov blanket, None where it holds none."""
    planned = inputs.earlier.get(RUN_PLAN_STEP)
    if planned is None:
        return None
    return artifact_of(planned, artifact_id_of(BLANKET_SOURCE, target), missing_ok=True)


def _with_search(inputs: StepInputs, branch: Branch, rows: ModelRows, fits: ModelFits,
                 setup: dict[str, object], proposals: list[Proposal],
                 columns: dict[str, pd.Series], saved: FitCheckpoints,
                 clusters: list[list[str]]
                 ) -> tuple[ModelRows, ModelFits, list[ArtifactData], _Rounds | None, Record]:
    """The plain fit's `fits` with the candidates of the guided search of `branch` beside them,
    on `rows` with each candidate's list of Predictors, the search's path
    (`_search_path_artifacts`), what its rounds found (`_Rounds`), and the record of every
    cycle: no path or rounds where
    the Run file's `suite.search` is "off", and no rounds where `suite.rounds` is. Unless
    `suite.rounds` is "off", the Target gate (`_target_gate_of`) comes first, its record beside
    the path. It only warns: a Target it finds weak evidence for is searched like any other.
    Where every model is pinned there is no search to warn about, so it doesn't look. Each
    model the plain fit fitted is searched (`search.run_search`): two stand-in models choose
    an option of each of the `MOVES` on the Validation part, kNN chooses among its own lists
    (`_neighbour_lists_of`), each Family takes the one list its own fits show better
    (`_family_fits`), each model tries the moves made for it alone, then successive
    halving tries its settings within the `suite.budget`, and the best candidate of each model
    is fitted on every Training row. kNN is refused before the halving where the nearest rows
    on its list show nothing (`_neighbour_check_of`), and its plain fits then join
    `setup["refusals"]`. A pinned model (`suite.pin`) skips the stages, its omitted choices the
    plain fit's, and is fitted whether or not `suite.only` names it. At "shrink" the search
    repeats on shorter lists (`_search_cycles_of`; `clusters` are the Predictors importance
    also shuffles together). The choices are saved in `setup["search"]`, which the later steps
    replay. The stages, runner-up checks and pinned fits read the fits saved in `saved` under
    the same design (`_SearchRows.design`) and save those they make."""
    suite = inputs.run_file["suite"]
    level = suite["rounds"]
    plain = _plain_choices_of(rows, setup)
    setup["search"] = _unsearched_record_of(fits, plain, setup)
    if suite["search"] == "off":
        return rows, fits, [], None, Record()
    searched = [fit.row for fit in fits.fits if fit.row not in NOT_SEARCHED]
    search_artifacts = []
    all_pinned = bool(searched) and set(searched) <= set(suite["pin"])
    if level != "off" and not all_pinned:
        search_artifacts.append(_target_gate_artifact(rows, _target_gate_of(inputs, rows)))
    fitted_at_pins = _models_at_pins(suite["pin"], rows.target_type)
    tries_lists = not set(searched) <= set(suite["pin"])
    found, warnings = _search_rows_of(MOVES, Start(
        rows=rows, columns=columns, inputs=inputs, branch=branch, setup=setup,
        proposals=proposals, features=frozenset(_saved_feature_names(setup["features"])),
        blanket_source=_blanket_source_of(inputs, branch.target),
        listed_by_pins=None if tries_lists else [suite["pin"][model].get("predictors")
                                                 for model in fitted_at_pins]), plain)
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
    search_artifacts += _search_path_artifacts(cycles, tried_lists=tries_lists)
    search_artifacts += _smallest_lists_tables(
        last.found, [cycle.smallest_lists for cycle in cycles])
    fits = ModelFits(fits=[*fits.fits, *kept], warnings=[*fits.warnings, *warnings])
    rounds = None
    if level != "off":
        usable = _without_refusals(fits, setup.get("refusals", {})).fits
        rounds = _rounds_of(level, usable, cycles, importances)
    tried = Record(entries=list(chain.from_iterable(cycle.found.record.entries
                                                    for cycle in cycles)))
    return _with_lists(last.found.rows, setup), fits, search_artifacts, rounds, tried


def _plain_choices_of(rows: ModelRows, setup: dict[str, object]) -> dict[str, str]:
    """The plain fit's choice at each move of the search that applies to the Target, as the
    move's options name it where one does."""
    return {move.name: move.plain_of(setup) for move in MOVES
            if move.applies_to(rows.target_type)}


def _unsearched_record_of(fits: ModelFits, plain: dict[str, str], setup: dict[str, object]
                          ) -> dict[str, object]:
    """The search's saved record (`setup["search"]`) before it adds a candidate: the plain
    `fits`' choices, `plain` but for the list and interactions each reads."""
    choices = {fit.name: {**plain, "predictors": _plain_list_of(fit.predictor_set),
                          "interactions": _plain_interactions_of(fit, setup),
                          "plain_fit": True} for fit in fits.fits}
    return {"interactions": [], "lists": {}, "candidates": [], "choices": choices,
            "taken": {}}


def _plain_list_of(set_name: str) -> str:
    """The Predictor list a plain fit's `set_name` is, as the search's stage names it."""
    return "pruned" if set_name == "pruned" else "full"


def _plain_interactions_of(fit: FittedModel, setup: dict[str, object]) -> str:
    """How many interactions a plain fit reads: those accepted, on the list with them."""
    if fit.predictor_set != WITH_INTERACTIONS:
        return "0"
    return str(len(setup.get("interaction_names", [])))


def _models_at_pins(pin: dict[str, object], target_type: str) -> list[str]:
    """The models `pin` names that fit a Target of `target_type`: each is fitted at its pins
    whether or not `suite.only` names it."""
    return [model for model in pin if model_row(model).tier != OUT
            and target_type in model_row(model).target_types]
