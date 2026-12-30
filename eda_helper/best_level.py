"""The best level: which level of a category gives the best Target, the levels tied for best
with it, and the most consistent level.

`comparison_with_best` is the one function effects and experiment call. It compares
each level with the best level by Hsu's multiple comparisons with the best (MCB), reads each
level's spread raw and after the caller's adjustment, and gives each level one of the four
shift and spread readings. The sentences built from it are written by its callers through
`wording.py`.
"""

from __future__ import annotations

from collections.abc import Hashable
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from .refusals import refuse
from .wording import count_of, joined_as_list

# The levels a reading shows: the most rows' levels, the rest gathered as one "Other".
LEVELS_SHOWN = 8
# The levels kept by name; the last place shown is "Other".
LEVELS_KEPT = LEVELS_SHOWN - 1
OTHER_LEVEL = "Other"

# The four shift and spread readings, keyed by (tied for best, tied for most consistent).
READINGS = {
    (True, True): "Benchmark",
    (True, False): "Erratic best",
    (False, True): "Steady but off target",
    (False, False): "Improvement candidate",
}
# The seed of the random points scipy draws to find Dunnett's critical value, so a run's
# intervals are the same each time it runs.
DUNNETT_SEED = 0

SPREAD_NOTE_FOR_A_RATE = (
    "Spread can't be read for a rate from its rows, since a yes/no column's standard "
    "deviation is fixed by its rate (the square root of p(1 - p)). Name a column that "
    "groups rows into periods, such as a batch, a shift or a date part, as `spread_by` in "
    "the Run file, and each level's rate is read across those periods.")
NO_SPREAD_ACROSS_PERIODS = ("No level has rows in two or more periods, so no spread is read "
                            "across them.")


@dataclass(frozen=True, kw_only=True)
class BestLevelComparison:
    """Each level shown against the level it is compared with, and each level's spread.

    `table` has one row per level shown, most rows first and "Other" last: `level`, `rows`,
    `estimate` (the level's mean, or its rate for a yes/no Target), `difference` (its estimate
    less that of the level it is compared with), the MCB interval `low` to `high`,
    `tied_for_best`, `spread` with its interval `spread_low` to `spread_high`,
    `adjusted_spread`, `tied_for_consistent` and
    `reading` (one of the four readings, "" where one can't be given). `best` is the best
    level, None with no `better`; `reference` is the level each is compared with: the best
    level, or with no `better` the level with the most rows, or the one the caller names.
    "Other" gets a reading too, but it
    mixes levels, so its reading names no one process. `most_consistent` is None where no
    spread is read. `overall_p` is the p-value of one overall test of whether the levels differ
    at all, not corrected for the comparisons; `comparisons` counts the levels compared with
    `reference`, "Other" among them. `mismatch` is True when
    the best and most consistent levels clearly differ, neither tied with the other.
    `spread_note` says why no spread is read ("" when it is), and `folded` names the levels
    gathered into "Other", most rows first."""

    table: pd.DataFrame
    best: Hashable | None
    reference: Hashable
    most_consistent: Hashable | None
    overall_p: float
    comparisons: int
    mismatch: bool
    warnings: list[str]
    spread_note: str
    folded: list[Hashable]

    @property
    def others_tied_for_best(self) -> list[str]:
        """The levels tied for best with `best`, itself left out: none where none is best."""
        tied = self.table.loc[self.table["tied_for_best"], "level"]
        return [str(level) for level in tied if level != self.best]


def comparison_with_best(values: np.ndarray, levels: np.ndarray, *, better: str | None,
                         level: float, adjusted: np.ndarray | None = None,
                         spread_by: np.ndarray | pd.api.extensions.ExtensionArray | None = None,
                         keep_levels: list[str] | None = None,
                         reference: Hashable | None = None) -> BestLevelComparison:
    """Each level of `levels` against the best level of the Target `values` (a bool array is a
    yes/no Target, read as a rate), in the direction `better` ("higher" or "lower"), by Hsu's
    MCB at the confidence level `level` (such as 0.95, not a level of `levels`), with each
    level's spread.

    With no `better`, each level is compared with the level with the most rows, no level is
    called best, and a warning says so. `reference`, where given, names the level each is
    compared with instead, one of those shown, such as the one an estimate on other rows
    compared with; no level is called best then either, whatever `better` is. Spread is each
    level's standard deviation over its rows, or across the periods of `spread_by` when it is
    given; a rate's spread is read only
    across periods. A row missing its period counts everywhere but in the spread, with a
    warning. `adjusted` is the Target with what the caller's adjustment explains taken
    out, each level's own effect left in, and its spread is read the same way. At most
    `LEVELS_SHOWN` levels are shown: the levels `keep_levels` lists (else those with the most
    rows) and the rest folded into "Other", with a warning naming them. A row missing its
    value or its level is left out."""
    is_rate = values.dtype == bool
    values = values.astype(float)
    codes, uniques = pd.factorize(levels)
    present = (codes >= 0) & ~np.isnan(values)
    codes, values = codes[present], values[present]

    warnings: list[str] = []
    names, place_of_row, folded = _levels_shown(codes, uniques, keep_levels, warnings)
    samples = _samples_of(values, place_of_row, len(names))
    kept_count = len(names) - bool(folded)
    rows = np.array([sample.size for sample in samples])
    estimates = np.array([sample.mean() for sample in samples])

    if reference is not None:
        better = None
    compared_with = _reference_of(names, rows[:kept_count], estimates[:kept_count], better,
                                  warnings, reference)
    low, high = _mcb_intervals(samples, estimates, compared_with, better, level)
    tied_for_best = (low <= 0) & (high >= 0) & (better is not None)

    period_samples = None
    if spread_by is not None:
        period_samples = _samples_of(_period_codes_of(spread_by[present], warnings),
                                     place_of_row, len(names))
    spread, spread_low, spread_high = _spreads(samples, period_samples, is_rate, level)
    adjusted_spread = np.full(len(names), np.nan)
    if adjusted is not None:
        adjusted_samples = _samples_of(adjusted[present].astype(float), place_of_row,
                                       len(names))
        adjusted_spread = _spreads(adjusted_samples, period_samples, is_rate, level)[0]
    most_consistent, tied_for_consistent = _most_consistent(spread, spread_low, spread_high,
                                                            kept_count)

    best = None if better is None else compared_with
    table = pd.DataFrame({
        "level": names, "rows": rows, "estimate": estimates,
        "difference": estimates - estimates[compared_with], "low": low, "high": high,
        "tied_for_best": tied_for_best, "spread": spread, "spread_low": spread_low,
        "spread_high": spread_high, "adjusted_spread": adjusted_spread,
        "tied_for_consistent": tied_for_consistent,
        "reading": _readings(tied_for_best, tied_for_consistent, spread, best is not None)})
    return BestLevelComparison(
        table=table, best=None if best is None else names[best],
        reference=names[compared_with],
        most_consistent=None if most_consistent is None else names[most_consistent],
        overall_p=_overall_p(samples, is_rate), comparisons=len(names) - 1,
        mismatch=_is_mismatch(best, most_consistent, tied_for_best, tied_for_consistent),
        warnings=warnings,
        spread_note=_spread_note_of(spread, is_rate, period_samples is not None),
        folded=folded)


def refuse_absent_spread_by(target: str, column: str, dataset: str) -> None:
    """Refuse the column `spread_by` names for `target`, which the Clean `dataset` lacks."""
    refuse(f"The Objective's spread_by for {target} names {column}, which the Clean dataset "
           f"{dataset} doesn't hold. Name one of its columns that groups rows into periods, "
           "such as a batch, a shift or a date part, or leave spread_by out, and call run.go() "
           "again.")


def _period_codes_of(periods: np.ndarray | pd.api.extensions.ExtensionArray,
                     warnings: list[str]) -> np.ndarray:
    """Each row's period as a code, −1 where it is missing, with a warning counting those."""
    codes = pd.factorize(periods)[0]
    without = int(np.count_nonzero(codes < 0))
    if without:
        warnings.append(f"{count_of(without, 'row')} with no period "
                        f"{'is' if without == 1 else 'are'} left out of each level's spread.")
    return codes


def _spread_note_of(spread: np.ndarray, is_rate: bool, across_periods: bool) -> str:
    """Why no `spread` is read, "" where one is."""
    if across_periods:
        return NO_SPREAD_ACROSS_PERIODS if np.isnan(spread).all() else ""
    return SPREAD_NOTE_FOR_A_RATE if is_rate else ""


def _samples_of(values: np.ndarray, place_of_row: np.ndarray, count: int
                ) -> list[np.ndarray]:
    """The rows of `values` at each of the `count` places shown, in place order."""
    return [values[place_of_row == place] for place in range(count)]


def _reference_of(names: list[Hashable], rows: np.ndarray, estimates: np.ndarray,
                  better: str | None, warnings: list[str], named: Hashable | None) -> int:
    """The place of the level each is compared with, among the levels kept (`rows` and
    `estimates` leave out "Other"): the one `named`, where given, else the best in the
    direction `better`, else the level with the most rows, with a warning that no level is
    called best."""
    if named is not None:
        return names.index(named)
    if better is not None:
        return int(np.argmax(estimates) if better == "higher" else np.argmin(estimates))
    reference = int(np.argmax(rows))
    warnings.append(f"The Target has no `better` direction in its Objective, so each level is "
                    f"compared with the level with the most rows, {names[reference]}, and no "
                    "level is called best.")
    return reference


def _most_consistent(spread: np.ndarray, low: np.ndarray, high: np.ndarray, kept_count: int
                     ) -> tuple[int | None, np.ndarray]:
    """The place of the level with the smallest spread among the first `kept_count` (so never
    "Other"), None where no spread is read, and, for each level, whether its spread interval
    overlaps the smallest spread's interval: tied for most consistent."""
    readable = ~np.isnan(spread[:kept_count])
    if not readable.any():
        return None, np.zeros(spread.size, dtype=bool)
    smallest = int(np.nanargmin(spread[:kept_count]))
    return smallest, low <= high[smallest]


def _readings(tied_for_best: np.ndarray, tied_for_consistent: np.ndarray, spread: np.ndarray,
              has_best: bool) -> list[str]:
    """Each level's shift and spread reading, "" where there is no best level or the level's
    spread isn't read."""
    readings = []
    for place, spread_of_level in enumerate(spread):
        if not has_best or np.isnan(spread_of_level):
            readings.append("")
            continue
        readings.append(READINGS[(bool(tied_for_best[place]),
                                  bool(tied_for_consistent[place]))])
    return readings


def _is_mismatch(best: int | None, most_consistent: int | None, tied_for_best: np.ndarray,
                 tied_for_consistent: np.ndarray) -> bool:
    """Whether the best and the most consistent levels clearly differ: two levels, the most
    consistent not tied for best and the best not tied for most consistent."""
    if best is None or most_consistent is None or best == most_consistent:
        return False
    return not tied_for_best[most_consistent] and not tied_for_consistent[best]


def _levels_shown(codes: np.ndarray, uniques: pd.Index | np.ndarray,
                  keep_levels: list[str] | None, warnings: list[str]
                  ) -> tuple[list[Hashable], np.ndarray, list[Hashable]]:
    """The names of the levels shown ("Other" last when any is folded), each row's place among
    them, and the folded levels, most rows first. The levels kept are those `keep_levels`
    lists, in its order, else the most rows' levels; a warning names what was folded and any
    listed level the data doesn't hold."""
    by_rows = np.argsort(-np.bincount(codes, minlength=len(uniques)), kind="stable")
    if keep_levels is None:
        candidates = by_rows
    else:
        listed = pd.Index(uniques).get_indexer(keep_levels)
        missing = [name for name, found in zip(keep_levels, listed) if found < 0]
        if missing:
            warnings.append(f"The levels to keep include {joined_as_list(missing)}, which the "
                            "data doesn't hold.")
        candidates = listed[listed >= 0]
    fits = len(uniques) <= LEVELS_SHOWN and len(candidates) == len(uniques)
    kept = candidates[:LEVELS_SHOWN] if fits else candidates[:LEVELS_KEPT]
    is_kept = np.zeros(len(uniques), dtype=bool)
    is_kept[kept] = True
    folded = uniques[by_rows[~is_kept[by_rows]]].tolist()
    place_of = np.full(len(uniques), len(kept))
    place_of[kept] = np.arange(len(kept))
    names = [uniques[place] for place in kept]
    if folded:
        names.append(OTHER_LEVEL)
        reason = (f"since at most {LEVELS_SHOWN} levels are shown" if keep_levels is None else
                  f"since only the levels to keep are shown, at most {LEVELS_KEPT} by name")
        warnings.append(f"{count_of(len(folded), 'level')} folded into \"{OTHER_LEVEL}\", "
                        f"{reason}: {joined_as_list([str(name) for name in folded])}. "
                        f"\"{OTHER_LEVEL}\" mixes levels, so it counts in the comparison "
                        "but is never named best, the level the others are compared with, or "
                        "the most consistent: a name there would be meaningless.")
    return names, place_of[codes], folded


def _mcb_intervals(samples: list[np.ndarray], estimates: np.ndarray, reference: int,
                   better: str | None, level: float) -> tuple[np.ndarray, np.ndarray]:
    """Each level's interval for its estimate less the reference's, at the confidence `level`,
    the reference's own being 0 to 0. With a `better` direction this is Hsu's MCB: scipy's
    one-sided Dunnett critical value, with the best level as the control, set on both sides of
    each difference, so a level whose interval reaches 0 could be the best. The rule is Hsu's
    exactly only where the levels have equal rows: with unequal rows, his critical value differs
    from level to level, and this takes the one with the best level as the control. With none,
    it is the two-sided Dunnett interval against the reference."""
    low, high = np.zeros(len(samples)), np.zeros(len(samples))
    others = [place for place in range(len(samples)) if place != reference]
    if not others:
        return low, high
    alternative = {"higher": "less", "lower": "greater", None: "two-sided"}[better]
    dunnett_low, dunnett_high = _dunnett_intervals(samples, others, reference, alternative,
                                                   level)
    difference = estimates[others] - estimates[reference]
    if better == "higher":
        low[others], high[others] = 2 * difference - dunnett_high, dunnett_high
    elif better == "lower":
        low[others], high[others] = dunnett_low, 2 * difference - dunnett_low
    else:
        low[others], high[others] = dunnett_low, dunnett_high
    return low, high


def _dunnett_intervals(samples: list[np.ndarray], others: list[int], control: int,
                       alternative: str, level: float) -> tuple[np.ndarray, np.ndarray]:
    """scipy's Dunnett intervals at the confidence `level` for each of `others` less
    `control`, its random points seeded; a one-sided interval's open end is infinite.
    scipy 1.15 renamed the seed's keyword `random_state` to `rng`; the minimum, 1.14, takes
    only `random_state`."""
    arguments = [samples[place] for place in others]
    try:
        result = stats.dunnett(*arguments, control=samples[control], alternative=alternative,
                               rng=DUNNETT_SEED)
    except TypeError:
        result = stats.dunnett(*arguments, control=samples[control], alternative=alternative,
                               random_state=DUNNETT_SEED)
    interval = result.confidence_interval(level)
    return interval.low, interval.high


def _spreads(samples: list[np.ndarray], period_samples: list[np.ndarray] | None,
             is_rate: bool, level: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Each level's spread with its interval at the confidence `level`: the standard deviation
    of its rows, or, with `period_samples` (each level's rows' periods), of its means across
    the periods it has rows in. A rate's spread is read only across periods; a spread with
    fewer than two rows or periods is NaN."""
    count = len(samples)
    spread, degrees = np.full(count, np.nan), np.zeros(count)
    if is_rate and period_samples is None:
        return spread, spread.copy(), spread.copy()
    for place, sample in enumerate(samples):
        if period_samples is None:
            points = sample
        else:
            has_period = period_samples[place] >= 0
            in_level = period_samples[place][has_period]
            rows_in = np.bincount(in_level)
            had = rows_in > 0
            points = np.bincount(in_level, weights=sample[has_period])[had] / rows_in[had]
        if points.size > 1:
            spread[place], degrees[place] = points.std(ddof=1), points.size - 1
    tail = (1 - level) / 2
    with np.errstate(invalid="ignore", divide="ignore"):
        low = spread * np.sqrt(degrees / stats.chi2.ppf(1 - tail, degrees))
        high = spread * np.sqrt(degrees / stats.chi2.ppf(tail, degrees))
    return spread, low, high


def _overall_p(samples: list[np.ndarray], is_rate: bool) -> float:
    """The p-value of one test of whether the levels differ at all: the chi-square test of the
    levels' yes and no counts for a rate, one-way ANOVA for a number; NaN with one level."""
    if len(samples) < 2:
        return float("nan")
    if not is_rate:
        return float(stats.f_oneway(*samples).pvalue)
    yes = np.array([sample.sum() for sample in samples])
    counts = np.column_stack([yes, [sample.size for sample in samples] - yes])
    if (counts.sum(axis=0) == 0).any():
        return 1.0
    return float(stats.chi2_contingency(counts).pvalue)
