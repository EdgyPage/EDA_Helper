"""Seeded synthetic Studies with gnarly relations planted in them, never real data, and the
truth of each in a form a scorer can read.

`adversarial_study` makes one Study from one of `PLANS`: number Predictors of different
distributions (those of tests/toolbox/shaped_studies.py and `OWN_SHAPES`), categories, and a
Target that follows what the plan says. Its `truth` says what was planted: the shape, the
breaks, the Segments, and the curve itself, as functions that read any rows with the Study's
columns. tests/toolbox/test_adversarial_studies.py holds what each promises.

To have fresh rows of the same Study, ask for more rows and set the last ones aside: every row
is drawn alike, and the truth reads them all.

A chain of transforms is named by its steps (`STEPS`). The base of a log, and a power of the
column inside a log, aren't truths of their own: each only multiplies the log by a constant,
which every regression absorbs, so no chain here is told apart by them.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
from scipy import stats

from eda_helper.example import SITES

from shaped_studies import (
    NUMBER_SHAPES, NUMBERS_IN_A_STUDY, columns_of, noise_of, with_low_values,
)

# The number columns the plans add to those of shaped_studies.py.
OWN_SHAPES = {
    "back_orders": "a count with a long right tail, few of them zeros",
    "busy_share": "how busy a place is, from 0 to 0.97 of all it can do",
    "days_averaged": "how many days a load is averaged over, 1 to 30 and mostly few",
    "load_averaged": "a load from 0 to 1, the mean of days_averaged days",
    "order_volume": "a count of orders, a little skewed",
    "staff_hours": "a duration, a little skewed",
    "store_size": "a store's size, measured once: the same on all its rows",
    "units_in_work": "a load in units, on the scale of its own site",
}
STORES = tuple(f"store-{number:02d}" for number in range(1, 13))
FIRST_DAY = np.datetime64("2024-01-01")
DAYS = 728
MOST_DAYS_AVERAGED = 30
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
WEEKEND = ("Saturday", "Sunday")
# The usual peak of each site's load, in units.
SITE_PEAKS = dict(zip(SITES, (40.0, 65.0, 100.0, 160.0, 250.0, 400.0), strict=True))
# The kinds of shape a relation can have.
SHAPES = ("none", "line", "curve", "bend", "jump", "bend and jump", "ratio")
# The columns a break is planted in: one spread evenly, two with a long right tail.
BREAK_COLUMNS = (("busy_share",), ("hours",), ("amount",))
SKEWED_COLUMNS = (("amount",), ("hours",), ("distance_km",))
RATIO_COLUMNS = (("amount", "hours"), ("amount", "items"), ("distance_km", "hours"),
                 ("amount", "amount_second"))
# The columns a background line is planted in: none goes with any other column.
BACKGROUND_COLUMNS = ("defects", "price", "temperature", "yield_percent")
# The columns with one value for each Unit, always: a load is read on its own site's scale, and
# an average goes with its number of days, so each is drawn whole.
UNIT_COLUMNS = ("channel", "days_averaged", "load_averaged", "site", "store", "store_size",
                "units_in_work")
# The share of rows where the column below the line is 0, tiny or negative, for each `low`.
LOW_SHARES = {"zeros": 0.1, "tiny": 0.05, "negative": 0.1}
# The errors' spread past the planted column's 70th percentile, over their spread below it.
SPREADING = 2.0
# The share of the errors' variance that all rows of one Unit have in common.
UNIT_SHARE = 0.3


@dataclass(frozen=True, kw_only=True)
class Relation:
    """How the Target follows one Predictor, or two as the first over the second. The value
    read goes through `steps` in order, or through stretches of line: `places` are the
    percentiles they break at, and `heights` the curve at each stretch's two ends. `also` is a
    second Predictor that counts too, by a line, for `also_weight` of what the first does.
    With `by_site`, the value is the column as a share of its site's usual peak. With
    `store_levels`, each store has a level of its own, which counts as much as the rest."""

    columns: tuple[str, ...]
    steps: tuple[str, ...] = ()
    places: tuple[float, ...] = ()
    heights: tuple[tuple[float, float], ...] = ()
    also: str = ""
    also_weight: float = 0.0
    by_site: bool = False
    store_levels: bool = False


@dataclass(frozen=True, kw_only=True)
class Plan:
    """What a Study plants: its `shape` (one of `SHAPES`), in words what it `says`, and one
    relation for every row, or one for each Segment of its `split`: "store" (the stores are
    dealt out to the relations), "weekend" (the weekdays, then the weekend) or "store and
    weekend" (half the stores, then the others' weekdays, then their weekend).
    `choices` are the columns the one relation may be planted in, drawn by the seed. `low` is
    what the column below a ratio's line holds (`LOW_SHARES`)."""

    shape: str
    says: str
    relations: tuple[Relation, ...] = ()
    choices: tuple[tuple[str, ...], ...] = ()
    split: str = ""
    low: str = ""


@dataclass(frozen=True, kw_only=True)
class Break:
    """A place where the relation changes: its `kind` ("bend" or "jump"), the `value` of what
    is read there (a column, a ratio, or a column at one site), and that value's `percentile`,
    from 0 to 100. `segment` names the rows it holds for, "" where it is all of them: a planted
    Segment's name, or a site's in "limit by site", whose one break is listed once a site."""

    kind: str
    value: float
    percentile: float
    segment: str = ""


@dataclass(frozen=True, kw_only=True)
class PlantedSegment:
    """Rows that follow a relation of their own, and the `predictors` that count most there.
    `where` gives the levels of each column that make a row one of them, all at once (for a
    date, its days of the week): two columns where one split is inside another."""

    name: str
    where: dict[str, tuple[str, ...]]
    predictors: tuple[str, ...]

    def rows_of(self, table: pd.DataFrame) -> np.ndarray:
        """Which rows of `table` are in the Segment."""
        found = np.ones(len(table), dtype=bool)
        for column, levels in self.where.items():
            values = table[column]
            if column == "order_date":
                values = values.dt.day_name()
            found &= values.isin(levels).to_numpy()
        return found


@dataclass(frozen=True, kw_only=True)
class Truth:
    """What was planted. `predictors` are every number column the relations read, the first the
    one the plan is about (a Segment names its own top ones, and a split's store or date isn't
    among them).
    `signal_of` gives the true curve at any rows, on a scale with mean 0 and variance 1 over
    the Study, all 0 where nothing was planted. `expected_of` gives the Target's true mean
    there, or a yes/no Target's true chance of a yes. `segment_of` names each row's Segment,
    "" where there is none."""

    plan: str
    shape: str
    predictors: tuple[str, ...]
    steps: tuple[str, ...]
    breaks: tuple[Break, ...]
    segments: tuple[PlantedSegment, ...]
    signal_of: Callable[[pd.DataFrame], np.ndarray]
    expected_of: Callable[[pd.DataFrame], np.ndarray]

    def segment_of(self, table: pd.DataFrame) -> np.ndarray:
        """The name of each row's Segment."""
        names = np.full(len(table), "", dtype=object)
        for segment in self.segments:
            names[segment.rows_of(table)] = segment.name
        return names


@dataclass(frozen=True, kw_only=True)
class AdversarialStudy:
    """One Study: its `table` (every Predictor, then the Target `value`), each row's Unit in
    `units`, and its `truth`."""

    table: pd.DataFrame
    units: np.ndarray
    truth: Truth


# Flat to a break, then rising.
TIPPING = ((0, 0), (0, 1))


VOLUME = Relation(columns=("order_volume",))
BACK_ORDERS = Relation(columns=("back_orders",))
STAFF = Relation(columns=("staff_hours",))
PLANS = {
    "nothing": Plan(shape="none", says="the Target follows no column"),
    "line": Plan(shape="line", says="a line", relations=(Relation(columns=()),),
                 choices=(*BREAK_COLUMNS, ("temperature",))),
    # One, two and three steps of transforms.
    "log": Plan(shape="curve", says="the log", choices=SKEWED_COLUMNS,
                relations=(Relation(columns=(), steps=("log",)),)),
    "inverse": Plan(shape="curve", says="one over it", choices=(("distance_km",),),
                    relations=(Relation(columns=(), steps=("inverse",)),)),
    "square": Plan(shape="curve", says="the square", choices=(("hours",),),
                   relations=(Relation(columns=(), steps=("square",)),)),
    "inverse, root": Plan(shape="curve", says="one over it, then the root",
                          choices=SKEWED_COLUMNS,
                          relations=(Relation(columns=(), steps=("inverse", "root")),)),
    "log, hinge": Plan(shape="bend", says="the log, then what is past its median",
                       choices=SKEWED_COLUMNS,
                       relations=(Relation(columns=(), steps=("log", "hinge")),)),
    "hinge, root": Plan(shape="bend", says="what is past the median, then its root",
                        choices=SKEWED_COLUMNS,
                        relations=(Relation(columns=(), steps=("hinge", "root")),)),
    "exp, inverse, square": Plan(
        shape="curve", says="the exponential, one over it, then the square",
        choices=SKEWED_COLUMNS,
        relations=(Relation(columns=(), steps=("exp", "inverse", "square")),)),
    "exp, inverse, hinge": Plan(
        shape="bend", says="the exponential, one over it, then what is past its median",
        choices=SKEWED_COLUMNS,
        relations=(Relation(columns=(), steps=("exp", "inverse", "hinge")),)),
    "inverse, hinge, root": Plan(
        shape="bend", says="one over it, what is past its median, then the root",
        choices=SKEWED_COLUMNS,
        relations=(Relation(columns=(), steps=("inverse", "hinge", "root")),)),
    # Breaks: the relation is straight between them.
    "one bend": Plan(shape="bend", says="flat to the 70th percentile, then rising",
                     choices=BREAK_COLUMNS,
                     relations=(Relation(columns=(), places=(70,), heights=TIPPING),)),
    "late bend": Plan(shape="bend", says="flat to the 96th percentile, then rising",
                      choices=BREAK_COLUMNS,
                      relations=(Relation(columns=(), places=(96,), heights=TIPPING),)),
    "two bends": Plan(
        shape="bend", says="flat, rising from the 40th percentile, falling from the 75th",
        choices=BREAK_COLUMNS,
        relations=(Relation(columns=(), places=(40, 75),
                            heights=((0, 0), (0, 1), (1, 0))),)),
    "three bends": Plan(
        shape="bend", says="up, down, up and down, turning at each quarter",
        choices=BREAK_COLUMNS,
        relations=(Relation(columns=(), places=(25, 50, 75),
                            heights=((0, 1), (1, 0), (0, 1), (1, 0))),)),
    "one jump": Plan(shape="jump", says="higher past the 70th percentile",
                     choices=BREAK_COLUMNS,
                     relations=(Relation(columns=(), places=(70,),
                                         heights=((0, 0), (1, 1))),)),
    "late jump": Plan(shape="jump", says="higher past the 96th percentile",
                      choices=BREAK_COLUMNS,
                      relations=(Relation(columns=(), places=(96,),
                                          heights=((0, 0), (1, 1))),)),
    "two jumps": Plan(shape="jump", says="higher between the 40th and 75th percentiles",
                      choices=BREAK_COLUMNS,
                      relations=(Relation(columns=(), places=(40, 75),
                                          heights=((0, 0), (1, 1), (0, 0))),)),
    "three jumps": Plan(shape="jump", says="low, high, low and high, a quarter each",
                        choices=BREAK_COLUMNS,
                        relations=(Relation(columns=(), places=(25, 50, 75),
                                            heights=((0, 0), (1, 1), (0, 0), (1, 1))),)),
    "bend and jump": Plan(
        shape="bend and jump", says="rising from the 40th percentile, back down at the 75th",
        choices=BREAK_COLUMNS,
        relations=(Relation(columns=(), places=(40, 75),
                            heights=((0, 0), (0, 1), (0, 0))),)),
    # Load: a queue has no true limit, and a limit can be each site's own.
    "queue": Plan(shape="curve", says="busy share over what is left of it",
                  choices=(("busy_share",),),
                  relations=(Relation(columns=(), steps=("queue",)),)),
    "limit by site": Plan(
        shape="bend", says="rising once a site's load is near its own usual peak",
        choices=(("units_in_work",),),
        relations=(Relation(columns=(), by_site=True, places=(70,), heights=TIPPING),)),
    # A break that isn't there. An average over few days is more often very low or very high,
    # and the days move the Target too, so it looks bent though each relation is a line.
    "bend faked by averaging": Plan(
        shape="line", says="a line in an average, and one in how many days it is over",
        relations=(Relation(columns=("load_averaged",), also="days_averaged",
                            also_weight=1.5),)),
    # Ratios: the first column over the second, which has a floor (`_reader_of`).
    "ratio": Plan(shape="ratio", says="a ratio", choices=RATIO_COLUMNS,
                  relations=(Relation(columns=()),)),
    "ratio with zeros": Plan(shape="ratio", says="a ratio, 1 in 10 below the line 0",
                             choices=RATIO_COLUMNS, low="zeros",
                             relations=(Relation(columns=()),)),
    "ratio with tiny values": Plan(shape="ratio", says="a ratio, 1 in 20 below the line tiny",
                                   choices=RATIO_COLUMNS, low="tiny",
                                   relations=(Relation(columns=()),)),
    "ratio with negatives": Plan(shape="ratio",
                                 says="a ratio, 1 in 10 below the line negative",
                                 choices=RATIO_COLUMNS, low="negative",
                                 relations=(Relation(columns=()),)),
    "ratio with a bend": Plan(shape="ratio",
                              says="flat to the ratio's 70th percentile, then rising",
                              choices=RATIO_COLUMNS,
                              relations=(Relation(columns=(), places=(70,), heights=TIPPING),)),
    # Kinds of rows, each following a Predictor of its own.
    "one kind of store": Plan(shape="line", says="every store follows order volume",
                              split="store", relations=(VOLUME,)),
    "store levels": Plan(shape="line", says="every store follows order volume the same way,"
                         " from a level of its own", split="store",
                         relations=(Relation(columns=("order_volume",), store_levels=True),)),
    "two kinds of store": Plan(shape="line", says="half the stores follow back orders",
                               split="store", relations=(VOLUME, BACK_ORDERS)),
    "three kinds of store": Plan(shape="line", says="a third of the stores follow each of"
                                 " order volume, back orders and staff hours", split="store",
                                 relations=(VOLUME, BACK_ORDERS, STAFF)),
    "two close kinds of store": Plan(
        shape="line", says="every store follows both, half of them back orders more",
        split="store",
        relations=(Relation(columns=("order_volume",), also="back_orders", also_weight=0.5),
                   Relation(columns=("back_orders",), also="order_volume", also_weight=0.5))),
    "same every day": Plan(shape="line", says="every day follows order volume",
                           split="weekend", relations=(VOLUME,)),
    "another weekend": Plan(shape="line", says="weekends follow back orders instead",
                            split="weekend", relations=(VOLUME, BACK_ORDERS)),
    "a weekend in one kind of store": Plan(
        shape="line", says="half the stores follow order volume, the others back orders in the"
        " week and staff hours at the weekend", split="store and weekend",
        relations=(VOLUME, BACK_ORDERS, STAFF)),
    "a ratio with a bend in one kind of store": Plan(
        shape="ratio", says="half the stores bend at the 70th percentile of amount over hours",
        split="store",
        relations=(VOLUME, Relation(columns=("amount", "hours"), places=(70,),
                                    heights=TIPPING))),
}


def adversarial_study(seed: int | Sequence[int], *, rows: int, plan: str = "nothing",
                      share: float = 0.2, target_type: str = "numeric", noise: str = "normal",
                      background: float = 0.0, rows_a_unit: int = 1, yes_share: float = 0.5
                      ) -> AdversarialStudy:
    """One Study of `rows` rows, the same for the same `seed`.

    What `plan` (one of `PLANS`) plants holds `share` of the variance of a number Target, or
    of the number a yes/no Target ("boolean") is cut from; `yes_share` of the rows are a yes,
    those whose number is highest. `background` is the share a line in one more Predictor
    holds, which every plan can have. `noise` is "normal",
    "skewed", or "spreading": twice as spread where the first column the plan reads is past its
    70th percentile. The last two are for a number Target. With `rows_a_unit` above 1, a Unit's
    rows share part of their errors, and `UNIT_COLUMNS` and about half of the other number
    columns hold one value for the whole Unit."""
    if target_type != "numeric" and noise != "normal":
        raise ValueError("Skewed and spreading errors are for a number Target.")
    rng = np.random.default_rng(seed)
    chosen = PLANS[plan]
    relations = _drawn_relations_of(chosen, rng)
    units = np.arange(rows) // rows_a_unit
    columns = _all_columns_of(units, rng, repeat=rows_a_unit > 1)
    if chosen.low:
        below = relations[0].columns[1]
        columns[below] = _lowered(columns[below], chosen.low, rng)
    names, background_column = _names_of(chosen, relations, rng)
    table = pd.DataFrame({name: columns[name] for name in names})
    segments = _segments_of(chosen, relations, rng)
    store_levels = dict(zip(STORES, rng.normal(size=len(STORES)).tolist(), strict=True))
    signal_of, breaks = _signal_of(table, relations, segments, store_levels)
    share = share if relations else 0.0
    mean_of = _mean_of(table, signal_of, share, background_column, background)
    spreads_with = relations[0].columns[0] if relations else names[0]
    errors = _errors_of(noise, units, table[spreads_with].to_numpy(), rng)
    left_over = 1 - share - background
    latent = mean_of(table) + np.sqrt(left_over) * errors
    table["value"] = latent
    expected_of = mean_of
    if target_type == "boolean":
        cut = float(np.quantile(latent, 1 - yes_share))
        table["value"] = latent > cut
        expected_of = _chance_of(mean_of, cut, np.sqrt(left_over))
    predictors = []
    for relation in relations:
        predictors += _columns_read_by(relation)
    return AdversarialStudy(table=table, units=units, truth=Truth(
        plan=plan, shape=chosen.shape, predictors=tuple(dict.fromkeys(predictors)),
        steps=relations[0].steps if len(relations) == 1 else (), breaks=breaks,
        segments=segments, signal_of=signal_of, expected_of=expected_of))


# --- The steps of a chain -------------------------------------------------------------------


def _hinge_of(values: np.ndarray) -> Callable[[np.ndarray], np.ndarray]:
    """What is past the values' median, 0 below it."""
    middle = np.median(values)
    return lambda now: np.maximum(now - middle, 0)


def _exponential_of(values: np.ndarray) -> Callable[[np.ndarray], np.ndarray]:
    """The exponential of the values on their own standard scale, held below e to the 5th."""
    centre, spread = values.mean(), values.std()
    return lambda now: np.exp(np.minimum((now - centre) / spread, 5))


# Each step learns its constants, if it has any, from the values it is first given.
STEPS: dict[str, Callable[[np.ndarray], Callable[[np.ndarray], np.ndarray]]] = {
    "log": lambda values: np.log,
    "root": lambda values: np.sqrt,
    "inverse": lambda values: np.reciprocal,
    "square": lambda values: np.square,
    "exp": _exponential_of,
    "hinge": _hinge_of,
    "queue": lambda values: lambda now: now / (1 - now),
}


def chain_of(steps: Sequence[str], values: np.ndarray) -> Callable[[np.ndarray], np.ndarray]:
    """The chain of `steps`, its constants learned from `values`, as one function."""
    fitted = []
    for name in steps:
        step = STEPS[name](values)
        values = step(values)
        fitted.append(step)

    def chained(now: np.ndarray) -> np.ndarray:
        for step in fitted:
            now = step(now)
        return now

    return chained


def _chain_breaks_of(steps: Sequence[str], values: np.ndarray) -> list[tuple[str, float]]:
    """The bend a chain's hinge makes: always at the median of the column itself, since every
    step before it keeps or turns the order of the values."""
    if "hinge" not in steps:
        return []
    return [("bend", float(np.median(values)))]


# --- Stretches of line ------------------------------------------------------------------------


def _stretches_of(relation: Relation, values: np.ndarray
                  ) -> tuple[Callable[[np.ndarray], np.ndarray], list[tuple[str, float]]]:
    """The relation's stretches of line as one function, and the kind and value of each
    break. The first stretch starts at the 1st percentile and the last ends at the 99th, and
    both go on past those."""
    edges = np.percentile(values, [1, *relation.places, 99])
    heights = np.array(relation.heights, dtype=float)
    slopes = (heights[:, 1] - heights[:, 0]) / np.diff(edges)
    inner = edges[1:-1]

    def stretched(now: np.ndarray) -> np.ndarray:
        at = np.searchsorted(inner, now)
        return heights[at, 0] + slopes[at] * (now - edges[at])

    kinds = np.where(heights[:-1, 1] == heights[1:, 0], "bend", "jump")
    return stretched, list(zip(kinds.tolist(), inner.tolist(), strict=True))


# --- The truth ------------------------------------------------------------------------------


def _drawn_relations_of(plan: Plan, rng: np.random.Generator) -> tuple[Relation, ...]:
    """The plan's relations, the columns of the one it leaves open drawn from its choices."""
    if not plan.choices:
        return plan.relations
    columns = plan.choices[rng.integers(len(plan.choices))]
    return (replace(plan.relations[0], columns=columns),)


def _columns_read_by(relation: Relation) -> list[str]:
    """The number columns a relation reads, the second Predictor that counts too last."""
    names = list(relation.columns)
    if relation.also:
        names.append(relation.also)
    return names


def _names_of(plan: Plan, relations: tuple[Relation, ...], rng: np.random.Generator
              ) -> tuple[list[str], str]:
    """The Study's columns: the number columns its relations read, one of
    `BACKGROUND_COLUMNS`, others to make `NUMBERS_IN_A_STUDY`, then its categories, and the date
    where the days may differ. With them, the one a `background` line is planted in."""
    needed = []
    for relation in relations:
        needed += _columns_read_by(relation)
    if plan.split:
        needed += ["order_volume", "back_orders", "staff_hours"]
    if "store" in plan.split:
        needed.append("store_size")
    unread = [name for name in BACKGROUND_COLUMNS if name not in needed]
    background_column = str(rng.choice(unread))
    needed = list(dict.fromkeys([*needed, background_column]))
    others = [name for name in (*NUMBER_SHAPES, *OWN_SHAPES) if name not in needed]
    count = max(NUMBERS_IN_A_STUDY - len(needed), 0)
    drawn = rng.choice(others, size=count, replace=False).tolist()
    categories = ["channel", "rush", "store" if "store" in plan.split else "site"]
    if "weekend" in plan.split:
        categories.append("order_date")
    return [*sorted([*needed, *drawn]), *categories], background_column


def _segments_of(plan: Plan, relations: tuple[Relation, ...], rng: np.random.Generator
                 ) -> tuple[PlantedSegment, ...]:
    """The planted Segments, one for each relation: the stores dealt out by the seed, the
    weekdays and the weekend, or both. Empty where every row follows the same relation."""
    if len(relations) < 2:
        return ()
    mixed = rng.permutation(STORES).tolist()
    days = {"weekdays": {"order_date": WEEKDAYS}, "weekend": {"order_date": WEEKEND}}
    if plan.split == "weekend":
        where = days
    elif plan.split == "store":
        where = {f"stores {number + 1}": {"store": tuple(sorted(mixed[number::len(relations)]))}
                 for number in range(len(relations))}
    else:
        first = {"store": tuple(sorted(mixed[0::2]))}
        others = {"store": tuple(sorted(mixed[1::2]))}
        where = {"stores 1": first}
        where |= {f"stores 2, {name}": others | levels for name, levels in days.items()}
    return tuple(PlantedSegment(name=name, where=levels, predictors=relation.columns)
                 for (name, levels), relation in zip(where.items(), relations, strict=True))


def _signal_of(table: pd.DataFrame, relations: tuple[Relation, ...],
               segments: tuple[PlantedSegment, ...], store_levels: dict[str, float]
               ) -> tuple[Callable[[pd.DataFrame], np.ndarray], tuple[Break, ...]]:
    """The planted relations as one function of any rows, and where they break."""
    if not relations:
        return lambda now: np.zeros(len(now)), ()
    curves, breaks = [], []
    names = [segment.name for segment in segments] if segments else [""]
    for relation, name in zip(relations, names, strict=True):
        curve, found = _curve_of(relation, table, name, store_levels)
        curves.append(curve)
        breaks += found
    if not segments:
        return curves[0], tuple(breaks)

    def joined(now: pd.DataFrame) -> np.ndarray:
        signal = np.zeros(len(now))
        for segment, curve in zip(segments, curves, strict=True):
            rows = segment.rows_of(now)
            signal[rows] = curve(now[rows])
        return signal

    return joined, tuple(breaks)


def _curve_of(relation: Relation, table: pd.DataFrame, segment: str,
              store_levels: dict[str, float]
              ) -> tuple[Callable[[pd.DataFrame], np.ndarray], list[Break]]:
    """One relation as a function of any rows, with mean 0 and variance 1 over `table`, and
    its breaks. `store_levels` are the stores' own levels, where the relation has them."""
    read = _reader_of(relation, table)
    values = read(table)
    if relation.places:
        curve_of_values, found_breaks = _stretches_of(relation, values)
    else:
        curve_of_values = chain_of(relation.steps, values)
        found_breaks = _chain_breaks_of(relation.steps, values)
    curve = _standardized(lambda now: curve_of_values(read(now)), table)
    if relation.also:
        first = curve
        second = _standardized(lambda now: now[relation.also].to_numpy(), table)
        curve = _standardized(
            lambda now: first(now) + relation.also_weight * second(now), table)
    if relation.store_levels:
        line = curve
        level = _standardized(lambda now: now["store"].map(store_levels).to_numpy(), table)
        curve = _standardized(lambda now: line(now) + level(now), table)
    breaks = [Break(kind=kind, value=value, segment=segment,
                    percentile=float(100 * np.mean(values <= value)))
              for kind, value in found_breaks]
    if relation.by_site:
        breaks = [Break(kind=item.kind, value=item.value * peak, percentile=item.percentile,
                        segment=site) for item in breaks for site, peak in SITE_PEAKS.items()]
    return curve, breaks


def _reader_of(relation: Relation, table: pd.DataFrame
               ) -> Callable[[pd.DataFrame], np.ndarray]:
    """What the relation reads of any rows: its column, the column over its site's usual peak,
    or the first column over the second. A size below the line nearer 0 than the lowest 1 in
    100 ordinary ones (neither 0 nor tiny) counts as that one, with its own sign, so a 0 is a
    high ratio. This holds in a ratio with no low value planted too: its highest values are
    held down there, so the plain ratio of the two columns isn't quite the truth."""
    first = relation.columns[0]
    if relation.by_site:
        return lambda now: (now[first] / now["site"].map(SITE_PEAKS)).to_numpy(dtype=float)
    if len(relation.columns) == 1:
        return lambda now: now[first].to_numpy(dtype=float)
    second = relation.columns[1]
    sizes = table[second].abs().to_numpy()
    floor = np.quantile(sizes[sizes > np.median(sizes) / 100], 0.01)

    def divided(now: pd.DataFrame) -> np.ndarray:
        below = now[second].to_numpy(dtype=float)
        sign = np.where(below < 0, -1.0, 1.0)
        return now[first].to_numpy(dtype=float) / (sign * np.maximum(np.abs(below), floor))

    return divided


def _standardized(curve: Callable[[pd.DataFrame], np.ndarray], table: pd.DataFrame
              ) -> Callable[[pd.DataFrame], np.ndarray]:
    """`curve` moved and scaled to mean 0 and variance 1 over `table`."""
    values = curve(table)
    centre, spread = values.mean(), values.std()
    return lambda now: (curve(now) - centre) / spread


def _mean_of(table: pd.DataFrame, signal_of: Callable[[pd.DataFrame], np.ndarray],
             share: float, background_column: str, background: float
             ) -> Callable[[pd.DataFrame], np.ndarray]:
    """What the Target, or the number it is cut from, is on average at any rows."""
    line = _standardized(lambda now: now[background_column].to_numpy(dtype=float), table)
    return lambda now: (np.sqrt(share) * signal_of(now)
                        + np.sqrt(background) * line(now))


def _chance_of(mean_of: Callable[[pd.DataFrame], np.ndarray], cut: float, spread: float
               ) -> Callable[[pd.DataFrame], np.ndarray]:
    """The chance that a row's number, its mean with normal errors, is above `cut`."""
    return lambda now: stats.norm.cdf((mean_of(now) - cut) / spread)


# --- The columns and the errors -------------------------------------------------------------


def _all_columns_of(units: np.ndarray, rng: np.random.Generator, *, repeat: bool
                    ) -> dict[str, np.ndarray]:
    """Every column a Study can hold. With `repeat`, each row of a Unit takes the Unit's own
    value of `UNIT_COLUMNS` and of about half of the other number columns."""
    columns = _drawn_columns_of(len(units), rng)
    if not repeat:
        return columns
    own = _drawn_columns_of(int(units[-1]) + 1, rng)
    for name in columns:
        is_number = name in NUMBER_SHAPES or name in OWN_SHAPES
        if name in UNIT_COLUMNS or (is_number and rng.random() < 0.5):
            columns[name] = own[name][units]
    return columns


def _drawn_columns_of(rows: int, rng: np.random.Generator) -> dict[str, np.ndarray]:
    """Every column a Study can hold, each row drawn by itself."""
    columns = columns_of(rows, rng)
    peaks = pd.Series(columns["site"]).map(SITE_PEAKS).to_numpy(dtype=float)
    stores = rng.integers(len(STORES), size=rows)
    days = np.minimum(rng.geometric(0.15, rows), MOST_DAYS_AVERAGED)
    loads = rng.beta(2.0, 2.0, (rows, MOST_DAYS_AVERAGED))
    is_averaged = np.arange(MOST_DAYS_AVERAGED) < days[:, None]
    return columns | {
        "back_orders": rng.negative_binomial(2, 0.2, rows).astype(float),
        "busy_share": 0.97 * rng.beta(2.0, 1.5, rows),
        "order_volume": np.round(rng.lognormal(5, 0.35, rows)),
        "staff_hours": rng.gamma(6, 6, rows),
        "units_in_work": peaks * rng.beta(3.0, 2.0, rows),
        "days_averaged": days.astype(float),
        "load_averaged": (loads * is_averaged).sum(axis=1) / days,
        "store": np.array(STORES)[stores],
        "store_size": np.round(rng.lognormal(6, 0.5, len(STORES)))[stores],
        "order_date": FIRST_DAY + rng.integers(DAYS, size=rows).astype("timedelta64[D]"),
    }


def _lowered(values: np.ndarray, low: str, rng: np.random.Generator) -> np.ndarray:
    """`values` with the share of rows `LOW_SHARES` gives made 0, tiny or negative."""
    share = LOW_SHARES[low]
    if low == "negative":
        return np.where(rng.random(len(values)) < share, -values, values)
    return with_low_values(values, share if low == "zeros" else 0.0,
                           share if low == "tiny" else 0.0, rng)


def _errors_of(noise: str, units: np.ndarray, spreads_with: np.ndarray, rng: np.random.Generator
               ) -> np.ndarray:
    """What no column holds, with mean 0 and variance 1. The rows of a Unit share
    `UNIT_SHARE` of its variance where Units have several."""
    rows = len(units)
    unit_count = int(units[-1]) + 1
    if noise == "spreading":
        spread = np.where(spreads_with > np.quantile(spreads_with, 0.7), SPREADING, 1.0)
        errors = noise_of("normal", rng, rows) * spread / np.sqrt(np.mean(spread ** 2))
    else:
        errors = noise_of(noise, rng, rows)
    if unit_count == rows:
        return errors
    shared = noise_of(noise if noise == "skewed" else "normal", rng, unit_count)
    return np.sqrt(UNIT_SHARE) * shared[units] + np.sqrt(1 - UNIT_SHARE) * errors
