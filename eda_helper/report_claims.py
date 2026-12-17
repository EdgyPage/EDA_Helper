"""The words a Report states its results in: every Principal finding, Headline, pointer and
how-sure line is written here, from a few fixed templates, so no Workflow writes them itself.

Each template claims no more than its interval allows. A difference names a direction only
where its interval leaves out zero; "within every" group only where each group's interval
leaves out zero on the same side; "matters most" only for what the ranked table puts first.

`NumberClaim` is what a finding states: what it measures, its number and 95% interval, its
unit, where its detail is (`Pointer`) and how sure it is (`HowSure`). `finding_text` writes it
as one line, a Principal finding; `headline_text` writes it as the Headline that opens its
section.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from .text import texts_at_one_precision

# How a Report writes an interval: every claim's interval is at 95%.
INTERVAL_WORDS = "95% interval"
# The one line an overview shows where a run has no Principal finding to state.
NO_FINDINGS = ("This run has no Principal finding: none of its results came with both a number "
               "and its interval.")
# A unit written against its number with no space, and on each end of its interval.
ATTACHED_UNITS = ("%",)

HOW_SURE_KINDS = ("held", "did not hold", "measured", "not checked")


@dataclass(frozen=True, kw_only=True)
class Pointer:
    """Where a claim's detail is: a section of a page, a table, or a row of a Data packet
    file. Exactly one of `section`, `table` and `file` is given, and `row` comes with `file`."""

    section: str = ""
    table: str = ""
    file: str = ""
    row: str = ""

    def __post_init__(self) -> None:
        named = [place for place in (self.section, self.table, self.file) if place]
        if len(named) != 1:
            raise ValueError("A pointer names exactly one place: a section, a table, or a Data "
                             "packet file and its row.")
        if bool(self.file) != bool(self.row):
            raise ValueError("A pointer into the Data packet names its file and its row.")


@dataclass(frozen=True, kw_only=True)
class HowSure:
    """How sure a claim is: whether it held up on the rows set aside, did not hold, was
    measured there, or was not checked there, with the reason it wasn't."""

    kind: str
    reason: str = ""

    def __post_init__(self) -> None:
        if self.kind not in HOW_SURE_KINDS:
            raise ValueError(f"How sure a claim is must be one of {', '.join(HOW_SURE_KINDS)}, "
                             f"not {self.kind!r}.")
        if self.kind == "not checked" and not self.reason:
            raise ValueError("A claim not checked on the rows set aside says why.")
        if self.kind != "not checked" and self.reason:
            raise ValueError(f"Give a reason only with not_checked(reason): a claim that was "
                             f"{self.kind!r} on the rows set aside takes none.")


HELD = HowSure(kind="held")
DID_NOT_HOLD = HowSure(kind="did not hold")
MEASURED = HowSure(kind="measured")


def not_checked(reason: str) -> HowSure:
    """How sure a claim not checked on the rows set aside is, with `reason`, the reason it
    wasn't, such as "a Describe run doesn't open the rows set aside"."""
    return HowSure(kind="not checked", reason=reason)


def check_estimate(number: float, interval: tuple[float, float]) -> None:
    """Refuse an estimate that is not a number with its interval: a missing interval, an
    endless or missing value, or an interval whose low end is above its high end."""
    if not isinstance(interval, tuple) or len(interval) != 2:
        raise ValueError(f"An estimate needs its interval as (low, high), not {interval!r}.")
    low, high = interval
    values = (("the estimate", number), ("the interval's low end", low),
              ("the interval's high end", high))
    endless = [f"{name} is {value}" for name, value in values if not math.isfinite(value)]
    if endless:
        raise ValueError(f"An estimate and its interval must be finite numbers, but "
                         f"{' and '.join(endless)}.")
    if low > high:
        raise ValueError(f"An interval runs from low to high, not {low} to {high}.")


@dataclass(frozen=True, kw_only=True)
class NumberClaim:
    """A claim a Report states: `what` it measures, its `number` and 95% `interval` in `unit`
    (such as "%" or "percentage points", or "" for none), where its detail is (`pointer`) and
    how sure it is (`how_sure`). A `difference` is one group's number minus another's, written
    with the direction its interval allows. It can't be made without a number and its
    interval."""

    what: str
    number: float
    interval: tuple[float, float]
    unit: str
    pointer: Pointer
    how_sure: HowSure
    difference: bool = False

    def __post_init__(self) -> None:
        check_estimate(self.number, self.interval)
        if not isinstance(self.pointer, Pointer) or not isinstance(self.how_sure, HowSure):
            raise ValueError("A claim needs its pointer as a Pointer and how sure it is as "
                            "HELD, DID_NOT_HOLD, MEASURED or not_checked(reason).")

    @property
    def text(self) -> str:
        """The claim in one line, as `finding_text` writes it."""
        return finding_text(self)


def estimate_text(number: float, interval: tuple[float, float], unit: str) -> str:
    """An estimate with its unit and 95% interval, each at one precision, such as "19.4% (95%
    interval 18.9% to 20.0%)" or "−0.9 percentage points (95% interval −1.6 to −0.3)"."""
    check_estimate(number, interval)
    shown, low, high = texts_at_one_precision(number, *interval)
    if unit in ATTACHED_UNITS:
        return f"{shown}{unit} ({INTERVAL_WORDS} {low}{unit} to {high}{unit})"
    if unit:
        shown = f"{shown} {unit}"
    return f"{shown} ({INTERVAL_WORDS} {low} to {high})"


def _direction_of(interval: tuple[float, float]) -> str:
    """"higher" or "lower" where a difference's interval leaves out zero, or "" where it holds
    zero and no direction is clear."""
    low, high = interval
    if low > 0:
        return "higher"
    if high < 0:
        return "lower"
    return ""


def _size_text(number: float, interval: tuple[float, float], unit: str, direction: str
               ) -> str:
    """A difference's size with its interval, read in its `direction`: a "lower" one is
    written as how much lower, its number and interval turned positive."""
    if direction == "lower":
        low, high = interval
        number, interval = -number, (-high, -low)
    return estimate_text(number, interval, unit)


def _difference_phrase(number: float, interval: tuple[float, float], unit: str) -> str:
    """A difference after its subject: "higher by 96.48 (95% interval 85.77 to 107.20)",
    "lower by 0.9 percentage points (95% interval 0.3 to 1.6)", or, where its interval holds
    zero, the number and interval as they are, with no direction."""
    direction = _direction_of(interval)
    if direction:
        return f"{direction} by {_size_text(number, interval, unit, direction)}"
    return (f"{estimate_text(number, interval, unit)}, an interval that holds zero, so no "
            "direction is clear")


def _sentence_start(what: str) -> str:
    """`what` as a sentence begins: its first letter a capital."""
    return what[:1].upper() + what[1:]


def difference_text(what: str, number: float, interval: tuple[float, float], unit: str) -> str:
    """A difference of `what` (one group's number minus another's, such as "late share, 6 staff
    minus 4 staff"), naming the direction only where its interval leaves out zero: a negative
    difference reads as how much lower, its number and interval turned positive."""
    return f"{_sentence_start(what)}: {_difference_phrase(number, interval, unit)}"


def within_groups_text(what: str, groups: Mapping[str, tuple[float, tuple[float, float]]],
                       unit: str, group_word: str) -> str:
    """A difference of `what` within each of `groups`, each group's name with its number and
    interval, the groups called `group_word` (such as "site"). It says "within every" group
    only where every group's interval leaves out zero on the same side; otherwise it gives
    each group's own direction."""
    if not groups:
        raise ValueError(f"A difference within each {group_word} needs at least one group.")
    directions = {_direction_of(interval) for _, interval in groups.values()}
    if len(directions) == 1 and "" not in directions:
        direction = directions.pop()
        parts = [f"{name} by {_size_text(number, interval, unit, direction)}"
                 for name, (number, interval) in groups.items()]
        return (f"{_sentence_start(what)}: {direction} within every {group_word}: "
                f"{'; '.join(parts)}")
    parts = [f"{name} {_difference_phrase(number, interval, unit)}"
             for name, (number, interval) in groups.items()]
    return f"{_sentence_start(what)}, by {group_word}: {'; '.join(parts)}"


def ranked_text(name: str, ranking: Sequence[str]) -> str:
    """What the ranked table says of `name`, given the table's names in its order: "matters
    most" only where the table puts `name` first; otherwise which name it puts first."""
    if name not in ranking:
        raise ValueError(f"{name} is not in the table, whose names are {', '.join(ranking)}.")
    first = ranking[0]
    if name == first:
        return f"{name} matters most: the table puts it first."
    return f"{name} matters less than {first}, which the table puts first."


def pointer_text(pointer: Pointer) -> str:
    """Where a claim's detail is, as a sentence: the section, the table, or the Data packet
    file and its row."""
    if pointer.section:
        return f'See the section "{pointer.section}".'
    if pointer.table:
        return f'See the table "{pointer.table}".'
    return f'See the "{pointer.row}" row of {pointer.file}, in the Data packet.'


def how_sure_text(how_sure: HowSure) -> str:
    """How sure a claim is, as a sentence: what the rows set aside found, or why they weren't
    read."""
    if how_sure.kind == "held":
        return "Held up on the rows set aside."
    if how_sure.kind == "did not hold":
        return "Did not hold up on the rows set aside."
    if how_sure.kind == "measured":
        return "Measured on the rows set aside."
    return f"Not checked: {how_sure.reason.rstrip('.')}."


def _stated_text(claim: NumberClaim) -> str:
    """What `claim` measures with its number and interval: a difference with the direction
    its interval allows."""
    if claim.difference:
        return difference_text(claim.what, claim.number, claim.interval, claim.unit)
    return (f"{_sentence_start(claim.what)}: "
            f"{estimate_text(claim.number, claim.interval, claim.unit)}")


def headline_text(claim: NumberClaim) -> str:
    """The Headline that opens a section on `claim`: what it measures with its number and
    interval, and where its detail is. How sure it is stays with the Principal finding."""
    return f"{_stated_text(claim)}. {pointer_text(claim.pointer)}"


def finding_text(claim: NumberClaim) -> str:
    """A Principal finding in one line: what it measures with its number and interval (a
    difference with the direction its interval allows), how sure it is, and where its detail
    is."""
    return (f"{_stated_text(claim)}. {how_sure_text(claim.how_sure)} "
            f"{pointer_text(claim.pointer)}")
