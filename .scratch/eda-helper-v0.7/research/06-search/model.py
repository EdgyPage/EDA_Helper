"""A model: the Target's level and the terms a search has taken, all fitted together.

A term is a made column in one form, for every row or for one Segment's rows. A Segment is said by the columns that
part the rows and which of the cells they make belong to it."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd
from scipy import special

import fits
from columns import Column, raw
from forms import Form


@dataclass(frozen=True)
class Parter:
    """One column that parts the rows: above `cut`, or by level where `levels` are given."""

    column: Column
    cut: float = 0.5
    levels: tuple = ()
    flag: bool = False

    def codes(self, table) -> np.ndarray:
        if self.levels:
            where = {level: i for i, level in enumerate(self.levels)}
            return table[self.column.parts[0]].map(where).fillna(0).to_numpy(int)
        return (self.column.values(table) > self.cut).astype(int)

    @property
    def count(self) -> int:
        return len(self.levels) or 2

    def says(self, code: int) -> str:
        if self.levels:
            return f"{self.column.says()} is {self.levels[code]}"
        if self.flag:
            return f"{self.column.says()} is {'yes' if code else 'no'}"
        return f"{self.column.says()} is {'above' if code else 'at most'} {self.cut:.4g}"


def cells_of(parters: tuple[Parter, ...], table) -> np.ndarray:
    """Each row's cell: the parters' codes as one number."""
    code = np.zeros(len(table), int)
    for parter in parters:
        code = code * parter.count + parter.codes(table)
    return code


@dataclass(frozen=True)
class Segment:
    parters: tuple[Parter, ...]
    cells: frozenset

    def rows(self, table) -> np.ndarray:
        return np.isin(cells_of(self.parters, table), list(self.cells))

    def says(self) -> str:
        said = []
        for cell in sorted(self.cells):
            codes = []
            for parter in reversed(self.parters):
                cell, code = divmod(cell, parter.count)
                codes.append(parter.says(code))
            said.append(" and ".join(reversed(codes)))
        return "where " + ", or ".join(said)


@dataclass(frozen=True)
class Term:
    column: Column | None  # None: the Segment's own level
    form: Form = Form()
    segment: Segment | None = None
    scale: tuple = (
        0.0,
        1.0,
    )  # Training's middle and spread of the form, so that every term is fitted alike

    def drawn(self, table) -> np.ndarray:
        if self.column is None:
            return self.segment.rows(table).astype(float)
        made = (self.form.drawn(self.column.values(table)) - self.scale[0]) / self.scale[1]
        return made if self.segment is None else made * self.segment.rows(table)

    def learned(self, training) -> Term:
        if self.column is None:
            return self
        made = self.form.drawn(self.column.values(training))
        return replace(self, scale=(float(made.mean()), float(max(made.std(), 1e-12))))

    def says(self, training=None) -> str:
        if self.column is None:
            return f"a level of its own {self.segment.says()}"
        share = None
        if training is not None and self.form.kind != "line":
            share = float((self.column.values(training) <= self.form.place).mean() * 100)
        said = self.form.says(self.column.says(), share)
        return said if self.segment is None else f"{said}, {self.segment.says()}"

    @property
    def key(self) -> tuple:
        """What the term is, without what Training taught its scale."""
        return self.column, self.form, self.segment

    @property
    def constants(self) -> int:
        if self.column is None:
            return 1
        return (1 if self.form.kind == "line" else 2) + self.column.constants


class Base:
    """What Training says of the Predictors: which are numbers, which flags, which categories. A model starts from the
    Target's level alone, and every Predictor's line is an offer like any other, so that one that counts for nothing
    costs nothing."""

    def __init__(self, training: pd.DataFrame):
        self.numbers, self.flags, self.groups = [], [], []
        for name in training.columns:
            held = training[name]
            if held.dtype == bool or (
                pd.api.types.is_numeric_dtype(held) and held.nunique() <= 2
            ):
                self.flags.append(name)
            elif pd.api.types.is_numeric_dtype(held):
                self.numbers.append(name)
            else:
                self.groups.append(name)
        self.low = {f: float(training[f].astype(float).min()) for f in self.flags}


@dataclass
class Model:
    base: Base
    yes_no: bool
    terms: tuple[Term, ...] = ()
    beta: np.ndarray | None = field(default=None, repr=False)

    def design(self, table) -> np.ndarray:
        return np.column_stack(
            [np.ones(len(table)), *[term.drawn(table) for term in self.terms]]
        )

    def fit(self, training, y) -> Model:
        self.beta = fits.fitted(self.design(training), y, self.yes_no, self.beta)
        return self

    def eta(self, table) -> np.ndarray:
        return self.design(table) @ self.beta

    def mean(self, table) -> np.ndarray:
        eta = self.eta(table)
        return special.expit(np.clip(eta, -30, 30)) if self.yes_no else eta

    def lost(self, table, y) -> np.ndarray:
        return fits.lost(self.eta(table), y, self.yes_no)

    def left(self, training, y, units=None) -> fits.Left:
        return fits.Left(self.design(training), y, self.beta, self.yes_no, units)

    def with_terms(self, terms, training, y) -> Model:
        """A model with these terms in place of this one's, fitted."""
        return Model(self.base, self.yes_no, tuple(terms)).fit(training, y)

    def says(self, training=None) -> list[str]:
        return [term.says(training) for term in self.terms]

    @property
    def constants(self) -> int:
        return 1 + sum(term.constants for term in self.terms)


def plain(training, y, yes_no: bool) -> Model:
    """A line in every number and flag: the model a search is set beside."""
    base = Base(training)
    return Model(
        base,
        yes_no,
        tuple(Term(raw(n)).learned(training) for n in [*base.numbers, *base.flags]),
    ).fit(training, y)
