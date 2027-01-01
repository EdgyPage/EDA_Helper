"""The performance log: a row for each model, set, part of the Split and group of rows, with how
well it did and how much of the signal it recovered (0.7 build ticket 45). A real run's log is
`test_performance_log_in_a_run.py`'s.

These tests set the interface of `performance_log`, a new module:

- `log_of(rows)`: the log, a DataFrame made from the Run log's `rows` alone; None for a log from
  before the statistics. It has one row for each row of `run_log.statistics_of(rows)`, and
  counts nothing again. Its columns are COLUMNS below.
  - `number` is a whole number, empty for a set. `segment` is the rule of the `branch`, `size`
    how many different Predictors are read, `policy` the name of the policy, and `rows` and
    `units` those scored.
  - A measure keeps the name the Run log gives it: `recall` is D42's sensitivity, `mean_error`
    the mean bias and `bias` the median one. `macro_f1` is the mean of the classes' F1, and
    `by_class` holds each class's own `precision`, `recall` and `f1`; it is None but for a
    Target of several classes. A Target's own measures have a value or a reason. Those of
    another kind of Target have neither.
  - `gain_over_baseline` is the percent by which the squared miss (of the chances, for classes)
    is below the baseline's on the same rows, and `gain_over_all_rows` the same against the
    all-rows model that serves. Fits scored on the same rows have the same `rows_hash`.
  - `share_of_best`, on Confirmation alone, is the model's gain over the baseline as a percent
    of the best gain of any model there. It reads too high, so it is an "at most". It can't tell
    where a class has under `FEWEST_OF_A_CLASS` (100) Training rows.
  - `share_of_ceiling_low` and `share_of_ceiling_high`, on Confirmation alone, are the ends of
    a range, never one figure. They are read from the parameter `ceiling` of the Run log's
    `statistics_kept` row, which holds what `ceilings_of` gives.
  - `reasons` says why each of these has no value, by its column's name, and "share_of_ceiling"
    for the range. No percent is clipped at 0.
- `caught_of(truth, predicted, weights=None)`: where the truth is known, 100 less the squared
  miss from it as a percent of its variance, and why it has no value: `(value, reason)`, one of
  them None or "". For classes, `truth` has a row of each class's chance.
- `ceilings_of(outcomes, predictions, baseline, profiles, seed=..., level=...)`: each model's
  share of the estimated ceiling, by its number, `{"low", "high", "reason"}`. `profiles` has one
  code for each row, the same for two rows with the same Predictor values. The noise is read
  from rows that share one and come from different Units, and the gain from the rows with a
  prediction.
- `charts_models.signal_recovered_chart(table, target, artifact_id, drawn_for=...)`: a dot for
  each row of `table` that has a `share_of_best`, by its `size`, in the colour of its `search`,
  one of `performance_log.SEARCHES`.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping

import numpy as np
import pandas as pd
import pytest
from sklearn import metrics

from eda_helper import charts_models, performance_log, raw_statistics
from eda_helper.raw_statistics import Outcomes
from eda_helper.records import LogRow
from eda_helper.run_log import record_action, statistics_of
from eda_helper.run_log.actions import ACTIONS
from scaling import ROWS, check_peak_flat, check_time_scales
from test_chart_contract import contract_problems_of
from test_charts_findings import drawn, marks
from test_charts_models import DRAWN_FOR


NUMBER_MEASURES = ["mean_absolute_error", "root_mean_squared_error", "r_squared",
                   "median_error", "p90_error", "mean_error", "bias"]
YES_NO_MEASURES = ["auc", "log_loss", "brier", "calibration", "accuracy", "balanced_accuracy",
                   "recall", "specificity", "precision", "f1"]
CLASS_MEASURES = ["log_loss", "accuracy", "balanced_accuracy", "macro_f1"]
COLUMNS = ["target", "number", "full_name", "model", "set", "search", "branch", "segment",
           "route", "kept", "size", "part", "policy", "rows", "units", *NUMBER_MEASURES,
           *YES_NO_MEASURES, "macro_f1", "by_class", "gain_over_baseline",
           "gain_over_all_rows", "share_of_best", "share_of_ceiling_low",
           "share_of_ceiling_high", "reasons"]
CLASSES = {"numeric": (), "boolean": ("no", "yes"), "categorical": ("a", "b", "c")}
BRANCH = "value-branch-1"
DRAWS = {"seed": 45, "level": 0.95}
TRAINING, VALIDATION, CONFIRMATION = "training", "validation", "confirmation"
CLOSE = 1e-9


# --- A log made here --------------------------------------------------------------------------


def outcomes_of(target_type: str, actual: np.ndarray, **more: object) -> Outcomes:
    """What happened on some rows, a class by its place."""
    return Outcomes(target_type=target_type, actual=np.asarray(actual, dtype=float),
                    classes=CLASSES[target_type], **more)


def add_fit(rows: list[LogRow], number: int, model: str, *, predictors: int = 1,
            kept: bool = True) -> None:
    """Add to the log `rows` a fit that reads so many `predictors`, with a Model card where it
    is `kept`."""
    names = [f"x{place}" for place in range(1, predictors + 1)]
    record_action(rows, "model_tried", target="value", model=f"model-{number}",
                  reason="It was tried.", parameters={
                      "fit": number, "full_name": f"The {model} numbered {number}",
                      "row": model, "predictors": names, "settings": {},
                      "segment_rule": "all rows", "branch": BRANCH, "sample": {},
                      "rows_read": 9, "scores": {}, "hash": str(number)})
    if kept:
        nothing = dict.fromkeys(ACTIONS["model_fitted"].parameters)
        record_action(rows, "model_fitted", target="value", model=f"value-{number}",
                      reason="It was fitted.",
                      parameters=nothing | {"row": model, "predictors": names, "fit": number})


def add_scores(rows: list[LogRow], number: int, part: str, outcomes: Outcomes,
               predicted: np.ndarray, *, rows_hash: str = "", **more: object) -> None:
    """Add to the log `rows` the statistics of the fit `number` on a `part`, as a run logs
    them. Two fits on one part were scored on the same rows unless `rows_hash` says else."""
    found = raw_statistics.statistics_of(outcomes, np.asarray(predicted, dtype=float),
                                         **DRAWS, resamples=0)
    logged = {name: found[name] for name in ("policy", "rows", "units", "raw", "weighted")}
    if outcomes.weights is not None:
        logged["rows"] = logged["rows"] | {"scored_weight": float(outcomes.weights.sum())}
    if not outcomes.is_number:
        logged |= {"classes": found["classes"], "positive": found["positive"]}
    if outcomes.target_type == "categorical":
        logged["by_class"] = {name: {own: each["value"] for own, each in held.items()}
                              for name, held in found["by_class"].items()}
    record_action(rows, "statistics_kept", target="value", model=f"model-{number}",
                  reason="It was scored.", parameters={
                      **logged, "fit": number, "set": "", "population": BRANCH, "route": "",
                      "part": part, "rows_hash": rows_hash or part,
                      "measures": {name: each["value"]
                                   for name, each in found["measures"].items()},
                      "reasons": {name: each["reason"]
                                  for name, each in found["measures"].items()
                                  if each["reason"]},
                      "interval": {}, **more})


def average_of(outcomes: Outcomes, rows: int) -> np.ndarray:
    """What the baseline predicts of `rows` rows: the mean, or each class's share."""
    actual = outcomes.actual
    if outcomes.target_type == "categorical":
        shares = np.bincount(actual.astype(int), minlength=len(outcomes.classes)) / len(actual)
        return np.tile(shares, (rows, 1))
    return np.full(rows, actual.mean())


def log_on(outcomes: Outcomes, models: Mapping[str, np.ndarray], *, part: str = CONFIRMATION
           ) -> pd.DataFrame:
    """The performance log of a baseline, fit 1, and then each of `models`, all scored on the
    same rows of `part`, by each one's name. Training has the same rows, for the baseline."""
    rows: list[LogRow] = []
    average = average_of(outcomes, len(outcomes.actual))
    for number, (name, predicted) in enumerate({"baseline": average, **models}.items(), 1):
        add_fit(rows, number, name, predictors=number - 1)
        if name == "baseline":
            add_scores(rows, number, TRAINING, outcomes, predicted)
        add_scores(rows, number, part, outcomes, predicted)
    log = performance_log.log_of(rows)
    return log[log["part"] == part].set_index("model", drop=False)


def assert_reasoned(row: pd.Series, own: list[str]) -> None:
    """Fail unless each measure `own` to the Target has a value or a reason, never both, and no
    other measure has either."""
    reasons = row["reasons"]
    for name in dict.fromkeys([*NUMBER_MEASURES, *YES_NO_MEASURES, *CLASS_MEASURES]):
        if name in own:
            assert pd.isna(row[name]) == bool(reasons.get(name)), name
        else:
            assert pd.isna(row[name]) and name not in reasons, name


# --- Each measure, against another calculation ------------------------------------------------


@pytest.mark.parametrize("is_weighted", [False, True])
def test_a_number_s_measures_are_those_worked_out_apart(is_weighted: bool) -> None:
    rng = np.random.default_rng(1)
    actual = rng.normal(50, 4, 80)
    predicted = actual + rng.normal(0.5, 2, 80)
    weights = rng.integers(1, 5, 80).astype(float) if is_weighted else None
    outcomes = outcomes_of("numeric", actual, weights=weights,
                           units=np.repeat(np.arange(20), 4))
    row = log_on(outcomes, {"ols": predicted}).loc["ols"]
    weighed = {"sample_weight": weights}
    assert row["mean_absolute_error"] == pytest.approx(
        metrics.mean_absolute_error(actual, predicted, **weighed), rel=CLOSE)
    assert row["root_mean_squared_error"] == pytest.approx(
        metrics.root_mean_squared_error(actual, predicted, **weighed), rel=CLOSE)
    assert row["r_squared"] == pytest.approx(metrics.r2_score(actual, predicted, **weighed),
                                             rel=CLOSE)
    assert row["mean_error"] == pytest.approx(np.average(actual - predicted, weights=weights),
                                              rel=CLOSE)
    if not is_weighted:
        assert row["median_error"] == pytest.approx(np.median(np.abs(actual - predicted)))
        assert row["p90_error"] == pytest.approx(np.quantile(np.abs(actual - predicted), 0.9))
        assert row["bias"] == pytest.approx(np.median(actual - predicted))
    baseline = np.average((actual - actual.mean()) ** 2, weights=weights)
    assert row["gain_over_baseline"] == pytest.approx(
        100 * (1 - metrics.mean_squared_error(actual, predicted, **weighed) / baseline))
    assert (row["rows"], row["units"]) == (80, 20)
    assert_reasoned(row, NUMBER_MEASURES)


@pytest.mark.parametrize("is_weighted", [False, True])
def test_a_yes_no_target_s_measures_are_those_worked_out_apart(is_weighted: bool) -> None:
    rng = np.random.default_rng(2)
    actual = rng.integers(0, 2, 90)
    chance = np.clip(0.3 + 0.35 * actual + rng.normal(0, 0.2, 90), 0.02, 0.98)
    weights = rng.integers(1, 5, 90).astype(float) if is_weighted else None
    outcomes = outcomes_of("boolean", actual, weights=weights)
    row = log_on(outcomes, {"logit": chance}).loc["logit"]
    weighed, called = {"sample_weight": weights}, chance >= 0.5
    for name, value in {
            "auc": metrics.roc_auc_score(actual, chance, **weighed),
            "log_loss": metrics.log_loss(actual, chance, **weighed),
            "brier": metrics.brier_score_loss(actual, chance, **weighed),
            "calibration": np.average(actual - chance, weights=weights),
            "accuracy": metrics.accuracy_score(actual, called, **weighed),
            "balanced_accuracy": metrics.balanced_accuracy_score(actual, called, **weighed),
            "recall": metrics.recall_score(actual, called, **weighed),
            "specificity": metrics.recall_score(actual, called, pos_label=0, **weighed),
            "precision": metrics.precision_score(actual, called, **weighed),
            "f1": metrics.f1_score(actual, called, **weighed)}.items():
        assert row[name] == pytest.approx(value, rel=1e-6), name
    assert row["policy"] == "standard"
    assert_reasoned(row, YES_NO_MEASURES)


@pytest.mark.parametrize("is_weighted", [False, True])
def test_three_classes_measures_are_those_worked_out_apart(is_weighted: bool) -> None:
    rng = np.random.default_rng(3)
    actual = rng.integers(0, 3, 120)
    chances = rng.dirichlet(np.ones(3), 120) + 0.6 * np.eye(3)[actual]
    chances /= chances.sum(axis=1, keepdims=True)
    weights = rng.integers(1, 5, 120).astype(float) if is_weighted else None
    row = log_on(outcomes_of("categorical", actual, weights=weights),
                 {"logit": chances}).loc["logit"]
    weighed, called = {"sample_weight": weights}, chances.argmax(axis=1)
    assert row["log_loss"] == pytest.approx(metrics.log_loss(actual, chances, **weighed))
    assert row["accuracy"] == pytest.approx(metrics.accuracy_score(actual, called, **weighed))
    assert row["balanced_accuracy"] == pytest.approx(
        metrics.balanced_accuracy_score(actual, called, **weighed))
    assert row["macro_f1"] == pytest.approx(
        metrics.f1_score(actual, called, average="macro", **weighed))
    precision, recall, f1, _ = metrics.precision_recall_fscore_support(
        actual, called, **weighed)
    assert row["by_class"] == {name: pytest.approx(
        {"precision": precision[place], "recall": recall[place], "f1": f1[place]})
        for place, name in enumerate(CLASSES["categorical"])}
    assert_reasoned(row, CLASS_MEASURES)


def test_a_class_never_predicted_has_no_precision_and_still_counts_in_macro_f1() -> None:
    actual = np.repeat([0, 1, 2], [40, 40, 10])
    chances = np.eye(3)[np.where(actual == 2, 0, actual)] * 0.8 + 0.2 / 3
    row = log_on(outcomes_of("categorical", actual), {"logit": chances}).loc["logit"]
    assert row["by_class"]["c"] == {"precision": None, "recall": 0, "f1": 0}
    assert row["macro_f1"] == pytest.approx(metrics.f1_score(
        actual, chances.argmax(axis=1), average="macro"))


# --- What can't be worked out ----------------------------------------------------------------


def test_no_yes_at_all_leaves_what_needs_one_empty_with_its_reason() -> None:
    row = log_on(outcomes_of("boolean", np.zeros(40)),
                 {"logit": np.linspace(0.1, 0.4, 40)}).loc["logit"]
    for name in ("auc", "recall", "precision", "f1"):
        assert pd.isna(row[name]) and row["reasons"][name].endswith("."), name
    assert row["accuracy"] == row["specificity"] == 1
    assert_reasoned(row, YES_NO_MEASURES)
    assert_nothing_recovered(row)


def assert_nothing_recovered(row: pd.Series) -> None:
    """Fail unless neither reading of the signal recovered has a value, and each says why."""
    for name in ("share_of_best", "share_of_ceiling_low", "share_of_ceiling_high"):
        assert pd.isna(row[name]), name
    for name in ("share_of_best", "share_of_ceiling"):
        assert "can't tell" in row["reasons"][name].lower(), name
        assert row["reasons"][name].endswith("."), name


def test_a_target_with_no_variance_has_errors_and_no_share_of_anything() -> None:
    row = log_on(outcomes_of("numeric", np.full(40, 7.0)),
                 {"ols": np.full(40, 7.5)}).loc["ols"]
    assert row["mean_absolute_error"] == pytest.approx(0.5)
    for name in ("r_squared", "gain_over_baseline"):
        assert pd.isna(row[name]) and row["reasons"][name], name
    assert_nothing_recovered(row)


def test_one_unit_has_its_measures() -> None:
    actual = np.arange(12.0)
    row = log_on(outcomes_of("numeric", actual, units=np.zeros(12)), {"ols": actual + 1}
                 ).loc["ols"]
    assert row["units"] == 1
    assert row["mean_absolute_error"] == pytest.approx(1)
    assert_reasoned(row, NUMBER_MEASURES)


def test_a_model_worse_than_the_average_is_below_0_and_never_clipped() -> None:
    rng = np.random.default_rng(4)
    actual = rng.normal(size=300)
    actual -= actual.mean()
    log = log_on(outcomes_of("numeric", actual), {"good": 0.5 * actual, "bad": -actual})
    # The miss of "good" is a quarter of the baseline's, and that of "bad" four times.
    assert log.loc["good", "gain_over_baseline"] == pytest.approx(75)
    assert log.loc["bad", "gain_over_baseline"] == pytest.approx(-300)
    assert log.loc["bad", "share_of_best"] == pytest.approx(
        100 * log.loc["bad", "gain_over_baseline"] / log.loc["good", "gain_over_baseline"])


# --- The gains, and the share of the best found -----------------------------------------------


def test_the_share_of_the_best_is_of_the_best_gain_on_the_same_rows() -> None:
    rng = np.random.default_rng(5)
    signal = rng.normal(size=400)
    actual = signal + rng.normal(size=400)
    log = log_on(outcomes_of("numeric", actual), {"half": 0.5 * signal, "whole": signal})
    gains = log["gain_over_baseline"]
    assert log.loc["baseline", "gain_over_baseline"] == pytest.approx(0)
    assert log.loc["baseline", "share_of_best"] == pytest.approx(0)
    assert log.loc["whole", "share_of_best"] == pytest.approx(100)
    assert log.loc["half", "share_of_best"] == pytest.approx(
        100 * gains["half"] / gains["whole"])


@pytest.mark.parametrize("part", [TRAINING, VALIDATION])
def test_no_signal_recovered_is_read_before_confirmation(part: str) -> None:
    rng = np.random.default_rng(6)
    signal = rng.normal(size=400)
    log = log_on(outcomes_of("numeric", signal + rng.normal(size=400)), {"ols": signal},
                 part=part)
    row = log[log["model"] == "ols"].iloc[0]
    assert not pd.isna(row["gain_over_baseline"])
    for name in ("share_of_best", "share_of_ceiling_low", "share_of_ceiling_high"):
        assert pd.isna(row[name]), name
    for name in ("share_of_best", "share_of_ceiling"):
        assert "Confirmation" in row["reasons"][name], name


@pytest.mark.parametrize(("rarest", "can_tell"), [(99, False), (100, True)])
@pytest.mark.parametrize("target_type", ["boolean", "categorical"])
def test_under_100_training_rows_of_a_class_can_t_tell(target_type: str, rarest: int,
                                                       can_tell: bool) -> None:
    assert performance_log.FEWEST_OF_A_CLASS == 100
    others = [300] * (len(CLASSES[target_type]) - 1)
    actual = np.repeat(np.arange(len(others) + 1), [*others, rarest])
    chances = 0.5 * np.eye(len(others) + 1)[actual] + 0.5 / (len(others) + 1)
    if target_type == "boolean":
        chances = chances[:, 1]
    row = log_on(outcomes_of(target_type, actual), {"logit": chances}).loc["logit"]
    assert row["gain_over_baseline"] > 0
    if can_tell:
        assert row["share_of_best"] == pytest.approx(100)
    else:
        assert pd.isna(row["share_of_best"])
        assert "can't tell" in row["reasons"]["share_of_best"].lower()
        assert "100" in row["reasons"]["share_of_best"]


def test_where_no_model_beats_the_baseline_nothing_can_be_told() -> None:
    rng = np.random.default_rng(7)
    actual = rng.normal(size=300)
    log = log_on(outcomes_of("numeric", actual), {"ols": -0.1 * actual, "knn": -0.2 * actual})
    assert (log.loc[["ols", "knn"], "gain_over_baseline"] < 0).all()
    assert log["share_of_best"].isna().all()
    for reasons in log["reasons"]:
        assert "can't tell" in reasons["share_of_best"].lower()


def test_a_fit_scored_on_other_rows_than_the_baseline_has_no_gain_over_it() -> None:
    rng = np.random.default_rng(8)
    actual = rng.normal(size=60)
    outcomes = outcomes_of("numeric", actual)
    rows: list[LogRow] = []
    add_fit(rows, 1, "baseline", predictors=0)
    add_fit(rows, 2, "knn")
    add_scores(rows, 1, VALIDATION, outcomes, np.zeros(60))
    add_scores(rows, 2, VALIDATION, outcomes, 0.9 * actual, rows_hash="a sample")
    log = performance_log.log_of(rows).set_index("model")
    assert pd.isna(log.loc["knn", "gain_over_baseline"])
    assert "same rows" in log.loc["knn", "reasons"]["gain_over_baseline"]


# --- The log's rows ---------------------------------------------------------------------------


def test_a_model_dropped_before_validation_has_training_s_row_alone() -> None:
    actual = np.arange(30.0)
    outcomes = outcomes_of("numeric", actual)
    rows: list[LogRow] = []
    add_fit(rows, 1, "baseline", predictors=0)
    add_fit(rows, 2, "ols", predictors=3, kept=False)
    for number, part in ((1, TRAINING), (1, VALIDATION), (2, TRAINING)):
        add_scores(rows, number, part, outcomes, actual + number)
    log = performance_log.log_of(rows)
    assert list(log.columns) == COLUMNS
    dropped = log[log["number"] == 2]
    assert dropped["part"].tolist() == [TRAINING]
    (row,) = dropped.to_dict("records")
    assert (row["full_name"], row["kept"], row["size"]) == ("The ols numbered 2", False, 3)
    assert (row["branch"], row["segment"], row["set"]) == (BRANCH, "all rows", "")
    assert row["search"] in performance_log.SEARCHES


def test_a_log_from_before_the_statistics_gives_no_performance_log() -> None:
    rows: list[LogRow] = []
    add_fit(rows, 1, "baseline", predictors=0)
    assert statistics_of(rows) is None
    assert performance_log.log_of(rows) is None


def test_the_log_gives_the_ceiling_its_run_logged_as_a_range() -> None:
    actual = np.arange(30.0)
    outcomes = outcomes_of("numeric", actual)
    rows: list[LogRow] = []
    for number, model, ceiling in ((1, "baseline", {"low": 0.0, "high": 0.0, "reason": ""}),
                                   (2, "ols", {"low": 41.5, "high": 97.25, "reason": ""}),
                                   (3, "knn", {"low": None, "high": None,
                                               "reason": "It can't tell, for this reason."})):
        add_fit(rows, number, model)
        add_scores(rows, number, CONFIRMATION, outcomes, actual + number, ceiling=ceiling)
    log = performance_log.log_of(rows).set_index("model")
    assert log.loc["ols", ["share_of_ceiling_low", "share_of_ceiling_high"]].tolist() == [
        41.5, 97.25]
    assert "share_of_ceiling" not in log.loc["ols", "reasons"]
    assert log.loc["knn", "reasons"]["share_of_ceiling"] == "It can't tell, for this reason."
    # One figure would hide how wide the range is.
    assert "share_of_ceiling" not in log.columns


# --- Where the truth is known -----------------------------------------------------------------


def test_what_a_model_caught_is_100_at_the_truth_and_0_at_its_average() -> None:
    truth = np.random.default_rng(9).normal(3, 2, 200)
    level = np.full(200, truth.mean())
    for predicted, caught in ((truth, 100), (level, 0), ((truth + level) / 2, 75),
                              (2 * level - truth, -300)):
        value, reason = performance_log.caught_of(truth, predicted)
        assert value == pytest.approx(caught, abs=1e-9)
        assert reason == ""


def test_what_a_model_caught_counts_the_weights_and_every_class() -> None:
    rng = np.random.default_rng(10)
    truth, predicted = rng.dirichlet(np.ones(3), size=(2, 50))
    times = rng.integers(1, 4, 50)
    weighted, _ = performance_log.caught_of(truth, predicted, weights=times.astype(float))
    repeated, _ = performance_log.caught_of(np.repeat(truth, times, axis=0),
                                            np.repeat(predicted, times, axis=0))
    assert weighted == pytest.approx(repeated)
    level = np.average(truth, axis=0, weights=times)
    assert weighted == pytest.approx(100 * (
        1 - (times @ (predicted - truth) ** 2).sum() / (times @ (truth - level) ** 2).sum()))


def test_nothing_can_be_caught_of_a_truth_that_doesn_t_vary() -> None:
    value, reason = performance_log.caught_of(np.full(20, 0.3), np.linspace(0, 1, 20))
    assert value is None
    assert reason.endswith(".")


# --- The ceiling, from rows that repeat ------------------------------------------------------


REPEATS = 4


def made_table(target_type: str, seed: int, *, profiles: int = 1_250, signal: float = 1.0
               ) -> tuple[Outcomes, np.ndarray, np.ndarray]:
    """What happened on `profiles` groups of REPEATS rows with the same Predictor values, each
    row a Unit of its own; the truth, a fifth of a number's variance at a `signal` of 1; and
    each row's profile."""
    rng = np.random.default_rng([45, seed])
    codes = np.repeat(np.arange(profiles), REPEATS)
    score = signal * rng.normal(size=profiles)[codes]
    if target_type == "numeric":
        return outcomes_of("numeric", score + rng.normal(0, 2, len(codes))), score, codes
    if target_type == "boolean":
        truth = 1 / (1 + np.exp(-score))
        return outcomes_of("boolean", rng.random(len(codes)) < truth), truth, codes
    raised = np.exp(np.column_stack([score, -score, 0 * score]))
    truth = raised / raised.sum(axis=1, keepdims=True)
    drawn_at = rng.random((len(codes), 1))
    return outcomes_of("categorical", (drawn_at > truth.cumsum(axis=1)[:, :2]).sum(axis=1)
                       ), truth, codes


def shrunk(truth: np.ndarray, share: float) -> np.ndarray:
    """The `truth` moved towards its average, so that `share` of it is left."""
    level = truth.mean(axis=0)
    return level + share * (truth - level)


def range_of(outcomes: Outcomes, predicted: np.ndarray, codes: np.ndarray) -> dict[str, object]:
    """The one of `ceilings_of` a model beside the baseline."""
    average = average_of(outcomes, len(outcomes.actual))
    return performance_log.ceilings_of(outcomes, {1: predicted}, average, codes, **DRAWS)[1]


@pytest.mark.parametrize("target_type", list(CLASSES))
def test_both_estimates_beside_the_known_truth(target_type: str) -> None:
    held, tables = 0, 12
    for seed in range(tables):
        outcomes, truth, codes = made_table(target_type, seed)
        half, best = shrunk(truth, 0.5), shrunk(truth, 0.8)
        caught, _ = performance_log.caught_of(truth, half)
        assert caught == pytest.approx(75)
        found = range_of(outcomes, half, codes)
        assert found["reason"] == ""
        assert found["low"] < found["high"]
        held += found["low"] <= caught <= found["high"]
        # The best model misses some of the signal, so the share of it reads too high.
        log = log_on(outcomes, {"half": half, "best": best})
        assert log.loc["best", "share_of_best"] == pytest.approx(100)
        assert caught - 6 < log.loc["half", "share_of_best"] < 100
    # A range at 95% misses the truth in about one table of 20.
    assert held >= tables - 2


@pytest.mark.parametrize("target_type", list(CLASSES))
def test_with_no_signal_the_ceiling_can_t_tell(target_type: str) -> None:
    outcomes, _, codes = made_table(target_type, 1, signal=0)
    noise = np.random.default_rng(11).normal(0, 0.02, len(codes))
    average = average_of(outcomes, len(codes))
    guess = average + (noise[:, np.newaxis] * [1, -1, 0] if average.ndim == 2 else noise)
    assert_can_t_tell(range_of(outcomes, guess, codes))


def assert_can_t_tell(found: dict[str, object]) -> None:
    """Fail unless a ceiling has no range, and says why."""
    assert (found["low"], found["high"]) == (None, None)
    assert "can't tell" in found["reason"].lower()
    assert found["reason"].endswith(".")


def test_without_rows_that_repeat_the_ceiling_can_t_tell() -> None:
    outcomes, truth, codes = made_table("numeric", 2)
    assert_can_t_tell(range_of(outcomes, truth, np.arange(len(codes))))


def test_rows_that_repeat_within_one_unit_alone_say_nothing_of_the_noise() -> None:
    outcomes, truth, codes = made_table("numeric", 3)
    alone = outcomes_of("numeric", outcomes.actual, units=codes)
    assert_can_t_tell(range_of(alone, truth, codes))


def test_one_unit_and_a_target_with_no_variance_have_no_ceiling() -> None:
    actual = np.random.default_rng(12).normal(size=40)
    codes = np.repeat(np.arange(10), 4)
    one_unit = outcomes_of("numeric", actual, units=np.zeros(40))
    assert_can_t_tell(range_of(one_unit, actual / 2, codes))
    assert_can_t_tell(range_of(outcomes_of("numeric", np.full(40, 7.0)), np.full(40, 7.5),
                               codes))


def test_a_unit_whose_rows_are_copies_adds_no_quiet_of_its_own() -> None:
    # Two Units a profile, each with four copies of its row. Counted as eight rows, their
    # spread shows about half the noise, and the truth would look like a third of the ceiling.
    rng = np.random.default_rng(13)
    profiles, copies = 4_000, 4
    signal = np.repeat(rng.normal(size=profiles), 2)
    actual = signal + rng.normal(0, 2, 2 * profiles)
    outcomes = outcomes_of("numeric", np.repeat(actual, copies),
                           units=np.repeat(np.arange(2 * profiles), copies))
    found = range_of(outcomes, np.repeat(signal, copies),
                     np.repeat(np.arange(profiles), 2 * copies))
    assert found["low"] <= 100 <= found["high"]
    assert found["low"] > 50


def test_rows_with_no_prediction_still_show_the_noise() -> None:
    outcomes, truth, codes = made_table("numeric", 4)
    predicted = truth.copy()
    # One row of each profile is predicted, so those rows alone repeat nothing.
    predicted[np.arange(len(codes)) % REPEATS > 0] = math.nan
    found = range_of(outcomes, predicted, codes)
    assert found["reason"] == ""
    assert found["low"] < found["high"]


def test_the_ceiling_is_the_same_each_time_and_counts_the_weights() -> None:
    outcomes, truth, codes = made_table("numeric", 5)
    half = shrunk(truth, 0.5)
    found = range_of(outcomes, half, codes)
    assert range_of(outcomes, half, codes) == found
    same = outcomes_of("numeric", outcomes.actual, weights=np.full(len(codes), 2.0))
    assert range_of(same, half, codes) == pytest.approx(found)
    # The profiles that weigh most are those the model reads well.
    heavy = outcomes_of("numeric", outcomes.actual,
                        weights=np.where(np.abs(truth) > 1, 5.0, 1.0))
    assert range_of(heavy, half, codes) != pytest.approx(found)


@pytest.mark.scaling
def test_the_ceiling_scales_with_the_rows() -> None:
    def job_at(rows: int) -> Callable[[], object]:
        outcomes, truth, codes = made_table("numeric", 6, profiles=rows // REPEATS)
        return lambda: range_of(outcomes, truth, codes)

    check_time_scales(job_at, ROWS, turns=3)


@pytest.mark.scaling
def test_the_ceiling_scales_with_the_models() -> None:
    # Units of several rows, so what is held for each model is less than its rows.
    outcomes, truth, codes = made_table("numeric", 7, profiles=5_000)
    units = np.random.default_rng(45).permutation(len(codes)) % 2_000
    outcomes = outcomes_of("numeric", outcomes.actual, units=units)
    average = average_of(outcomes, len(codes))

    def job_at(models: int) -> Callable[[], object]:
        predictions = dict.fromkeys(range(models), truth)
        return lambda: performance_log.ceilings_of(outcomes, predictions, average, codes,
                                                   **DRAWS)

    check_time_scales(job_at, (10, 20), turns=3)
    check_peak_flat(job_at, (10, 20))


# --- The graph --------------------------------------------------------------------------------


def test_the_graph_has_a_dot_for_each_model_in_its_search_s_colour() -> None:
    assert performance_log.SEARCHES == ("readable", "black-box", "both")
    table = pd.DataFrame({
        "full_name": [f"Model {number}" for number in range(1, 8)],
        "size": [1, 3, 5, 3, 6, 6, 9],
        "share_of_best": [20.0, 64.0, 80.0, 71.0, 100.0, -12.0, None],
        "search": [*performance_log.SEARCHES, *performance_log.SEARCHES, "both"]})
    chart = charts_models.signal_recovered_chart(table, "delivery", "graph:signal-recovered",
                                                 drawn_for=DRAWN_FOR)
    assert contract_problems_of(chart) == []
    dots = marks(drawn(chart), "circle", "point")
    # A model that can't be told isn't drawn.
    assert len(dots) == 6
    said = [dot.findtext("title", default="") for dot in dots]
    assert all(any(name in text for text in said) for name in table["full_name"][:6])
    # Each search is one series with a look of its own.
    looks = {dot.get("class") for dot in dots}
    assert len(looks) == len(chart.series) == 3
    # The share reads too high, and the axis says so.
    assert "at most" in chart.y_title.lower()
