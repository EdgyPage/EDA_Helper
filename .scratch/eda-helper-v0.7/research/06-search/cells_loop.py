"""The Segment test one parting at a time: the loop that `cells.py` replaced, kept as what its map is checked against
(`segment_map.py`, and a test). It cuts a number at three places and moves the cut along a grid; nothing else reads it."""

from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import combinations

import numpy as np
from scipy import stats

from columns import raw
from model import Base, Model, Parter, Segment, Term, cells_of


@dataclass
class Find:
    score: float  # what the cells explain of what is left, in units of the noise
    freedom: int
    terms: list  # what the model would gain

    @property
    def chance(self) -> float:
        return float(stats.chi2.sf(self.score, self.freedom))

    @property
    def constants(self) -> int:
        return sum(term.constants for term in self.terms)


def parters_of(base: Base, training, shares=(25, 50, 75)) -> list[Parter]:
    """Every column that can part the rows: a flag, a category by its levels, a number above a few of its places."""
    found = [Parter(raw(f), base.low[f] + 1e-9, flag=True) for f in base.flags]
    found += [
        Parter(raw(g), levels=tuple(sorted(training[g].astype(str).unique())))
        for g in base.groups
    ]
    for n in base.numbers:
        found += [
            Parter(raw(n), float(place))
            for place in np.unique(np.percentile(training[n], shares))
        ]
    return found


def sets_of(parters: list[Parter], most: int = 3, numbers: int = 2) -> list[tuple[Parter, ...]]:
    """Each parter alone, and every two and three of those that part the rows in two: no column twice, and at most
    `numbers` cuts of a number, since what three numbers do together a joined column says better."""
    two = [p for p in parters if p.count == 2]
    found = [(p,) for p in parters]
    for size in range(2, most + 1):
        found += [
            some
            for some in combinations(two, size)
            if len({p.column for p in some}) == size
            and sum(not p.flag for p in some) <= numbers
        ]
    return found


class Cells:
    """What a model leaves, ready to be asked about any parting of the rows."""

    def __init__(self, model: Model, training, y, fewest: int):
        self.left = left = model.left(training, y)
        self.training, self.fewest = training, fewest
        X = left.X
        self.inverse = np.linalg.pinv(X.T @ X)
        base = model.base
        held = {term.key: 1 + i for i, term in enumerate(model.terms)}
        # What is asked: the level, each number and flag as a line, and each term the model holds for every row.
        asked = [Term(None)] + [
            Term(raw(n)).learned(training) for n in [*base.numbers, *base.flags]
        ]
        asked += [
            t
            for t in model.terms
            if t.segment is None and t.column is not None and t.form.kind != "line"
        ]
        self.asked, own, self.inside = asked, [], []
        pulls = []
        for term in asked:
            at = 0 if term.column is None else held.get(term.key)
            self.inside.append(at is not None)
            if (
                at is not None
            ):  # In the model: the column less what the other columns say of it.
                own.append(X @ self.inverse[:, at] / max(self.inverse[at, at], 1e-300))
                pulls.append(own[-1] * left.left)
            else:
                # Not in the model: what is asked is whether its slope differs between the cells, so its one slope
                # for every row is taken out first. A line that counts for all rows is a line's step, not a Segment's.
                own.append(left.apart(term.drawn(training)[:, None])[:, 0])
                slope = (own[-1] @ left.left) / max(own[-1] @ own[-1], 1e-300)
                pulls.append(own[-1] * (left.left - slope * own[-1]))
        self.own = np.column_stack(own)
        self.inside = np.array(self.inside)
        self.pulls, self.sizes = np.column_stack(pulls), self.own * self.own

    def quick(self, codes: np.ndarray, count: int) -> np.ndarray | None:
        """Each asked column's score for these cells, nearly: the cells' own slopes taken one column at a time."""
        rows = np.bincount(codes, minlength=count)
        if rows.min() < self.fewest:
            return None
        if (
            not self.left.plain
            and np.bincount(codes, weights=self.left.root**2, minlength=count).min()
            < self.left.fewest
        ):
            return None  # A cell must be expected to hold enough of the rarer outcome.
        order = np.argsort(codes, kind="stable")
        starts = np.r_[0, np.cumsum(rows)[:-1]]
        pulls = np.add.reduceat(self.pulls[order], starts, axis=0)
        sizes = np.add.reduceat(self.sizes[order], starts, axis=0)
        return (pulls**2 / np.maximum(sizes, 1e-300)).sum(0) / self.left.noise

    def exact(
        self, codes: np.ndarray, count: int, which: int
    ) -> tuple[float, np.ndarray, np.ndarray]:
        """One asked column's score for these cells with every slope of the model fitted again, each cell's own slope
        less the common one, and how firmly each is known."""
        X, left = self.left.X, self.left
        term = self.asked[which]
        if self.inside[which]:
            z = (
                X[:, 0]
                if term.column is None
                else X[:, 1 + [t.key for t in self.model_terms].index(term.key)]
            )
            inverse, pulled = self.inverse, left.left
        else:  # With the column's one slope for every row in the model first.
            z = term.drawn(self.training) * left.root
            X = np.column_stack([X, z])
            inverse = np.linalg.pinv(X.T @ X)
            pulled = left.left - X @ (inverse @ (X.T @ left.left))
        pull = np.array([z[codes == c] @ pulled[codes == c] for c in range(count)])
        across = np.column_stack([X[codes == c].T @ z[codes == c] for c in range(count)])
        firm = (
            np.diag([z[codes == c] @ z[codes == c] for c in range(count)])
            - across.T @ inverse @ across
        )
        own = np.linalg.pinv(firm, rcond=1e-9) @ pull
        return float(pull @ own / left.noise), own, np.diag(firm)

    def best(
        self, model: Model, parters: list[Parter], charge: float, most: int = 3
    ) -> list[tuple[Find, int, int]]:
        """For one, two and three columns at once: the parting and the column that show the most, how many were asked,
        and how many columns part the rows."""
        self.model_terms = model.terms
        tops, counts = {}, {}
        for some in sets_of(parters, most):
            codes, cells = cells_of(some, self.training), int(np.prod([p.count for p in some]))
            scores = self.quick(codes, cells)
            if scores is None:
                continue
            counts[len(some)] = counts.get(len(some), 0) + len(scores)
            chances = stats.chi2.logsf(scores, cells - 1)
            # Not a column that parts these cells: how a column counts along its own length is a form's to say.
            reads = frozenset().union(*(p.column.reads() for p in some))
            chances[
                [t.column is not None and bool(t.column.reads() & reads) for t in self.asked]
            ] = 0.0
            which = int(np.argmin(chances))
            if len(some) not in tops or chances[which] < tops[len(some)][0]:
                tops[len(some)] = (float(chances[which]), which, some)
        found = []
        for size, (_, which, some) in tops.items():
            some = self.moved(some, which)
            codes, cells = cells_of(some, self.training), int(np.prod([p.count for p in some]))
            score, own, firm = self.exact(codes, cells, which)
            groups = grouped(own, firm / self.left.noise, charge)
            rows = np.bincount(codes, minlength=cells)
            most_rows = int(np.argmax([rows[group].sum() for group in groups]))
            asked, terms = self.asked[which], []
            if asked.column is not None and not self.inside[which]:
                terms.append(
                    asked
                )  # The column's line for every row, which the model didn't hold.
            for group in (g for i, g in enumerate(groups) if i != most_rows):
                segment = Segment(some, frozenset(int(c) for c in group))
                terms.append(Term(None, segment=segment))
                if asked.column is not None:
                    terms.append(replace(asked, segment=segment))
            found.append((Find(score, cells - 1, terms), counts[size], size))
        return found

    def moved(self, some: tuple[Parter, ...], which: int) -> tuple[Parter, ...]:
        """The parters with each number's cut moved to where the cells show the most."""
        some = list(some)
        for i, parter in enumerate(some):
            if parter.levels or parter.flag:
                continue
            values, best = parter.column.values(self.training), (-np.inf, parter)
            for place in np.unique(np.percentile(values, np.arange(10, 91, 5))):
                tried = replace(parter, cut=float(place))
                now = some[:i] + [tried] + some[i + 1 :]
                scores = self.quick(
                    cells_of(tuple(now), self.training), int(np.prod([p.count for p in now]))
                )
                if scores is not None and scores[which] > best[0]:
                    best = (float(scores[which]), tried)
            some[i] = best[1]
        return tuple(some)


def grouped(own: np.ndarray, firm: np.ndarray, charge: float) -> list[np.ndarray]:
    """The cells in the fewest groups of like slope: each further group must explain more than its charge."""
    order = np.argsort(own)
    v, w = own[order], np.maximum(firm[order], 1e-12)

    def spread(a, b):
        mean = np.average(v[a:b], weights=w[a:b])
        return float((w[a:b] * (v[a:b] - mean) ** 2).sum())

    n = len(v)
    best = {(0, 0): (0.0, [])}
    for k in range(1, n + 1):
        for end in range(k, n + 1):
            options = [
                (
                    best[(k - 1, start)][0] + spread(start, end),
                    best[(k - 1, start)][1] + [(start, end)],
                )
                for start in range(k - 1, end)
                if (k - 1, start) in best
            ]
            if options:
                best[(k, end)] = min(options, key=lambda o: o[0])
    k = min(range(2, n + 1), key=lambda k: best[(k, n)][0] + charge * 2 * k)
    return [order[a:b] for a, b in best[(k, n)][1]]
