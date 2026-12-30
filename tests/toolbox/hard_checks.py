"""Whether a Study of tests/toolbox/hard_studies.py is fair, and which one is the worst.

A miss says something about a search only on a fair table. `fitted_truth` fits the planted
form's few constants on Training alone, and `caught_by` says how much of the truth that catches
on fresh rows: under `CAN_BE_DONE`, the table is too hard for anyone. `nearest_simpler` finds
the simpler form that draws the most like the planted one: past `SAME_CURVE`, a search may
rightly pick that instead. `worst_tables` turns a plan's settings one at a time to find where
any search, given as a function, falls furthest below the fitted truth.
tests/toolbox/test_hard_checks.py holds what each promises.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import permutations

import numpy as np
import pandas as pd
from scipy import stats

from hard_studies import (
    CLASSES, PLANS, Effect, HardStudy, Rule, Settings, hard_study,
)
from nested_forms import Form, known, line

CAN_BE_DONE = 80.0
SAME_CURVE = 0.98
# Where the search for a form's constants starts, and the steps it tries round the best so far.
STARTS = (0.35, 0.65)
STEPS_TRIED = (np.arange(0.05, 0.96, 0.05), np.arange(-0.04, 0.041, 0.01),
               np.arange(-0.0075, 0.0076, 0.0025))
MOST_ROUNDS = 6
# Holds the slopes of a form fitted to very few yeses. It is worth a tenth of a row.
RIDGE = 0.1
# The rows and the places the dictionary of simpler forms is drawn on.
DICTIONARY_ROWS = 2000
PLACES = np.arange(0.05, 0.96, 0.05)

Predict = Callable[[pd.DataFrame], np.ndarray]
# Takes the Training and the Validation rows, the Target `value` among them, and gives a
# function that predicts any rows: the mean, the chance of a yes, or a column of chances for
# each class.
Search = Callable[[pd.DataFrame, pd.DataFrame], Predict]


@dataclass(frozen=True, kw_only=True)
class Simpler:
    """A simpler form in words, and how closely it draws the planted curve on fresh rows."""

    says: str
    correlation: float


@dataclass(frozen=True, kw_only=True)
class Worst:
    """The settings at which a search fell furthest below the fitted truth, for one plan. The
    percent caught by each is the mean over the new seeds, and `shortfall` their difference.
    `hunted_shortfall` is what the hunt itself saw, which is partly luck."""

    plan: str
    settings: Settings
    by_the_truth: float
    by_the_search: float
    shortfall: float
    hunted_shortfall: float


def caught_by(study: HardStudy, predict: Predict, rows: np.ndarray | None = None) -> float:
    """The percent of the truth that `predict` catches on the fresh rows, or on the ones
    `rows` marks: 100 is the true function, and 0 its mean on those rows."""
    fresh = study.part("fresh")
    if rows is not None:
        fresh = fresh[rows]
    expected = study.truth.expected_of(fresh)
    missed = np.sum((predict(fresh) - expected) ** 2)
    return float(100 * (1 - missed / np.sum((expected - expected.mean(axis=0)) ** 2)))


# --- The true form, fitted -------------------------------------------------------------------


def fitted_truth(study: HardStudy) -> Predict:
    """The planted form with every constant and slope worked out on the Training rows: its
    breaks, its weights, and what each relation counts for. Which rows are in which Segment is
    told."""
    training = study.part("training")
    values = training["value"]
    if values.dtype == object or values.dtype.kind in "OUT":
        target = values.map({name: code for code, name in enumerate(CLASSES)}).to_numpy()
    else:
        target = values.to_numpy()
    design = _Design(rules=_counting(study.truth.rules),
                     by_store=PLANS[study.truth.plan].store_levels)
    return _fitted(design, training, target)


def _counting(rules: tuple[Rule, ...]) -> tuple[Rule, ...]:
    """The rules without the effects that count for nothing."""
    counting = []
    for rule in rules:
        effects = tuple(effect for effect in rule.effects if effect.weight)
        counting.append(replace(rule, effects=effects))
    return tuple(counting)


@dataclass(frozen=True, kw_only=True)
class _Design:
    """What a form's regression reads: a level and the effects of each rule, a level for each
    store, and lines in more columns."""

    rules: tuple[Rule, ...]
    by_store: bool = False
    lines: tuple[str, ...] = ()

    def constants(self) -> tuple[float, ...]:
        found: list[float] = []
        for rule in self.rules:
            for effect in rule.effects:
                found += effect.form.constants()
        return tuple(found)

    def with_constants(self, constants: Sequence[float]) -> _Design:
        left = list(constants)
        rules = []
        for rule in self.rules:
            effects = []
            for effect in rule.effects:
                count = len(effect.form.constants())
                effects.append(replace(effect, form=effect.form.with_constants(left[:count])))
                left = left[count:]
            rules.append(replace(rule, effects=tuple(effects)))
        return replace(self, rules=tuple(rules))

    def learned(self, table: pd.DataFrame, seen: dict[object, tuple] | None = None) -> Predict:
        """The columns of the regression at any rows, each on its own scale over `table`, a
        column of ones first. `seen` keeps what one search has drawn on `table`, so that only
        a form whose constant moved is drawn again."""
        seen = {} if seen is None else seen
        if "fixed" not in seen:
            fixed = self._fixed_of(table)
            seen["fixed"] = (fixed, fixed(table))
        fixed = seen["fixed"][0]
        forms = []
        for number, rule in enumerate(self.rules):
            forms += [(number, effect.form) for effect in rule.effects]
        for _, form in forms:
            if form not in seen:
                curve = form.learned(table)
                seen[form] = (curve, curve(table))

        def raw(now: pd.DataFrame) -> np.ndarray:
            is_known = now is table
            levels, inside = seen["fixed"][1] if is_known else fixed(now)
            curves = [inside[number] * (seen[form][1] if is_known else seen[form][0](now))
                      for number, form in forms]
            return np.column_stack([levels, *curves])

        given = raw(table)
        centre, spread = given.mean(axis=0), given.std(axis=0)
        centre[0], spread[spread < 1e-12] = 0, 1
        return lambda now: (raw(now) - centre) / spread

    def _fixed_of(self, table: pd.DataFrame
                  ) -> Callable[[pd.DataFrame], tuple[np.ndarray, list[np.ndarray]]]:
        """The columns no constant moves (ones, stores, lines and each other rule's level), and
        which rows follow each rule."""
        lines = [known(name).learned(table) for name in self.lines]
        stores = np.unique(table["store"])[1:].tolist() if self.by_store else []

        def fixed(now: pd.DataFrame) -> tuple[np.ndarray, list[np.ndarray]]:
            inside = _rows_of_each(self.rules, now)
            levels = [(now["store"] == store).to_numpy(dtype=float) for store in stores]
            levels += [curve(now) for curve in lines]
            return np.column_stack([np.ones(len(now)), *levels, *inside[1:]]), inside

        return fixed


def _rows_of_each(rules: tuple[Rule, ...], table: pd.DataFrame) -> list[np.ndarray]:
    """1 where a row follows the rule, else 0. The first rule has every row of no other."""
    others = []
    for rule in rules[1:]:
        inside = np.ones(len(table))
        for column, levels in rule.where.items():
            values = table[column]
            if column == "order_date":
                values = values.dt.day_name()
            inside *= values.isin(levels).to_numpy()
        others.append(inside)
    return [1 - np.sum(others, axis=0) if others else np.ones(len(table)), *others]


def _fitted(design: _Design, training: pd.DataFrame, target: np.ndarray) -> Predict:
    """The design's constants searched and its slopes fitted, by least squares for a number and
    by an ordered probit for classes, the best of `STARTS` kept."""
    count = len(design.constants())
    tries = [_fitted_from(design.with_constants([start] * count), training, target)
             for start in (STARTS if count else STARTS[:1])]
    return min(tries, key=lambda tried: tried[0])[1]


def _fitted_from(design: _Design, training: pd.DataFrame, target: np.ndarray
                 ) -> tuple[float, Predict]:
    """How badly the fit from one start misses, and its prediction."""
    if target.dtype.kind == "f":
        design = _searched(design, training, target, np.ones(len(target)))
        columns = design.learned(training)
        given = columns(training)
        slopes = _slopes_of(given, target, np.ones(len(target)))
        return float(np.sum((target - given @ slopes) ** 2)), lambda now: columns(now) @ slopes
    codes = target.astype(int)
    for _ in range(2):
        fit = _OrderedFit(design.learned(training)(training)[:, 1:], codes)
        design = _searched(design, training, *fit.straightened())
    columns = design.learned(training)
    fit = _OrderedFit(columns(training)[:, 1:], codes)

    def chances(now: pd.DataFrame) -> np.ndarray:
        found = fit.chances_at(columns(now)[:, 1:])
        return found[:, 1] if found.shape[1] == 2 else found

    return fit.loss, chances


def _searched(design: _Design, training: pd.DataFrame, target: np.ndarray, weights: np.ndarray
              ) -> _Design:
    """The design with each constant moved in turn to where a weighted regression misses least,
    first over the whole range and then in ever smaller steps, until none moves."""
    constants = list(design.constants())
    seen: dict[object, tuple] = {}

    def missed(tried: Sequence[float]) -> float:
        given = design.with_constants(tried).learned(training, seen)(training)
        gaps = target - given @ _slopes_of(given, target, weights)
        return float(np.sum(weights * gaps ** 2))

    for steps in STEPS_TRIED:
        for _ in range(MOST_ROUNDS if len(constants) > 1 else 1):
            before = list(constants)
            for place in range(len(constants)):
                values = steps if steps[0] > 0 else constants[place] + steps
                losses = {}
                for value in np.clip(values, 0.02, 0.98).tolist():
                    losses[value] = missed([*constants[:place], value, *constants[place + 1:]])
                constants[place] = min(losses, key=losses.get)
            if constants == before:
                break
    return design.with_constants(constants)


def _slopes_of(given: np.ndarray, target: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """The slopes of a weighted regression."""
    weighted = given.T * weights
    held = 1e-9 * len(target) * np.eye(given.shape[1])
    return np.linalg.solve(weighted @ given + held, weighted @ target)


class _OrderedFit:
    """An ordered probit: a normal number under the classes, cut at places it learns. With two
    classes it is the plain probit. This is how hard_studies.py makes its classes."""

    def __init__(self, given: np.ndarray, codes: np.ndarray) -> None:
        self.given, self.codes = given, codes
        self.classes = int(codes.max()) + 1
        shares = np.cumsum(np.bincount(codes))[:-1] / len(codes)
        self.constants = np.concatenate([stats.norm.ppf(shares), np.zeros(given.shape[1])])
        self.loss = self._loss_of(self.constants)
        for _ in range(50):
            if not self._improved():
                break

    def chances_at(self, given: np.ndarray, constants: np.ndarray | None = None) -> np.ndarray:
        """The chance of each class at any rows."""
        constants = self.constants if constants is None else constants
        cuts, slopes = np.split(constants, [self.classes - 1])
        below = stats.norm.cdf(cuts - (given @ slopes)[:, None])
        return np.maximum(np.diff(below, axis=1, prepend=0.0, append=1.0), 1e-12)

    def straightened(self) -> tuple[np.ndarray, np.ndarray]:
        """A number Target and weights whose weighted regression stands in for this fit near
        where it is."""
        slopes = self.constants[self.classes - 1:]
        chances, moves = self.chances_at(self.given), self._moves()
        by_level = -np.diff(moves, axis=1, prepend=0.0, append=0.0)
        rows = np.arange(len(self.codes))
        score = (by_level / chances)[rows, self.codes]
        weights = np.maximum((by_level ** 2 / chances).sum(axis=1), 1e-6)
        return self.given @ slopes + score / weights, weights

    def _loss_of(self, constants: np.ndarray) -> float:
        cuts, slopes = np.split(constants, [self.classes - 1])
        if (np.diff(cuts) <= 0).any():
            return np.inf
        chances = self.chances_at(self.given, constants)[np.arange(len(self.codes)), self.codes]
        return float(-2 * np.log(chances).sum() + RIDGE * slopes @ slopes)

    def _moves(self) -> np.ndarray:
        """How fast the chance of being below each cut changes as the cut moves."""
        cuts, slopes = np.split(self.constants, [self.classes - 1])
        return stats.norm.pdf(cuts - (self.given @ slopes)[:, None])

    def _improved(self) -> bool:
        """One step of Fisher scoring, halved until the loss falls. False once it can't."""
        rows, cuts = len(self.codes), self.classes - 1
        moves, chances = self._moves(), self.chances_at(self.given)
        held = np.concatenate([np.zeros(cuts), np.full(self.given.shape[1], RIDGE)])
        information, score = np.diag(held), -held * self.constants
        for code in range(self.classes):
            change = np.zeros((rows, len(self.constants)))
            for cut, sign in ((code, 1), (code - 1, -1)):
                if 0 <= cut < cuts:
                    change[:, cut] += sign * moves[:, cut]
                    change[:, cuts:] -= sign * moves[:, [cut]] * self.given
            information += (change.T / chances[:, code]) @ change
            score += ((self.codes == code) / chances[:, code]) @ change
        step = np.linalg.solve(information, score)
        for size in 0.5 ** np.arange(12):
            loss = self._loss_of(self.constants + size * step)
            if loss < self.loss - 1e-7:
                self.constants, self.loss = self.constants + size * step, loss
                return True
        return False


# --- The nearest simpler form ----------------------------------------------------------------


def nearest_simpler(study: HardStudy) -> Simpler:
    """The simpler form that draws what is planted most closely on fresh rows. Each is fitted to
    the true curve on the Training rows, with no errors.

    *Each relation by itself,* on the rows it holds for: against itself with any one step left
    out or a tempting column in its place, and against a dictionary (`_dictionary_of`) of every
    curve of a column or a pair with fewer steps. Each rival has a line in every column the plan
    plants or tempts with beside it.
    *The whole,* where there is more than one relation: against itself with one relation left
    out, and with one rule for every row. A small group is judged on its own rows."""
    rules = _counting(study.truth.rules)
    training, fresh = study.part("training"), study.part("fresh")
    followed = [_rows_of_each(rules, rows) for rows in (training, fresh)]
    found = [Simpler(says="no relation", correlation=0.0)]
    seen = []
    for number, rule in enumerate(rules):
        for effect in rule.effects:
            if effect.form in seen or _is_line(effect.form):
                continue
            seen.append(effect.form)
            curve = effect.form.learned(study.table)
            here, there = (rows[inside[number] > 0] for rows, inside in
                           zip((training, fresh), followed, strict=True))
            found += _nearest_to_one(study, effect.form, curve, here, there)
    judged = np.ones(len(fresh), dtype=bool)
    if PLANS[study.truth.plan].group is not None:
        judged = study.truth.segment_of(fresh) == "the group"
    truth = study.truth.signal_of(fresh)[judged]
    for says, design in _simpler_wholes_of(study, rules):
        predict = _fitted(design, training, study.truth.signal_of(training))
        found.append(Simpler(says=says, correlation=_closeness(predict(fresh)[judged], truth)))
    return max(found, key=lambda form: form.correlation)


def _closeness(drawn: np.ndarray, truth: np.ndarray) -> float:
    """The correlation of two curves, 0 where one never changes."""
    if min(np.std(drawn), np.std(truth)) < 1e-9:
        return 0.0
    return float(np.corrcoef(drawn, truth)[0, 1])


def _is_line(form: Form) -> bool:
    return form.step in ("line", "known", "missing")


def _lines_of(study: HardStudy) -> tuple[str, ...]:
    """The number and yes/no columns the plan plants or tempts with."""
    names = (*study.truth.predictors, *PLANS[study.truth.plan].beside)
    return tuple(name for name in names if study.table[name].dtype.kind in "fb")


def _nearest_to_one(study: HardStudy, form: Form, curve: Predict, training: pd.DataFrame,
                    fresh: pd.DataFrame) -> list[Simpler]:
    """The rivals of one relation, and how closely each draws it."""
    lines = _lines_of(study)
    rivals = [part if isinstance(part, Form) else line(part)
              for part in form.with_a_step_left_out()]
    rivals += [form.with_a_column_swapped(column, beside) for column in form.columns()
               for beside in PLANS[study.truth.plan].beside]
    found = []
    for rival in rivals:
        design = _Design(rules=(Rule(effects=(Effect(form=rival),)),), lines=lines)
        # A root of what can be below 0 isn't a form anyone could offer.
        with np.errstate(invalid="ignore", divide="ignore"):
            can_be_drawn = np.isfinite(design.learned(training)(study.table)).all()
        if can_be_drawn:
            drawn = _fitted(design, training, curve(training))(fresh)
            found.append(Simpler(says=rival.says(),
                                 correlation=_closeness(drawn, curve(fresh))))
    return found + _nearest_of_the_dictionary(form, curve, lines, training, fresh)


def _simpler_wholes_of(study: HardStudy, rules: tuple[Rule, ...]
                       ) -> Iterator[tuple[str, _Design]]:
    """The whole truth with one thing left out: a relation, the Segments or the store levels.
    A line in what a left-out relation reads would put some of it back, so no other line is in
    them. A small group's own relation is the only one left out, since only its rows count."""
    together: list[Effect] = []
    for rule in rules:
        for effect in rule.effects:
            if effect.form not in [other.form for other in together]:
                together.append(effect)
    whole = _Design(rules=rules)
    if PLANS[study.truth.plan].store_levels:
        yield "no store levels", whole
    if len(rules) > 1:
        yield "one rule for every row", replace(whole, rules=(Rule(effects=tuple(together)),))
    has_group = PLANS[study.truth.plan].group is not None
    for number, rule in enumerate(rules[:1] if has_group else rules):
        for place, effect in enumerate(rule.effects):
            if len(together) == 1:
                continue
            kept = (*rule.effects[:place], *rule.effects[place + 1:])
            changed = (*rules[:number], replace(rule, effects=kept), *rules[number + 1:])
            yield f"without {effect.form.says()}", replace(whole, rules=changed)


def _steps_in(form: Form | str) -> int:
    """How many steps a form has, a combination one of them and a line none."""
    if isinstance(form, str) or form.step in ("line", "known"):
        return 0
    return 1 + sum(_steps_in(part) for part in form.parts)


def _nearest_of_the_dictionary(form: Form, curve: Predict, lines: tuple[str, ...],
                               training: pd.DataFrame, fresh: pd.DataFrame) -> list[Simpler]:
    """The best few of the dictionary on some Training rows, judged on the fresh ones. Each
    joins a regression on `lines`."""
    some = training.iloc[:DICTIONARY_ROWS]
    target, truth = curve(some), curve(fresh)
    base = _Design(rules=(Rule(effects=()),), lines=lines).learned(some)
    basis = np.linalg.qr(base(some))[0]
    missed = target - basis @ (basis.T @ target)
    columns = {}
    for name in lines:
        if some[name].dtype.kind == "f":
            read = known(name).learned(some)
            columns[name] = (read(some), read(fresh))
    best: list[tuple[float, str, np.ndarray, np.ndarray]] = []
    for says, here, there in _dictionary_of(columns, _steps_in(form) - 1):
        left = here - basis @ (basis.T @ here)
        size = left @ left
        if size > 1e-9 * (here @ here) + 1e-12:
            best.append((float((left @ missed) ** 2 / size), says, here, there))
            if len(best) > 200:
                best = sorted(best, key=lambda item: item[0])[-10:]
    drawn = _joined(base, some, target)(fresh)
    found = [Simpler(says="lines", correlation=_closeness(drawn, truth))]
    for _, says, here, there in sorted(best, key=lambda item: item[0])[-10:]:
        drawn = _joined(base, some, target, here, there)(fresh)
        found.append(Simpler(says=says, correlation=_closeness(drawn, truth)))
    return found


def _joined(base: Predict, some: pd.DataFrame, target: np.ndarray, *curves: np.ndarray
            ) -> Predict:
    """A regression on the base columns, and on one more curve where it is given at `some` and
    at the rows to predict."""
    given = np.column_stack([base(some), *curves[:1]])
    slopes = np.linalg.lstsq(given, target, rcond=None)[0]
    return lambda now: np.column_stack([base(now), *curves[1:]]) @ slopes


def _dictionary_of(columns: dict[str, tuple[np.ndarray, np.ndarray]], most_steps: int
                   ) -> Iterator[tuple[str, np.ndarray, np.ndarray]]:
    """Every curve of at most `most_steps` steps, and never more than two, in words and at both
    sets of rows: the log, root, square or inverse, and a bend or jump at every 5th percentile,
    of a column, and of a pair's ratio either way round, product, sum or difference."""
    pairs = {}
    for first, second in permutations(columns, 2):
        for step in ("over", "times", "total", "gap"):
            if step == "over" or first < second:
                made = [_combined(step, columns[first][i], columns[second][i]) for i in (0, 1)]
                pairs[f"{first} {step} {second}"] = tuple(made)
    singles = []
    for name, given in columns.items():
        singles += _one_step(name, *given)
    pairs = {name: made for name, made in pairs.items()
             if np.isfinite(np.concatenate(made)).all()}
    if most_steps < 1:
        return
    yield from singles
    yield from ((name, *made) for name, made in pairs.items())
    if most_steps < 2:
        return
    for name, *given in singles:
        yield from _one_step(name, *given)
    for name, made in pairs.items():
        yield from _one_step(name, *made)


def _combined(step: str, first: np.ndarray, second: np.ndarray) -> np.ndarray:
    if step == "over":
        return np.divide(first, second, out=np.full(len(first), np.inf), where=second != 0)
    return {"times": first * second, "total": first + second, "gap": first - second}[step]


def _one_step(name: str, here: np.ndarray, there: np.ndarray
              ) -> list[tuple[str, np.ndarray, np.ndarray]]:
    """Every curve one step from what is given."""
    found = [(f"square of {name}", here ** 2, there ** 2)]
    if min(here.min(), there.min()) > 0:
        found += [(f"log of {name}", np.log(here), np.log(there)),
                  (f"root of {name}", np.sqrt(here), np.sqrt(there)),
                  (f"inverse of {name}", 1 / here, 1 / there)]
    for place in np.unique(np.quantile(here, PLACES)).tolist():
        found += [(f"{name} past {place:.3g}", np.maximum(here - place, 0),
                   np.maximum(there - place, 0)),
                  (f"{name} above {place:.3g}", (here > place).astype(float),
                   (there > place).astype(float))]
    return found


# --- The hunt for the worst table ------------------------------------------------------------


# What the hunt turns, in this order, and the values it tries.
TURNED = {
    "share": (0.1, 0.2, 0.35, 0.5, 0.7),
    "shift": (-0.2, -0.1, 0.0, 0.1, 0.2, 0.3),
    "together": (0.0, 0.5, 0.8, 0.95),
    "group": (0.1, 0.05, 0.03, 0.015),
}


def worst_tables(search: Search, *, plans: Sequence[str], seeds: Sequence[Sequence[int]],
                 new_seeds: Sequence[Sequence[int]], training: int = 5000,
                 turned: Mapping[str, Sequence[float]] | None = None,
                 open_sealed: bool = False, **target: object) -> list[Worst]:
    """For each plan, the settings where `search` falls furthest below the fitted truth, the
    worst plan first.

    Each setting of `turned` (`TURNED` where none is given) is tried
    at all its values with the others held, and stays where the shortfall is largest, again and
    again until none moves. Only fair settings count: the fitted truth catches at least
    `CAN_BE_DONE` percent, and nothing simpler comes within `SAME_CURVE`. The worst of many
    tries is partly luck, so what is found is measured again on `new_seeds`, and a plan
    that is no longer fair there is left out. `target` is passed on to `hard_study`."""
    for plan in plans:
        if not PLANS[plan].rules:
            raise ValueError(f"The plan {plan!r} plants nothing, so there is nothing to miss.")
    options = {"training": training, "open_sealed": open_sealed, **target}
    found = []
    for plan in plans:
        hunted = _hunted(search, plan, turned or TURNED, seeds, options)
        if hunted is None:
            continue
        settings, shortfall = hunted
        again = _measured(search, plan, settings, new_seeds, options)
        if again is not None:
            found.append(Worst(plan=plan, settings=settings, by_the_truth=again[0],
                               by_the_search=again[1], shortfall=again[0] - again[1],
                               hunted_shortfall=shortfall))
    return sorted(found, key=lambda item: -item.shortfall)


def _hunted(search: Search, plan: str, turned: Mapping[str, Sequence[float]],
            seeds: Sequence[Sequence[int]], options: dict[str, object]
            ) -> tuple[Settings, float] | None:
    """The worst fair settings of one plan and the shortfall there, None where none is fair."""
    settings = Settings(group=PLANS[plan].group)
    seen: dict[Settings, float] = {}

    def shortfall_at(tried: Settings) -> float:
        if tried not in seen:
            measured = _measured(search, plan, tried, seeds, options)
            seen[tried] = -np.inf if measured is None else measured[0] - measured[1]
        return seen[tried]

    moved = True
    while moved:
        moved = False
        for name, values in turned.items():
            if name == "group" and PLANS[plan].group is None:
                continue
            # Where a setting changes nothing, it stays as it is: the first of equals is kept.
            now = getattr(settings, name)
            in_order = sorted(values, key=lambda value: value != now)
            tries = [replace(settings, **{name: value}) for value in in_order]
            worst = max(tries, key=shortfall_at)
            moved = moved or worst != settings
            settings = worst
    shortfall = shortfall_at(settings)
    return None if shortfall == -np.inf else (settings, shortfall)


def _measured(search: Search, plan: str, settings: Settings, seeds: Sequence[Sequence[int]],
              options: dict[str, object]) -> tuple[float, float] | None:
    """The mean percent caught by the fitted truth and by the search, None where it isn't
    fair."""
    caught = []
    for seed in seeds:
        study = hard_study(seed, plan=plan, settings=settings, **options)
        by_the_truth = caught_by(study, fitted_truth(study))
        if by_the_truth < CAN_BE_DONE or nearest_simpler(study).correlation > SAME_CURVE:
            return None
        predict = search(study.part("training"), study.part("validation"))
        caught.append((by_the_truth, caught_by(study, predict)))
    by_the_truth, by_the_search = np.mean(caught, axis=0).tolist()
    return by_the_truth, by_the_search
