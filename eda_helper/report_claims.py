"""The words a Report states its results in: every Principal finding, Headline, pointer and
how-sure line is written here, from a few fixed templates, so no Workflow writes them itself.

Each template claims no more than its interval allows. A difference names a direction only
where its interval leaves out zero; "within every" group only where each group's interval
leaves out zero on the same side; "first" only for what the ranked table puts first, with its
score. An interval is written with enough places to show its width, and an estimate outside
its own interval is refused.

`NumberClaim` is what a finding states: what it measures, its number and interval at the
run's level, its unit, where its detail is (`Pointer`) and how sure it is (`HowSure`).
`finding_text` writes it as one line, a Principal finding; `headline_text` writes the claim
alone, the Headline that opens its section.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from .effect_sizes import bound_text, direction_of
from .intervals import holds_zero, level_text
from .report_topics import TOPICS
from .text import TINY_NUMBER, number_text, signed_number_text, texts_at_one_precision
from .wording import OTHER_SIGN, joined_as_list, sentence_start, size_change_words

def interval_words(level: float) -> str:
    """How a Report names an interval at confidence `level`: "95% interval", "99% interval"."""
    return f"{level_text(level)} interval"
# The one line an overview shows where a run has no Principal finding to state.
# How many Principal findings an overview leads with (D04, D44): the usual 3 to 5, and 1 or 2
# only with the line saying only that many came with an interval. This and each Workflow's
# `_principal_findings` are the seam where what leads a Report is chosen (D45).
FEWEST_FINDINGS = 3
MOST_FINDINGS = 5
# The results left out of an overview that its line names; it counts the rest.
MOST_NAMED_LEFT_OUT = 3
NO_FINDINGS = ("This run has no Principal finding: none of its results came with both a number "
               "and its interval.")


def few_findings_text(count: int) -> str:
    """The line under an overview's 1 or 2 Principal findings, fewer than the usual
    `FEWEST_FINDINGS`: only that many of the run's results came with a number and its
    interval (D44)."""
    if not 0 < count < FEWEST_FINDINGS:
        raise ValueError(f"The line on few findings is for 1 to {FEWEST_FINDINGS - 1}, not "
                         f"{count}.")
    findings = "finding" if count == 1 else "findings"
    return (f"Only {count} of this run's results came with both a number and its interval, "
            f"so it has {count} Principal {findings}, not the usual {FEWEST_FINDINGS} to "
            f"{MOST_FINDINGS}.")


def findings_left_out_text(total: int, what: str, topic: str, *, names: Sequence[str] = ()
                           ) -> str:
    """The line under an overview's Principal findings where they are the first of the `total`
    results of their kind, `what` names: how many of how many, and that the rest, by their
    `names` where given, are on the page of the `topic`; "" where none is left out."""
    left_out = total - MOST_FINDINGS
    if left_out <= 0:
        return ""
    rest = "The other is" if left_out == 1 else "The others are"
    if names:
        named = list(names[:MOST_NAMED_LEFT_OUT])
        if len(names) > len(named):
            named.append(f"{number_text(len(names) - len(named))} more")
        rest = f"{joined_as_list(named)} {'is' if left_out == 1 else 'are'}"
    return (f"These are the first {number_text(MOST_FINDINGS)} of {number_text(total)} {what}. "
            f'{rest} in "{TOPICS[topic].name}".')


# A unit written against its number with no space, and on each end of its interval.
ATTACHED_UNITS = ("%",)

HOW_SURE_KINDS = ("held", "did not hold", "measured", "not checked")
# The words each kind of how sure is said in, which each how-sure line opens with and Decide's
# group headings read too: one set of words. "Consistent" and "Different" need a test on the
# rows set aside; "Measured" is a number from those rows with no such test.
HOW_SURE_WORDS = {"held": "Consistent", "did not hold": "Different", "measured": "Measured",
                  "not checked": "Not checked"}
WIDE_INTERVALS_HOLD_ZERO = ("A wide interval holds 0 easily, so this doesn't show that the two "
                            "are the same.")
# Where a claim is checked, which a how-sure line and Decide's group headings name after
# their kind's words; a claim not checked names the rows alone, since "not checked ... for
# checking" reads as a contradiction.
SET_ASIDE = "on the rows set aside"
CHECKED_ON = f"{SET_ASIDE} for checking"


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
    """How sure a claim is: whether the rows set aside for checking gave a number consistent
    with it ("held"), a different one ("did not hold"), or one with no test ("measured"), each
    with what those rows gave, its `number` and `interval` in the claim's unit and level; or
    that it was not checked there, with the `reason` it wasn't.

    What a test compared is `change`, that number less the claim's, with its `change_interval`;
    or `overall`, the same measure over every row set aside. A finding that an earlier version
    saved has neither."""

    kind: str
    reason: str = ""
    number: float | None = None
    interval: tuple[float, float] | None = None
    change: float | None = None
    change_interval: tuple[float, float] | None = None
    overall: float | None = None

    def __post_init__(self) -> None:
        if self.kind not in HOW_SURE_KINDS:
            raise ValueError(f"How sure a claim is must be one of {', '.join(HOW_SURE_KINDS)}, "
                             f"not {self.kind!r}.")
        if self.kind == "not checked":
            if not self.reason:
                raise ValueError("A claim not checked on the rows set aside says why.")
            if self.number is not None or self.interval is not None:
                raise ValueError("A claim not checked on the rows set aside has no number "
                                 "from them.")
            return
        if self.reason:
            raise ValueError(f"Give a reason only with not_checked(reason): a claim that was "
                             f"{self.kind!r} on the rows set aside takes none.")
        if self.number is None or self.interval is None:
            raise ValueError(f"A claim that was {self.kind!r} on the rows set aside gives what "
                             "those rows gave: its number and interval.")
        check_estimate(self.number, self.interval)
        if self.change is not None:
            check_estimate(self.change, self.change_interval)


def compared_again(number: float, interval: tuple[float, float], *, change: float,
                   change_interval: tuple[float, float]) -> HowSure:
    """How sure an estimate is that the rows set aside gave again as `number` (`interval`),
    `change` (`change_interval`) from the claim's own: consistent where the change's interval
    holds zero."""
    return HowSure(kind="held" if holds_zero(change_interval) else "did not hold",
                   number=number, interval=interval, change=change,
                   change_interval=change_interval)


def held(number: float, interval: tuple[float, float], *, overall: float | None = None
         ) -> HowSure:
    """A claim that the rows set aside agree with: they gave `number` (`interval`), above
    `overall` where that is what it is compared with."""
    return HowSure(kind="held", number=number, interval=interval, overall=overall)


def did_not_hold(number: float, interval: tuple[float, float], *, overall: float | None = None
                 ) -> HowSure:
    """A claim that the rows set aside go against: they gave `number` (`interval`), below
    `overall` where that is what it is compared with."""
    return HowSure(kind="did not hold", number=number, interval=interval, overall=overall)


def measured(number: float, interval: tuple[float, float]) -> HowSure:
    """A claim measured on the rows set aside, with no test beside it: `number` (`interval`)."""
    return HowSure(kind="measured", number=number, interval=interval)


def not_checked(reason: str) -> HowSure:
    """How sure a claim not checked on the rows set aside is, with `reason`, the reason it
    wasn't, such as "a Describe run doesn't open the rows set aside"."""
    return HowSure(kind="not checked", reason=reason)


def check_estimate(number: float, interval: tuple[float, float]) -> None:
    """Refuse an estimate that is not a number with its interval: a missing interval, an
    endless or missing value, an interval whose low end is above its high end, or an estimate
    outside its own interval."""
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
    if not low <= number <= high:
        raise ValueError(f"The estimate {number} is outside its own interval, {low} to {high}: "
                         "an interval made for a different quantity than the estimate.")


def is_stateable(number: float, interval: tuple[float, float]) -> bool:
    """Whether a claim can state `number` with its `interval`: whether `check_estimate`
    accepts them."""
    try:
        check_estimate(number, interval)
    except ValueError:
        return False
    return True


@dataclass(frozen=True, kw_only=True)
class NumberClaim:
    """A claim a Report states: `what` it measures, its `number` and `interval` in `unit` at
    confidence `level`, the run's own,
    (such as "%" or "percentage points", or "" for none), where its detail is (`pointer`) and
    how sure it is (`how_sure`). A `difference` is one group's number minus another's, written
    with the direction its interval allows. It can't be made without a number and its
    interval."""

    what: str
    number: float
    interval: tuple[float, float]
    unit: str
    level: float
    pointer: Pointer
    how_sure: HowSure
    difference: bool = False

    def __post_init__(self) -> None:
        check_estimate(self.number, self.interval)
        if not 0 < self.level < 1:
            raise ValueError(f"A claim's level is a proportion between 0 and 1, such as 0.95, "
                             f"not {self.level}.")
        if not isinstance(self.pointer, Pointer) or not isinstance(self.how_sure, HowSure):
            raise ValueError("A claim needs its pointer as a Pointer and how sure it is as "
                            "held, did_not_hold or measured, with what the rows set aside "
                            "gave, or not_checked(reason).")

    @property
    def text(self) -> str:
        """The claim in one line, as `finding_text` writes it."""
        return finding_text(self)


# The most decimal places an estimate is written to, to show its interval's width.
MOST_PLACES = 6


def estimate_and_interval_texts(number: float, interval: tuple[float, float]) -> list[str]:
    """An estimate and its interval's ends at one precision, the number's own, or more where
    that writes two different values alike, so "12 (11.6 to 12.4)" reads "12.0 (11.6 to
    12.4)": the one precision a number is written at in its Headline, its finding and the
    graph that draws it. One just below 0 keeps its own digits, such as "−0.0004"."""
    values = (number, *interval)
    texts = _with_small_losses(values, texts_at_one_precision(*values))
    places = len(texts[0].partition(".")[2])
    while places < MOST_PLACES and _alike(values, texts):
        places += 1
        texts = _with_small_losses(
            values, [number_text(value, decimals=places) for value in values])
    return texts


def _with_small_losses(values: Sequence[float], texts: Sequence[str]) -> list[str]:
    """The `texts` of `values`, each value too near 0 for `number_text`'s digits and below it
    written with its own: "above −0.001" reads as a gain."""
    return [signed_number_text(value) if -TINY_NUMBER < value < 0 else text
            for value, text in zip(values, texts, strict=True)]


def with_small_loss_text(value: float) -> str:
    """`value` as `number_text` writes it, a small loss with its own digits."""
    return _with_small_losses([value], [number_text(value)])[0]


def _alike(values: Sequence[float], texts: Sequence[str]) -> bool:
    """Whether two different values are written alike."""
    return len(set(texts)) < len(set(values))


def one_sided_text(interval: tuple[float, float], level: float) -> str:
    """The bound and declared direction of a one-sided interval at confidence `level`.
    "95% lower bound 0.9, one-sided: greater" has an endless upper end.
    "95% upper bound 2.7, one-sided: less" has an endless lower end."""
    return f"{bound_text(interval, level)}, one-sided: {direction_of(interval)}"


def estimate_text(number: float, interval: tuple[float, float], unit: str, *, level: float
                  ) -> str:
    """An estimate with its unit and its interval at confidence `level`, each at one
    precision, such as "19.4% (95% interval 18.9% to 20.0%)" or "−0.9 percentage points (99%
    interval −1.8 to −0.1)"."""
    check_estimate(number, interval)
    shown, low, high = estimate_and_interval_texts(number, interval)
    if unit in ATTACHED_UNITS:
        return f"{shown}{unit} ({interval_words(level)} {low}{unit} to {high}{unit})"
    if unit:
        shown = f"{shown} {unit}"
    return f"{shown} ({interval_words(level)} {low} to {high})"


def _direction_of(interval: tuple[float, float]) -> str:
    """"higher" or "lower" where a difference's interval leaves out zero, or "" where it holds
    zero and no direction is clear."""
    low, high = interval
    if low > 0:
        return "higher"
    if high < 0:
        return "lower"
    return ""


def _difference_phrase(number: float, interval: tuple[float, float], unit: str, *,
                       level: float) -> str:
    """A difference after its subject: "higher, at 96.48 (95% interval 85.77 to 107.20)",
    "lower, at −0.9 percentage points (95% interval −1.6 to −0.3)", or, where its interval
    holds zero, the number and interval with no direction. The number and interval keep their
    signs, as every table and how-sure line gives them."""
    direction = _direction_of(interval)
    if direction:
        return f"{direction}, at {estimate_text(number, interval, unit, level=level)}"
    return (f"{estimate_text(number, interval, unit, level=level)}, an interval that holds "
            "zero, so no "
            "direction is clear")


def difference_text(what: str, number: float, interval: tuple[float, float], unit: str, *,
                    level: float) -> str:
    """A difference of `what` (one group's number minus another's, such as "late share, 6 staff
    minus 4 staff"), naming the direction only where its interval leaves out zero, its number
    and interval with their signs."""
    return f"{sentence_start(what)}: {_difference_phrase(number, interval, unit, level=level)}"


def within_groups_text(what: str, groups: Mapping[str, tuple[float, tuple[float, float]]],
                       unit: str, group_word: str, *, level: float) -> str:
    """A difference of `what` within each of `groups`, each group's name with its number and
    interval, the groups called `group_word` (such as "site"). It says "within every" group
    only where every group's interval leaves out zero on the same side; otherwise it gives
    each group's own direction."""
    if not groups:
        raise ValueError(f"A difference within each {group_word} needs at least one group.")
    directions = {_direction_of(interval) for _, interval in groups.values()}
    if len(directions) == 1 and "" not in directions:
        direction = directions.pop()
        parts = [f"{name} at {estimate_text(number, interval, unit, level=level)}"
                 for name, (number, interval) in groups.items()]
        return (f"{sentence_start(what)}: {direction} within every {group_word}: "
                f"{'; '.join(parts)}")
    parts = [f"{name} {_difference_phrase(number, interval, unit, level=level)}"
             for name, (number, interval) in groups.items()]
    return f"{sentence_start(what)}, by {group_word}: {'; '.join(parts)}"


def ranked_text(name: str, ranking: Sequence[tuple[str, float]], measure: str) -> str:
    """A Headline for a ranked table: where `name` ranks by `measure`, with its score, given the
    table's (name, score) rows in its order. "First" only where the table puts `name` first;
    otherwise which name it puts first, with that score. A rank has no interval, so it is never
    a Principal finding."""
    names = [row_name for row_name, _ in ranking]
    if name not in names:
        raise ValueError(f"{name} is not in the table, whose names are {', '.join(names)}.")
    place = names.index(name)
    score = number_text(ranking[place][1])
    if place == 0:
        if len(ranking) == 1:
            return f"{name} ranks first by {measure}, at {score}."
        after, after_score = ranking[1]
        return (f"{name} ranks first by {measure}, at {score}; {after} is next, at "
                f"{number_text(after_score)}.")
    first, first_score = ranking[0]
    return (f"{name} ranks {_ordinal(place + 1)} of {len(ranking)} by {measure}, at {score}; "
            f"{first} ranks first, at {number_text(first_score)}.")


def _ordinal(rank: int) -> str:
    """A rank's word: 2nd, 3rd, 11th, 22nd."""
    if rank % 100 in (11, 12, 13):
        return f"{rank}th"
    return f"{rank}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(rank % 10, 'th') }"


def pointer_text(pointer: Pointer) -> str:
    """Where a claim's detail is, as a sentence: the section, the table, or the Data packet
    file and its row."""
    if pointer.section:
        return f'See the section "{pointer.section}".'
    if pointer.table:
        return f'See the table "{pointer.table}".'
    return f'See the "{pointer.row}" row of {pointer.file}, in the Data packet.'


def pointer_place(pointer: Pointer) -> str:
    """The place a claim's detail is, as a name to look for: the section, the table, or the
    row of the Data packet file."""
    if pointer.section:
        return pointer.section
    if pointer.table:
        return pointer.table
    return f'the "{pointer.row}" row of {pointer.file}'


def how_sure_text(how_sure: HowSure, unit: str, *, level: float,
                  claimed: tuple[float, float] | None = None) -> str:
    """How sure a claim is, as a sentence opening with its kind's `HOW_SURE_WORDS`: what the
    rows set aside for checking gave, in the claim's `unit` and at its `level`, or that it was
    not checked on them and why. Where the claim's own interval, `claimed`, and the check's
    both hold zero, neither shows a direction, so it says what the check gave, never that the
    two are consistent or different, which a reader would read as a direction confirmed or
    refuted."""
    words = how_sure_words(how_sure, claimed)
    if how_sure.kind == "not checked":
        return f"{words} {SET_ASIDE}: {how_sure.reason.rstrip('.')}."
    gave = estimate_text(how_sure.number, how_sure.interval, unit, level=level)
    if words is None:
        return (f"The rows set aside for checking gave {gave}, an interval that holds zero "
                "too, so neither shows a direction.")
    beside = _compared_with_text(how_sure, unit, level=level)
    caution = ""
    if how_sure.kind == "held" and how_sure.change is not None:
        caution = f" {WIDE_INTERVALS_HOLD_ZERO}"
    return f"{words} {CHECKED_ON}: {gave}{beside}.{caution}"


def _compared_with_text(how_sure: HowSure, unit: str, *, level: float) -> str:
    """What follows the number that the rows set aside gave: how far it is from the claim's,
    or which side of the overall one it is; "" where the finding holds neither."""
    if how_sure.overall is not None:
        side = "above" if how_sure.kind == "held" else "below"
        overall = f"{number_text(how_sure.overall)}{_unit_after(unit)}"
        return f", {side} the overall figure there, {overall}"
    if how_sure.change is None:
        return ""
    if how_sure.kind == "held":
        apart = estimate_text(how_sure.change, how_sure.change_interval, unit, level=level)
        return f". It differs by {apart}, an interval that holds 0"
    words = size_change_words(how_sure.number - how_sure.change, how_sure.number)
    if words == OTHER_SIGN:
        words += " and apart"
    low, high = how_sure.change_interval
    if how_sure.change < 0:
        low, high = -high, -low
    return f", {words} by {estimate_text(abs(how_sure.change), (low, high), unit, level=level)}"


def _unit_after(unit: str) -> str:
    """`unit` as it is written after its number: against it, or after a space."""
    if not unit or unit in ATTACHED_UNITS:
        return unit
    return f" {unit}"


def how_sure_words(how_sure: HowSure, claimed: tuple[float, float] | None = None
                   ) -> str | None:
    """The words a how-sure line opens with: its kind's `HOW_SURE_WORDS`, or None where the
    claim's own interval, `claimed`, and the check's both hold zero, so neither shows a
    direction."""
    if (how_sure.interval is not None and claimed is not None and holds_zero(claimed)
            and holds_zero(how_sure.interval)):
        return None
    return HOW_SURE_WORDS[how_sure.kind]


def _stated_text(claim: NumberClaim) -> str:
    """What `claim` measures with its number and interval: a difference with the direction
    its interval allows."""
    if claim.difference:
        return difference_text(claim.what, claim.number, claim.interval, claim.unit,
                               level=claim.level)
    return (f"{sentence_start(claim.what)}: "
            f"{estimate_text(claim.number, claim.interval, claim.unit, level=claim.level)}")


def headline_text(claim: NumberClaim) -> str:
    """The Headline that opens a section on `claim`: the claim alone, what it measures with
    its number and interval. Its pointer and how sure it is go under it, on the page."""
    return f"{_stated_text(claim)}."


def finding_text(claim: NumberClaim) -> str:
    """A Principal finding in one line: what it measures with its number and interval (a
    difference with the direction its interval allows), how sure it is, and where its detail
    is."""
    how_sure = how_sure_text(claim.how_sure, claim.unit, level=claim.level,
                             claimed=claim.interval)
    return f"{_stated_text(claim)}. {how_sure} {pointer_text(claim.pointer)}"


def caption_stating(caption: str, headline: NumberClaim | None) -> str:
    """A graph's `caption`, then, where its section has a Headline, the Headline's number and
    interval as the Headline writes them, so the graph states the number it draws in the
    words the Headline uses."""
    if headline is None:
        return caption
    stated = estimate_text(headline.number, headline.interval, headline.unit,
                           level=headline.level)
    return f"{caption} The section's Headline gives {headline.what} as {stated}."
