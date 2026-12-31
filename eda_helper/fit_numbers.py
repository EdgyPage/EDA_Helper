"""The number each fit of a run's models step has, and what is known of each: which model was
fitted on what, on which rows, and how it went.

A fit is numbered as it begins (`begin`), from 1 across the run's Targets, inside
`numbered_fits`; anywhere else, such as where a later step makes a model again, `begin` gives
None. Every model's fit begins in `suite_models.fit_with_warnings`, a time to event's in
`suite_models.time_to_event_fits_of`, and nothing else asks for a number.

A run that stops and goes on gives the numbers one sitting would have. Each fit is written to
the run's Checkpoints as it begins (FITS_FILE), told apart by what it is for, a hash of all it
reads and how many times this sitting has begun the same one, and one begun again takes the
number it had. So a sitting says of what it doesn't do itself:

- a Checkpoint keeps the numbers of the fits begun for it (`fits_asked_for`), and what reads it
  back counts them as begun (`count_begun`);
- a fit made again only since a stopped run no longer holds it isn't a new one (`reuse_number`).

A fit read in place of a new one is asked for too (`ask_again`), so whoever listens hears of the
number of each it used.

`run_log.register_of` makes the register from the rows the models step logs of these.
"""

from __future__ import annotations

import json
import weakref
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import partial
from itertools import chain
from pathlib import Path
from typing import Protocol

import numpy as np

from .branch import Branch
from .checkpoints import CHECKPOINTS_FOLDER, fingerprint_of, rows_fingerprint
from .clean_dataset import PARTS, TRAINING, VALIDATION
from .missing_data import Fill
from .paths import toolbox_version
from .records import Sample

# The file in the run's Checkpoints that holds its fits: a line as each begins, and one for
# each thing learned of it after.
FITS_FILE = Path(CHECKPOINTS_FOLDER) / "models" / "fits.jsonl"
# What a fit is for where its list of Predictors doesn't say it: any the guided search asks for,
# and each kind of helper's.
SEARCH = "search"
LEARNING_CURVE = "learning curve"
FEATURE_CHECK = "feature check"
INTERACTION_SCREEN = "interaction screen"
LIST_SCREEN = "list screen"
GRAPH_NODE = "graph node"
# How the purpose of a fit that checks one feature starts, before the feature.
_CHECKS = f"{FEATURE_CHECK}: "
# The score of a fit on its own Training rows, by its name in the register.
TRAINING_LOSS = "training loss"


class RowsRead(Protocol):
    """What a fit reads of its rows: the fields of `suite_models.ModelRows`, which that module
    describes, since it imports this one."""

    target: str
    target_type: str
    values: np.ndarray
    classes: list[str]
    predictors: Mapping[str, np.ndarray]
    levels: dict[str, list[str]]
    part: np.ndarray
    units: np.ndarray | None
    sample: Sample
    quantile_sample: Sample
    seed: int
    level: float
    filled: np.ndarray
    fills: list[Fill]
    weights: np.ndarray | None
    generated: frozenset[str]
    graph_version: str | None
    reduce_neighbours: bool


class DesignFingerprints:
    """The fingerprints of fits' designs (`of`), each array's hash worked out once, however
    many fits on one Target read it. It keeps no array alive."""

    def __init__(self) -> None:
        self._hashes: dict[int, tuple[weakref.ReferenceType[np.ndarray], str]] = {}

    def of(self, rows: RowsRead, names: Sequence[str], fitted: Mapping[str, object]) -> str:
        """The fingerprint of what a fit on `rows` reads: the Target and its values, each
        row's part, Unit, fill marks and weight, the stated samples, the seed and confidence
        level, the causal graph's version, the Predictors `names` with each one's levels and
        values, the fills and generated columns among them, `fitted` (JSON values, such as
        the model and its settings) and the Toolbox's version. Two fits of one fingerprint
        are the same fit."""
        sections = {
            "target": [rows.target, rows.target_type, rows.classes, self.hash_of(rows.values)],
            "rows": [self.hash_of(rows.part), self.hash_of(rows.units),
                     self.hash_of(rows.filled), self.hash_of(rows.weights)],
            "samples": [self._sample(rows.sample), self._sample(rows.quantile_sample)],
            "seed": int(rows.seed), "level": float(rows.level),
            "fills": [[fill.column, fill.how, str(fill.value), fill.indicator]
                      for fill in rows.fills if fill.column in names],
            "generated": sorted(rows.generated.intersection(names)),
            "graph": rows.graph_version,
            "predictors": [[name, rows.levels.get(name), self.hash_of(rows.predictors[name])]
                           for name in names],
            "fitted": fitted}
        return fingerprint_of("fit", [], sections, toolbox_version(), earlier_fingerprint="")

    def _sample(self, sample: Sample) -> list[object]:
        """What tells `sample` apart: its rows' hash, its population and size, its method and
        seed."""
        return [self.hash_of(sample.rows), int(sample.population), int(sample.size),
                sample.method, int(sample.seed)]

    def hash_of(self, array: np.ndarray | None) -> str | None:
        """`array`'s hash (`rows_fingerprint`), worked out once for each array, or None for
        none."""
        if array is None:
            return None
        key = id(array)
        array_and_hash = self._hashes.get(key)
        if array_and_hash is None or array_and_hash[0]() is not array:
            # An array let go of takes its hash with it, before its id can be another's.
            array_and_hash = (weakref.ref(array, partial(self._forget, key)),
                              rows_fingerprint(array))
            self._hashes[key] = array_and_hash
        return array_and_hash[1]

    def _forget(self, key: int, _: weakref.ReferenceType[np.ndarray]) -> None:
        """Drop the hash of the array whose id was `key`."""
        self._hashes.pop(key, None)


class _FitNumbers:
    """The fits of one run by number, read from its FITS_FILE and added to it; in memory alone
    without a `run_folder`. `fits` holds what is known of each, in order: its `fit` (the
    number), `target`, `branch`, `segment_rule`, `predicts` (the column it predicts), `model`,
    `purpose`, `predictors`, `settings`, `hash`, `sample`, `rows`, `scores`, `statistics` (the
    raw ones behind the scores, by part) and `reason` (why it failed). `branch` is the one
    searched now, `reused_number` the number a fit made again keeps, and `latest_number` that
    of the fit begun last."""

    def __init__(self, run_folder: Path | None) -> None:
        self.file = None if run_folder is None else run_folder / FITS_FILE
        self.fits: list[dict[str, object]] = []
        self.branch: Branch | None = None
        self.designs = DesignFingerprints()
        self.reused_number: int | None = None
        self.latest_number: int | None = None
        # The numbers of each fit, told apart by `_identity_of`, in the order they were given,
        # and how many of them this sitting has begun.
        self._numbers_of: dict[tuple[object, ...], list[int]] = {}
        self._begun: Counter[tuple[object, ...]] = Counter()
        if self.file is not None and self.file.is_file():
            self._read()

    def _read(self) -> None:
        """Take up the fits the file holds. A line cut short as the run stopped is dropped."""
        lines = self.file.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = []
        for line in lines:
            if not line.endswith("\n"):
                break
            self._take(json.loads(line))
            kept.append(line)
        if len(kept) < len(lines):
            self.file.write_text("".join(kept), encoding="utf-8", newline="\n")

    def _take(self, learned: dict[str, object]) -> None:
        """Add a fit, or what was `learned` of one already here."""
        if learned["fit"] > len(self.fits):
            self.fits.append(learned)
            self._numbers_of.setdefault(_identity_of(learned), []).append(learned["fit"])
        else:
            self.fits[learned["fit"] - 1].update(learned)

    def learn(self, number: int, **learned: object) -> None:
        """Keep what was `learned` of the fit `number`, where it is new."""
        known = self.fits[number - 1] if number <= len(self.fits) else {}
        new = {name: value for name, value in learned.items() if known.get(name) != value}
        if not new:
            return
        line = {"fit": number, **new}
        self._take(line)
        if self.file is not None:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            with self.file.open("a", encoding="utf-8", newline="\n") as opened:
                opened.write(json.dumps(line, ensure_ascii=False, default=np.generic.item)
                             + "\n")

    def begin(self, facts: dict[str, object]) -> int:
        """The number of the fit these `facts` tell apart, which begins now: the one it had if
        an earlier sitting began it, else the next."""
        identity = _identity_of(facts)
        given = self._numbers_of.get(identity, [])
        place = self._begun[identity]
        self._begun[identity] += 1
        if place < len(given):
            return given[place]
        number = len(self.fits) + 1
        self.learn(number, **facts)
        return number

    def begun(self) -> set[int]:
        """The number of each fit this sitting has begun, or counted as begun."""
        return set(chain.from_iterable(self._numbers_of[identity][:count]
                                       for identity, count in self._begun.items()))

    def count_begun(self, numbers: Iterable[int]) -> None:
        """Count the fits `numbers` as begun in this sitting."""
        self._begun.update(_identity_of(self.fits[number - 1]) for number in numbers)


def _identity_of(facts: Mapping[str, object]) -> tuple[object, ...]:
    """What tells two fits apart: the branch and what it is for beside all it reads."""
    return facts["branch"], facts["purpose"], facts["hash"]


_numbers: ContextVar[_FitNumbers | None] = ContextVar("fit_numbers", default=None)


@dataclass(frozen=True, kw_only=True)
class AskedFor:
    """The fits used within a block of work, by number, in order: `numbers`, each made or read,
    and `begun`, those that took their number there."""

    numbers: list[int] = field(default_factory=list)
    begun: list[int] = field(default_factory=list)

    @property
    def last(self) -> int | None:
        """The number of the last fit used; None where there was none."""
        return self.numbers[-1] if self.numbers else None


_asked_for: ContextVar[AskedFor | None] = ContextVar("fits_asked_for", default=None)


@contextmanager
def numbered_fits(run_folder: Path | None = None, branch: Branch | None = None
                  ) -> Iterator[None]:
    """Number each fit begun within: from the last number of the block this one is inside,
    where it is, or of the run in `run_folder`. The fits are `branch`'s, where it is given."""
    numbers = _numbers.get()
    if numbers is None:
        numbers = _FitNumbers(run_folder)
    outer = numbers.branch
    if branch is not None:
        numbers.branch = branch
    token = _numbers.set(numbers)
    try:
        yield
    finally:
        _numbers.reset(token)
        numbers.branch = outer


def are_numbered() -> bool:
    """Whether a fit begun now would have a number."""
    return _numbers.get() is not None


def begin_on_rows(model: str, rows: RowsRead, predictors: list[str],
                  settings: Mapping[str, object], purpose: str) -> int | None:
    """The number of the fit of `model` that begins now on the Training rows of `rows`, at the
    `settings` it really uses, for `purpose`; None outside `numbered_fits`."""
    numbers = _numbers.get()
    if numbers is None:
        return None
    training = np.flatnonzero(rows.part == PARTS.index(TRAINING))
    design = numbers.designs.of(rows, predictors, {
        "model": model, "settings": dict(settings), "reduced": rows.reduce_neighbours})
    return begin(model, rows.target, predictors, settings, purpose, design=design,
                 sample={"size": len(training), "population": len(training),
                         "method": "every Training row offered", "seed": int(rows.seed),
                         "fingerprint": rows_fingerprint(training)})


def begin(model: str, predicts: str, predictors: Sequence[str], settings: Mapping[str, object],
          purpose: str, *, design: str, sample: dict[str, object]) -> int | None:
    """The number of the fit of `model` that begins now, predicting the column `predicts`, told
    apart by its `design`; None outside `numbered_fits`. `sample` says which rows it is
    offered."""
    numbers = _numbers.get()
    if numbers is None:
        return None
    if numbers.reused_number is not None:
        ask_again(numbers.reused_number)
        return numbers.reused_number
    branch = numbers.branch or Branch(target=predicts)
    number = numbers.begin({
        "target": branch.target, "branch": branch.identifier, "segment_rule": branch.rule,
        "predicts": predicts, "model": model, "purpose": purpose,
        "predictors": list(predictors), "settings": dict(settings), "hash": design,
        "sample": sample, "rows": sample["size"], "scores": {}, "statistics": {},
        "reason": ""})
    numbers.latest_number = number
    ask_again(number)
    asked = _asked_for.get()
    if asked is not None:
        asked.begun.append(number)
    return number


def latest_number() -> int | None:
    """The number of the fit begun last; None where there is none."""
    numbers = _numbers.get()
    return None if numbers is None else numbers.latest_number


def count_begun(numbers: Sequence[int]) -> None:
    """Count the fits `numbers`, those begun for a Checkpoint now read back, as begun here."""
    run_numbers = _numbers.get()
    if run_numbers is None:
        return
    run_numbers.count_begun(numbers)
    asked = _asked_for.get()
    if asked is not None:
        asked.numbers.extend(numbers)
        asked.begun.extend(numbers)


@contextmanager
def reuse_number(number: int | None) -> Iterator[None]:
    """Give each fit begun within the `number` it had: a stopped run let go of it. A new number
    where that is None."""
    numbers = _numbers.get()
    if numbers is None:
        yield
        return
    outer, numbers.reused_number = numbers.reused_number, number
    try:
        yield
    finally:
        numbers.reused_number = outer


def record_rows(number: int | None, rows: int, sample: Sample | None) -> None:
    """Keep how many `rows` the fit `number` read, and the stated `sample` it drew of them."""
    numbers = _numbers.get()
    if numbers is None or number is None:
        return
    learned = {"rows": int(rows)}
    if sample is not None:
        drawn = {"population": int(sample.population), "size": int(sample.size),
                 "method": sample.method, "seed": int(sample.seed)}
        learned["sample"] = {**numbers.fits[number - 1]["sample"], **drawn}
    numbers.learn(number, **learned)


def record_failure(number: int | None, reason: str) -> None:
    """Keep why the fit `number` came to nothing."""
    numbers = _numbers.get()
    if numbers is not None and number is not None:
        numbers.learn(number, reason=reason)


def record_loss(number: int | None, loss: float, interval: tuple[float, float],
                statistics: Callable[[], dict[str, object]],
                on_training: Callable[[], tuple[float, dict[str, object]] | None]) -> None:
    """Keep the Validation `loss` the search measured of the fit `number`, with its `interval`
    and the raw `statistics` behind it, and its loss and statistics `on_training`, worked out
    once for each fit; None where it has none."""
    numbers = _numbers.get()
    if numbers is None or number is None:
        return
    scores = {"validation loss": float(loss), "validation loss low": float(interval[0]),
              "validation loss high": float(interval[1])}
    known = numbers.fits[number - 1]
    kept = {VALIDATION: statistics()}
    if TRAINING_LOSS in known["scores"]:
        scores[TRAINING_LOSS] = known["scores"][TRAINING_LOSS]
        kept[TRAINING] = known["statistics"][TRAINING]
    else:
        found = on_training()
        if found is not None:
            scores[TRAINING_LOSS], kept[TRAINING] = float(found[0]), found[1]
    numbers.learn(number, scores=scores, statistics=kept)


def lacks_loss(number: int | None) -> bool:
    """Whether the fit `number` is kept here and no Validation loss of it is."""
    numbers = _numbers.get()
    if numbers is None or number is None:
        return False
    return VALIDATION not in numbers.fits[number - 1].get("statistics", {})


def fits_of(target: str, *, branch: str | None = None, without: Collection[str] = ()
            ) -> list[dict[str, object]]:
    """What is known of each fit made for `target`, in order, and whether it `stands`: this
    sitting made it or read it, where one from before a change of the run is only history. Those
    of one `branch` alone, by its id, where it is given, and none of the branches `without`.
    None outside `numbered_fits`."""
    numbers = _numbers.get()
    if numbers is None:
        return []
    begun = numbers.begun()
    return [{**fit, "stands": fit["fit"] in begun} for fit in numbers.fits
            if fit["target"] == target and fit["branch"] not in without
            and branch in (None, fit["branch"])]


def feature_check_of(feature: str) -> str:
    """What a fit is for that checks one `feature`, named in words."""
    return f"{_CHECKS}{feature}"


def checked_feature_of(purpose: str) -> str | None:
    """The feature that a fit made for `purpose` checks, or None where it checks none."""
    return purpose.removeprefix(_CHECKS) if purpose.startswith(_CHECKS) else None


@contextmanager
def fits_asked_for() -> Iterator[AskedFor]:
    """The fits begun or read again within."""
    asked = AskedFor()
    token = _asked_for.set(asked)
    try:
        yield asked
    finally:
        _asked_for.reset(token)
        # A block outside this one asked for them too.
        outer = _asked_for.get()
        if outer is not None:
            outer.numbers.extend(asked.numbers)
            outer.begun.extend(asked.begun)


def ask_again(number: int | None) -> None:
    """Say that the fit `number` is read again in place of a new fit."""
    asked = _asked_for.get()
    if asked is not None and number is not None:
        asked.numbers.append(number)
