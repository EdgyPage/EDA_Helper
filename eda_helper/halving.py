"""Compare model settings on successively larger Training samples."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator, Mapping
from dataclasses import asdict, dataclass, replace
from heapq import nsmallest
from math import ceil, exp, isfinite, log, nextafter
from numbers import Integral, Real
from pathlib import Path
from warnings import warn

import numpy as np

from . import checkpoints, paths
from .cache import nested_sample_positions
from .checkpoints import ModelsCheckpoints
from .intervals import unit_codes_of
from .records import SearchCandidate
from .run_file import SETTINGS, ModelSetting
from .suite_models import KERNEL_SVM, ScoreRefusal, SkippedFitWarning, scoring_note
from .text import number_text

# The Training row limits for the successive halving rungs.
RUNG_TRAINING_ROWS = (25_000, 75_000, 200_000)
# The share of candidates kept for the next rung.
RUNG_ADVANCE_SHARE = 1 / 3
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
) -> list[HalvingCandidate]:
    """Plan the first rung for unpinned `models`, by name and family.

    Reserve one default per model, then draw distinct affordable settings in model order,
    one model per turn. `fit_cost` gives the first rung's positive stated operation count.
    It must be nondecreasing in each setting, as the Model library's stated costs are.
    `setting_ranges` supplies numeric limits for settings whose vetted range comes from
    the data. It can also narrow the kernel SVM's columns, including its default.
    """
    if setting_ranges is None:
        setting_ranges = {}
    plans = []
    candidates = []
    capped = None
    for model, family in models.items():
        choices = stage_choices.get(model, {})
        plan = _SettingsDraw(model, family, choices, setting_ranges.get(model, {}))
        candidates.append(plan.default)
        if len(models) > 1 and plan.capped_kernel:
            # Reserve the same turns and random draws for every other model. Only
            # the capped settings will be fitted in the kernel SVM's turns.
            capped = plan
            plan = _SettingsDraw(model, family, choices, {})
        plans.append(plan)
    remaining = _balance_of(allowance)
    kernel_allowance = 0
    for plan in plans:
        candidate = plan.default
        operations = _operation_charge(fit_cost(candidate.model, candidate.settings.copy()))
        if operations is None:
            warn(f"The default for {candidate.model} has no valid stated operation cost. "
                 "The plan keeps the default fits.", stacklevel=2)
            return candidates
        remaining, kernel_allowance = _allowances_after_turn(
            candidate.model, operations, remaining, kernel_allowance)
    rng = np.random.default_rng(seed)
    while plans and remaining > 0:
        affordable = []
        for plan in plans:
            result = plan.next_fit(rng, fit_cost, remaining)
            if result is None:
                continue
            settings, operations = result
            candidates.append(replace(plan.default, settings=settings))
            remaining, kernel_allowance = _allowances_after_turn(
                plan.default.model, operations, remaining, kernel_allowance)
            affordable.append(plan)
        plans = affordable
    if capped is not None:
        return _capped_candidates(candidates, capped, fit_cost, kernel_allowance + remaining,
                                  seed)
    return candidates


def _allowances_after_turn(model: str, operations: float, remaining: float,
                           kernel_allowance: float) -> tuple[float, float]:
    """The allowance left and the part already reserved for the kernel SVM's turns."""
    if model == KERNEL_SVM:
        kernel_allowance += operations
    return max(0, remaining - operations), kernel_allowance


def _capped_candidates(
    candidates: list[HalvingCandidate], kernel: _SettingsDraw,
    fit_cost: Callable[[str, dict[str, int | float | str]], float], allowance: float,
    seed: int,
) -> list[HalvingCandidate]:
    """Fill the reserved kernel SVM turns up to the allowance the other models left."""
    rng = np.random.default_rng([seed, 1])
    default = kernel.default
    charge = _operation_charge(fit_cost(default.model, default.settings.copy()))
    remaining = 0 if charge is None else max(0, allowance - charge)
    planned = []
    for candidate in candidates:
        if candidate.model != KERNEL_SVM or candidate is default:
            planned.append(candidate)
            continue
        if remaining == 0:
            continue
        draw = kernel.next_fit(rng, fit_cost, remaining)
        if draw is None:
            remaining = 0
            continue
        settings, operations = draw
        planned.append(replace(default, settings=settings))
        remaining -= operations
    return planned


def _operation_charge(value: object) -> int | float | None:
    """A nonnegative finite operation count in a form a Checkpoint can save."""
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


def _draw_settings(model: str, data_ranges: Mapping[str, tuple[float, float]]
                   ) -> dict[str, ModelSetting]:
    """The settings for this draw, including those with only one possible value."""
    settings = SETTINGS.get(model, {}).copy()
    for name, setting in settings.items():
        if setting.range_from_data is not None and name in data_ranges:
            low, high = data_ranges[name]
            settings[name] = replace(setting, low=low, high=high)
    return settings


class _SettingsDraw:
    """Draw legal settings for one model and remember the configurations already admitted."""

    def __init__(self, model: str, family: str, choices: dict[str, str],
                 data_ranges: Mapping[str, tuple[float, float]]) -> None:
        settings = _draw_settings(model, data_ranges)
        self.capped_kernel = (model == KERNEL_SVM and "components" in data_ranges
                              and data_ranges["components"][1] < settings["components"].high)
        if self.capped_kernel:
            columns = settings["components"]
            low, high = data_ranges["components"]
            settings["components"] = replace(columns, default=min(columns.default, high),
                                             low=low, high=high)
            # The cap can narrow the draw only below 6,000 Training rows. Even the
            # smallest rows setting reads them all, so only draw the columns.
            rows = settings["rows"]
            settings["rows"] = replace(rows, low=rows.default, high=rows.default)
        defaults = {name: setting.default for name, setting in settings.items()}
        self.default = HalvingCandidate(model=model, family=family,
                                        stage_choices=choices.copy(), settings=defaults)
        self.ranges = {}
        for name, setting in settings.items():
            bounds = (setting.low, setting.high)
            if None not in bounds and all(map(isfinite, bounds)) and setting.low < setting.high:
                self.ranges[name] = setting
        self.seen = {tuple(defaults[name] for name in self.ranges)}
        self.settings = tuple(self.ranges.values())
        self.lowest = tuple(setting.low for setting in self.settings)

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
        return operations is not None and 0 < operations <= remaining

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
    """Find the largest affordable value, given that the lower bound fits."""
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

    def score_and_refusal_of(self, candidate: HalvingCandidate
                              ) -> tuple[tuple[float, tuple[float, float]] | None, str]:
        """The candidate's usable score or None, with the refusal that stopped its scoring,
        such as a fit predicting missing values, or "" where none did."""
        score = self.score(candidate.model, candidate.stage_choices.copy(),
                           candidate.settings.copy(), self.training, self.validation)
        if isinstance(score, ScoreRefusal):
            return None, score.reason
        return _validation_score(score), ""


def _validation_score(value: object) -> tuple[float, tuple[float, float]] | None:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    loss, interval = value
    if not isinstance(interval, (list, tuple)) or len(interval) != 2:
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
    run_folder: Path | None = None, input_fingerprint: str = "", checkpoint_scope: str = "",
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
    Saved fits keep their scores and their original operation charges. When saving
    Checkpoints, give each Target its own `checkpoint_scope` and a fingerprint covering
    fit inputs beyond the candidate descriptions, seed, Units and row positions.
    A change to the allowance alone keeps the fits.
    """
    if not candidates:
        return []
    scope = ("search", checkpoint_scope, "halving")
    common = ""
    if run_folder is not None:
        common = _input_fingerprint(input_fingerprint, training, validation, units, seed)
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
        saved = ModelsCheckpoints(run_folder=run_folder, scope=scope, prefix=(f"round {rung}",))
        fingerprint = _rung_fingerprint(saved, common, train_rows, valid_rows)
        pending, allowance = _run_rung(
            pending, rung, fits, saved, fingerprint, allowance, latest, entered,
        )
        if not pending:
            break
    return [latest[position] for position in distinct if position in latest]


def round_samples(training: np.ndarray, validation: np.ndarray, units: np.ndarray | None,
                  seed: int) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """The Training and Validation rows each round offers, including empty Unit samples."""
    training_samples = _nested_samples(training, RUNG_TRAINING_ROWS, units, seed)
    early = next(_nested_samples(validation, (RUNG_VALIDATION_ROWS,), units, seed + 1))
    full = _readonly(validation)
    early = full if early is validation else _readonly(early)
    for rung, train_rows in enumerate(training_samples, start=1):
        yield train_rows, full if rung == len(RUNG_TRAINING_ROWS) else early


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


def _input_fingerprint(earlier: str, training: np.ndarray, validation: np.ndarray,
                       units: np.ndarray | None, seed: int) -> str:
    inputs = {
        "seed": seed,
        "training": checkpoints.rows_fingerprint(training),
        "validation": checkpoints.rows_fingerprint(validation),
    }
    if units is not None:
        inputs["training_units"] = checkpoints.rows_fingerprint(units[training])
        inputs["validation_units"] = checkpoints.rows_fingerprint(units[validation])
    return checkpoints.fingerprint_of("halving", [], inputs, paths.toolbox_version(),
                                      earlier_fingerprint=earlier)


def _rung_fingerprint(saved: ModelsCheckpoints, common: str,
                      training: np.ndarray, validation: np.ndarray) -> str:
    if saved.run_folder is None:
        return ""
    rows = {"training": checkpoints.rows_fingerprint(training),
            "validation": checkpoints.rows_fingerprint(validation)}
    return checkpoints.fingerprint_of(saved.prefix[0], [], rows, "",
                                      earlier_fingerprint=common)


def _run_rung(
    pending: dict[int, HalvingCandidate], rung: int, fits: _RungFits, saved: ModelsCheckpoints,
    fingerprint: str, allowance: float, latest: dict[int, SearchCandidate],
    entered: dict[str, Counter[int]] | None,
) -> tuple[dict[int, HalvingCandidate], float]:
    scores = {}
    operations = 0
    unpriced = 0
    for position, candidate in pending.items():
        if entered is not None:
            if candidate.model not in entered:
                entered[candidate.model] = Counter()
            entered[candidate.model][rung] += 1
        score, charge = _fit_candidate(candidate, rung, fits, saved, fingerprint, allowance)
        if charge is None:
            allowance = 0
            unpriced += 1
        else:
            allowance = max(0, allowance - charge)
            operations += charge
        if isinstance(score, ScoreRefusal):
            latest.pop(position, None)
        elif score is not None:
            scores[position] = score[0]
            latest[position] = SearchCandidate(
                **asdict(candidate), rung=rung, validation_score=score[0],
                validation_interval=score[1],
            )

    advanced = {}
    if scores and rung < len(RUNG_TRAINING_ROWS):
        kept = ceil(len(scores) * RUNG_ADVANCE_SHARE)
        advancing = nsmallest(kept, scores, key=scores.__getitem__)
        advanced = {position: pending[position] for position in advancing}
    if saved.run_folder is not None:
        inputs = {"candidates": [asdict(candidate) for candidate in pending.values()]}
        result_key = checkpoints.fingerprint_of("rung result", [], inputs, "",
                                                 earlier_fingerprint=fingerprint)
        summary = {"entered": len(pending), "scored": len(scores), "advanced": len(advanced),
                   "training_rows": len(fits.training), "validation_rows": len(fits.validation),
                   "operations": _operation_charge(operations), "unpriced": unpriced}
        if saved.read((), result_key) != summary:
            saved.write((), result_key, summary)
    return advanced, allowance


def _fit_candidate(
    candidate: HalvingCandidate, rung: int, fits: _RungFits, saved: ModelsCheckpoints,
    fingerprint: str, allowance: float,
) -> tuple[tuple[float, tuple[float, float]] | ScoreRefusal | None, int | float | None]:
    name = (candidate.model,)
    result = None
    if saved.run_folder is not None:
        key = checkpoints.fingerprint_of("candidate", [], asdict(candidate), "",
                                         earlier_fingerprint="")
        name = (*name, key)
        result = saved.read(name, fingerprint)
    operations = fits.operations_of(candidate) if result is None else (
        _operation_charge(result.get("operations"))
    )
    _warn_about_charge(candidate, rung, len(fits.training), operations, allowance)
    if result is None:
        score, refusal = fits.score_and_refusal_of(candidate)
        if saved.run_folder is not None:
            payload = {"score": score, "operations": operations,
                       "candidate": asdict(candidate), "round": rung}
            if refusal:
                payload["refusal"] = refusal
            saved.write(name, fingerprint, payload)
    else:
        score = _validation_score(result.get("score"))
        refusal = result.get("refusal", "")
    if score is None:
        charge = "Its stated operation cost is unavailable."
        if operations is not None:
            charge = f"It used {number_text(operations)} stated operations."
        outcome = "The search continues with the scored fits."
        if refusal:
            outcome = "The search rules out this candidate."
            if rung > 1:
                outcome = "The search rules out this candidate and discards its earlier score."
        warn(f"{_candidate_name(candidate)} has no Validation score and interval in "
             f"successive halving round {rung}. {charge} {outcome}{scoring_note(refusal)}",
             SkippedFitWarning, stacklevel=3)
        if refusal:
            return ScoreRefusal(reason=refusal), operations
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
