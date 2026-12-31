"""The raw counts and sums behind each score, and what two models did on the same rows (0.7
build ticket 31).

These tests set the interface of `raw_statistics`, a new module that holds the arithmetic
alone:

- `Outcomes`: what happened on some rows: `target_type`, `actual` (a number, or a class's
  place in `classes`, NaN where unknown), `classes` in order, the `positive` one by name (yes,
  the last, by default for a yes/no Target), each row's `weights` and `units`, or None, and
  the `columns` a cost can name.
- `Policy`: how chances become classes: a `name`, a yes/no `threshold`, `costs` by actual
  class and then decided class, each a number or a column's name, and their `cost_units`.
  `STANDARD` is the threshold 0.5, at which a chance is a yes. With costs and no threshold, a
  row gets the class with the least expected cost.
- `statistics_of(outcomes, predicted, ...)`: a dict that JSON can hold. `predicted` is a
  number, a chance of yes, or a row of each class's chance; NaN where there is none.
  - `rows`: how many were `eligible` and `scored`, how many had a prediction (`predicted`),
    and those `excluded` by reason, "no_target" before "no_prediction", each row once. `units`
    counts the scored rows' Units.
  - `policy`: its settings, with `at_threshold`, the class of a chance equal to the threshold.
  - `raw` and `weighted`: the same totals with each row counted once, and by its weight (None
    without weights). Of classes: `matrix`, a list for each actual class of the rows predicted
    as each; the summed `log_loss` and `squared_error` of the chances; and, with costs, `cost`
    and `cost_by_error`, laid out as `matrix`. Of a number: the summed `error` (actual less
    predicted), `absolute_error` and `squared_error`, the `mean_actual` and the `variation`
    about it.
  - `measures`: each by name, with its `value`, the `numerator` and `denominator` of a share,
    the `reason` where it has no value, its interval's `low` and `high`, and an
    `interval_reason` where it has none. They are weighted where the rows are. `by_class`
    holds each class's own.
- `pooled_statistics_of(several)`: the statistics of all their rows, from their totals. What
  totals can't give, such as a median, has no value and says why.
- `partitioned_statistics_of(outcomes, predicted, labels, ...)`: the statistics by label. A
  row with no label is refused, so each row counts once.
- `paired_statistics_of(outcomes, predicted, reference, ...)`: a model beside a reference.
  `rows` are those both can be scored on, with "no_reference" a third reason. `outcomes`
  counts `both_right`, `corrected`, `introduced` and `both_wrong`, or for a number `better`,
  `worse` and `same`; `weighted_outcomes` is the same by weight. `predictions` counts the rows
  both predict (`compared`), known outcome or not, and those whose prediction (`changed`) and
  class (`changed_class`) differ. `gains` holds each measure's improvement, above 0 where the
  model does better, with its paired interval.
- `served_statistics_of(outcomes, predictions, served, ...)`: a set of models as it served,
  from each fit's `predictions` by number. `Served` holds each row's `routes` (the branch that
  served it, "" for the fallback) and `decisions` (why), each branch's `paths` from the first
  one, the `fits` by branch and the `fallback`. The result has the `whole`, three exclusive
  views, `by_route`, `by_fit` and `by_decision`, and `comparisons`: each `route` ("" for the
  whole set) against the fit of each branch above it, by `reference_branch` and
  `reference_fit`, as `paired`.
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable

import numpy as np
import pytest
from sklearn import metrics

from eda_helper import raw_statistics
from eda_helper.raw_statistics import Outcomes, Policy, Served
from eda_helper.refusals import Refused


SEED, LEVEL, RESAMPLES = 31, 0.95, 200
DRAWN = {"seed": SEED, "level": LEVEL, "resamples": RESAMPLES}
NO_YES = ("no", "yes")
COSTS = {"no": {"no": 0, "yes": 1}, "yes": {"no": 5, "yes": 0}}
CLOSE = 1e-9


def yes_no(actual: list[float], **more: object) -> Outcomes:
    """The outcomes of a yes/no Target, 1 for yes."""
    return Outcomes(target_type="boolean", actual=np.array(actual, dtype=float),
                    classes=NO_YES, **more)


def number(actual: list[float] | np.ndarray, **more: object) -> Outcomes:
    """The outcomes of a number Target."""
    return Outcomes(target_type="numeric", actual=np.asarray(actual, dtype=float), **more)


def statistics(outcomes: Outcomes, predicted: list[float] | np.ndarray, **more: object
               ) -> dict[str, object]:
    """The statistics of `predicted`, which JSON can hold with no NaN in them."""
    found = raw_statistics.statistics_of(outcomes, np.asarray(predicted, dtype=float),
                                         **{**DRAWN, **more})
    json.dumps(found, allow_nan=False)
    return found


def paired(outcomes: Outcomes, predicted: list[float] | np.ndarray,
           reference: list[float] | np.ndarray, **more: object) -> dict[str, object]:
    """The paired statistics of `predicted` beside `reference`, which JSON can hold."""
    found = raw_statistics.paired_statistics_of(
        outcomes, np.asarray(predicted, dtype=float), np.asarray(reference, dtype=float),
        **{**DRAWN, **more})
    json.dumps(found, allow_nan=False)
    return found


def values_of(measures: dict[str, dict[str, object]]) -> dict[str, float | None]:
    """Each measure's value."""
    return {name: measure["value"] for name, measure in measures.items()}


def assert_no_value(measure: dict[str, object]) -> None:
    """A measure that can't be worked out has neither a number nor an interval, and says why."""
    assert (measure["value"], measure["low"], measure["high"]) == (None, None, None)
    assert measure["reason"].endswith(".")


def drawn_rows(units: np.ndarray) -> list[np.ndarray]:
    """The rows of each seeded resample of whole Units, worked out one at a time."""
    names = np.unique(units)
    drawn = np.random.default_rng(SEED).integers(0, len(names), (RESAMPLES, len(names)))
    return [np.concatenate([np.flatnonzero(units == names[each]) for each in one])
            for one in drawn]


def interval_by_hand(measure: Callable[[np.ndarray], float], units: np.ndarray
                     ) -> tuple[float, float]:
    """The middle 95% of `measure` over the resamples, given the rows of each."""
    low, high = np.quantile([measure(rows) for rows in drawn_rows(units)], [0.025, 0.975])
    return pytest.approx(low, rel=CLOSE), pytest.approx(high, rel=CLOSE)


def ends_of(measure: dict[str, object]) -> tuple[float, float]:
    """The two ends of a measure's interval."""
    return measure["low"], measure["high"]


@dataclasses.dataclass(frozen=True)
class Made:
    """Rows made here: a yes/no outcome and a number, each with two models' predictions, whole
    weights, and Units of several rows."""

    yes: np.ndarray
    chance: np.ndarray
    other_chance: np.ndarray
    value: np.ndarray
    predicted: np.ndarray
    other_predicted: np.ndarray
    weights: np.ndarray
    units: np.ndarray


@pytest.fixture(scope="module")
def made() -> Made:
    """The rows. No test changes them."""
    rng = np.random.default_rng(7)
    rows = 240
    signal = rng.normal(size=rows)
    chance = 1 / (1 + np.exp(-signal))
    value = 100 + 5 * signal + rng.normal(size=rows)
    return Made(yes=(rng.random(rows) < chance).astype(float),
                # Rounded, so that chances tie, at 0.5 among other places.
                chance=np.round(chance, 1).clip(0.05, 0.95),
                other_chance=np.round(1 / (1 + np.exp(-signal - rng.normal(size=rows))), 1
                                      ).clip(0.05, 0.95),
                value=value, predicted=100 + 5 * signal,
                other_predicted=100 + 4 * signal + rng.normal(size=rows),
                weights=rng.integers(1, 5, rows).astype(float),
                units=np.repeat(np.arange(rows // 4), 4)[rng.permutation(rows)])


# --- Classes ---------------------------------------------------------------------------------


def test_a_small_table_worked_out_by_hand() -> None:
    # Actual no: two right, one called yes. Actual yes: one called no, two right.
    found = statistics(yes_no([0, 0, 0, 1, 1, 1]), [0.1, 0.2, 0.7, 0.4, 0.5, 0.9])
    assert found["rows"] == {"eligible": 6, "scored": 6, "predicted": 6,
                             "excluded": {"no_target": 0, "no_prediction": 0}}
    assert (found["classes"], found["positive"]) == (["no", "yes"], "yes")
    assert found["raw"]["matrix"] == [[2, 1], [1, 2]]
    assert found["weighted"] is None
    measures = found["measures"]
    for name, top, bottom in (("prevalence", 3, 6), ("accuracy", 4, 6), ("recall", 2, 3),
                              ("specificity", 2, 3), ("precision", 2, 3), ("f1", 4, 6)):
        held = measures[name]
        assert (held["numerator"], held["denominator"]) == (top, bottom), name
        assert measures[name]["value"] == pytest.approx(top / bottom), name
        assert measures[name]["reason"] == ""
    # Of the 9 pairs of a yes and a no, the yes has the higher chance in 7.
    assert measures["auc"]["value"] == pytest.approx(7 / 9)
    assert found["raw"]["squared_error"] == pytest.approx(1.16)


@pytest.mark.parametrize("is_weighted", [False, True])
def test_each_rate_and_loss_of_a_yes_no_target_is_scikit_learn_s(made: Made,
                                                                 is_weighted: bool) -> None:
    weights = made.weights if is_weighted else None
    found = statistics(yes_no(made.yes, weights=weights, units=made.units), made.chance)
    decided = made.chance >= 0.5
    given = {"sample_weight": weights}
    share = np.average(made.yes, weights=weights)
    assert values_of(found["measures"]) == pytest.approx({
        "prevalence": share, "accuracy": metrics.accuracy_score(made.yes, decided, **given),
        "balanced_accuracy": metrics.balanced_accuracy_score(made.yes, decided, **given),
        "recall": metrics.recall_score(made.yes, decided, **given),
        "specificity": metrics.recall_score(made.yes, decided, pos_label=0, **given),
        "precision": metrics.precision_score(made.yes, decided, **given),
        "f1": metrics.f1_score(made.yes, decided, **given),
        "auc": metrics.roc_auc_score(made.yes, made.chance, **given),
        "brier": metrics.brier_score_loss(made.yes, made.chance, **given),
        "log_loss": metrics.log_loss(made.yes, made.chance, **given),
        "calibration": share - np.average(made.chance, weights=weights)}, rel=CLOSE)


def test_raw_counts_stay_beside_the_weighted_ones(made: Made) -> None:
    found = statistics(yes_no(made.yes, weights=made.weights), made.chance)
    decided = made.chance >= 0.5
    assert found["raw"]["matrix"] == metrics.confusion_matrix(made.yes, decided).tolist()
    weighted = metrics.confusion_matrix(made.yes, decided, sample_weight=made.weights)
    assert np.array(found["weighted"]["matrix"]) == pytest.approx(weighted)
    # The rates are the weighted ones, and so is what each is a share of.
    recall = found["measures"]["recall"]
    assert recall["denominator"] == pytest.approx(made.weights[made.yes == 1].sum())
    assert found["raw"] == statistics(yes_no(made.yes), made.chance)["raw"]


def test_class_zero_as_the_positive_one_swaps_the_rates_and_moves_no_decision() -> None:
    actual, chance = [0, 0, 0, 1, 1], [0.5, 0.2, 0.1, 0.4, 0.9]
    yes, no = (statistics(yes_no(actual, positive=name), chance) for name in ("yes", "no"))
    # A chance of yes of exactly 0.5 stays a yes whichever class is the positive one.
    assert yes["raw"]["matrix"] == no["raw"]["matrix"] == [[2, 1], [1, 1]]
    assert no["measures"]["recall"]["value"] == pytest.approx(2 / 3)
    assert no["measures"]["specificity"]["value"] == yes["measures"]["recall"]["value"] == 0.5
    assert no["measures"]["precision"]["value"] == pytest.approx(2 / 3)
    assert no["measures"]["prevalence"]["value"] == pytest.approx(3 / 5)
    for name in ("auc", "brier", "log_loss", "accuracy"):
        assert no["measures"][name]["value"] == pytest.approx(yes["measures"][name]["value"])
    assert no["measures"]["calibration"]["value"] == pytest.approx(
        -yes["measures"]["calibration"]["value"])
    # Both classes' own rates are there either way.
    assert yes["by_class"]["no"]["recall"]["value"] == pytest.approx(2 / 3)
    assert yes["by_class"] == no["by_class"]


def test_with_no_positive_row_the_rates_of_it_say_why_they_are_missing() -> None:
    measures = statistics(yes_no([0, 0, 0]), [0.1, 0.6, 0.2])["measures"]
    for name in ("recall", "auc"):
        assert_no_value(measures[name])
    assert (measures["recall"]["numerator"], measures["recall"]["denominator"]) == (0, 0)
    assert (measures["prevalence"]["value"], measures["precision"]["value"]) == (0, 0)
    assert measures["specificity"]["value"] == pytest.approx(2 / 3)


def test_with_no_predicted_positive_precision_says_why_it_is_missing() -> None:
    measures = statistics(yes_no([0, 1, 1]), [0.1, 0.4, 0.2])["measures"]
    assert_no_value(measures["precision"])
    assert measures["precision"]["denominator"] == 0
    assert (measures["recall"]["value"], measures["f1"]["value"]) == (0, 0)
    without = statistics(yes_no([0, 0, 0]), [0.1, 0.4, 0.2])["measures"]
    # Neither an actual nor a predicted one: nothing is left for F1 to be a share of.
    assert_no_value(without["f1"])
    assert without["recall"]["reason"] != without["precision"]["reason"]


def test_several_classes_have_the_whole_matrix_and_each_class_s_own_rates() -> None:
    rng = np.random.default_rng(3)
    names = ("low", "middle", "high", "never")
    actual = rng.integers(0, 3, 90).astype(float)
    chances = rng.dirichlet(np.ones(4), 90)
    found = statistics(Outcomes(target_type="ordinal", actual=actual, classes=names), chances)
    decided = chances.argmax(axis=1)
    matrix = metrics.confusion_matrix(actual, decided, labels=range(4))
    assert found["classes"] == list(names)
    assert found["raw"]["matrix"] == matrix.tolist()
    right = np.eye(4)[actual.astype(int)]
    assert found["measures"]["accuracy"]["value"] == pytest.approx((decided == actual).mean())
    assert found["measures"]["log_loss"]["value"] == pytest.approx(
        metrics.log_loss(actual, chances, labels=range(4)))
    assert found["measures"]["brier"]["value"] == pytest.approx(
        ((right - chances) ** 2).sum(axis=1).mean())
    for code, name in enumerate(names[:3]):
        own = found["by_class"][name]
        assert (own["recall"]["numerator"], own["recall"]["denominator"]) == (
            matrix[code, code], matrix[code].sum())
        assert own["precision"]["denominator"] == matrix[:, code].sum()
        assert own["auc"]["value"] == pytest.approx(
            metrics.roc_auc_score(actual == code, chances[:, code]))
    # A class with no row keeps its place, and the mean of the recalls leaves it out.
    assert_no_value(found["by_class"]["never"]["recall"])
    assert found["measures"]["balanced_accuracy"]["value"] == pytest.approx(
        np.mean([matrix[code, code] / matrix[code].sum() for code in range(3)]))


# --- Policies and costs ----------------------------------------------------------------------


def test_the_same_chances_support_several_policies_each_with_its_own_counts() -> None:
    outcomes, chance = yes_no([0, 0, 1, 1]), [0.1, 0.3, 0.3, 0.8]
    standard = statistics(outcomes, chance)
    lower = statistics(outcomes, chance, policy=Policy(
        name="error_costs", threshold=0.3, costs=COSTS, cost_units="hours"))
    assert standard["raw"]["matrix"] == [[2, 0], [1, 1]]
    # A chance equal to the threshold is a yes.
    assert lower["raw"]["matrix"] == [[1, 1], [0, 2]]
    assert standard["policy"] == {"name": "standard", "threshold": 0.5, "at_threshold": "yes",
                                  "costs": None, "cost_units": ""}
    assert lower["policy"] == {"name": "error_costs", "threshold": 0.3, "at_threshold": "yes",
                               "costs": COSTS, "cost_units": "hours"}
    for name in ("auc", "brier", "log_loss", "prevalence"):
        assert standard["measures"][name] == lower["measures"][name], name


def test_the_realized_cost_is_kept_by_type_of_error_raw_and_weighted(made: Made) -> None:
    policy = Policy(name="error_costs", threshold=0.3, costs=COSTS)
    found = statistics(yes_no(made.yes, weights=made.weights, units=made.units), made.chance,
                       policy=policy)
    decided = made.chance >= 0.3
    each = np.where(made.yes == 1, np.where(decided, 0, 5), np.where(decided, 1, 0))
    false_yes, false_no = ((made.yes == 0) & decided).sum(), ((made.yes == 1) & ~decided).sum()
    assert found["raw"]["cost_by_error"] == [[0, false_yes], [5 * false_no, 0]]
    assert found["raw"]["cost"] == false_yes + 5 * false_no
    assert found["weighted"]["cost"] == pytest.approx((each * made.weights).sum())
    cost = found["measures"]["cost"]
    assert cost["value"] == pytest.approx(np.average(each, weights=made.weights))
    assert ends_of(cost) == interval_by_hand(
        lambda rows: np.average(each[rows], weights=made.weights[rows]), made.units)
    assert "cost" not in statistics(yes_no(made.yes), made.chance)["measures"]


def test_a_cost_named_by_a_column_is_read_row_by_row() -> None:
    outcomes = yes_no([1, 1, 0], columns={"parts": np.array([7.0, 11.0, 100.0])})
    costs = {"no": {"no": 0, "yes": 2}, "yes": {"no": "parts", "yes": 0}}
    found = statistics(outcomes, [0.1, 0.9, 0.8],
                       policy=Policy(name="error_costs", threshold=0.5, costs=costs))
    assert found["raw"]["cost_by_error"] == [[0, 2], [7, 0]]


def test_costs_with_no_threshold_take_the_class_with_the_least_expected_cost() -> None:
    costs = {"a": {"a": 0, "b": 1, "c": 4}, "b": {"a": 2, "b": 0, "c": 1},
             "c": {"a": 9, "b": 3, "c": 0}}
    chances = np.array([[0.6, 0.1, 0.3], [0.8, 0.2, 0.0], [0.1, 0.2, 0.7]])
    outcomes = Outcomes(target_type="categorical", actual=np.array([0.0, 0.0, 2.0]),
                        classes=("a", "b", "c"))
    found = statistics(outcomes, chances, policy=Policy(name="error_costs", threshold=None,
                                                        costs=costs))
    # The first row's likeliest class is a, but b's expected cost is 1.5 and a's is 2.9.
    assert found["raw"]["matrix"] == [[1, 1, 0], [0, 0, 0], [0, 0, 1]]
    assert found["raw"]["cost"] == 1


# --- Numbers ---------------------------------------------------------------------------------


def test_a_number_s_sums_and_measures_worked_out_again(made: Made) -> None:
    found = statistics(number(made.value, units=made.units), made.predicted)
    error = made.value - made.predicted
    variation = ((made.value - made.value.mean()) ** 2).sum()
    assert found["raw"] == pytest.approx({
        "error": error.sum(), "absolute_error": np.abs(error).sum(),
        "squared_error": (error ** 2).sum(), "mean_actual": made.value.mean(),
        "variation": variation}, rel=CLOSE)
    wanted = {"mean_error": error.mean(), "mean_absolute_error": np.abs(error).mean(),
              "mean_squared_error": (error ** 2).mean(),
              "root_mean_squared_error": np.sqrt((error ** 2).mean()),
              "r_squared": metrics.r2_score(made.value, made.predicted),
              "median_error": np.median(np.abs(error)),
              "p90_error": np.quantile(np.abs(error), 0.9), "bias": np.median(error)}
    values = values_of(found["measures"])
    assert values.pop("interval_coverage") is None
    assert values == pytest.approx(wanted, rel=CLOSE)


def test_a_number_s_weighted_sums_count_each_row_by_its_weight(made: Made) -> None:
    found = statistics(number(made.value, weights=made.weights), made.predicted)
    # A whole weight is as many copies of the row.
    copies = np.repeat(np.arange(len(made.value)), made.weights.astype(int))
    copied = statistics(number(made.value[copies]), made.predicted[copies])
    assert found["weighted"] == pytest.approx(copied["raw"], rel=CLOSE)
    assert found["raw"] == statistics(number(made.value), made.predicted)["raw"]
    for name in ("mean_absolute_error", "r_squared", "mean_error"):
        assert found["measures"][name]["value"] == pytest.approx(
            copied["measures"][name]["value"], rel=CLOSE), name


def test_with_no_variance_r_squared_says_why_it_is_missing() -> None:
    measures = statistics(number([4, 4, 4]), [4, 5, 3])["measures"]
    assert_no_value(measures["r_squared"])
    assert measures["r_squared"]["denominator"] == 0
    assert measures["mean_absolute_error"]["value"] == pytest.approx(2 / 3)


def test_a_prediction_interval_s_coverage_counts_its_ends_as_inside() -> None:
    outcomes = number([1, 2, 3, 4])
    bounds = (np.array([1.0, 0, 0, 0]), np.array([9.0, 2, 1, 9]))
    measures = statistics(outcomes, [1, 1, 1, 1], bounds=bounds)["measures"]
    coverage = measures["interval_coverage"]
    assert (coverage["numerator"], coverage["denominator"], coverage["value"]) == (3, 4, 0.75)
    without = statistics(outcomes, [1, 1, 1, 1])["measures"]["interval_coverage"]
    assert_no_value(without)


# --- What is left out, and what no row can say ------------------------------------------------


def test_each_row_left_out_is_counted_once_with_its_reason() -> None:
    outcomes = yes_no([1, np.nan, 0, np.nan, 1], weights=np.array([1.0, 1, 2, 1, 3]),
                      units=np.array([5, 6, 5, 7, 8]))
    found = statistics(outcomes, [0.9, 0.9, np.nan, np.nan, 0.2])
    # The fourth row lacks both and counts under the first reason alone.
    assert found["rows"] == {"eligible": 5, "scored": 2, "predicted": 3,
                             "excluded": {"no_target": 2, "no_prediction": 1}}
    assert found["units"] == 2
    assert found["raw"]["matrix"] == [[0, 0], [1, 1]]
    assert found["measures"]["accuracy"]["denominator"] == 4


def test_a_chance_missing_for_one_class_leaves_the_row_out() -> None:
    outcomes = Outcomes(target_type="categorical", actual=np.array([0.0, 1.0]),
                        classes=("a", "b", "c"))
    found = statistics(outcomes, [[0.5, np.nan, 0.5], [0.2, 0.7, 0.1]])
    assert found["rows"]["excluded"] == {"no_target": 0, "no_prediction": 1}


@pytest.mark.parametrize("kind", ["yes_no", "number"])
def test_rows_with_no_known_outcome_make_no_claim_of_accuracy(kind: str) -> None:
    outcomes = {"yes_no": yes_no, "number": number}[kind]([np.nan] * 3)
    found = statistics(outcomes, [0.2, 0.6, 0.9])
    assert (found["rows"]["scored"], found["rows"]["predicted"], found["units"]) == (0, 3, 0)
    for measure in found["measures"].values():
        assert_no_value(measure)
    beside = paired(outcomes, [0.2, 0.6, 0.9], [0.2, 0.4, 0.8])
    # The change in prediction can still be told, and nothing more.
    assert (beside["predictions"]["compared"], beside["predictions"]["changed"]) == (3, 2)
    assert set(beside["outcomes"].values()) == {0}
    for gain in beside["gains"].values():
        assert_no_value(gain)


# --- Intervals -------------------------------------------------------------------------------


def test_an_interval_resamples_whole_units(made: Made) -> None:
    of_number = statistics(number(made.value, units=made.units), made.predicted)["measures"]
    error = made.value - made.predicted
    assert ends_of(of_number["mean_absolute_error"]) == interval_by_hand(
        lambda rows: np.abs(error[rows]).mean(), made.units)
    assert ends_of(of_number["median_error"]) == interval_by_hand(
        lambda rows: np.median(np.abs(error[rows])), made.units)
    of_classes = statistics(yes_no(made.yes, units=made.units), made.chance)["measures"]
    decided = made.chance >= 0.5
    for name, score in (("recall", metrics.recall_score),
                        ("precision", metrics.precision_score),
                        ("accuracy", metrics.accuracy_score)):
        assert ends_of(of_classes[name]) == interval_by_hand(
            lambda rows, score=score: score(made.yes[rows], decided[rows]), made.units), name
    assert ends_of(of_classes["auc"]) == interval_by_hand(
        lambda rows: metrics.roc_auc_score(made.yes[rows], made.chance[rows]), made.units)


def test_one_unit_has_scores_and_a_reason_for_no_interval() -> None:
    one = statistics(yes_no([0, 1, 1], units=np.array([4, 4, 4])), [0.2, 0.7, 0.4])
    assert one["units"] == 1
    accuracy = one["measures"]["accuracy"]
    assert accuracy["value"] == pytest.approx(2 / 3)
    assert ends_of(accuracy) == (None, None)
    assert accuracy["interval_reason"].endswith(".")
    gain = paired(yes_no([0, 1], units=np.array([4, 4])), [0.2, 0.7], [0.6, 0.7])["gains"][
        "accuracy"]
    assert (gain["value"], *ends_of(gain)) == (0.5, None, None)
    assert gain["interval_reason"].endswith(".")


def test_a_measure_undefined_on_some_resample_has_no_interval_and_says_so() -> None:
    # With one yes in twelve rows, many resamples draw none.
    recall = statistics(yes_no([1] + [0] * 11), [0.9] + [0.1] * 11)["measures"]["recall"]
    assert (recall["value"], *ends_of(recall)) == (1, None, None)
    assert recall["interval_reason"].endswith(".")
    assert recall["reason"] == ""


# --- Pools and partitions ---------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["yes_no", "number"])
def test_every_partition_adds_up_to_the_whole(made: Made, kind: str) -> None:
    outcomes, predicted = {
        "yes_no": (yes_no(made.yes, weights=made.weights), made.chance),
        "number": (number(made.value, weights=made.weights), made.predicted)}[kind]
    predicted = np.where(np.arange(len(predicted)) % 11 == 0, np.nan, predicted)
    labels = np.array(["small", "middle", "large"], dtype=object)[
        np.minimum(np.arange(len(predicted)) // 20, 2)]
    parts = raw_statistics.partitioned_statistics_of(outcomes, predicted, labels, **DRAWN)
    whole = statistics(outcomes, predicted)
    assert set(parts) == {"small", "middle", "large"}
    pooled = raw_statistics.pooled_statistics_of(list(parts.values()))
    assert pooled["rows"] == whole["rows"]
    for name in ("raw", "weighted"):
        for total, value in whole[name].items():
            assert np.array(pooled[name][total]) == pytest.approx(
                np.array(value), rel=CLOSE), total
    # Counts are pooled before the rates, so these are the whole's and no mean of the parts'.
    added = {"yes_no": ("recall", "precision", "f1", "balanced_accuracy", "log_loss", "brier"),
             "number": ("mean_absolute_error", "root_mean_squared_error", "r_squared")}[kind]
    for name in added:
        assert pooled["measures"][name]["value"] == pytest.approx(
            whole["measures"][name]["value"], rel=CLOSE), name
    for name in {"yes_no": ("auc",), "number": ("median_error", "p90_error")}[kind]:
        assert_no_value(pooled["measures"][name])


def test_a_row_in_no_part_of_a_partition_is_refused() -> None:
    with pytest.raises(Refused, match="row"):
        raw_statistics.partitioned_statistics_of(
            yes_no([0, 1]), np.array([0.1, 0.9]), np.array(["north", None], dtype=object),
            **DRAWN)


# --- Two models on the same rows --------------------------------------------------------------


def test_the_four_paired_outcomes_reconcile_with_each_model_s_own_counts(made: Made) -> None:
    outcomes = yes_no(made.yes, weights=made.weights, units=made.units)
    found = paired(outcomes, made.chance, made.other_chance)
    right, was_right = ((chance >= 0.5) == made.yes for chance in (made.chance,
                                                                   made.other_chance))
    masks = {"both_right": right & was_right, "corrected": right & ~was_right,
             "introduced": ~right & was_right, "both_wrong": ~right & ~was_right}
    assert found["outcomes"] == {name: mask.sum() for name, mask in masks.items()}
    assert min(found["outcomes"].values()) > 0
    assert sum(found["outcomes"].values()) == found["rows"]["scored"]
    assert found["weighted_outcomes"] == pytest.approx(
        {name: made.weights[mask].sum() for name, mask in masks.items()})
    model, reference = (statistics(outcomes, chance)["raw"]["matrix"]
                        for chance in (made.chance, made.other_chance))
    assert found["outcomes"]["both_right"] + found["outcomes"]["corrected"] == np.trace(model)
    assert found["outcomes"]["both_right"] + found["outcomes"]["introduced"] == np.trace(
        reference)


def test_a_gain_s_interval_is_of_the_paired_difference(made: Made) -> None:
    found = paired(yes_no(made.yes, units=made.units), made.chance, made.other_chance)
    gains = found["gains"]
    brier = (made.yes - made.other_chance) ** 2 - (made.yes - made.chance) ** 2
    assert gains["brier"]["value"] == pytest.approx(brier.mean(), rel=CLOSE)
    assert ends_of(gains["brier"]) == interval_by_hand(lambda rows: brier[rows].mean(),
                                                       made.units)
    losses = [metrics.log_loss(made.yes, chance) for chance in (made.other_chance, made.chance)]
    assert gains["log_loss"]["value"] == pytest.approx(losses[0] - losses[1], rel=CLOSE)
    # Above 0 is better for every measure, the shares among them.
    counted = found["outcomes"]
    assert gains["accuracy"]["value"] == pytest.approx(
        (counted["corrected"] - counted["introduced"]) / found["rows"]["scored"])


def test_a_number_s_paired_rows_are_better_worse_or_the_same(made: Made) -> None:
    reference = made.other_predicted.copy()
    reference[:9] = made.predicted[:9]
    found = paired(number(made.value, units=made.units), made.predicted, reference)
    size, was = np.abs(made.value - made.predicted), np.abs(made.value - reference)
    assert found["outcomes"] == {"better": (size < was).sum(), "worse": (size > was).sum(),
                                 "same": 9}
    assert found["gains"]["mean_absolute_error"]["value"] == pytest.approx((was - size).mean())
    assert found["gains"]["mean_squared_error"]["value"] == pytest.approx(
        (was ** 2 - size ** 2).mean())
    assert found["gains"]["median_error"]["value"] == pytest.approx(
        np.median(was) - np.median(size))
    assert ends_of(found["gains"]["median_error"]) == interval_by_hand(
        lambda rows: np.median(was[rows]) - np.median(size[rows]), made.units)


def test_a_changed_prediction_is_not_a_changed_loss() -> None:
    # The first number moves from 2 too low to 2 too high.
    moved = paired(number([10, 10]), [12, 10], [8, 10])
    assert moved["predictions"] == {"compared": 2, "changed": 1, "changed_class": None}
    assert moved["outcomes"] == {"better": 0, "worse": 0, "same": 2}
    assert moved["gains"]["mean_absolute_error"]["value"] == 0
    # The first row goes from one wrong class to another.
    outcomes = Outcomes(target_type="categorical", actual=np.array([0.0, 1.0]),
                        classes=("a", "b", "c"))
    classes = paired(outcomes, [[0.2, 0.7, 0.1], [0.1, 0.8, 0.1]],
                     [[0.2, 0.1, 0.7], [0.2, 0.7, 0.1]])
    assert classes["predictions"] == {"compared": 2, "changed": 2, "changed_class": 1}
    assert classes["outcomes"] == {"both_right": 1, "corrected": 0, "introduced": 0,
                                   "both_wrong": 1}


def test_two_models_are_compared_only_on_rows_both_can_be_scored_on() -> None:
    found = paired(yes_no([1, 0, 1, np.nan, 0]), [0.9, np.nan, 0.8, 0.7, 0.1],
                   [0.2, 0.1, np.nan, 0.7, 0.3])
    assert found["rows"] == {"eligible": 5, "scored": 2, "predicted": 3, "excluded": {
        "no_target": 1, "no_prediction": 1, "no_reference": 1}}
    assert found["outcomes"] == {"both_right": 1, "corrected": 1, "introduced": 0,
                                 "both_wrong": 0}
    assert found["predictions"] == {"compared": 3, "changed": 2, "changed_class": 1}


def test_a_policy_decides_both_models_classes_and_prices_the_change() -> None:
    policy = Policy(name="error_costs", threshold=0.3, costs=COSTS)
    found = paired(yes_no([1, 1, 0, 0]), [0.3, 0.6, 0.1, 0.4], [0.2, 0.9, 0.2, 0.1],
                   policy=policy)
    assert found["outcomes"] == {"both_right": 2, "corrected": 1, "introduced": 1,
                                 "both_wrong": 0}
    # A yes found saves 5, and a new false yes costs 1.
    assert found["gains"]["cost"]["value"] == pytest.approx((5 - 1) / 4)


# --- A set of models, as it served -----------------------------------------------------------

FIRST, NORTH, RUSH, SOUTH = (f"value-branch-{number}" for number in range(1, 5))


@dataclasses.dataclass(frozen=True)
class MadeSet:
    """A tree of four branches that served some rows, and the statistics of it."""

    outcomes: Outcomes
    predictions: dict[int, np.ndarray]
    served: Served
    found: dict[str, object]


@pytest.fixture(scope="module")
def made_set(made: Made) -> MadeSet:
    """A set in which the south's own fit was never made, so it reads the first branch's, and
    rows no branch serves read the fallback, for either of two reasons."""
    rows = len(made.value)
    rng = np.random.default_rng(5)
    routes = np.array([RUSH, NORTH, SOUTH, ""], dtype=object)[np.arange(rows) % 4]
    decisions = np.where(routes == "", "unseen level", "its own branch").astype(object)
    decisions[routes == SOUTH] = "too few rows"
    predictions = {number: made.value + rng.normal(scale=scale, size=rows)
                   for number, scale in ((1, 3.0), (2, 2.0), (3, 1.0))}
    predictions[3][0] = np.nan
    served = Served(routes=routes, decisions=decisions,
                    paths={FIRST: (FIRST,), NORTH: (FIRST, NORTH), RUSH: (FIRST, NORTH, RUSH),
                           SOUTH: (FIRST, SOUTH)},
                    fits={FIRST: 1, NORTH: 2, RUSH: 3, SOUTH: 1}, fallback=1)
    outcomes = number(made.value, units=made.units)
    return MadeSet(outcomes=outcomes, predictions=predictions, served=served,
                   found=raw_statistics.served_statistics_of(outcomes, predictions, served,
                                                             **DRAWN))


def test_a_set_is_scored_on_what_served_each_row(made_set: MadeSet) -> None:
    routes, predictions = made_set.served.routes, made_set.predictions
    used = np.select([routes == RUSH, routes == NORTH], [predictions[3], predictions[2]],
                     predictions[1])
    assert made_set.found["whole"] == statistics(made_set.outcomes, used)


@pytest.mark.parametrize(("view", "labels"), [
    ("by_route", {RUSH, NORTH, SOUTH, ""}), ("by_fit", {1, 2, 3}),
    ("by_decision", {"its own branch", "too few rows", "unseen level"})])
def test_each_exclusive_view_of_a_set_counts_each_row_once(made_set: MadeSet, view: str,
                                                           labels: set[object]) -> None:
    parts, whole = made_set.found[view], made_set.found["whole"]
    assert set(parts) == labels
    pooled = raw_statistics.pooled_statistics_of(list(parts.values()))
    assert pooled["rows"] == whole["rows"]
    assert pooled["raw"] == pytest.approx(whole["raw"], rel=CLOSE)


def test_each_serving_step_is_compared_with_the_all_rows_model_and_every_ancestor(
        made_set: MadeSet) -> None:
    comparisons = {(each["route"], each["reference_branch"]): each
                   for each in made_set.found["comparisons"]}
    # The south reads the first branch's own fit, so it has nothing to be compared with.
    assert set(comparisons) == {("", FIRST), (NORTH, FIRST), (RUSH, FIRST), (RUSH, NORTH)}
    assert {key: (each["fit"], each["reference_fit"]) for key, each in comparisons.items()} == {
        ("", FIRST): (None, 1), (NORTH, FIRST): (2, 1), (RUSH, FIRST): (3, 1),
        (RUSH, NORTH): (3, 2)}
    inside = made_set.served.routes == RUSH
    here = dataclasses.replace(made_set.outcomes, actual=made_set.outcomes.actual[inside],
                               units=made_set.outcomes.units[inside])
    beside = comparisons[RUSH, NORTH]["paired"]
    assert beside == paired(here, made_set.predictions[3][inside],
                            made_set.predictions[2][inside])
    # The row the specialist can't predict is left out of both models' scores.
    assert beside["rows"]["excluded"]["no_prediction"] == 1
    assert beside["rows"]["scored"] == inside.sum() - 1
