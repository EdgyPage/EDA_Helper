"""explore's `models` step (a Decision): for each Target, the search of every row of the Clean
dataset (`steps_explore_search.search_branch`), and, where the Run file's `suite.routing` names
a column, one of each category's rows, each let go before the next (`_category_results_of`). The
models of every row are then scored on the Validation
part, with each view's leaderboard, the checks that propose more models, the fills, each fit's
details and Model card, the curves, and the decision from the stated costs. This module holds
the order of that work; each part of it is in its own `steps_explore_model_*` module, and the
search is in `steps_explore_search`. Later steps read the models back or fit them again on the
same rows, lists and seed (`steps_explore_model_replay`; `steps_explore` describes the Workflow
whole).
"""

from __future__ import annotations

import copy
from collections.abc import Iterator
from dataclasses import dataclass, replace
from itertools import compress
from pathlib import Path

import numpy as np
import pandas as pd

from . import bayesian_network
from .artifacts import artifact_id_of, artifact_of
from .branch import (
    MISSING, Branch, Category, CategorySplit, category_rows_and_support_of,
)
from .cache import read_column_index
from .clean_dataset import (
    LEFT_OUT_COLUMN, PART_COLUMN, PARTS, SPLIT_COLUMNS, TRAINING, VALIDATION,
    eligible_part_rows, open_clean_dataset,
)
from .fit_numbers import numbered_fits
from .leakage import YES_NO_TYPE
from .missing_data import FILL_PROPOSAL_PREFIX
from .model_cards import card_id_of, model_id_of
from .paths import RUN_FILE
from .records import ArtifactData, ModelToWrite, StepInputs, StepResult
from .refusals import refuse
from .run_file import read_run_file
from .run_log.actions import SEARCH_STEPS
from .run_log.lineage import read_lineage
from .run_plan import add_result, column_types_of, routing_column_of, routing_refusal_of
from .run_summary import SEARCH_PROFILE
from .search import loss_name_of
from .segments import MISSING_GROUP, RowIndex, SegmentCondition
from .steps_explore import (
    CATEGORY_PROFILE, MODELS_PROFILE, PROFILE, SEED, STEP_TWO, _branch_of, _check_suite_names,
    _column_types_of, _predictor_sets_of, _profile_of, _raw_columns_of, _target_columns_of,
    _targets_of, _with_named_column,
)
from .steps_explore_dataset import _top_levels_of
from .steps_explore_model_cards import (
    _fitted_with_of, _learning_evidence_of, _measure_model_evidence,
)
from .steps_explore_model_costs import _cost_decision_result
from .steps_explore_model_details import (
    _model_details_of, _model_score_table_of, _rows_read_table_of, _score_details_of,
)
from .steps_explore_model_fills import _fills_result
from .steps_explore_model_intervals import _ends_fitted_on, _prediction_intervals_of
from .steps_explore_model_leaderboards import (
    _leaderboards_of, _mapped_model_names_of, _models_shown_of, _saved_ranking_draws,
)
from .steps_explore_model_rows import (
    FitCheckpoints, _part_positions_of, _without_refusals, comparison_rows_of,
)
from .steps_explore_model_sizes import (
    _leading_measure_of, _predictor_counts_of, _size_group_tables_of, _with_sizes,
)
from .steps_explore_model_statistics import (
    add_category_statistics, add_model_statistics, paired_misses_of,
)
from .steps_explore_model_time_to_event import _time_to_event_models_of
from .steps_explore_node_gains import _graph_nodes_of, _node_gains_of
from .steps_explore_run_log import log_category_models, log_models
from .steps_explore_run_log_search import CATEGORY_SEARCHES, cards_of, log_branch
from .steps_explore_search import (
    SearchedBranch, chosen_models_of, pruning_of, search_branch,
)
from .steps_explore_search_fits import keep_final_losses, loss_of_predictions
from .steps_explore_search_rounds import _ruled_out_artifacts
from .suite_models import (
    MODEL_PROPOSAL_PREFIX, FittedModel, ModelFits, ModelRows, ModelScores, model_row,
    predictions_of, validation_scores_of,
)


# The scores table of each category's own models, before a Target's name and a branch's label.
CATEGORY_SCORES = "table:category-model-scores"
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
    """Yield one branch's fits and scores at a time, a Target's first branch and then each
    category's, so the runner can release each fit. The
    plain fits and the search's read back each fit kept in `saved` under its design, and keep
    those they make (D13)."""
    _check_suite_names(inputs.run_file["suite"]["add"])
    column = routing_column_of(inputs.run_file)
    if column is not None:
        for target in _targets_of(inputs):
            _check_named_column(inputs, _profile_of(inputs.earlier, target), column)
    for target in _targets_of(inputs):
        if column is None or _profile_of(inputs.earlier, target)["time_to_event"] is not None:
            yield target, _models_of(inputs, target, saved=saved)[0]
        else:
            for found in _split_models_of(inputs, target, column, saved):
                yield target, found
                del found


def _models_of(inputs: StepInputs, target: str, *, saved: FitCheckpoints,
               split: CategorySplit | None = None) -> tuple[StepResult, _AllRowsModel | None]:
    """`_branch_models_of` the Target's first branch, each fit of it numbered as the
    branch's."""
    branch = _branch_of(_profile_of(inputs.earlier, target))
    with numbered_fits(saved.run_folder, branch):
        return _branch_models_of(inputs, branch, saved, split)


def _branch_models_of(inputs: StepInputs, branch: Branch, saved: FitCheckpoints,
                      split: CategorySplit | None
                      ) -> tuple[StepResult, _AllRowsModel | None]:
    """One Target's models: the search of every row (`search_branch`), reading the columns the
    Causal graphs let the Target use, where the Run file names any, scored on the Validation
    part, with their checks and Proposals. A time-to-event Target has no search:
    its models are the baseline and cox (`_time_to_event_models_of`). The plain fits and the
    search read back and keep their fits in `saved`. Where a `split` follows, what each
    category's own model is compared with is given too."""
    target = branch.target
    profile = _profile_of(inputs.earlier, target)
    if profile["time_to_event"] is not None:
        sets, entries = _predictor_sets_of(inputs, profile, pruning_of(inputs, target), branch)
        chosen, _ = chosen_models_of(inputs, branch)
        return _time_to_event_models_of(inputs, profile, sets, entries, chosen), None
    searched = search_branch(inputs, branch, saved)
    if "named_column" in profile:
        searched.record["named_column"] = profile["named_column"]
    scores = _add_scores(inputs, profile, searched)
    keep_final_losses(searched.rows, searched.fits.fits, scores)
    _keep_final_fits(searched)
    log_models(inputs, profile, searched, split)
    add_model_statistics(inputs, profile, searched.rows, scores, searched.fits.fits,
                         cards_of(searched.result), searched.result,
                         without=() if split is None else split.opened)
    if split is None:
        return searched.result, None
    return searched.result, _all_rows_model_of(
        searched, inputs.study_folder / str(profile["dataset"]))


# --- A search for each category -----------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _AllRowsModel:
    """What is kept of a Target's first search for its categories' models to be compared with,
    once its rows and fits are let go: the number of the `fit` that serves every row, what it
    `predicted` at the `positions` of the Validation rows it reads, and each row's `part` as its
    models read it, -1 for a row they don't. `fit` is None where no model was picked.
    `split_columns` are the Clean dataset's columns of the Split, mapped from their files."""

    split_columns: dict[str, pd.Series]
    part: np.ndarray
    fit: int | None
    positions: np.ndarray
    predicted: np.ndarray

    def rows_by_level(self, codes: np.ndarray, levels: list[str]) -> dict[str, dict[str, int]]:
        """How many rows of each of the `levels` it reads, by part, where `codes` is each row's
        level: every level counted in one pass."""
        kinds = len(PARTS) + 1
        counts = np.bincount(codes.astype(np.intp) * kinds + self.part + 1,
                             minlength=len(levels) * kinds).reshape(-1, kinds)[:, 1:]
        return {level: dict(zip(PARTS, count, strict=True))
                for level, count in zip(levels, counts.tolist(), strict=True)}


def _all_rows_model_of(searched: SearchedBranch, dataset: Path) -> _AllRowsModel:
    """What each category's own model is compared with: the model of the set that the
    `searched` first branch ended with, on the Clean dataset in the folder `dataset`."""
    rows = searched.rows
    frozen = [row.parameters["fallback"] for row in searched.result.log_rows
              if row.action == "set_frozen"]
    positions = _part_positions_of(rows, VALIDATION)
    fit, predicted = None, np.empty(0)
    if frozen:
        (served_by,) = [each for each in searched.fits.fits if each.number == frozen[0]]
        fit, predicted = served_by.number, predictions_of(served_by, rows, positions)
    return _AllRowsModel(
        split_columns=open_clean_dataset(dataset, [PART_COLUMN, LEFT_OUT_COLUMN]),
        part=rows.part, fit=fit, positions=positions, predicted=predicted)


def _check_named_column(inputs: StepInputs, profile: dict[str, object], column: str) -> None:
    """Refuse a `column` of `suite.routing` whose categories the Target of `profile` can't have
    a search for each of. The Run plan refuses it too, before anything runs."""
    refusal = routing_refusal_of(
        column, target=str(profile["target"]), dataset=str(profile["dataset"]),
        target_columns=_target_columns_of(str(profile["target"]), profile["time_to_event"]),
        study_folder=inputs.study_folder, unit_key=profile["unit_key"],
        left_out=profile.get("graph_columns", {}).get("left_out", {}))
    if refusal is not None:
        refuse(refusal)


def _split_models_of(inputs: StepInputs, target: str, column: str, saved: FitCheckpoints
                     ) -> Iterator[StepResult]:
    """The models of `target`, one branch at a time: those of every row, which read `column`
    whether or not the Objective offers it, then those of each of its categories with enough
    rows, and last, each such category's model beside the all-rows model, and the categories
    with no search. No branch's rows or fits are held while the next is searched."""
    profile = _profile_of(inputs.earlier, target)
    if column not in profile["predictors"]:
        profile = _with_named_column(profile, {"named_column": _named_column_of(
            inputs.study_folder / str(profile["dataset"]), column)})
        inputs = _with_profile(inputs, profile)
    index = RowIndex(inputs.study_folder / str(profile["dataset"]), saved.run_folder)
    split = _category_split_of(inputs, profile, column, index)
    found, all_rows = _models_of(inputs, target, saved=saved, split=split)
    opening = _Opening(parent=_branch_of(profile).identifier, place=_next_place(found))
    yield found
    del found
    rows_by_level = all_rows.rows_by_level(*index.levels_of(column))
    compared = []
    # The rows of the branch above, which each category's are cut from (D66): here, every row.
    parent_rows = index.rows_of([])
    for category in split.categories:
        if category.unsupported:
            continue
        inside = index.rows_of([SegmentCondition(column=column, levels=[category.level])],
                               within=parent_rows)
        found, line = _category_models_of(inputs, profile, column, category, inside, all_rows,
                                          opening, saved, rows_by_level[category.level])
        opening = replace(opening, place=_next_place(found))
        if line is not None:
            compared.append(line)
        yield found
        del found
    after_searches = StepResult()
    if compared:
        after_searches.artifacts.append(_compared_table_of(profile, column, compared))
    for category in split.categories:
        if category.unsupported:
            log_branch(after_searches.log_rows, category.branch, profile, inputs.run_file,
                       {"added": [], "only": None}, target_type=str(profile["target_type"]),
                       rows_by_part=rows_by_level[category.level],
                       measure=loss_name_of(str(profile["target_type"])), place=opening.place,
                       parent=opening.parent, unsupported=category.unsupported)
            opening = replace(opening, place=opening.place + 1)
    yield after_searches


@dataclass(frozen=True, kw_only=True)
class _Opening:
    """Where the next branch of a split is opened: under the branch `parent`, by its id, at this
    `place` among the Target's steps."""

    parent: str
    place: int


def _next_place(found: StepResult) -> int:
    """The place after the last step of a search that `found` logs."""
    return 1 + max(row.parameters["place"] for row in found.log_rows
                   if row.action in SEARCH_STEPS)


def _named_column_of(folder: Path, column: str) -> dict[str, object]:
    """How the models read the `column` of the Clean dataset in `folder` that `suite.routing`
    names and the Objective doesn't offer, as the dataset step says it of a Predictor."""
    return {"name": column, "type": column_types_of(read_column_index(folder))[column],
            "top_levels": _top_levels_of(read_run_file(folder / RUN_FILE), [column]),
            "raw_columns": _raw_columns_of(read_lineage(folder)[0], column)}


def _with_profile(inputs: StepInputs, profile: dict[str, object]) -> StepInputs:
    """`inputs` with `profile` in place of what the dataset step said of its Target."""
    read = inputs.earlier[STEP_TWO]
    profile_id = artifact_id_of(PROFILE, str(profile["target"]))
    artifacts = [replace(each, data=profile) if each.id == profile_id else each
                 for each in read.artifacts]
    return replace(inputs, earlier={**inputs.earlier,
                                    STEP_TWO: replace(read, artifacts=artifacts)})


def _category_split_of(inputs: StepInputs, profile: dict[str, object], column: str,
                       index: RowIndex) -> CategorySplit:
    """The split of the Target of `profile` by `column`, whose rows `index` finds: each category
    a row has, and the rows with none, those to search first. Its branch may read each column
    the first branch may but this one."""
    folder = inputs.study_folder / str(profile["dataset"])
    first = _branch_of(profile)
    readable = first.columns
    if readable is None:
        types, *_ = _column_types_of(inputs.study_folder, str(profile["dataset"]),
                                     profile["derived_sets"])
        readable = [name for name in types if name not in SPLIT_COLUMNS]
    columns = open_clean_dataset(folder, [first.target, column, PART_COLUMN, LEFT_OUT_COLUMN])
    codes, levels = index.levels_of(column)
    *_, unsupported = category_rows_and_support_of(
        codes, len(levels), columns[first.target],
        in_training=eligible_part_rows(columns, TRAINING),
        in_validation=eligible_part_rows(columns, VALIDATION),
        is_yes_no=profile["target_type"] == YES_NO_TYPE)
    whys = unsupported.tolist()
    if columns[column].isna().any():
        whys[levels.index(MISSING_GROUP)] = MISSING
    has_rows = np.bincount(codes, minlength=len(levels)) > 0
    # The categories to search first: a stable sort keeps their order otherwise.
    found = sorted(compress(zip(levels, whys, strict=True), has_rows),
                   key=lambda each: each[1] != "")
    kept = tuple(name for name in readable if name != column)
    categories = []
    for number, (level, why) in enumerate(found, start=2):
        branch = Branch(target=first.target, rule=f"{column} is {level}", number=number,
                        columns=kept)
        categories.append(Category(level=level, unsupported=why, branch=branch))
    return CategorySplit(column=column, categories=tuple(categories))


def _category_models_of(inputs: StepInputs, profile: dict[str, object], column: str,
                        category: Category, inside: np.ndarray, all_rows: _AllRowsModel,
                        opening: _Opening, saved: FitCheckpoints, rows_by_part: dict[str, int]
                        ) -> tuple[StepResult, dict[str, object] | None]:
    """The search of one `category` of `column`, whose rows are at the positions `inside`: the
    Model card of its leading model, its models' scores, the record of its features and choices,
    each fit to save, and its rows of the run log, with its `rows_by_part`; and that model
    beside the `all_rows` one (`_beside_all_rows_of`), None where the search has no model with a
    score. It offers no Proposal: a Decision is on what every row shows."""
    in_branch = np.zeros(len(all_rows.part), dtype=bool)
    in_branch[inside] = True
    branch = replace(category.branch, rows=in_branch)
    saved = saved.of_branch(branch)
    with numbered_fits(saved.run_folder, branch):
        searched = search_branch(inputs, branch, saved)
        # The record gains what is learned after the search, which isn't the search's.
        searched = replace(searched, record=copy.deepcopy(searched.record),
                           rows=_with_own_counts(searched.rows, inside, all_rows.split_columns))
        rows, setup = searched.rows, searched.record
        setup["category"] = {"branch": branch.identifier, "number": branch.number,
                             "column": column, "level": category.level, "rule": branch.rule}
        fits, scores = _scored_fits_of(searched, keep_ranking_draws=True)
        keep_final_losses(rows, fits.fits, scores)
        board, *_ = _leaderboards_of(inputs, rows, searched.plain_fits, fits, scores, setup)
        add_result(searched.result, _fills_result(rows, searched.fill_proposal,
                                                  searched.filled_by))
        searched.result.artifacts.append(_rows_read_table_of(rows))
        leader = _leading_fit_of(board, searched.fits, setup)
        card, line, beside_all_rows = None, None, None
        if leader is not None:
            card = _category_card_of(inputs, profile, searched, scores, board, leader)
            line, beside_all_rows = _beside_all_rows_of(searched, leader, inside, all_rows)
        statistics = StepResult()
        add_category_statistics(rows, scores, fits.fits, branch, leader, statistics,
                                beside_all_rows=beside_all_rows)
    left_out = setup.get("refusals", {}) | setup.get("ruled_out", {})
    settings_of = {item["name"]: item["settings"] for item in setup["search"]["candidates"]}
    items = [replace(item, branch=branch.label) for item in _models_to_write_of(
        _without_refusals(searched.fits, left_out).fits, rows, settings_of)]
    searched.result.study_items.extend(items)
    _keep_final_fits(searched)
    record, table = _category_records_of(searched, scores)
    result = StepResult(
        artifacts=[record, table, *statistics.artifacts, *([] if card is None else [card])],
        # A column another search made too is made here from other rows, so each says where.
        lineage_entries=[replace(entry, artifact_id=record.id,
                                 reason=f"For the search where {branch.rule}: {entry.reason}")
                         for entry in searched.result.lineage_entries],
        sizes=searched.result.sizes, study_items=items,
        log_rows=[*log_category_models(
            inputs, profile, searched, card, table, place=opening.place,
            parent=opening.parent, evidence=record.id,
            rows_by_part=rows_by_part), *statistics.log_rows])
    return result, line


def _category_records_of(searched: SearchedBranch, scores: ModelScores
                         ) -> tuple[ArtifactData, ArtifactData]:
    """The record of a category's search, its features and choices, and the table of its models'
    `scores`, each under the branch's own id."""
    rows, branch = searched.rows, searched.branch
    where = f"the rows where {branch.rule}"
    record = replace(_model_setup_artifact(rows, searched.record),
                     id=artifact_id_of(CATEGORY_PROFILE, branch.target, branch.label),
                     title=f"The models of {branch.target} on {where}: their Predictors and "
                           "the models added")
    table = replace(_model_score_table_of(rows, scores),
                    id=artifact_id_of(CATEGORY_SCORES, branch.target, branch.label),
                    title=f"Each model of {branch.target} on {where}, scored on the "
                          "Validation part")
    return record, table


def _with_own_counts(rows: ModelRows, inside: np.ndarray, split_columns: dict[str, pd.Series]
                     ) -> ModelRows:
    """`rows` with their counts of those at the positions `inside`, a category's, alone: its
    search marks every other row as one the Split left out, and that isn't why they aren't
    read."""
    counts = rows.counts.copy()
    held = {name: values.iloc[inside] for name, values in split_columns.items()}
    in_part = [(held[PART_COLUMN] == part).to_numpy() for part in counts["part"]]
    eligible = [eligible_part_rows(held, part) for part in counts["part"]]
    counts["rows"] = [int(each.sum()) for each in in_part]
    counts["marked_left_out"] = counts["rows"] - [int(each.sum()) for each in eligible]
    counts["left_out"] = counts["rows"] - counts["complete"]
    counts["incomplete"] = counts["left_out"] - counts["marked_left_out"]
    return replace(rows, counts=counts)


def _leading_fit_of(board: ArtifactData, fits: ModelFits, setup: dict[str, object]
                    ) -> FittedModel | None:
    """The first model of a category's leaderboard, one the search ruled out where it ruled out
    each of them; None where none has a score."""
    refused = setup.get("refusals", {})
    scored = [name for name in board.data["model"] if name not in refused]
    if not scored:
        return None
    (leader,) = [fit for fit in fits.fits if fit.name == scored[0]]
    return leader


def _category_card_of(inputs: StepInputs, profile: dict[str, object], searched: SearchedBranch,
                      scores: ModelScores, board: ArtifactData, leader: FittedModel
                      ) -> ArtifactData:
    """The Model card of the `leader` of a category's search, under an identifier of its own,
    with the branch and its rule."""
    rows, setup, branch = searched.rows, searched.record, searched.branch
    ends, unfit = _ends_fitted_on(rows, float(inputs.run_file["suite"]["coverage"]), setup)
    alone = ModelFits(fits=[leader], warnings=[])
    calibrated = _prediction_intervals_of(inputs, profile, rows, alone, scores, ends, unfit)
    card = artifact_of(StepResult(artifacts=_measure_model_evidence(
        inputs, profile, rows, alone, refusals=setup.get("ruled_out", {}),
        chosen=setup["only"], entries=searched.result.lineage_entries, leaderboard=board,
        shown={leader.name}, clusters=searched.clusters,
        fitted_with=_fitted_with_of(profile, setup, StepResult(), calibrated),
        searched={item["name"]: item["settings"] for item in setup["search"]["candidates"]},
        network=searched.network,
        importances={} if searched.rounds is None else dict(searched.rounds.importances),
        measured_then_dropped=(set() if searched.rounds is None
                               else searched.rounds.measured_then_dropped),
        refused_by_neighbour_check=set())), card_id_of(branch.target, leader.name))
    return replace(
        card, id=card_id_of(branch.target, leader.name, branch.label),
        title=f"{card.title}, on the rows where {branch.rule}",
        data=card.data | {
            "model_id": model_id_of(branch.target, leader.name, branch.label),
            "full_name": f"{card.data['full_name']}, where {branch.rule}",
            "branch": branch.identifier, "segment_rule": branch.rule})


def _beside_all_rows_of(searched: SearchedBranch, leader: FittedModel, inside: np.ndarray,
                        all_rows: _AllRowsModel
                        ) -> tuple[dict[str, object], dict[str, float | None] | None]:
    """The `leader` of a category's search beside the `all_rows` model on the category's
    Validation rows, among those at the positions `inside`, that both can predict: a line with
    each one's loss, and their misses as the log holds them, None without such a row."""
    rows = searched.rows
    loss, all_rows_loss, misses = None, None, None
    positions = np.empty(0, dtype=np.intp)
    if all_rows.fit is not None:
        positions = comparison_rows_of({"own": rows, "all rows": all_rows}, inside,
                                       all_rows.split_columns, VALIDATION).positions
    if len(positions):
        predicted = predictions_of(leader, rows, positions)
        by_all_rows = all_rows.predicted[np.searchsorted(all_rows.positions, positions)]
        loss = loss_of_predictions(rows, positions, predicted)
        all_rows_loss = loss_of_predictions(rows, positions, by_all_rows)
        misses = paired_misses_of(rows, positions, predicted, by_all_rows)
    line = {"branch": searched.branch.identifier, "rule": searched.branch.rule,
            "fit": leader.number, "all_rows_fit": all_rows.fit,
            "validation_rows": len(positions), "loss": loss, "all_rows_loss": all_rows_loss}
    return line, misses


def _compared_table_of(profile: dict[str, object], column: str,
                       compared: list[dict[str, object]]) -> ArtifactData:
    """Each category's own model beside the all-rows model, from its line of `compared`."""
    target = str(profile["target"])
    return ArtifactData(
        id=artifact_id_of(CATEGORY_SEARCHES, target), kind="table",
        title=f"The model of each category of {column} beside the all-rows model of {target}",
        caption=(f"For each category of {column} with a search of its own: the number of its "
                 "leading model (fit) and that of the all-rows model (all_rows_fit), which "
                 f"reads {column} too, each with its loss on the same Validation rows, those "
                 "of the category that both can predict (validation_rows). The loss is the "
                 f"{loss_name_of(str(profile['target_type']))}, where smaller is better. Each "
                 "category's model was chosen on these rows, so its loss can look better than "
                 "it is. The run doesn't choose between them: the all-rows model serves "
                 "every row that has a category it learned. A category with too few rows for a "
                 "search isn't here, and the run log says why."),
        n=len(compared), data=pd.DataFrame(compared))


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
    rounds = searched.rounds
    # Before the scores, only k-nearest neighbours' own check has refused a fit.
    refused_by_neighbour_check = set(setup.get("refusals", {}))
    fits, scores = _scored_fits_of(searched, keep_ranking_draws=True)
    refusals, ruled_out = setup.get("refusals", {}), setup.get("ruled_out", {})
    scored = _without_refusals(fits, refusals)
    scored_plain = _without_refusals(searched.plain_fits, refusals)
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
        refused_by_neighbour_check=refused_by_neighbour_check))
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


def _scored_fits_of(searched: SearchedBranch, *, keep_ranking_draws: bool = False
                    ) -> tuple[ModelFits, ModelScores]:
    """The fits of a `searched` branch and the Validation scores of those not refused, with what
    was refused or ruled out put in the search's `record`."""
    rows, setup, fits = searched.rows, searched.record, searched.fits
    refusals = setup.get("refusals", {})
    scores = validation_scores_of(_without_refusals(fits, refusals).fits, rows, SEED,
                                  keep_ranking_draws=keep_ranking_draws)
    refusals = refusals | scores.refusals
    if refusals:
        fits = _with_refusals_recorded(fits, refusals, setup, searched.result, rows.target)
    if searched.rounds is not None and searched.rounds.ruled_out:
        setup["ruled_out"] = searched.rounds.ruled_out
    return fits, scores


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
