"""Choose and assess decisions using the costs of each outcome."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace

import numpy as np
from pandas import Index

from .augmentation import ValidationCalibration
from .intervals import estimates_with_unit_intervals_of, unit_codes_of
from .records import CostCurve
from .refusals import refuse
from .suite_models import YES_AT, predicted_classes_of
from .text import number_text

# The first and last percentile bound the search. The curve also marks two thresholds.
CURVE_PERCENTILES = np.arange(1, 100) / 100


@dataclass(frozen=True, kw_only=True)
class DecisionRows:
    """Actual class names and calibrated chances for one part of the Split.

    Give chances as one column per class, in the order supplied to
    `decisions_from_costs`. Use Validation to choose the rule and separate Confirmation
    rows to assess it. Give Unit keys and any named cost columns in the same row order.
    With no Unit keys, each row is its own Unit.
    """

    actual: np.ndarray
    chances: np.ndarray
    units: np.ndarray | None = None
    columns: Mapping[str, np.ndarray] | None = None


@dataclass(frozen=True, kw_only=True)
class CostAssessment:
    """Each row's decision, and the two rules' average observed costs and intervals."""

    decisions: np.ndarray
    cost: float
    cost_interval: tuple[float, float]
    most_likely_cost: float
    most_likely_interval: tuple[float, float]


@dataclass(frozen=True, kw_only=True)
class CostDecision:
    """The Validation decision and its optional check on Confirmation.

    A warning on the calibration check leaves the threshold unavailable for display.
    The other warnings identify missing cost cells which were treated as zero.
    """

    validation: CostAssessment | None = None
    confirmation: CostAssessment | None = None
    threshold: float | None = None
    threshold_interval: tuple[float, float] | None = None
    curve: CostCurve | None = None
    warning: str = ""
    warnings: tuple[str, ...] = ()
    sentence: str = ""
    _rule: _DecisionRule | None = field(default=None, repr=False, compare=False)


@dataclass(frozen=True, kw_only=True)
class _Costs:
    fixed: np.ndarray
    named: dict[tuple[int, int], str]
    warnings: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class _DecisionRule:
    costs: _Costs
    classes: Index
    units: str
    seed: int
    level: float


@dataclass(frozen=True, kw_only=True)
class _Part:
    actual: np.ndarray
    chances: np.ndarray
    units: np.ndarray
    columns: dict[str, np.ndarray]


def decisions_from_costs(
    validation: DecisionRows, matrix: Mapping[str, Mapping[str, float | str]], *,
    classes: Sequence[str], units: str = "", yes_no: bool = False,
    calibration: ValidationCalibration | None = None, confirmation: DecisionRows | None = None,
    level: float = 0.95, seed: int = 0,
) -> CostDecision:
    """Choose on Validation, then apply the same decision rule on Confirmation if supplied.

    Pass one Target's matrix from `objective.costs`, with actual classes as rows and
    decision classes as columns. For yes/no, give the yes class second and pass the
    result of the Validation calibration check as `calibration`. For a class or ordered
    Target, give calibrated chances. Ties favor the lowest threshold or first listed class.
    """
    class_index = Index(tuple(classes))
    if len(class_index) < 2 or not class_index.is_unique or (yes_no and len(class_index) != 2):
        refuse("Give distinct class names, with exactly two for a yes/no decision.")
    costs = _costs_of(class_index, matrix)
    if yes_no and (calibration is None or not calibration.passed):
        warning = ("The threshold is unavailable because the Validation calibration "
                   "check did not pass.")
        if calibration is not None and calibration.warning:
            warning = f"{warning} {calibration.warning}"
        return CostDecision(warning=warning, warnings=costs.warnings)
    rule = _DecisionRule(costs=costs, classes=class_index, units=units, seed=seed, level=level)
    part = _part_of(validation, rule)
    threshold = interval = curve = None
    if yes_no:
        if Index(part.units).nunique(dropna=False) < 2:
            warning = ("The threshold needs at least two Validation Units "
                       "to estimate an interval.")
            return CostDecision(warning=warning, warnings=costs.warnings)
        curve, interval = _threshold_curve_of(part, costs, units, seed, level)
        threshold = curve.chosen_threshold
        assessed = _assessment_from_curve(part, class_index, curve)
    else:
        assessed = _assessment_of(part, rule, threshold)
    decision = CostDecision(
        validation=assessed, threshold=threshold, threshold_interval=interval,
        curve=curve, warnings=costs.warnings,
        sentence=_decision_sentence(threshold, assessed, None, units), _rule=rule,
    )
    if confirmation is not None:
        return decision_with_confirmation(decision, confirmation)
    return decision


def decision_with_confirmation(
    decision: CostDecision, confirmation: DecisionRows,
) -> CostDecision:
    """Apply the saved Validation rule to separate Confirmation rows."""
    rule = decision._rule
    if decision.validation is None or rule is None:
        return decision
    part = _part_of(confirmation, rule)
    checked = _assessment_of(part, rule, decision.threshold)
    sentence = _decision_sentence(decision.threshold, decision.validation, checked, rule.units)
    return replace(decision, confirmation=checked, sentence=sentence)


def _check_cost_classes(classes: Index, matrix: Mapping[str, Mapping[str, float | str]],
                        ) -> None:
    if not isinstance(matrix, Mapping):
        refuse("Give decision costs by actual class and then decided class.")
    for actual, row in matrix.items():
        if actual not in classes:
            refuse(f"The cost matrix gives an unknown actual class {actual!r}.")
        if not isinstance(row, Mapping):
            refuse(f"Give the costs for actual class {actual!r} by decided class.")
        for decided in row:
            if decided not in classes:
                refuse(f"The cost matrix gives an unknown decided class {decided!r}.")


def _costs_of(classes: Index, matrix: Mapping[str, Mapping[str, float | str]]) -> _Costs:
    _check_cost_classes(classes, matrix)
    fixed = np.zeros((len(classes), len(classes)))
    named = {}
    warnings = []
    for actual_code, actual in enumerate(classes):
        row = matrix.get(actual, {})
        for decided_code, decided in enumerate(classes):
            if decided not in row:
                warnings.append(f"No cost was given for actual {actual!r}, "
                                f"decided {decided!r}. The cost is set to zero.")
            value = row.get(decided, 0)
            if isinstance(value, str) and value.strip():
                named[actual_code, decided_code] = value
            elif type(value) in (int, float) and np.isfinite(value):
                fixed[actual_code, decided_code] = value
            else:
                refuse(f"Give a number or cost column for actual {actual!r}, "
                       f"decided {decided!r}.")
    return _Costs(fixed=fixed, named=named, warnings=tuple(warnings))


def _part_of(rows: DecisionRows, rule: _DecisionRule) -> _Part:
    actual = np.asarray(rows.actual)
    chances = np.asarray(rows.chances, dtype=float)
    if actual.ndim != 1 or not actual.size or chances.shape != (len(actual), len(rule.classes)):
        refuse("Give one actual class and a chance for every class on each row.")
    codes = rule.classes.get_indexer(actual)
    if (codes < 0).any():
        refuse("Every actual class must appear in the supplied class names.")
    if not np.isfinite(chances).all() or not np.all((chances >= 0) & (chances <= 1)):
        refuse("Give class chances between zero and one on every row.")
    if not np.allclose(chances.sum(axis=1), 1):
        refuse("The class chances on each row must add up to one.")
    units = np.arange(len(actual)) if rows.units is None else np.asarray(rows.units)
    if units.shape != actual.shape:
        refuse("Give one Unit key for each row.")
    columns = {}
    provided = {} if rows.columns is None else rows.columns
    for name in dict.fromkeys(rule.costs.named.values()):
        if name not in provided:
            refuse(f"Supply the named cost column {name!r}.")
        try:
            values = np.asarray(provided[name], dtype=float)
        except (TypeError, ValueError):
            refuse(f"The cost column {name!r} must give a number on each row.")
        if values.shape != actual.shape or not np.isfinite(values).all():
            refuse(f"The cost column {name!r} must give a finite number on each row.")
        columns[name] = values
    return _Part(actual=codes, chances=chances, units=units, columns=columns)


def _observed_costs_of(part: _Part, costs: _Costs, decisions: int | np.ndarray) -> np.ndarray:
    observed = costs.fixed[part.actual, decisions]
    for (actual, decided), column in costs.named.items():
        rows = (part.actual == actual) & (decisions == decided)
        observed[rows] = part.columns[column][rows]
    return observed


def _cost_weighted_classes_of(part: _Part, costs: _Costs) -> np.ndarray:
    cheapest = np.full(len(part.actual), np.inf)
    decisions = np.zeros(len(part.actual), dtype=int)
    for decided in range(len(costs.fixed)):
        expected = np.einsum("ij,j->i", part.chances, costs.fixed[:, decided])
        for (actual, cell_decided), column in costs.named.items():
            if cell_decided == decided:
                expected += part.chances[:, actual] * part.columns[column]
        lower = expected < cheapest
        cheapest[lower] = expected[lower]
        decisions[lower] = decided
    return decisions


def _assessment_from_curve(part: _Part, classes: Index, curve: CostCurve) -> CostAssessment:
    chosen = curve.thresholds.index(curve.chosen_threshold)
    baseline = curve.thresholds.index(YES_AT)
    decisions = (part.chances[:, 1] >= curve.chosen_threshold).astype(int)
    return CostAssessment(decisions=classes.to_numpy()[decisions],
                          cost=curve.expected_costs[chosen],
                          cost_interval=curve.intervals[chosen],
                          most_likely_cost=curve.expected_costs[baseline],
                          most_likely_interval=curve.intervals[baseline])


def _assessment_of(part: _Part, rule: _DecisionRule, threshold: float | None) -> CostAssessment:
    costs = rule.costs
    if threshold is None:
        most_likely = predicted_classes_of(part.chances, "class")
        decisions = _cost_weighted_classes_of(part, costs)
    else:
        positive = part.chances[:, 1]
        most_likely = predicted_classes_of(positive, "boolean")
        decisions = (positive >= threshold).astype(int)
    codes = unit_codes_of(part.units)
    sizes = np.bincount(codes)
    chosen_costs = np.bincount(codes, weights=_observed_costs_of(part, costs, decisions))
    most_likely_costs = np.bincount(codes, weights=_observed_costs_of(part, costs, most_likely))

    def statistics(counts: np.ndarray) -> dict[str, np.ndarray]:
        sizes_drawn = counts @ sizes
        return {"cost": (counts @ chosen_costs) / sizes_drawn,
                "most_likely": (counts @ most_likely_costs) / sizes_drawn}

    measured = estimates_with_unit_intervals_of(statistics, part.units, rule.seed, rule.level)
    cost, low, high = measured["cost"]
    baseline, baseline_low, baseline_high = measured["most_likely"]
    return CostAssessment(decisions=rule.classes.to_numpy()[decisions], cost=cost,
                          cost_interval=(low, high), most_likely_cost=baseline,
                          most_likely_interval=(baseline_low, baseline_high))


def _threshold_curve_of(part: _Part, costs: _Costs, units: str, seed: int,
                        level: float) -> tuple[CostCurve, tuple[float, float]]:
    positive = part.chances[:, 1]
    order = np.argsort(positive, kind="stable")
    chances = positive[order]
    yes_costs = _observed_costs_of(part, costs, 1)
    change = (_observed_costs_of(part, costs, 0) - yes_costs)[order]
    codes = unit_codes_of(part.units)
    sorted_codes = codes[order]
    sizes = np.bincount(codes).astype(float)
    yes_totals = np.bincount(codes, weights=yes_costs)

    percentiles = np.quantile(chances, CURVE_PERCENTILES)
    low, high = percentiles[0], percentiles[-1]
    endpoints = np.unique([low, high])
    new_chance = np.r_[True, chances[1:] != chances[:-1]]
    interior = np.flatnonzero(new_chance & (chances > low) & (chances < high))
    endpoint_starts = np.searchsorted(chances, endpoints)
    candidates = np.r_[endpoints[:1], chances[interior], endpoints[1:]]
    starts = np.r_[endpoint_starts[:1], interior, endpoint_starts[1:]]
    # A row moves from yes to no when the threshold rises past its chance.
    chosen = float(candidates[np.cumsum(np.r_[0.0, change])[starts].argmin()])
    display = np.unique(np.r_[percentiles, chosen, YES_AT])
    display_starts = np.searchsorted(chances, display)
    names = [str(index) for index in range(len(display))]

    def statistics(counts: np.ndarray) -> dict[str, np.ndarray]:
        prefix = np.zeros((len(counts), len(chances) + 1))
        np.multiply(counts[:, sorted_codes], change, out=prefix[:, 1:])
        np.cumsum(prefix, axis=1, out=prefix)
        # A threshold's total is the resampled all-yes cost plus its change below the cutoff.
        sampled = prefix[:, display_starts]
        sampled += (counts @ yes_totals)[:, None]
        sampled /= (counts @ sizes)[:, None]
        measured = {name: sampled[:, index] for index, name in enumerate(names)}
        measured["threshold"] = candidates[prefix[:, starts].argmin(axis=1)]
        return measured

    measured = estimates_with_unit_intervals_of(statistics, part.units, seed, level)
    _, range_low, range_high = measured["threshold"]
    estimates = [measured[name][0] for name in names]
    intervals = [measured[name][1:] for name in names]
    curve = CostCurve(thresholds=display.tolist(), expected_costs=estimates,
                      intervals=intervals, chosen_threshold=chosen, units=units)
    return curve, (range_low, range_high)


def _cost_text(cost: float, units: str) -> str:
    if units in ("$", "€", "£", "¥"):
        if cost < 0:
            return f"−{units}{number_text(-cost)}"
        return f"{units}{number_text(cost)}"
    if units:
        return f"{number_text(cost)} {units}"
    return number_text(cost)


def _assessment_text(cost: float, interval: tuple[float, float], units: str) -> str:
    text = _cost_text(cost, units)
    low, high = interval
    if np.isfinite([low, high]).all():
        text += f" ({number_text(low)} to {number_text(high)})"
    return text


def _decision_sentence(threshold: float | None, validation: CostAssessment,
                       confirmation: CostAssessment | None, units: str) -> str:
    cost = _assessment_text(validation.cost, validation.cost_interval, units)
    baseline = _assessment_text(validation.most_likely_cost, validation.most_likely_interval,
                                units)
    if threshold is None:
        start = ("On Validation, the cost-weighted rule gives an expected cost "
                 f"of {cost} per row")
    else:
        start = (f"At a threshold of {number_text(threshold)}, chosen on Validation from your "
                 f"costs, the expected cost is {cost} per row")
    sentence = f"{start}, against {baseline} when deciding by the most likely class."
    if confirmation is not None:
        checked = _assessment_text(confirmation.cost, confirmation.cost_interval, units)
        compared = _assessment_text(confirmation.most_likely_cost,
                                    confirmation.most_likely_interval, units)
        sentence += (f" Checked on Confirmation, the expected cost is {checked} per row, "
                     f"against {compared} when deciding by the most likely class.")
    return sentence
