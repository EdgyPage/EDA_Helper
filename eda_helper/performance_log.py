"""The performance log of an explore run: how well each model did, on each part of the Split and
group of rows it was scored on, and how much of what could be predicted it did predict.

`log_of` makes the log from the run log's rows alone: the measures `run_log.statistics_of` reads
back, and what one row can say only beside another, its gains and its share of the best gain.
`write_performance_log` puts it in the Data packet. Signal recovered has three readings:

- where the truth is known, as on a made table, `caught_of` measures it;
- on a user's data, `log_of` gives the share of the best gain any model there found, which reads
  too high, so it is an "at most";
- `ceilings_of` gives the share of the most that could be found, as a range. It needs rows that
  repeat the same Predictor values, which no log holds, so the Confirmation step works it out
  and logs it.

Neither estimate chooses a model.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .intervals import estimates_with_unit_intervals_of, unit_codes_of
from .raw_statistics import STANDARD, Outcomes, scored_rows_of, squared_misses_of
from .records import LogRow
from .run_log import register_of, statistics_of
from .run_log.log import standing_rows
from .text import number_text, percent_text

LOG_FILE = "performance-log.csv"
# The searches a model can come from, by the models each may use: those a person can read, the
# others, and all of them. A run has one search today, which may use them all.
SEARCHES = ("readable", "black-box", "both")
ONE_SEARCH = SEARCHES[2]
# With fewer Training rows than this of any class, the best model found can be far from the best
# there is, so a share of it says nothing (0.7's 41).
FEWEST_OF_A_CLASS = 100
# The least share of the rows, by weight, that must repeat another Unit's Predictor values for
# their spread to stand for the noise in all the rows.
LEAST_REPEATED = 0.5

# Each kind of Target's measures, by the names the run log gives them.
NUMBER_MEASURES = ("mean_absolute_error", "root_mean_squared_error", "r_squared",
                   "median_error", "p90_error", "mean_error", "bias")
YES_NO_MEASURES = ("auc", "log_loss", "brier", "calibration", "accuracy", "balanced_accuracy",
                   "recall", "specificity", "precision", "f1")
CLASS_MEASURES = ("log_loss", "accuracy", "balanced_accuracy", "macro_f1")
_ALL_MEASURES = (*NUMBER_MEASURES, *YES_NO_MEASURES, "macro_f1")
_OF_EACH_CLASS = ("precision", "recall", "f1")
_BASELINE = "baseline"
# The columns whose values the file holds as JSON.
_HELD_AS_JSON = ("by_class", "reasons")

_NO_BASELINE = "The baseline wasn't scored on the same rows, so there is nothing to compare."
_BASELINE_EXACT = "The baseline misses nothing on these rows, so there is nothing to gain."
_NO_ALL_ROWS = "The run settled on no all-rows model to compare with."
_OTHER_ROWS = "The all-rows model wasn't scored on the same rows."
_ALL_ROWS_EXACT = ("The all-rows model misses nothing on these rows, so there is nothing to "
                   "gain.")
_LEADER_ALONE = ("Of a category's models, only the leading one is compared with the all-rows "
                 "model, on Validation.")
_ON_CONFIRMATION = ("It is read on Confirmation alone, since the models were chosen on the "
                    "other rows.")
_NONE_BETTER = ("It can't tell: no model scored on these rows beats the baseline, so there is "
                "no gain to take a share of.")
_NO_CLASS_COUNTS = ("It can't tell: the log doesn't say how many Training rows each class has, "
                    f"and it needs {FEWEST_OF_A_CLASS} of each.")
_NO_CEILING = "It can't tell: this log holds no estimate of the ceiling."


# --- The log ---------------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _Miss:
    """The summed squared miss of a fit, and the hash of the rows it is over."""

    rows_hash: str
    squared: float | None


@dataclass(frozen=True, kw_only=True)
class _References:
    """What a row of the log is read beside: each fit's `misses`, by its Target, part and
    number; the summed squared miss of each branch's baseline (`baselines`), by the branch's id
    and the rows' hash, since each of a branch's baselines, one for each list of Predictors,
    predicts the same and not every one is scored on every part; each Target's all-rows model
    that serves (`serving`) and its first branch (`first`); the best gain on
    each set of rows (`best`), by the Target and the rows' hash; and about how many Training
    rows the rarest class has (`rarest`), by Target, None where the log doesn't say."""

    misses: dict[tuple[str, str, int], _Miss]
    baselines: dict[tuple[str, str], float | None]
    serving: dict[str, int]
    first: dict[str, str]
    best: dict[tuple[str, str], float]
    rarest: dict[str, float | None]


def log_of(rows: list[LogRow]) -> pd.DataFrame | None:
    """The performance log of the run whose log holds `rows`: a row for each fit or set, on each
    part, route and policy, as `run_log.statistics_of` has them; None for a log from before
    them. `run_log.read_log(packet)` gives the rows, from a run's `packet` folder.

    Each measure has the name the run log gives it: `recall` is the sensitivity, `mean_error`
    the mean bias and `bias` the median one. `macro_f1` is the mean of the classes' `f1`, and
    `by_class` holds each class's own. The gains are the percent by which the squared miss (of
    the chances, for classes) is below the baseline's, and below the all-rows model's, on the
    same rows. `share_of_best` and the two ends of the share of the ceiling are percents too.
    None is cut off at 0. `reasons` says why each that has no value has none."""
    statistics = statistics_of(rows)
    register = register_of(rows)
    if statistics is None or register is None:
        return None
    fits = register.set_index("number").to_dict("index")
    rule_of = dict(zip(register["branch"], register["segment_rule"], strict=True))
    sets = {row.parameters["set"]: row.parameters for row in standing_rows(rows)
            if row.action == "set_frozen"}
    records = statistics.to_dict("records")
    references = _references_of(records, fits, rows)
    made = []
    for record in records:
        named = _named_of(record, fits, sets)
        measures, reasons = _measures_of(record)
        shares, no_shares = _shares_of(record, references)
        made.append({
            "target": record["target"], **named, "search": ONE_SEARCH,
            "branch": record["population"], "segment": rule_of.get(record["population"], ""),
            "route": record["route"], "part": record["part"],
            "policy": record["policy"]["name"], "rows": record["rows"]["scored"],
            "units": record["units"], **measures, **shares, "reasons": reasons | no_shares})
    columns = ["target", "number", "full_name", "model", "set", "search", "branch", "segment",
               "route", "kept", "size", "part", "policy", "rows", "units", *_ALL_MEASURES,
               "by_class", "gain_over_baseline", "gain_over_all_rows", "share_of_best",
               "share_of_ceiling_low", "share_of_ceiling_high", "reasons"]
    log = pd.DataFrame(made, columns=columns)
    numbers = [*_ALL_MEASURES, *columns[-6:-1]]
    return log.astype({"number": "Int64"} | dict.fromkeys(numbers, float))


def _named_of(record: dict[str, object], fits: dict[int, dict[str, object]],
              sets: dict[str, dict[str, object]]) -> dict[str, object]:
    """What names the fit or the set a `record` of the statistics is of. A set's size counts the
    different Predictors its fits read."""
    if not record["set"]:
        fit = fits[record["fit"]]
        return {"number": record["fit"], "full_name": fit["full_name"], "model": fit["model"],
                "set": "", "kept": fit["kept"], "size": len(set(fit["predictors"]))}
    name = record["set"]
    read: set[str] = set()
    for number in sets.get(name, {}).get("fits", []):
        read.update(fits[number]["predictors"])
    return {"number": pd.NA, "full_name": f"The set {name}", "model": "", "set": name,
            "kept": True, "size": len(read)}


def _measures_of(record: dict[str, object]) -> tuple[dict[str, object], dict[str, str]]:
    """The measures a `record` of the statistics has for its kind of Target, and why each
    without a value has none. Those of another kind of Target have neither."""
    values, by_class = record["measures"], None
    if record["classes"] is None:
        of_its_kind = NUMBER_MEASURES
    elif record["positive"] is not None:
        of_its_kind = YES_NO_MEASURES
    else:
        of_its_kind = CLASS_MEASURES
        by_class = {}
        for name, each in record["by_class"].items():
            by_class[name] = {measure: each[measure] for measure in _OF_EACH_CLASS}
        known = [each["f1"] for each in by_class.values() if each["f1"] is not None]
        values = values | {"macro_f1": float(np.mean(known)) if known else None}
    measures = {name: values.get(name) if name in of_its_kind else None
                for name in _ALL_MEASURES}
    reasons = {name: record["reasons"].get(name, "No row here gives it a value.")
               for name in of_its_kind if measures[name] is None}
    return measures | {"by_class": by_class}, reasons


# --- What a row is read beside ---------------------------------------------------------------


def _squared_miss_in(record: dict[str, object]) -> float | None:
    """The summed squared miss of a `record` of the statistics, weighted where its rows are."""
    totals = record["raw"] if record["weighted"] is None else record["weighted"]
    return totals["squared_error"]


def _references_of(records: list[dict[str, object]], fits: dict[int, dict[str, object]],
                   rows: list[LogRow]) -> _References:
    """`_References` of the statistics `records`, whose `fits` the register has by number."""
    of_fits = [record for record in records
               if not record["set"] and record["policy"]["name"] == STANDARD.name]
    misses, baselines = {}, {}
    for record in of_fits:
        number = record["fit"]
        misses[record["target"], record["part"], number] = _Miss(
            rows_hash=record["rows_hash"], squared=_squared_miss_in(record))
        if fits[number]["model"] == _BASELINE:
            baselines[record["population"], record["rows_hash"]] = _squared_miss_in(record)
    serving, first = {}, {}
    for row in standing_rows(rows):
        if row.action == "set_frozen":
            serving[row.target] = row.parameters["fallback"]
            first[row.target] = fits[row.parameters["fallback"]]["branch"]
    references = _References(misses=misses, baselines=baselines, serving=serving, first=first,
                             best={}, rarest=_rarest_classes_in(of_fits))
    for record in of_fits:
        gain, _ = _gain_over_baseline(record, references)
        if gain is not None:
            key = record["target"], record["rows_hash"]
            references.best[key] = max(gain, references.best.get(key, -math.inf))
    return references


def _rarest_classes_in(of_fits: list[dict[str, object]]) -> dict[str, float | None]:
    """About how many Training rows the rarest class of each Target of classes has, from the
    fit scored on the most of them: a fit can be scored on a sample of Training, so its counts
    are scaled up to every row the sample is of."""
    most, rarest = {}, {}
    for record in of_fits:
        if record["classes"] is None:
            continue
        target, scored = record["target"], record["rows"]["scored"]
        rarest.setdefault(target, None)
        if record["part"] != "training" or scored <= most.get(target, 0):
            continue
        most[target] = scored
        sampled_from = scored + record["rows"]["excluded"].get("not_in_sample", 0)
        fewest = min(sum(counts) for counts in record["raw"]["matrix"])
        rarest[target] = fewest * sampled_from / scored
    return rarest


def _percent_below(squared: float | None, reference: float | None) -> float | None:
    """The percent by which the miss `squared` is below the `reference`; None without one of
    them, or where the reference misses nothing."""
    if squared is None or not reference:
        return None
    return 100 * (1 - squared / reference)


def _gain_over_baseline(record: dict[str, object], references: _References
                        ) -> tuple[float | None, str]:
    """The gain of a `record` of the statistics over its branch's baseline, or None and why."""
    key = record["population"], record["rows_hash"]
    if key not in references.baselines:
        return None, _NO_BASELINE
    gain = _percent_below(_squared_miss_in(record), references.baselines[key])
    return gain, _BASELINE_EXACT if gain is None else ""


def _gain_over_all_rows(record: dict[str, object], references: _References
                        ) -> tuple[float | None, str]:
    """The gain of a `record` of the statistics over the all-rows model that serves its Target,
    or None and why. A category's leading model has both misses beside its own statistics, on
    the rows that both can predict."""
    target = record["target"]
    if target not in references.serving:
        return None, _NO_ALL_ROWS
    paired = record["beside_all_rows"]
    if paired is not None:
        gain = _percent_below(paired["squared_error"], paired["all_rows_squared_error"])
        return gain, _ALL_ROWS_EXACT if gain is None else ""
    if record["population"] != references.first[target]:
        return None, _LEADER_ALONE
    reference = references.misses.get((target, record["part"], references.serving[target]))
    if reference is None or reference.rows_hash != record["rows_hash"]:
        return None, _OTHER_ROWS
    gain = _percent_below(_squared_miss_in(record), reference.squared)
    return gain, _ALL_ROWS_EXACT if gain is None else ""


def _share_of_best(record: dict[str, object], gain: float | None, references: _References
                   ) -> tuple[float | None, str]:
    """The `gain` of a `record` over the baseline as a percent of the best gain on the same rows
    of Confirmation, or None and why."""
    if record["part"] != "confirmation":
        return None, _ON_CONFIRMATION
    if gain is None:
        return None, "It can't tell: this model has no gain over the baseline on these rows."
    if record["target"] in references.rarest:
        rarest = references.rarest[record["target"]]
        if rarest is None:
            return None, _NO_CLASS_COUNTS
        if rarest < FEWEST_OF_A_CLASS:
            return None, (f"It can't tell: the rarest class has about "
                          f"{number_text(round(rarest))} Training rows, and with fewer than "
                          f"{FEWEST_OF_A_CLASS} the best model found can be far from the best "
                          "there is.")
    best = references.best[record["target"], record["rows_hash"]]
    if best <= 0:
        return None, _NONE_BETTER
    return 100 * gain / best, ""


def _shares_of(record: dict[str, object], references: _References
               ) -> tuple[dict[str, float | None], dict[str, str]]:
    """The gains and the signal recovered of a `record` of the statistics, and why each without
    a value has none."""
    gain, no_gain = _gain_over_baseline(record, references)
    over_all_rows, no_all_rows = _gain_over_all_rows(record, references)
    share, no_share = _share_of_best(record, gain, references)
    ceiling = record["ceiling"]
    if record["part"] != "confirmation":
        ceiling = {"low": None, "high": None, "reason": _ON_CONFIRMATION}
    elif ceiling is None:
        ceiling = {"low": None, "high": None, "reason": _NO_CEILING}
    reasons = {"gain_over_baseline": no_gain, "gain_over_all_rows": no_all_rows,
               "share_of_best": no_share, "share_of_ceiling": ceiling["reason"]}
    return ({"gain_over_baseline": gain, "gain_over_all_rows": over_all_rows,
             "share_of_best": share, "share_of_ceiling_low": ceiling["low"],
             "share_of_ceiling_high": ceiling["high"]},
            {name: reason for name, reason in reasons.items() if reason})


def write_performance_log(packet: Path, rows: list[LogRow], run: str) -> None:
    """Write to `packet` the performance log of the run named `run`, from its log's `rows`,
    behind a column that names the run; nothing where it has none."""
    log = log_of(rows)
    if log is None:
        return
    for name in _HELD_AS_JSON:
        log[name] = [None if value is None else json.dumps(value, ensure_ascii=False)
                     for value in log[name]]
    log.insert(0, "run", run)
    packet.mkdir(parents=True, exist_ok=True)
    log.to_csv(packet / LOG_FILE, index=False, encoding="utf-8", lineterminator="\n")


# --- Where the truth is known ----------------------------------------------------------------


def caught_of(truth: np.ndarray, predicted: np.ndarray, weights: np.ndarray | None = None
              ) -> tuple[float | None, str]:
    """How much of a known `truth` the `predicted` values caught: 100 less the squared miss from
    it as a percent of its variance, so 100 is the truth, 0 its average and below 0 worse than
    that. For classes, each has a row of every class's chance. Gives the value and "", or None
    and why there is none."""
    if (truth == truth[:1]).all():
        return None, "The truth is the same for every row, so there is nothing to catch."
    level = np.average(truth, axis=0, weights=weights)
    missed = np.average(np.square(predicted - truth), axis=0, weights=weights).sum()
    variance = np.average(np.square(truth - level), axis=0, weights=weights).sum()
    return float(100 * (1 - missed / variance)), ""


# --- The ceiling, from rows that repeat ------------------------------------------------------


def profiles_of(predictors: Mapping[str, np.ndarray], rows: int) -> np.ndarray:
    """One code for each of so many `rows`, the same for two with the same value of each of
    `predictors`."""
    if not predictors:
        return np.zeros(rows, dtype=np.intp)
    table = pd.DataFrame(dict(predictors))
    return table.groupby(list(table), dropna=False, sort=False).ngroup().to_numpy()


def ceilings_of(outcomes: Outcomes, predictions: Mapping[int, np.ndarray],
                baseline: np.ndarray, profiles: np.ndarray, *, seed: int, level: float
                ) -> dict[int, dict[str, object]]:
    """How much of the most that could be predicted each of `predictions` does predict, by its
    number: its gain over the `baseline` as a percent of the baseline's miss less the noise. It
    is given as the ends `low` and `high` of a range at confidence `level`, from resamples of
    whole Units started by `seed`, or else as None with the `reason`.

    The noise is how far rows with one code of `profiles`, the same Predictor values, differ
    where they are of different Units: two rows of one Unit can be alike for a reason no
    Predictor holds. A row with no prediction still shows the noise."""
    has_outcome = ~np.isnan(outcomes.actual)
    known, codes = outcomes.at(has_outcome), profiles[has_outcome]
    units = np.arange(len(codes)) if known.units is None else known.units
    if len(np.unique(units)) < 2:
        return dict.fromkeys(predictions, _no_range(
            "the rows are of fewer than 2 Units, and the noise is how far different Units "
            "differ"))
    unit_codes = unit_codes_of(units)
    repeats = _Repeats(known, codes, unit_codes)
    if repeats.share < LEAST_REPEATED:
        return dict.fromkeys(predictions, _no_range(
            f"{percent_text(repeats.share, round_down=True)} of the rows have the same "
            "Predictor values as a row of another Unit, and it needs at least "
            f"{percent_text(LEAST_REPEATED, whole_bare=True)} to say how much is noise"))
    measured = _shares_on_resamples(known, {
        number: predicted[has_outcome] for number, predicted in predictions.items()},
        baseline[has_outcome], repeats, unit_codes)
    found = estimates_with_unit_intervals_of(measured, unit_codes, seed, level)
    return {number: _range_of(found[f"room {number}"], found[f"share {number}"])
            for number in predictions}


def _no_range(why: str) -> dict[str, object]:
    """A ceiling with no range, and `why`, the end of a sentence."""
    return {"low": None, "high": None, "reason": f"It can't tell: {why}."}


def _range_of(room: tuple[float, float, float], share: tuple[float, float, float]
              ) -> dict[str, object]:
    """The range of a model's `share` of the `room` there was to gain, each an estimate with
    its interval; none where the room isn't shown to be above 0."""
    if not room[1] > 0 or not np.isfinite(share).all():
        return _no_range("what is left once the noise is taken away isn't shown to be above 0")
    return {"low": share[1], "high": share[2], "reason": ""}


def _shares_on_resamples(outcomes: Outcomes, predictions: Mapping[int, np.ndarray],
                         baseline: np.ndarray, repeats: _Repeats, unit_codes: np.ndarray
                         ) -> Callable[[np.ndarray], dict[str, np.ndarray]]:
    """The `room` there was to gain a row and each model's `share` of it, on each of a batch of
    resamples of the Units, as `intervals.estimates_with_unit_intervals_of` asks for them. The
    models share the resamples and the noise."""
    weights = np.ones(len(unit_codes)) if outcomes.weights is None else outcomes.weights
    by_baseline = squared_misses_of(outcomes, baseline)
    # Only each Unit's sums are held for every model, never a model's rows.
    by_unit = np.empty((int(unit_codes.max()) + 1, 3 * len(predictions)))
    for place, predicted in enumerate(predictions.values()):
        counted = np.where(scored_rows_of(outcomes, predicted), weights, 0)
        missed = np.where(counted > 0, squared_misses_of(outcomes, predicted), 0)
        for column, values in enumerate((counted, counted * by_baseline, counted * missed)):
            by_unit[:, 3 * place + column] = np.bincount(unit_codes, weights=values)

    def measured(counts: np.ndarray) -> dict[str, np.ndarray]:
        noise = repeats.noise_on(counts)
        sums = (counts.astype(float) @ by_unit).T
        found = {}
        for place, number in enumerate(predictions):
            rows, least, missed = sums[3 * place:3 * place + 3]
            with np.errstate(divide="ignore", invalid="ignore"):
                room = least / rows - noise
                # A resample with no room left would turn the share's sign, so it counts as one
                # with next to none: its share is as far out as can be.
                left = np.maximum(room, np.finfo(float).eps * least / rows)
                found[f"share {number}"] = 100 * (least - missed) / rows / left
            found[f"room {number}"] = room
        return found

    return measured


class _Repeats:
    """The rows whose Predictor values a row of another Unit has too, summed by profile and
    Unit, and the noise they show."""

    def __init__(self, outcomes: Outcomes, profiles: np.ndarray, unit_codes: np.ndarray
                 ) -> None:
        weights = np.ones(len(profiles)) if outcomes.weights is None else outcomes.weights
        cells = pd.DataFrame({"profile": profiles, "unit": unit_codes, "weight": weights})
        actual = outcomes.actual
        if outcomes.is_number:
            # A shift moves no distance between two rows, and centred values keep their digits.
            columns = [actual - actual.mean()]
        elif outcomes.is_yes_no:
            columns = [actual]
        else:
            columns = [(actual == place).astype(float)
                       for place in range(len(outcomes.classes))]
        cells["squares"] = weights * sum(np.square(column) for column in columns)
        for place, column in enumerate(columns):
            cells[f"sum {place}"] = weights * column
        cells = cells.groupby(["profile", "unit"], as_index=False).sum()
        cells = cells[cells.duplicated("profile", keep=False)]
        self.share = float(cells["weight"].sum() / weights.sum())
        self._units = cells["unit"].to_numpy()
        self._weights = cells["weight"].to_numpy()
        self._squares = cells["squares"].to_numpy()
        self._sums = [cells[f"sum {place}"].to_numpy() for place in range(len(columns))]
        self._starts = np.flatnonzero(~cells["profile"].duplicated().to_numpy())

    def noise_on(self, counts: np.ndarray) -> np.ndarray:
        """The noise a row has, on each of a batch of resamples' `counts` of the Units: half
        the mean squared distance between two rows of a profile that are of different Units,
        each profile counted by its rows. A Unit drawn twice isn't set beside itself."""
        drawn = counts[:, self._units].astype(float)
        weights, squares = drawn * self._weights, drawn * self._squares
        rows = self._by_profile(weights)
        pairs = rows ** 2 - self._by_profile(weights ** 2)
        apart = rows * self._by_profile(squares) - self._by_profile(weights * squares)
        for sums in self._sums:
            each = drawn * sums
            apart -= self._by_profile(each) ** 2 - self._by_profile(each ** 2)
        # Rounding can leave a trace of a pair where one Unit was drawn.
        has_pairs = pairs > 1e-9 * rows ** 2
        with np.errstate(divide="ignore", invalid="ignore"):
            noise = np.where(has_pairs, apart / pairs, 0)
            return (rows * noise).sum(axis=1) / (rows * has_pairs).sum(axis=1)

    def _by_profile(self, values: np.ndarray) -> np.ndarray:
        """The sum of each profile's `values`, a line for each resample."""
        return np.add.reduceat(values, self._starts, axis=1)
