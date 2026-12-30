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


@dataclass(frozen=True, kw_only=True)
class Branch:
    """The rows, columns and models a search of `target` may use. `rule` says which rows in
    readable columns, and `rows` marks them, true for each row of the Clean dataset inside, of
    every part. `columns` names the columns it may read beside the Target and the Unit key, and
    `models` the models it may fit beside the baseline, by their Run file names. None for any
    of the three is all of them."""

    target: str
    rule: str = ALL_ROWS
    rows: np.ndarray | None = None
    columns: tuple[str, ...] | None = None
    models: tuple[str, ...] | None = None

    @property
    def identifier(self) -> str:
        """The branch's name in the register of a run's fits: its Target's first, since a search
        has one branch."""
        return f"{self.target}-branch-1"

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
