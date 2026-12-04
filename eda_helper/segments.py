"""Segments: naive Segments by Grouping column and time, supervised Segments on the
Validation part's errors, clusters as description only, each Segment's error measures,
and the best model per Segment.

Written by build ticket 28 (Segments); until then a stub.
"""

from __future__ import annotations

import numpy as np


def error_measures_of(actual: np.ndarray, predicted: np.ndarray, units: np.ndarray,
                      seed: int) -> dict[str, tuple[float, float, float]]:
    """A Segment's error measures (median absolute error, 90th-percentile error, the share
    missed by more than the overall 90th percentile, bias, skill; AUC and calibration for
    a yes/no Target), each by name as its estimate and 95% interval, resampling whole
    Units. The one function for a Segment's error measures."""
    raise NotImplementedError("build ticket 28 writes error_measures_of")
