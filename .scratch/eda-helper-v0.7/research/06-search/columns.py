"""Made columns: a Predictor, or two joined, as a recipe that any rows can follow.

`over` is one divided by the other, `times` their product, `plus` their sum, `along` a direction between the two once each is on its own
scale (so a sum, a difference, and every weighting between), `log` the log of what is inside. What a recipe learns
from Training (each part's middle and spread, the least value a log or a division may read) is kept in it."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# The angles a scan tries. A term's angle is then moved to where the rows put it.
ANGLES = (30, 60, 120, 150)


@dataclass(frozen=True)
class Column:
    step: str  # "raw", "over", "times", "plus", "along", "log"
    parts: tuple = ()  # a name for "raw", else Columns
    at: float = 0.0  # the angle of "along", in degrees
    learned: tuple = ()  # what Training taught it

    def values(self, table) -> np.ndarray:
        if self.step == "raw":
            return table[self.parts[0]].to_numpy().astype(float)
        first = self.parts[0].values(table)
        if self.step == "log":
            return np.log(np.maximum(first, self.learned[0]))
        second = self.parts[1].values(table)
        if self.step == "times":
            return first * second
        if self.step == "plus":
            return first + second
        if self.step == "over":
            return first / np.where(np.abs(second) < self.learned[0], self.learned[0], second)
        (m1, s1), (m2, s2) = self.learned
        angle = np.deg2rad(self.at)
        return np.cos(angle) * (first - m1) / s1 + np.sin(angle) * (second - m2) / s2

    def says(self) -> str:
        if self.step == "raw":
            return self.parts[0]
        inner = [p.says() if p.step == "raw" else f"({p.says()})" for p in self.parts]
        if self.step == "log":
            return f"the log of {inner[0]}"
        if self.step == "times":
            return f"{inner[0]} times {inner[1]}"
        if self.step == "over":
            return f"{inner[0]} over {inner[1]}"
        if self.step == "plus":
            return f"{inner[0]} plus {inner[1]}"
        a, b = np.cos(np.deg2rad(self.at)), np.sin(np.deg2rad(self.at))
        return f"{a:.2f} of {inner[0]} {'plus' if b >= 0 else 'less'} {abs(b):.2f} of {inner[1]}, each on its own scale"

    def depth(self) -> int:
        return 0 if self.step == "raw" else 1 + max(p.depth() for p in self.parts)

    @property
    def constants(self) -> int:
        """The constants the rows had to give it: an angle for each `along`."""
        return (
            0
            if self.step == "raw"
            else (self.step == "along") + sum(p.constants for p in self.parts)
        )

    @property
    def steps(self) -> int:
        """How many joins and transforms it is made of."""
        return 0 if self.step == "raw" else 1 + sum(p.steps for p in self.parts)

    def reads(self) -> frozenset:
        return (
            frozenset(self.parts)
            if self.step == "raw"
            else frozenset().union(*(p.reads() for p in self.parts))
        )


def raw(name: str) -> Column:
    return Column("raw", (name,))


def _spread(column: Column, training) -> tuple[float, float]:
    v = column.values(training)
    return float(v.mean()), float(max(v.std(), 1e-12))


def _least(column: Column, training) -> float:
    v = np.abs(column.values(training))
    v = v[v > 0]
    return float(v.min()) if len(v) else 1.0


def joined(a: Column, b: Column, training) -> list[Column]:
    """Every way to join two columns, with what each learns from Training. A division or a log is offered only where
    Training's values are all above nothing."""
    found = [Column("times", (a, b))]
    found += [
        Column("along", (a, b), float(angle), (_spread(a, training), _spread(b, training)))
        for angle in ANGLES
    ]
    positive = [bool((c.values(training) > 0).all()) for c in (a, b)]
    for top, under, fine in ((a, b, positive[1]), (b, a, positive[0])):
        if fine:
            found.append(Column("over", (top, under), learned=(_least(under, training),)))
    if all(positive):
        ratio = found[-1]
        found.append(Column("log", (ratio,), learned=(_least(ratio, training),)))
        found.append(Column("log", (found[0],), learned=(_least(found[0], training),)))
    return found


def turned(column: Column, angle: float) -> Column:
    """An `along` column at another angle, or the one part that is left where the angle has reached it."""
    angle = float(angle) % 360
    if angle % 180 == 0:
        return column.parts[0]
    if angle % 180 == 90:
        return column.parts[1]
    return Column("along", column.parts, angle, column.learned)


def relearned(column: Column, training) -> Column | None:
    """The recipe with what it learns worked out again, or None where Training doesn't allow it (a division by, or a
    log of, something that isn't all above nothing)."""
    if column.step == "raw":
        return column
    parts = tuple(relearned(p, training) for p in column.parts)
    if any(p is None for p in parts):
        return None
    if column.step == "over":
        if not (parts[1].values(training) > 0).all():
            return None
        return Column("over", parts, learned=(_least(parts[1], training),))
    if column.step == "log":
        if not (parts[0].values(training) > 0).all():
            return None
        return Column("log", parts, learned=(_least(parts[0], training),))
    if column.step == "along":
        return Column(
            "along",
            parts,
            column.at,
            (_spread(parts[0], training), _spread(parts[1], training)),
        )
    return Column(column.step, parts)


def widened(column: Column, others: list[Column], training) -> list[Column]:
    """The column with one of its parts made a sum with another Predictor: a rate of two amounts together."""
    if column.step == "log":
        return [
            c
            for c in (
                relearned(Column("log", (w,)), training)
                for w in widened(column.parts[0], others, training)
            )
            if c
        ]
    if column.step not in ("over", "times"):
        return []
    found = []
    for i, part in enumerate(column.parts):
        for other in others:
            if other.reads() & column.reads():
                continue
            parts = tuple(
                Column("plus", (part, other)) if j == i else p
                for j, p in enumerate(column.parts)
            )
            made = relearned(Column(column.step, parts), training)
            if made is not None:
                found.append(made)
    return found


def deeper(column: Column, others: list[Column], training) -> list[Column]:
    """What a column that showed something is joined to next: each other Predictor, every way, and each part widened."""
    found = widened(column, others, training)
    for other in others:
        if not (other.reads() & column.reads()):
            found += joined(column, other, training)
    return found


def narrowed(column: Column, training) -> list[Column]:
    """The column with one of its sums made one of its two parts again: what a widening is checked against."""
    if column.step == "raw":
        return []
    found = list(column.parts) if column.step == "plus" else []
    for i, part in enumerate(column.parts):
        for inner in narrowed(part, training):
            made = relearned(
                Column(
                    column.step,
                    tuple(inner if j == i else p for j, p in enumerate(column.parts)),
                    column.at,
                ),
                training,
            )
            if made is not None:
                found.append(made)
    return found
