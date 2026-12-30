"""Compare model settings on successively larger Training samples."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator, Mapping
from dataclasses import asdict, dataclass, replace
from functools import partial
from heapq import nsmallest
from math import ceil, exp, isfinite, log, nextafter
from numbers import Integral, Real
from warnings import warn

import numpy as np

from .cache import nested_sample_positions
from .costs import StatedCost
from .fit_numbers import fits_asked_for
from .intervals import unit_codes_of
from .records import SearchCandidate
from .run_file import SETTINGS, ModelSetting
from .suite_models import (
    KERNEL_SVM, ScoreRefusal, SkippedFitWarning, kernel_column_cap, model_row, scoring_note,
)
from .text import number_text

# The Training row limits for the successive halving rungs.
RUNG_TRAINING_ROWS = (25_000, 75_000, 200_000)
# The seed of the search's draw of settings, which the Search plan repeats to count them, and
# of the rows its rounds offer.
HALVING_SEED = 41
# The share of candidates kept for the next rung.
RUNG_ADVANCE_SHARE = 1 / 3
# The most memory a drawn fit may be stated to need, in bytes: 1 GiB, half of the 2 GB a whole
# run may reach.
FIT_MEMORY_LIMIT = 2**30
# The most Validation rows scored at a rung before the final full-part score.
RUNG_VALIDATION_ROWS = 50_000


@dataclass(frozen=True, kw_only=True)
class HalvingCandidate:
    """One model, with its frozen choices from earlier stages and settings to fit."""

    model: str
    family: str
    stage_choices: dict[str, str]
    settings: dict[str, int | float | str]


def candidates_of(
    models: Mapping[str, str], stage_choices: Mapping[str, dict[str, str]], *,
    fit_cost: Callable[[str, dict[str, int | float | str]], float],
    allowance: float, seed: int = 0,
    setting_ranges: Mapping[str, Mapping[str, tuple[float, float]]] | None = None,
    fit_memory: Callable[[str, dict[str, int | float | str]], float] | None = None,
    memory_limited: set[str] | None = None,
) -> list[HalvingCandidate]:
    """Plan the first rung for unpinned `models`, by name and family.

    Reserve one default per model, then draw distinct affordable settings in model order,
    one model per turn. `fit_cost` gives the first rung's positive stated operation count.
    It must be nondecreasing in each setting, as the Model library's stated costs are.
    `setting_ranges` gives a setting the limits this draw keeps within: limits set from
    the data, or narrower ones than the vetted range. A numeric default moves within them.
    `fit_memory` gives the bytes one fit on every Training row it may read is estimated to need,
    nondecreasing in each setting. No fit is planned above FIT_MEMORY_LIMIT, the default
    included, and a model whose smallest fit is above it is left out. `memory_limited`, where
    given, collects each model whose settings the limit held back or left out.
    """
    if setting_ranges is None:
        setting_ranges = {}
    candidates, plans, narrowed = _defaults_and_draws(models, stage_choices, setting_ranges,
                                                      fit_memory, memory_limited)
    remaining = _balance_of(allowance)
    reserved = 0
    for plan in plans:
        candidate = plan.default
        operations = _operation_charge(fit_cost(candidate.model, candidate.settings.copy()))
        if operations is None:
            warn(f"The default for {candidate.model} has no valid stated operation cost. "
                 "The plan keeps the default fits.", stacklevel=2)
            return candidates
        remaining = max(0, remaining - operations)
        if candidate.model in narrowed:
            reserved += operations
    rng = np.random.default_rng(seed)
    while plans and remaining > 0:
        affordable = []
        for plan in plans:
            result = plan.next_fit(rng, fit_cost, remaining)
            if result is None:
                continue
            settings, operations = result
            candidates.append(replace(plan.default, settings=settings))
            remaining = max(0, remaining - operations)
            if plan.default.model in narrowed:
                reserved += operations
            affordable.append(plan)
        plans = affordable
    if narrowed:
        return _narrowed_candidates(candidates, narrowed, fit_cost, reserved + remaining, seed)
    return candidates


def search_candidates_of(
    models: list[str], stage_choices: Mapping[str, dict[str, str]], *,
    stated_cost: Callable[[str, dict[str, int | float | str], int], StatedCost],
    bought: float, first_rows: int, kernel_rows: int, kernel_first_rows: int | None,
    memory_limited: set[str] | None = None,
) -> list[HalvingCandidate]:
    """The candidates one Target's search tries for `models`, which the Search plan counts too
    (`candidates_of`): as many as `bought` pays for (`search.candidates_bought`), counted in
    fits of each model at its defaults, so a setting that costs more buys fewer.

    `stated_cost` gives one fit's stated cost on a number of Training rows. The first round
    offers `first_rows`. The kernel SVM's settings stay within the memory limit at
    `kernel_rows`, the most rows it is offered, and, for a Target of classes, within the
    columns `kernel_first_rows` allow, the rows its first round offers (None for a number
    Target). `memory_limited` is `candidates_of`'s.
    """
    ranges = {}
    defaults = {}
    if KERNEL_SVM in models and kernel_first_rows is not None:
        columns, rows = (SETTINGS[KERNEL_SVM][name] for name in ("components", "rows"))
        cap = kernel_column_cap(kernel_first_rows)
        if cap < columns.high:
            # The cap binds only below 6,000 Training rows. Even the smallest rows setting
            # reads them all, so only the columns are drawn.
            ranges[KERNEL_SVM] = {"components": (columns.low, cap),
                                  "rows": (rows.default, rows.default)}
            # A mixed search reserves the other models' turns at the original prices.
            if len(models) == 1:
                first_rows = kernel_first_rows
                defaults[KERNEL_SVM] = {"components": min(columns.default, cap)}
    default_costs = {model: stated_cost(model, defaults.get(model, {}), first_rows).operations
                     for model in models}

    def default_fits(model: str, settings: dict[str, int | float | str]) -> float:
        return stated_cost(model, settings, first_rows).operations / default_costs[model]

    def kernel_memory(model: str, settings: dict[str, int | float | str]) -> float:
        # Only the kernel SVM's draw is limited.
        if model != KERNEL_SVM:
            return 0
        return stated_cost(model, settings, kernel_rows).memory_bytes
    return candidates_of({model: model_row(model).family for model in models}, stage_choices,
                         fit_cost=default_fits, allowance=bought, seed=HALVING_SEED,
                         setting_ranges=ranges,
                         fit_memory=kernel_memory if KERNEL_SVM in models else None,
                         memory_limited=memory_limited)


def _defaults_and_draws(
    models: Mapping[str, str], stage_choices: Mapping[str, dict[str, str]],
    setting_ranges: Mapping[str, Mapping[str, tuple[float, float]]],
    fit_memory: Callable[[str, dict[str, int | float | str]], float] | None,
    memory_limited: set[str] | None,
) -> tuple[list[HalvingCandidate], list[_SettingsDraw], dict[str, _SettingsDraw]]:
    """Each model's default, the draws that take turns, and the narrowed draws, by model, that
    fill the turns reserved for them. A model over the memory limit has none of these. Adds
    each model the limit held back to `memory_limited`, where given."""
    plans = []
    candidates = []
    narrowed = {}
    for model, family in models.items():
        choices = stage_choices.get(model, {})
        plan = _SettingsDraw(model, family, choices, setting_ranges.get(model, {}),
                             fit_memory)
        if memory_limited is not None and plan.fit_memory is not None:
            memory_limited.add(model)
        if plan.over_memory:
            continue
        candidates.append(plan.default)
        if len(models) > 1 and plan.narrowed:
            # Reserve the same turns and random draws for every other model. Only
            # the narrowed settings will be fitted in this model's turns.
            narrowed[model] = plan
            plan = _SettingsDraw(model, family, choices, {}, None)
        plans.append(plan)
    return candidates, plans, narrowed


def _narrowed_candidates(
    candidates: list[HalvingCandidate], narrowed: dict[str, _SettingsDraw],
    fit_cost: Callable[[str, dict[str, int | float | str]], float], allowance: float,
    seed: int,
) -> list[HalvingCandidate]:
    """Fill the turns reserved for the `narrowed` models, by name, with draws from their own
    ranges, up to the allowance the other models left."""
    rng = np.random.default_rng([seed, 1])
    remaining = allowance
    for model, plan in narrowed.items():
        charge = _operation_charge(fit_cost(model, plan.default.settings.copy()))
        remaining = 0 if charge is None else max(0, remaining - charge)
    planned = []
    finished = set()
    for candidate in candidates:
        plan = narrowed.get(candidate.model)
        if plan is None or candidate is plan.default:
            planned.append(candidate)
            continue
        if remaining == 0 or candidate.model in finished:
            continue
        draw = plan.next_fit(rng, fit_cost, remaining)
        if draw is None:
            finished.add(candidate.model)
            continue
        settings, operations = draw
        planned.append(replace(plan.default, settings=settings))
        remaining -= operations
    return planned


def _operation_charge(value: object) -> int | float | None:
    """A nonnegative finite operation count, or None."""
    if isinstance(value, bool) or not isinstance(value, Real) or value < 0:
        return None
    if isinstance(value, Integral):
        return int(value)
    if isfinite(value):
        return float(value)
    return None


def _balance_of(allowance: float) -> int | float:
    balance = _operation_charge(allowance)
    if balance is None:
        warn("Successive halving has no valid operation allowance. Fits continue with zero "
             "operations left in the allowance.", stacklevel=3)
        return 0
    return balance


def _draw_settings(model: str, setting_ranges: Mapping[str, tuple[float, float]]
                   ) -> dict[str, ModelSetting]:
    """The settings for this draw, each within the range given for it, its numeric default
    too, including those with only one possible value."""
    settings = SETTINGS.get(model, {}).copy()
    for name, (low, high) in setting_ranges.items():
        default = settings[name].default
        if isinstance(default, Real):
            default = min(max(default, low), high)
        settings[name] = replace(settings[name], default=default, low=low, high=high)
    return settings


def _narrows(setting: ModelSetting, low: float, high: float) -> bool:
    """Whether `low` to `high` shrinks the setting's vetted range, if it has one."""
    return setting.range_from_data is None and (low > setting.low or high < setting.high)


class _SettingsDraw:
    """Draw legal settings for one model and remember the configurations already admitted.
    `narrowed` is whether a supplied range or the memory limit leaves fewer settings to draw
    than the vetted ranges. `fit_memory` is None where every setting is within the limit."""

    def __init__(self, model: str, family: str, choices: dict[str, str],
                 setting_ranges: Mapping[str, tuple[float, float]],
                 fit_memory: Callable[[str, dict[str, int | float | str]], float] | None
                 ) -> None:
        settings = _draw_settings(model, setting_ranges)
        self.narrowed = any(_narrows(SETTINGS[model][name], *limits)
                            for name, limits in setting_ranges.items())
        defaults = {name: setting.default for name, setting in settings.items()}
        self.ranges = {}
        for name, setting in settings.items():
            bounds = (setting.low, setting.high)
            if None not in bounds and all(map(isfinite, bounds)) and setting.low < setting.high:
                self.ranges[name] = setting
        self.fit_memory = None
        self.over_memory = False
        if fit_memory is not None:
            highest = {name: setting.high for name, setting in self.ranges.items()}
            if fit_memory(model, defaults | highest) > FIT_MEMORY_LIMIT:
                self.narrowed = True
                self.fit_memory = partial(fit_memory, model)
                defaults = self._within_memory(defaults)
                self.over_memory = self.fit_memory(defaults) > FIT_MEMORY_LIMIT
        self.default = HalvingCandidate(model=model, family=family,
                                        stage_choices=choices.copy(), settings=defaults)
        self.seen = {tuple(defaults[name] for name in self.ranges)}
        self.settings = tuple(self.ranges.values())
        self.lowest = tuple(setting.low for setting in self.settings)

    def _within_memory(self, defaults: dict[str, int | float | str]
                       ) -> dict[str, int | float | str]:
        """The defaults, each number lowered in turn only as far as the memory limit needs."""
        lowered = defaults.copy()
        for name, setting in self.ranges.items():
            if not isinstance(lowered[name], Real):
                continue

            def fits(value: int | float, name: str = name) -> bool:
                return self.fit_memory(lowered | {name: value}) <= FIT_MEMORY_LIMIT

            lowered[name] = _affordable_high(replace(setting, high=lowered[name]), fits)
        return lowered

    def next_fit(
        self, rng: np.random.Generator,
        fit_cost: Callable[[str, dict[str, int | float | str]], float], remaining: float,
    ) -> tuple[dict[str, int | float | str], float] | None:
        if not self.ranges or not self._fits(self.lowest, fit_cost, remaining):
            return None
        point = self._draw((), rng, fit_cost, remaining)
        if point is None:
            return None
        operations = self._cost_at(point, fit_cost)
        if operations is None:
            return None
        self.seen.add(point)
        return self._settings_at(point), operations

    def _settings_at(self, point: tuple[int | float, ...]) -> dict[str, int | float | str]:
        return {**self.default.settings, **dict(zip(self.ranges, point, strict=True))}

    def _cost_at(self, point: tuple[int | float, ...],
                 fit_cost: Callable[[str, dict[str, int | float | str]], float]
                 ) -> int | float | None:
        return _operation_charge(fit_cost(self.default.model, self._settings_at(point)))

    def _fits(
        self, point: tuple[int | float, ...],
        fit_cost: Callable[[str, dict[str, int | float | str]], float], remaining: float,
    ) -> bool:
        operations = self._cost_at(point, fit_cost)
        if operations is None or not 0 < operations <= remaining:
            return False
        return (self.fit_memory is None
                or self.fit_memory(self._settings_at(point)) <= FIT_MEMORY_LIMIT)

    def _draw(
        self, prefix: tuple[int | float, ...], rng: np.random.Generator,
        fit_cost: Callable[[str, dict[str, int | float | str]], float], remaining: float,
    ) -> tuple[int | float, ...] | None:
        """Draw from affordable ranges, dropping prefixes only after their settings run out."""
        index = len(prefix)
        if index == len(self.settings):
            return None if prefix in self.seen else prefix
        setting = self.settings[index]
        tail = self.lowest[index + 1:]

        def fits(value: int | float) -> bool:
            return self._fits((*prefix, value, *tail), fit_cost, remaining)

        open_ranges = [(setting.low, _affordable_high(setting, fits))]
        while open_ranges:
            chosen = _range_position(open_ranges, setting, rng)
            low, high = open_ranges.pop(chosen)
            value = _draw_setting(setting, low, high, rng)
            point = self._draw((*prefix, value), rng, fit_cost, remaining)
            if point is not None:
                return point
            open_ranges.extend(_ranges_beside(setting, low, value, high))
        return None


def _affordable_high(setting: ModelSetting, fits: Callable[[int | float], bool]) -> int | float:
    """Find the largest affordable value, or the lower bound where none is."""
    low, high = setting.low, setting.high
    if fits(high):
        return high
    while True:
        if setting.takes_whole_number:
            mid = (low + high) // 2
        else:
            mid = low / 2 + high / 2
        if not low < mid < high:
            return low
        if fits(mid):
            low = mid
        else:
            high = mid


def _ranges_beside(setting: ModelSetting, low: int | float, removed: int | float,
                   high: int | float) -> list[tuple[int | float, int | float]]:
    """Exclude one exhausted value and keep the representable ranges on either side."""
    if setting.takes_whole_number:
        below, above = removed - 1, removed + 1
    else:
        below, above = nextafter(removed, -float("inf")), nextafter(removed, float("inf"))
    ranges = []
    if low <= below:
        ranges.append((low, below))
    if above <= high:
        ranges.append((above, high))
    return ranges


def _log_scale(setting: ModelSetting) -> bool:
    return 0 < setting.low and setting.high >= 10 * setting.low


def _range_position(ranges: list[tuple[int | float, int | float]], setting: ModelSetting,
                    rng: np.random.Generator) -> int:
    if len(ranges) == 1:
        return 0
    widths = np.array([_range_width(setting, low, high) for low, high in ranges])
    total = widths.sum()
    if total == 0:
        return int(rng.integers(len(ranges)))
    return int(rng.choice(len(ranges), p=widths / total))


def _range_width(setting: ModelSetting, low: int | float, high: int | float) -> float:
    if setting.takes_whole_number:
        if not _log_scale(setting):
            return high - low + 1
        low, high = _whole_log_edges(setting, low, high)
    if _log_scale(setting):
        return log(high) - log(low)
    return high - low


def _whole_log_edges(setting: ModelSetting, low: int, high: int) -> tuple[float, float]:
    return max(setting.low, low - 0.5), min(setting.high, high + 0.5)


def _draw_setting(setting: ModelSetting, low: int | float, high: int | float,
                  rng: np.random.Generator) -> int | float:
    if low == high:
        return low
    if _log_scale(setting):
        if setting.takes_whole_number:
            lower, upper = _whole_log_edges(setting, low, high)
            return min(high, max(low, round(exp(rng.uniform(log(lower), log(upper))))))
        return min(high, max(low, exp(rng.uniform(log(low), log(high)))))
    if setting.takes_whole_number:
        return int(rng.integers(low, high, endpoint=True))
    return float(rng.uniform(low, high))


@dataclass(frozen=True, kw_only=True)
class _RungFits:
    training: np.ndarray
    validation: np.ndarray
    score: Callable[[str, dict[str, str], dict[str, int | float | str], np.ndarray, np.ndarray],
                    tuple[float, tuple[float, float]] | ScoreRefusal | None]
    cost: Callable[[str, dict[str, int | float | str], int, int], float]

    def operations_of(self, candidate: HalvingCandidate) -> int | float | None:
        return _operation_charge(self.cost(candidate.model, candidate.settings.copy(),
                                           len(self.training), len(self.validation)))

    def score_of(self, candidate: HalvingCandidate
                 ) -> tuple[float, tuple[float, float]] | ScoreRefusal | None:
        """The candidate's usable score, the refusal that stopped its scoring, such as a fit
        predicting missing values, or None."""
        score = self.score(candidate.model, candidate.stage_choices.copy(),
                           candidate.settings.copy(), self.training, self.validation)
        return score if isinstance(score, ScoreRefusal) else _validation_score(score)


def _validation_score(value: object) -> tuple[float, tuple[float, float]] | None:
    if not isinstance(value, tuple) or len(value) != 2:
        return None
    loss, interval = value
    if not isinstance(interval, tuple) or len(interval) != 2:
        return None
    low, high = interval
    if not all(isinstance(point, Real) and isfinite(point) for point in (loss, low, high)):
        return None
    if low > high:
        return None
    return float(loss), (float(low), float(high))


def run_halving(
    candidates: list[HalvingCandidate], training: np.ndarray, validation: np.ndarray, *,
    fit: Callable[[str, dict[str, str], dict[str, int | float | str], np.ndarray, np.ndarray],
                  tuple[float, tuple[float, float]] | ScoreRefusal | None],
    fit_cost: Callable[[str, dict[str, int | float | str], int, int], float],
    allowance: float, units: np.ndarray | None = None, seed: int = 0,
    entered: dict[str, Counter[int]] | None = None,
    samples: Iterator[tuple[np.ndarray, np.ndarray]] | None = None,
) -> list[SearchCandidate]:
    """Fit unpinned candidates on nested Training samples and score them on Validation.

    `training` and `validation` hold row positions. Optional integer `units` indexed by
    row position keep each sampled Unit's rows together within each part. `fit` returns
    a loss and its interval, or a ScoreRefusal or None when it cannot score the candidate.
    Each fit reads the same rows at its rung. Ties keep the earlier candidate. The return
    value holds each scored candidate's last usable score and interval, in order of
    entry. An unavailable score warns and keeps any earlier score. A ScoreRefusal
    warns and rules out that candidate, including its earlier score.
    When given, `entered` counts candidates by model and round, even those without scores.
    Pass `samples` from `round_samples` if planning already drew the first round.

    `fit_cost` gives stated operations for the offered Training and Validation counts.
    A fit that costs more than the allowance left warns and runs. Nothing is saved: a run
    stopped here fits every candidate again.
    """
    if not candidates:
        return []
    allowance = _balance_of(allowance)
    distinct = _distinct_candidates(candidates)
    pending = distinct
    if samples is None:
        samples = round_samples(training, validation, units, seed)
    latest: dict[int, SearchCandidate] = {}
    for rung, (train_rows, valid_rows) in enumerate(samples, start=1):
        if not len(train_rows) or not len(valid_rows):
            warn(f"Successive halving round {rung} has no Training or Validation rows "
                 "within its row limits that keep Units together.", stacklevel=2)
            continue
        fits = _RungFits(training=_readonly(train_rows), validation=valid_rows, score=fit,
                         cost=fit_cost)
        pending, allowance = _run_rung(pending, rung, fits, allowance, latest, entered)
        if not pending:
            break
    return [latest[position] for position in distinct if position in latest]


def round_samples(training: np.ndarray, validation: np.ndarray, units: np.ndarray | None,
                  seed: int) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """The Training and Validation rows each round offers, including empty Unit samples."""
    training_samples = _nested_samples(training, RUNG_TRAINING_ROWS, units, seed)
    early = stated_row_sample(validation, RUNG_VALIDATION_ROWS, units, seed + 1)
    full = _readonly(validation)
    early = full if early is validation else _readonly(early)
    for rung, train_rows in enumerate(training_samples, start=1):
        yield train_rows, full if rung == len(RUNG_TRAINING_ROWS) else early


def stated_row_sample(rows: np.ndarray, limit: int, units: np.ndarray | None,
                      seed: int) -> np.ndarray:
    """At most `limit` of `rows`, drawn from `seed` and kept in their order, with every row of
    a Unit kept or left out together where `units` gives each row's."""
    return next(_nested_samples(rows, (limit,), units, seed))


def round_charges(training_rows: float, validation_rows: float) -> tuple[float, ...]:
    """The fits a budget pays in each round for one candidate planned, on average: the share of
    candidates that reach the round (1, 1/3, then 1/9), or 0 where its rows are an earlier
    round's, whose scores are read again. Up to the first Training limit (25,000 rows) every
    round reads the same Training rows, so a later round is new only where the last one scores
    more Validation rows than the earlier rounds' limit (50,000). Past the first Training limit
    each round is charged."""
    charges = [RUNG_ADVANCE_SHARE ** rung for rung in range(len(RUNG_TRAINING_ROWS))]
    if training_rows <= RUNG_TRAINING_ROWS[0]:
        charges[1:-1] = [0] * len(charges[1:-1])
        if validation_rows <= RUNG_VALIDATION_ROWS:
            charges[-1] = 0
    return tuple(charges)


def round_fits_of(candidates: int, training_rows: float,
                  validation_rows: float) -> tuple[int, ...]:
    """The fits each round makes of one Target's `candidates` where every fit can be scored:
    the best third go on, rounded up, and a round whose rows are an earlier one's makes none
    (`round_charges`)."""
    fits = []
    for charge in round_charges(training_rows, validation_rows):
        fits.append(candidates if charge else 0)
        candidates = ceil(candidates * RUNG_ADVANCE_SHARE)
    return tuple(fits)


def _distinct_candidates(candidates: list[HalvingCandidate]) -> dict[int, HalvingCandidate]:
    distinct = {}
    seen = set()
    for position, candidate in enumerate(candidates):
        identity = (candidate.model, tuple(sorted(candidate.settings.items())),
                    tuple(sorted(candidate.stage_choices.items())))
        if identity not in seen:
            distinct[position] = candidate
            seen.add(identity)
    return distinct


def _readonly(rows: np.ndarray) -> np.ndarray:
    view = rows.view()
    view.setflags(write=False)
    return view


def _nested_samples(rows: np.ndarray, limits: tuple[int, ...], units: np.ndarray | None,
                    seed: int) -> Iterator[np.ndarray]:
    """Yield nested samples in part order, sharing one seeded draw across caps."""
    rng = np.random.default_rng(seed)
    if len(rows) <= limits[0]:
        yield from (rows for _ in limits)
    elif units is None:
        draw = nested_sample_positions(len(rows), limits[-1], seed, rng)
        for limit in limits:
            yield rows[np.sort(draw[:limit])] if limit < len(rows) else rows
    else:
        yield from _unit_samples(rows, limits, unit_codes_of(units[rows]), rng)


def _unit_samples(rows: np.ndarray, limits: tuple[int, ...], codes: np.ndarray,
                  rng: np.random.Generator) -> Iterator[np.ndarray]:
    counts = np.bincount(codes)
    ordered = rng.permutation(len(counts))
    unit_size = int(counts[0])
    if np.all(counts == unit_size):
        # Equal-size Units fill each cap by taking a prefix of the same draw.
        rank = np.empty_like(ordered)
        rank[ordered] = np.arange(len(ordered))
        row_ranks = rank[codes]
        for limit in limits:
            yield rows[row_ranks < limit // unit_size] if limit < len(rows) else rows
        return
    selected = np.zeros(len(counts), dtype=bool)
    selected_rows = 0
    for limit in limits:
        if limit >= len(rows):
            yield rows
        else:
            remaining = ordered[~selected[ordered]]
            selected_rows += _add_units(remaining, counts, limit - selected_rows, selected)
            yield rows[selected[codes]]


def _add_units(ordered: np.ndarray, counts: np.ndarray, capacity: int,
               selected: np.ndarray) -> int:
    """Take Units in drawn order that fit, skipping any that exceed the space left."""
    initial = capacity
    while capacity and len(ordered):
        eligible = ordered[counts[ordered] <= capacity]
        if not len(eligible):
            break
        ends = np.cumsum(counts[eligible])
        taken = int(ends.searchsorted(capacity, side="right"))
        selected[eligible[:taken]] = True
        capacity -= int(ends[taken - 1])
        ordered = eligible[taken + 1:]
    return initial - capacity


def _run_rung(
    pending: dict[int, HalvingCandidate], rung: int, fits: _RungFits, allowance: float,
    latest: dict[int, SearchCandidate], entered: dict[str, Counter[int]] | None,
) -> tuple[dict[int, HalvingCandidate], float]:
    """Fit and score a round's candidates, keeping each one's last score in `latest`. Give the
    candidates that go on to the next round and the allowance left."""
    scores = {}
    for position, candidate in pending.items():
        if entered is not None:
            if candidate.model not in entered:
                entered[candidate.model] = Counter()
            entered[candidate.model][rung] += 1
        with fits_asked_for() as asked:
            score, charge = _fit_candidate(candidate, rung, fits, allowance)
        allowance = 0 if charge is None else max(0, allowance - charge)
        if isinstance(score, ScoreRefusal):
            latest.pop(position, None)
        elif score is not None:
            scores[position] = score[0]
            latest[position] = SearchCandidate(
                **asdict(candidate), rung=rung, validation_score=score[0],
                validation_interval=score[1], number=asked.last,
            )
    if not scores or rung == len(RUNG_TRAINING_ROWS):
        return {}, allowance
    kept = ceil(len(scores) * RUNG_ADVANCE_SHARE)
    advancing = nsmallest(kept, scores, key=scores.__getitem__)
    return {position: pending[position] for position in advancing}, allowance


def _fit_candidate(
    candidate: HalvingCandidate, rung: int, fits: _RungFits, allowance: float,
) -> tuple[tuple[float, tuple[float, float]] | ScoreRefusal | None, int | float | None]:
    """The candidate's score, refusal or None, with its stated operations, None where they
    are not valid."""
    operations = fits.operations_of(candidate)
    _warn_about_charge(candidate, rung, len(fits.training), operations, allowance)
    score = fits.score_of(candidate)
    if isinstance(score, tuple):
        return score, operations
    charge = "Its stated operation cost is unavailable."
    if operations is not None:
        charge = f"It used {number_text(operations)} stated operations."
    outcome = "The search continues with the scored fits."
    refusal = ""
    if isinstance(score, ScoreRefusal):
        refusal = score.reason
        outcome = "The search rules out this candidate."
        if rung > 1:
            outcome = "The search rules out this candidate and discards its earlier score."
    warn(f"{_candidate_name(candidate)} has no Validation score and interval in "
         f"successive halving round {rung}. {charge} {outcome}{scoring_note(refusal)}",
         SkippedFitWarning, stacklevel=3)
    return score, operations


def _candidate_name(candidate: HalvingCandidate) -> str:
    settings = ", ".join(f"{name}={value}" for name, value in candidate.settings.items())
    return f"{candidate.model} ({settings})" if settings else candidate.model


def _warn_about_charge(candidate: HalvingCandidate, rung: int, training_n: int,
                       cost: int | float | None, remaining: float) -> None:
    if cost is None:
        warn(f"Successive halving round {rung} has no valid stated operation cost for "
             f"{_candidate_name(candidate)}. The search continues with zero operations left "
             "in the allowance.", stacklevel=4)
    elif cost > remaining:
        warn(f"Successive halving round {rung} fits {_candidate_name(candidate)} on "
             f"{number_text(training_n)} Training rows. Its stated cost is "
             f"{number_text(cost)} operations and the allowance has "
             f"{number_text(max(0, remaining))} left. The search continues.", stacklevel=4)
