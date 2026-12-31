"""The guided search: from the Target's level alone, one step at a time, each step opened by Training and kept unless
Validation's loss rises.

A round scans every offer against what the model leaves. A step is one of several kinds: a Predictor's line, or every
Predictor's line together; a made column in some form; a column that counts in its own way for some rows; rows whose slope differs, by one, two or three
columns at once, by more where the rows allow, or by any number of them together; and a term of the model given a
place of its own in a part of the rows.

**The gate.** A step is tried where the chance of what it explains, where nothing is there, is under the round's
share. What it explains is read with the noise taken from the rows themselves, a Unit at a time (`Left.sure`), so it
holds where rows of one Unit go together. The chance is counted over the menu at the step's depth: every offer of its
kind, scanned or not, since the ones that were scanned were chosen by the rows. Where the best of the lines, of a
Predictor's forms or of the columns of one join misses that count, it is read once more by draws of signs, a Unit at
a time, in which offers that go together count as what they are.

**Nothing here is a number picked by looking at results.** A round's chance of a false step is `Rules.level`, the
user's. It is shared evenly between the kinds a round has. How much a place must explain over a line, a joined column
over its parts, and a deep column over a shallow one are all what the best of as many would explain by luck. The
count of draws follows from the level. A step is kept unless Validation's loss rises. What is left are the places a
scan tries (`forms.PLACES`), the fewest rows in a part (`Rules.fewest`), a charge of 2 a constant where a term's
worth is weighed (Akaike's), and 5 expected of the rarer outcome (`fits.Left.fewest`, Cochran's). `constants.md` says
where each comes from and what happens when it is halved and doubled.

The search ends when nothing passes. It has no limit of time, of steps, of depth or of how many columns part the rows."""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np
from scipy import stats

import cells
import forms
import scan
from columns import deeper, joined, narrowed, raw, turned, widened
from forms import Form
from model import Base, Model, Term


@dataclass(frozen=True)
class Rules:
    level: float = (
        0.05  # the chance that a round takes a step where nothing is there: the user's
    )
    charge: float = (
        2.0  # what a constant must explain, in units of the noise, for a term's worth: Akaike's
    )
    fewest: int = 40  # the fewest rows in a part of the rows
    most: int | None = (
        None  # a limit on steps, for the check against the answer key only: a search has none
    )
    cells: int | None = (
        None  # how many columns may part the rows at once: None for the rule (as many as leave
    )
    # every cell the fewest rows); a number only for a test


@dataclass
class Step:
    chance: float  # the log of its chance, over the menu it was taken from
    add: list
    drop: tuple = ()  # the terms it takes the place of
    kind: str = ""
    count: int = 1  # the size of that menu
    read: list | None = (
        None  # what the gate is asked about, where it isn't `add` (a cut read before it was moved)
    )


@dataclass
class Found:
    model: Model
    log: list = field(default_factory=list)


def gain_of(old: np.ndarray, new: np.ndarray, units: np.ndarray | None) -> tuple[float, float]:
    """How much less the new model loses on these rows, and the standard error of that, a Unit at a time."""
    fall = old - new
    if units is not None:
        fall = np.bincount(units, weights=fall)[np.unique(units)]
    return float(fall.sum()), float(fall.std(ddof=1) * np.sqrt(len(fall)))


def chance_of(score: float, freedom: int, count: int) -> float:
    """The log of the chance of a score as large among `count` where nothing is there."""
    return float(
        stats.chi2.logsf(max(score, 0.0), max(freedom, 1)) + math.log(max(count, 1))
    )  # a count of any size


def explained(model: Model, wider: Model, training, y) -> float:
    """What the wider model explains more on Training, in units of the noise: for a yes/no Target the fall in its
    loss, which a score only comes near to."""
    noise = 1.0 if model.yes_no else model.left(training, y).noise
    return float(model.lost(training, y).sum() - wider.lost(training, y).sum()) / noise


def fitted_form(
    model: Model, term: Term, values: np.ndarray, mask, training, y
) -> tuple[float, Term]:
    """The column in the form a fit says is best, and what that explains. For a yes/no Target, where a score worked out
    far from the fit favours a curve that flattens. Each kind at its best place is fitted beside the model, and a
    place is taken only where its chance, counted over every place and kind a scan tries, is less than the line's."""
    left = model.left(training, y)
    _, tried = scan.by_kind(left, values, term, mask)
    short, _ = scan.by_kind(left, values, term, mask, scan.FINE)
    fits = [
        explained(
            model,
            model.with_terms(model.terms + (o.term.learned(training),), training, y),
            training,
            y,
        )
        for o in short
    ]
    at = int(np.argmax(fits[1:])) + 1 if len(fits) > 1 else 0
    if at and fits[0] > 0 and scan.chance(fits[at], tried) >= scan.chance(fits[0], 1):
        at = 0
    return fits[at], short[at].term.learned(training)


class Search:
    """One search of one table: what it was given, and the pool of made columns it has built."""

    def __init__(
        self, training, y, validation, y_held, yes_no: bool, rules: Rules, units, units_held
    ):
        self.training, self.y, self.validation, self.y_held = training, y, validation, y_held
        self.yes_no, self.rules, self.units, self.units_held = yes_no, rules, units, units_held
        self.base = Base(training)
        self.numbers = [raw(n) for n in self.base.numbers]
        self.lines = self.numbers + [raw(f) for f in self.base.flags]
        self.pool = scan.Pool(training)
        self.pool.add(self.lines)
        for i, a in enumerate(self.numbers):
            for b in self.numbers[i + 1 :]:
                self.pool.add(joined(a, b, training))
        self.parters = cells.parters_of(self.base, training)
        # How many columns a column can be joined into once more: counted from the menu itself.
        first = next((c for c in self.pool if c.steps == 1), None)
        self.ways = (
            max(len(deeper(first, self.numbers, training)), 2) if first is not None else 2
        )
        self.counts, self.segments = {}, []
        self.passes = float(np.log(rules.level / 8))  # until a round has counted its kinds

    # --- what a model is, on these rows ---

    def fit(self, terms) -> Model:
        return Model(self.base, self.yes_no, tuple(terms)).fit(self.training, self.y)

    def left(self, model: Model):
        return model.left(self.training, self.y, self.units)

    def explains(self, model: Model, wider: Model) -> float:
        return explained(model, wider, self.training, self.y)

    def sure(self, model: Model, terms) -> tuple[float, int]:
        """What these terms explain beside the model, with the noise read from the rows a Unit at a time."""
        block = np.column_stack([t.drawn(self.training) for t in terms])
        return self.left(model).sure(block)

    # --- the menu ---

    def is_line(self, term: Term) -> bool:
        return term.form.kind == "line" and term.column.step == "raw" and term.segment is None

    def among(self, term: Term) -> int:
        """How many a term competes with: the offers of its own depth. For a column of two joins or more, the offers
        of one join times the ways a column can be joined once more for each further join: the menu's size at that
        depth and not what a round scanned, since the columns that were joined again were chosen by these rows."""
        if self.is_line(term):
            return len(self.lines)
        steps = term.column.steps
        if steps <= 1:
            return self.counts.get(steps, 1)
        return self.counts.get(1, 1) * self.ways ** (steps - 1)

    def cost(self, steps: int) -> float:
        """What a column of so many joins must explain more than a plain one to be worth as much: twice the log of how
        many more it competes with."""
        return 2 * float(np.log(self.ways)) * steps

    def crowding(self, model: Model) -> float:
        """How many times over a fit counts its evidence where rows of one Unit go together: 1 where every row is its
        own Unit. It is one more than the rows a Unit has beyond the first, times how far two rows of one Unit go
        together in what the model leaves (Kish's design effect)."""
        if self.units is None:
            return 1.0
        left = self.left(model).left
        sums, sizes = np.bincount(self.units, weights=left), np.bincount(self.units)
        pairs = float((sizes * (sizes - 1)).sum())
        if pairs <= 0:
            return 1.0
        together = (
            float((sums**2).sum() - (left**2).sum()) / pairs / max(float(left.var()), 1e-300)
        )
        return 1.0 + (float((sizes**2).sum()) / len(left) - 1.0) * max(together, 0.0)

    def worth(self, model: Model, terms) -> float:
        """What terms explain beside a model, by a fit, less the charge for their constants and the cost of their depth.
        Where rows of one Unit go together, what a fit says is first brought down to what the Units themselves show.

        A fit, and not the score a gate reads: that score takes its noise from what the model leaves before the terms
        are in, which is right for asking whether anything is there and wrong for weighing one set of terms against
        another (it marks a long-tailed column down)."""
        wider = model.with_terms(model.terms + tuple(terms), self.training, self.y)
        return self.explains(model, wider) / self.crowding(wider) - sum(
            self.cost(t.column.steps) + self.rules.charge * t.constants
            for t in terms
            if t.column is not None
        )

    def form(self, model: Model, term: Term, mask=None) -> Term:
        """The term's column in its best form beside the model: by fit for a yes/no Target, by score for a number."""
        values = self.pool.values(term.column)
        if self.yes_no:
            found = fitted_form(model, term, values, mask, self.training, self.y)[1]
        else:
            found = scan.placed(self.left(model), values, term, mask).term.learned(
                self.training
            )
        if found.form.kind == "line":
            return found
        # A place is a step beyond the column's line, and passes a gate of its own: what it explains beside the line,
        # with the noise read a Unit at a time, counted over every place and kind a scan tries.
        line = replace(found, form=Form()).learned(self.training)
        beside = (
            model
            if line.key in {t.key for t in model.terms}
            else model.with_terms(model.terms + (line,), self.training, self.y)
        )
        tried = max(len(forms.offered(values, line=False)[0]), 1)
        return (
            found if chance_of(self.sure(beside, [found])[0], 1, tried) <= self.passes else line
        )

    # --- looking again ---

    def settled(self, model: Model) -> Model:
        """Every term's form, place and angle moved to where the rows put it with the other terms in the model, until
        nothing moves. A term's column may also become one part of itself, or itself with a part widened or narrowed:
        the simpler where it is worth as much, the deeper only where it is worth more for its depth."""
        seen = set()
        while True:
            state = tuple(t.key for t in model.terms)
            if state in seen:
                return model
            seen.add(state)
            for i, term in enumerate(model.terms):
                if term.column is None or self.is_line(term):
                    continue
                rest = model.with_terms(
                    model.terms[:i] + model.terms[i + 1 :], self.training, self.y
                )
                mask = None if term.segment is None else term.segment.rows(self.training)
                options = [
                    term.column,
                    *narrowed(term.column, self.training),
                    *widened(term.column, self.numbers, self.training),
                ]
                if (
                    term.column.step == "along"
                ):  # Another angle, or one part alone, which is a constant fewer.
                    options += [
                        turned(term.column, term.column.at + d) for d in (-10, -5, 5, 10)
                    ] + list(term.column.parts)
                tried = [
                    self.form(rest, replace(term, column=column), mask)
                    for column in dict.fromkeys(options)
                ]
                new = [max(tried, key=lambda t: self.worth(rest, [t]))]
                if term.column.step == "along":
                    # Two columns on one scale may be two effects: each part in its own form, fitted together, takes
                    # the one's place where the two are worth more.
                    pair, now = [], rest
                    for part in term.column.parts:
                        pair.append(self.form(now, replace(term, column=part), mask))
                        now = now.with_terms(now.terms + (pair[-1],), self.training, self.y)
                    if self.worth(rest, pair) > self.worth(rest, new):
                        new = pair
                if tuple(t.key for t in new) != (term.key,):
                    model = model.with_terms(
                        model.terms[:i] + tuple(new) + model.terms[i + 1 :],
                        self.training,
                        self.y,
                    )
                    break
            else:
                return model

    def exchanged(self, model: Model) -> Model:
        """Each term looked at again among the columns that read no more than it reads: with the other terms in the
        model, a simpler column may now say better what this one was taken for. It takes the term's place where its chance,
        over its own menu, is the less. It ends when no term changes, or a model comes back that was held before."""
        seen = set()
        while True:
            state = tuple(t.key for t in model.terms)
            if state in seen:
                return model
            seen.add(state)
            for i, term in enumerate(model.terms):
                if term.column is None:
                    continue
                rest = model.with_terms(
                    model.terms[:i] + model.terms[i + 1 :], self.training, self.y
                )
                left, others = self.left(rest), {t.key for t in rest.terms}
                mask = None if term.segment is None else term.segment.rows(self.training)
                # Among the columns that read no more than it reads: looking again never makes a term read more. A
                # joined column comes in as a step of its own, past its own gate.
                related = [c for c in self.pool if c.reads() <= term.column.reads()]
                offers, _ = scan.scanned(
                    left, self.pool, related, [] if term.segment is None else [term.segment]
                )
                offers = [
                    o
                    for o in offers
                    if o.term.segment == term.segment and o.term.key not in others
                ]
                ranked = sorted(offers, key=lambda o: scan.chance(o.score, self.among(o.term)))[
                    :1
                ]
                if not ranked:
                    continue
                new = self.form(rest, ranked[0].term, mask)
                held = self.explains(rest, model)
                if new.key != term.key and chance_of(
                    self.explains(
                        rest, rest.with_terms(rest.terms + (new,), self.training, self.y)
                    ),
                    1,
                    self.among(new),
                ) < chance_of(held, 1, self.among(term)):
                    model = model.with_terms(
                        model.terms[:i] + (new,) + model.terms[i + 1 :], self.training, self.y
                    )
                    break
            else:
                return model

    def apart(self, model: Model, joined_term: Term) -> list[Term]:
        """The simpler pieces a joined column would be taken apart into, or none where the joined column is worth more.
        Two plain lines look like their product, and two bends like a bend in their sum. So the same Predictors are
        searched as simpler columns: once as the Predictors alone, once with columns of one join among them, and so
        on up to one join fewer than the column has. A piece is added for as long as it adds to what the pieces are
        worth together. The set worth the most takes the joined column's place, where it is worth more than the
        joined column. So a joined column stands only where it says more than every simpler way of reading the same
        Predictors.

        The pieces pass no gate of their own. That something is there was said by the joined column, which passed.
        What is asked here is only which reading of it is worth more: where two weak lines were found as their
        product, neither line may pass alone, and it is still the two lines that are there."""
        reads, steps = joined_term.column.reads(), joined_term.column.steps
        best, best_worth = [], self.worth(model, [joined_term])
        for most in range(steps):
            simpler = [
                c
                for c in self.pool
                if c.steps <= most and not c.constants and c.reads() <= reads
            ]
            held = {t.key for t in model.terms}
            now, pieces, worth = model, [], 0.0
            while simpler:
                offers, _ = scan.scanned(self.left(now), self.pool, simpler)
                offers = sorted(
                    (o for o in offers if o.term.key not in held),
                    key=lambda o: scan.chance(o.score, self.among(o.term)),
                )[:1]
                if not offers:
                    break
                piece = self.form(now, offers[0].term)
                if piece.key in held or self.worth(model, pieces + [piece]) <= worth:
                    break
                pieces.append(piece)
                worth = self.worth(model, pieces)
                held.add(piece.key)
                now = now.with_terms(now.terms + (piece,), self.training, self.y)
            if pieces and worth > best_worth:
                best, best_worth = pieces, worth
        return best

    def dropped(self, model: Model) -> Model:
        """The model less every term, and every Segment, that has become idle: Training no longer says it explains
        more than its charge beside the others, and Validation does no worse without it."""
        changed = True
        while changed:
            changed = False
            segments = list(
                dict.fromkeys(t.segment for t in model.terms if t.segment is not None)
            )
            groups = [
                tuple(i for i, t in enumerate(model.terms) if t.segment == s) for s in segments
            ]
            singles = [
                (i,)
                for i, t in enumerate(model.terms)
                if not (
                    t.column is None
                    and any(
                        o.segment == t.segment and o.column is not None for o in model.terms
                    )
                )
            ]
            for some in [*groups, *singles]:
                rest = model.with_terms(
                    tuple(t for i, t in enumerate(model.terms) if i not in some),
                    self.training,
                    self.y,
                )
                if (
                    self.explains(rest, model)
                    < self.rules.charge * sum(model.terms[i].constants for i in some)
                    and rest.lost(self.validation, self.y_held).sum()
                    <= model.lost(self.validation, self.y_held).sum()
                ):
                    model, changed = rest, True
                    break
        return model

    # --- a round ---

    def steps(self, model: Model, round_number: int) -> tuple[list[Step], dict]:
        """Every kind's best step that passes the gate, the least chance first."""
        rules, training, y = self.rules, self.training, self.y
        left = self.left(model)
        held = {term.key for term in model.terms}
        self.segments = segments = list(
            dict.fromkeys(t.segment for t in model.terms if t.segment is not None)
        )
        offers, counts = scan.scanned(left, self.pool, None, segments)
        self.counts = counts
        fresh = lambda: sorted(
            (o for o in offers if o.term.key not in held),
            key=lambda o: scan.chance(o.score, self.among(o.term)),
        )
        # What shows the most is joined to the other Predictors, and what that shows is joined again, for as long as
        # the best offer changes. So depth is paid only where it pays, and nothing says how deep a column may be.
        deepened = set()
        while True:
            ranked = fresh()
            if not ranked or ranked[0].term.column in deepened:
                break
            top = ranked[0].term.column
            deepened.add(top)
            new = [c for c in deeper(top, self.numbers, training) if c not in self.pool.held]
            self.pool.add(new)
            new = [c for c in dict.fromkeys(new) if c in self.pool.held]
            if not new:
                break
            more, scored = scan.scanned(left, self.pool, new, segments)
            offers += more
            for depth, count in scored.items():
                counts[depth] = counts.get(depth, 0) + count
        kinds = ["line", "made column", "in a part", "cells", "together", "a place of its own"]
        cuts = [p for p in self.parters if (p,) not in [s.parters for s in segments]]
        asking = cells.Cells(model, training, y, rules.fewest, self.units)
        finds = asking.best(model, self.parters, rules.charge, rules.cells)
        strata = (
            len({o.term.column.steps for o in offers if not self.is_line(o.term)})
            + 1
            + 1
            + 1
            + len(finds)
            + 1
            + 1
        )
        self.passes = passes = float(
            np.log(rules.level / strata)
        )  # the round's share, the same for each kind and depth
        found: list[Step] = []

        def gate(kind, add, count, drop=(), read=None, parts_by=()):
            terms = tuple(t for j, t in enumerate(model.terms) if j not in drop)
            # A Segment is asked about beside the plain line of each column that parts it. Else a column that simply
            # counts for every row would pass as a Segment: the rows above a cut of it have a level of their own.
            terms += tuple(
                Term(c).learned(training)
                for c in dict.fromkeys(parts_by)
                if Term(c).key not in {t.key for t in terms}
            )
            # And beside each of its columns as it counts for every row: a Segment is a slope that differs, so what
            # the column does for all rows is no part of what is asked.
            for t in read or add:
                if (
                    t.segment is not None
                    and t.column is not None
                    and replace(t, segment=None).key not in {m.key for m in terms}
                ):
                    terms += (replace(t, segment=None).learned(training),)
            base = model if terms == model.terms else model.with_terms(terms, training, y)
            asked = [t for t in (read or add) if t.key not in {m.key for m in base.terms}]
            if not asked:
                return
            score, freedom = self.sure(base, asked)
            chance = chance_of(score, freedom, count)
            if chance <= passes:
                found.append(
                    Step(
                        chance,
                        [t for t in add if t.key not in {m.key for m in base.terms}],
                        tuple(drop),
                        kind,
                        count,
                    )
                )

        # A line, and the best made column of each depth.
        best, by_count = {}, set()
        for offer in fresh():
            key = "line" if self.is_line(offer.term) else offer.term.column.steps
            if key not in best:
                best[key] = offer
        for key, offer in best.items():
            mask = None if offer.term.segment is None else offer.term.segment.rows(training)
            term = self.form(model, offer.term, mask)
            if term.key not in held:
                before = len(found)
                gate("line" if key == "line" else "made column", [term], self.among(term))
                if len(found) > before:
                    by_count.add(key)
        # Every Predictor's line the model doesn't hold, together: several that each count for a little may pass as
        # one where none passes alone. It is one question, so it competes with nothing.
        rest = [Term(c).learned(training) for c in self.lines if Term(c).key not in held]
        if len(rest) > 1:
            gate("every line", rest, 1)
        # A column that counts in its own way for some rows: each Predictor, and each made column the model holds.
        own = list(
            dict.fromkeys(
                [*self.numbers, *[t.column for t in model.terms if t.column is not None]]
            )
        )
        parted, scored = scan.inside(left, self.pool, own, cuts, rules.fewest)
        plain = lambda segment: [p.column for p in segment.parters if not p.levels]
        for offer in parted[:1]:
            gate(
                "in a part",
                [Term(None, segment=offer.term.segment), offer.term.learned(training)],
                scored,
                parts_by=plain(offer.term.segment),
            )
        # Rows whose slope differs.
        find, count = asking.together(model, self.parters)
        of = lambda find: [
            c for t in find.read if t.segment is not None for c in plain(t.segment)
        ]
        if find is not None:
            gate("together", find.terms, count, read=find.read, parts_by=of(find))
        for find, count, size in finds:
            gate(f"cells of {size}", find.terms, count, read=find.read, parts_by=of(find))
        # A term the model holds, with a place of its own in one part of the rows.
        for i, term in enumerate(model.terms):
            if term.column is None or term.segment is not None or term.form.kind == "line":
                continue
            rest = model.with_terms(model.terms[:i] + model.terms[i + 1 :], training, y)
            # Not by a column the term reads: how one column counts along its own length is the form's to say.
            beside = [p for p in self.parters if not (p.column.reads() & term.column.reads())]
            split, scored = scan.split(
                self.left(rest),
                self.pool.values(term.column),
                term,
                beside,
                training,
                rules.fewest,
            )
            if split is not None:
                _, here, others, first, second = split
                gate(
                    "a place of its own",
                    [
                        Term(None, segment=here),
                        Term(term.column, first, here).learned(training),
                        Term(term.column, second, others).learned(training),
                    ],
                    scored,
                    drop=(i,),
                    parts_by=plain(here),
                )
        # Where the best of the lines, of a Predictor's forms or of the columns of one join misses the gate only because
        # every offer is counted as a test of its own, it is read once more by draws: offers that go together then count
        # as what they are, and how often luck alone scores as much is the chance.
        draws = (
            int(np.ceil(2 / np.exp(passes))) - 1
        )  # enough for a chance under the share to be seen
        near = []
        for key in ("line", 0, 1):
            offer = best.get(key)
            if (
                offer is not None
                and key not in by_count
                and offer.term.segment is None
                and offer.term.key not in held
                and stats.chi2.logsf(self.sure(model, [offer.term.learned(training)])[0], 1)
                <= passes
            ):
                near.append((key, offer))
        if near:
            beaten, done = {key: 0 for key, _ in near}, 0
            allowed = int(np.floor(np.exp(passes) * (draws + 1))) - 1
            while done < draws and min(beaten.values()) <= allowed:
                batch = min(100, draws - done)
                most = scan.drawn(
                    left, self.pool, list(self.pool), batch, 1000 * round_number + done
                )
                for key, offer in near:
                    beaten[key] += int((most[key] >= offer.score).sum())
                done += batch
            for key, offer in near:
                if done == draws and beaten[key] <= allowed:
                    term = self.form(model, offer.term)
                    if term.key not in held:
                        found.append(
                            Step(
                                float(np.log((1 + beaten[key]) / (draws + 1))),
                                [term],
                                (),
                                "line, by draws" if key == "line" else "made column, by draws",
                                draws,
                            )
                        )
        found.sort(key=lambda step: step.chance)
        return found, counts

    def tried(self, model: Model, step: Step) -> Model:
        """The model with the step taken, fitted together, each term looked at again."""
        if (
            step.kind.startswith("made column")
            and step.add[0].column.steps
            and step.add[0].segment is None
        ):
            pieces = self.apart(model, step.add[0])
            if pieces:
                step.add, step.kind = pieces, "made columns, taken apart"
        terms = tuple(t for j, t in enumerate(model.terms) if j not in step.drop) + tuple(
            step.add
        )
        new = self.settled(model.with_terms(terms, self.training, self.y))
        if len(new.terms) > 1:
            new = self.settled(self.exchanged(new))
        return new


def searched(
    training,
    y,
    validation,
    y_held,
    yes_no: bool,
    rules: Rules = Rules(),
    units=None,
    say=None,
    units_training=None,
) -> Found:
    """The search. `units` are Validation's Units and `units_training` Training's, each a number a row from 0, or None
    where every row is its own."""
    search = Search(training, y, validation, y_held, yes_no, rules, units_training, units)
    model = search.fit(())
    found = Found(model)
    while True:
        steps, counts = search.steps(model, len(found.log))
        taken = False
        for step in steps:
            new = search.tried(model, step)
            gain, error = gain_of(
                model.lost(validation, y_held), new.lost(validation, y_held), units
            )
            # Kept unless Validation's loss rises. The gate has said the step isn't luck; Validation is asked only
            # whether it still holds on rows the search hasn't read.
            kept = gain > 0
            found.log.append(
                {
                    "kind": step.kind,
                    "step": [t.says() for t in step.add],
                    "chance": float(np.exp(min(step.chance, 0.0))),
                    "explains": round(search.explains(model, new), 1),
                    "gain": round(gain, 2),
                    "error": round(error, 2),
                    "kept": kept,
                    "offers": int(sum(counts.values())),
                    "asked": step.count,
                }
            )
            if say:
                say(found.log[-1])
            if kept:
                model, taken = new, True
                break
        if not taken or (rules.most is not None and len(found.log) >= rules.most):
            break
    found.model = search.dropped(model)
    return found
