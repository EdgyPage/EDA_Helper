"""The prediction intervals and sets of explore's models, calibrated on the Validation part:
pooled, and by each level of each Grouping column.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.tools.sm_exceptions import IterationLimitWarning

from .artifacts import artifact_id_of
from .cache import read_column_index
from .conformal import (
    MIN_LEVEL_VALIDATION_ROWS, ConformalIntervals, ConformalSets, QuantileEnds,
    calibrate_intervals, calibrate_sets, quantile_ends_of,
)
from .records import ArtifactData, StepInputs
from .steps_explore import NOT_COMPARED_ROWS, _opened_columns, _table_artifact
from .suite_models import NUMBER_TYPES, ModelFits, ModelRows, ModelScores, quantile_model_of
from .text import number_text, percent_text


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


def _quantile_ends_record(ends: QuantileEnds | None, rows: ModelRows
                          ) -> dict[str, object] | None:
    """The coefficients of the quantile fits `ends` on `rows`, every digit, for the Confirmation
    step to rebuild them from without fitting again, with their Predictors and each category's
    levels in the coefficients' order, for a script that predicts without the Toolbox."""
    if ends is None:
        return None
    predictors = list(ends.lower.predictors)
    levels = {name: list(rows.levels[name]) for name in predictors if name in rows.levels}
    return {"lower": ends.lower.estimator.tolist(), "upper": ends.upper.estimator.tolist(),
            "predictors": predictors, "levels": levels}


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
