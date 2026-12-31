"""One scan: every offer set against what a model leaves, and the best form of each made column.

An offer is a made column in one form at one place, for every row or for one Segment's rows. The scan fits nothing: a
column's score is what it would explain of what is left, in units of the noise."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import stats

import forms
from columns import Column
from model import Segment, Term


@dataclass(frozen=True)
class Offer:
    score: float
    term: Term


class Pool:
    """The made columns on offer, each one's Training values kept so that no column is made twice."""

    def __init__(self, training):
        self.training, self.held = training, {}

    def add(self, columns) -> None:
        for column in columns:
            if column not in self.held:
                values = column.values(self.training)
                if np.isfinite(values).all() and values.std() > 1e-12:
                    self.held[column] = values

    def values(self, column: Column) -> np.ndarray:
        if column not in self.held:  # A column a term holds is made whatever its values.
            self.held[column] = column.values(self.training)
        return self.held[column]

    def __iter__(self):
        return iter(self.held)

    def __len__(self):
        return len(self.held)


def chance(score, count):
    """The log of the chance of a score as large among `count` that count for nothing, each a chi-square on 1."""
    return stats.chi2.logsf(np.maximum(score, 0.0), 1) + math.log(
        max(count, 1)
    )  # math's log takes a count of any size


def chosen(scores: np.ndarray) -> int:
    """Which form of a column is taken: the line (the first), unless a place's chance, counted over every place and kind
    tried, is less than the line's own. So how much a place must explain over a line is no number of ours: it is what
    the best of that many would by luck."""
    at = int(np.argmax(scores))
    others = int((scores[1:] > 0).sum())
    if at and scores[0] > 0 and chance(scores[at], others) >= chance(scores[0], 1):
        at = 0
    return at


def scanned(
    left, pool: Pool, columns=None, segments: list[Segment] = (), shares=None
) -> tuple[list[Offer], dict]:
    """The best offer of each made column (all the pool's, or `columns`), for every row and for each Segment's rows, and
    how many offers were scored at each depth of column: a column's steps."""
    shares = forms.PLACES if shares is None else shares
    found, counts = [], {}
    masks = [(None, None)] + [(segment, segment.rows(pool.training)) for segment in segments]
    for column in pool if columns is None else columns:
        listed, drawn = forms.offered(pool.values(column), shares, line=True)
        for segment, mask in masks:
            # Not a column that parts the Segment's own rows: how a column counts along its own length is a form's
            # to say, for every row.
            if segment is not None and column.reads() & frozenset().union(
                *(p.column.reads() for p in segment.parters)
            ):
                continue
            scores = left.scores(drawn if mask is None else drawn * mask[:, None])
            counts[column.steps] = counts.get(column.steps, 0) + int((scores > 0).sum())
            at = chosen(scores)
            if scores[at] > 0:
                found.append(Offer(float(scores[at]), Term(column, listed[at], segment)))
    found.sort(key=lambda offer: -offer.score)
    return found, counts


FINE = tuple(np.arange(2, 98.5, 1.0))


def by_kind(
    left, values: np.ndarray, term: Term, mask=None, shares=None
) -> tuple[list[Offer], int]:
    """The term's column as a line, and in each other kind of form at that kind's best place, and how many places and
    kinds were tried: the short list a yes/no Target's form is fitted from. The line is first."""
    shares = forms.PLACES if shares is None else shares
    listed, drawn = forms.offered(values, shares, line=True)
    scores = left.scores(drawn if mask is None else drawn * mask[:, None])
    found = [Offer(float(scores[0]), Term(term.column, listed[0], term.segment))]
    for kind in forms.KINDS:
        at = [i for i, form in enumerate(listed) if form.kind == kind]
        if at:
            best = at[int(np.argmax(scores[at]))]
            if scores[best] > 0:
                found.append(
                    Offer(float(scores[best]), Term(term.column, listed[best], term.segment))
                )
    return found, int((scores[1:] > 0).sum())


def placed(left, values: np.ndarray, term: Term, mask=None) -> Offer:
    """The term's column in its best form and place against what is left. Whether it is the line or a place is said at
    the few places a scan tries (`chosen`): that is the test. Which kind of place, and where, is then the best of
    every hundredth of the rows: a finer reading of the same choice and no new one."""
    listed, drawn = forms.offered(values, forms.PLACES, line=True)
    scores = left.scores(drawn if mask is None else drawn * mask[:, None])
    if chosen(scores) == 0:
        return Offer(float(scores[0]), Term(term.column, listed[0], term.segment))
    listed, drawn = forms.offered(values, FINE, line=False)
    scores = left.scores(drawn if mask is None else drawn * mask[:, None])
    best = int(np.argmax(scores))
    return Offer(float(scores[best]), Term(term.column, listed[best], term.segment))


def inside(
    left, pool: Pool, columns, parters, fewest: int, shares=None
) -> tuple[list[Offer], int]:
    """The best offer of each of `columns` for the rows of one part of one parter: a column that counts in its own way
    for some rows, as a place that a flag moves does. Each comes with the Segment it would make."""
    shares = forms.PLACES if shares is None else shares
    found, count = [], 0
    for parter in parters:
        codes = parter.codes(pool.training)
        for cell in range(parter.count):
            mask = codes == cell
            if min(mask.sum(), (~mask).sum()) < fewest:
                continue
            segment = Segment((parter,), frozenset({cell}))
            for column in columns:
                if (
                    parter.column.reads() & column.reads()
                ):  # How a column counts along its own length is a form's to say.
                    continue
                listed, drawn = forms.offered(pool.values(column), shares, line=False)
                if not listed:
                    continue
                scores = left.scores(drawn * mask[:, None])
                count += int((scores > 0).sum())
                at = int(np.argmax(scores))
                if scores[at] > 0:
                    found.append(Offer(float(scores[at]), Term(column, listed[at], segment)))
    found.sort(key=lambda offer: -offer.score)
    return found, count


def split(left, values: np.ndarray, term: Term, parters, training, fewest: int, shares=None):
    """A term the model holds, given a form and place of its own in one part of the rows and another in the rest, and
    the part a level of its own: what the three explain together beyond the term as it is, the Segment and its
    complement, the two forms, and how many were scored. `left` is what the model leaves without the term."""
    shares = forms.PLACES if shares is None else shares
    listed, drawn = forms.offered(values, shares, line=True)
    whole = float(left.scores(drawn).max())
    pull = left.left
    best, count = None, 0
    for parter in parters:
        codes = parter.codes(training)
        for cell in range(parter.count if parter.count > 2 else 1):
            mask = codes == cell
            if min(mask.sum(), (~mask).sum()) < fewest:
                continue
            A, B, L = (
                left.apart(drawn * mask[:, None]),
                left.apart(drawn * ~mask[:, None]),
                left.apart(mask[:, None].astype(float))[:, 0],
            )
            k = len(listed)
            G = np.empty((k, k, 3, 3))
            G[:, :, 0, 0] = L @ L
            G[:, :, 0, 1] = G[:, :, 1, 0] = (A.T @ L)[:, None]
            G[:, :, 0, 2] = G[:, :, 2, 0] = (B.T @ L)[None, :]
            G[:, :, 1, 1] = np.einsum("ij,ij->j", A, A)[:, None]
            G[:, :, 2, 2] = np.einsum("ij,ij->j", B, B)[None, :]
            G[:, :, 1, 2] = G[:, :, 2, 1] = A.T @ B
            g = np.empty((k, k, 3))
            g[:, :, 0], g[:, :, 1], g[:, :, 2] = (
                L @ pull,
                (A.T @ pull)[:, None],
                (B.T @ pull)[None, :],
            )
            scale = np.sqrt(
                np.maximum(np.einsum("abii->abi", G), 1e-300)
            )  # each column to size 1, so that near copies show
            G, g = G / (scale[..., :, None] * scale[..., None, :]), g / scale
            firm = np.linalg.det(G) > 1e-6
            G[~firm] = np.eye(3)
            gains = (
                np.where(
                    firm,
                    np.einsum("abi,abi->ab", g, np.linalg.solve(G, g[..., None])[..., 0]),
                    -np.inf,
                )
                / left.noise
            )
            count += 2 * k
            i, j = np.unravel_index(int(np.argmax(gains)), gains.shape)
            if best is None or gains[i, j] - whole > best[0]:
                others = frozenset(range(parter.count)) - {cell}
                best = (
                    float(gains[i, j] - whole),
                    Segment((parter,), frozenset({cell})),
                    Segment((parter,), others),
                    listed[i],
                    listed[j],
                )
    return best, count


def drawn(left, pool: Pool, columns, draws: int, seed: int, shares=None) -> dict:
    """What the best offer of each depth scores by luck: the largest score among a Predictor's lines, among the other
    forms of a Predictor, and among the columns of one join, for each of `draws` draws in which every Unit's leftover
    keeps its size and gets a sign by a coin. Offers that go together (a place beside the next, a column beside its
    near copy) then count as what they are, where counting each as a test of its own asks too much, and rows of one
    Unit go together as they do in the table.

    It is read only for columns of at most one join, which are all scanned every round. Deeper ones are chosen by
    the rows, so what was scanned of them is no fair count."""
    shares = forms.PLACES if shares is None else shares
    rng = np.random.default_rng([56, seed])
    if left.units is None:
        signs = rng.choice([-1.0, 1.0], size=(left.n, draws))
    else:
        signs = rng.choice([-1.0, 1.0], size=(int(left.units.max()) + 1, draws))[left.units]
    turned = left.left[:, None] * signs
    turned -= left.Q @ (left.Q.T @ turned)  # as a fit would leave it
    most = {"line": np.zeros(draws), 0: np.zeros(draws), 1: np.zeros(draws)}
    for column in columns:
        if column.steps > 1:
            continue
        listed, block = forms.offered(pool.values(column), shares, line=True)
        if not left.plain:
            block = block * left.root[:, None]
        inside = left.Q.T @ block
        whole = np.einsum("ij,ij->j", block, block)
        size = whole - np.einsum("ij,ij->j", inside, inside)
        alive = size > 1e-6 * np.maximum(whole, 1e-300)
        if not alive.any():
            continue
        scores = (
            (block[:, alive].T @ turned) ** 2 / size[alive][:, None] / left.noise
        )  # offers x draws
        if column.steps == 0:
            first = bool(alive[0])
            if first:
                most["line"] = np.maximum(most["line"], scores[0])
            if scores.shape[0] > first:
                most[0] = np.maximum(most[0], scores[first:].max(0))
        else:
            most[1] = np.maximum(most[1], scores.max(0))
    return most
