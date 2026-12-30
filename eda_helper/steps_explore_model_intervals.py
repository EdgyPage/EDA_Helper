"""The prediction intervals and sets of explore's models, calibrated on the Validation part:
pooled, and by each level of each Grouping column.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.tools.sm_exceptions import IterationLimitWarning

from . import bayesian_network
from .artifacts import artifact_id_of
from .cache import read_column_index
from .conformal import (
    MIN_LEVEL_VALIDATION_ROWS, ConformalIntervals, ConformalSets, QuantileEnds,
    calibrate_intervals, calibrate_sets, quantile_ends_of,
)
from .records import ArtifactData, StepInputs
from .steps_explore import (
    NOT_COMPARED_ROWS, _opened_columns, _segment_columns_of, _table_artifact,
)
from .suite_models import (
    NUMBER_TYPES, ModelFits, ModelRows, ModelScores, model_name_of, quantile_model_of,
)
from .text import number_text, percent_text


PREDICTION_INTERVALS = "table:prediction-intervals"
# The Bayesian network's name among the fits.
NETWORK = model_name_of(bayesian_network.MODEL, "full")
# What the models step's setup keeps a skewed Target's two quantile fits under: those on the
# full list, which every other model's interval is measured from, and the Bayesian network's
# own, on the columns its graph gives it. A model's interval on a new file is measured from
# lines of the columns the model reads, so its width has to be calibrated on those same lines.
SHARED_ENDS, NETWORK_ENDS = "quantile_ends", "network_quantile_ends"
# The Split shapes that cut by time, where a Segment short of its coverage may have drifted.
TIME_SPLITS = ("forward_cycles", "blocked_season")
QUANTILE_ENDS_UNFIT = ("The Target is skewed, but the two quantile regressions fitting its low "
                       "and high ends on the Training rows didn't converge, so each interval "
                       "is the model's own prediction plus or minus a half width calibrated "
                       "from its absolute misses on the Validation part.")
NETWORK_ENDS_UNFIT = ("The Bayesian network's own two quantile regressions didn't converge, so "
                      "its interval is its own prediction plus or minus a half width "
                      "calibrated from its absolute misses on the Validation part.")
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
                             quantile_ends: dict[str, QuantileEnds | None], unfit: str
                             ) -> ArtifactData:
    """Each compared model's prediction interval or set, calibrated on the Validation part:
    pooled, and by each level of each Grouping column. The Model cards and the prediction
    table read them. `quantile_ends` are a skewed Target's quantile fits (`_ends_fitted_on`),
    and `unfit` says which were tried and didn't converge."""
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
                                          unfit=unfit)


def _interval_grouping_of(inputs: StepInputs, profile: dict[str, object]) -> list[str]:
    """The Run file's Grouping columns that the Target's Clean dataset holds and may make its
    Segments, whose levels each get their own calibration."""
    index = read_column_index(inputs.study_folder / str(profile["dataset"]))
    held = {entry["name"] for entry in index["columns"]}
    named = inputs.run_file["columns"]["grouping_columns"]
    return [name for name in _segment_columns_of(profile, named) if name in held]


def _grouping_table(table: pd.DataFrame, names: list[str]) -> pd.DataFrame | None:
    """The Grouping columns of one part's rows, or None where the run names none."""
    if not names:
        return None
    return table[names].reset_index(drop=True)


def _fitted_quantile_ends(rows: ModelRows, coverage: float
                          ) -> tuple[QuantileEnds | None, str]:
    """For a skewed number Target, the two quantile fits on the Training rows of `rows`; None
    otherwise, with the sentence saying why where the fits were tried and didn't converge."""
    with warnings.catch_warnings():
        warnings.filterwarnings("error", category=IterationLimitWarning)
        try:
            return quantile_ends_of(rows, "full", coverage=coverage), ""
        except IterationLimitWarning:
            return None, QUANTILE_ENDS_UNFIT


def _ends_fitted_on(rows: ModelRows, coverage: float, setup: dict[str, object]
                    ) -> tuple[dict[str, QuantileEnds | None], str]:
    """A skewed Target's quantile fits by `SHARED_ENDS` and `NETWORK_ENDS`, each None where it
    has none, kept in `setup` too, and what to say of those that didn't converge."""
    shared, unfit = _fitted_quantile_ends(rows, coverage)
    ends: dict[str, QuantileEnds | None] = {SHARED_ENDS: shared, NETWORK_ENDS: None}
    setup[SHARED_ENDS] = _quantile_ends_record(shared, rows)
    if rows.graph_rows is not None:
        ends[NETWORK_ENDS], network_unfit = _fitted_quantile_ends(rows.graph_rows, coverage)
        setup[NETWORK_ENDS] = _quantile_ends_record(ends[NETWORK_ENDS], rows.graph_rows)
        if network_unfit and not unfit:
            unfit = NETWORK_ENDS_UNFIT
    return ends, unfit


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
                            ) -> dict[str, QuantileEnds | None]:
    """The quantile fits the models step saved in `setup` (`_ends_fitted_on`), rebuilt from
    their coefficients."""
    ends: dict[str, QuantileEnds | None] = {}
    for key, fitted_rows in ((SHARED_ENDS, rows), (NETWORK_ENDS, rows.graph_rows)):
        saved = setup.get(key)
        ends[key] = None
        if saved is not None and fitted_rows is not None:
            ends[key] = QuantileEnds(**{
                end: quantile_model_of(f"quantile_{end}", fitted_rows, "full",
                                       pd.DataFrame({"coefficient": saved[end]}))
                for end in ("lower", "upper")})
    return ends


def _predicted_ends_of(ends: dict[str, QuantileEnds | None], rows: ModelRows,
                       positions: np.ndarray
                       ) -> dict[str, tuple[np.ndarray, np.ndarray] | None]:
    """The two ends each of the quantile fits `ends` predicts on the rows at `positions`, or
    None."""
    predicted: dict[str, tuple[np.ndarray, np.ndarray] | None] = {}
    for key, fitted_rows in ((SHARED_ENDS, rows), (NETWORK_ENDS, rows.graph_rows)):
        fits = ends[key]
        predicted[key] = None if fits is None else fits.predict(fitted_rows, positions)
    return predicted


def _ends_key_of(model: str) -> str:
    """Which quantile fits the interval of `model` is measured from, by its name."""
    return NETWORK_ENDS if model == NETWORK else SHARED_ENDS


def _calibrations_of(rows: ModelRows, predictions: dict[str, np.ndarray],
                     positions: np.ndarray, grouping: pd.DataFrame | None, coverage: float,
                     ends: dict[str, tuple[np.ndarray, np.ndarray] | None]
                     ) -> dict[str, ConformalIntervals | ConformalSets]:
    """Each model's calibration on the Validation rows at `positions`, where `predictions`
    are its predictions: an interval for a number Target, a set for a Target of classes.
    `ends` are the quantile fits' there (`_predicted_ends_of`)."""
    actual = rows.values[positions]
    if rows.target_type in NUMBER_TYPES:
        return {name: calibrate_intervals(actual, predicted, coverage=coverage,
                                          grouping=grouping,
                                          quantile_ends=ends[_ends_key_of(name)])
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
                                   validation_rows: int, unfit: str) -> ArtifactData:
    """One row per model pooled, then one per level of each Grouping column. Each row gives
    the Validation rows, whether the level uses the pooled value for having too few, and the
    value. For a number Target the value is a half width, or a widening of the fitted
    quantile ends; for a Target of classes it is a chance threshold. `unfit` says which of a
    skewed Target's quantile fits weren't used, and why."""
    number = rows.target_type in NUMBER_TYPES
    from_ends = {name for name, calibrated in calibrations.items()
                 if number and calibrated.uses_quantile_ends}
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
        table["quantile_ends"] = table["model"].isin(from_ends)
    kind = _interval_kind(rows.target_type)
    how = "each model's chance of the actual class"
    if from_ends:
        how = ("the misses from two quantile fits on the Training rows, shared by every "
               "model, since the Target is skewed")
        if NETWORK in from_ends:
            how = how.replace("shared by every model", "shared by every model but the "
                              "Bayesian network, which has two of its own on the columns "
                              "its graph gives it")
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
