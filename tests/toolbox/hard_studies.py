"""Seeded synthetic Studies made to break a model search, never real data, each with a truth a
scorer can read.

`hard_study` makes one Study from one of `PLANS`. They go further than those of
tests/toolbox/adversarial_studies.py: transforms round a combination of columns, up to six
effects at once, effects no column shows by itself, columns that change or fail over time, and
tables that only look as if something is there. It takes that file's columns and errors as they
are, and changes nothing in it. tests/toolbox/test_hard_studies.py holds what each plan
promises, and tests/toolbox/hard_checks.py measures whether a plan is fair and looks for the
worst table.

**Half of the families are sealed** (`SEALED`): no search or general model is run on them until
the last check, so that a better search can be told from one that learned the tables. A sealed
plan is made only with `open_sealed=True`.

**A family changes one thing at a time.** With one seed, every plan has the same columns and the
same errors, but for what the plan is about. Rows are in time order: Training, Validation,
Confirmation, then fresh rows.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd
from scipy import stats

from adversarial_studies import (
    STORES, WEEKDAYS, WEEKEND, PlantedSegment, _drawn_columns_of, _errors_of,
)
from nested_forms import (
    Form, above, chosen, crowded, gap, known, less, line, log, missing, over, past, plus, queue,
    root, scaled_by, times, total, turned,
)

FRESH = 2000
# Validation and Confirmation, each as a share of the Training rows.
HELD_BACK = 0.3
NUMBERS_IN_A_STUDY = 8
CATEGORIES = ("carrier", "channel", "store", "cold_day", "new_driver", "night_shift")
CARRIERS = ("Aspen", "Birch", "Cedar")
# Number columns no plan plants anything in, which fill a Study up to `NUMBERS_IN_A_STUDY`.
ORDINARY = ("change", "defects", "items", "pressure", "price", "staff_absent", "temperature",
            "yield_percent")
# How a three-class Target is cut from the number under it: 5 to 3 to 2.
CLASSES = ("low", "middle", "high")
CLASS_CUTS = (0.5, 0.8)
MISSING_SHARE = 0.13
NEW_STORE = "store-13"
NEW_STORE_SHARE = 0.18
# How far a working meter is from the signal, over the signal's own spread.
METER_ERROR = 0.35
# What a drifting volume is multiplied by, from the first row to the last.
DRIFT = (0.6, 1.6)


@dataclass(frozen=True, kw_only=True)
class Effect:
    """One relation the Target follows, and how much it counts beside the others. Below 0, the
    Target falls where it rises."""

    form: Form
    weight: float = 1.0


@dataclass(frozen=True, kw_only=True)
class Rule:
    """What the rows named by `where` follow: the levels of each column that make a row one of
    them, or "first half" or "second half" of the stores, dealt out by the seed."""

    effects: tuple[Effect, ...]
    name: str = ""
    where: dict[str, tuple[str | bool, ...]] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class Plan:
    """What a Study plants, and what is odd about its columns. `beside` are columns that tempt a
    search and count for nothing. `errors` is "normal", "heavy", "skewed" or "fanning" (they
    spread as order_volume grows). `meter_fails` names the first part where the meter is
    broken, "never" for one that works. `useful` puts the planted numbers "first" or "last"."""

    rules: tuple[Rule, ...] = ()
    beside: tuple[str, ...] = ()
    errors: str = "normal"
    idle: int = 0
    useful: str = ""
    rows_a_unit: int = 1
    group: float | None = None
    missing: bool = False
    drift: bool = False
    new_store: bool = False
    meter_fails: str = ""
    store_levels: bool = False


@dataclass(frozen=True, kw_only=True)
class Family:
    """Plans that ask one question. Its `kind` and `difficulty` pair it with another family,
    one of which is sealed."""

    asks: str
    kind: str
    difficulty: str
    plans: dict[str, Plan]


@dataclass(frozen=True, kw_only=True)
class Settings:
    """What a hunt for the worst table may turn. `share` is the part of the Target's variance
    the plan explains, `shift` moves every break by that share of the rows, `together` is
    how closely the planted columns go with the first, and `group` is a small group's share."""

    share: float = 0.2
    shift: float = 0.0
    together: float = 0.0
    group: float | None = None


@dataclass(frozen=True, kw_only=True)
class PlacedBreak:
    """Where a relation changes: its `kind` ("bend" or "jump"), `of` what in words, at which
    `value` and percentile of it, and in which Segment ("" for all rows)."""

    kind: str
    of: str
    value: float
    percentile: float
    segment: str = ""


@dataclass(frozen=True, kw_only=True)
class HardTruth:
    """What was planted, in words (`says`) and as functions of any rows. `signal_of` gives the
    curve, with mean 0 and variance 1 over the Study. `expected_of` gives the Target's true
    mean, its chance of a yes, or a column of chances for each of `CLASSES`. `rules` are the
    plan's, with the stores dealt out and the breaks where the settings put them."""

    plan: str
    says: str
    predictors: tuple[str, ...]
    breaks: tuple[PlacedBreak, ...]
    segments: tuple[PlantedSegment, ...]
    rules: tuple[Rule, ...]
    signal_of: Callable[[pd.DataFrame], np.ndarray]
    expected_of: Callable[[pd.DataFrame], np.ndarray]

    def segment_of(self, table: pd.DataFrame) -> np.ndarray:
        """The name of each row's Segment, "" where there is none."""
        names = np.full(len(table), "", dtype=object)
        for segment in self.segments:
            names[segment.rows_of(table)] = segment.name
        return names


@dataclass(frozen=True, kw_only=True)
class HardStudy:
    """One Study: its `table` (every Predictor, then the Target `value`), each row's Unit, the
    rows of each part, and the truth."""

    table: pd.DataFrame
    units: np.ndarray
    parts: dict[str, slice]
    truth: HardTruth

    def part(self, name: str) -> pd.DataFrame:
        """The rows of one part."""
        return self.table.iloc[self.parts[name]]


# --- The families ----------------------------------------------------------------------------


RATE = over("order_volume", "staff_hours")
LOAD = over(total("order_volume", "returns_due"), "staff_hours")
MONEY_RATE = log(over("amount", "hours"))
BOTH_MONEY_RATE = log(over(total("amount", "amount_second"), "hours"))
WALK = times("lines_picked", "walk_metres")
LONG_WALK = root(past(WALK, 0.6))
CROWDING = crowded(over("pickers", "aisles"), 0.4)
OUTPUT = times("pickers", CROWDING)
VOLUME = line("order_volume")
PALLETS = line("pallets")


def _all_rows(*forms: Form) -> tuple[Rule, ...]:
    """One rule for every row, each form counting alike."""
    return (Rule(effects=tuple(Effect(form=form) for form in forms)),)


def _kinds(first: Form, second: Form, weekend: Form | None = None) -> tuple[Rule, ...]:
    """Half the stores follow the first form and the others the second, or at the weekend
    another."""
    halves = [{"store": ("first half",)}, {"store": ("second half",)}]
    rules = [Rule(name="stores 1", where=halves[0], effects=(Effect(form=first),))]
    if weekend is None:
        return (*rules, Rule(name="stores 2", where=halves[1], effects=(Effect(form=second),)))
    for name, days, form in (("weekdays", WEEKDAYS, second), ("weekend", WEEKEND, weekend)):
        rules.append(Rule(name=f"stores 2, {name}", where=halves[1] | {"order_date": days},
                          effects=(Effect(form=form),)))
    return tuple(rules)


def _by_flag(flag: str, on: tuple[Effect, ...], off: tuple[Effect, ...],
             names: tuple[str, str]) -> tuple[Rule, ...]:
    return tuple(Rule(name=name, where={flag: (value,)}, effects=effects)
                 for name, value, effects in zip(names, (True, False), (on, off), strict=True))


def _carriers(form: Form) -> tuple[Rule, ...]:
    """The form rising with the first carrier, counting for nothing with the second, and
    falling with the third."""
    return tuple(Rule(name=name, where={"carrier": (name,)},
                      effects=(Effect(form=form, weight=weight),))
                 for name, weight in zip(CARRIERS, (1.0, 0.0, -1.0), strict=True))


SEVERAL = (past(RATE, 0.8), LONG_WALK, past("busy_share", 0.7), over("pallets", "doors_open"),
           above("age_days", 0.75), past(plus("planned_minutes", "hours"), 0.5))
SMALL_GROUP = _by_flag("hazardous", (Effect(form=PALLETS),), (Effect(form=VOLUME),),
                       ("the group", "the rest"))
SCANNED = (Effect(form=known("order_volume")), Effect(form=missing("order_volume")))
SCANNED_OTHERWISE = (SCANNED[0], replace(SCANNED[1], weight=-1.0))

FAMILIES = {
    # A transform round a combination of columns.
    "rate": Family(asks="a bend in a ratio, and transforms round it", kind="nested",
                   difficulty="one relation", plans={
        "rate, 1 deep": Plan(rules=_all_rows(past(MONEY_RATE, 0.4))),
        "rate, 2 deep": Plan(rules=_all_rows(root(past(MONEY_RATE, 0.4)))),
        "rate, 3 deep": Plan(rules=_all_rows(root(past(BOTH_MONEY_RATE, 0.4))))}),
    "queue": Family(asks="a load over what is left of it, where the load is itself worked out",
                    kind="nested", difficulty="one relation", plans={
        "queue, 1 deep": Plan(rules=_all_rows(queue(RATE))),
        "queue, 2 deep": Plan(rules=_all_rows(queue(LOAD))),
        "queue, 3 deep": Plan(rules=_all_rows(over(queue(LOAD), "doors_open")))}),
    "product": Family(asks="the root of a product, and what is made of it", kind="nested",
                      difficulty="a turning relation", plans={
        "product, 1 deep": Plan(rules=_all_rows(past(WALK, 0.8))),
        "product, 2 deep": Plan(rules=_all_rows(root(past(WALK, 0.8)))),
        "product, 3 deep": Plan(rules=_all_rows(
            root(past(over(WALK, "staff_hours"), 0.8))))}),
    "crowding": Family(asks="output that turns down once pickers fill the aisles",
                       kind="nested", difficulty="a turning relation", plans={
        "crowding, 1 deep": Plan(rules=_all_rows(CROWDING)),
        "crowding, 2 deep": Plan(rules=_all_rows(OUTPUT)),
        "crowding, 3 deep": Plan(rules=_all_rows(past(OUTPUT, 0.5)))}),
    "sum": Family(asks="a bend in a sum that neither of its columns shows", kind="nested",
                  difficulty="a hidden break", plans={
        "sum, 1 deep": Plan(rules=_all_rows(past(plus("order_volume", "pallets"), 0.6))),
        "sum, 2 deep": Plan(rules=_all_rows(root(past(plus("order_volume", "pallets"), 0.6)))),
        "sum, 3 deep": Plan(rules=_all_rows(
            over(root(past(plus("order_volume", "pallets"), 0.4)), "doors_open")))}),
    "moving break": Family(asks="a break whose place another column moves", kind="nested",
                           difficulty="a hidden break", plans={
        "moving break, by shift": Plan(rules=_by_flag(
            "night_shift", (Effect(form=past("busy_share", 0.35)),),
            (Effect(form=past("busy_share", 0.8)),), ("night", "day"))),
        "moving break, by staff": Plan(rules=_all_rows(
            past(less("busy_share", "staff_hours"), 0.6))),
        "moving break, by a rate": Plan(rules=_all_rows(
            root(past(plus("busy_share", RATE), 0.4))))}),
    "kinds inside kinds": Family(asks="a chain of its own in each Segment", kind="nested",
                                 difficulty="several relations", plans={
        "kinds inside kinds, 2": Plan(rules=_kinds(past(RATE, 0.8), LONG_WALK)),
        "kinds inside kinds, 3": Plan(rules=_kinds(past(RATE, 0.8), LONG_WALK, OUTPUT)),
        "kinds inside kinds, 3 deep": Plan(rules=_kinds(
            root(past(MONEY_RATE, 0.4)), over(queue(LOAD), "doors_open"),
            root(past(over(WALK, "staff_hours"), 0.8))))}),
    "several at once": Family(asks="two, four or six effects in one table", kind="nested",
                              difficulty="several relations", plans={
        f"several at once, {count}": Plan(rules=_all_rows(*SEVERAL[:count]))
        for count in (2, 4, 6)}),
    # A plain relation that something hides.
    "parity": Family(asks="flags that only count together", kind="hidden",
                     difficulty="no sign at the start", plans={
        "parity, two flags": Plan(rules=_all_rows(
            turned("order_volume", "night_shift", "cold_day"))),
        "parity, three flags": Plan(rules=_all_rows(
            turned("order_volume", "night_shift", "cold_day", "new_driver"))),
        "parity, two numbers": Plan(rules=_all_rows(
            turned("order_volume", above("busy_share", 0.5), above("age_days", 0.5)))),
        "parity, flags choose the driver": Plan(rules=_all_rows(
            chosen("order_volume", "pallets", "night_shift", "cold_day")))}),
    "small group": Family(asks="a few rows with a driver of their own", kind="hidden",
                          difficulty="no sign at the start", plans={
        f"small group, {100 * share:g}%": Plan(rules=SMALL_GROUP, group=share)
        for share in (0.1, 0.03, 0.015)}),
    "reversed slopes": Family(asks="a relation that turns round by carrier or store",
                              kind="hidden", difficulty="a category explains it", plans={
        "reversed slopes, by carrier": Plan(rules=_carriers(VOLUME)),
        "reversed slopes, a bend by carrier": Plan(rules=_carriers(past(RATE, 0.8))),
        "reversed slopes, by store": Plan(rules=(
            Rule(name="stores 1", where={"store": ("first half",)},
                 effects=(Effect(form=past(RATE, 0.8)),)),
            Rule(name="stores 2", where={"store": ("second half",)},
                 effects=(Effect(form=past(RATE, 0.8), weight=-1.0),))))}),
    "missing": Family(asks="missing values that mean something", kind="hidden",
                      difficulty="a category explains it", plans={
        "missing, one meaning": Plan(missing=True, rules=(Rule(effects=SCANNED),)),
        "missing, two meanings": Plan(missing=True, rules=(
            Rule(name="stores 1", where={"store": ("first half",)}, effects=SCANNED),
            Rule(name="stores 2", where={"store": ("second half",)},
                 effects=SCANNED_OTHERWISE)))}),
    "drift": Family(asks="rows that change after Training", kind="hidden",
                    difficulty="later rows differ", plans={
        "drift, past the break": Plan(drift=True, rules=_all_rows(past(RATE, 0.8))),
        "drift, and a new store": Plan(drift=True, new_store=True,
                                       rules=_kinds(VOLUME, past(RATE, 0.8)))}),
    "failing meter": Family(asks="a near copy of the signal that stops working", kind="hidden",
                            difficulty="later rows differ", plans={
        f"failing meter, {when}": Plan(meter_fails=part, beside=("wait_meter",),
                                       rules=_all_rows(root(past(RATE, 0.6))))
        for when, part in (("never", "never"), ("from Validation", "validation"),
                           ("on fresh rows", "fresh"))}),
    "close columns": Family(asks="columns that go together closely", kind="hidden",
                            difficulty="noise in the way", plans={
        "close columns, one counts": Plan(beside=("orders_promised",),
                                          rules=_all_rows(past("order_volume", 0.6))),
        "close columns, the gap counts": Plan(
            rules=_all_rows(past(gap("actual_minutes", "planned_minutes"), 0.6)))}),
    "long tails": Family(asks="errors with a long tail", kind="hidden",
                         difficulty="noise in the way", plans={
        "long tails, both ways": Plan(errors="heavy", rules=_all_rows(root(past(RATE, 0.6)))),
        "long tails, one way": Plan(errors="skewed", rules=_all_rows(root(past(RATE, 0.6))))}),
    "idle columns": Family(asks="many columns that hold nothing", kind="hidden",
                           difficulty="columns in the way", plans={
        f"idle columns, {count}": Plan(idle=count, rules=_all_rows(past(RATE, 0.8), LONG_WALK))
        for count in (20, 100)}),
    "column order": Family(asks="the same table with its columns moved", kind="hidden",
                           difficulty="columns in the way", plans={
        f"column order, useful {where}": Plan(idle=10, useful=where,
                                              rules=_all_rows(root(past(RATE, 0.6))))
        for where in ("first", "last")}),
    # Nothing of what it looks like.
    "a bend faked": Family(asks="an average over few days", kind="nothing",
                           difficulty="a false shape", plans={
        "a bend faked, by averages": Plan(rules=(Rule(effects=(
            Effect(form=line("load_averaged")),
            Effect(form=line("days_averaged"), weight=1.5))),))}),
    "a curve faked": Family(asks="errors that spread", kind="nothing",
                            difficulty="a false shape", plans={
        "a curve faked, by errors that spread": Plan(errors="fanning",
                                                     rules=_all_rows(VOLUME))}),
    "a Segment faked": Family(asks="store levels that go with the driver", kind="nothing",
                              difficulty="a false find", plans={
        "a Segment faked, by store levels": Plan(store_levels=True,
                                                 rules=_all_rows(VOLUME))}),
    "nothing": Family(asks="no relation at all", kind="nothing", difficulty="a false find",
                      plans={
        "nothing, plain": Plan(),
        "nothing, 100 idle columns": Plan(idle=100),
        "nothing, 4 rows a Unit": Plan(rows_a_unit=4)}),
}
PLANS = {name: plan for family in FAMILIES.values() for name, plan in family.plans.items()}

# The families two by two, alike in kind and difficulty. One coin a pair, thrown with seed 46,
# says which is sealed: heads the second. Fixed before any search was run on any of them.
PAIRS = (("rate", "queue"), ("product", "crowding"), ("sum", "moving break"),
         ("kinds inside kinds", "several at once"), ("parity", "small group"),
         ("reversed slopes", "missing"), ("drift", "failing meter"),
         ("close columns", "long tails"), ("idle columns", "column order"),
         ("a bend faked", "a curve faked"), ("a Segment faked", "nothing"))
_COINS = np.random.default_rng(46).integers(2, size=len(PAIRS)).tolist()
SEALED = tuple(pair[coin] for pair, coin in zip(PAIRS, _COINS, strict=True))


def is_sealed(plan: str) -> bool:
    """Whether the plan's family is one no search may be run on yet."""
    return any(plan in FAMILIES[name].plans for name in SEALED)


def open_plans() -> list[str]:
    """The plans anyone may tune a search on."""
    return [plan for plan in PLANS if not is_sealed(plan)]


# --- Making a Study --------------------------------------------------------------------------


def hard_study(seed: int | Sequence[int], *, plan: str, training: int = 5000,
               settings: Settings | None = None, target_type: str = "numeric",
               yes_share: float = 0.5, open_sealed: bool = False) -> HardStudy:
    """One Study with `training` Training rows, the same for the same `seed`.

    The Target is a number, a yes/no ("boolean", `yes_share` of the rows a yes) or three classes
    ("categorical"), the last two cut from the number. A sealed plan is refused unless
    `open_sealed` says that this is the last check, or a check of the plan with no search in
    it."""
    if is_sealed(plan) and not open_sealed:
        raise ValueError(f"The plan {plan!r} is sealed. No search may be run on it yet.")
    chosen_plan, settings = PLANS[plan], settings or Settings()
    if target_type != "numeric" and chosen_plan.errors != "normal":
        raise ValueError("Errors that aren't normal are for a number Target.")
    streams = [np.random.default_rng(part) for part in np.random.SeedSequence(seed).spawn(5)]
    parts = _parts_of(training, chosen_plan.rows_a_unit)
    rows = parts["fresh"].stop
    units = np.arange(rows) // chosen_plan.rows_a_unit
    rules = _settled_rules_of(chosen_plan, settings, streams[0])
    columns, levels = _columns_of(chosen_plan, rules, settings, units, parts, streams[1])
    whole = pd.DataFrame(columns)
    segments = tuple(PlantedSegment(name=rule.name, where=rule.where,
                                    predictors=_columns_read_by((rule,)))
                     for rule in rules if rule.where)
    signal_of = _signal_of(whole, rules, segments, levels)
    if chosen_plan.meter_fails:
        whole["wait_meter"] = _meter_of(signal_of(whole), chosen_plan.meter_fails, parts,
                                        streams[2])
    table = whole[_names_of(chosen_plan, rules, streams[3])].copy()
    share = settings.share if rules else 0.0
    errors = _hard_errors_of(chosen_plan.errors, units, whole["order_volume"], streams[4])
    spread = np.sqrt(1 - share)
    latent = np.sqrt(share) * signal_of(table) + spread * errors
    table["value"], expected_of = _target_of(latent, signal_of, share, target_type, yes_share)
    return HardStudy(table=table, units=units, parts=parts, truth=HardTruth(
        plan=plan, says=_says_of(rules, chosen_plan), predictors=_columns_read_by(rules),
        breaks=_breaks_of(rules, table), segments=segments, rules=rules, signal_of=signal_of,
        expected_of=expected_of))


def _parts_of(training: int, rows_a_unit: int) -> dict[str, slice]:
    """The rows of each part in time order, no Unit in two of them."""
    held = int(training * HELD_BACK) // rows_a_unit * rows_a_unit
    ends = np.cumsum([0, training, held, held, FRESH]).tolist()
    names = ("training", "validation", "confirmation", "fresh")
    return {name: slice(*ends[i:i + 2]) for i, name in enumerate(names)}


def _settled_rules_of(plan: Plan, settings: Settings, rng: np.random.Generator
                      ) -> tuple[Rule, ...]:
    """The plan's rules with the stores dealt out by the seed and every break moved by the
    settings' shift."""
    mixed = rng.permutation(STORES).tolist()
    halves = {"first half": tuple(sorted(mixed[::2])),
              "second half": tuple(sorted(mixed[1::2]))}
    settled = []
    for rule in plan.rules:
        where = {column: halves.get(levels[0], levels) for column, levels in rule.where.items()}
        effects = tuple(replace(effect, form=effect.form.with_breaks_moved(settings.shift))
                        for effect in rule.effects)
        settled.append(replace(rule, where=where, effects=effects))
    return tuple(settled)


def _columns_read_by(rules: tuple[Rule, ...]) -> tuple[str, ...]:
    """Every column the rules' relations read, each once and in their order."""
    found: list[str] = []
    for rule in rules:
        for effect in rule.effects:
            found += effect.form.columns()
    return tuple(dict.fromkeys(found))


def _says_of(rules: tuple[Rule, ...], plan: Plan) -> str:
    """The whole truth in words."""
    said = []
    for rule in rules:
        effects = [f"{effect.weight:+g} of {effect.form.says()}" for effect in rule.effects]
        said.append(f"{rule.name or 'every row'} follows {', and '.join(effects)}")
    if plan.store_levels:
        said.append("each store has a level of its own")
    return "; ".join(said) or "the Target follows no column"


def _names_of(plan: Plan, rules: tuple[Rule, ...], rng: np.random.Generator) -> list[str]:
    """The Study's columns: the numbers its plan is about and ordinary ones, shuffled together,
    then the categories and flags. `useful` puts the planted
    ones at one end of the numbers instead."""
    flags_and_kinds = [*CATEGORIES]
    if plan.group is not None:
        flags_and_kinds.append("hazardous")
    if any("order_date" in rule.where for rule in rules):
        flags_and_kinds.append("order_date")
    planted = [name for name in (*_columns_read_by(rules), *plan.beside)
               if name not in flags_and_kinds]
    count = max(NUMBERS_IN_A_STUDY - len(planted), 0)
    others = [*rng.permutation(ORDINARY)[:count].tolist(), *_idle_names_of(plan)]
    if plan.useful == "last":
        numbers = [*others, *planted]
    elif plan.useful == "first":
        numbers = [*planted, *others]
    else:
        numbers = sorted([*planted, *others])
    return [*numbers, *flags_and_kinds]


def _idle_names_of(plan: Plan) -> list[str]:
    return [f"sensor_{number:03d}" for number in range(1, plan.idle + 1)]


# --- The columns -----------------------------------------------------------------------------


def _columns_of(plan: Plan, rules: tuple[Rule, ...], settings: Settings, units: np.ndarray,
                parts: dict[str, slice], rng: np.random.Generator
                ) -> tuple[dict[str, np.ndarray], dict[str, float]]:
    """Every column a Study of this plan can hold, a Unit's rows alike, and each store's own
    level where the plan has them."""
    count = int(units[-1]) + 1
    streams = [np.random.default_rng(part) for part in rng.bit_generator.seed_seq.spawn(4)]
    columns = _drawn_columns_of(count, streams[0]) | _more_columns_of(count, streams[1])
    planted = [name for name in _columns_read_by(rules)
               if name in columns and columns[name].dtype == float]
    _put_together(columns, planted, settings.together, streams[2])
    group = plan.group if settings.group is None else settings.group
    if plan.group is not None:
        columns["hazardous"] = columns.pop("chance") < group
    levels: dict[str, float] = {}
    if plan.store_levels:
        places = (np.arange(len(STORES)) + 0.5) / len(STORES)
        levels = dict(zip(STORES, stats.norm.ppf(places), strict=True))
        level = pd.Series(columns["store"]).map(levels).to_numpy(dtype=float)
        columns["order_volume"] = columns["order_volume"] * np.exp(0.3 * level)
    if plan.drift:
        columns["order_volume"] = columns["order_volume"] * np.linspace(*DRIFT, count)
    columns |= _columns_made_from(columns, streams[3])
    if plan.missing:
        columns["order_volume"] = np.where(columns["late_scan"] < MISSING_SHARE, np.nan,
                                           columns["order_volume"])
    if plan.new_store:
        is_new = columns["late_scan"] < NEW_STORE_SHARE
        is_new[:parts["fresh"].start] = False
        columns["store"] = np.where(is_new, NEW_STORE, columns["store"])
    for number, name in enumerate(_idle_names_of(plan)):
        own = np.random.default_rng([number, *rng.bit_generator.seed_seq.generate_state(2)])
        columns[name] = own.normal(size=count) if number % 2 else own.lognormal(size=count)
    return {name: values[units] for name, values in columns.items()}, levels


def _more_columns_of(count: int, rng: np.random.Generator) -> dict[str, np.ndarray]:
    """The columns these plans add to those of adversarial_studies.py, each row by itself."""
    return {
        "returns_due": rng.lognormal(4.3, 0.6, count),
        "pallets": rng.lognormal(3, 0.5, count),
        "doors_open": rng.integers(4, 13, count).astype(float),
        "pickers": rng.integers(3, 41, count).astype(float),
        "aisles": rng.integers(4, 25, count).astype(float),
        "lines_picked": rng.lognormal(4, 0.5, count),
        "walk_metres": rng.lognormal(5, 0.5, count),
        "age_days": rng.gamma(2, 10, count),
        "planned_minutes": rng.lognormal(4.5, 0.4, count),
        "carrier": rng.choice(CARRIERS, count),
        "night_shift": rng.random(count) < 0.5,
        "cold_day": rng.random(count) < 0.5,
        "new_driver": rng.random(count) < 0.5,
        "chance": rng.random(count),
        "late_scan": rng.random(count),
    }


def _columns_made_from(columns: dict[str, np.ndarray], rng: np.random.Generator
                       ) -> dict[str, np.ndarray]:
    """The columns that nearly repeat another: orders promised beside those that came, and a
    trip's actual minutes beside the planned ones."""
    volume, planned = columns["order_volume"], columns["planned_minutes"]
    return {
        "orders_promised": np.round(volume * rng.lognormal(0, 0.14, len(volume))),
        "actual_minutes": planned + rng.normal(0, 8, len(planned)),
    }


def _put_together(columns: dict[str, np.ndarray], names: list[str], together: float,
                  rng: np.random.Generator) -> None:
    """Deal each planted column's values out again so that it goes with the first of them.
    Every column keeps its own values, and so its distribution."""
    if not together:
        return
    first = columns[names[0]]
    lead = stats.norm.ppf((stats.rankdata(first, method="ordinal") - 0.5) / len(first))
    for name in names[1:]:
        follows = together * lead + np.sqrt(1 - together ** 2) * rng.normal(size=len(lead))
        # The newest scipy gives ranks as floats, which can't be positions.
        places = stats.rankdata(follows, method="ordinal").astype(int) - 1
        columns[name] = np.sort(columns[name])[places]


def _meter_of(signal: np.ndarray, fails: str, parts: dict[str, slice],
              rng: np.random.Generator) -> np.ndarray:
    """A meter that reads the signal closely, and nothing from the first row of `fails` on."""
    error, broken = rng.normal(size=(2, len(signal)))
    works_until = len(signal) if fails == "never" else parts[fails].start
    works = np.arange(len(signal)) < works_until
    return np.where(works, signal + METER_ERROR * error, broken)


# --- The truth and the Target ----------------------------------------------------------------


def _signal_of(table: pd.DataFrame, rules: tuple[Rule, ...],
               segments: tuple[PlantedSegment, ...], levels: dict[str, float]
               ) -> Callable[[pd.DataFrame], np.ndarray]:
    """The planted relations as one function of any rows, with mean 0 and variance 1 over
    `table`. The new store has no Segment of its own: it follows the first."""
    if not rules:
        return lambda now: np.zeros(len(now))
    curves = [_curve_of(rule, table) for rule in rules]

    def joined(now: pd.DataFrame) -> np.ndarray:
        signal = curves[0](now)
        for segment, curve in zip(segments[1:], curves[1:], strict=True):
            signal = np.where(segment.rows_of(now), curve(now), signal)
        if levels:
            signal = signal + now["store"].map(levels).to_numpy(dtype=float)
        return signal

    scaled = scaled_by(joined(table))
    return lambda now: scaled(joined(now))


def _curve_of(rule: Rule, table: pd.DataFrame) -> Callable[[pd.DataFrame], np.ndarray]:
    """One rule's effects added, each on its own scale over `table` times its weight."""
    drawn = [effect.form.learned(table) for effect in rule.effects]
    scales = [scaled_by(curve(table)) for curve in drawn]

    def added(now: pd.DataFrame) -> np.ndarray:
        curve = np.zeros(len(now))
        for effect, draw, scaled in zip(rule.effects, drawn, scales, strict=True):
            curve += effect.weight * scaled(draw(now))
        return curve

    return added


def _breaks_of(rules: tuple[Rule, ...], table: pd.DataFrame) -> tuple[PlacedBreak, ...]:
    found = []
    for rule in rules:
        for effect in rule.effects:
            found += [PlacedBreak(kind=kind, of=of, value=value, percentile=100 * at,
                                  segment=rule.name)
                      for kind, of, value, at in effect.form.breaks(table)]
    return tuple(found)


def _hard_errors_of(errors: str, units: np.ndarray, volume: pd.Series, rng: np.random.Generator
                    ) -> np.ndarray:
    """What no column holds, with mean 0 and variance 1. The fanning ones spread in proportion
    to the square of the order volume."""
    if errors != "fanning":
        return _errors_of(errors, units, volume.to_numpy(), rng)
    spread = volume.to_numpy() ** 2
    return rng.normal(size=len(spread)) * spread / np.sqrt(np.mean(spread ** 2))


def _target_of(latent: np.ndarray, signal_of: Callable[[pd.DataFrame], np.ndarray],
               share: float, target_type: str, yes_share: float
               ) -> tuple[np.ndarray, Callable[[pd.DataFrame], np.ndarray]]:
    """The Target cut from the number `latent`, and its true mean or chances at any rows."""
    if target_type == "numeric":
        return latent, lambda now: np.sqrt(share) * signal_of(now)
    shares = (1 - yes_share,) if target_type == "boolean" else CLASS_CUTS
    cuts = np.quantile(latent, shares)

    def chances_past(now: pd.DataFrame) -> np.ndarray:
        gaps = (np.sqrt(share) * signal_of(now)[:, None] - cuts) / np.sqrt(1 - share)
        return stats.norm.cdf(gaps)

    if target_type == "boolean":
        return latent > cuts[0], lambda now: chances_past(now)[:, 0]
    classes = np.array(CLASSES)[np.searchsorted(cuts, latent)]
    return classes, lambda now: -np.diff(chances_past(now), axis=1, prepend=1.0, append=0.0)
