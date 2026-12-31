"""Rows that follow a slope of their own: the test that finds them, and the Segments it makes.

What is asked of the Target's level, of each Predictor and of each term of the model: does its slope differ between
groups of rows? The evidence is what the model leaves, times the column, a row each (its "pull"). For every flag, and
every number cut in two, the pulls are added up by sign, and by the signs of two and of three at once, in a few matrix
products: a table of how each column's slope turns with each flag, each pair and each three. Three at once is what
finds an effect that no single column and no pair shows. A number alone is cut at every row in one pass, by running
sums of the pulls in its order, so no place is skipped.

**How many columns at once is the rows' to say, and no fixed number's.** Every two and every three are read. Where the table is narrow, every
set of every size is read at once, by adding the pulls up by the rows' patterns of signs and transforming that table
(`together`). Where it is wide, a set of three is made larger one column at a time, for as long as every cell holds the
fewest rows (`extended`). Cells whose slopes agree are then put together, so a Segment
is said by the fewest groups that hold what was found."""

from __future__ import annotations

from dataclasses import dataclass, replace
import heapq
import math
from itertools import combinations

import numpy as np
from scipy import stats

import forms
from columns import raw
from model import Base, Model, Parter, Segment, Term, cells_of


@dataclass
class Find:
    score: float  # what the cells explain of what is left, in units of the noise
    freedom: int
    terms: list  # what the model would gain, each number's cut moved to where the rows put it
    read: list  # the same with the cuts as they were read: what a gate is asked about, since a cut that
    # was moved to say the most says more than its share

    @property
    def chance(self) -> float:
        return float(stats.chi2.sf(self.score, self.freedom))

    @property
    def constants(self) -> int:
        return sum(term.constants for term in self.terms)


def parters_of(base: Base, training, shares=None) -> list[Parter]:
    """Every column that can part the rows: a flag, a category by its levels, a number above each of the places a scan
    tries. The cut that is taken is then moved to any row."""
    shares = forms.PLACES if shares is None else shares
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

    def __init__(self, model: Model, training, y, fewest: int, units=None):
        self.left = left = model.left(training, y, units)
        self.training, self.fewest, self.record = training, fewest, None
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

    def screened(self, parters: list[Parter], most: int) -> dict:
        """For one, two and three columns at once: the log of the least chance, the asked column, the parters and how
        many were asked. Flags and cut numbers by matrix products of their signs; a category by its levels; a number
        alone at every row."""
        n, J = self.own.shape
        noise, pulls, sizes = self.left.noise, self.pulls, self.sizes
        weights = None if self.left.plain else self.left.root**2
        whole = sizes.sum(0)
        best, counts = {}, {}

        def offer(size, chance, which, some, asked, every=None):
            if (
                self.record is not None and every is not None
            ):  # the whole map, for a check of it
                self.record.append((size, np.asarray(every)[np.isfinite(every)]))
            counts[size] = counts.get(size, 0) + asked
            if np.isfinite(chance) and (size not in best or chance < best[size][0]):
                best[size] = (float(chance), int(which), tuple(some))

        reads = lambda some: frozenset().union(*(p.column.reads() for p in some))
        barred = lambda some: np.array(
            [t.column is not None and bool(t.column.reads() & reads(some)) for t in self.asked]
        )
        # A category, by its levels.
        for parter in (p for p in parters if p.count > 2):
            scores = self.quick(parter.codes(self.training), parter.count)
            if scores is not None:
                chances = stats.chi2.logsf(scores, parter.count - 1)
                chances[barred((parter,))] = np.inf
                offer(
                    1,
                    chances.min(),
                    chances.argmin(),
                    (parter,),
                    int(np.isfinite(chances).sum()),
                    chances,
                )
        # Flags, and numbers cut in two: signs.
        two = [p for p in parters if p.count == 2]
        if not two:
            return {size: (*found, counts[size]) for size, found in best.items()}
        S = np.column_stack([2.0 * p.codes(self.training) - 1 for p in two])
        m = S.shape[1]
        flag = np.array([p.flag for p in two])
        names = [p.column for p in two]
        same = np.array([[a == b for b in names] for a in names])
        bar = np.column_stack([barred((p,)) for p in two])  # asked x parters
        C, D, count1 = S.T @ pulls, S.T @ sizes, S.sum(0)  # parters x asked
        W = None if weights is None else S.T @ weights
        rows_ok = lambda total, minimum: total >= minimum - 1e-9
        # One at a time.
        for k in range(m):
            if min(n + count1[k], n - count1[k]) / 2 < self.fewest or (
                W is not None
                and min(weights.sum() + W[k], weights.sum() - W[k]) / 2 < self.left.fewest
            ):
                continue
            scores = C[k] ** 2 * whole / np.maximum(whole**2 - D[k] ** 2, 1e-300) / noise
            chances = stats.chi2.logsf(scores, 1)
            chances[bar[:, k]] = np.inf
            offer(
                1,
                chances.min(),
                chances.argmin(),
                (two[k],),
                int(np.isfinite(chances).sum()),
                chances,
            )
        if most < 2 or m < 2:
            return {size: (*found, counts[size]) for size, found in best.items()}
        # Two at once: for each asked column, the pulls by the signs of every pair.
        n2 = S.T @ S
        w2 = None if weights is None else (S * weights[:, None]).T @ S
        upper = np.triu(np.ones((m, m), bool), 1) & ~same
        signs2 = [(a, b) for a in (-1, 1) for b in (-1, 1)]
        ok2 = upper.copy()
        for a, b in signs2:
            ok2 &= rows_ok(
                (n + a * count1[:, None] + b * count1[None, :] + a * b * n2) / 4, self.fewest
            )
            if w2 is not None:
                ok2 &= rows_ok(
                    (weights.sum() + a * W[:, None] + b * W[None, :] + a * b * w2) / 4,
                    self.left.fewest,
                )
        pairs_c, pairs_d = [], []
        for j in range(J):
            cab, dab = (S * pulls[:, j : j + 1]).T @ S, (S * sizes[:, j : j + 1]).T @ S
            pairs_c.append(cab)
            pairs_d.append(dab)
            score = np.zeros((m, m))
            for a, b in signs2:
                u = (a * C[:, None, j] + b * C[None, :, j] + a * b * cab) / 4
                v = (whole[j] + a * D[:, None, j] + b * D[None, :, j] + a * b * dab) / 4
                score += u**2 / np.maximum(v, 1e-300)
            valid = ok2 & ~bar[j][:, None] & ~bar[j][None, :]
            chances = np.where(valid, stats.chi2.logsf(score / noise, 3), np.inf)
            a, b = np.unravel_index(int(chances.argmin()), chances.shape)
            offer(2, chances[a, b], j, (two[a], two[b]), int(valid.sum()), chances)
        if most < 3 or m < 3:
            return {size: (*found, counts[size]) for size, found in best.items()}
        # Three at once: every flag, and every number cut at its middle place. Whatever cut is chosen is then moved
        # to any row, so three places a number would only read the same sets three times over.
        use = np.array(sorted(self.middle(two)), int)
        T3, k = S[:, use], len(use)
        signs3 = [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        i, jx, kx = np.meshgrid(np.arange(k), np.arange(k), np.arange(k), indexing="ij")
        apart = (
            (i < jx)
            & (jx < kx)
            & ~same[np.ix_(use, use)][i, jx]
            & ~same[np.ix_(use, use)][i, kx]
            & ~same[np.ix_(use, use)][jx, kx]
        )
        third = lambda values: np.stack(
            [(T3 * (values * T3[:, c])[:, None]).T @ T3 for c in range(k)], axis=2
        )
        n3 = third(np.ones(n))
        w3 = None if weights is None else third(weights)
        c1, n1 = count1[use], n2[np.ix_(use, use)]

        def cell(total, one, pair, three, a, b, c):
            return (
                total
                + a * one[i]
                + b * one[jx]
                + c * one[kx]
                + a * b * pair[i, jx]
                + a * c * pair[i, kx]
                + b * c * pair[jx, kx]
                + a * b * c * three
            ) / 8

        ok3 = apart.copy()
        for a, b, c in signs3:
            ok3 &= rows_ok(cell(n, c1, n1, n3, a, b, c), self.fewest)
            if w3 is not None:
                ok3 &= rows_ok(
                    cell(weights.sum(), W[use], w2[np.ix_(use, use)], w3, a, b, c),
                    self.left.fewest,
                )
        if ok3.any():
            for j in range(J):
                cabc, dabc = third(pulls[:, j]), third(sizes[:, j])
                cj, dj = pairs_c[j][np.ix_(use, use)], pairs_d[j][np.ix_(use, use)]
                score = np.zeros((k, k, k))
                for a, b, c in signs3:
                    u = cell(0.0, C[use, j], cj, cabc, a, b, c)
                    v = cell(whole[j], D[use, j], dj, dabc, a, b, c)
                    score += u**2 / np.maximum(v, 1e-300)
                valid = ok3 & ~bar[j][use][i] & ~bar[j][use][jx] & ~bar[j][use][kx]
                chances = np.where(valid, stats.chi2.logsf(score / noise, 7), np.inf)
                a, b, c = np.unravel_index(int(chances.argmin()), chances.shape)
                offer(
                    3,
                    chances[a, b, c],
                    j,
                    (two[use[a]], two[use[b]], two[use[c]]),
                    int(valid.sum()),
                    chances,
                )
        return {size: (*found, counts[size]) for size, found in best.items()}

    def best(
        self, model: Model, parters: list[Parter], charge: float, most: int | None = None
    ) -> list[tuple[Find, int, int]]:
        """For one, two and three columns at once, and for a larger set where the rows allow: the parting and the column
        that show the most, how many were asked, and how many columns part the rows."""
        self.model_terms = model.terms
        if most is None:  # As many columns at once as leave every cell the fewest rows.
            most = max(int(np.log2(len(self.own) / self.fewest)), 1)
        found = []
        screened = dict(self.screened(parters, min(most, 3)))
        if most > 3:
            for larger, which, count in self.extended(
                [(found[2], found[1]) for size, found in screened.items() if size > 1], parters
            ):
                if len(larger) > 3:
                    screened[len(larger)] = (0.0, which, larger, count)
        for size, (_, which, some, count) in screened.items():
            read = self.terms_of(some, which, charge)
            moved = self.moved(some, which)
            codes, cells = (
                cells_of(moved, self.training),
                int(np.prod([p.count for p in moved])),
            )
            score, _, _ = self.exact(codes, cells, which)
            found.append(
                (Find(score, cells - 1, self.terms_of(moved, which, charge), read), count, size)
            )
        return found

    def terms_of(self, some: tuple[Parter, ...], which: int, charge: float) -> list:
        """What a model would gain by these cells for this asked column: cells of like slope put together, and for
        each group but the largest a level of its own and the column's slope of its own."""
        codes, cells = cells_of(some, self.training), int(np.prod([p.count for p in some]))
        _, own, firm = self.exact(codes, cells, which)
        groups = grouped(own, firm / self.left.noise, charge)
        rows = np.bincount(codes, minlength=cells)
        most_rows = int(np.argmax([rows[group].sum() for group in groups]))
        asked, terms = self.asked[which], []
        if asked.column is not None and not self.inside[which]:
            terms.append(asked)  # The column's line for every row, which the model didn't hold.
        for group in (g for i, g in enumerate(groups) if i != most_rows):
            segment = Segment(some, frozenset(int(c) for c in group))
            terms.append(Term(None, segment=segment))
            if asked.column is not None:
                terms.append(replace(asked, segment=segment))
        return terms

    def together(self, model: Model, parters: list[Parter]) -> tuple[Find | None, int]:
        """Columns that turn a slope only together, however many of them: the clearest set, and how many were asked.

        Every sum the Segment test needs depends on a row only through its pattern of signs: which flags hold, and
        which side of its middle cut each number is on. So the pulls are first added up by pattern, one pass over the
        rows, and one transform of that table (Yates's, the fast Walsh-Hadamard transform) then gives, for every set
        of every size at once, how far each asked column's slope goes with an odd or an even number of the set
        holding. No set is skipped, none is fitted, and no number says how large a set may be. It is used where it
        is less work than reading the threes row by row: with many columns there are more patterns than rows, and
        `best` reads their twos and threes instead. The best set has its numbers' cuts moved to any row, and is then
        scored with every slope of the model fitted again."""
        self.model_terms = model.terms
        two = [p for p in parters if p.count == 2]
        two = [two[i] for i in self.middle(two)]
        m, (n, J) = len(two), self.own.shape
        if m < 2 or m * 2**m > n * m**3:
            return None, 0
        codes = cells_of(tuple(two), self.training)
        sums = np.column_stack(
            [np.bincount(codes, weights=self.pulls[:, j], minlength=2**m) for j in range(J)]
        )
        sums = sums.reshape([2] * m + [J])
        for axis in range(m):
            off, on = np.take(sums, 0, axis=axis), np.take(sums, 1, axis=axis)
            sums = np.stack([off + on, off - on], axis=axis)
        scores = (
            sums.reshape(2**m, J) ** 2 / np.maximum(self.sizes.sum(0), 1e-300) / self.left.noise
        )
        held = np.array([bin(i).count("1") for i in range(2**m)])
        scores[held < 2] = 0.0  # one column alone is a cell's to say, at every cut
        inside = np.array([[bool(i >> (m - 1 - k) & 1) for k in range(m)] for i in range(2**m)])
        for j, term in enumerate(self.asked):  # not a column asked about itself
            if term.column is not None:
                reads = np.array([bool(p.column.reads() & term.column.reads()) for p in two])
                scores[(inside & reads).any(1), j] = 0.0
        asked = int((scores > 0).sum())
        if not asked:
            return None, 0
        at, which = np.unravel_index(int(scores.argmax()), scores.shape)
        some = tuple(p for p, used in zip(two, inside[at], strict=True) if used)
        moved = self.moved(some, int(which))

        def odd_of(parters):
            odd = np.array([bin(c).count("1") % 2 for c in range(2 ** len(parters))])
            segment = Segment(parters, frozenset(int(c) for c in np.flatnonzero(odd)))
            term, terms = self.asked[which], []
            if term.column is not None and not self.inside[which]:
                terms.append(term)
            terms.append(Term(None, segment=segment))
            if term.column is not None:
                terms.append(replace(term, segment=segment))
            return odd, terms

        odd, terms = odd_of(moved)
        score, _, _ = self.exact(odd[cells_of(moved, self.training)], 2, int(which))
        return Find(score, 1, terms, odd_of(some)[1]), asked

    @staticmethod
    def middle(two: list[Parter]) -> list[int]:
        """Which of the two-way parters are read in sets of three and more: every flag, and each number at the middle
        one of its cuts."""
        cuts = {}
        for index, parter in enumerate(two):
            if not parter.flag:
                cuts.setdefault(parter.column, []).append(index)
        return [i for i, p in enumerate(two) if p.flag] + [
            some[len(some) // 2] for some in cuts.values()
        ]

    def extended(
        self, starts: list[tuple[tuple[Parter, ...], int]], parters: list[Parter]
    ) -> list[tuple[tuple[Parter, ...], int, int]]:
        """Sets made larger, the clearest first: a search through the sets and not a limit on them.

        It starts from the best set of each size already read. The set whose chance is least, counted over every set
        of its size, is taken, and every set one column larger is read. Each larger set whose chance is less than
        its own smaller one's goes back among those waiting. It ends when none is waiting. No number says how large a
        set may be: a set stops growing when a cell would hold fewer than the fewest rows, or when no further column
        makes it clearer. What this can't find is a set of which no smaller set shows anything, and that no search
        can find without reading every set of that size. It gives each set that no larger one bettered, the asked
        column, and how many sets of its size there are."""
        two = [p for p in parters if p.count == 2]
        two = [two[i] for i in self.middle(two)]
        asked = len(self.asked)
        count = lambda size: math.comb(len(two), size) * asked
        chance = lambda trial, score: float(
            stats.chi2.logsf(score, 2 ** len(trial) - 1) + np.log(max(count(len(trial)), 1))
        )
        waiting, seen, ends = [], set(), []
        for some, which in starts:
            scores = self.quick(cells_of(some, self.training), 2 ** len(some))
            if scores is not None and all(p.count == 2 for p in some):
                heapq.heappush(
                    waiting, (chance(some, scores[which]), len(waiting), some, which)
                )
        while waiting:
            now, _, some, which = heapq.heappop(waiting)
            key = (frozenset(p.column for p in some), which)
            if key in seen:
                continue
            seen.add(key)
            better = False
            for parter in two:
                column = self.asked[which].column
                if parter.column in {p.column for p in some} or (
                    column is not None and parter.column.reads() & column.reads()
                ):
                    continue
                trial = (*some, parter)
                scores = self.quick(cells_of(trial, self.training), 2 ** len(trial))
                if scores is not None and chance(trial, scores[which]) < now:
                    heapq.heappush(
                        waiting,
                        (chance(trial, scores[which]), len(waiting) + len(seen), trial, which),
                    )
                    better = True
            if not better:
                ends.append((now, some, which))
        return [
            (some, which, count(len(some)))
            for _, some, which in sorted(ends, key=lambda e: e[0])[:1]
        ]

    def moved(self, some: tuple[Parter, ...], which: int) -> tuple[Parter, ...]:
        """The parters with each number's cut moved to where the cells show the most: every row is tried, by running
        sums of the pulls within the cells the other parters make."""
        some = list(some)
        pulls, sizes, n = self.pulls[:, which], self.sizes[:, which], len(self.pulls)
        for i, parter in enumerate(some):
            if parter.levels or parter.flag:
                continue
            others = tuple(some[:i] + some[i + 1 :])
            codes = cells_of(others, self.training) if others else np.zeros(n, int)
            values = parter.column.values(self.training)
            order = np.argsort(values, kind="stable")
            score, fine = np.zeros(n), np.ones(n, bool)
            for cell in np.unique(codes):
                inside = codes[order] == cell
                low, held, rows = (
                    np.cumsum(pulls[order] * inside),
                    np.cumsum(sizes[order] * inside),
                    np.cumsum(inside),
                )
                high, rest = low[-1] - low, held[-1] - held
                score += low**2 / np.maximum(held, 1e-300) + high**2 / np.maximum(rest, 1e-300)
                fine &= (rows >= self.fewest) & (rows[-1] - rows >= self.fewest)
            fine[:-1] &= values[order][1:] > values[order][:-1]
            fine[-1] = False
            if fine.any():
                at = int(np.argmax(np.where(fine, score, -np.inf)))
                some[i] = replace(
                    parter, cut=float((values[order][at] + values[order][at + 1]) / 2)
                )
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
