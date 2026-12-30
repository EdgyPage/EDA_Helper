"""The control charts table: one row per control chart the suite can draw, each with its
function, the column types it applies to and its tier, and a second table of the
run rules that read a chart.

A control chart follows a Target, or a Predictor the Run file names, through time, one point
per subgroup: the rows of one week, at the Period grain (a subgroup is the control charts'
word for the rows a point summarizes, never a Segment). Its centre line and limits come from
the data in hand only, never from a standard or a target value, and there are no spec limits.
A point beyond its limits is unusual against this process's own spread (`UNUSUAL`), a pointer
to look at that week, never a verdict on the work.

Every chart function takes the same three things: each row's value, each row's subgroup label
(such as the first day of its week; labels sort in time order, and rows may come in any order),
and the names of the run rules to read beyond rule 1, which always runs. Each returns a
`ControlChart` of one or two panels. The formulas are NIST's (NIST/SEMATECH e-Handbook of
Statistical Methods, sections 6.3.2.1, 6.3.2.2, 6.3.3.1 and 6.3.3.2), written with sigma, the
spread of one value, so that a subgroup of any size takes its own limits; with subgroups of one
size they are NIST's formulas exactly. The constants d2, d3 and c4 are computed here, not
copied from a table, and the tests hold them to the published ones.

`charts_for` says which charts a Target's type and its subgroups' sizes take.
`i_mr_chart_of_means` charts each subgroup's mean as one value on the I-MR chart instead, as
explore and periods chart every week of a measure in place of an X-bar chart: an X-bar
chart's limits come from the spread within the subgroups, over the square root
of their rows, so narrow with the hundreds of rows a week business data hold that most weeks
would fall beyond them, while the I-MR chart of the means takes its limits from the spread
between them.

A weekly chart knows which weeks are missing. The caller says how far apart two neighbours'
labels lie (`step`): the I-MR chart then takes a moving range only between neighbours, and no
run rule reads across a gap. `chart_of_weeks` says how many weeks a chart holds of those in its
span, and `missing_weeks_sentence` why the others are missing.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise

import numpy as np
import pandas as pd
from scipy import integrate, special

from .clean_dataset import CONFIRMATION, LEFT_OUT_COLUMN, VALIDATION
from .period_search import DAYS_IN_WEEK, mondays_of
from .records import LineageEntry
from .refusals import refuse
from .run_file import RUN_RULE_NAMES
from .suite_transforms import days_since_first_date, is_yes_no, numbers_of
from .text import number_text, percent_text
from .wording import count_of, joined_as_list

# How a point beyond its limits is worded, wherever a claim names one.
UNUSUAL = "unusual against this process's own spread"
# How many sigmas from the centre line a chart's limits sit (NIST 6.3.2).
LIMIT_SIGMAS = 3
# The largest subgroup the range measures spread well for; the X-bar and S chart takes larger
# ones. "The range approach is quite satisfactory for sample sizes up to around 10" (NIST
# 6.3.2.1).
LARGEST_RANGE_SUBGROUP = 10
# Shewhart wanted at least 25 subgroups before trusting a chart's limits (NIST 6.3.2); with
# fewer, the limits are provisional.
FEWEST_SUBGROUPS_FOR_FIRM_LIMITS = 25
# The fewest moving ranges a chart with gaps takes its limits from: sigma, estimated from fewer,
# is often a third or more out, which would flag weeks, or miss them, by chance. A chart with
# no gap keeps its limits however short it is, and its note calls them provisional.
FEWEST_MOVING_RANGES = 8
# Below this average count per subgroup, the normal shape that 3-sigma limits lean on fits
# counts poorly (NIST 6.3.3.1).
SMALLEST_MEAN_COUNT = 5
# The column types each family of charts applies to (`column_types`' type names), and the
# types of the date a chart follows.
MEASURED_TYPES = ("numeric", "integer")
COUNTED_TYPES = ("integer",)
YES_OR_NO_TYPES = ("boolean",)
DATE_TYPES = ("date", "timestamp")

# d2 and d3 for each subgroup size, computed on first use: the mean and standard deviation of
# the range of that many standard normal values.
_RANGE_CONSTANTS: dict[int, tuple[float, float]] = {}


@dataclass(frozen=True, kw_only=True)
class ChartPanel:
    """One of a chart's plots: the location panel (the values, or the subgroups' means,
    shares or counts) or the spread panel (ranges or standard deviations). Each array holds
    one entry per subgroup, in time order: `points`, NaN where a subgroup has none (a single
    value has no range; the first value no moving range); `center`, the centre line; `lower`
    and `upper`, the limits, the lower one set at 0 where it would fall below 0, which no point
    can pass. `signals` names each run rule read and the positions of the points it flags."""

    statistic: str
    points: np.ndarray
    center: np.ndarray
    lower: np.ndarray
    upper: np.ndarray
    signals: dict[str, list[int]]


@dataclass(frozen=True, kw_only=True)
class ControlChart:
    """One control chart: `chart` is its row's name in `CHARTS`; `subgroups` each subgroup's
    label and `sizes` its rows, in time order; `panels` the location panel, then the spread
    panel if it has one. `n` is the rows charted, `rows_missing` the rows left out for having
    no value, and `notes` what a reader must know to read the limits. On an I-MR chart of
    subgroups' means, `outside_within_limits` is how many of them would fall outside an X-bar
    chart's limits, made from the spread within the subgroups; None where there is none.
    `places` is how many steps each subgroup is after the first, where some can be missing
    between two (weeks); None where each is the neighbour of the one before."""

    chart: str
    subgroups: np.ndarray
    sizes: np.ndarray
    panels: list[ChartPanel]
    n: int
    rows_missing: int
    notes: list[str]
    outside_within_limits: int | None = None
    places: np.ndarray | None = None

    @property
    def has_limits(self) -> bool:
        """Whether the location panel has limits: too few moving ranges leave none."""
        return bool(np.isfinite(self.panels[0].upper).any())


@dataclass(frozen=True, kw_only=True)
class WeeksOfRows:
    """The Mondays, as day numbers, of the weeks a dataset's rows fall in: of the rows a chart
    reads (`read`), and of the others (`not_read`), by their part of the Split, or by
    `LEFT_OUT_COLUMN` where the Split left them out."""

    read: np.ndarray
    not_read: dict[str, np.ndarray]


@dataclass(frozen=True, kw_only=True)
class ChartRow:
    """A row of the control charts table: the chart's `name`, as the Run file and the Report
    name it; its `function`; the Target types it applies to; the types of the date it follows;
    its tier; and its Statistics guide entry's file name."""

    name: str
    function: Callable[[np.ndarray, np.ndarray, list[str]], ControlChart]
    target_types: tuple[str, ...]
    predictor_types: tuple[str, ...]
    tier: str
    guide: str


@dataclass(frozen=True, kw_only=True)
class RunRuleRow:
    """A row of the run rules table: the rule's `name`, which the Run file's `suite.add` lists
    to read it; its `function`, which takes each point's distance from the centre line in
    sigmas and returns the positions it flags; what it looks for, in words; its tier (rule 1
    always, the others when named); and its Statistics guide entry's file name."""

    name: str
    function: Callable[[np.ndarray], list[int]]
    looks_for: str
    tier: str
    guide: str


@dataclass(frozen=True, kw_only=True)
class _Subgroups:
    """The rows of a chart grouped by subgroup, in time order: each row's value and position
    among the subgroups, and each subgroup's label, size, sum and mean."""

    values: np.ndarray
    positions: np.ndarray
    labels: np.ndarray
    sizes: np.ndarray
    sums: np.ndarray
    means: np.ndarray
    rows_missing: int


# The constants


def d2(size: int) -> float:
    """d2: the mean range of `size` values drawn from a normal distribution with standard
    deviation 1, so that a mean range over d2 estimates sigma. Computed as
    the integral of 1 - Phi(x)^n - (1 - Phi(x))^n over every x (Tippett 1925)."""
    return _range_constants_of(size)[0]


def d3(size: int) -> float:
    """d3: the standard deviation of the range of `size` values drawn from a normal
    distribution with standard deviation 1, which sets a range chart's limits."""
    return _range_constants_of(size)[1]


def c4(size: int) -> float:
    """c4: the mean sample standard deviation of `size` values drawn from a normal distribution
    with standard deviation 1, so that a mean standard deviation over c4 estimates sigma. In
    closed form, sqrt(2 / (n - 1)) * Gamma(n / 2) / Gamma((n - 1) / 2)."""
    _check_size(size)
    log_ratio = math.lgamma(size / 2) - math.lgamma((size - 1) / 2)
    return math.sqrt(2 / (size - 1)) * math.exp(log_ratio)


def _range_constants_of(size: int) -> tuple[float, float]:
    """d2 and d3 for `size` values, computed once each. The range W of n normal values has
    E[W] = the integral of 1 - Phi(x)^n - (1 - Phi(x))^n, and E[W^2] = twice the integral,
    over x < y, of 1 - Phi(y)^n - (1 - Phi(x))^n + (Phi(y) - Phi(x))^n, which is the chance
    that the smallest value is below x and the largest above y."""
    _check_size(size)
    if size in _RANGE_CONSTANTS:
        return _RANGE_CONSTANTS[size]
    mean_range = integrate.quad(_range_beyond, -np.inf, np.inf, args=(size,))[0]
    mean_square = 2 * integrate.dblquad(_range_spans, -np.inf, np.inf, 0, np.inf, args=(size,),
                                        epsabs=1e-11, epsrel=1e-11)[0]
    _RANGE_CONSTANTS[size] = (mean_range, math.sqrt(mean_square - mean_range**2))
    return _RANGE_CONSTANTS[size]


def _range_beyond(x: float, size: int) -> float:
    """The chance that `size` standard normal values don't all lie on one side of `x`, whose
    integral over every x is the mean range."""
    return 1 - special.ndtr(x)**size - special.ndtr(-x)**size


def _range_spans(width: float, x: float, size: int) -> float:
    """The chance that the smallest of `size` standard normal values is below `x` and the
    largest above `x + width`. With y written as x + width, width from 0 up, the region
    x < y needs no edge of its own."""
    upper = x + width
    return (1 - special.ndtr(upper)**size - special.ndtr(-x)**size
            + (special.ndtr(upper) - special.ndtr(x))**size)


def _check_size(size: int) -> None:
    """Refuse a subgroup size that has no constant: fewer than 2 values have no spread."""
    if size < 2:
        refuse(f"A chart constant needs at least 2 values to a subgroup, not "
               f"{number_text(size)}.")


# The charts


def i_mr_chart(values: np.ndarray, subgroups: np.ndarray, rules: list[str], *,
               step: int | None = None) -> ControlChart:
    """The individuals and moving range (I-MR) chart, for one measured value per subgroup:
    each value against the mean plus or minus 3 sigma, where sigma is the mean moving range
    (each value's distance from the one before) over d2 for 2 values; and the moving ranges
    against the mean moving range, up to D4 times it (NIST 6.3.2.2).

    `step` is how far apart the labels of two neighbours lie, such as 7 for the day numbers of
    two Mondays. Labels further apart have a gap between them: the value after it has no moving
    range, no run rule reads across it, and where gaps leave fewer than
    `FEWEST_MOVING_RANGES` moving ranges there are no limits. With no `step`, each subgroup is
    the neighbour of the one before."""
    grouped = _subgroups_of(values, subgroups)
    if np.any(grouped.sizes > 1):
        refuse("The I-MR chart takes one value per subgroup, and some subgroups hold more; "
               "the xbar_r or xbar_s chart takes them, or i_mr_chart_of_means charts each "
               "subgroup's mean as one value.")
    _check_spread(np.ptp(grouped.means))
    moving_ranges = np.concatenate([[np.nan], np.abs(np.diff(grouped.means))])
    gaps: list[int] = []
    if step is not None:
        gaps = (np.flatnonzero(np.diff(grouped.labels) > step) + 1).tolist()
        moving_ranges[gaps] = np.nan
    taken = moving_ranges[~np.isnan(moving_ranges)]
    notes = _notes_of(grouped)
    sigma = np.nan
    why_no_limits = _why_no_limits(taken) if gaps else ""
    if why_no_limits:
        notes = [why_no_limits]
    else:
        sigma = taken.mean() / d2(2)
        if gaps:
            notes.append("A moving range is taken only between two points next to each other, "
                         "so the first point after a gap has none, and no run of points is "
                         "read across a gap.")
    count = len(grouped.labels)
    individuals = _panel_of("value", grouped.means, np.full(count, grouped.values.mean()),
                            np.full(count, LIMIT_SIGMAS * sigma), rules, floor_at_zero=False,
                            gaps=gaps)
    moving = _panel_of("moving range", moving_ranges, np.full(count, d2(2) * sigma),
                       np.full(count, LIMIT_SIGMAS * d3(2) * sigma), rules, floor_at_zero=True,
                       gaps=gaps)
    return _chart_of("i_mr", grouped, [individuals, moving], notes)


def _why_no_limits(moving_ranges: np.ndarray) -> str:
    """Why the `moving_ranges` between neighbours give a chart with gaps no limits, as its
    note; empty where they give some."""
    if len(moving_ranges) < FEWEST_MOVING_RANGES:
        return ("This chart has no limits, so it can't say whether a point is unusual. Limits "
                "come from the distances between neighbouring points, and they need at least "
                f"{number_text(FEWEST_MOVING_RANGES)}. Here there "
                f"{'is' if len(moving_ranges) == 1 else 'are'} "
                f"{number_text(len(moving_ranges))}.")
    if moving_ranges.max() == 0:
        return ("This chart has no limits, so it can't say whether a point is unusual. Limits "
                "come from the distances between neighbouring points, and here no two "
                "neighbours differ.")
    return ""


def weekly_chart_of(values: pd.Series, dates: pd.Series,
                    rules: list[str]) -> ControlChart | None:
    """`values` charted week by week (weeks starting Monday) as each week's mean (for yes/no,
    its share of yes), one point a week on an I-MR chart (`i_mr_chart_of_means`), whose limits
    come from the spread between weeks: limits from the spread of a week's own rows are the
    narrower the more rows it has. None with fewer than 2 weeks holding a
    value."""
    days = dates.to_numpy().astype("datetime64[D]")
    dated = ~np.isnat(days)
    numbers = numbers_of(values)[dated]
    # Grouped by each week's Monday as a day number, a copy of 8 bytes a row; only the weeks'
    # labels become text, which sorts as the day numbers do.
    monday_day_numbers = mondays_of(days[dated].astype(np.int64))
    if len(np.unique(monday_day_numbers[~np.isnan(numbers)])) < 2:
        return None
    return chart_of_weeks(i_mr_chart_of_means(numbers, monday_day_numbers, rules,
                                              step=DAYS_IN_WEEK))


def chart_of_weeks(chart: ControlChart) -> ControlChart:
    """`chart`, whose subgroups are weeks labelled by their Mondays' day numbers, with each
    week's date as its label and its place in the span; and, where weeks are missing between
    its first and its last, a note of how many it holds."""
    weeks = chart.subgroups.astype("datetime64[D]")
    places = week_places(weeks)
    notes = chart.notes
    if places[-1] + 1 > len(weeks):
        notes = [f"It holds {number_text(len(weeks))} of the {number_text(places[-1] + 1)} "
                 "weeks from its first to its last.", *notes]
    return replace(chart, subgroups=weeks.astype(str), places=places, notes=notes)


def week_places(weeks: np.ndarray) -> np.ndarray:
    """How many weeks after the first each of `weeks` is, their Mondays as dates or as the
    text of dates, in time order."""
    days = weeks.astype("datetime64[D]").astype(np.int64)
    return (days - days[0]) // DAYS_IN_WEEK


def missing_weeks_sentence(chart: ControlChart, weeks: WeeksOfRows | None = None) -> str:
    """Why weeks are missing between the first and the last of a weekly `chart`: they hold only
    rows the Split kept from being read, by the dataset's `weeks`, or no row with a value. With
    no `weeks`, every row was read. Empty where no week is missing."""
    held = chart.subgroups.astype("datetime64[D]").astype(np.int64)
    missing = np.setdiff1d(np.arange(held[0], held[-1], DAYS_IN_WEEK), held)
    if len(missing) == 0:
        return ""
    where = {VALIDATION: "put in its Validation part",
             CONFIRMATION: "put in its Confirmation part",
             LEFT_OUT_COLUMN: "left out altogether"}
    parts = []
    kept_back: set[int] = set()
    if weeks is not None:
        not_read = np.setdiff1d(missing, weeks.read)
        for part, words in where.items():
            in_part = np.intersect1d(not_read, weeks.not_read.get(part, []))
            if len(in_part):
                parts.append(words)
                kept_back.update(in_part.tolist())
    split_count = len(kept_back)
    reasons = []
    if split_count:
        reasons.append(f"{_weeks_hold(split_count)} only rows the Split "
                       f"{joined_as_list(parts, 'or')}, which weren't read here")
    if split_count < len(missing):
        reasons.append(f"{_weeks_hold(len(missing) - split_count)} no row with a value")
    return f"Of the weeks missing, {', and '.join(reasons)}."


def _weeks_hold(count: int) -> str:
    """"10 weeks hold", or "1 week holds"."""
    return f"{count_of(count, 'week')} {'holds' if count == 1 else 'hold'}"


def day_count_columns_of(lineage: Iterable[LineageEntry]) -> set[str]:
    """The columns that count the days since a date's first
    (`suite_transforms.days_since_first_date`, whose Proposals' ids start with its name), by a
    Clean dataset's `lineage`. Such a column follows the calendar, not the process, so no
    weekly chart is made of it."""
    prefix = f"{days_since_first_date.__name__}:"
    return {entry.column for entry in lineage
            if not entry.left_as_it_was and entry.decision_id is not None
            and entry.decision_id.startswith(prefix)}


def flag_column_of(position: int, statistic: str, rule: str) -> str:
    """The column of a chart's table that says which points the run rule `rule` flags in the
    panel at `position`, which draws `statistic`: the first panel's is named by the rule alone,
    another's by its statistic too."""
    return rule if position == 0 else f"{statistic} {rule}"


def chart_table_of(chart: ControlChart) -> pd.DataFrame:
    """A control chart as a table: each subgroup's rows and points, each panel's centre line
    and limits, and whether each run rule flags its point (`flag_column_of`); with, on every
    row, the rows left out for having no value (`rows_missing`) and what a reader must know to
    read the limits (`notes`), as the chart holds them."""
    table = pd.DataFrame({"week": chart.subgroups, "rows": chart.sizes,
                          "rows_missing": chart.rows_missing, "notes": " ".join(chart.notes)})
    for panel in chart.panels:
        table[panel.statistic] = panel.points
        table[f"{panel.statistic} centre"] = panel.center
        table[f"{panel.statistic} lower limit"] = panel.lower
        table[f"{panel.statistic} upper limit"] = panel.upper
    for position, panel in enumerate(chart.panels):
        for rule, flagged in panel.signals.items():
            table[flag_column_of(position, panel.statistic, rule)] = np.isin(
                np.arange(len(table)), flagged)
    return table


def _mean_text(mean: float, yes_no: bool) -> str:
    """`mean` as a note writes it: for a yes/no value with its share of yes too, as a Report's
    overview gives a yes/no Target's share."""
    return f"{number_text(mean)} ({percent_text(mean)} yes)" if yes_no else number_text(mean)


def i_mr_chart_of_means(values: np.ndarray, subgroups: np.ndarray, rules: list[str], *,
                        step: int | None = None) -> ControlChart:
    """Each subgroup's mean (for a yes-or-no value, its share of yes) as one value on the I-MR
    chart, as explore and periods chart every week of a measure, in place of an X-bar chart: the
    limits come from the spread between the subgroups' means (the I-MR chart of the means,
    `i_mr_chart`), not from the spread within them, which an X-bar chart divides by the square
    root of the subgroup's rows, so narrow with hundreds of rows a week that most weeks would
    fall beyond them. It takes what every chart function takes, and `step` as `i_mr_chart`
    does; `sizes` are the rows behind
    each mean, `n` the rows charted and `rows_missing` those with no value, left out. Its
    centre line is the mean of the subgroups' means, each counting once whatever its rows;
    where that reads otherwise than the mean over every row, a note gives both."""
    grouped = _subgroups_of(values, subgroups)
    chart = i_mr_chart(grouped.means, grouped.labels, rules, step=step)
    notes = list(chart.notes)
    centre, every_row = (_mean_text(float(mean), is_yes_no(grouped.values))
                         for mean in (grouped.means.mean(), grouped.values.mean()))
    # Compared as the page writes them: a difference the page can't show needs no note.
    if centre != every_row:
        notes.append(f"The centre line, {centre}, is the mean of the "
                     f"{number_text(len(grouped.labels))} points, each subgroup weighing the "
                     f"same however many rows it holds. Over all "
                     f"{number_text(len(grouped.values))} rows, where a subgroup of more rows "
                     f"weighs more, the mean is {every_row}.")
    return replace(chart, sizes=grouped.sizes, n=len(grouped.values),
                   rows_missing=grouped.rows_missing, notes=notes,
                   outside_within_limits=_outside_within_limits_of(grouped))


def _outside_within_limits_of(grouped: _Subgroups) -> int | None:
    """How many subgroups' means fall outside the X-bar and S chart's limits; None where no
    subgroup's values differ, which leaves no such limits."""
    if grouped.sizes.max() < 2:
        return None
    standard_deviations, c4_by_subgroup = _standard_deviations_of(
        grouped, grouped.sizes[grouped.sizes > 1])
    sigma = np.mean(standard_deviations[grouped.sizes > 1] / c4_by_subgroup)
    if sigma == 0:
        return None
    means = _means_panel_of(grouped, sigma, [])
    return int(np.count_nonzero((means.points < means.lower) | (means.points > means.upper)))


def xbar_r_chart(values: np.ndarray, subgroups: np.ndarray, rules: list[str]) -> ControlChart:
    """The X-bar and R chart, for subgroups of up to 10 measured values: each subgroup's mean
    against the overall mean plus or minus 3 sigma over the square root of its size, and each
    subgroup's range against d2 sigma plus or minus 3 d3 sigma, where sigma is the subgroups'
    mean of range over d2. With subgroups of one size these are NIST's x-double-bar plus or
    minus A2 R-bar, and D3 R-bar to D4 R-bar (NIST 6.3.2.1). A subgroup of one value has a mean
    but no range."""
    grouped = _subgroups_of(values, subgroups)
    if np.max(grouped.sizes) > LARGEST_RANGE_SUBGROUP:
        refuse(f"The X-bar and R chart takes subgroups of up to "
               f"{number_text(LARGEST_RANGE_SUBGROUP)} "
               "values, since the range measures spread poorly in larger ones (NIST 6.3.2.1); "
               "the xbar_s chart takes them.")
    spread_sizes = _sizes_with_spread(grouped, "xbar_r")
    ranges = _ranges_of(grouped)
    d2_by_subgroup = np.array([d2(size) for size in spread_sizes])
    d3_by_subgroup = np.array([d3(size) for size in spread_sizes])
    sigma = np.mean(ranges[grouped.sizes > 1] / d2_by_subgroup)
    _check_spread(sigma)
    spread = _spread_panel_of("range", grouped, ranges, d2_by_subgroup * sigma,
                              LIMIT_SIGMAS * d3_by_subgroup * sigma, rules)
    panels = [_means_panel_of(grouped, sigma, rules), spread]
    return _chart_of("xbar_r", grouped, panels, _notes_of(grouped))


def xbar_s_chart(values: np.ndarray, subgroups: np.ndarray, rules: list[str]) -> ControlChart:
    """The X-bar and S chart, for subgroups of more than 10 measured values: each subgroup's
    mean against the overall mean plus or minus 3 sigma over the square root of its size, and
    each subgroup's standard deviation against c4 sigma plus or minus 3 sigma times
    sqrt(1 - c4^2), where sigma is the subgroups' mean of standard deviation over c4. With
    subgroups of one size these are NIST's formulas in s-bar and c4 (NIST 6.3.2.1). A subgroup
    of one value has a mean but no standard deviation."""
    grouped = _subgroups_of(values, subgroups)
    standard_deviations, c4_by_subgroup = _standard_deviations_of(
        grouped, _sizes_with_spread(grouped, "xbar_s"))
    sigma = np.mean(standard_deviations[grouped.sizes > 1] / c4_by_subgroup)
    _check_spread(sigma)
    spread = _spread_panel_of("standard deviation", grouped, standard_deviations,
                              c4_by_subgroup * sigma,
                              LIMIT_SIGMAS * sigma * np.sqrt(1 - c4_by_subgroup**2), rules)
    panels = [_means_panel_of(grouped, sigma, rules), spread]
    return _chart_of("xbar_s", grouped, panels, _notes_of(grouped))


def p_chart(values: np.ndarray, subgroups: np.ndarray, rules: list[str]) -> ControlChart:
    """The p chart, for a yes-or-no value (1 for yes, 0 for no) in subgroups of any size: each
    subgroup's share of yes against p-bar, the share of yes over every row, plus or minus 3
    times sqrt(p-bar (1 - p-bar) / n), n the subgroup's size (NIST 6.3.3.2)."""
    grouped = _subgroups_of(values, subgroups)
    share = _share_of_yes(grouped)
    count = len(grouped.labels)
    half_width = LIMIT_SIGMAS * np.sqrt(share * (1 - share) / grouped.sizes)
    shares = _panel_of("share of yes", grouped.means, np.full(count, share), half_width, rules,
                       floor_at_zero=True)
    return _chart_of("p", grouped, [shares], _notes_of(grouped))


def np_chart(values: np.ndarray, subgroups: np.ndarray, rules: list[str]) -> ControlChart:
    """The np chart, for a yes-or-no value (1 for yes, 0 for no) in subgroups of one size n:
    each subgroup's count of yes against n p-bar plus or minus 3 times
    sqrt(n p-bar (1 - p-bar)), from the binomial's mean np and variance np(1 - p) (NIST
    6.3.3.2)."""
    grouped = _subgroups_of(values, subgroups)
    _check_one_size(grouped, "np", instead="p")
    share = _share_of_yes(grouped)
    size = grouped.sizes[0]
    count = len(grouped.labels)
    counts = _panel_of("count of yes", grouped.sums, np.full(count, size * share),
                       np.full(count, LIMIT_SIGMAS * math.sqrt(size * share * (1 - share))),
                       rules, floor_at_zero=True)
    return _chart_of("np", grouped, [counts], _notes_of(grouped))


def c_chart(values: np.ndarray, subgroups: np.ndarray, rules: list[str]) -> ControlChart:
    """The c chart, for a count (a whole number of 0 or more on each row) in subgroups of one
    size: each subgroup's total count against c-bar, the mean total, plus or minus
    3 sqrt(c-bar), from the Poisson's equal mean and variance (NIST 6.3.3.1)."""
    grouped = _subgroups_of(values, subgroups)
    _check_counts(grouped)
    _check_one_size(grouped, "c", instead="u")
    mean_count = grouped.sums.mean()
    _check_spread(mean_count)
    count = len(grouped.labels)
    counts = _panel_of("count", grouped.sums, np.full(count, mean_count),
                       np.full(count, LIMIT_SIGMAS * math.sqrt(mean_count)), rules,
                       floor_at_zero=True)
    return _chart_of("c", grouped, [counts], _notes_of(grouped, mean_count=mean_count))


def u_chart(values: np.ndarray, subgroups: np.ndarray, rules: list[str]) -> ControlChart:
    """The u chart, for a count (a whole number of 0 or more on each row) in subgroups of any
    size: each subgroup's count per row against u-bar, the count per row over every row, plus
    or minus 3 sqrt(u-bar / n), n the subgroup's size (the c chart of NIST 6.3.3.1, per row)."""
    grouped = _subgroups_of(values, subgroups)
    _check_counts(grouped)
    per_row = grouped.sums.sum() / grouped.sizes.sum()
    _check_spread(per_row)
    count = len(grouped.labels)
    counts = _panel_of("count per row", grouped.means, np.full(count, per_row),
                       LIMIT_SIGMAS * np.sqrt(per_row / grouped.sizes), rules,
                       floor_at_zero=True)
    return _chart_of("u", grouped, [counts], _notes_of(grouped, mean_count=grouped.sums.mean()))


def charts_for(column_type: str, values: np.ndarray, subgroups: np.ndarray) -> list[str]:
    """The names of the charts a Target or Predictor of `column_type` takes, given each row's
    value and subgroup label: for a measured value, I-MR with one value per subgroup, X-bar
    and R with subgroups of up to 10, X-bar and S with larger ones; for a count (an integer
    column with no value below 0), also c with subgroups of one size and u otherwise; for a
    yes-or-no value, np with subgroups of one size and p otherwise. None for another type, or
    with fewer than 2 subgroups."""
    present = ~pd.isna(values)
    _, sizes = np.unique(np.asarray(subgroups)[present], return_counts=True)
    if len(sizes) < 2:
        return []
    one_size = bool(np.all(sizes == sizes[0]))
    names = []
    if column_type in MEASURED_TYPES:
        names.append(_measured_chart_for(sizes))
    if column_type in COUNTED_TYPES and np.min(np.asarray(values)[present]) >= 0:
        names.append("c" if one_size else "u")
    if column_type in YES_OR_NO_TYPES:
        names.append("np" if one_size else "p")
    return names


def _measured_chart_for(sizes: np.ndarray) -> str:
    """The chart for a measured value whose subgroups hold `sizes` rows."""
    if np.all(sizes == 1):
        return "i_mr"
    if np.max(sizes) <= LARGEST_RANGE_SUBGROUP:
        return "xbar_r"
    return "xbar_s"


# Building a chart's panels


def _subgroups_of(values: np.ndarray, subgroups: np.ndarray) -> _Subgroups:
    """Each row's value grouped by its subgroup label, labels in sorted (time) order, leaving
    out rows with no value. Refuses a row with no label, and fewer than 2 subgroups."""
    values = np.asarray(values)
    subgroups = np.asarray(subgroups)
    if len(values) != len(subgroups):
        refuse(f"A chart needs a subgroup for each value: there are "
               f"{number_text(len(values))} values and {number_text(len(subgroups))} subgroup "
               "labels.")
    if np.any(pd.isna(subgroups)):
        refuse("Some rows have no subgroup (no week, for a chart at the Period grain); leave "
               "them out before charting, since they can't be placed in time.")
    missing = pd.isna(values)
    present = values[~missing].astype(float)
    labels, positions = np.unique(subgroups[~missing], return_inverse=True)
    if len(labels) < 2:
        refuse(f"A control chart needs at least 2 subgroups with values, and there are "
               f"{number_text(len(labels))}.")
    sizes = np.bincount(positions, minlength=len(labels))
    sums = np.bincount(positions, weights=present, minlength=len(labels))
    return _Subgroups(values=present, positions=positions, labels=labels, sizes=sizes,
                      sums=sums, means=sums / sizes, rows_missing=int(missing.sum()))


def _sizes_with_spread(grouped: _Subgroups, chart: str) -> np.ndarray:
    """The sizes of the subgroups of more than one value, which have a spread of their own;
    refuses when there are none."""
    sizes = grouped.sizes[grouped.sizes > 1]
    if len(sizes) == 0:
        refuse(f"The {chart} chart needs subgroups of at least 2 values, and every subgroup "
               "holds one; the i_mr chart takes one value per subgroup.")
    return sizes


def _ranges_of(grouped: _Subgroups) -> np.ndarray:
    """Each subgroup's range, largest value less smallest, NaN for a subgroup of one value."""
    order = np.lexsort((grouped.values, grouped.positions))
    in_order = grouped.values[order]
    ends = np.cumsum(grouped.sizes)
    ranges = in_order[ends - 1] - in_order[ends - grouped.sizes]
    return np.where(grouped.sizes > 1, ranges, np.nan)


def _standard_deviations_of(grouped: _Subgroups, spread_sizes: np.ndarray
                            ) -> tuple[np.ndarray, np.ndarray]:
    """Each subgroup's standard deviation, NaN for a subgroup of one value, and c4 for each of
    the others, whose sizes are `spread_sizes`."""
    deviations = grouped.values - grouped.means[grouped.positions]
    squares = np.bincount(grouped.positions, weights=deviations**2,
                          minlength=len(grouped.labels))
    standard_deviations = np.full(len(grouped.labels), np.nan)
    has_spread = grouped.sizes > 1
    standard_deviations[has_spread] = np.sqrt(squares[has_spread] / (spread_sizes - 1))
    return standard_deviations, np.array([c4(size) for size in spread_sizes])


def _means_panel_of(grouped: _Subgroups, sigma: float, rules: list[str]) -> ChartPanel:
    """The X-bar panel: each subgroup's mean against the mean of every row, plus or minus
    3 sigma over the square root of the subgroup's size."""
    center = np.full(len(grouped.labels), grouped.values.mean())
    half_width = LIMIT_SIGMAS * sigma / np.sqrt(grouped.sizes)
    return _panel_of("subgroup mean", grouped.means, center, half_width, rules,
                     floor_at_zero=False)


def _spread_panel_of(statistic: str, grouped: _Subgroups, points: np.ndarray,
                     spread_center: np.ndarray, spread_half_width: np.ndarray,
                     rules: list[str]) -> ChartPanel:
    """A range or standard deviation panel, whose centre and half-width are given for the
    subgroups of more than one value only, the others left NaN."""
    has_spread = grouped.sizes > 1
    center = np.full(len(grouped.labels), np.nan)
    half_width = np.full(len(grouped.labels), np.nan)
    center[has_spread] = spread_center
    half_width[has_spread] = spread_half_width
    return _panel_of(statistic, points, center, half_width, rules, floor_at_zero=True)


def _panel_of(statistic: str, points: np.ndarray, center: np.ndarray, half_width: np.ndarray,
              rules: list[str], *, floor_at_zero: bool, gaps: Sequence[int] = ()
              ) -> ChartPanel:
    """A panel with limits at `center` plus or minus `half_width` (3 sigma), the lower one set
    at 0 where it would fall below 0 if `floor_at_zero`, read by rule 1 and the `rules`
    named, apart on each side of the `gaps`: the positions of the points that follow one."""
    lower = center - half_width
    if floor_at_zero:
        lower = np.maximum(lower, 0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        sigmas_from_center = (points - center) / (half_width / LIMIT_SIGMAS)
    signals: dict[str, list[int]] = {rule.name: [] for rule in _rules_named(rules)}
    for start, end in pairwise([0, *gaps, len(points)]):
        for rule in _rules_named(rules):
            signals[rule.name] += [start + position for position in
                                   rule.function(sigmas_from_center[start:end])]
    return ChartPanel(statistic=statistic, points=np.asarray(points, dtype=float),
                      center=center, lower=lower, upper=center + half_width, signals=signals)


def _chart_of(name: str, grouped: _Subgroups, panels: list[ChartPanel],
              notes: list[str]) -> ControlChart:
    """The chart `name` of `grouped`'s subgroups."""
    return ControlChart(chart=name, subgroups=grouped.labels, sizes=grouped.sizes,
                        panels=panels, n=len(grouped.values),
                        rows_missing=grouped.rows_missing, notes=notes)


def _notes_of(grouped: _Subgroups, mean_count: float | None = None) -> list[str]:
    """What a reader must know to read a chart's limits: too few subgroups for firm limits,
    and, for a chart of counts given its `mean_count` per subgroup, too few counts for 3-sigma
    limits to fit well. The rows left out are the chart's `rows_missing`, which a caption
    says itself."""
    notes = []
    subgroup_count = len(grouped.labels)
    if subgroup_count < FEWEST_SUBGROUPS_FOR_FIRM_LIMITS:
        notes.append(f"The limits are provisional: they come from "
                     f"{number_text(subgroup_count)} subgroups, and Shewhart wanted at least "
                     f"{number_text(FEWEST_SUBGROUPS_FOR_FIRM_LIMITS)} (NIST 6.3.2).")
    if mean_count is not None and mean_count < SMALLEST_MEAN_COUNT:
        notes.append(f"The mean count per subgroup is {number_text(mean_count)}, under "
                     f"{number_text(SMALLEST_MEAN_COUNT)}, so the limits fit the counts "
                     "loosely and a point near a limit says little (NIST 6.3.3.1).")
    return notes


def _share_of_yes(grouped: _Subgroups) -> float:
    """The share of yes over every row of a yes-or-no value; refuses values other than 1 and
    0, and a share of 0 or 1, which has no spread."""
    _check_yes_or_no(grouped)
    share = grouped.sums.sum() / grouped.sizes.sum()
    _check_spread(share * (1 - share))
    return share


def _check_spread(spread: float) -> None:
    """Refuse a chart whose data show no spread, which leaves no limits to draw."""
    if math.isnan(spread) or spread <= 0:
        refuse("These values show no spread (every subgroup alike, or every value the same), "
               "so there are no limits to chart them against.")


def _check_yes_or_no(grouped: _Subgroups) -> None:
    """Refuse values other than 1 for yes and 0 for no."""
    if not np.all((grouped.values == 0) | (grouped.values == 1)):
        refuse("The p and np charts take a yes-or-no value, 1 for yes and 0 for no, and these "
               "values hold others.")


def _check_counts(grouped: _Subgroups) -> None:
    """Refuse values that aren't counts: whole numbers of 0 or more."""
    values = grouped.values
    if not np.all((values >= 0) & (values == np.round(values))):
        refuse("The c and u charts take counts, whole numbers of 0 or more, and these values "
               "hold others.")


def _check_one_size(grouped: _Subgroups, chart: str, *, instead: str) -> None:
    """Refuse subgroups of more than one size for the `chart`, naming the chart that takes
    them `instead`."""
    if not np.all(grouped.sizes == grouped.sizes[0]):
        refuse(f"The {chart} chart needs subgroups of one size, and these hold from "
               f"{number_text(grouped.sizes.min())} to {number_text(grouped.sizes.max())} "
               f"rows; the {instead} chart takes subgroups of any size.")


# The run rules: the Western Electric rules, each reading every point's distance from the
# centre line in sigmas (NIST 6.3.2). Rule 1 always runs; the others raise the false alarms
# from about 1 point in 371 to 1 in 92, so they run only when the Run file names them.


def beyond_three_sigma(sigmas_from_center: np.ndarray) -> list[int]:
    """Western Electric rule 1: each point beyond 3 sigma, that is beyond its limits."""
    beyond = (sigmas_from_center > LIMIT_SIGMAS) | (sigmas_from_center < -LIMIT_SIGMAS)
    return np.flatnonzero(beyond).tolist()


def two_of_three_beyond_two_sigma(sigmas_from_center: np.ndarray) -> list[int]:
    """Western Electric rule 2: the last point of any 3 in a row of which 2 are beyond 2 sigma
    on the same side."""
    return _windows_ending(sigmas_from_center, sigmas=2, count=2, length=3)


def four_of_five_beyond_one_sigma(sigmas_from_center: np.ndarray) -> list[int]:
    """Western Electric rule 3: the last point of any 5 in a row of which 4 are beyond 1 sigma
    on the same side."""
    return _windows_ending(sigmas_from_center, sigmas=1, count=4, length=5)


def eight_on_one_side(sigmas_from_center: np.ndarray) -> list[int]:
    """Western Electric rule 4: the last point of any 8 in a row on the same side of the
    centre line."""
    return _windows_ending(sigmas_from_center, sigmas=0, count=8, length=8)


def _windows_ending(sigmas_from_center: np.ndarray, *, sigmas: float, count: int,
                    length: int) -> list[int]:
    """The last position of each run of `length` points in a row of which at least `count`
    lie beyond `sigmas` on the same side of the centre line. A point with no value (NaN) lies
    on neither side, and fewer than `length` points hold no such run."""
    if len(sigmas_from_center) < length:
        return []
    flagged = set()
    for side in (sigmas_from_center > sigmas, sigmas_from_center < -sigmas):
        in_window = np.convolve(side.astype(int), np.ones(length, dtype=int), mode="valid")
        flagged |= set((np.flatnonzero(in_window >= count) + length - 1).tolist())
    return sorted(flagged)


def _rules_named(names: list[str]) -> list[RunRuleRow]:
    """Rule 1 and the rules `names` lists, in the table's order; refuses a name the table
    lacks."""
    known = [rule.name for rule in RUN_RULES]
    unknown = [name for name in names if name not in known]
    if unknown:
        refuse(f"No run rule is named {', '.join(unknown)}; the run rules are "
               f"{', '.join(known)}, and the first always runs.")
    return [rule for rule in RUN_RULES if rule.tier == "always" or rule.name in names]


# The tables

CHARTS = [
    ChartRow(name="i_mr", function=i_mr_chart, target_types=MEASURED_TYPES,
             predictor_types=DATE_TYPES, tier="always", guide="i-mr-chart"),
    ChartRow(name="xbar_r", function=xbar_r_chart, target_types=MEASURED_TYPES,
             predictor_types=DATE_TYPES, tier="always", guide="xbar-r-chart"),
    ChartRow(name="xbar_s", function=xbar_s_chart, target_types=MEASURED_TYPES,
             predictor_types=DATE_TYPES, tier="always", guide="xbar-s-chart"),
    ChartRow(name="p", function=p_chart, target_types=YES_OR_NO_TYPES,
             predictor_types=DATE_TYPES, tier="always", guide="p-chart"),
    ChartRow(name="np", function=np_chart, target_types=YES_OR_NO_TYPES,
             predictor_types=DATE_TYPES, tier="always", guide="np-chart"),
    ChartRow(name="c", function=c_chart, target_types=COUNTED_TYPES,
             predictor_types=DATE_TYPES, tier="always", guide="c-chart"),
    ChartRow(name="u", function=u_chart, target_types=COUNTED_TYPES,
             predictor_types=DATE_TYPES, tier="always", guide="u-chart"),
]

WESTERN_ELECTRIC_1, WESTERN_ELECTRIC_2, WESTERN_ELECTRIC_3, WESTERN_ELECTRIC_4 = RUN_RULE_NAMES
RUN_RULES = [
    RunRuleRow(name=WESTERN_ELECTRIC_1, function=beyond_three_sigma,
               looks_for="a point beyond its limits", tier="always",
               guide="western-electric-rules"),
    RunRuleRow(name=WESTERN_ELECTRIC_2, function=two_of_three_beyond_two_sigma,
               looks_for="2 of 3 points in a row beyond 2 sigma on the same side",
               tier="named", guide="western-electric-rules"),
    RunRuleRow(name=WESTERN_ELECTRIC_3, function=four_of_five_beyond_one_sigma,
               looks_for="4 of 5 points in a row beyond 1 sigma on the same side",
               tier="named", guide="western-electric-rules"),
    RunRuleRow(name=WESTERN_ELECTRIC_4, function=eight_on_one_side,
               looks_for="8 points in a row on the same side of the centre line",
               tier="named", guide="western-electric-rules"),
]
