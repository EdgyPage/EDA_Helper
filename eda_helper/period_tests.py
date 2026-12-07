"""Testing the Periods that `period_search` finds, honestly: a test on the same weeks that found
the Periods would see differences the search itself put there, so each test here measures on
time the search didn't choose from, or re-runs the search on shuffled time.

- `timeline_test` is the block permutation test: it shuffles the weeks in blocks, re-runs the
  whole search on each shuffle, and keeps the Periods found only when shuffled weeks rarely show
  Periods as clear. It is the gate that makes a dataset one Period by default: the search finds
  3 to 6 Periods even in data with none, and this test sends those back to one Period about
  as often as the run's confidence level says (19 times in 20 at 95%). Its 199 shuffles
  can't give a p-value below 1 in 200, so above 99.5% it keeps no Period, whatever the data,
  and its sentence says so (as every test's here does when its shuffles can't reach the
  level).
- `recurring_test` tests recurring Periods on a held-out year: with three or more full years,
  the Periods are found on all but the last, their boundaries frozen, and tested on the last.
  With two years a recurring Period is "seen in both years, not tested on a held-out year",
  exploratory only, never a primary finding.
- `day_groups_test` finds day-of-week groups on the earlier half of the weeks and tests them on
  the later half.
- `in_sample_effects` measures each Predictor's change between neighbouring Periods, with a
  block-bootstrap interval, labelled optimistic, since the same weeks found the Periods.
- `targets_by_period` shows each Target's distribution in each Period, read only now, after the
  Periods were found, so no Target shaped them.

How clear Periods (or day groups) are is the share of one Period's cost they take off
(`period_search.cost_of_groups`): how much less the weeks' mean distance to the weeks of their
own Period is than to all the weeks. Each
permutation p-value is (1 + the shuffles at least as clear) / (1 + the shuffles), so it is never
zero, and the Periods are kept when it is at most 1 minus the run's confidence level (1 in 20 at
95%). Each method's Statistics guide entry names its sources.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from . import period_search
from .cache import exact_quantiles
from .effect_sizes import Effect
from .intervals import (benjamini_hochberg_adjusted, block_bootstrap_interval,
                        block_length_of, level_text, resamples_of,
                        significance_level_of)
from .period_search import (DAY_NAMES, DayGroups, RecurringPeriods, TimelinePeriods, TimeTable,
                            cost_of_groups, iso_years_and_weeks, mondays_of, weekday_of)
from .refusals import refuse
from .text import number_text, p_value_text, percent_text
from .suite_transforms import is_number_dtype
from .wording import count_of, joined_as_list, recurring_period_sentence

# How many shuffles each permutation test draws. The Periods (or groups) found are kept at a
# p-value of at most 1 minus the run's confidence level (`intervals.significance_level_of`).
PERMUTATIONS = 199
# The fewest values `intervals.block_length_of` chooses a block length from (it refuses fewer):
# a Predictor with fewer weeks of values is left out of the choice, and a Period shorter than
# this has no interval.
FEWEST_FOR_A_BLOCK_LENGTH = 10
# The fewest weeks day-of-week groups are tested on: 2 to find them, 2 to test them.
FEWEST_WEEKS_FOR_DAY_GROUPS = 4
# How each effect between Periods was measured, as the Report states it beside the effect.
IN_SAMPLE = ("in-sample: the same data found the Periods and measured this, so it is "
             "optimistic: likely further from zero, and its interval narrower, than on new "
             "data")
HELD_OUT = ("held out: measured on a year the Periods were not found on, so the search's "
            "choice of boundaries doesn't make it optimistic")
# The quantiles shown for a Target that is a measure, in each Period.
TARGET_QUANTILES = (0.05, 0.25, 0.5, 0.75, 0.95)
# Each grain's word for "once a week" or "once a day".
EVERY_STEP = {"week": "weekly", "day": "daily"}


@dataclass(frozen=True, kw_only=True)
class TimelineTest:
    """The block permutation test of the Periods along the timeline. `found_count` is the
    search's count, and `count` the count kept: the same when `kept`, otherwise 1.
    `share_removed` is how clear the Periods are, the share of one Period's cost they take off
    (how much less the weeks' mean distance to the weeks of their own Period is than to all
    the weeks); `shuffled_shares` the same for each shuffle, its whole search re-run.
    `p_value` is (1 + the shuffles at least as clear) / (1 + `permutations`). With one Period
    found there is nothing to test, and with too few weeks to choose `block_length` nothing
    can be tested: then no shuffle is drawn, and `p_value` and `block_length` are None.
    `sentence` says it in words."""

    found_count: int
    count: int
    kept: bool
    share_removed: float
    shuffled_shares: np.ndarray
    p_value: float | None
    block_length: int | None
    permutations: int
    seed: int
    sentence: str


@dataclass(frozen=True, kw_only=True)
class PeriodEffect:
    """How one Predictor changed from Period `earlier` to the next, Period `later` (numbered
    from 1): `effect` holds the estimate in the Predictor's own units, later less earlier, its
    interval at the run's confidence level and how it was made; `weeks_or_days` the steps of the
    two Periods the effect and its interval were measured on (its rows are `effect.n`). `label`
    is `IN_SAMPLE` or `HELD_OUT`. A held-out effect has its permutation p-value and that p-value
    after the Benjamini-Hochberg adjustment across every Predictor and pair; an in-sample one
    has neither, since the same data chose the Periods."""

    predictor: str
    earlier: int
    later: int
    effect: Effect
    weeks_or_days: int
    label: str
    p_value: float | None
    adjusted_p_value: float | None


@dataclass(frozen=True, kw_only=True)
class RecurringTest:
    """Recurring Periods and their test. `years` are the full years; with three or more,
    `recurring` holds the Periods found on `found_on`, every year but the last, and they are
    tested on `held_out_year`, `tested` True: they are `proposed` only when their boundaries
    part that year's weeks more clearly than shuffled weeks do (`p_value` at most 1 minus the
    run's confidence level) and that year's own search, at the same count, puts each boundary
    (`held_out_first_weeks`) within 2 weeks of theirs. With two years, `recurring` is the search
    over both, never tested, and a Period proposed is `exploratory_only`: never a primary
    finding. `share_removed`, `p_value` and `block_length` are the held-out year's, as
    `TimelineTest`'s, and `effects` its effects. `sentences` say it in words."""

    years: list[int]
    found_on: list[int]
    held_out_year: int | None
    recurring: RecurringPeriods
    tested: bool
    proposed: bool
    exploratory_only: bool
    held_out_first_weeks: list[int]
    share_removed: float | None
    p_value: float | None
    block_length: int | None
    permutations: int
    seed: int
    effects: list[PeriodEffect]
    sentences: list[str]


@dataclass(frozen=True, kw_only=True)
class DayGroupsTest:
    """Day-of-week groups found on the earlier `earlier_weeks` weeks (`found`) and tested on
    the later `later_weeks`. `tested` is False when the earlier weeks found one group. The
    groups `hold` when they part the later weeks' days more clearly than shuffling which day is
    which within each week does (`p_value` at most 1 minus the run's confidence level,
    `share_removed` how clearly) and the later weeks' own grouping, `later_groups`, is the same.
    `sentence` says it in words."""

    found: DayGroups
    earlier_weeks: int
    later_weeks: int
    tested: bool
    holds: bool
    later_groups: list[list[str]]
    share_removed: float | None
    p_value: float | None
    permutations: int
    seed: int
    sentence: str


@dataclass(frozen=True, kw_only=True)
class TargetInPeriod:
    """One Target's distribution in one Period: its `rows` with a value, and its `quantiles`
    (at `TARGET_QUANTILES`) for a measure, or each level's `shares` for a category."""

    period: str
    rows: int
    quantiles: dict[float, float] | None
    shares: dict[str, float] | None


@dataclass(frozen=True, kw_only=True)
class _StepSeries:
    """One Predictor's value in each step of a time table: a measure's step medians, or a
    category level's step shares, with what the values are ("medians", "shares of south")."""

    predictor: str
    what: str
    values: np.ndarray


@dataclass(frozen=True, kw_only=True)
class _Shuffles:
    """One permutation test's numbers: how clear the Periods (or groups) are, `observed`, the
    same for each shuffle, `shuffled`, and the seed of the shuffles."""

    observed: float
    shuffled: np.ndarray
    seed: int


def timeline_test(table: TimeTable, found: TimelinePeriods, seed: int, level: float,
                  permutations: int = PERMUTATIONS) -> TimelineTest:
    """The block permutation test of the Periods `period_search.timeline_periods` found in
    `table`: the weeks are shuffled in blocks, the whole search re-run on each shuffle (each
    count of Periods and the bend that picks how many), and the found Periods kept only when the
    p-value is at most 1 minus the confidence `level` (1 in 20 at 0.95). Otherwise the data are
    one Period, as they are when the search found one Period, or when no Predictor has 10 weeks
    of values to choose the block length from. The block length is the longest
    `intervals.block_length_of` gives the Predictors' weekly values."""
    untested = TimelineTest(found_count=found.count, count=1, kept=False, share_removed=0.0,
                            shuffled_shares=np.empty(0), p_value=None, block_length=None,
                            permutations=permutations, seed=seed, sentence="")
    length = _block_length_of(table)
    if found.count == 1:
        return replace(untested, sentence=("The search found one Period, so there is nothing "
                                           "to test: the data are one Period."))
    if length is None:
        return replace(untested, sentence=_too_short_sentence(table, found.count))
    shortest = period_search.shortest_steps(table.grain)
    rng = np.random.default_rng(seed)
    shuffled = np.empty(permutations)
    for draw in range(permutations):
        order = _block_permutation(len(found.distances), length, rng)
        by_count = period_search.best_periods_by_count(found.distances[np.ix_(order, order)],
                                                       shortest, period_search.MOST_PERIODS)
        costs = {count: cost for count, (cost, _) in by_count.items()}
        shuffled[draw] = _share_removed(costs, period_search.elbow_and_runner_up(costs)[0])
    shuffles = _Shuffles(observed=_share_removed(found.costs, found.count), shuffled=shuffled,
                         seed=seed)
    p_value = _p_value_of(shuffles)
    kept = _is_rare(shuffles, level)
    count = 1
    if kept:
        count = found.count
    return replace(
        untested, count=count, kept=kept, share_removed=shuffles.observed,
        shuffled_shares=shuffled, p_value=p_value, block_length=length,
        sentence=_timeline_sentence(table.grain, found.count, kept, shuffles, length, level))


def _block_length_of(table: TimeTable) -> int | None:
    """The block length for shuffling `table`'s steps: the longest `block_length_of` gives any
    Predictor's step values, its steps with no value left out, over the Predictors with at
    least 10 steps of values; None when none has."""
    lengths = []
    for series in _step_series_of(table):
        values = _finite(series.values)
        if len(values) >= FEWEST_FOR_A_BLOCK_LENGTH:
            lengths.append(block_length_of(values))
    if not lengths:
        return None
    return max(lengths)


def _too_short_sentence(table: TimeTable, found_count: int) -> str:
    """Why Periods found in `table` can't be tested: too few steps to choose a block length."""
    steps = len(table.starts)
    return (f"The {count_of(found_count, 'Period')} found can't be tested: shuffling in blocks "
            f"needs at least {number_text(FEWEST_FOR_A_BLOCK_LENGTH)} {table.grain}s of a "
            f"Predictor to choose the blocks' length from, and this data has "
            f"{number_text(steps)}. So "
            "the data are taken as one Period.")


def _share_removed(costs: dict[int, float], count: int) -> float:
    """The share of one Period's cost, `costs[1]`, that `count` Periods take off: how much
    less the steps' mean distance to the steps of their own Period is than to all the steps.
    0 when one Period's cost is 0 (every step alike)."""
    if costs[1] == 0:
        return 0.0
    return 1 - costs[count] / costs[1]


def _p_value_of(shuffles: _Shuffles) -> float:
    """The permutation p-value: (1 + the shuffles at least as clear as the data) / (1 + the
    shuffles), never zero (Phipson and Smyth 2010)."""
    as_clear = int(np.sum(shuffles.shuffled >= shuffles.observed))
    return (1 + as_clear) / (1 + len(shuffles.shuffled))


def _is_rare(shuffles: _Shuffles, level: float) -> bool:
    """Whether shuffled data rarely show a result as clear as the data's: the permutation
    p-value at most 1 minus the confidence `level`, the bar every test here keeps a result
    by."""
    return _p_value_of(shuffles) <= significance_level_of(level)


def _not_rare_text(shuffles: _Shuffles, level: float, cannot_be: str, then: str) -> str:
    """The end of a test's sentence when what it found isn't kept: why, then `then`, what
    follows. Either the shuffles did as well as the data more often than the confidence
    `level` allows, or there are too few of them to show anything as rare as it asks (a
    p-value is never below 1 in 1 more than the shuffles), which `cannot_be` names, such as
    "no Period can be kept", with the highest level the shuffles can test."""
    count = len(shuffles.shuffled)
    rarest = 1 / (1 + count)
    if rarest <= significance_level_of(level):
        return f"more often than {one_in_text(level)}, so {then}"
    return (f"but {number_text(count)} shuffles can't show anything rarer than 1 in "
            f"{number_text(count + 1)}, so at the run's {level_text(level)} confidence level "
            f"{cannot_be}, however clear: set the Objective's confidence to "
            f"{percent_text(1 - rarest, round_down=True)} or less to test them. "
            f"{then[0].upper()}{then[1:]}")


def _block_permutation(size: int, length: int, rng: np.random.Generator) -> np.ndarray:
    """The steps 0 to `size` - 1 shuffled in blocks: shifted round, as on a circle, by a random
    number of steps fewer than `length`, cut into blocks of `length` neighbouring steps (the
    last may be shorter), and the blocks put in a random order. Steps within a block stay
    together, so a shuffle keeps how alike neighbouring steps are."""
    turned = np.roll(np.arange(size), -int(rng.integers(0, length)))
    blocks = [turned[start:start + length] for start in range(0, size, length)]
    return np.concatenate([blocks[block] for block in rng.permutation(len(blocks))])


def _shuffles_text(shuffles: _Shuffles, shuffled_how: str) -> str:
    """How many of the shuffles, shuffled as `shuffled_how` says, were as clear as the data,
    their median, the p-value and the seed, for a test's sentence."""
    as_clear = int(np.sum(shuffles.shuffled >= shuffles.observed))
    median = exact_quantiles(shuffles.shuffled, [0.5])[0]
    return (f"{number_text(as_clear)} of {number_text(len(shuffles.shuffled))} "
            f"{shuffled_how} did as well (the shuffles' median: "
            f"{percent_text(median)} less; "
            f"{p_value_text(_p_value_of(shuffles))}, seed {shuffles.seed})")


def _closer_text(share: float, step: str, group: str, steps_compared: str) -> str:
    """How clear Periods (or groups) are, in words: how much less the `step`s' mean distance
    to the `step`s of their own `group` is than to all of `steps_compared`, which is the share
    of one Period's cost they take off."""
    return (f"the {step}s' mean distance to the {step}s of their own {group} is "
            f"{percent_text(share)} less than to all {steps_compared} (distance: "
            "how differently their Predictors are distributed)")


def one_in_text(level: float) -> str:
    """1 minus the confidence `level` as a chance in words: "1 in 20" at 0.95."""
    return f"1 in {number_text(round(1 / significance_level_of(level), 1))}"


def _blocks_text(length: int, grain: str) -> str:
    """The blocks a test shuffles in, and why their length is what it is."""
    return (f"blocks of {count_of(length, grain)} (how long neighbouring {grain}s stay alike "
            "in these rows, so the length can differ from one search or Segment to another)")


def _timeline_sentence(grain: str, found_count: int, kept: bool, shuffles: _Shuffles,
                       length: int, level: float) -> str:
    """What `timeline_test` found, judged at confidence `level`, in words."""
    periods = count_of(found_count, "Period")
    closer = _closer_text(shuffles.observed, grain, "Period", f"the {grain}s")
    shown = (f"With the {periods} found, {closer}. Shuffled in {_blocks_text(length, grain)} "
             f"and searched again, {_shuffles_text(shuffles, 'shuffles')}")
    if kept:
        return f"{shown}, so the {periods} are kept."
    return f"{shown}, " + _not_rare_text(
        shuffles, level, "no Period can be kept",
        f"the data are taken as one Period, and the {periods} found are not kept.")


def _step_series_of(table: TimeTable) -> list[_StepSeries]:
    """Each Predictor's value in each step of `table`, in the Predictors' order: a measure's
    medians, in its own units; a category's share of each level, but of a two-level category
    (a yes/no among them) only its second level's, since the first's is its mirror."""
    series = []
    for name in table.predictors:
        if name in table.medians:
            series.append(_StepSeries(predictor=name, what="medians",
                                      values=table.medians[name]))
            continue
        levels = table.levels[name]
        shown = range(len(levels))
        if len(levels) == 2:
            shown = [1]
        series += [_StepSeries(predictor=name, what=f"shares of {levels[level]}",
                               values=table.shares[name][:, level])
                   for level in shown]
    return series


def recurring_test(table: TimeTable, seed: int, level: float,
                   permutations: int = PERMUTATIONS) -> RecurringTest:
    """Recurring Periods in the weekly `table`, tested on a held-out year: with three or more
    full years, found by `period_search.recurring_periods` on every year but the last, their
    ISO-week boundaries frozen, and tested on the last year, by shuffling its weeks in blocks
    and by that year's own search at the same count. With two years, the Periods the search
    sees in both are proposed as "seen in both years, not tested on a held-out year",
    exploratory only. Each Predictor's change between neighbouring Periods on the held-out
    year has a permutation p-value, adjusted across them by Benjamini-Hochberg. Each is judged
    at confidence `level`, and each change's interval is at it."""
    over_every_year = period_search.recurring_periods(table)
    years = over_every_year.years
    if len(years) < 3:
        return _untested_recurring(over_every_year, seed, permutations)
    found_on, held_out_year = years[:-1], years[-1]
    step_years, step_weeks = iso_years_and_weeks(table.starts.astype(np.int64))
    found = period_search.recurring_periods(_table_of(table, np.isin(step_years, found_on)))
    untested = RecurringTest(
        years=years, found_on=found_on, held_out_year=held_out_year, recurring=found,
        tested=False, proposed=False, exploratory_only=False, held_out_first_weeks=[],
        share_removed=None, p_value=None, block_length=None, permutations=permutations,
        seed=seed, effects=[], sentences=[f"No recurring Period is proposed. {found.note}"])
    in_held_out = step_years == held_out_year
    held_out = _table_of(table, in_held_out)
    length = _block_length_of(held_out)
    if not found.proposed or length is None:
        return untested
    codes = period_search.recurring_period_column(pd.Series(held_out.starts),
                                                  found).cat.codes.to_numpy()
    distances = period_search.distances_of(held_out)
    rng = np.random.default_rng(seed)
    shuffles = _frozen_cut_shuffles(distances, codes, length, rng, permutations, seed)
    count = len(found.first_weeks)
    own = period_search.best_periods_by_count(distances, period_search.SHORTEST_WEEKS, count)
    own_weeks = [int(week) for week in step_weeks[in_held_out][own[count][1]]]
    apart = int(np.max(np.abs(np.array(own_weeks) - np.array(found.first_weeks))))
    holds = (_is_rare(shuffles, level)
             and apart <= period_search.RECURRING_WEEKS_APART)
    periods = [np.flatnonzero(codes == code) for code in range(count)]
    tested = replace(
        untested, tested=True, proposed=holds, held_out_first_weeks=own_weeks,
        share_removed=shuffles.observed, p_value=_p_value_of(shuffles), block_length=length,
        effects=_held_out_effects(held_out, periods, seed, level, length, rng,
                                  permutations))
    return replace(tested, sentences=[_held_out_year_sentence(tested, found.first_weeks,
                                                              shuffles, length, level)])


def _untested_recurring(recurring: RecurringPeriods, seed: int,
                        permutations: int) -> RecurringTest:
    """Recurring Periods with fewer than three full years, so no year is left to test them
    on: each Period seen in both of two years, in the fixed sentence, or why none is
    proposed."""
    sentences = [f"No recurring Period is proposed. {recurring.note}"]
    if recurring.proposed:
        sentences = [recurring_period_sentence(weeks)
                     for weeks in _weeks_of(recurring.first_weeks)]
    return RecurringTest(years=recurring.years, found_on=recurring.years, held_out_year=None,
                         recurring=recurring, tested=False, proposed=recurring.proposed,
                         exploratory_only=recurring.proposed, held_out_first_weeks=[],
                         share_removed=None, p_value=None, block_length=None,
                         permutations=permutations, seed=seed, effects=[],
                         sentences=sentences)


def _weeks_of(first_weeks: list[int]) -> list[str]:
    """Each recurring Period's ISO weeks in words, from its first week to the week before the
    next Period's, the last to the year's end: "weeks 13 to 30"."""
    lasts = [str(week - 1) for week in first_weeks[1:]] + ["the year's end"]
    return [f"weeks {first} to {last}" for first, last in zip(first_weeks, lasts, strict=True)]


def _table_of(table: TimeTable, kept: np.ndarray) -> TimeTable:
    """`table` with only the steps `kept` (a mask), in their order."""
    return replace(
        table, starts=table.starts[kept], rows=table.rows[kept], dropped=[],
        quantiles={name: values[kept] for name, values in table.quantiles.items()},
        medians={name: values[kept] for name, values in table.medians.items()},
        shares={name: values[kept] for name, values in table.shares.items()})


def _frozen_cut_shuffles(distances: np.ndarray, codes: np.ndarray, length: int,
                         rng: np.random.Generator, permutations: int, seed: int) -> _Shuffles:
    """How clearly the frozen Periods `codes` (each step's Period) part the steps of
    `distances`, and how clearly they part each of `permutations` block shuffles of the steps,
    the Periods left where they are."""
    shuffled = np.empty(permutations)
    for draw in range(permutations):
        order = _block_permutation(len(distances), length, rng)
        shuffled[draw] = _share_removed_by_codes(distances[np.ix_(order, order)], codes)
    return _Shuffles(observed=_share_removed_by_codes(distances, codes), shuffled=shuffled,
                     seed=seed)


def _share_removed_by_codes(distances: np.ndarray, codes: np.ndarray) -> float:
    """The share of one group's cost that the groups `codes` take off the steps (or days) of
    `distances`, each cost `period_search.cost_of_groups`; 0 when one group's cost is 0."""
    whole = cost_of_groups(distances, [np.arange(len(distances))])
    if whole == 0:
        return 0.0
    groups = [np.flatnonzero(codes == code) for code in np.unique(codes)]
    return 1 - cost_of_groups(distances, groups) / whole


def _held_out_year_sentence(test: RecurringTest, first_weeks: list[int], shuffles: _Shuffles,
                            length: int, level: float) -> str:
    """What the held-out year's test found, judged at confidence `level`, in words."""
    year = test.held_out_year
    years = joined_as_list([str(found_year) for found_year in test.found_on])
    periods = count_of(len(first_weeks), "recurring Period")
    shuffled_how = f"shuffles of {year}'s weeks in {_blocks_text(length, 'week')}"
    closer = _closer_text(shuffles.observed, "week", "Period", f"of {year}'s weeks")
    shown = f"there, {closer}, and {_shuffles_text(shuffles, shuffled_how)}"
    if test.proposed:
        return (f"Found on {years}, the {periods} held on {year}, a year they were not found "
                f"on: {shown}, and {year}'s own search put each boundary within "
                f"{number_text(period_search.RECURRING_WEEKS_APART)} weeks of theirs.")
    opening = (f"Found on {years}, the {periods} did not hold on {year}, a year they were not "
               f"found on")
    if not _is_rare(shuffles, level):
        return f"{opening}: {shown}, " + _not_rare_text(
            shuffles, level, "no recurring Period can be proposed",
            "no recurring Period is proposed.")
    return (f"{opening}: {shown}, but {year}'s own search put its boundaries at weeks "
            f"{joined_as_list([str(week) for week in test.held_out_first_weeks])}, more "
            f"than {number_text(period_search.RECURRING_WEEKS_APART)} weeks from theirs (weeks "
            f"{joined_as_list([str(week) for week in first_weeks])}), so no recurring Period "
            f"is proposed.")


def _held_out_effects(held_out: TimeTable, periods: list[np.ndarray], seed: int, level: float,
                      length: int, rng: np.random.Generator,
                      permutations: int) -> list[PeriodEffect]:
    """Each Predictor's change between neighbouring Periods on the held-out year, each with a
    p-value from shuffling the two Periods' weeks in blocks of `length`, and those p-values
    adjusted across every Predictor and pair by Benjamini-Hochberg; each interval at
    confidence `level`."""

    def p_value_of(first: np.ndarray, second: np.ndarray) -> float:
        """The p-value of one Predictor's change between two neighbouring Periods."""
        return _pair_p_value(first, second, length, rng, permutations)

    effects = _effects_between(held_out, periods, seed, level, HELD_OUT, p_value_of)
    adjusted = benjamini_hochberg_adjusted([effect.p_value for effect in effects])
    return [replace(effect, adjusted_p_value=adjusted_p_value)
            for effect, adjusted_p_value in zip(effects, adjusted, strict=True)]


def _pair_p_value(first: np.ndarray, second: np.ndarray, length: int,
                  rng: np.random.Generator, permutations: int) -> float:
    """The p-value of two neighbouring Periods' values differing in median: their steps, end
    to end, shuffled in blocks of `length` and split again at the same place, (1 + the
    shuffles whose medians differ at least as much) / (1 + `permutations`)."""
    together = np.concatenate([first, second])
    shuffled = np.empty(permutations)
    for draw in range(permutations):
        order = _block_permutation(len(together), min(length, len(together)), rng)
        shuffled[draw] = abs(_median_difference([together[order][:len(first)],
                                                 together[order][len(first):]]))
    observed = abs(_median_difference([first, second]))
    return _p_value_of(_Shuffles(observed=observed, shuffled=shuffled, seed=0))


def _median_difference(groups: list[np.ndarray]) -> float:
    """The second group's median less the first's: a list of two groups, as
    `intervals.block_bootstrap_interval` hands its statistic."""
    first, second = groups
    return exact_quantiles(second, [0.5])[0] - exact_quantiles(first, [0.5])[0]


def _finite(values: np.ndarray) -> np.ndarray:
    """`values` without the missing ones (a step with no value of the Predictor)."""
    return values[np.isfinite(values)]


def in_sample_effects(table: TimeTable, starts: list[int], seed: int,
                      level: float) -> list[PeriodEffect]:
    """Each Predictor's change between neighbouring Periods of `table`, the Periods beginning
    at the steps `starts` (as `TimelinePeriods.starts` holds them): later less earlier, in the
    Predictor's own units (the median of a measure's weekly medians, or of a category level's
    weekly shares), with a block-bootstrap interval at confidence `level` resampling each
    Period's weeks within it.
    The same weeks found the Periods, so each is labelled `IN_SAMPLE`, optimistic, and carries
    no p-value. A Period under 10 weeks has no interval."""
    ends = list(starts[1:]) + [len(table.starts)]
    periods = [np.arange(start, end) for start, end in zip(starts, ends, strict=True)]
    return _effects_between(table, periods, seed, level, IN_SAMPLE, None)


def _effects_between(table: TimeTable, periods: list[np.ndarray], seed: int, level: float,
                     label: str, p_value_of: Callable[[np.ndarray, np.ndarray], float] | None
                     ) -> list[PeriodEffect]:
    """Each Predictor's change from each Period in `periods` (each its steps of `table`) to the
    next, Predictor by Predictor, labelled `label`, each with its p-value from `p_value_of`
    when given, and its interval at confidence `level`."""
    effects = []
    for series in _step_series_of(table):
        for earlier in range(len(periods) - 1):
            steps = np.concatenate([periods[earlier], periods[earlier + 1]])
            groups = [_finite(series.values[periods[earlier]]),
                      _finite(series.values[periods[earlier + 1]])]
            measure = f"difference in the median of the {EVERY_STEP[table.grain]} {series.what}"
            effect = _effect_of(measure, groups, int(table.rows[steps].sum()), table.grain,
                                seed, level)
            p_value = None
            if p_value_of is not None:
                p_value = p_value_of(groups[0], groups[1])
            effects.append(PeriodEffect(predictor=series.predictor, earlier=earlier + 1,
                                        later=earlier + 2, effect=effect,
                                        weeks_or_days=len(steps), label=label, p_value=p_value,
                                        adjusted_p_value=None))
    return effects


def _effect_of(measure: str, groups: list[np.ndarray], rows: int, grain: str, seed: int,
               level: float) -> Effect:
    """The difference in medians between the two `groups` of step values, with its
    block-bootstrap interval at confidence `level`, or none when a group is too short to
    choose a block length."""
    estimate = _median_difference(groups)
    if min(len(group) for group in groups) < FEWEST_FOR_A_BLOCK_LENGTH:
        return Effect(measure=measure, estimate=estimate, interval=(np.nan, np.nan),
                      interval_method=(
                          "no interval: a Period under "
                          f"{number_text(FEWEST_FOR_A_BLOCK_LENGTH)} {grain}s is too short to "
                          "choose a block length from"),
                      standardized=False, n=rows)
    low, high, length = block_bootstrap_interval(groups, _median_difference, seed, level)
    earlier, later = [len(group) for group in groups]
    method = (f"block bootstrap of {number_text(earlier)} and {count_of(later, grain)} "
              f"(each Period resampled within itself), blocks of {count_of(length, grain)}, "
              f"{number_text(resamples_of(level))} resamples, seed {seed}")
    return Effect(measure=measure, estimate=estimate, interval=(low, high),
                  interval_method=method, standardized=False, n=rows)


def day_groups_test(table: TimeTable, seed: int, level: float,
                    permutations: int = PERMUTATIONS) -> DayGroupsTest:
    """Day-of-week groups tested on held-out weeks: found by
    `period_search.day_of_week_groups` on the earlier half of the day-grain `table`'s weeks
    (with the odd week, if their number is odd), then tested on the later half: they hold when
    the p-value from shuffling which day is which within each later week is at most 1 minus the
    confidence `level` (1 in 20 at 0.95), and the later weeks' own grouping is the same.
    Refused below 4 weeks."""
    if table.grain != "day":
        refuse("Day-of-week groups are tested day by day; run the search at day grain.")
    mondays = mondays_of(table.starts.astype(np.int64))
    weeks = np.unique(mondays)
    if len(weeks) < FEWEST_WEEKS_FOR_DAY_GROUPS:
        refuse(f"Day-of-week groups are found on some weeks and tested on others, so they need "
               f"at least {number_text(FEWEST_WEEKS_FOR_DAY_GROUPS)} weeks with rows; this "
               f"data has {number_text(len(weeks))}.")
    earlier_weeks = (len(weeks) + 1) // 2
    earlier = np.isin(mondays, weeks[:earlier_weeks])
    found = period_search.day_of_week_groups(_table_of(table, earlier))
    untested = DayGroupsTest(
        found=found, earlier_weeks=earlier_weeks, later_weeks=len(weeks) - earlier_weeks,
        tested=False, holds=False, later_groups=[], share_removed=None, p_value=None,
        permutations=permutations, seed=seed,
        sentence=(f"The earlier {count_of(earlier_weeks, 'week')} show every day of the week "
                  f"alike, so there is one group and nothing to test."))
    if found.count == 1:
        return untested
    later = _table_of(table, ~earlier)
    shuffles = _day_shuffles(later, found.groups, seed, permutations)
    later_groups = period_search.day_of_week_groups(later).groups
    holds = (_is_rare(shuffles, level)
             and later_groups == found.groups)
    tested = replace(untested, tested=True, holds=holds, later_groups=later_groups,
                     share_removed=shuffles.observed, p_value=_p_value_of(shuffles))
    return replace(tested, sentence=_day_groups_sentence(tested, shuffles, level))


def _day_shuffles(later: TimeTable, groups: list[list[str]], seed: int,
                  permutations: int) -> _Shuffles:
    """How clearly `groups` part the days of the day-grain `later` weeks, and how clearly they
    part them in each of `permutations` shuffles of which day is which within each week."""
    positions = _positions_by_week(later)
    days = []
    group_of_day = []
    for number, group in enumerate(groups):
        days += [DAY_NAMES.index(day) for day in group]
        group_of_day += [number] * len(group)
    codes = np.array(group_of_day)
    distances = period_search.distances_of(later)
    rng = np.random.default_rng(seed)
    shuffled = np.empty(permutations)
    for draw in range(permutations):
        means = _day_pair_means(distances, _days_shuffled(positions, rng), days)
        shuffled[draw] = _share_removed_by_codes(means, codes)
    observed = _share_removed_by_codes(_day_pair_means(distances, positions, days), codes)
    return _Shuffles(observed=observed, shuffled=shuffled, seed=seed)


def _positions_by_week(table: TimeTable) -> np.ndarray:
    """Each week's day of the week (Monday first) as its position in the day-grain `table`,
    a row a week, -1 for a day with no rows."""
    day_numbers = table.starts.astype(np.int64)
    weekdays = weekday_of(day_numbers)
    weeks, week_of_step = np.unique(mondays_of(day_numbers), return_inverse=True)
    positions = np.full((len(weeks), period_search.DAYS_IN_WEEK), -1)
    positions[week_of_step, weekdays] = np.arange(len(day_numbers))
    return positions


def _day_pair_means(distances: np.ndarray, positions: np.ndarray, days: list[int]
                    ) -> np.ndarray:
    """How differently each two of `days` (0 for Monday) are distributed: the mean of their
    distance in `distances` over the weeks of `positions` that hold both. Refused when two
    share no week."""
    means = np.zeros((len(days), len(days)))
    for first, first_day in enumerate(days):
        for second, second_day in enumerate(days[:first]):
            both = (positions[:, first_day] >= 0) & (positions[:, second_day] >= 0)
            if not both.any():
                refuse(f"{DAY_NAMES[first_day]} and {DAY_NAMES[second_day]} share no week in "
                       f"the later half of the weeks, where the groups are tested.")
            pair = distances[positions[both, first_day], positions[both, second_day]]
            means[first, second] = means[second, first] = float(pair.mean())
    return means


def _days_shuffled(positions: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """`positions` with the days that have rows shuffled within each week: which day is
    which, at random, week by week."""
    shuffled = positions.copy()
    for week, row in enumerate(positions):
        present = np.flatnonzero(row >= 0)
        shuffled[week, present] = row[rng.permutation(present)]
    return shuffled


def _day_groups_sentence(test: DayGroupsTest, shuffles: _Shuffles, level: float) -> str:
    """What the held-out weeks' test of the day-of-week groups found, judged at confidence
    `level`, in words."""
    named = _groups_named(test.found.groups)
    earlier = count_of(test.earlier_weeks, "week")
    later = count_of(test.later_weeks, "week")
    closer = _closer_text(shuffles.observed, "day", "group", "the days")
    shown = (f"there, {closer}, and "
             f"{_shuffles_text(shuffles, 'shuffles of which day is which within each week')}")
    opening = f"Found on the earlier {earlier}, the day-of-week groups {named}"
    if test.holds:
        return (f"{opening} held on the later {later}: {shown}, and the later weeks' own "
                f"grouping is the same.")
    if not _is_rare(shuffles, level):
        return f"{opening} did not hold on the later {later}: {shown}, " + _not_rare_text(
            shuffles, level, "no day-of-week group can be proposed",
            "no day-of-week group is proposed.")
    return (f"{opening} did not hold on the later {later}: {shown}, but the later weeks' own "
            f"grouping is {_groups_named(test.later_groups)}, so no day-of-week group is "
            f"proposed.")


def _groups_named(groups: list[list[str]]) -> str:
    """Day-of-week groups in words: "Mon, Tue, Wed, Thu, Fri against Sat, Sun"."""
    return " against ".join(", ".join(group) for group in groups)


def targets_by_period(targets: Mapping[str, pd.Series], periods: pd.Series
                      ) -> dict[str, list[TargetInPeriod]]:
    """Each Target's distribution in each Period, read only now, after the Periods were found
    from the Predictors alone: `targets` by name, each a column row for row with `periods`, a
    Period column such as `period_search.timeline_period_column` writes. A measure's quantiles
    at `TARGET_QUANTILES`; a category's (or yes/no's) level shares; each Period in the column's
    order, "outside" among them."""
    if not isinstance(periods.dtype, pd.CategoricalDtype):
        refuse("Targets are shown per Period from a Period column, a categorical column such "
               "as the periods Workflow writes; this column isn't categorical.")
    codes = periods.cat.codes.to_numpy()
    shown = {}
    for name, target in targets.items():
        if len(target) != len(periods):
            refuse(f"{name} has {number_text(len(target))} rows and the Period column "
                   f"{number_text(len(periods))}, so they can't be read row for row.")
        shown[name] = [_target_in_period(str(period), target[codes == code])
                       for code, period in enumerate(periods.cat.categories)]
    return shown


def _target_in_period(period: str, target: pd.Series) -> TargetInPeriod:
    """One Target's distribution in one Period, from its rows there."""
    present = target.dropna()
    if is_number_dtype(target.dtype):
        quantiles = exact_quantiles(present.to_numpy(dtype=float), list(TARGET_QUANTILES))
        return TargetInPeriod(period=period, rows=len(present),
                              quantiles=dict(zip(TARGET_QUANTILES, quantiles, strict=True)),
                              shares=None)
    shares = {}
    if len(present) > 0:
        counts = present.astype(str).value_counts(sort=False)
        shares = {str(level): float(count / len(present)) for level, count in counts.items()}
    return TargetInPeriod(period=period, rows=len(present), quantiles=None, shares=shares)
