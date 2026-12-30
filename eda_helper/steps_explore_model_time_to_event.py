"""explore's models of a time-to-event Target: Kaplan-Meier, the baseline and cox, with
their scores, leaderboard, calibration at each horizon and Model cards.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import intervals, survival
from .artifacts import artifact_id_of
from .clean_dataset import (
    LEFT_OUT_COLUMN, PART_COLUMN, TRAINING, VALIDATION, open_clean_dataset, rows_in_parts,
    unit_key_text_ranks_of,
)
from .run_log.lineage import lineage_of, read_lineage
from .model_cards import cox_card_of, full_name_of, model_id_of
from .records import ArtifactData, LineageEntry, ModelToWrite, StepInputs, StepResult
from .steps_explore import SEED, _opened_columns, _table_artifact
from .steps_explore_model_details import (
    _model_warnings_table, _pooled_levels_id, _pruned_sentence_of,
)
from .steps_explore_node_gains import graph_nodes_table_of
from .steps_explore_run_log import log_time_to_event_models
from .suite_models import (
    FittedModel, TimeToEventFit, TimeToEventScores, complete_follow_up_of, cox_pooled_levels_of,
    model_row, pooled_levels_lineage_of, time_to_event_fits_of, time_to_event_scores_of,
)
from .text import number_text


HORIZON_CALIBRATION = "table:horizon-calibration"


@dataclass(frozen=True, kw_only=True)
class _FollowedUnits:
    """The follow-up a time-to-event Target's models read: each Unit's `durations`, whether each
    is in Training (`training`), and of the Training and Validation rows the Split kept, their
    `positions` in the Clean dataset's `row_count` rows, their `columns` and each one's Unit
    (`units`)."""

    durations: survival.Durations
    training: np.ndarray
    positions: np.ndarray
    row_count: int
    columns: dict[str, pd.Series]
    units: np.ndarray


def _followed_units_of(study_folder: Path, profile: dict[str, object]) -> _FollowedUnits:
    """Read the follow-up the models of the time to event in `profile` are fitted and scored
    on, from the Training and Validation rows the Split didn't leave out: one row per Unit, the
    first of those, where the profile names a Unit key, and only the Units with every number
    Predictor offered present, so every model reads the same Units. A Unit whose rows in
    another part's time were left out is so followed in its own part alone."""
    unit = profile["unit_key"]
    names = list(dict.fromkeys([*profile["time_to_event"].values(), *profile["predictors"]]))
    folder = study_folder / profile["dataset"]
    split = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
    positions = np.flatnonzero(rows_in_parts(split, [TRAINING, VALIDATION]))
    columns = _opened_columns(study_folder, profile, names, positions)
    if unit is not None:
        columns[unit] = unit_key_text_ranks_of(folder, unit, positions)
    durations = survival.durations_of(pd.DataFrame(columns), profile["time_to_event"],
                                      unit=unit)
    durations = durations.at(complete_follow_up_of(durations, columns, profile["predictors"],
                                                   profile["types"]))
    units = np.asarray(columns[unit]) if unit is not None else np.arange(len(positions))
    in_training = (split[PART_COLUMN] == TRAINING).to_numpy()
    return _FollowedUnits(durations=durations, positions=positions,
                          row_count=len(split[PART_COLUMN]),
                          training=in_training[positions[durations.rows]],
                          columns=columns, units=units)


def followed_rows_mark_of(study_folder: Path, profile: dict[str, object]) -> np.ndarray:
    """Whether the models of the time to event in `profile` read each row of its Clean
    dataset."""
    followed = _followed_units_of(study_folder, profile)
    read = np.zeros(followed.row_count, dtype=bool)
    read[followed.positions[followed.durations.rows]] = True
    return read


def _time_to_event_models_of(inputs: StepInputs, profile: dict[str, object],
                             sets: dict[str, list[str]], entries: list[LineageEntry],
                             chosen: list[str] | None) -> StepResult:
    """A time-to-event Target's models on each list of Predictors `sets`: Kaplan-Meier over
    every Training Unit, the baseline, and cox, unless the Run file's `suite.only` (`chosen`)
    leaves it out, fitted on the Training Units and scored on the Validation Units by
    Harrell's C and by their calibration at each horizon, with the leaderboard reading C.
    Each cox fit is saved with its Model card (`_cox_cards_of`) and the levels it pooled.
    Every model reads the same Units (`_followed_units_of`). Where a Causal graph limits the
    Target, the table of the Nodes the leaderboard's first model reads is added
    (`graph_nodes_table_of`)."""
    target = str(profile["target"])
    level = intervals.confidence_of(inputs.run_file)
    followed = _followed_units_of(inputs.study_folder, profile)
    durations, training = followed.durations, followed.training
    fits, warned = time_to_event_fits_of(durations, followed.columns, sets, profile["types"],
                                         training, level=level,
                                         cox=chosen is None or "cox" in chosen,
                                         target=target)
    scores = time_to_event_scores_of(fits, durations.at(~training), followed.units,
                                     level=level, seed=SEED)
    result = StepResult(lineage_entries=entries, sizes={
        "baseline_fits": len(sets), "cox_fits": sum(fit.row == "cox" for fit in fits)})
    saved = [fit.saved for fit in fits if fit.saved is not None]
    validation = int((~training).sum())
    result.artifacts.extend(_time_to_event_artifacts_of(
        target, scores, fits, sets, level, int(training.sum()), validation))
    winner = _time_to_event_leaderboard_of(target, scores.table, fits)["model"].iloc[0]
    # The baseline is saved as no fit, and reads no Predictor.
    read_by = {fit.name: fit.predictors for fit in saved}
    result.artifacts.extend(graph_nodes_table_of(
        profile, winner, {name: {name} for name in read_by.get(winner, [])}, None,
        n=validation))
    if warned:
        result.artifacts.append(_model_warnings_table(target, warned))
    _add_cox_pooling_evidence(result, target, saved)
    result.artifacts.extend(_cox_cards_of(inputs, profile, saved, level, chosen,
                                          result.lineage_entries))
    result.study_items.extend(ModelToWrite(target=target, fit=fit) for fit in saved)
    log_time_to_event_models(inputs, profile, {TRAINING: int(training.sum()),
                                               VALIDATION: validation}, result, fits, chosen)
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


def _full_name_of(fit: TimeToEventFit, target: str) -> str:
    """The full name of a time-to-event `target`'s model (`model_cards.full_name_of`)."""
    read = [] if fit.saved is None else fit.saved.predictors
    return full_name_of(fit.row, target, fit.set_name, len(read), {})


def _time_to_event_artifacts_of(target: str, scores: TimeToEventScores,
                                fits: list[TimeToEventFit],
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
            n=validation, data=_time_to_event_leaderboard_of(target, scores.table, fits)),
        ArtifactData(
            id=artifact_id_of(HORIZON_CALIBRATION, target), kind="table",
            title=f"Each model of {target}: its predicted share without the event at each "
                  "horizon, against the Validation Units'",
            caption=(f"At each horizon, in days, each model's mean predicted share of the "
                     "Validation Units without the event by then, against the share the "
                     "Kaplan-Meier curve of those Units observed, with its "
                     f"{intervals.level_text(level)} band. The observed share is blank past "
                     "the last day a Validation Unit was followed, and every model's predicted "
                     f"share past the last day a Training Unit was. {fitting}"),
            n=validation, data=scores.calibration)]


def _time_to_event_leaderboard_of(target: str, table: pd.DataFrame, fits: list[TimeToEventFit]
                                  ) -> pd.DataFrame:
    """Every model of the time-to-event Target `target`'s scores `table`, best first by the
    largest Harrell's C (a tie goes to the model first in `table`, an undefined C last), each at
    its `slot` from 1, with its family, `tied_with_winner` where its interval overlaps the
    winner's (never the winner's own row) and `family_best`, the best of each family. `fits`
    gives each model's number in the run and what its full name says."""
    order = np.argsort(-table["harrell_c"].fillna(-np.inf).to_numpy(), kind="stable")
    board = table.iloc[order].reset_index(drop=True)
    fit_of = {fit.name: fit for fit in fits}
    named = [fit_of[name] for name in board["model"]]
    board = pd.DataFrame({
        "slot": np.arange(1, len(board) + 1), "model": board["model"],
        "number": [fit.number for fit in named],
        "full_name": [_full_name_of(fit, target) for fit in named],
        "model_id": [model_id_of(target, name) for name in board["model"]],
        "family": [model_row(row).family for row in board["row"]],
        "harrell_c": board["harrell_c"], "harrell_c_low": board["harrell_c_low"],
        "harrell_c_high": board["harrell_c_high"]})
    low, high = board["harrell_c_low"], board["harrell_c_high"]
    board["tied_with_winner"] = ((low <= high.iloc[0]) & (high >= low.iloc[0])
                                 & (board["slot"] > 1))
    board["family_best"] = ~board["family"].duplicated()
    return board
