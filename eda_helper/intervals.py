"""The intervals and adjustments every claim shares: the one bootstrap interval, the block
bootstrap, the interval that resamples whole Units, and Holm over declared hypotheses and
Benjamini-Hochberg over the rest, each over one family, the run's Objective.

Written by build ticket 11 (effect sizes, intervals and multiplicity); until then a stub.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np


def bootstrap_interval(values: np.ndarray, statistic: Callable[[np.ndarray], float],
                       seed: int) -> tuple[float, float]:
    """The 95% bootstrap interval of `statistic` over `values`, seeded. The one bootstrap
    interval."""
    raise NotImplementedError("build ticket 11 writes bootstrap_interval")


def block_bootstrap_interval(values: np.ndarray,
                             statistic: Callable[[np.ndarray], float],
                             seed: int) -> tuple[float, float, int]:
    """The 95% block-bootstrap interval of `statistic` over `values` in time order, seeded,
    and the block length it chose from the data's autocorrelation, which the Report
    states."""
    raise NotImplementedError("build ticket 11 writes block_bootstrap_interval")


def unit_resampled_interval(values: np.ndarray, units: np.ndarray,
                            statistic: Callable[[np.ndarray], float],
                            seed: int) -> tuple[float, float]:
    """The 95% interval of `statistic` over `values`, resampling whole Units (or
    locations), each row's Unit given in `units`, seeded."""
    raise NotImplementedError("build ticket 11 writes unit_resampled_interval")


def holm_adjusted(p_values: list[float]) -> list[float]:
    """Each p-value of one family of declared hypotheses after Holm's adjustment, in the
    order given."""
    raise NotImplementedError("build ticket 11 writes holm_adjusted")


def benjamini_hochberg_adjusted(p_values: list[float]) -> list[float]:
    """Each p-value of one family's exploratory findings after the Benjamini-Hochberg
    adjustment, in the order given."""
    raise NotImplementedError("build ticket 11 writes benjamini_hochberg_adjusted")
