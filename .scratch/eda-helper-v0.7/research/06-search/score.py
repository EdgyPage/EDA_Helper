"""How much of what can be caught a model catches on the fresh rows, and what the fitted answer key catches."""

from __future__ import annotations

import numpy as np

import fits


def caught(
    mean: np.ndarray, y: np.ndarray, truth: np.ndarray, y_training: np.ndarray, yes_no: bool
) -> float:
    """100 for a model as good as the true mean, 0 for Training's average."""
    lost = lambda m: float(fits.lost_by_mean(m, y, yes_no).sum())
    average = lost(np.full(len(y), y_training.mean()))
    return 100 * (average - lost(mean)) / (average - lost(truth))


def possible(made) -> float:
    """What the answer key catches when its one slope is fitted on Training: the most any search can, bounded by noise."""
    X = lambda signal: np.column_stack([np.ones(len(signal)), signal])
    beta = fits.fitted(X(made.signal[0]), made.y[0], made.yes_no)
    eta = X(made.signal[2]) @ beta
    mean = 1 / (1 + np.exp(-eta)) if made.yes_no else eta
    return caught(mean, made.y[2], made.mean, made.y[0], made.yes_no)
