"""The shape of each number Predictor's relation to a Target: a line, a curve, bends or jumps.

`shapes_of(table, target, units, rules)` is the whole procedure of ticket 03, and `Rules` holds
each of its constants. It reads numpy and scipy only.

**One pass scores every place.** With the rows in a Predictor's order, the running sum of what
is left over scores a jump after every row, and the running sum of that sum scores a bend at every
row (`_Scan`). So placing a break exactly costs one sort and a few sums, not a fit a place.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy import optimize, special

TINY = 1e-9


@dataclass(frozen=True, kw_only=True)
class Rules:
    """The constants. `level` is the chance of any false find in a table. `counting` is
    "criterion" (a break stays while the criterion falls), "test" (while a repeated search says
    that something is missed) or "both". `penalty` multiplies the log of the rows, the price of
    one more constant. `everything` skips no search, for comparing."""

    level: float = 0.05
    inner_level: float = 0.05
    level_falls: bool = False
    ignore_units: bool = False
    draws: int = 999
    gate_places: int = 24
    fewest_units: int = 30
    fewest_share: float = 0.02
    counting: str = "both"
    penalty: float = 1.0
    jump_extra: float = 1.0
    curves_with_breaks: int = 3
    most_breaks: int | None = None
    everything: bool = False
    sure: float = 1.645
    takeoff_gap: float = 0.1
    takeoff_share: float = 0.5
    better_pass: bool = False  # Added after the main run, which ran without it.
    repeats: int = 200
    seed: int = 0


# --- The scales a relation may be straight on ------------------------------------------------


@dataclass(frozen=True)
class Scale:
    """`family` is "line", "power" (0 is the log), "exp" or "pole" (one over what is left to a
    limit), with its one constant."""

    family: str = "line"
    constant: float = 1.0
    low: float = 0.0
    spread: float = 1.0

    def of(self, x: np.ndarray) -> np.ndarray:
        if self.family == "line":
            return (x - self.low) / self.spread
        if self.family == "power":
            v = np.maximum(x + self.low, TINY) / self.spread
            return np.log(v) if abs(self.constant) < 1e-6 else (v ** self.constant - 1) / self.constant
        if self.family == "exp":
            return np.expm1(self.constant * np.minimum((x - self.low) / self.spread,
                                                       5 / max(self.constant, 0.2))) / self.constant
        left = np.maximum(1 + self.constant - (x - self.low) / self.spread, self.constant / 2)
        return 1 / left

    @property
    def name(self) -> str:
        if self.family == "power":
            for value, word in ((0, "log"), (0.5, "root"), (-1, "inverse"), (2, "square"),
                                (-0.5, "inverse root")):
                if abs(self.constant - value) < 0.15:
                    return word
        return f"{self.family} {self.constant:.2g}"


LADDERS = {"power": (-2.0, -1.0, -0.5, 0.0, 0.5, 2.0, 3.0), "exp": (-3.0, -2.0, -1.0, -0.5, 0.5, 1.0, 2.0),
           "pole": (0.01, 0.03, 0.1, 0.3)}


def scales_for(x: np.ndarray) -> list[Scale]:
    """The scales to try on `x`, coarse: the best is made exact later."""
    found = []
    low, high = x.min(), x.max()
    if low >= 0:
        shift = 0.0 if low > 0 else x[x > 0].min()
        middle = np.median(x) + shift
        found += [Scale("power", c, shift, middle) for c in LADDERS["power"]]
    found += [Scale("exp", c, x.mean(), x.std()) for c in LADDERS["exp"]]
    found += [Scale("pole", c, low, high - low) for c in LADDERS["pole"]]
    return found


# --- A shape ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Shape:
    """Straight on `scale` between `breaks`: each a (kind, place), a place being a value of the
    Predictor. Kinds: "bend" (a hinge), "jump" (a flag), "both", and "root" or "root before", a bend
    that starts at its steepest, past the break or before it."""

    scale: Scale = Scale()
    breaks: tuple[tuple[str, float], ...] = ()

    def terms(self, x: np.ndarray) -> np.ndarray:
        g = self.scale.of(x)
        columns = [g]
        for kind, place in self.breaks:
            columns += _terms_of(kind, g, x > place, self.scale.of(np.array([place]))[0])
        return np.column_stack(columns)

    @property
    def size(self) -> int:
        """Its constants, places and choices counted, past a line's one slope."""
        return (self.scale.family != "line") + sum(COSTS[kind] for kind, _ in self.breaks)

    @property
    def kind(self) -> str:
        if not self.breaks:
            return "line" if self.scale.family == "line" else "curve"
        jumps = [kind in ("jump", "both") for kind, _ in self.breaks]
        return "jump" if all(jumps) else "bend and jump" if any(jumps) else "bend"


COSTS = {"bend": 2, "jump": 2, "both": 3, "root": 3, "root before": 3}


def _terms_of(kind: str, g: np.ndarray, past: np.ndarray, at: float) -> list[np.ndarray]:
    if kind == "bend":
        return [np.where(past, g - at, 0.0)]
    if kind == "jump":
        return [past.astype(float)]
    if kind == "both":
        return [past.astype(float), np.where(past, g - at, 0.0)]
    if kind == "root":
        return [np.where(past, np.sqrt(np.abs(g - at)), 0.0)]
    return [np.where(past, 0.0, np.sqrt(np.abs(g - at)))]


# --- A Target as weighted least squares ---------------------------------------------------------


@dataclass
class Work:
    """The Target as a weighted regression: for a number, itself; for a yes/no one, the
    working response at the last fit. `noise` is the error variance on that scale."""

    y: np.ndarray
    root: np.ndarray
    noise: float
    fits: int = 0


def logit_fit(X: np.ndarray, y: np.ndarray, weight: np.ndarray | None = None,
              start: np.ndarray | None = None) -> np.ndarray:
    """A logistic regression's line, by Newton steps, to convergence."""
    weight = np.ones(len(y)) if weight is None else weight
    beta = np.zeros(X.shape[1])
    eta = np.zeros(len(y)) if start is None else start
    last = np.inf
    for _ in range(50):
        p = special.expit(eta)
        w = np.maximum(p * (1 - p), 1e-6)
        z = eta + (y - p) / w
        r = np.sqrt(w * weight)
        beta = np.linalg.lstsq(X * r[:, None], z * r, rcond=1e-10)[0]
        eta = np.clip(X @ beta, -15, 15)
        deviance = -2 * np.sum(weight * (y * eta - np.logaddexp(0, eta)))
        if abs(last - deviance) < 1e-6 * (abs(deviance) + 1):
            break
        last = deviance
    return beta


def _deviance(X: np.ndarray, y: np.ndarray) -> float:
    eta = np.clip(X @ logit_fit(X, y), -15, 15)
    return float(-2 * np.sum(y * eta - np.logaddexp(0, eta)))


def fitted(X: np.ndarray, y: np.ndarray, binary: bool, weight: np.ndarray | None = None
           ) -> np.ndarray:
    if binary:
        return logit_fit(X, y, weight)
    if weight is None:
        return np.linalg.lstsq(X, y, rcond=1e-10)[0]
    r = np.sqrt(weight)
    return np.linalg.lstsq(X * r[:, None], y * r, rcond=1e-10)[0]


def work_at(X: np.ndarray, y: np.ndarray, binary: bool) -> Work:
    beta = fitted(X, y, binary)
    eta = X @ beta
    if not binary:
        left = y - eta
        return Work(y, np.ones(len(y)), float(left @ left) / (len(y) - X.shape[1]), 1)
    eta = np.clip(eta, -15, 15)
    p = special.expit(eta)
    w = np.maximum(p * (1 - p), 1e-4)
    return Work(eta + (y - p) / w, np.sqrt(w), 1.0, 5)


def basis_of(X: np.ndarray) -> np.ndarray:
    """An orthonormal basis of `X`'s columns, without those that repeat others."""
    size = np.sqrt((X ** 2).sum(0))
    u, s, _ = np.linalg.svd(X[:, size > 0] / size[size > 0], full_matrices=False)
    return u[:, s > 1e-7 * s[0]]


def _basis_and_own_parts(X: np.ndarray):
    """The basis of `X`, and a function giving the part of one column that the others don't hold:
    all 0 where they hold all of it. One decomposition serves every column."""
    size = np.sqrt((X ** 2).sum(0))
    X = X / np.where(size > 0, size, 1)
    u, s, vt = np.linalg.svd(X, full_matrices=False)
    keep = s > 1e-7 * s[0]
    u, s, vt = u[:, keep], s[keep], vt[keep]

    def own_part(i: int) -> np.ndarray:
        if (vt[:, i] ** 2).sum() < 1 - 1e-6:
            return np.zeros((len(X), 1))
        part = u @ (vt[:, i] / s)
        return (part / (part @ part))[:, None]

    return u, own_part


# --- Every place in one pass ---------------------------------------------------------------------


class _Scan:
    """The rows in one Predictor's order, to score a break after each of its values."""

    def __init__(self, x: np.ndarray, work: Work, fewest: int):
        self.order = np.argsort(x, kind="stable")
        self.x = x[self.order]
        self.root = work.root[self.order]
        self.fewest = fewest
        n = len(x)
        last_of_value = np.r_[self.x[1:] > self.x[:-1], False]
        counts = np.arange(1, n + 1)
        self.allowed = last_of_value & (counts >= fewest) & (n - counts >= fewest)

    def gains(self, scale: Scale, Q: np.ndarray, left: np.ndarray, near: list[float]
              ) -> dict[str, np.ndarray]:
        """How much the squared error falls with a bend, a jump or both after each row, given
        the basis `Q` of what is already fitted and what it leaves over, both in sorted order. No
        place leaves fewer than the fewest rows between it and one of `near`."""
        g = scale.of(self.x)
        past = lambda v: v.sum(0) - np.cumsum(v, axis=0)
        r = self.root
        flag_left = past(r * left)
        hinge_left = past(r * g * left) - g * flag_left
        rQ = r[:, None] * Q
        flag_Q = past(rQ)
        hinge_Q = past(g[:, None] * rQ) - g[:, None] * flag_Q
        w = r * r
        w0, w1, w2 = past(w), past(w * g), past(w * g * g)
        flag_raw, hinge_raw = w0, w2 - 2 * g * w1 + g * g * w0
        flag2 = flag_raw - (flag_Q ** 2).sum(1)
        hinge2 = hinge_raw - (hinge_Q ** 2).sum(1)
        cross = (w1 - g * w0) - (flag_Q * hinge_Q).sum(1)
        ok = self.allowed.copy()
        for place in near:
            at = np.searchsorted(self.x, place, side="right")
            ok[max(at - self.fewest, 0):at + self.fewest] = False
        good_f, good_h = ok & (flag2 > 1e-6 * flag_raw), ok & (hinge2 > 1e-6 * hinge_raw)
        with np.errstate(all="ignore"):
            jump = np.where(good_f, flag_left ** 2 / flag2, 0)
            bend = np.where(good_h, hinge_left ** 2 / hinge2, 0)
            det = flag2 * hinge2 - cross ** 2
            both = np.where(good_f & good_h & (det > 1e-6 * flag2 * hinge2),
                            (hinge2 * flag_left ** 2 - 2 * cross * flag_left * hinge_left
                             + flag2 * hinge_left ** 2) / det, 0)
        return {"bend": bend, "jump": jump, "both": both}


# --- One Predictor's shape ------------------------------------------------------------------------


@dataclass
class Tried:
    shape: Shape
    error: float
    criterion: float


@dataclass
class Found:
    """What is said of one Predictor. `kind` is "none", "line", "curve", "bend", "jump" or "bend and
    jump"; `possible` the other kinds and `counts` the other numbers of breaks not ruled out."""

    kind: str = "none"
    shape: Shape = Shape()
    possible: tuple[str, ...] = ()
    counts: tuple[int, ...] = ()
    capped: bool = False
    takeoffs: tuple = ()
    intervals: tuple = ()
    line_t: float = 0.0
    shape_t: float = 0.0
    none_share: float = 1.0
    hint: bool = False


class _OnePredictor:
    """The search for one Predictor's shape, beside the columns `A` of everything else."""

    def __init__(self, x, A, work, codes, rules):
        self.x, self.rules, self.work, self.codes = x, rules, work, codes
        n = len(x)
        rows_a_unit = n / (codes[-1] + 1 if len(codes) else 1)
        self.fewest = int(max(rules.fewest_units * rows_a_unit, rules.fewest_share * n))
        self.scan = _Scan(x, work, self.fewest)
        o = self.scan.order
        self.xs = self.scan.x
        self.QA = basis_of(A[o] * work.root[o][:, None])
        t = (work.y * work.root)[o]
        self.t = t - self.QA @ (self.QA.T @ t)
        self.codes_sorted = codes[o]
        self.price = rules.penalty * np.log(n)
        self.fits = 0
        self.passes = 0
        self.noise = work.noise
        self.tried: dict[Shape, Tried] = {}

    def _terms(self, shape):
        B = shape.terms(self.xs) * self.scan.root[:, None]
        return B - self.QA @ (self.QA.T @ B)

    def _left(self, B):
        size = np.sqrt((B ** 2).sum(0))
        B = B[:, size > 0] / size[size > 0]
        q, r = np.linalg.qr(B)
        keep = np.abs(np.diag(r)) > 1e-6
        q = q[:, keep] if keep.all() else basis_of(B)
        return q, self.t - q @ (q.T @ self.t)

    def try_(self, shape: Shape) -> Tried:
        if shape not in self.tried:
            self.fits += 1
            _, left = self._left(self._terms(shape))
            error = float(left @ left)
            jumps = sum(kind in ("jump", "both") for kind, _ in shape.breaks)
            self.tried[shape] = Tried(shape, error, error / self.noise + self.price * (
                shape.size + self.rules.jump_extra * jumps))
        return self.tried[shape]

    def _best_place(self, shape: Shape, kinds=("bend", "jump", "both")):
        """The best break to add to `shape`, and its fall in the criterion."""
        self.passes += 1
        q, left = self._left(self._terms(shape))
        gains = self.scan.gains(shape.scale, np.column_stack([self.QA, q]), left,
                                [place for _, place in shape.breaks])
        best = None
        for kind in kinds:
            i = int(gains[kind].argmax())
            value = gains[kind][i] / self.noise - self.price * (
                COSTS[kind] + self.rules.jump_extra * (kind != "bend"))
            if gains[kind][i] > 0 and (best is None or value > best[0]):
                best = (value, kind, float(self.xs[i]))
        return best

    def settle(self, shape: Shape) -> Shape:
        """Move every break to its best place and kind given the others, until none moves."""
        for _ in range(12):
            before = shape
            for i in range(len(shape.breaks)):
                kind = shape.breaks[i][0]
                if kind.startswith("root"):
                    continue
                rest = replace(shape, breaks=shape.breaks[:i] + shape.breaks[i + 1:])
                best = self._best_place(rest)
                if best is None:
                    continue
                moved = replace(shape, breaks=tuple(sorted((*rest.breaks, best[1:]),
                                                           key=lambda b: b[1])))
                if self.try_(moved).criterion < self.try_(shape).criterion - 1e-6:
                    shape = moved
            if shape == before:
                break
        return shape

    def missed(self, shape: Shape) -> float:
        """The p-value of "this shape misses nothing": the largest score over places, against the
        same with one random sign a Unit. The directions a small move of each bend or
        constant would take are counted as fitted, so a break a little out of place isn't a miss."""
        x = self.xs
        B = [self._terms(shape)]
        extra = []
        for kind, place in shape.breaks:
            if kind != "jump":
                extra.append((x > place).astype(float))
        if shape.scale.family != "line":
            c = shape.scale.constant
            step = 0.02 * max(abs(c), 0.1)
            extra.append(replace(shape.scale, constant=c + step).of(x) - shape.scale.of(x))
        if extra:
            E = np.column_stack(extra) * self.scan.root[:, None]
            B.append(E - self.QA @ (self.QA.T @ E))
        q, left = self._left(np.column_stack(B))
        Z = _directions(x, self.rules.gate_places, self.fewest,
                        [place for _, place in shape.breaks]) * self.scan.root[:, None]
        if not Z.shape[1]:
            return 1.0
        Z -= self.QA @ (self.QA.T @ Z)
        Z -= q @ (q.T @ Z)
        self.passes += 1
        stat, repeated = _repeated_scores(Z, left, self.codes_sorted, self.rules)
        return float((1 + np.sum(repeated.max(0) >= stat.max())) / (1 + repeated.shape[1]))

    def exact_scale(self, shape: Shape) -> Shape:
        """The scale's constant, made exact between its neighbours on the ladder."""
        scale = shape.scale
        ladder = LADDERS[scale.family]
        i = ladder.index(scale.constant)
        lo = ladder[i - 1] if i else ladder[0] * (1.5 if ladder[0] < 0 else 0.3)
        hi = ladder[i + 1] if i + 1 < len(ladder) else ladder[-1] * 2
        cost = lambda c: self.try_(replace(shape, scale=replace(scale, constant=float(c)))).error
        found = optimize.minimize_scalar(cost, bounds=(lo, hi), method="bounded",
                                         options={"xatol": 0.02 * (hi - lo)})
        return min((shape, replace(shape, scale=replace(scale, constant=float(found.x)))),
                   key=lambda s: self.try_(s).error)

    def on_scales(self, shape: Shape, keep: int) -> list[Shape]:
        """`shape` on each other scale, its breaks at the same rows: the best `keep`, made
        exact and placed again."""
        ranked = sorted((replace(shape, scale=s) for s in scales_for(self.x)),
                        key=lambda s: self.try_(s).criterion)
        found = []
        for one in ranked[:keep]:
            exact = self.exact_scale(one)
            if exact.breaks:
                exact = self.settle(exact)
            found.append(exact)
        return found

    def roots(self, shape: Shape) -> list[Shape]:
        """`shape` with one of its breaks made a bend that starts at its steepest."""
        found = []
        for i, (_, place) in enumerate(shape.breaks):
            at = int(np.searchsorted(self.xs, place, side="right"))
            reach = max(self.fewest, len(self.xs) // 12)
            for kind in ("root", "root before"):
                def at_row(row, kind=kind, i=i):
                    row = int(np.clip(row, self.fewest, len(self.xs) - self.fewest))
                    breaks = list(shape.breaks)
                    breaks[i] = (kind, float(self.xs[row]))
                    return replace(shape, breaks=tuple(sorted(breaks, key=lambda b: b[1])))
                best, step = at, reach
                while step >= 4:
                    step //= 2
                    best = min((best - step, best, best + step),
                               key=lambda row: self.try_(at_row(row)).error)
                found.append(at_row(best))
        return found

    def grow(self, start: Shape, most: int) -> list[Shape]:
        """`start` with one, two, ... breaks, each number placed together, for as long as a break
        earns its place."""
        path = [start]
        shape = start
        while True:
            if len(shape.breaks) >= most or self._enough(shape):
                return path
            best = self._best_place(shape)
            if best is None:
                return path
            grown = self.settle(replace(shape, breaks=tuple(
                sorted((*shape.breaks, best[1:]), key=lambda b: b[1]))))
            if self.try_(grown).criterion >= self.try_(shape).criterion:
                # A pair can earn its place where neither does alone: look one further.
                second = self._best_place(grown) if len(grown.breaks) < most else None
                if second is None:
                    return path
                pair = self.settle(replace(grown, breaks=tuple(
                    sorted((*grown.breaks, second[1:]), key=lambda b: b[1]))))
                if self.try_(pair).criterion >= self.try_(shape).criterion:
                    return path
                path.append(grown)
                grown = pair
            path.append(grown)
            shape = grown

    def _enough(self, shape: Shape) -> bool:
        if self.rules.counting == "criterion":
            return False
        level = self.rules.inner_level
        if self.rules.level_falls:
            level *= np.sqrt(1000 / len(self.x))
        return self.missed(shape) > level

    def search(self) -> tuple[Shape, bool]:
        most = len(self.x) if self.rules.most_breaks is None else self.rules.most_breaks
        curve = self.on_scales(Shape(), 1)[0]
        if self.rules.everything:
            for scale in scales_for(self.x):
                self.grow(Shape(scale), most)
            self.grow(Shape(), most)
            return min(self.tried.values(), key=lambda t: t.criterion).shape, False
        path = self.grow(Shape(), most)
        enough_curve = self._enough(curve) if self.rules.counting != "criterion" else False
        best = min(self.tried.values(), key=lambda t: t.criterion).shape
        if not (enough_curve and best == curve):
            for shape in path[1:4]:
                self.on_scales(shape, self.rules.curves_with_breaks)
                self.roots(shape)
        best = min(self.tried.values(), key=lambda t: t.criterion).shape
        # Take each break out again: it stays only if the rest, placed again, does worse.
        while best.breaks:
            for i in range(len(best.breaks)):
                self.settle(replace(best, breaks=best.breaks[:i] + best.breaks[i + 1:]))
            now = min(self.tried.values(), key=lambda t: t.criterion).shape
            if now == best:
                break
            best = now
        capped = False
        if len(best.breaks) >= most and not self._enough(best):
            more = self._best_place(best)
            capped = bool(more is not None and more[0] > 0)
        return best, capped

    def rivals(self, best: Shape) -> tuple[tuple[str, ...], tuple[int, ...]]:
        """The kinds and the numbers of breaks that the rows don't rule out."""
        _, own = self._left(self._terms(best))
        mine = self.try_(best)
        kinds, counts = {}, {}
        for one in self.tried.values():
            for table, key in ((kinds, one.shape.kind), (counts, len(one.shape.breaks))):
                if key not in table or one.criterion < table[key].criterion:
                    table[key] = one
        def open_(one):
            _, left = self._left(self._terms(one.shape))
            gap = np.bincount(self.codes_sorted, (left ** 2 - own ** 2) / self.noise)
            spread = np.sqrt(len(gap)) * gap.std()
            return (one.criterion - mine.criterion) < self.rules.sure * spread
        return (tuple(sorted(k for k, one in kinds.items() if k != best.kind and open_(one))),
                tuple(sorted(k for k, one in counts.items()
                             if k != len(best.breaks) and open_(one))))

    def draws_of(self, chosen: Shape, draws: int, rng) -> list[tuple[Shape, np.ndarray]]:
        """The shape as it could also have come out: a structure drawn by how well each fits
        (e to minus half its criterion), then its constants. Bends, slopes and a scale's constant
        come from the fit's own error, allowing for Units; a jump's place from how well each
        place fits."""
        best: dict[tuple, Tried] = {}
        for one in self.tried.values():
            key = (one.shape.scale.family, tuple(kind for kind, _ in one.shape.breaks))
            if key not in best or one.criterion < best[key].criterion:
                best[key] = one
        listed = sorted(best.values(), key=lambda t: t.criterion)
        low = listed[0].criterion
        listed = [t for t in listed if t.criterion < low + 12]
        weight = np.exp([-(t.criterion - low) / 2 for t in listed])
        counts = rng.multinomial(draws, weight / weight.sum())
        found = []
        for one, count in zip(listed, counts, strict=True):
            if count:
                found += self._draws_in(one.shape, count, rng)
        return found

    def _draws_in(self, shape: Shape, count: int, rng) -> list[tuple[Shape, np.ndarray]]:
        x, root = self.xs, self.scan.root
        T = self._terms(shape)
        size = np.sqrt((T ** 2).sum(0)) + TINY
        beta = np.linalg.lstsq(T / size, self.t, rcond=1e-9)[0] / size
        left = self.t - T @ beta
        tangents, moves = [], []
        at = 1
        for i, (kind, place) in enumerate(shape.breaks):
            wide = 2 if kind == "both" else 1
            if kind == "bend":
                slope = (shape.scale.of(np.array([place + 1e-4 * x.std()]))
                         - shape.scale.of(np.array([place])))[0] / (1e-4 * x.std())
                tangents.append(-beta[at] * slope * (x > place))
                moves.append(("break", i))
            at += wide
        if shape.scale.family != "line":
            c = shape.scale.constant
            step = 0.01 * max(abs(c), 0.1)
            moved = replace(shape, scale=replace(shape.scale, constant=c + step))
            tangents.append((moved.terms(x) - shape.terms(x)) @ beta / step)
            moves.append(("scale", 0))
        J = T
        if tangents:
            E = np.column_stack(tangents) * root[:, None]
            J = np.column_stack([T, E - self.QA @ (self.QA.T @ E)])
        size = np.sqrt((J ** 2).sum(0)) + TINY
        J = J / size
        S = J * left[:, None]
        S = np.stack([np.bincount(self.codes_sorted, c) for c in S.T], 1)
        bread = np.linalg.pinv(J.T @ J, rcond=1e-8)
        V = bread @ (S.T @ S) @ bread
        theta = rng.multivariate_normal(np.zeros(len(size)), V, size=count, check_valid="ignore") / size
        places = {}
        for i, (kind, place) in enumerate(shape.breaks):
            if kind in ("jump", "both", "root", "root before"):
                rest = replace(shape, breaks=shape.breaks[:i] + shape.breaks[i + 1:])
                q, over = self._left(self._terms(rest))
                gains = self.scan.gains(shape.scale, np.column_stack([self.QA, q]), over,
                                        [p for _, p in rest.breaks])["jump" if kind == "jump" else "both"]
                chance = np.exp((gains - gains.max()) / (2 * self.noise)) * (gains > 0)
                places[i] = self.xs[rng.choice(len(gains), size=count, p=chance / chance.sum())]
        found = []
        b = len(beta)
        for d in range(count):
            breaks, scale = list(shape.breaks), shape.scale
            for j, (what, i) in enumerate(moves):
                move = theta[d, b + j]
                if what == "break":
                    breaks[i] = (breaks[i][0], float(np.clip(breaks[i][1] + move, x[0], x[-1])))
                else:
                    scale = replace(scale, constant=float(scale.constant + move))
            for i, value in places.items():
                breaks[i] = (breaks[i][0], float(value[d]))
            found.append((Shape(scale, tuple(breaks)), beta + theta[d, :b]))
        return found


def _directions(x: np.ndarray, places: int, fewest: int, near: list[float]) -> np.ndarray:
    """A hinge and a flag at each of `places` evenly spread rows of the sorted `x`."""
    n = len(x)
    rows = np.unique(np.linspace(fewest, n - fewest - 1, places).astype(int))
    values = np.unique(x[rows])
    values = values[values < x[-1]]
    for place in near:
        at = np.searchsorted(x, place, side="right")
        lo, hi = x[max(at - fewest, 0)], x[min(at + fewest, n - 1)]
        values = values[(values < lo) | (values > hi)]
    if not len(values):
        return np.zeros((n, 0))
    past = x[:, None] > values
    spread = x.std()
    return np.column_stack([np.where(past, (x[:, None] - values) / spread, 0), past])


@lru_cache(maxsize=1)
def _signs_of(units: int, draws: int, seed: int) -> np.ndarray:
    """One random sign for each Unit and draw, the same for every Predictor."""
    rng = np.random.default_rng([seed, units])
    return (2 * rng.integers(0, 2, (units, draws), dtype=np.int8) - 1).astype(np.float32)


def _signs(units: int, rules: Rules) -> np.ndarray:
    return _signs_of(units, rules.draws, rules.seed)


def _repeated_scores(Z, left, codes, rules, signs=None):
    """Each direction's score over its own spread, by Unit, and the same with each Unit's sign
    drawn again."""
    S = Z * left[:, None]
    units = int(codes.max()) + 1
    if units < len(codes):
        S = np.stack([np.bincount(codes, column, units) for column in S.T], axis=1)
    else:
        S = S[np.argsort(codes)]
    size = np.sqrt((S ** 2).sum(0))
    norm = np.sqrt((Z ** 2).sum(0))
    good = norm > 1e-6
    size = np.where(good & (size > 0), size, np.inf)
    signs = _signs(units, rules) if signs is None else signs
    S = (S / size).astype(np.float32)
    return np.abs(S.sum(0)), np.abs(S.T @ signs)


# --- The whole table ------------------------------------------------------------------------------


@dataclass
class Result:
    found: dict[str, Found]
    predict: object
    curve: object
    cost: dict = field(default_factory=dict)


def dummies(table: pd.DataFrame, names: list[str], levels: dict) -> dict[str, np.ndarray]:
    return {name: np.column_stack([(table[name] == level).to_numpy(float)
                                   for level in levels[name][1:]]) for name in names}


def shapes_of(table: pd.DataFrame, y: np.ndarray, codes: np.ndarray, rules: Rules = Rules()
              ) -> Result:
    """The shape of every number column of `table` against `y` (numbers, or True and False).
    `codes` numbers each row's Unit from 0."""
    if rules.ignore_units:
        codes = np.arange(len(codes))
    binary = y.dtype == bool
    y = y.astype(float)
    numbers = [n for n in table if pd.api.types.is_float_dtype(table[n])
               or pd.api.types.is_integer_dtype(table[n])]
    groups = [n for n in table if n not in numbers and table[n].nunique() <= 50]
    levels = {n: sorted(table[n].unique()) for n in groups}
    X = {n: table[n].to_numpy(float) for n in numbers}
    n = len(y)
    extra = dummies(table, groups, levels)
    signs = _signs(int(codes.max()) + 1, rules)
    shapes = {name: Shape() for name in numbers}
    found = {name: Found() for name in numbers}
    cost = {"fits": 0, "passes": 0, "rounds": 0, "searched": 0}

    def design(skip=""):
        return np.column_stack([np.ones(n), *extra.values(),
                                *[shapes[k].terms(X[k]) for k in numbers if k != skip]])

    settled: list[str] = []
    searches: dict[str, _OnePredictor] = {}
    while True:
        cost["rounds"] += 1
        whole = design()
        work = work_at(whole, y, binary)
        cost["fits"] += work.fits
        stats, tops = {}, []
        Q_whole, alone = _basis_and_own_parts(whole * work.root[:, None])
        column = {k: 1 + sum(block.shape[1] for block in extra.values())
                  + sum(shapes[one].terms(X[one][:2]).shape[1] for one in numbers[:i])
                  for i, k in enumerate(numbers)}
        left = work.y * work.root
        left = left - Q_whole @ (Q_whole.T @ left)
        for name in numbers:
            if name in settled:
                continue
            order = np.argsort(X[name], kind="stable")
            fewest = int(max(rules.fewest_units * n / (codes.max() + 1), rules.fewest_share * n))
            D = _directions(X[name][order], rules.gate_places, fewest, [])
            Z = np.empty((n, D.shape[1]))
            Z[order] = D
            line = alone(column[name])
            Z = Z * work.root[:, None]
            Z = Z - Q_whole @ (Q_whole.T @ Z)
            big = bool(line.any())
            Z = np.column_stack([line, Z])
            stat, repeated = _repeated_scores(Z, left, codes, rules, signs)
            # A line's score is its slope's: what is left over is at right angles to it, so
            # its own part is put back.
            beta = float(line[:, 0] @ (work.y * work.root)) / max(float((line ** 2).sum()), TINY)
            by_unit = np.bincount(codes, line[:, 0] * left)
            size = np.sqrt((by_unit ** 2).sum())
            stat[0] = abs(beta) * float((line ** 2).sum()) / size if big and size > 0 else 0
            stats[name] = stat
            cost["passes"] += 1
            tops.append(repeated.max(0))
        if not tops:
            break
        limit = float(np.quantile(np.max(tops, axis=0), 1 - rules.level))
        for name, stat in stats.items():
            found[name].line_t = float(stat[0] / limit)
            found[name].shape_t = float(stat[1:].max() / limit) if len(stat) > 1 else 0.0
            if found[name].line_t > 1:
                found[name].kind = "line"
            elif found[name].kind == "line":
                found[name].kind = "none"
        due = [name for name in stats if found[name].shape_t > 1 or rules.everything]
        if not due:
            break
        name = max(due, key=lambda k: found[k].shape_t)
        kept = None
        for _ in range(1 + binary):
            one = _OnePredictor(X[name], design(name), work, codes, rules)
            shape, capped = one.search()
            cost["fits"] += one.fits
            cost["passes"] += one.passes
            shapes[name] = shape
            searches[name] = one
            if binary and rules.better_pass:
                # A break past which every row is a yes loses its weight in the second pass.
                now_costs = _deviance(design(), y) + one.price * shape.size
                if kept is not None and kept[0] <= now_costs:
                    _, shape, searches[name] = kept
                    shapes[name] = shape
                    break
                kept = (now_costs, shape, one)
            if binary:
                work = work_at(design(), y, True)
        cost["searched"] += 1
        now = found[name]
        now.shape, now.capped = shape, capped
        now.possible, now.counts = searches[name].rivals(shape)
        # A find passes twice: the gate, and a shape that beats the line. Else it is a hint.
        now.hint = shape.kind == "line" and now.shape_t > 1
        if shape.kind != "line" and now.shape_t > 1:
            now.kind = shape.kind
        settled.append(name)
        if rules.everything and now.shape_t <= 1:
            shapes[name] = Shape()

    # The final model: only what was found, and each category that counts.
    kept = [k for k in numbers if found[k].kind != "none"]
    keep_groups = _groups_that_count(design(), extra, y, binary, codes, rules)
    parts = [np.ones((n, 1)), *[extra[g] for g in keep_groups],
             *[shapes[k].terms(X[k]) for k in kept]]
    final = np.column_stack(parts)
    beta = fitted(final, y, binary)
    ends = {}
    at = 1 + sum(extra[g].shape[1] for g in keep_groups)
    for k in kept:
        width = shapes[k].terms(X[k][:2]).shape[1]
        ends[k] = slice(at, at + width)
        at += width

    def eta(now: pd.DataFrame) -> np.ndarray:
        cats = dummies(now, keep_groups, levels)
        return np.column_stack([np.ones(len(now)), *[cats[g] for g in keep_groups],
                                *[shapes[k].terms(now[k].to_numpy(float)) for k in kept]]) @ beta

    predict = (lambda now: special.expit(eta(now))) if binary else eta
    curve = lambda name, x: shapes[name].terms(x) @ beta[ends[name]]
    for name in kept:
        if shapes[name].kind != "line":
            _add_intervals(found[name], searches[name], lambda v: curve(name, v), rules)
    return Result(found, predict, curve, cost | {
        "final": final, "beta": beta, "ends": ends, "eta": eta, "shapes": shapes})


def _groups_that_count(whole, extra, y, binary, codes, rules) -> list[str]:
    """The categories whose levels differ, by a test that allows for Units, at the level
    shared between them."""
    kept = []
    at = 1
    work = work_at(whole, y, binary)
    A = whole * work.root[:, None]
    t = work.y * work.root
    for name, block in extra.items():
        cols = slice(at, at + block.shape[1])
        at += block.shape[1]
        rest = np.delete(A, np.r_[cols], axis=1)
        Q = basis_of(rest)
        Z = A[:, cols] - Q @ (Q.T @ A[:, cols])
        Z = basis_of(Z)
        left = t - Q @ (Q.T @ t)
        score = Z * left[:, None]
        S = np.stack([np.bincount(codes, c) for c in score.T], 1)
        total = S.sum(0)
        value = total @ np.linalg.pinv(S.T @ S) @ total
        if special.gammaincc(Z.shape[1] / 2, value / 2) < rules.level / len(extra):
            kept.append(name)
    return kept


# --- Where it starts to climb fast ----------------------------------------------------------------


def takeoffs_of(curve, x: np.ndarray, rules: Rules) -> tuple[tuple[float, float, str], ...]:
    """Where the curve turns steeper than its own average for good: (percentile, gap, "up" or
    "down"), the largest gap first. It is read from the 1st to the 99th percentile, in each run
    between turning points that holds a tenth or more of the curve's height."""
    at = np.linspace(1, 99, 393)
    v = np.percentile(x, at)
    return tuple(_takeoffs(at, v, curve(v), rules.takeoff_gap))


def _add_intervals(now: Found, one: _OnePredictor, curve, rules: Rules) -> None:
    """The takeoffs and breaks with their intervals, from the shape drawn again
    `rules.repeats` times. A takeoff is (percentile, gap, way, low, high, share of the
    draws that have one), a break (low, high), all in percentiles."""
    told = takeoffs_of(curve, one.x, rules)
    at = np.linspace(1, 99, 197)
    v = np.percentile(one.x, at)
    drawn = one.draws_of(now.shape, rules.repeats, np.random.default_rng([rules.seed, 1]))
    listed = [_takeoffs(at, v, shape.terms(v) @ beta, rules.takeoff_gap) for shape, beta in drawn]
    found = []
    for place, gap, way in told:
        near = [min((abs(t[0] - place), t[0]) for t in one_draw if t[2] == way)[1]
                for one_draw in listed if any(t[2] == way for t in one_draw)]
        if len(near) < rules.takeoff_share * len(drawn):
            continue
        low, high = np.percentile(near, [2.5, 97.5])
        found.append((place, gap, way, float(min(low, place)), float(max(high, place)),
                      len(near) / len(drawn)))
    now.takeoffs = tuple(found)
    now.none_share = float(np.mean([not t for t in listed]))
    kinds = [kind for kind, _ in now.shape.breaks]
    same = [[p for _, p in shape.breaks] for shape, _ in drawn
            if [kind for kind, _ in shape.breaks] == kinds]
    if kinds and same:
        places = np.searchsorted(one.xs, np.array(same), side="right") * 100 / len(one.xs)
        now.intervals = tuple((float(a), float(b)) for a, b in np.percentile(places, [2.5, 97.5], axis=0).T)


def _takeoffs(at, v, h, gap):
    height = np.ptp(h)
    if height <= 0:
        return []
    turns = _turns(h, 0.1 * height)
    found = []
    for a, b in zip(turns[:-1], turns[1:], strict=True):
        if v[b] <= v[a]:
            continue
        s = h[a:b + 1]
        up = s[-1] > s[0]
        s = s if up else -s
        rise = s[-1] - s[0]
        chord = s[0] + rise * (v[a:b + 1] - v[a]) / (v[b] - v[a])
        below = chord - s
        # The last place as low as the lowest: a flat stretch before a jump ends at the jump.
        i = int(below.argmax())
        if below[i] > gap * height:
            found.append((float(at[a + i]), float(below[i] / height), "up" if up else "down"))
    return sorted(found, key=lambda f: -f[1])


def _turns(h: np.ndarray, least: float) -> list[int]:
    """The rows where the curve turns by at least `least`, its two ends among them."""
    turns, low, high, way = [0], 0, 0, 0
    for i in range(1, len(h)):
        if h[i] > h[high]:
            high = i
        if h[i] < h[low]:
            low = i
        if way >= 0 and h[high] - h[i] >= least and high >= 0 and (way == 1 or h[high] - h[0] >= least):
            turns.append(high)
            way, low, high = -1, i, i
        elif way <= 0 and h[i] - h[low] >= least and (way == -1 or h[0] - h[low] >= least):
            turns.append(low)
            way, low, high = 1, i, i
        elif way == 0 and abs(h[i] - h[0]) >= least:
            way = 1 if h[i] > h[0] else -1
            low = high = i
    return [*turns, len(h) - 1]
