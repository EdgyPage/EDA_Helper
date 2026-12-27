"""What a script that predicts new rows says of each row, and what it prints. Its text is copied
into the script's functions file with `predict_functions`, whose steps add to it.

`unusual` is the list of `Note` a script hands from step to step. The steps note what they see
as they go: a value that isn't there, a level that Training never held, a fill. One missing
value can leave ten columns missing after it, so `settle_notes` makes one reason of what follows
from one cause, once every Predictor is made. The most serious comes first in a row's cell.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .suite_transforms import numbers_of
from .text import percent_text
from .wording import count_of, joined_as_list

# The predictions file's columns after the prediction: an interval's level, whether the row is
# outside what the Training rows held, and, last, what to know about the row.
LEVEL_COLUMN = "prediction_interval_level"
OUTSIDE_COLUMN = "outside_training"
CHECK_COLUMN = "check_this_row"
# How serious a note is, the most serious first: the row has no prediction; it is outside what
# Training held; a value it lacks; and anything else.
NO_PREDICTION = 0
OUTSIDE = 1
GAP = 2
ASIDE = 3
# How many columns one reason names before it counts the others.
MOST_NAMED = 3
# What a row that a Cleaning script takes out is counted under.
TAKEN_OUT = "no prediction, since a Cleaning script takes the row out"


@dataclass(frozen=True, kw_only=True)
class Note:
    """One thing that is unusual about some rows, `rows` by their places in the file. The
    screen counts them by `words`, unless "", and each row's cell says its own of `texts`, or
    nothing where that is None. `about` are the columns that what it says accounts for, the one
    it is of first. `fill` is what was put in a gap. One `only_if_felt` is told of the rows
    where a gap in a column it is about was filled or left the row with no prediction, and of
    no other."""

    kind: int
    words: str
    rows: np.ndarray
    texts: np.ndarray | None
    about: tuple[str, ...] = ()
    fill: str = ""
    only_if_felt: bool = False

    def of(self, is_kept: np.ndarray) -> Note:
        """The note of those of its rows where `is_kept`, which has one for each."""
        texts = None if self.texts is None else self.texts[is_kept]
        return replace(self, rows=self.rows[is_kept], texts=texts)


def note_unusual(unusual: list[Note], kind: int, words: str, is_true: np.ndarray,
                 texts: np.ndarray | pd.Series | None = None, **more: object) -> None:
    """Add to `unusual` a note of the rows where `is_true`, each with its own of `texts`, one
    for each row of the file, or with `words` where that is None. `more` are `Note`'s
    others."""
    at = np.flatnonzero(is_true)
    if len(at):
        own = (np.full(len(at), words, dtype=object) if texts is None
               else np.asarray(texts, dtype=object)[at])
        unusual.append(Note(kind=kind, words=words, rows=at, texts=own, **more))


# What a level is called that no Training row held.
_NEW_LEVEL = "a level no Training row held"


def settle_notes(unusual: list[Note], columns: dict[str, pd.Series],
                 lacking: dict[str, np.ndarray], *, ranges: dict[str, list[object]],
                 made_from: dict[str, list[str]], read_as: dict[str, str | None]) -> None:
    """Make one reason of each cause in `unusual` and what follows from it. `lacking` says on
    which rows each Predictor has no value the model can read, which leaves a row with no
    prediction. `ranges` gives the lowest and highest Training value of a column, `made_from`
    the columns behind each one that was made, and `read_as` the level that a category's new
    levels are read as, or None."""
    told = [note for note in unusual if not note.about]
    fills = [note for note in unusual if note.fill]
    causes = [note for note in unusual if note.about and not note.fill]
    behind = {}
    for name in {*lacking, *ranges, *(fill.about[0] for fill in fills)}:
        sources = {name, *made_from.get(name, [])}
        behind[name] = [place for place, cause in enumerate(causes)
                        if sources & set(cause.about)]
    is_blocked = _blocked_by(causes, behind, lacking, made_from, told)
    is_filled, endings = _filled_after(causes, behind, fills, told)
    outside = _Outside(max([len(column) for column in columns.values()], default=0))
    # New rows are nearly always later than Training's, so a date is never outside by itself:
    # `tell_later_rows` counts those. What is made of one, such as its week, can be.
    numbers = [name for name in ranges
               if not pd.api.types.is_datetime64_any_dtype(columns[name])]
    # A column that was made comes after those behind it, which can account for it.
    for name in sorted(numbers, key=lambda each: each in made_from):
        is_explained = np.zeros(len(columns[name]), dtype=bool)
        for source in made_from.get(name, []):
            is_explained |= outside.of_column.get(source, False)
        for place in behind[name]:
            cause = causes[place]
            is_explained[cause.rows] |= is_blocked[place] | (not cause.only_if_felt)
        outside.add_range(told, name, columns[name], ranges[name], is_explained)
    for place, cause in enumerate(causes):
        used = _used_for(cause, lacking, made_from)
        is_new_level = cause.kind == OUTSIDE
        blocked, left = cause.of(is_blocked[place]), cause.of(~is_blocked[place])
        if len(blocked.rows):
            start = "no prediction, since " + (
                "the model has no way to read " if is_new_level else "")
            end = (f", {_NEW_LEVEL}" if is_new_level else "") + used
            told.append(replace(blocked, kind=NO_PREDICTION, about=(),
                                words=start + blocked.words + used,
                                texts=start + blocked.texts + end))
        if is_new_level:
            outside.is_outside[blocked.rows] = True
            outside.add_level(told, left, read_as.get(cause.about[0]), used)
            continue
        if cause.only_if_felt:
            left = left.of(is_filled[place][~is_blocked[place]])
        if len(left.rows):
            end = used + endings.get(place, "")
            told.append(replace(left, words=left.words + end, texts=left.texts + end,
                                about=()))
    outside.finish(told)
    unusual[:] = told


def _blocked_by(causes: list[Note], behind: dict[str, list[int]],
                lacking: dict[str, np.ndarray], made_from: dict[str, list[str]],
                told: list[Note]) -> list[np.ndarray]:
    """For each of `causes`, which of its rows it leaves with no prediction, since a Predictor
    of `lacking` has it `behind`. A row that lacks one for no known cause is added to `told`."""
    is_blocked = [np.zeros(len(cause.rows), dtype=bool) for cause in causes]
    for name, is_lacking in lacking.items():
        left = is_lacking.copy()
        for place in behind[name]:
            rows = causes[place].rows
            is_blocked[place] |= is_lacking[rows]
            left[rows] = False
        sources = made_from.get(name, [])
        made = f", which is made from {_named(sources)}" if sources else ""
        note_unusual(told, NO_PREDICTION, "no prediction, since the row has no "
                     f"{name} the model can use{made}", left)
    return is_blocked


def _filled_after(causes: list[Note], behind: dict[str, list[int]], fills: list[Note],
                  told: list[Note]) -> tuple[list[np.ndarray], dict[int, str]]:
    """For each of `causes`, which of its rows had a gap filled that it accounts for, and, by
    its place, what to say of the fill. A gap filled for no known cause is added to `told`."""
    is_filled = [np.zeros(len(cause.rows), dtype=bool) for cause in causes]
    endings: dict[int, str] = {}
    for fill in fills:
        name, is_left = fill.about[0], np.ones(len(fill.rows), dtype=bool)
        for place in behind[name]:
            cause = causes[place]
            is_its = np.isin(cause.rows, fill.rows)
            is_filled[place] |= is_its
            is_left &= ~np.isin(fill.rows, cause.rows)
            if is_its.any() and name in cause.about:
                is_its_own = cause.about == (name,) and not cause.only_if_felt
                what = "filled" if is_its_own else f"{name} is filled"
                endings.setdefault(place, f", so {what} with {fill.fill}")
        if is_left.any():
            told.append(replace(fill.of(is_left), about=(), fill=""))
    return is_filled, endings


def _named(names: list[str]) -> str:
    """`names` as a list in a sentence, the ones past `MOST_NAMED` counted."""
    if len(names) > MOST_NAMED + 1:
        names = [*names[:MOST_NAMED], f"{len(names) - MOST_NAMED} more"]
    return joined_as_list(names)


def _used_for(cause: Note, predictors: Iterable[str], made_from: dict[str, list[str]]) -> str:
    """The other `predictors` that what `cause` is about goes into, in brackets."""
    first = cause.about[0]
    others = [name for name in predictors if name != first or cause.only_if_felt]
    fed = [name for name in others if {name, *made_from.get(name, [])} & set(cause.about)]
    if not fed:
        return ""
    return f" (used {'also ' if len(others) < len(predictors) else ''}for {_named(fed)})"


class _Outside:
    """What of each row is outside Training's (`is_outside`): the names of the columns, and what
    to say of the one that is furthest, by the width of Training's range. `of_column` holds the
    rows where each number is."""

    def __init__(self, count: int) -> None:
        """Nothing yet, for `count` rows."""
        self.of_column: dict[str, np.ndarray] = {}
        self.is_outside = np.zeros(count, dtype=bool)
        self.how_many = np.zeros(count, dtype=np.int64)
        self.how_far = np.full(count, -1.0)
        self.names, self.furthest = (np.full(count, "", dtype=object) for _ in range(2))

    def add_range(self, told: list[Note], name: str, column: pd.Series, ends: list[object],
                  is_explained: np.ndarray) -> None:
        """Add the rows where the number `column` is under or over `ends`, Training's lowest
        and highest, but those where something said already accounts for it
        (`is_explained`)."""
        values, (low, high) = numbers_of(column), ends
        under = low - values
        beyond = np.fmax(under, values - high)
        self.of_column[name] = np.isfinite(beyond) & (beyond > 0)
        at = np.flatnonzero(self.of_column[name] & ~is_explained)
        if not len(at):
            return
        told.append(Note(kind=OUTSIDE, rows=at, texts=None, words=f"{name} is outside "
                         f"Training's range, {low:.6g} to {high:.6g}"))
        amounts = np.char.mod("%.6g", beyond[at]).astype(object)
        sides = np.where(under[at] > 0, f"below the lowest there ({low:.6g})",
                         f"above the highest there ({high:.6g})")
        texts = (f"{name} " + np.char.mod("%.6g", values[at]).astype(object) + ", " + amounts
                 + " " + sides)
        width = high - low
        far = beyond[at] / width if width else np.full(len(at), np.inf)
        self._add(at, np.full(len(at), name, dtype=object), texts, far)

    def add_level(self, told: list[Note], note: Note, other: str | None, used: str) -> None:
        """Add the rows of `note`, whose level no Training row held, which the model reads as
        `other`, or says nothing of where that is None."""
        if not len(note.rows):
            return
        read = "" if other is None else f", read as '{other}'"
        told.append(replace(note, texts=None, about=(), words=f"{note.about[0]} has "
                            f"{_NEW_LEVEL}{read}{used}"))
        self._add(note.rows, note.texts, note.texts + f", {_NEW_LEVEL}{read}",
                  np.zeros(len(note.rows)))

    def _add(self, at: np.ndarray, names: np.ndarray, texts: np.ndarray, far: np.ndarray
             ) -> None:
        """Add one column to the rows `at`: its name there, what to say of it, and how far it is
        outside."""
        self.names[at] = self.names[at] + np.where(self.names[at] == "", "", ", ") + names
        self.how_many[at] += 1
        self.is_outside[at] = True
        is_further = far > self.how_far[at]
        self.how_far[at[is_further]] = far[is_further]
        self.furthest[at[is_further]] = texts[is_further]

    def finish(self, told: list[Note]) -> None:
        """Add to `told` one note of all the rows outside, each naming its columns and how far
        the furthest is. A row whose new level leaves it with no prediction says so already."""
        at = np.flatnonzero(self.is_outside)
        if not len(at):
            return
        texts = "outside Training: " + self.names[at]
        texts += np.where(self.how_far[at] > 0, "; the furthest is " + self.furthest[at],
                          ", each a level no Training row held")
        is_one = self.how_many[at] == 1
        texts[is_one] = "outside Training: " + self.furthest[at][is_one]
        texts[self.how_many[at] == 0] = ""
        told.append(Note(kind=OUTSIDE, words="", rows=at, texts=texts))


# --- The file and the screen ------------------------------------------------------------------


def without_rows_taken_out(unusual: list[Note]) -> list[Note]:
    """`unusual`, the most serious first, where a row that a Cleaning script takes out is told
    nothing else."""
    taken_out = [note for note in unusual if note.words == TAKEN_OUT]
    left = []
    for note in sorted(unusual, key=lambda each: each.kind):
        for other in taken_out:
            if note is not other:
                note = note.of(~np.isin(note.rows, other.rows))
        if len(note.rows):
            left.append(note)
    return left


def reasons_of(unusual: list[Note], count: int) -> np.ndarray:
    """What the cell of each of the `count` rows says, the most serious first."""
    reasons = np.full(count, "", dtype=object)
    for note in unusual:
        if note.texts is not None:
            own = reasons[note.rows]
            is_first = (own == "") | (note.texts == "")
            reasons[note.rows] = own + np.where(is_first, "", " | ") + note.texts
    return reasons


def is_outside_of(unusual: list[Note], count: int) -> np.ndarray:
    """Which of the `count` rows are outside what the Training rows held."""
    is_outside = np.zeros(count, dtype=bool)
    for note in unusual:
        if note.kind == OUTSIDE:
            is_outside[note.rows] = True
    return is_outside


def tell_later_rows(columns: dict[str, pd.Series], kept: np.ndarray,
                    ranges: dict[str, list[object]]) -> None:
    """Print, for each date `ranges` gives the first and last of on Training rows, how many of
    the `kept` rows are later than the last, and by how much."""
    for name, (_, last) in ranges.items():
        if not pd.api.types.is_datetime64_any_dtype(columns[name]):
            continue
        beyond = (columns[name] - pd.Timestamp(last))[kept]
        later = int((beyond > pd.Timedelta(0)).sum())
        if later:
            print(f"{name} is later than Training's last, {pd.Timestamp(last):%Y-%m-%d}, on "
                  f"{later:,} of {count_of(int(kept.sum()), 'row')}, by up to "
                  f"{count_of(max(beyond.max().days, 1), 'day')}. The later a row is, "
                  "the less the run's scores may say of it.")


def tell_what_was_unusual(written: str, predictions: dict[str, np.ndarray],
                          unusual: list[Note]) -> None:
    """Print how many rows were written to the file `written` and predicted, what an interval
    promises, how many rows are outside what Training held, then how many each thing in
    `unusual` is true of. Numbers are rounded here, and never in the file."""
    first = next(iter(predictions.values()))
    has_one = ~np.isnan(first)
    count, predicted = len(first), int(np.count_nonzero(has_one))
    print(f"Wrote {count_of(count, 'row')} to {written}. {predicted:,} of {count:,} got a "
          f"prediction{'' if predicted else ', and the lines below say why'}.")
    if predicted and "prediction" in predictions:
        low, middle, high = np.quantile(first[has_one], [0, 0.5, 1])
        print(f"The predictions run from {low:,.4g} to {high:,.4g}, and half are at or below "
              f"{middle:,.4g}." if predicted > 1 else f"The prediction is {low:,.4g}.")
    has_interval = predicted and LEVEL_COLUMN in predictions
    if has_interval:
        level = percent_text(np.nanmax(predictions[LEVEL_COLUMN]), whole_bare=True)
        print(f"Each interval is at the {level} level: it was made wide enough to hold {level} "
              "of the Validation rows' actual values. New rows can fall outside theirs more "
              "often.")
    outside = np.count_nonzero(is_outside_of(unusual, count))
    if outside:
        what = "an interval" if has_interval else "a prediction"
        print(f"{outside:,} of {count_of(count, 'row')} {'is' if outside == 1 else 'are'} "
              f"outside what the Training rows held ({OUTSIDE_COLUMN} is yes). The run only "
              f"checked {what} on rows like Training's, so don't trust one there.")
    if unusual:
        print(f"What to know about the rows, the most serious first. {CHECK_COLUMN} says it "
              "for each row, and a row can count on several of these lines:")
    for note in unusual:
        if note.words:
            joined = "with" if note.kind == NO_PREDICTION else "where"
            print(f"  {count_of(len(note.rows), 'row')} {joined} {note.words}.")
