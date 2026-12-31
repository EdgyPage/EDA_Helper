"""A branch: the part of a Clean dataset one Target's search reads, and what it may use there.
It says which rows are its own, which columns it may read and which models it may fit, and
knows nothing of the search. Whatever chooses a column, a row or a model for a branch asks the
branch, so a limit is written once.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .clean_dataset import LEFT_OUT_COLUMN


ALL_ROWS = "all rows"
# What a category needs for a search of its own: this many Training rows that hold the Target,
# and, for a yes/no Target, this many of its rarer outcome among them.
FEWEST_TRAINING_ROWS = 400
FEWEST_RARER_OUTCOMES = 40
# Why a branch of a split has no search: too few of either; no Validation row to compare its
# models on; no Training row at all; or it is the rows with no category.
TOO_FEW_ROWS = "too_few_rows"
TOO_FEW_OUTCOMES = "too_few_outcomes"
NO_VALIDATION_ROWS = "no_validation_rows"
UNSEEN = "unseen"
MISSING = "missing"


@dataclass(frozen=True, kw_only=True)
class Branch:
    """The rows, columns and models a search of `target` may use. `rule` says which rows in
    readable columns, and `rows` marks them, true for each row of the Clean dataset inside, of
    every part. `columns` names the columns it may read beside the Target and the Unit key, and
    `models` the models it may fit beside the baseline, by their Run file names. None for any
    of the three is all of them. `number` is its place among the Target's branches, in the order
    they are opened, from 1."""

    target: str
    rule: str = ALL_ROWS
    rows: np.ndarray | None = None
    columns: tuple[str, ...] | None = None
    models: tuple[str, ...] | None = None
    number: int = 1

    @property
    def identifier(self) -> str:
        """The branch's name in the register of a run's fits."""
        return f"{self.target}-branch-{self.number}"

    @property
    def label(self) -> str:
        """What tells the names of the branch's models, files and Checkpoints from those of the
        Target's first branch, such as "branch-2"; "" for the first."""
        return label_of_branch(self.identifier)

    def may_read(self, column: str) -> bool:
        """Whether the branch may read `column`: its Target, or one of its `columns`. It isn't
        told which column is the Unit key, so what reads that key allows it itself."""
        return self.columns is None or column == self.target or column in self.columns

    def readable_of(self, columns: Iterable[str]) -> list[str]:
        """Those of `columns` the branch may read, in order."""
        return [name for name in columns if self.may_read(name)]

    def may_fit(self, model: str) -> bool:
        """Whether the branch may fit `model`, by its Run file name."""
        return self.models is None or model in self.models

    def marked_columns_of(self, columns: Mapping[str, pd.Series]) -> dict[str, pd.Series]:
        """`columns` of the whole Clean dataset with each row outside the branch marked as one
        the Split left out, so no fill, feature or model reads it in any part."""
        if self.rows is None:
            return dict(columns)
        outside = ~np.asarray(self.rows, dtype=bool)
        if LEFT_OUT_COLUMN in columns:
            outside = outside | columns[LEFT_OUT_COLUMN].isin([True]).to_numpy()
        return {**columns, LEFT_OUT_COLUMN: pd.Series(outside)}


def number_of_branch(identifier: str) -> int:
    """The number of the branch with this `identifier` (`Branch.number`)."""
    return int(identifier.rpartition("-")[2])


def label_of_branch(identifier: str) -> str:
    """The label of the branch with this `identifier` (`Branch.label`)."""
    number = number_of_branch(identifier)
    return "" if number == 1 else f"branch-{number}"


@dataclass(frozen=True, kw_only=True)
class Category:
    """One category of a split, or the rows with none: its `level`, as a Segment's condition
    names it, the `branch` it opens, without its rows, and the code that says why it has no
    search, "" where it has one."""

    level: str
    branch: Branch
    unsupported: str = ""


@dataclass(frozen=True, kw_only=True)
class CategorySplit:
    """The split of a Target's first branch by the categories of `column`: the `categories`, in
    the order their branches are opened, those with a search first."""

    column: str
    categories: tuple[Category, ...]

    @property
    def opened(self) -> list[str]:
        """The id of each branch it opens."""
        return [each.branch.identifier for each in self.categories]


def why_unsupported(training: np.ndarray, validation: np.ndarray,
                    rarer: tuple[np.ndarray, np.ndarray] | None) -> np.ndarray:
    """Why each category has no search of its own, "" for one that has: from how many
    `training` and `validation` rows that hold the Target it has, and how many of each hold the
    `rarer` outcome of a yes/no Target, None for any other. Validation rows of one outcome
    compare no models, so they count as none."""
    reasons = [(training == 0, UNSEEN), (training < FEWEST_TRAINING_ROWS, TOO_FEW_ROWS)]
    if rarer is not None:
        reasons.append((rarer[0] < FEWEST_RARER_OUTCOMES, TOO_FEW_OUTCOMES))
        validation = np.minimum(validation, rarer[1])
    reasons.append((validation == 0, NO_VALIDATION_ROWS))
    return np.select([found for found, _ in reasons], [code for _, code in reasons], default="")


def category_rows_and_support_of(codes: np.ndarray, category_count: int, target: pd.Series, *,
                                 in_training: np.ndarray, in_validation: np.ndarray,
                                 is_yes_no: bool
                                 ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For each of `category_count` categories, by its code: its Training and its Validation
    rows that hold the `target`, and why it has no search of its own (`why_unsupported`).
    `codes` is each row's category, below 0 for a row with none, and `in_training` and
    `in_validation` mark each part's rows. The rows are read once, however many categories."""
    is_counted = target.notna().to_numpy() & (codes >= 0)
    parts = [is_counted & in_training, is_counted & in_validation]
    training, validation = [np.bincount(codes[rows], minlength=category_count)
                            for rows in parts]
    rarer = None
    if is_yes_no:
        outcome = pd.factorize(target)[0]
        rarer = tuple(np.minimum(
            np.bincount(codes[rows & (outcome == 0)], minlength=category_count),
            np.bincount(codes[rows & (outcome == 1)], minlength=category_count))
            for rows in parts)
    return training, validation, why_unsupported(training, validation, rarer)
