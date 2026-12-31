"""Fits, losses, and what a fit leaves unexplained.

A number Target is fitted by least squares and judged by squared error. A yes/no Target is fitted by the logistic model
and judged by minus twice the log of the chance given to what happened. `Left` is what every scan reads: the rows'
weights and what the fit leaves, so that one further column can be scored without a fit (the score test)."""

from __future__ import annotations

import numpy as np
from scipy import special

RIDGE = 1e-6


def fitted(
    X: np.ndarray, y: np.ndarray, yes_no: bool, start: np.ndarray | None = None
) -> np.ndarray:
    """The slopes of a line in X's columns, the first its level. It stops when it has converged."""
    hold = RIDGE * len(y) * np.eye(X.shape[1])
    hold[0, 0] = 0.0
    if not yes_no:
        return np.linalg.solve(X.T @ X + hold, X.T @ y)
    beta = np.zeros(X.shape[1]) if start is None or len(start) != X.shape[1] else start.copy()
    before = np.inf
    for _ in range(
        100
    ):  # Newton's steps, halved where one overshoots; the limit is for a fit that doesn't settle.
        eta = np.clip(X @ beta, -30, 30)
        mu = special.expit(eta)
        w = np.maximum(mu * (1 - mu), 1e-9)
        step = np.linalg.solve((X * w[:, None]).T @ X + hold, X.T @ (y - mu) - hold @ beta)
        now = float(lost(X @ beta, y, True).sum() + beta @ hold @ beta)
        if before - now < 1e-9 * max(abs(now), 1.0) and before < np.inf:
            break
        before, size = now, 1.0
        while (
            size > 1e-4 and float(lost(X @ (beta + size * step), y, True).sum()) > now + 1e-12
        ):
            size /= 2
        beta = beta + size * step
    return beta


def lost(eta: np.ndarray, y: np.ndarray, yes_no: bool) -> np.ndarray:
    """Each row's loss, from the line's value `eta`."""
    if not yes_no:
        return (y - eta) ** 2
    return 2 * (np.logaddexp(0, eta) - y * eta)


def lost_by_mean(mean: np.ndarray, y: np.ndarray, yes_no: bool) -> np.ndarray:
    """Each row's loss, from a mean or a chance."""
    if not yes_no:
        return (y - mean) ** 2
    p = np.clip(mean, 1e-9, 1 - 1e-9)
    return -2 * (y * np.log(p) + (1 - y) * np.log(1 - p))


class Left:
    """What a fit leaves on its rows. `scores(F)` says how much each column of F would explain of it, in units of the
    noise: about a chi-square on 1 where the column counts for nothing."""

    fewest = 5.0  # of the rarer outcome, expected on each side of a column that is nothing for some rows: the usual
    # least for a chi-square to hold (Cochran)

    def __init__(
        self,
        X: np.ndarray,
        y: np.ndarray,
        beta: np.ndarray,
        yes_no: bool,
        units: np.ndarray | None = None,
    ):
        self.units = (
            units  # each row's Unit, as a number from 0; None where every row is its own
        )
        eta = X @ beta
        if yes_no:
            mu = special.expit(np.clip(eta, -30, 30))
            self.root = np.sqrt(np.maximum(mu * (1 - mu), 1e-9))
            self.left = (y - mu) / self.root
            self.noise = 1.0
        else:
            self.root = np.ones(len(y))
            self.left = y - eta
            self.noise = float(self.left @ self.left) / max(len(y) - X.shape[1], 1)
        self.plain = not yes_no
        self.X = X * self.root[:, None]
        q, r = np.linalg.qr(self.X)
        self.Q = q[:, np.abs(np.diag(r)) > 1e-9 * np.abs(np.diag(r)).max()]
        self.left = self.left - self.Q @ (
            self.Q.T @ self.left
        )  # exactly at right angles, whatever the ridge left
        self.n = len(y)

    def apart(self, F: np.ndarray) -> np.ndarray:
        """F's columns less what the model's columns say of them, on the rows' weights."""
        if not self.plain:
            F = F * self.root[:, None]
        return F - self.Q @ (self.Q.T @ F)

    def held(self, rows: np.ndarray) -> np.ndarray:
        """How much each set of rows (a column of yes and no each) can say: its rows for a number Target, and for a
        yes/no one the yeses or noes the model expects of it, whichever are fewer, nearly."""
        return (
            rows.T.astype(float) @ (self.root**2)
            if not self.plain
            else rows.sum(0).astype(float)
        )

    def sure(self, F: np.ndarray) -> tuple[float, int]:
        """What F's columns explain together of what is left, with the noise read from the rows themselves, a Unit at a
        time: about a chi-square on as many as the columns that count, where none of them counts for anything.

        `scores` takes every row's leftover as alike and apart, which ranks offers well and fast. This is what a gate
        reads: it stays right where rows of one Unit go together, and where a number's leftover spreads with a column."""
        apart = self.apart(F)
        if not self.plain and self.units is None:
            # A yes/no Target with a row a Unit: the chance of a yes says what the noise must be, so nothing is read
            # from the rows, which would only cost a rare outcome its say.
            whole = apart.T @ self.left
            spread = apart.T @ apart
            scale = np.sqrt(np.maximum(np.diag(spread), 1e-300))
            solved = np.linalg.pinv(spread / np.outer(scale, scale), rcond=1e-9, hermitian=True)
            return float((whole / scale) @ solved @ (whole / scale)), int(
                np.linalg.matrix_rank(spread / np.outer(scale, scale), tol=1e-9)
            )
        pulls = apart * self.left[:, None]
        if self.units is not None:
            order = np.argsort(self.units, kind="stable")
            starts = np.flatnonzero(np.r_[True, np.diff(self.units[order]) > 0])
            pulls = np.add.reduceat(pulls[order], starts, axis=0)
        whole = pulls.sum(0)
        spread = pulls.T @ pulls
        scale = np.sqrt(np.maximum(np.diag(spread), 1e-300))
        solved = np.linalg.pinv(spread / np.outer(scale, scale), rcond=1e-9, hermitian=True)
        return float((whole / scale) @ solved @ (whole / scale)), int(
            np.linalg.matrix_rank(spread / np.outer(scale, scale), tol=1e-9)
        )

    def scores(self, F: np.ndarray) -> np.ndarray:
        # What is left is at right angles to the model's columns, so a column's pull on it needs no fit: only its
        # size once the model's columns are taken out of it.
        if not self.plain:
            F = F * self.root[:, None]
        inside = self.Q.T @ F
        whole = np.einsum("ij,ij->j", F, F)
        size = whole - np.einsum("ij,ij->j", inside, inside)
        alive = size > 1e-6 * np.maximum(whole, 1e-300)
        if not self.plain and self.fewest:
            # A column that is nothing for most rows is scored only where the rows it reads, and the rest, are each
            # expected to hold enough of the rarer outcome: with fewer, a score is no chi-square and luck looks like
            # a find.
            on = F != 0
            reads = self.held(on)
            alive &= (reads >= self.fewest) & (
                (self.held(np.ones((len(F), 1), bool))[0] - reads >= self.fewest) | on.all(0)
            )
        return np.where(
            alive, (self.left @ F) ** 2 / np.where(alive, size, 1.0) / self.noise, 0.0
        )
