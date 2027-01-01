"""The moves of the guided search: each way it may change what a model of a branch reads, all
of one shape (`Move`), and the one record of what was offered, fitted and chosen, and why
(`Record`). `search` tries the moves it is given and knows none by name but the Predictor
lists, which two steps of its own choose among. `steps_explore_search.MOVES` lists explore's: a
new move is a class and its place there.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import chain

import numpy as np
import pandas as pd

from .branch import Branch
from .records import (
    ArtifactData, Proposal, SearchCandidate, SearchStageResult, StageComparison, StageTrial,
    StepInputs,
)
from .run_file import ALLOWED_VALUES
from .search_comparisons import STRAIGHTENED, PairedGain
from .suite_models import CHANCE_TYPES, ModelRows, ScoreRefusal

# The moves' names that other modules read. A move's options are the choices `suite.pin` allows
# for it, by the pin's key.
STAGE_PINS = {"missing_values": "fills", "rote_features": "features",
              "zero_flags": "zero_flags", "median_flags": "median_flags",
              "flags_together": "flags_together", "interactions": "interactions",
              "predictors": "predictors",
              "class_balance": "weights", "preparation": "preparation"}
PREDICTORS_STAGE = "predictors"
# The flags a model may read beside a number column: where it is zero, where it is above its
# Training median, and the category of a few flags that count only together. What each made is
# in the search's record under its stage.
ZERO_FLAGS_STAGE = "zero_flags"
MEDIAN_FLAGS_STAGE = "median_flags"
FLAGS_TOGETHER_STAGE = "flags_together"
# The fewest Training rows a flag has on each of its two sides: what it is worth is a mean over
# the rows of each.
FEWEST_FLAGGED = 20
# What the two options of each are, as the Report and the Data packet say it.
FLAGS_MEANING = {
    ZERO_FLAGS_STAGE: (
        "on gives the model a flag beside each number column with at least "
        f"{FEWEST_FLAGGED} zeros and {FEWEST_FLAGGED} other values in the Training part: 1 "
        "where the column is zero, and 0 elsewhere. The number itself stays. off reads the "
        "numbers alone, and is kept unless on is shown better."),
    MEDIAN_FLAGS_STAGE: (
        "on gives the model a flag beside each number column with at least "
        f"{FEWEST_FLAGGED} Training rows above its median and {FEWEST_FLAGGED} others: 1 where "
        "the column is above that median, and 0 elsewhere. A value equal to the median counts "
        "as not above it. The number itself stays. off reads the numbers without these flags, "
        "and is kept unless on is shown better."),
    FLAGS_TOGETHER_STAGE: (
        "on gives the model one more category, with a level for each way two or three flags "
        "meet: yes/no columns, or numbers cut in two, where a value equal to the cut counts as "
        "not above it. The columns themselves stay. off reads the columns alone, and is kept "
        "unless on is shown better.")}


def flags_made_by(search: dict[str, object]) -> list[dict[str, object]]:
    """What every flag the search offered is made from (`RoteFeature.saved`), from its record
    `search`. One of an earlier version has no flags."""
    return list(chain.from_iterable(search.get(stage, []) for stage in FLAGS_MEANING))
# Only a Target of classes has a class balance to choose.
CLASS_BALANCE_STAGE = "class_balance"
# In this one each model that straightening can change compares, by its own scores, its number
# columns as they are ("as_is", which a model that scales then scales by mean and spread) with
# the skewed ones straightened first ("straightened"). It comes after every list is chosen, and
# the settings follow it.
PREPARATION_STAGE = "preparation"
# The rule for a preparation, as the Report and the Model cards say it.
PREPARATION_RULE = (
    "Choosing a preparation, the search keeps as_is unless straightened is shown better: the "
    "paired Validation interval for how much lower its loss is must lie wholly above 0.")

# The kinds of entry the record holds. A "read" entry is a fit made before, read again, and a
# "refusal" is a model, or its option, that a check left out before any fit.
OFFER, FIT, READ, CHOICE, REFUSAL = "offer", "fit", "read", "choice", "refusal"
# The search's steps that offer nothing: they try settings, a second-best option or a pin.
HALVING_STEP, RUNNER_UP_STEP, PINNED_STEP = "halving", "runner_up", "pinned"
# The plain fits, made before the search, whose losses it reads in place of a fit of its own.
PLAIN_STEP = "plain_fit"
# The checks that can refuse k-nearest neighbours, or its reduced list.
NEIGHBOUR_CHECK_STEP = "neighbour_check"


def stage_options_of(target_type: str) -> dict[str, list[str]]:
    """Each stage's options for a Target of `target_type`, in the stages' order: the choices
    `suite.pin` allows any model for it, the class balance's only for a Target of classes, and
    the preparation's with what it allows some models alone (`can_straighten`)."""
    options = {}
    for stage, key in STAGE_PINS.items():
        if stage != CLASS_BALANCE_STAGE or target_type in CHANCE_TYPES:
            options[stage] = [str(option) for option in ALLOWED_VALUES["pin"][key]]
    options[PREPARATION_STAGE].append(STRAIGHTENED)
    return options


def has_both_sides(flag: np.ndarray) -> bool:
    """Whether a `flag` as a model reads it, 1 or 0 by Training row, has FEWEST_FLAGGED rows on
    each side: the least a search offers."""
    flagged = int(flag.sum())
    return min(flagged, len(flag) - flagged) >= FEWEST_FLAGGED


def can_straighten(model: str) -> bool:
    """Whether `model` has a preparation to choose: one whose predictions straightening a
    column can change, and that was measured with it."""
    own = ALLOWED_VALUES["pin_by_model"].get(model, {})
    return STRAIGHTENED in own.get(STAGE_PINS[PREPARATION_STAGE], [])


# --- What a move reads and gives --------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class Start:
    """What a move makes its offer from. `rows` are the plain fit's with what the moves before
    it added, and `columns` those they were made from; `inputs`, `branch`, `setup` (the models
    step's record so far) and `proposals` are the search's own; `listed_by_pins` holds the
    Predictor lists the pins name where every model is pinned, else None; and `blanket_source`
    is what the Run plan recorded of the Target's Markov blanket.

    The rest is what the moves made (`Offer.made`), which `Move.leave` reads: `features`, the
    rote features the plain fit made; `interactions`, each interaction's columns, best first by
    the screen, and `interaction_sources`, the columns each of those, and each flag, is made
    from, by its name; `flags`, the columns each flag is made from, by the flag's name, under
    the stage that offers it; `lists`, each Predictor list by name, `missing_lists`, why each
    other one isn't there, `screened`, what each Predictor screen that ran found, and
    `screen_notes`, what to know of how they ran; and `powers`, the power that straightens each
    skewed number column of the dataset, learned once on every Training row."""

    rows: ModelRows
    columns: dict[str, pd.Series]
    inputs: StepInputs
    branch: Branch
    setup: dict[str, object]
    proposals: list[Proposal]
    listed_by_pins: list[str | None] | None = None
    blanket_source: ArtifactData | None = None
    features: frozenset[str] = frozenset()
    flags: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    interactions: list[list[str]] = field(default_factory=list)
    interaction_sources: dict[str, list[str]] = field(default_factory=dict)
    lists: dict[str, list[str]] = field(default_factory=dict)
    missing_lists: dict[str, str] = field(default_factory=dict)
    screened: dict[str, object] = field(default_factory=dict)
    screen_notes: list[str] = field(default_factory=list)
    powers: dict[str, dict[str, object]] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class Reads:
    """What a model reads after the moves so far: its `predictors`, the class `balance` its
    Training rows get, whether kNN reads its Predictors' principal components (`reduced`), and
    the power of each column `straightened` first. `start` is what the moves made."""

    predictors: list[str]
    balance: str = "none"
    reduced: bool = False
    straightened: dict[str, dict[str, object]] = field(default_factory=dict)
    start: Start | None = field(default=None, compare=False, repr=False)


@dataclass(frozen=True, kw_only=True)
class Offer:
    """What a move offers a branch: its `options`, the plain fit's among them, and the `reason`
    for them, with `scores`, the cheap score of an option where it has one, and `refused`, an
    option and why, for each thing it could not make, such as one column's power. With no
    options, it offers nothing and only says what it refused. `rows` are the
    start's with the columns the options read, None where it adds none; `saved` is what it adds
    to `setup["search"]`, which `Move.replay` is given back; and `made` the fields of `Start` it
    fills in for the moves after it."""

    options: Sequence[str] = ()
    reason: str = ""
    scores: Mapping[str, float] = field(default_factory=dict)
    refused: Sequence[tuple[str, str]] = ()
    rows: ModelRows | None = None
    saved: dict[str, object] = field(default_factory=dict)
    made: dict[str, object] = field(default_factory=dict)


class Move:
    """One way the search may change what a model reads. A move says its `name`, what it chooses
    in `words` (for the Run log), its `plain` option, the plain fit's, and what it offers,
    leaves and replays. The rest have an answer here.

    `kept_option` is the one the search keeps unless another is shown better by a paired
    interval (`comparison_of` then says which was taken and why); None takes the smallest loss.
    Where the two can't be compared, only a move that `replaces_list` takes the smaller loss.
    The two stand-ins try a move and every model takes its stand-in's choice, unless it is
    `by_model`: then each model it is `for_model` tries it, after every list is chosen, and
    keeps `kept_option` wherever no interval shows another better. With `merges_same_reads`,
    options that leave a model the same Predictors are tried once. `replaces_list` marks the
    move that gives the Predictor list the others change, so what it leaves comes first. A move
    that `reads_every_row` is tried on every Training row, as one tried `by_model` is; the
    others read the stages' sample. One that `is_silent_when_idle` leaves every Checkpoint's
    fingerprint as it was where it offers nothing, so a run begun before the move was here goes
    on from the fits it saved.
    `checks_runner_up` has the best models try its second-best option once their settings are
    chosen."""

    name: str
    words: str
    plain: str
    kept_option: str | None = None
    by_model: bool = False
    merges_same_reads: bool = False
    replaces_list: bool = False
    reads_every_row: bool = False
    is_silent_when_idle: bool = False
    checks_runner_up: bool = False

    def applies_to(self, _target_type: str) -> bool:
        """Whether a Target of this type has the move's choice to make."""
        return True

    def for_model(self, _model: str) -> bool:
        """Whether a model can gain from a move tried `by_model`."""
        return True

    def plain_of(self, _setup: dict[str, object]) -> str:
        """The plain fit's option, where it depends on what the models step made (`setup`)."""
        return self.plain

    def offer(self, start: Start) -> Offer | None:
        """What the move offers from `start`, None where it has nothing to try."""
        raise ValueError(f"The move {self.name} doesn't say what it offers.")

    def options_left(self, _start: Start, options: Sequence[str]) -> list[str]:
        """Those of its `options` still worth trying once `start` has shorter lists."""
        return list(options)

    def leave(self, reads: Reads, option: str) -> Reads:
        """What a model that read `reads` reads with `option`."""
        raise ValueError(f"The move {self.name} doesn't say what a model reads with it.")

    def replay(self, rows: ModelRows, _columns: dict[str, pd.Series],
               _saved: dict[str, object]) -> ModelRows:
        """The rows of the offer made again from `setup["search"]` (`_saved`), for a later
        step."""
        return rows

    def reason_of(self, model: str, option: str, _losses: dict[str, float]) -> str:
        """Why `model` took `option`, where no two options were compared by an interval.
        `_losses` is the Validation loss of each option scored."""
        return f"{option} had the smallest Validation loss of the options {model} tried."

    def comparison_of(self, model: str, alternative: str, gain: PairedGain,
                      losses: dict[str, float], measure: str) -> StageComparison:
        """The comparison of the `kept_option` with `alternative` for `model`, from the paired
        `gain`; `losses` are in `measure`. Only a move with a `kept_option` is asked."""
        raise ValueError(f"The move {self.name} doesn't say how two of its options compare.")


@dataclass(frozen=True, kw_only=True)
class OfferedMove:
    """A `move` as the search tries it on one branch: the `options` it tries (none where the
    move has no choice here), with the `reason` and cheap `scores` of the offer; `fit`, which
    gives an option's Validation loss with its interval, or why it has none, from the step, the
    model, its choices and settings, and the Training and Validation rows; `compare`, which
    gives how much a model's second choices lower the first ones' loss on the same rows (None:
    the smallest loss wins); `options_at`, those of the options a stand-in tries at its choices
    so far, None for all; `models_of`, the models that try a move `by_model`, given each one's
    choices so far; and `recall`, which is told of a fit read back from its Checkpoint: what
    `fit` was given, then the score it gave and the fit's number."""

    move: Move
    fit: Callable[[str, str, dict[str, str], dict[str, int], np.ndarray, np.ndarray],
                  tuple[float, tuple[float, float]] | ScoreRefusal | None]
    options: Sequence[str] = ()
    reason: str = ""
    scores: Mapping[str, float] = field(default_factory=dict)
    compare: Callable[[str, dict[str, str], dict[str, str], dict[str, int], np.ndarray,
                       np.ndarray], PairedGain] | None = None
    options_at: Callable[[dict[str, str]], list[str]] | None = None
    models_of: Callable[[dict[str, dict[str, str]]], list[str]] | None = None
    recall: Callable[[str, str, dict[str, str], dict[str, int], np.ndarray, np.ndarray,
                      tuple[float, tuple[float, float]] | ScoreRefusal | None, int | None],
                     None] | None = None


# --- The one record ---------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class Entry:
    """One thing the search did, of a `kind` (OFFER, FIT, READ, CHOICE or REFUSAL), at a `step`:
    a move's name or the search's own. `model` is the model, or the Family, it was for ("" for
    an offer). `score` is an offer's cheap score, else the option's Validation loss with its
    `interval`, each None where it has none. `reason` says why it was offered, chosen or
    refused, and `comparison` is the paired comparison that decided a choice, if one did.
    `candidate` is the model's one taken in the end, on its last choice alone. `cycle` counts
    from 1. `number` is the number of the fit the entry is about (`fit_numbers`), None where it
    is about none, and `rows_read` how many Training rows the fits of an offer read, where it
    has any of its own."""

    kind: str
    step: str
    model: str
    option: str
    score: float | None = None
    interval: tuple[float, float] | None = None
    reason: str = ""
    comparison: StageComparison | None = None
    candidate: SearchCandidate | None = None
    cycle: int = 1
    number: int | None = None
    rows_read: int | None = None


@dataclass(frozen=True, kw_only=True)
class Record:
    """What one `cycle` of the search offered, fitted and chose, in order: its `entries`. A fit
    read back from its Checkpoint has the entry it had when it was made, so a search that was
    stopped and one that never was have the same record."""

    entries: list[Entry] = field(default_factory=list)
    cycle: int = 1

    def add(self, kind: str, step: str, model: str, option: str, **fields: object) -> None:
        """Add an entry of this cycle; `fields` holds its others."""
        self.entries.append(Entry(kind=kind, step=step, model=model, option=option,
                                  cycle=self.cycle, **fields))

    @property
    def stages(self) -> list[SearchStageResult]:
        """Each step that offered options, in the order it did, with its trials and choices."""
        by_step: dict[str, list[Entry]] = {entry.step: [] for entry in self.entries
                                           if entry.kind == OFFER}
        for entry in self.entries:
            if entry.step in by_step:
                by_step[entry.step].append(entry)
        return [_stage_of(step, entries) for step, entries in by_step.items()]

    @property
    def losses(self) -> list[float | None]:
        """The Validation loss of each fit of the stages and the halving, None where it had
        none: what the search's path counts."""
        return [entry.score for entry in self.entries
                if entry.kind == FIT
                and entry.step not in (PLAIN_STEP, RUNNER_UP_STEP, PINNED_STEP)]

    @property
    def candidates_taken(self) -> list[SearchCandidate]:
        """The candidate taken for each model."""
        return [entry.candidate for entry in self.entries if entry.candidate is not None]

    def reasons_at(self, step: str) -> dict[str, str]:
        """Why each model took the option it did at `step`, by the model's name."""
        return {entry.model: entry.reason for entry in self.entries
                if entry.kind == CHOICE and entry.step == step}


def _stage_of(step: str, entries: list[Entry]) -> SearchStageResult:
    """The stage `step`, from its `entries`."""
    choices = [entry for entry in entries if entry.kind == CHOICE]
    return SearchStageResult(
        stage=step, options=[entry.option for entry in entries if entry.kind == OFFER],
        trials=[StageTrial(option=entry.option, stand_in=entry.model,
                           validation_score=entry.score, validation_interval=entry.interval,
                           number=entry.number)
                for entry in entries if entry.kind in (FIT, READ) and entry.score is not None],
        choices={entry.model: entry.option for entry in choices},
        comparisons=[entry.comparison for entry in choices if entry.comparison is not None])
