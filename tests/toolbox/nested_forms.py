"""Relations built from the inside out: a transform round a column, a pair of columns, or
another relation, as deep as is wanted, that can be drawn, read in words and made one step
simpler.

    form = root(past(over("order_volume", "staff_hours"), 0.6))
    form.says()  # "the root of what is past the 60th percentile of (order_volume over ...)"
    curve = form.learned(table)  # a function of any rows with those columns

Every constant of a form is a share from 0 to 1: a percentile of what the step reads, or the
second part's weight in a sum. So one fit can search them all, and a form learned on other rows
puts its breaks at the same percentiles of those. tests/toolbox/test_nested_forms.py holds what
each step promises.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

# How full a queue is at its percentile, and the most any row's load counts as.
NEARLY_FULL = 0.9
MOST_FULL = 0.95
# What each step says of its parts, "{at}" its percentile.
WORDS = {
    "line": "{0}", "log": "the log of {0}", "root": "the root of {0}",
    "over": "{0} over {1}", "times": "{0} times {1}",
    "total": "{0} plus {1}", "gap": "{0} minus {1}",
    "plus": "{0} and {1} added, each on its own scale",
    "less": "{0} less {1}, each on its own scale",
    "past": "what is past the {at} percentile of {0}",
    "above": "whether it is above the {at} percentile of {0}",
    "queue": "the load over what is left of it, nearly full at the {at} percentile of {0}",
    "crowded": "what crowding leaves, half at the {at} percentile of {0}",
    "turned": "{0}, turned round where an odd number are off of {flags}",
    "chosen": "{0}, or {1} where an odd number are off of {flags}",
    "known": "{0}, its middle where it is missing", "missing": "whether {0} is missing",
}
# The steps of two parts, so of a combination.
COMBINATIONS = ("over", "times", "total", "gap", "plus", "less")
# The steps whose last parts are flags, and which of their parts is the first flag.
FIRST_FLAGS = {"turned": 1, "chosen": 2}


@dataclass(frozen=True, kw_only=True)
class Form:
    """One `step` (a key of `WORDS`) and the `parts` it reads, each a column's name or a form.
    `at` is its constant, None where it has none."""

    step: str
    parts: tuple[str | Form, ...]
    at: float | None = None

    def learned(self, table: pd.DataFrame) -> Callable[[pd.DataFrame], np.ndarray]:
        """The form as a function of any rows, its constants worked out on `table`."""
        readers = [_reader_of(part, table) for part in self.parts]
        drawn = _drawn_by(self.step, [read(table) for read in readers], self.at)
        return lambda now: drawn([read(now) for read in readers])

    def says(self) -> str:
        """The form in words."""
        combines = self.step in COMBINATIONS
        inner = [_part_text(part, bracket_all=combines) for part in self.parts]
        percentile = "" if self.at is None else f"{100 * self.at:.0f}th"
        flags = " and ".join(inner[FIRST_FLAGS.get(self.step, 0):])
        return WORDS[self.step].format(*inner, at=percentile, flags=flags)

    def columns(self) -> tuple[str, ...]:
        """The columns it reads, each once."""
        found: list[str] = []
        for part in self.parts:
            found += [part] if isinstance(part, str) else part.columns()
        return tuple(dict.fromkeys(found))

    def breaks(self, table: pd.DataFrame) -> list[tuple[str, str, float, float]]:
        """Each break's kind, what is read there in words, and its value and place, learned on
        `table`."""
        found = []
        if self.step in ("past", "above"):
            values = _reader_of(self.parts[0], table)(table)
            kind = "bend" if self.step == "past" else "jump"
            inner = self.parts[0]
            of = inner if isinstance(inner, str) else inner.says()
            found.append((kind, of, float(np.quantile(values, self.at)), self.at))
        for part in self.parts:
            if isinstance(part, Form):
                found += part.breaks(table)
        return found

    def constants(self) -> tuple[float, ...]:
        """Its constants, this step's before those of its parts."""
        found = [] if self.at is None else [self.at]
        for part in self.parts:
            if isinstance(part, Form):
                found += part.constants()
        return tuple(found)

    def with_constants(self, constants: Sequence[float]) -> Form:
        """The same form with other constants, in the order `constants` gives them."""
        left = list(constants)
        at = self.at if self.at is None else left.pop(0)
        parts = []
        for part in self.parts:
            if isinstance(part, Form):
                count = len(part.constants())
                part, left = part.with_constants(left[:count]), left[count:]
            parts.append(part)
        return replace(self, at=at, parts=tuple(parts))

    def with_breaks_moved(self, by: float) -> Form:
        """The same form with every break moved by a share of the rows, inside the 5th to the
        97th percentile."""
        parts = tuple(part if isinstance(part, str) else part.with_breaks_moved(by)
                      for part in self.parts)
        if self.step not in ("past", "above"):
            return replace(self, parts=parts)
        return replace(self, parts=parts, at=min(max(self.at + by, 0.05), 0.97))

    def with_a_column_swapped(self, column: str, other: str) -> Form:
        """The same form with `other` read in the place of `column`."""
        parts = []
        for part in self.parts:
            if isinstance(part, Form):
                part = part.with_a_column_swapped(column, other)
            parts.append(other if part == column else part)
        return replace(self, parts=tuple(parts))

    def with_a_step_left_out(self) -> list[Form | str]:
        """Every relation one step simpler: a step gives way to what it reads, a combination
        to either part, and flags to one flag fewer."""
        if self.step in FIRST_FLAGS:
            first = FIRST_FLAGS[self.step]
            simpler: list[Form | str] = list(self.parts[:first])
            for i in range(first, len(self.parts)):
                if len(self.parts) > first + 1:
                    simpler.append(replace(self, parts=self.parts[:i] + self.parts[i + 1:]))
            return simpler
        if self.step == "line":
            return []
        simpler = list(self.parts)
        for number, part in enumerate(self.parts):
            if isinstance(part, Form):
                for less_of_it in part.with_a_step_left_out():
                    parts = (*self.parts[:number], less_of_it, *self.parts[number + 1:])
                    simpler.append(replace(self, parts=parts))
        return simpler


# --- Writing a form --------------------------------------------------------------------------


def line(column: str) -> Form:
    return Form(step="line", parts=(column,))


def log(part: str | Form) -> Form:
    return Form(step="log", parts=(part,))


def root(part: str | Form) -> Form:
    return Form(step="root", parts=(part,))


def over(above_line: str | Form, below_line: str | Form) -> Form:
    return Form(step="over", parts=(above_line, below_line))


def times(first: str | Form, second: str | Form) -> Form:
    return Form(step="times", parts=(first, second))


def total(first: str | Form, second: str | Form) -> Form:
    """Both parts added in their own units."""
    return Form(step="total", parts=(first, second))


def gap(first: str | Form, second: str | Form) -> Form:
    """The first less the second, in their own units."""
    return Form(step="gap", parts=(first, second))


def plus(first: str | Form, second: str | Form, weight: float = 0.5) -> Form:
    """Both parts on their own scales, the second counting for `weight`, the first the rest."""
    return Form(step="plus", parts=(first, second), at=weight)


def less(first: str | Form, second: str | Form, weight: float = 0.5) -> Form:
    """As `plus`, the second taken away."""
    return Form(step="less", parts=(first, second), at=weight)


def past(part: str | Form, at: float) -> Form:
    """0 up to the percentile `at`, then what is past it."""
    return Form(step="past", parts=(part,), at=at)


def above(part: str | Form, at: float) -> Form:
    """1 past the percentile `at`, else 0."""
    return Form(step="above", parts=(part,), at=at)


def queue(part: str | Form, at: float = 0.9) -> Form:
    """A load over what is left of it. The load is `NEARLY_FULL` at the percentile `at`."""
    return Form(step="queue", parts=(part,), at=at)


def crowded(part: str | Form, at: float = 0.5) -> Form:
    """The share crowding leaves: 1 with none, half at the percentile `at`."""
    return Form(step="crowded", parts=(part,), at=at)


def turned(part: str | Form, *flags: str | Form) -> Form:
    """A slope that turns round with each flag that is off, so by their parity."""
    return Form(step="turned", parts=(part, *flags))


def chosen(first: str | Form, second: str | Form, *flags: str | Form) -> Form:
    """The first part's slope or the second's, as the flags' parity says."""
    return Form(step="chosen", parts=(first, second, *flags))


def known(column: str) -> Form:
    return Form(step="known", parts=(column,))


def missing(column: str) -> Form:
    return Form(step="missing", parts=(column,))


# --- Drawing it ------------------------------------------------------------------------------


def _part_text(part: str | Form, *, bracket_all: bool) -> str:
    """A part in words. A combination is in brackets, and so is every form inside one."""
    if isinstance(part, str):
        return part
    in_brackets = bracket_all or part.step in COMBINATIONS
    return f"({part.says()})" if in_brackets else part.says()


def _reader_of(part: str | Form, table: pd.DataFrame) -> Callable[[pd.DataFrame], np.ndarray]:
    if isinstance(part, Form):
        return part.learned(table)
    return lambda now: now[part].to_numpy(dtype=float)


def scaled_by(values: np.ndarray) -> Callable[[np.ndarray], np.ndarray]:
    """Any values on the scale where `values` have mean 0 and variance 1. A column that never
    changes, such as a flag that is always on, counts as 0."""
    centre, spread = np.nanmean(values), np.nanstd(values)
    if spread < 1e-12:
        return lambda now: np.zeros(len(now))
    return lambda now: (now - centre) / spread


def _drawn_by(step: str, values: list[np.ndarray], at: float | None
              ) -> Callable[[list[np.ndarray]], np.ndarray]:
    """The step as a function of its parts' values, its constants learned from `values`."""
    plain = {
        "line": lambda now: now[0],
        "log": lambda now: np.log(now[0]), "root": lambda now: np.sqrt(now[0]),
        "over": lambda now: now[0] / now[1], "times": lambda now: now[0] * now[1],
        "total": lambda now: now[0] + now[1], "gap": lambda now: now[0] - now[1],
        "missing": lambda now: np.isnan(now[0]).astype(float),
    }
    if step in plain:
        return plain[step]
    if step in ("plus", "less"):
        first, second = (scaled_by(part) for part in values)
        weight = at if step == "plus" else -at
        return lambda now: (1 - at) * first(now[0]) + weight * second(now[1])
    if step == "known":
        middle = np.nanmean(values[0])
        return lambda now: np.where(np.isnan(now[0]), middle, now[0])
    if step == "turned":
        slope = scaled_by(values[0])
        return lambda now: slope(now[0]) * _parity_of(now[1:])
    if step == "chosen":
        first, second = (scaled_by(part) for part in values[:2])
        return lambda now: np.where(_parity_of(now[2:]) > 0, first(now[0]), second(now[1]))
    return _drawn_at(step, float(np.quantile(values[0], at)))


def _parity_of(flags: list[np.ndarray]) -> np.ndarray:
    """1 where an even number of the flags are off, else -1."""
    return np.prod([2 * flag - 1 for flag in flags], axis=0)


def _drawn_at(step: str, place: float) -> Callable[[list[np.ndarray]], np.ndarray]:
    """A step that turns on one value of what it reads."""
    if step == "past":
        return lambda now: np.maximum(now[0] - place, 0)
    if step == "above":
        return lambda now: (now[0] > place).astype(float)
    if step == "crowded":
        return lambda now: 1 / (1 + (now[0] / place) ** 4)

    def queued(now: list[np.ndarray]) -> np.ndarray:
        load = np.minimum(NEARLY_FULL * now[0] / place, MOST_FULL)
        return load / (1 - load)

    return queued
