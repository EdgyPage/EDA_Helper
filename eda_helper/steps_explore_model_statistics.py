"""The raw statistics of explore's fits, in the run log: the counts and sums behind each fit's
scores on each part it was scored on, and those of the set of fits that serves the rows
(`raw_statistics` works them out). The search keeps each fit's as it scores it
(`fit_statistics_of`, by `fit_numbers`), and the models and Confirmation steps log them with
their own (`add_model_statistics`, `add_category_statistics`, `add_confirmation_statistics`).
The predictions of the fits that have a Model card go in one table for each of the two parts,
and those of a category's leading model in one of its own (`_predictions_table_of`).
Any other fit's aren't kept: its row of the register says how to fit it again. A time to event
has neither."""

from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .artifacts import artifact_id_of, artifact_of, json_number_of
from .branch import Branch
from .checkpoints import rows_fingerprint
from .clean_dataset import CONFIRMATION, PARTS, TRAINING, VALIDATION
from .fit_numbers import fits_of
from .intervals import resamples_of
from .model_cards import model_id_of
from .performance_log import ceilings_of, profiles_of
from .raw_statistics import (
    STANDARD, Outcomes, Policy, Served, scored_rows_of, served_statistics_of,
    squared_misses_of, statistics_of,
)
from .records import ArtifactData, LogRow, StepInputs, StepResult
from .run_log import record_action
from .run_log.log import numbered_name_of
from .run_log.statistics import (
    CATEGORY_PREDICTIONS, CONFIRMATION_PREDICTIONS, KEPT_PREDICTIONS,
)
from .run_plan import BASELINE_ROW
from .steps_explore import SEED, _table_artifact
from .steps_explore_model_costs import (
    COST_DECISION, _cost_classes_of, _cost_matrix_of, _cost_units_of, _decision_rows_of,
)
from .steps_explore_model_rows import _units_at, _weights_at
from .suite_models import (
    CHANCE_TYPES, CLASS_TYPES, NUMBER_TYPES, FittedModel, ModelRows, ModelScores,
)

# What the log holds of a statistic as `raw_statistics` gives it.
_AS_GIVEN = ("policy", "rows", "units", "raw", "weighted")
# Why the log has no interval coverage of a number Target on each part.
_NOT_CHECKED = ("Prediction intervals are set from the misses on Validation, so their coverage "
                "is checked on Confirmation alone.")
_COVERAGE_REASONS = {
    TRAINING: _NOT_CHECKED, VALIDATION: _NOT_CHECKED,
    CONFIRMATION: "It is worked out apart: the Data packet's confirmation-coverage table has "
                  "it for each model."}


def _outcomes_at(rows: ModelRows, positions: np.ndarray,
                 columns: Mapping[str, np.ndarray] | None = None) -> Outcomes:
    """What happened on the `rows` at `positions`, with the `columns` a cost names there."""
    classes = _cost_classes_of(rows) if rows.target_type in CHANCE_TYPES else ()
    return Outcomes(target_type=rows.target_type, actual=rows.values[positions],
                    classes=classes, weights=_weights_at(rows, positions),
                    units=_units_at(rows, positions), columns=columns)


def fit_statistics_of(rows: ModelRows, part: str, positions: np.ndarray, predicted: np.ndarray
                      ) -> dict[str, object]:
    """What the log holds of a fit that `predicted` the `rows` of `part` at `positions`, under
    the standard policy."""
    outcomes = _outcomes_at(rows, positions)
    found = statistics_of(outcomes, predicted, seed=SEED, level=rows.level, resamples=0)
    return _parameters_of(found, rows, part, positions, scored_rows_of(outcomes, predicted))


def _parameters_of(found: dict[str, object], rows: ModelRows, part: str, positions: np.ndarray,
            is_scored: np.ndarray) -> dict[str, object]:
    """The parameters the log holds of the statistics `found` of the `rows` of `part` read at
    `positions`: `rows` counted among all of the part's, with the scored ones' summed weight,
    and each measure's value alone: `raw`, `weighted` and `rows` have what it is a share of.
    How its interval is drawn is given in place of its ends, since working them out for every
    fit would cost as much as scoring them all again."""
    in_part = rows.counts.set_index("part").loc[part]
    eligible = int(in_part["rows"] - in_part["marked_left_out"])
    complete = int((rows.part == PARTS.index(part)).sum())
    no_target = rows.no_target.get(part, 0)
    excluded = {"no_target": no_target, "incomplete": eligible - complete - no_target,
                "not_in_sample": complete - len(positions),
                "no_prediction": found["rows"]["excluded"]["no_prediction"]}
    weights = _weights_at(rows, positions)
    scored_weight = None
    if weights is not None:
        scored_weight = json_number_of(weights[is_scored].sum())
    measures = found["measures"]
    reasons = {name: each["reason"] for name, each in measures.items() if each["reason"]}
    if rows.target_type in NUMBER_TYPES:
        reasons["interval_coverage"] = _COVERAGE_REASONS[part]
    logged = {name: found[name] for name in _AS_GIVEN} | {
        "part": part,
        "rows": found["rows"] | {"eligible": eligible, "excluded": excluded,
                                 "scored_weight": scored_weight},
        "measures": _values_in(measures),
        "reasons": reasons,
        "interval": {"seed": SEED, "resamples": resamples_of(rows.level), "level": rows.level},
        "rows_hash": rows_fingerprint(positions[is_scored].astype(np.int64))}
    if found["classes"]:
        logged |= {"classes": found["classes"], "positive": found["positive"]}
    if rows.target_type in CLASS_TYPES:
        logged["by_class"] = {name: _values_in(own) for name, own in found["by_class"].items()}
    return logged


def _values_in(measures: dict[str, dict[str, object]]) -> dict[str, float | None]:
    """Each measure's value."""
    return {name: each["value"] for name, each in measures.items()}


@dataclass(frozen=True, kw_only=True)
class _Priced:
    """The decision the models step chose from the stated costs: the `model` it is of, the
    `policy`, and the columns it names at the rows scored."""

    model: str
    policy: Policy
    columns: Mapping[str, np.ndarray] | None


def _priced_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
               scores: ModelScores, models: StepResult) -> _Priced | None:
    """The decision that `models`, the models step's result, holds for the Target of `rows`, for
    the rows of `scores`; None where it chose none, or its model isn't scored there."""
    matrix = _cost_matrix_of(inputs.run_file, rows)
    chosen = artifact_of(models, artifact_id_of(COST_DECISION, rows.target), missing_ok=True)
    if matrix is None or chosen is None:
        return None
    (row,) = chosen.data.to_dict("records")
    model = str(row["model"])
    if json_number_of(row["cost"]) is None or model not in scores.predictions:
        return None
    columns = _decision_rows_of(inputs.study_folder, profile, rows, matrix, scores.positions,
                                scores.predictions[model]).columns
    return _Priced(model=model, columns=columns, policy=Policy(
        name="error_costs", threshold=json_number_of(row["threshold"]), costs=matrix,
        cost_units=_cost_units_of(inputs.run_file)))


def _scored_statistics_of(rows: ModelRows, scores: ModelScores, numbers: Mapping[str, int],
                          priced: _Priced | None) -> Iterator[tuple[int, dict[str, object]]]:
    """What the log holds of each model of `scores` whose name `numbers` has, by its number, and
    of the `priced` decision after its model's."""
    for name, predicted in scores.predictions.items():
        if name not in numbers:
            continue
        yield numbers[name], fit_statistics_of(rows, scores.part, scores.positions, predicted)
        if priced is not None and priced.model == name:
            outcomes = _outcomes_at(rows, scores.positions, priced.columns)
            found = statistics_of(outcomes, predicted, policy=priced.policy, seed=SEED,
                                  level=rows.level, resamples=0)
            yield numbers[name], _parameters_of(found, rows, scores.part, scores.positions,
                                                scored_rows_of(outcomes, predicted))


def _log_fit(log: list[LogRow], target: str, population: str, number: int,
             statistics: dict[str, object], **more: object) -> None:
    """Add the row of the fit `number`'s `statistics` on the rows of the branch `population`,
    with any parameter the row may fill (`more`)."""
    record_action(log, "statistics_kept", target=target, model=numbered_name_of(number),
                  reason=f"Fit {number} was scored on these {statistics['part'].capitalize()} "
                         "rows.",
                  parameters={"fit": number, "set": "", "population": population, "route": "",
                              **statistics, **more})


def _log_set(log: list[LogRow], rows: ModelRows, scores: ModelScores,
             numbers: Mapping[str, int], priced: _Priced | None, frozen: list[LogRow],
             ceilings: Mapping[int, dict[str, object]] | None = None) -> None:
    """Add the rows of the set the search ended with, if the `frozen` rows of a log hold one of
    this Target and its fit is in `scores`: one of all it served, and one of each branch that
    served, under each policy its fit has, with its fit's own of the `ceilings`, where given."""
    settled = [row.parameters for row in frozen
               if row.action == "set_frozen" and row.target == rows.target]
    names = {number: name for name, number in numbers.items() if name in scores.predictions}
    if not settled or settled[-1]["fallback"] not in names:
        return
    held = settled[-1]
    fallback = held["fallback"]
    name, predicted = names[fallback], scores.predictions[names[fallback]]
    # A search has one branch, which serves every row.
    ((branch, _),) = held["branches"].items()
    served = Served(routes=np.full(len(predicted), branch, dtype=object),
                    decisions=np.full(len(predicted), "its own branch", dtype=object),
                    paths={branch: (branch,)}, fits=held["branches"], fallback=fallback)
    is_priced = priced is not None and priced.model == name
    outcomes = _outcomes_at(rows, scores.positions, priced.columns if is_priced else None)
    is_scored = scored_rows_of(outcomes, predicted)
    more = {} if ceilings is None else {"ceiling": ceilings[fallback]}
    policies = [STANDARD]
    if is_priced:
        policies.append(priced.policy)
    for policy in policies:
        found = served_statistics_of(outcomes, {fallback: predicted}, served, policy=policy,
                                     seed=SEED, level=rows.level, resamples=0)
        for route, statistics in (("", found["whole"]), *found["by_route"].items()):
            who = f"The branch {route} of {held['set']}" if route else f"The set {held['set']}"
            record_action(
                log, "statistics_kept", target=rows.target,
                reason=f"{who} served these {scores.part.capitalize()} rows.",
                parameters={"fit": None, "set": held["set"], "population": branch,
                            "route": route,
                            **_parameters_of(statistics, rows, scores.part,
                                             scores.positions, is_scored),
                            **more})


def add_model_statistics(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                         scores: ModelScores, fits: list[FittedModel],
                         cards: list[dict[str, object]], result: StepResult, *,
                         without: Collection[str] = ()) -> None:
    """Add to the models step's `result` the raw statistics of each fit made for the Target of
    `rows`, on each part it was scored on, those of its set, and the predictions of the fits
    that have one of the `cards`. Each of `fits` in `scores` is scored there on every row, and
    any other as the search last scored it. The fits of the branches `without`, by their ids,
    are `add_category_statistics`'s."""
    numbers = {fit.name: fit.number for fit in fits if fit.number is not None}
    log, target = result.log_rows, rows.target
    priced = _priced_of(inputs, profile, rows, scores, result)
    _log_fits(log, target, fits_of(target, without=without),
              _scored_statistics_of(rows, scores, numbers, priced), scores.part)
    _log_set(log, rows, scores, numbers, priced, log)
    carded = _carded_numbers_of(cards, target, scores)
    if carded:
        result.artifacts.append(_predictions_table_of(rows, scores, carded))


def add_category_statistics(rows: ModelRows, scores: ModelScores, fits: list[FittedModel],
                            branch: Branch, leader: FittedModel | None, result: StepResult,
                            *, beside_all_rows: dict[str, float | None] | None = None) -> None:
    """Add to `result` the raw statistics of each fit made for a category's `branch`, on that
    category's rows alone, as `add_model_statistics` adds those of every row, and the
    predictions of its `leader`, the one that has a Model card. `beside_all_rows` is that
    model's miss and the all-rows model's on the rows both can predict (`paired_misses_of`)."""
    numbers = {fit.name: fit.number for fit in fits if fit.number is not None}
    _log_fits(result.log_rows, rows.target, fits_of(rows.target, branch=branch.identifier),
              _scored_statistics_of(rows, scores, numbers, None), scores.part,
              leader=None if leader is None else leader.number, beside_all_rows=beside_all_rows)
    if leader is not None and leader.name in numbers:
        kept = _predictions_table_of(rows, scores, {leader.name: numbers[leader.name]})
        result.artifacts.append(replace(
            kept, id=artifact_id_of(CATEGORY_PREDICTIONS, rows.target, branch.label),
            title=f"{kept.title}, where {branch.rule}"))


def _log_fits(log: list[LogRow], target: str, fits: list[dict[str, object]],
              scored: Iterator[tuple[int, dict[str, object]]], scored_part: str, *,
              leader: int | None = None,
              beside_all_rows: dict[str, float | None] | None = None) -> None:
    """Add the rows of the statistics of each of `fits`, on each part it was scored on: on
    `scored_part` those that `scored` gives of it, where it does, and else as the search last
    scored it. The row there of the fit `leader` has its `beside_all_rows`, where given."""
    judged: dict[int, list[dict[str, object]]] = {}
    for number, statistics in scored:
        judged.setdefault(number, []).append(statistics)
    for fit in fits:
        number = fit["fit"]
        kept = {part: [each] for part, each in fit.get("statistics", {}).items()}
        if number in judged:
            kept[scored_part] = judged[number]
        for part in PARTS:
            more = {}
            if beside_all_rows is not None and (number, part) == (leader, scored_part):
                more = {"beside_all_rows": beside_all_rows}
            for statistics in kept.get(part, []):
                _log_fit(log, target, fit["branch"], number, statistics, **more)


def paired_misses_of(rows: ModelRows, positions: np.ndarray, predicted: np.ndarray,
                     all_rows_predicted: np.ndarray) -> dict[str, float | None]:
    """What the log holds of a category's model beside the all-rows model: each one's summed
    squared miss on the `rows` at `positions`, which both predict, weighted where they are."""
    outcomes = _outcomes_at(rows, positions)
    counted = np.ones(len(positions)) if outcomes.weights is None else outcomes.weights
    return {name: json_number_of(counted @ squared_misses_of(outcomes, values))
            for name, values in (("squared_error", predicted),
                                 ("all_rows_squared_error", all_rows_predicted))}


def add_confirmation_statistics(inputs: StepInputs, profile: dict[str, object], branch: Branch,
                                rows: ModelRows, scores: ModelScores,
                                cards: list[dict[str, object]], result: StepResult) -> None:
    """Add to the Confirmation step's `result` the raw statistics and the predictions there of
    each model of `scores` that has one of the `cards`, with how much of the most that could be
    predicted it does predict, and the statistics of the set the models step ended with. The
    models of a run from before fits had numbers have none."""
    numbers = _carded_numbers_of(cards, rows.target, scores)
    if not numbers:
        return
    models = inputs.earlier["models"]
    priced = _priced_of(inputs, profile, rows, scores, models)
    ceilings = _ceilings_on(rows, scores, numbers)
    for number, statistics in _scored_statistics_of(rows, scores, numbers, priced):
        _log_fit(result.log_rows, rows.target, branch.identifier, number, statistics,
                 ceiling=ceilings[number])
    # A Checkpoint from before the run log holds no rows of one.
    frozen = [] if models.log_rows is None else models.log_rows
    _log_set(result.log_rows, rows, scores, numbers, priced, frozen, ceilings)
    result.artifacts.append(_predictions_table_of(rows, scores, numbers))


def _ceilings_on(rows: ModelRows, scores: ModelScores, numbers: Mapping[str, int]
                 ) -> dict[int, dict[str, object]]:
    """`performance_log.ceilings_of` each model of `scores` that `numbers` has, by its number.
    Two rows are alike where every Predictor offered to the Target is."""
    positions = scores.positions
    (baseline,) = set(scores.table.loc[scores.table["row"] == BASELINE_ROW, "model"])
    offered = {name: rows.predictors[name][positions] for name in rows.predictor_sets["full"]}
    return ceilings_of(
        _outcomes_at(rows, positions),
        {number: scores.predictions[name] for name, number in numbers.items()},
        scores.predictions[baseline], profiles_of(offered, len(positions)), seed=SEED,
        level=rows.level)


def _carded_numbers_of(cards: list[dict[str, object]], target: str, scores: ModelScores
                       ) -> dict[str, int]:
    """The number of each model of `scores` that has one of the `cards`, by its name."""
    numbers = {card["model_id"]: card.get("number") for card in cards}
    found = {name: numbers.get(model_id_of(target, name)) for name in scores.predictions}
    return {name: number for name, number in found.items() if number is not None}


def _predictions_table_of(rows: ModelRows, scores: ModelScores, numbers: Mapping[str, int]
                          ) -> ArtifactData:
    """The predictions of the models of `scores` that `numbers` has, each a column by its fit's
    number, or a column for each class of a Target of several, with each row's own facts."""
    positions = scores.positions
    weights = _weights_at(rows, positions)
    table = {"row": positions, "part": scores.part, "unit": _units_at(rows, positions),
             "actual": rows.values[positions], "weight": np.nan if weights is None else weights}
    for name, number in numbers.items():
        predicted = scores.predictions[name]
        if rows.target_type in CLASS_TYPES:
            table |= {f"fit-{number} {label}": predicted[:, place]
                      for place, label in enumerate(rows.classes)}
        else:
            table[f"fit-{number}"] = predicted
    prefix = {VALIDATION: KEPT_PREDICTIONS, CONFIRMATION: CONFIRMATION_PREDICTIONS}[scores.part]
    return _table_artifact(
        artifact_id_of(prefix, rows.target),
        f"Each kept model's prediction of {rows.target} on the {scores.part.capitalize()} part",
        pd.DataFrame(table),
        f"One line for each {scores.part.capitalize()} row the models were scored on: its row "
        "in the Clean dataset, from 0, the code of its Unit, the actual value (for a yes/no "
        "Target 1 for yes, and for classes the class's place, from 0), its weight, empty where "
        "the rows have none, and each model's prediction, in a column named by its fit's "
        "number (fit-8 is model-8): the number, or the chance of yes or of each class. It "
        "holds rows of your data, so keep it local.")
