"""The counts and sums behind each score of a model, and what two models did on the same rows.

`statistics_of` gives one model's: which rows it was scored on and why the others weren't, the
actual-by-predicted counts or the summed errors, raw and weighted, and each measure with what it
is a share of, or why it has no value. `pooled_statistics_of` adds up several of those before it
works out a rate, `partitioned_statistics_of` gives them for each group of rows,
`paired_statistics_of` sets one model beside another on the rows both can be scored on, and
`served_statistics_of` reads a set of models as it served each row. Each gives values JSON can
hold. It knows nothing of a run: the caller gives the outcomes, the predictions and the policy.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .artifacts import json_number_of
from .intervals import estimates_with_unit_intervals_of, unit_codes_of
from .refusals import refuse
from .segments import _resampled_aucs_of, error_statistics_of
from .suite_models import NUMBER_TYPES, YES_AT, predicted_classes_of, row_losses_of
from .text import number_text


@dataclass(frozen=True, kw_only=True)
class Outcomes:
    """What happened on some rows: each one's `actual` number, or its class's place in
    `classes`, NaN where unknown. A yes/no Target's classes are its no and then its yes, and its
    `positive` one is the last unless named. `weights` and `units` give each row's, or None:
    without `units`, each row is a Unit of its own. `columns` are those a cost can name."""

    target_type: str
    actual: np.ndarray
    classes: Sequence[str] = ()
    positive: str | None = None
    weights: np.ndarray | None = None
    units: np.ndarray | None = None
    columns: Mapping[str, np.ndarray] | None = None

    @property
    def is_number(self) -> bool:
        """Whether the Target is a number."""
        return self.target_type in NUMBER_TYPES

    @property
    def is_yes_no(self) -> bool:
        """Whether the Target is a yes/no one."""
        return self.target_type == "boolean"

    @property
    def positive_class(self) -> str | None:
        """A yes/no Target's positive class; None for any other Target."""
        if not self.is_yes_no:
            return None
        return self.classes[-1] if self.positive is None else self.positive

    def at(self, inside: np.ndarray) -> Outcomes:
        """The outcomes of the rows `inside` marks."""
        columns = self.columns
        if columns is not None:
            columns = {name: values[inside] for name, values in columns.items()}
        return replace(self, actual=self.actual[inside], columns=columns,
                       weights=None if self.weights is None else self.weights[inside],
                       units=None if self.units is None else self.units[inside])


@dataclass(frozen=True, kw_only=True)
class Policy:
    """How a model's chances become classes: at a yes/no `threshold`, at which a chance is a
    yes; else by `costs`, where a row gets the class with the least expected cost; else as the
    likeliest class. `costs` are by actual class and then decided class, each a number or a
    column's name, 0 where not given, in `cost_units`."""

    name: str
    threshold: float | None = None
    costs: Mapping[str, Mapping[str, float | str]] | None = None
    cost_units: str = ""

    def saved(self, outcomes: Outcomes) -> dict[str, object]:
        """The policy as it decided `outcomes`, with the class of a chance equal to the
        threshold. Only a yes/no Target has a threshold."""
        threshold, at_threshold = None, None
        if outcomes.is_yes_no and self.threshold is not None:
            threshold, at_threshold = float(self.threshold), outcomes.classes[1]
        costs = self.costs
        if costs is not None:
            costs = {actual: dict(decided) for actual, decided in costs.items()}
        return {"name": self.name, "threshold": threshold, "at_threshold": at_threshold,
                "costs": costs, "cost_units": self.cost_units}


STANDARD = Policy(name="standard", threshold=YES_AT)


@dataclass(frozen=True, kw_only=True)
class Served:
    """How a set of models served each row: `routes`, the branch that did, "" for the fallback,
    and `decisions`, why. `paths` gives the branches from the first one down to each, `fits` the
    fit each reads, and `fallback` the fit of a row no branch serves."""

    routes: np.ndarray
    decisions: np.ndarray
    paths: Mapping[str, Sequence[str]]
    fits: Mapping[str, int]
    fallback: int


@dataclass(frozen=True, kw_only=True)
class _Measured:
    """A measure on each of a batch of resamples: its `value`, and the `numerator` and
    `denominator` it is the share of, None where it is no share."""

    value: np.ndarray
    numerator: np.ndarray | None = None
    denominator: np.ndarray | None = None


_NO_ROWS = "No row here has both a known outcome and a prediction."
_NEEDS_ROWS = "It needs each row's own prediction, and these are totals."
_NO_INTERVAL_ASKED = "No interval was worked out here."
_UNDEFINED_ON_A_DRAW = ("On at least one resample of the Units it has no value, so its "
                        "interval can't be worked out.")
_NO_BOUNDS = "No prediction interval was given for these rows."
_NO_COST = "A row scored here has no known cost."
# Where a gain is measured, whether a larger value is better; None where the nearest to 0 is.
_IS_LARGER_BETTER: dict[str, bool | None] = {
    "accuracy": True, "balanced_accuracy": True, "recall": True, "specificity": True,
    "precision": True, "f1": True, "auc": True, "brier": False, "log_loss": False,
    "calibration": None, "cost": False, "mean_error": None, "mean_absolute_error": False,
    "mean_squared_error": False, "root_mean_squared_error": False, "r_squared": True,
    "median_error": False, "p90_error": False, "bias": None}


# --- One model --------------------------------------------------------------------------------


def statistics_of(outcomes: Outcomes, predicted: np.ndarray, *, policy: Policy = STANDARD,
                  bounds: tuple[np.ndarray, np.ndarray] | None = None, seed: int, level: float,
                  resamples: int | None = None) -> dict[str, object]:
    """The statistics worked out from a model's `predicted` values (`run_log.statistics_of`
    reads those a run logged): a number, the chance of yes, or a row of each class's chance, NaN
    where there is none. `bounds` are the ends of a number's prediction intervals. Each
    measure's interval is at `level` from `resamples` of whole Units started by `seed`:
    `intervals.resamples_of(level)` of them where None, and no interval where 0.

    `rows` counts the rows `eligible`, `scored` and `predicted`, and those `excluded` under the
    first reason that applies. `raw` counts each row once and `weighted` by its weight. A
    measure is weighted where the rows are, and `by_class` holds those of each class against
    the rest. `calibration` is the share of a class less its mean chance, `mean_error` the mean
    of the actual less the predicted value, and `bias` its median."""
    has_prediction = _is_known(predicted)
    is_scored = scored_rows_of(outcomes, predicted)
    if bounds is not None:
        bounds = tuple(end[is_scored] for end in bounds)
    scored = _Scored(outcomes.at(is_scored), predicted[is_scored], policy, bounds)
    has_outcome = ~np.isnan(outcomes.actual)
    rows = {"eligible": len(is_scored), "scored": int(is_scored.sum()),
            "predicted": int(has_prediction.sum()),
            "excluded": {"no_target": int((~has_outcome).sum()),
                         "no_prediction": int((has_outcome & ~has_prediction).sum())}}
    measures = scored.measures(seed=seed, level=level, resamples=resamples)
    return {"rows": rows, "units": scored.unit_count, **scored.described(), **measures}


def scored_rows_of(outcomes: Outcomes, predicted: np.ndarray) -> np.ndarray:
    """Which rows have both a known outcome and a whole prediction."""
    return ~np.isnan(outcomes.actual) & _is_known(predicted)


def squared_misses_of(outcomes: Outcomes, predicted: np.ndarray) -> np.ndarray:
    """Each row's squared miss: of its number, of its chance of yes, or of every class's chance,
    summed. A yes/no Target's two chances miss by the same, so one of them is counted."""
    if outcomes.target_type in (*NUMBER_TYPES, "boolean"):
        return np.square(outcomes.actual - predicted)
    happened = outcomes.actual[:, np.newaxis] == np.arange(len(outcomes.classes))
    return np.square(predicted - happened).sum(axis=1)


def _is_known(predicted: np.ndarray) -> np.ndarray:
    """Which rows have a prediction, for every class where there are several."""
    known = np.isfinite(predicted)
    return known if known.ndim == 1 else known.all(axis=1)


class _Scored:
    """The rows a model was scored on, every one with an outcome and a prediction, and the
    totals and measures of them."""

    def __init__(self, outcomes: Outcomes, predicted: np.ndarray, policy: Policy,
                 bounds: tuple[np.ndarray, np.ndarray] | None = None) -> None:
        self.outcomes, self.predicted, self.policy = outcomes, predicted, policy
        self.count = len(predicted)
        self.units = np.arange(self.count) if outcomes.units is None else outcomes.units
        self.unit_count = len(np.unique(self.units))
        self.weights = outcomes.weights
        self.costs: np.ndarray | None = None
        if outcomes.is_number:
            self.error = outcomes.actual - predicted
            self.bounds = bounds
            return
        self.codes = outcomes.actual.astype(np.int64)
        self.chances = predicted
        if outcomes.is_yes_no:
            self.chances = np.column_stack([1 - predicted, predicted])
        self.decided = self._decisions()
        self.losses = row_losses_of(outcomes.actual, predicted, outcomes.target_type)
        self.squared = squared_misses_of(outcomes, predicted)
        if policy.costs is not None:
            self.costs = self._costs_of_rows()

    def described(self) -> dict[str, object]:
        """The classes, the policy and the totals, raw and weighted."""
        return {"classes": [str(name) for name in self.outcomes.classes],
                "positive": self.outcomes.positive_class,
                "policy": self.policy.saved(self.outcomes), "raw": self._totals(None),
                "weighted": None if self.weights is None else self._totals(self.weights)}

    # The policy.

    def _cost_table(self) -> tuple[np.ndarray, list[tuple[int, int, np.ndarray]]]:
        """The cost of each decided class for each actual one, and the costs that a column
        gives row by row, each with its actual and decided class, 0 in the first."""
        names = [str(name) for name in self.outcomes.classes]
        fixed = np.zeros((len(names), len(names)))
        by_row = []
        for actual, decided in self.policy.costs.items():
            for name, cost in decided.items():
                cell = names.index(actual), names.index(name)
                if isinstance(cost, str):
                    by_row.append((*cell, self.outcomes.columns[cost]))
                else:
                    fixed[cell] = cost
        return fixed, by_row

    def _decisions(self) -> np.ndarray:
        """Each row's class under the policy, as its place."""
        if self.outcomes.is_yes_no and self.policy.threshold is not None:
            return (self.predicted >= self.policy.threshold).astype(np.int64)
        if self.policy.costs is None:
            return predicted_classes_of(self.predicted, self.outcomes.target_type)
        fixed, by_row = self._cost_table()
        expected = self.chances @ fixed
        for actual, decided, cost in by_row:
            expected[:, decided] += self.chances[:, actual] * cost
        return np.argmin(expected, axis=1)

    def _costs_of_rows(self) -> np.ndarray:
        """What each row's decision cost."""
        fixed, by_row = self._cost_table()
        costs = fixed[self.codes, self.decided]
        for actual, decided, cost in by_row:
            here = (self.codes == actual) & (self.decided == decided)
            costs[here] = cost[here]
        return costs

    # The totals.

    def _totals(self, weights: np.ndarray | None) -> dict[str, object]:
        """The counts and sums of the rows, each counted by its weight, or once."""
        counted = np.ones(self.count) if weights is None else weights
        if self.outcomes.is_number:
            return self._number_totals(counted)
        size = len(self.outcomes.classes)
        cells = self.codes * size + self.decided
        matrix = np.bincount(cells, weights=weights, minlength=size ** 2)
        totals = {"matrix": matrix.reshape(size, size).tolist(),
                  "log_loss": json_number_of(counted @ self.losses),
                  "squared_error": json_number_of(counted @ self.squared)}
        if self.costs is not None:
            by_error = np.bincount(cells, weights=counted * self.costs, minlength=size ** 2)
            totals["cost"] = json_number_of(by_error.sum())
            known = np.where(np.isfinite(by_error), by_error, None)
            totals["cost_by_error"] = known.reshape(size, size).tolist()
        return totals

    def _number_totals(self, counted: np.ndarray) -> dict[str, float | None]:
        """`_totals` of a number's errors, with the mean of the actual values and their summed
        squared distances from it."""
        actual, total = self.outcomes.actual, counted.sum()
        mean, variation = math.nan, 0.0
        if total > 0:
            mean = counted @ actual / total
            variation = counted @ np.square(actual - mean)
        return {"error": json_number_of(counted @ self.error),
                "absolute_error": json_number_of(counted @ np.abs(self.error)),
                "squared_error": json_number_of(counted @ np.square(self.error)),
                "mean_actual": json_number_of(mean),
                "variation": json_number_of(variation)}

    # The measures.

    def measures(self, *, seed: int, level: float, resamples: int | None
                 ) -> dict[str, dict[str, object]]:
        """Each measure of the rows (`measures`), and of each class (`by_class`)."""
        if self.count == 0:
            empty = {name: _without_value(_NO_ROWS, 0, 0) for name in self.names()}
            return self._by_class(empty)
        # With no interval to work out, the rows are one Unit, which costs one sum a column.
        units = np.zeros(self.count, dtype=np.int64) if resamples == 0 else self.units
        measured = self.measured_on(unit_codes_of(units))
        once = measured(np.ones((1, len(np.unique(units))), dtype=np.int32))

        def values_on(counts: np.ndarray) -> dict[str, np.ndarray]:
            return {name: each.value for name, each in measured(counts).items()}

        ends = _intervals_of(values_on, units, seed, level, resamples)
        found = {}
        for name, each in once.items():
            numerator, denominator = None, None
            if each.numerator is not None:
                numerator, denominator = each.numerator[0], each.denominator[0]
            found[name] = _saved_measure_of(each.value[0], numerator, denominator, ends[name],
                                            self.reason_of(name),
                                            self.interval_reason_of(resamples))
        return self._by_class(found)

    def interval_reason_of(self, resamples: int | None) -> str:
        """Why these rows can't have an interval; "" where they can."""
        if resamples == 0:
            return _NO_INTERVAL_ASKED
        if self.unit_count < 2:
            return ("An interval resamples whole Units, so it needs at least 2, and these rows "
                    f"hold {number_text(self.unit_count)}.")
        return ""

    def names(self) -> list[str]:
        """The name of each measure these rows have, in order, a class's own as
        `_own_name_of` gives them."""
        if self.outcomes.is_number:
            return ["mean_error", "mean_absolute_error", "mean_squared_error",
                    "root_mean_squared_error", "r_squared", "median_error", "p90_error",
                    "bias", "interval_coverage"]
        names = ["accuracy", "balanced_accuracy", "brier", "log_loss"]
        if self.costs is not None:
            names.append("cost")
        for place in range(len(self.outcomes.classes)):
            names += [_own_name_of(name, place) for name in _OF_A_CLASS]
        return names

    def _by_class(self, found: dict[str, dict[str, object]]
                  ) -> dict[str, dict[str, object]]:
        """The measures `found`, each class's own apart, with a yes/no Target's positive
        class's among the whole Target's too."""
        if self.outcomes.is_number:
            return {"measures": found, "by_class": {}}
        by_class = {}
        for place, name in enumerate(self.outcomes.classes):
            by_class[str(name)] = {own: found.pop(_own_name_of(own, place))
                                   for own in _OF_A_CLASS}
        return {"measures": {**by_class.get(self.outcomes.positive_class, {}), **found},
                "by_class": by_class}

    def reason_of(self, name: str) -> str:
        """Why the measure `name` has no value where it has none."""
        if self.outcomes.is_number:
            return _reason_of(name, "")
        own, _, place = name.partition(" ")
        return _reason_of(own, str(self.outcomes.classes[int(place)]) if place else "")

    def measured_on(self, unit_codes: np.ndarray
                    ) -> Callable[[np.ndarray], dict[str, _Measured]]:
        """Every measure as one function of a batch of resamples' counts of the Units, each
        row's in `unit_codes`."""
        if self.outcomes.is_number:
            return self._number_measured_on(unit_codes)
        return self._classes_measured_on(unit_codes)

    def _sums_on(self, unit_codes: np.ndarray, columns: list[np.ndarray]
                 ) -> Callable[[np.ndarray], np.ndarray]:
        """The weighted sum of each of `columns` on each of a batch of resamples, a line for
        each column."""
        size = int(unit_codes.max()) + 1
        by_unit = np.column_stack([
            np.bincount(unit_codes, minlength=size,
                        weights=column if self.weights is None else column * self.weights)
            for column in columns])

        def sums_on(counts: np.ndarray) -> np.ndarray:
            return (counts @ by_unit).T

        return sums_on

    def _number_measured_on(self, unit_codes: np.ndarray
                            ) -> Callable[[np.ndarray], dict[str, _Measured]]:
        """`measured_on` for a number."""
        actual = self.outcomes.actual
        # A shift moves no distance from the mean, and centred values keep their digits.
        centred = actual - actual.mean()
        columns = [np.ones(self.count), self.error, np.abs(self.error), np.square(self.error),
                   centred, np.square(centred)]
        if self.bounds is not None:
            low, high = self.bounds
            columns += [(low <= actual) & (actual <= high), ~(np.isnan(low) | np.isnan(high))]
        sums_of = self._sums_on(unit_codes, columns)
        by_rank = error_statistics_of(actual, self.predicted, unit_codes, weights=self.weights)

        def measured(counts: np.ndarray) -> dict[str, _Measured]:
            rows, error, absolute, squared, total, squares, *covered = sums_of(counts)
            found = {"mean_error": _share_of(error, rows),
                     "mean_absolute_error": _share_of(absolute, rows),
                     "mean_squared_error": _share_of(squared, rows),
                     "root_mean_squared_error": _Measured(
                         value=np.sqrt(squared / rows), numerator=squared, denominator=rows)}
            variation = np.maximum(squares - total ** 2 / rows, 0)
            unexplained = _share_of(squared, variation)
            found["r_squared"] = replace(unexplained, value=1 - unexplained.value)
            ranked = by_rank(counts)
            for name in ("median_error", "p90_error", "bias"):
                found[name] = _Measured(value=ranked[name])
            found["interval_coverage"] = _Measured(value=np.full(len(rows), math.nan))
            if covered:
                found["interval_coverage"] = _share_of(*covered)
            return found

        return measured

    def _classes_measured_on(self, unit_codes: np.ndarray
                             ) -> Callable[[np.ndarray], dict[str, _Measured]]:
        """`measured_on` for classes."""
        places = range(len(self.outcomes.classes))
        is_right = self.codes == self.decided
        columns = [np.ones(self.count), is_right, self.losses, self.squared]
        for place in places:
            is_class = self.codes == place
            columns += [is_class, self.decided == place, is_class & is_right,
                        self.chances[:, place]]
        if self.costs is not None:
            columns.append(self.costs)
        sums_of = self._sums_on(unit_codes, columns)
        # A yes/no Target's two classes order the same pairs, so they share one AUC.
        ranked = [1] if self.outcomes.is_yes_no else places
        aucs_of = {place: _resampled_aucs_of(self.codes == place, self.chances[:, place],
                                             unit_codes, self.weights) for place in ranked}

        def measured(counts: np.ndarray) -> dict[str, _Measured]:
            sums = sums_of(counts)
            rows, right, loss, squared = sums[:4]
            aucs = {place: auc_of(counts) for place, auc_of in aucs_of.items()}
            own, recalls = {}, []
            for place in places:
                actually, decided, hits, chance = sums[4 + 4 * place:8 + 4 * place]
                rates = _rates_of(rows, actually, decided, hits)
                rates["auc"] = _Measured(value=aucs.get(place, aucs.get(1)))
                rates["calibration"] = _share_of(actually - chance, rows)
                recalls.append(rates["recall"].value)
                own |= {_own_name_of(name, place): rates[name] for name in _OF_A_CLASS}
            found = {"accuracy": _share_of(right, rows),
                     "balanced_accuracy": _Measured(value=_mean_of_known(np.array(recalls))),
                     "brier": _share_of(squared, rows), "log_loss": _share_of(loss, rows)}
            if self.costs is not None:
                found["cost"] = _share_of(sums[-1], rows)
            return found | own

        return measured


# The measures of one class against the rest, in order.
_OF_A_CLASS = ("prevalence", "recall", "specificity", "precision", "f1", "auc", "calibration")


def _own_name_of(measure: str, place: int) -> str:
    """How a batch of measures names the `measure` of the class at `place`."""
    return f"{measure} {place}"


def _rates_of(rows: np.ndarray, actually: np.ndarray, decided: np.ndarray, hits: np.ndarray
              ) -> dict[str, _Measured]:
    """The rates of one class from its counts: the `rows`, those `actually` it, those `decided`
    as it, and those both."""
    return {"prevalence": _share_of(actually, rows), "recall": _share_of(hits, actually),
            "specificity": _share_of(rows - actually - decided + hits, rows - actually),
            "precision": _share_of(hits, decided),
            "f1": _share_of(2 * hits, actually + decided)}


def _share_of(numerator: np.ndarray, denominator: np.ndarray) -> _Measured:
    """The first over the second, NaN where that is 0."""
    with np.errstate(divide="ignore", invalid="ignore"):
        value = np.where(denominator > 0, numerator / denominator, math.nan)
    return _Measured(value=value, numerator=numerator, denominator=denominator)


def _mean_of_known(values: np.ndarray) -> np.ndarray:
    """The mean of each column of `values` over its lines that aren't NaN."""
    known = ~np.isnan(values)
    return np.where(known, values, 0).sum(axis=0) / known.sum(axis=0)


def _intervals_of(values_of: Callable[[np.ndarray], dict[str, np.ndarray]], units: np.ndarray,
                  seed: int, level: float, resamples: int | None
                  ) -> dict[str, tuple[float, float]]:
    """The two ends of each value's interval, NaN where it has none."""
    found = estimates_with_unit_intervals_of(values_of, units, seed, level,
                                             resamples=resamples)
    return {name: (low, high) for name, (_, low, high) in found.items()}


def _saved_measure_of(value: float, numerator: float | None, denominator: float | None,
                      ends: tuple[float, float], reason: str, interval_reason: str
                      ) -> dict[str, object]:
    """A measure as it is saved: `reason` is why it has no value, where it has none, and
    `interval_reason` why no interval of these rows can be made, "" where one can."""
    if not math.isfinite(value):
        return _without_value(reason, numerator, denominator)
    low, high = (json_number_of(end) for end in ends)
    if low is None and not interval_reason:
        interval_reason = _UNDEFINED_ON_A_DRAW
    return {"value": float(value), "numerator": json_number_of(numerator),
            "denominator": json_number_of(denominator), "reason": "", "low": low, "high": high,
            "interval_reason": interval_reason}


def _without_value(reason: str, numerator: float | None = None,
                   denominator: float | None = None) -> dict[str, object]:
    """A measure that has no value, and so no interval, for this `reason`."""
    return {"value": None, "numerator": json_number_of(numerator),
            "denominator": json_number_of(denominator), "reason": reason, "low": None,
            "high": None, "interval_reason": reason}


def _reason_of(name: str, class_name: str) -> str:
    """Why the measure `name`, of the class `class_name` where it is of one, has no value on
    rows that were scored."""
    return {
        "recall": f"No row scored is {class_name}.",
        "specificity": f"Every row scored is {class_name}.",
        "precision": f"No row scored is predicted as {class_name}.",
        "f1": f"No row scored is {class_name}, or is predicted as it.",
        "auc": f"It needs rows that are {class_name} and rows that aren't.",
        "r_squared": "Every row scored has the same actual value, so there is no variation to "
                     "explain.",
        "interval_coverage": _NO_BOUNDS, "cost": _NO_COST}.get(name, _NO_ROWS)


# --- Pools and partitions ---------------------------------------------------------------------


def pooled_statistics_of(several: list[dict[str, object]]) -> dict[str, object]:
    """The statistics of all the rows of `several` together, from their totals: counts are added
    before a rate is worked out. They are of one Target and one policy, and no row is in two of
    them. What totals can't give, such as a median or an interval, has no value and says why.
    `units` is None, since a Unit can have rows in two of them."""
    first = several[0]
    counted = [each["rows"] for each in several]
    rows = _added_up(counted, ("eligible", "scored", "predicted"))
    rows["excluded"] = _added_up([held["excluded"] for held in counted],
                                 first["rows"]["excluded"])
    pooled = {"rows": rows, "units": None, "classes": first["classes"],
              "positive": first["positive"], "policy": first["policy"],
              "raw": _pooled_totals([each["raw"] for each in several],
                                    [held["scored"] for held in counted]),
              "weighted": None}
    if first["weighted"] is not None:
        # The mean error's denominator is the summed weight.
        weighed = [each["measures"].get("mean_error", {}).get("denominator")
                   for each in several]
        pooled["weighted"] = _pooled_totals([each["weighted"] for each in several], weighed)
    totals = pooled["raw"] if pooled["weighted"] is None else pooled["weighted"]
    pooled["by_class"] = {}
    for name in first["by_class"]:
        own = [each["by_class"][name] for each in several]
        pooled["by_class"][name] = _pooled_measures(own, totals, name, [])
    class_name = ""
    if first["positive"] is not None:
        class_name = first["positive"]
    recalls = [own["recall"]["value"] for own in pooled["by_class"].values()
               if own["recall"]["value"] is not None]
    pooled["measures"] = _pooled_measures([each["measures"] for each in several], totals,
                                          class_name, recalls)
    return pooled


def _added_up(several: list[dict[str, object]], names: Iterable[str]) -> dict[str, object]:
    """Each of `names`, a count, a sum or a table of them that `several` hold, added up."""
    added = {}
    for name in names:
        added[name] = np.sum([each[name] for each in several], axis=0).tolist()
    return added


def _pooled_totals(several: list[dict[str, object]], counts: list[float]
                   ) -> dict[str, object]:
    """The totals of `several` added up, each of rows that count as much as its place in
    `counts` says."""
    pooled = _added_up(several, [name for name in several[0]
                                 if name not in ("mean_actual", "variation")])
    if "variation" not in several[0]:
        return pooled
    known = [(each, count) for each, count in zip(several, counts, strict=True) if count]
    weighed = sum(count for _, count in known)
    if not known:
        return pooled | {"mean_actual": None, "variation": 0.0}
    mean = sum(each["mean_actual"] * count for each, count in known) / weighed
    # Each part's own variation, and that of its mean about the whole's.
    variation = sum(each["variation"] + count * (each["mean_actual"] - mean) ** 2
                    for each, count in known)
    return pooled | {"mean_actual": mean, "variation": variation}


def _pooled_measures(several: list[dict[str, dict[str, object]]], totals: dict[str, object],
                     class_name: str, recalls: list[float]) -> dict[str, dict[str, object]]:
    """The measures of `several` parts pooled: each share from its added counts, with the
    pooled `totals` and the classes' `recalls` for the two that need them."""
    pooled = {}
    for name in several[0]:
        given = [each[name] for each in several if each[name]["reason"] != _NO_ROWS]
        numerators = [each["numerator"] for each in given]
        if not given:
            pooled[name] = several[0][name]
        elif name == "balanced_accuracy":
            pooled[name] = _saved_measure_of(sum(recalls) / len(recalls), None, None,
                                             (math.nan, math.nan), "", _NEEDS_ROWS)
        elif None in numerators:
            has_no_bounds = any(each["reason"] == _NO_BOUNDS for each in given)
            pooled[name] = _without_value(_NO_BOUNDS if has_no_bounds else _NEEDS_ROWS)
        else:
            numerator = sum(numerators)
            denominator = sum(each["denominator"] for each in given)
            if name == "r_squared":
                denominator = totals["variation"]
            value = numerator / denominator if denominator > 0 else math.nan
            if name == "r_squared":
                value = 1 - value
            elif name == "root_mean_squared_error":
                value = math.sqrt(value)
            pooled[name] = _saved_measure_of(
                value, numerator, denominator, (math.nan, math.nan),
                _reason_of(name, class_name), _NEEDS_ROWS)
    return pooled


def partitioned_statistics_of(outcomes: Outcomes, predicted: np.ndarray, labels: np.ndarray, *,
                              policy: Policy = STANDARD, seed: int, level: float,
                              resamples: int | None = None) -> dict[object, dict[str, object]]:
    """`statistics_of` the rows of each of `labels`, by label, in the order they first appear.
    A row with no label is refused, so the parts hold each row once."""
    codes, names = pd.factorize(np.asarray(labels))
    if (codes < 0).any():
        refuse(f"A row is in no part of this partition: {number_text(int((codes < 0).sum()))} "
               "of them have no label. Give each row one, so that each counts once.")
    return {name: statistics_of(outcomes.at(codes == code), predicted[codes == code],
                                policy=policy, seed=seed, level=level, resamples=resamples)
            for code, name in enumerate(names.tolist())}


# --- Two models on the same rows --------------------------------------------------------------


def paired_statistics_of(outcomes: Outcomes, predicted: np.ndarray, reference: np.ndarray, *,
                         policy: Policy = STANDARD, seed: int, level: float,
                         resamples: int | None = None) -> dict[str, object]:
    """What the model that `predicted` did beside the `reference` model, on the rows both can be
    scored on, one `policy` deciding both models' classes. `rows` has "no_reference" as a third
    reason, and its `predicted` counts the rows both predict. `outcomes` counts each row scored
    once: right by both models, by one or by neither, or for a number whether the model missed
    by less, more or the same. `predictions` says what changed, whether or not the outcome is
    known. Each of the `gains` is above 0 where the model does better, and its interval is of
    the difference on each resample, which both models share."""
    known, reference_known = _is_known(predicted), _is_known(reference)
    has_outcome = ~np.isnan(outcomes.actual)
    both = known & reference_known
    is_scored = has_outcome & both
    rows = {"eligible": len(both), "scored": int(is_scored.sum()), "predicted": int(both.sum()),
            "excluded": {"no_target": int((~has_outcome).sum()),
                         "no_prediction": int((has_outcome & ~known).sum()),
                         "no_reference": int((has_outcome & known & ~reference_known).sum())}}
    scored = outcomes.at(is_scored)
    model, other = (_Scored(scored, values[is_scored], policy)
                    for values in (predicted, reference))
    masks = _paired_outcomes_of(model, other)
    weighted = None
    if outcomes.weights is not None:
        weighted = {name: json_number_of(scored.weights[mask].sum())
                    for name, mask in masks.items()}
    return {"rows": rows, "units": model.unit_count, "policy": policy.saved(outcomes),
            "outcomes": {name: int(mask.sum()) for name, mask in masks.items()},
            "weighted_outcomes": weighted,
            "predictions": _changes_of(outcomes.at(both), predicted[both], reference[both],
                                       policy),
            "gains": _gains_of(model, other, seed=seed, level=level, resamples=resamples)}


def _paired_outcomes_of(model: _Scored, other: _Scored) -> dict[str, np.ndarray]:
    """Which rows had each outcome of the two models, each row one."""
    if model.outcomes.is_number:
        size, was = np.abs(model.error), np.abs(other.error)
        return {"better": size < was, "worse": size > was, "same": size == was}
    right, was_right = model.decided == model.codes, other.decided == other.codes
    return {"both_right": right & was_right, "corrected": right & ~was_right,
            "introduced": ~right & was_right, "both_wrong": ~right & ~was_right}


def _changes_of(outcomes: Outcomes, predicted: np.ndarray, reference: np.ndarray,
                policy: Policy) -> dict[str, int | None]:
    """How many of the rows both models predict have another prediction, and another class."""
    differs = predicted != reference
    if differs.ndim > 1:
        differs = differs.any(axis=1)
    changed_class = None
    if not outcomes.is_number:
        # No outcome is read here, so an unknown one counts as the first class.
        known = replace(outcomes, actual=np.zeros(len(predicted)))
        model, other = (_Scored(known, values, policy) for values in (predicted, reference))
        changed_class = int((model.decided != other.decided).sum())
    return {"compared": len(differs), "changed": int(differs.sum()),
            "changed_class": changed_class}


def _gains_of(model: _Scored, other: _Scored, *, seed: int, level: float,
              resamples: int | None) -> dict[str, dict[str, object]]:
    """How much better `model` does than `other`, scored on the same rows, by each measure."""
    place = None
    if model.outcomes.is_yes_no:
        place = list(model.outcomes.classes).index(model.outcomes.positive_class)
    named = {}
    for name in model.names():
        own, _, of_class = name.partition(" ")
        if own in _IS_LARGER_BETTER and (not of_class or int(of_class) == place):
            named[own] = name
    if model.count == 0:
        return {own: _saved_gain_of(_without_value(_NO_ROWS)) for own in named}
    units = np.zeros(model.count, dtype=np.int64) if resamples == 0 else model.units
    codes = unit_codes_of(units)
    measured, was_measured = model.measured_on(codes), other.measured_on(codes)

    def gains(counts: np.ndarray) -> dict[str, np.ndarray]:
        now, was = measured(counts), was_measured(counts)
        return {own: _gain_between(now[name].value, was[name].value, _IS_LARGER_BETTER[own])
                for own, name in named.items()}

    once = gains(np.ones((1, int(codes.max()) + 1), dtype=np.int32))
    ends = _intervals_of(gains, units, seed, level, resamples)
    reasons = {own: model.reason_of(name) for own, name in named.items()}
    # Each model decides its own classes, so precision can be missing from the other alone.
    interval_reason = model.interval_reason_of(resamples)
    return {own: _saved_gain_of(_saved_measure_of(value[0], None, None, ends[own],
                                                  reasons[own], interval_reason))
            for own, value in once.items()}


def _gain_between(now: np.ndarray, was: np.ndarray, larger_is_better: bool | None
                  ) -> np.ndarray:
    """How much better `now` is than `was`: nearer to 0 where neither way is better."""
    if larger_is_better is None:
        return np.abs(was) - np.abs(now)
    return now - was if larger_is_better else was - now


def _saved_gain_of(measure: dict[str, object]) -> dict[str, object]:
    """A gain as it is saved: a measure that is no share of anything."""
    return {name: value for name, value in measure.items()
            if name not in ("numerator", "denominator")}


# --- A set of models, as it served ------------------------------------------------------------


def served_statistics_of(outcomes: Outcomes, predictions: Mapping[int, np.ndarray],
                         served: Served, *, policy: Policy = STANDARD, seed: int, level: float,
                         resamples: int | None = None) -> dict[str, object]:
    """The statistics of a set of models, each row read by the fit that `served` it, from each
    fit's `predictions` by number: of the `whole` set, and of each route, fit and decision
    (`by_route`, `by_fit`, `by_decision`), each view holding every row once. `comparisons`
    pairs what served a route with the fit of each branch above it on that route's own rows,
    and the whole set (`route` "") with the first branch's fit on every row. A route whose own
    fit is that branch's has nothing to compare."""
    named = pd.unique(served.routes)
    unknown = [route for route in named if route and route not in served.fits]
    if unknown:
        refuse(f'No fit is given for the branch "{unknown[0]}", which served some rows. Give '
               "the number of its fit in `fits`, by the branch's id.")
    fit_of = {route: served.fits.get(route, served.fallback) for route in named}
    fits = np.zeros(len(served.routes), dtype=np.int64)
    used = np.empty_like(np.asarray(predictions[served.fallback], dtype=float))
    for route, fit in fit_of.items():
        here = served.routes == route
        fits[here], used[here] = fit, predictions[fit][here]
    options = {"policy": policy, "seed": seed, "level": level, "resamples": resamples}
    found = {"whole": statistics_of(outcomes, used, **options)}
    for view, labels in (("by_route", served.routes), ("by_fit", fits),
                         ("by_decision", served.decisions)):
        found[view] = partitioned_statistics_of(outcomes, used, labels, **options)

    def compared(route: str, fit: int | None, branch: str) -> dict[str, object]:
        here = np.ones(len(used), dtype=bool) if fit is None else served.routes == route
        reference = served.fits[branch]
        return {"route": route, "fit": fit, "reference_branch": branch,
                "reference_fit": reference,
                "paired": paired_statistics_of(outcomes.at(here), used[here],
                                               predictions[reference][here], **options)}

    first = next(iter(served.paths.values()))[0]
    comparisons = []
    if set(fit_of.values()) != {served.fits[first]}:
        comparisons.append(compared("", None, first))
    for route, path in served.paths.items():
        if route in fit_of:
            comparisons += [compared(route, fit_of[route], branch) for branch in path[:-1]
                            if served.fits[branch] != fit_of[route]]
    return found | {"comparisons": comparisons}
