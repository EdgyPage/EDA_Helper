"""The column cache: one `.npy` memmap per column, written in the convert-and-cache pass
with one-pass statistics merged across chunks, and kept in the Study between runs. Exact
quantiles come from a column's memmap, and a stated, seeded sample from here.

Written by build ticket 04 (the column cache, the Clean dataset and Derived sets); until
then a stub.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .records import Sample


def cached_column(cache_folder: Path, column: str) -> np.ndarray:
    """The cached `column` from `cache_folder`, mapped from its `.npy` file without being
    read into memory. The one function that opens a cached column."""
    raise NotImplementedError("build ticket 04 writes cached_column")


def exact_quantiles(values: np.ndarray, probabilities: list[float]) -> list[float]:
    """The exact quantiles of `values` at each of `probabilities`, such as [0.25, 0.5,
    0.75], missing values left out. The one function for quantiles."""
    raise NotImplementedError("build ticket 04 writes exact_quantiles")


def stated_sample(population: int, size: int, seed: int) -> Sample:
    """A seeded sample of `size` row numbers out of `population` rows, with how it was
    drawn, for work that can't read every row; the Report states N, n, the method and the
    seed. The one function that draws a sample."""
    raise NotImplementedError("build ticket 04 writes stated_sample")
