"""The Toolbox's own string pass that proposes each column's type from chunks of strings
(nine types and a constant flag), its missing markers, ordinal orders and Unit keys,
holding only counts, a capped set of distinct values and examples, never the column.

`column_profiles` reads Raw data chunk by chunk, every value a string, and returns one
`ColumnProfile` per column: what the pass counted, and the type it proposes. pandas isn't
asked to guess types, since it guesses each chunk apart and its answer changes from version
to version. `type_proposals` and `role_proposals` turn the profiles into Proposals, each with
its evidence in plain words.

A value is checked when it is read as each type, to count how many values read as which.
Each distinct value is checked once, however many rows hold it: the pass counts each value
as the chunks come and checks the distinct values once every chunk is read, so a million
rows of 3,000 distinct values take 3,000 checks. A column with more than 20,000 distinct
values, such as an identifier or a measurement written to many decimals, would cost as much
memory to count as the column itself, so only its first rows are checked, up to its
200,000th value present, and its profile and Proposals say so.

The nine types: numeric (float64), integer, boolean, date, timestamp, categorical, ordinal,
identifier and free text. A type is proposed when at least 99% of the values present read as
it, and every value that doesn't is counted, with up to 10 examples. Dates and timestamps are
read in the common formats below; anything stranger, like a number with a unit after it, is a
Cleaning script's job.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from .cache import BOOLEAN_CODES, COORDINATE_LIMITS
from .records import Proposal
from .text import number_text, percent_text
from .wording import count_of, joined_as_list

# The patterns of a column name that ends in "id" as a word of its own, each with whether it
# is read in any case: "id", "order_id", "Order ID" and "site.id" by the first; "orderId" and
# "OrderID" by the second. The Dashboard reads them too, as its script's patterns.
IDENTIFIER_NAME_PATTERNS = ((r"(^|[_ .-])id$", True), (r"[a-z](Id|ID)$", False))
# The coordinate types, each with the pattern of its column's name, read in any case, and the
# largest value either side of zero (the cache's `COORDINATE_LIMITS`): "lat", "latitude" and
# "store_lat" for a latitude; "lon", "lng", "long", "longitude" and "store_lon" for a longitude.
# A column is proposed as one only where its name matches and 99% of its values are in range,
# so a name such as "is_long" whose values run past the limit isn't. Each column is read
# alone: a value of exactly 0 in either is proposed as a missing marker, as a place written
# (0, 0) is a place not known, so a real place on the equator or the prime meridian reads as
# missing too.
COORDINATE_TYPES = {
    "latitude": (r"(^|[_ .-])(lat|latitude)$", COORDINATE_LIMITS["latitude"]),
    "longitude": (r"(^|[_ .-])(lon|lng|long|longitude)$", COORDINATE_LIMITS["longitude"])}
# The most distinct values a column's profile counts one by one. Past it, values already
# counted keep counting, new ones only add to the total.
DISTINCT_CAP = 1000
# The most distinct values the pass counts in a column, so that each is checked once. A
# column with more is checked on its first rows only, up to its SAMPLE_VALUES-th value
# present.
MOST_LEVELS_HELD = 20_000
SAMPLE_VALUES = 200_000
# How many values that don't read as a type are listed, each with its count.
FAILURE_EXAMPLES = 10
# The start of the id of a Proposal of a column as the Unit key, `unit_key:<column>`.
UNIT_KEY_PREFIX = "unit_key:"
# How many example values the profile keeps, for the column cards and the Types form.
EXAMPLE_COUNT = 5
# How many of the most common levels the profile keeps, and models keep before "other".
TOP_LEVEL_COUNT = 20
# Over this many levels a categorical column is a Grouping column candidate.
MANY_LEVELS = 50
# The most levels whose order the values can show.
MOST_ORDINAL_LEVELS = 50
# Over this many values, a column nearly unique per row is an identifier.
FEWEST_VALUES_TO_BE_UNIQUE = 50
# The share of the values present that must read as a type for it to be proposed, in percent.
PARSE_PERCENT = 99
# A type that reads at least this share, but short of PARSE_PERCENT, is named in a warning.
NEAR_PERCENT = 90
# A column with at least this share of its values different from each other is nearly unique.
NEARLY_UNIQUE_SHARE = 0.95
# Free text: values this many characters long on average, most of them holding a space.
FREE_TEXT_LENGTH = 25
# The most values proposed as one column's missing markers.
MOST_MISSING_MARKERS = 3
# The fewest levels whose order the values can show.
FEWEST_ORDINAL_LEVELS = 3
# The characters stripped from currency and percentages, in the order a change lists them.
STRIPPED_CHARACTERS = ("$", ",", "%")
# How a boolean is written in Raw data, read without regard to case: the words the column cache
# reads as one, so what this pass proposes as boolean the cache reads.
BOOLEAN_WORDS = frozenset(BOOLEAN_CODES)
# Words that mean a value is missing, read without regard to case; a value with no letter or
# digit at all, such as "-" or "?", means it too. NULL, empty and whitespace-only are always
# missing, so they aren't proposed.
MISSING_WORDS = frozenset({"n/a", "na", "#n/a", "n.a.", "none", "nan", "nil", "missing",
                           "unknown", "not available", "not applicable"})
# Scales whose words show their order, lowest first, read without regard to case.
ORDER_SCALES = (
    ("very low", "low", "medium", "high", "very high"),
    ("xxs", "xs", "s", "m", "l", "xl", "xxl", "xxxl"),
    ("extra small", "small", "medium", "large", "extra large"),
    ("strongly disagree", "disagree", "somewhat disagree", "neutral",
     "neither agree nor disagree", "somewhat agree", "agree", "strongly agree"),
    ("very dissatisfied", "dissatisfied", "neutral", "satisfied", "very satisfied"),
    ("never", "rarely", "sometimes", "often", "always"),
    ("very poor", "poor", "fair", "good", "very good", "excellent"),
)
# A level that starts with its rank, such as "1 - Low" or "2. Medium".
RANKED_LEVEL = re.compile(r"\s*(\d+)\s*[-.):]?\s*[A-Za-z].*")
# Whole numbers, and any number written with a leading zero, such as "02134", which is a code.
WHOLE_NUMBER = r"[+-]?\d+"
LEADING_ZERO = r"[+-]?0\d"
# A date's shapes, each with the formats that may read it: two for a shape that could be day
# first or month first.
DATE_SHAPES = (
    (r"\d{4}-\d{1,2}-\d{1,2}", ("%Y-%m-%d",)),
    (r"\d{4}/\d{1,2}/\d{1,2}", ("%Y/%m/%d",)),
    (r"\d{1,2}/\d{1,2}/\d{4}", ("%d/%m/%Y", "%m/%d/%Y")),
    (r"\d{1,2}-\d{1,2}-\d{4}", ("%d-%m-%Y", "%m-%d-%Y")),
    (r"\d{1,2}\.\d{1,2}\.\d{4}", ("%d.%m.%Y", "%m.%d.%Y")),
    (r"\d{1,2} [A-Za-z]{3} \d{4}", ("%d %b %Y",)),
    (r"\d{1,2}-[A-Za-z]{3}-\d{4}", ("%d-%b-%Y",)),
    (r"[A-Za-z]{3} \d{1,2}, \d{4}", ("%b %d, %Y",)),
)
# The times that may follow a date, after a space.
TIME_SHAPES = ((r"\d{1,2}:\d{2}", "%H:%M"), (r"\d{1,2}:\d{2}:\d{2}", "%H:%M:%S"))
# An ISO 8601 timestamp, read by pandas' "ISO8601" format: its time zone, if written, is the
# `zone` group.
ISO_TIMESTAMP = (r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?"
                 r"(?P<zone>Z|[+-]\d{2}(?::?\d{2})?)?")
ISO_FORMAT = "ISO8601"
# The start a value needs before the date shapes are tried, so most values skip them.
DATE_START = r"\d{1,4}[-/. ]|[A-Za-z]{3} \d"
# How the profile names a time zone not written.
NO_ZONE = "no zone"
# The type a column whose values read as nothing stricter is, before its order, length and
# distinct share say more.
DEFAULT_TEXT_TYPE = "categorical"
# How a Proposal names each type that reads values, as it reads them.
TYPE_WORDS = {"numeric": "numbers (numeric)", "integer": "whole numbers (integer)",
              "boolean": "yes or no values (boolean: yes, true, y, t and 1 read as true)",
              "date": "dates (date)", "timestamp": "dates with times (timestamp)",
              "latitude": "latitudes (latitude: numbers from -90 to 90, a 0 read as missing)",
              "longitude": ("longitudes (longitude: numbers from -180 to 180, a 0 read as "
                            "missing)")}


@dataclass(frozen=True, kw_only=True)
class ColumnProfile:
    """What the string pass read of one column, and the type it proposes: data for prepare's
    column cards, the Types form and the Clean dataset's profile (`paths.PROFILE_FILE`), every
    field a JSON value.

    Counting: `rows` is every row read, and `rows_checked` the rows every other field is of,
    the distinct counts included: every row, or, for a column with more than
    MOST_LEVELS_HELD distinct values, its first rows only, up to its SAMPLE_VALUES-th value
    present. Of the rows checked, `missing` counts the
    values NULL, empty or whitespace-only (always missing); `missing_markers` counts each
    other value proposed as missing, such as {"N/A": 30}; `values` is the rest. Of `values`,
    `parsed` read as the proposed type and `failed` didn't; `failures` lists up to 10 of
    those, each with its count. So `rows_checked` is always `missing` + the markers +
    `parsed` + `failed`.

    Distinct values: `distinct` is how many were counted one by one, all of them when
    `distinct_is_exact`, else the first DISTINCT_CAP. `distinct_share` is `distinct` over
    `values` when exact; past the cap, it is the distinct values found in each chunk, added up
    over the chunks, over `values`, so a value repeated in two chunks counts twice and the
    share is an upper bound. `top_levels` holds the 20 most common values with their counts,
    and `examples` the first five values seen. `mean_length` is the average length of every
    value, in characters.

    The proposal: `change` is the type Proposal's change, as the column cache reads it, such
    as {"type": "date", "format": "%d/%m/%Y"}, with "strip" for currency and percentages,
    "order" for an ordinal, and "format_choices" in place of "format" when
    `is_day_or_month_ambiguous`. `formats` counts the values written in each date or
    timestamp format found, with up to three examples of each in `format_examples`; values
    that read in a day-first and a month-first format alike are counted once, under the two
    joined by " or ". `time_zones` counts the zones an ISO 8601 timestamp is written in.
    `closest_change` and `closest_parsed` name a type that read at least 90% of `values` but
    short of 99%, when none reached it, and `closest_failures` lists up to 10 of the values
    it didn't read, each with its count.
    """

    column: str
    rows: int
    rows_checked: int
    missing: int
    missing_markers: dict[str, int]
    values: int
    parsed: int
    failed: int
    failures: dict[str, int]
    distinct: int
    distinct_is_exact: bool
    distinct_share: float
    top_levels: dict[str, int]
    examples: list[str]
    mean_length: float
    proposed_type: str
    change: dict[str, object]
    formats: dict[str, int]
    format_examples: dict[str, list[str]]
    time_zones: dict[str, int]
    closest_change: dict[str, object] | None
    closest_parsed: int | None
    closest_failures: dict[str, int]
    is_constant: bool
    is_identifier: bool
    is_grouping_candidate: bool
    is_day_or_month_ambiguous: bool


@dataclass(frozen=True, kw_only=True)
class _Counts:
    """Values counted across chunks: `total` counts every one, `by_value` at most `most`
    values one by one. `is_whole` is False once a value went uncounted one by one."""

    most: int
    by_value: dict[str, int] = field(default_factory=dict)
    total: int = 0
    is_whole: bool = True


def _distinct_counts() -> _Counts:
    """Empty counts of a column's distinct values."""
    return _Counts(most=DISTINCT_CAP)


def _example_counts() -> _Counts:
    """Empty counts that keep up to FAILURE_EXAMPLES values one by one."""
    return _Counts(most=FAILURE_EXAMPLES)


def _number_failures() -> dict[str, _Counts]:
    """Empty counts of the values that don't read as each number reading."""
    names = ("boolean", "integer", "numeric", "stripped", *COORDINATE_TYPES)
    return {name: _example_counts() for name in names}


@dataclass(frozen=True, kw_only=True)
class _Tally:
    """One column's counts so far, as the pass goes. `failures` holds the values that don't
    read as each of "boolean", "integer", "numeric", "stripped" (numeric once $ , % are
    removed), "latitude" and "longitude" (a number in range, other than 0); `formats` the
    values each date or timestamp format reads; `undated` the values no format reads."""

    rows: int = 0
    missing: int = 0
    distinct: _Counts = field(default_factory=_distinct_counts)
    chunk_distinct: int = 0
    length: int = 0
    spaced: int = 0
    failures: dict[str, _Counts] = field(default_factory=_number_failures)
    strip_characters: set[str] = field(default_factory=set)
    formats: dict[str, _Counts] = field(default_factory=dict)
    undated: _Counts = field(default_factory=_example_counts)
    zones: _Counts = field(default_factory=_example_counts)


def _no_value_counted() -> pd.Series:
    """No value counted yet."""
    return pd.Series(dtype=np.int64)


@dataclass(frozen=True, kw_only=True)
class _ColumnRead:
    """One column as the pass reads it.

    `rows` counts every row read and `values` every value present. `levels` holds each
    different value's count, in the order first seen, while the column has at most
    MOST_LEVELS_HELD of them; the checks wait until every chunk is read. Beside it, `missing`
    counts the rows with no value, `chunk_distinct` adds up the different values of each
    piece read, and `most_piece_distinct` is the most different values one piece held. Past
    MOST_LEVELS_HELD values, `levels` is None.

    `sample` is the tally of the column's first rows, as many as hold SAMPLE_VALUES values:
    what the profile is read from once `levels` is None. It is kept two ways. Once `levels`
    is dropped, each piece of those rows is tallied as it comes. And when the last of those
    rows is read while `levels` is still kept, the tally is made from `levels` then, in case
    the column passes MOST_LEVELS_HELD later."""

    rows: int = 0
    values: int = 0
    missing: int = 0
    chunk_distinct: int = 0
    most_piece_distinct: int = 0
    levels: pd.Series | None = field(default_factory=_no_value_counted)
    sample: _Tally | None = None


@dataclass(frozen=True, kw_only=True)
class _Candidate:
    """A type the values may read as: its change, the values that don't read as it, whether
    every value must read, and, for a format that could be day first or month first, the
    other one."""

    change: dict[str, object]
    failures: _Counts
    needs_every_value: bool = False
    twin_format: str | None = None


def column_profiles(chunks: Iterable[pd.DataFrame]) -> list[ColumnProfile]:
    """Each column's profile, in the order the columns first appear, read from chunks of Raw
    data strings one chunk at a time. Only counts, capped sets of values and examples are
    held, never a column, so the profile's size doesn't grow with the rows; each different
    value is checked once, or, past MOST_LEVELS_HELD of them, the first SAMPLE_VALUES."""
    reads: dict[str, _ColumnRead] = {}
    for chunk in chunks:
        for column in chunk.columns:
            if column not in reads:
                reads[column] = _ColumnRead()
            reads[column] = _read_with_strings(reads[column], chunk[column])
    profiles = []
    for column, read in reads.items():
        tally = read.sample
        if read.levels is not None:
            tally = _tally_of_levels(read)
        profiles.append(_profile_of(column, tally, read.rows))
    return profiles


def type_proposals(profiles: list[ColumnProfile]) -> list[Proposal]:
    """The type Proposal of each column, `type:<column>`, followed by its missing-marker
    Proposal, `missing:<column>`, where a marker is proposed. A type left to the person (a
    date that reads day first and month first, mixed time zones, a type short of 99%) carries
    a warning, so its Decision needs a reason."""
    proposals = []
    for profile in profiles:
        proposals.append(Proposal(id=f"type:{profile.column}", step="type_proposals",
                                  columns=[profile.column], change=dict(profile.change),
                                  evidence=_type_evidence(profile),
                                  warn=_type_warnings(profile)))
        if len(profile.missing_markers) > 0:
            proposals.append(Proposal(id=f"missing:{profile.column}", step="type_proposals",
                                      columns=[profile.column],
                                      change={"missing": list(profile.missing_markers)},
                                      evidence=_marker_evidence(profile)))
    return proposals


def role_proposals(profiles: list[ColumnProfile]) -> list[Proposal]:
    """The Proposals of each column's role: an identifier offered as the Unit key,
    `unit_key:<column>`; a categorical column over 50 levels offered as a Grouping column,
    `grouping:<column>`, and its top levels plus "other" for models, `top_levels:<column>`."""
    proposals = []
    for profile in profiles:
        column = profile.column
        if profile.is_identifier:
            proposals.append(Proposal(id=f"{UNIT_KEY_PREFIX}{column}", step="column_proposals",
                                      columns=[column], change={"unit_key": column},
                                      evidence=_unit_key_evidence(profile)))
        if profile.is_grouping_candidate:
            proposals.append(Proposal(id=f"grouping:{column}", step="column_proposals",
                                      columns=[column],
                                      change={"grouping_column_candidate": True},
                                      evidence=_grouping_evidence(profile)))
            proposals.append(Proposal(id=f"top_levels:{column}", step="column_proposals",
                                      columns=[column],
                                      change={"top_levels": list(profile.top_levels),
                                              "other": "other"},
                                      evidence=_top_levels_evidence(profile)))
    return proposals


def sample_sentence(column: str, rows_checked: int, rows: int) -> str:
    """Why a column's counts are of its first rows only, said where it has too many distinct
    values to check every row; empty where every row was checked."""
    if rows_checked == rows:
        return ""
    return (f"{column} has more than {number_text(MOST_LEVELS_HELD)} distinct values, too many "
            f"to check one by one, so only its first {number_text(rows_checked)} of "
            f"{number_text(rows)} rows were checked: {_first_rows_words()}. The counts that "
            "follow are of those rows; a value in a later row that doesn't read as the type "
            "accepted becomes missing, and the Lineage records how many.")


def sampled_columns_sentence(columns: list[str]) -> str:
    """The Types form's sentence naming the columns of which only the first rows were
    checked."""
    many = number_text(MOST_LEVELS_HELD)
    if len(columns) == 1:
        return (f"{columns[0]} has more than {many} distinct values, so only its first rows "
                f"were checked, {_first_rows_words()}, and its line in this form describes "
                "those rows.")
    return (f"{joined_as_list(columns)} each have more than {many} distinct values, so only "
            f"the first rows of each were checked, {_first_rows_words()}, and each one's line "
            "in this form describes those rows.")


def _first_rows_words() -> str:
    """Which rows of a column with too many distinct values are checked."""
    return (f"the rows up to its {number_text(SAMPLE_VALUES)}th value present, the top of the "
            "data rather than a random sample")


def is_identifier(column: str, distinct_share: float, values: int) -> bool:
    """Whether a column read as whole numbers or text is an identifier: named as one ("id",
    "order_id", "Order ID", "orderId"), or nearly unique per row (at least 95% of its values
    different, over 50 values or more). A name like "paid", which only contains "id",
    isn't one."""
    if _has_identifier_name(column):
        return True
    return _is_nearly_unique(distinct_share, values)


def _is_nearly_unique(distinct_share: float, values: int) -> bool:
    """Whether a column's values nearly all differ from each other, over enough values to
    say so."""
    return values > FEWEST_VALUES_TO_BE_UNIQUE and distinct_share >= NEARLY_UNIQUE_SHARE


def _has_identifier_name(column: str) -> bool:
    """Whether a column's name ends in "id" as a word of its own: "id", "order_id",
    "Order ID", "orderId", "OrderID"."""
    for pattern, in_any_case in IDENTIFIER_NAME_PATTERNS:
        flags = 0
        if in_any_case:
            flags = re.IGNORECASE
        if re.search(pattern, column, flags=flags) is not None:
            return True
    return False


# The pass over the chunks


def _read_with_strings(read: _ColumnRead, strings: pd.Series) -> _ColumnRead:
    """`read` with one chunk of one column's strings read in. A chunk that holds the last
    value of the column's sample is read as two pieces, split after that value's row, so the
    sample ends at the same row whatever the chunks' size."""
    present = _present_values(strings.reset_index(drop=True))
    room = SAMPLE_VALUES - read.values
    if 0 < room < len(present):
        end = int(present.index[room - 1]) + 1
        read = _read_piece(read, end, present.iloc[:room])
        return _read_piece(read, len(strings) - end, present.iloc[room:])
    return _read_piece(read, len(strings), present)


def _present_values(strings: pd.Series) -> pd.Series:
    """The values present in `strings`, as text, indexed by their row: every value but those
    NULL, empty or whitespace-only, which are always missing. The rows are tested by numpy's
    string functions on the whole column at once, never a Python call per value."""
    written = strings[strings.notna()].astype(str)
    text = written.to_numpy(dtype=object).astype(np.dtypes.StringDType())
    trimmed = np.strings.strip(text)
    return written[(trimmed != "") & (np.strings.upper(trimmed) != "NULL")]


def _read_piece(read: _ColumnRead, rows: int, present: pd.Series) -> _ColumnRead:
    """`read` with a piece of a chunk read in: `rows` rows, whose values present are
    `present`. A piece lies wholly inside the column's sample or wholly after it."""
    is_in_sample = read.values < SAMPLE_VALUES
    values = read.values + len(present)
    if read.levels is None and not is_in_sample:
        return replace(read, rows=read.rows + rows, values=values)
    counts = present.value_counts(sort=False)
    missing = rows - len(present)
    sample = read.sample
    levels = read.levels
    if levels is not None:
        levels = _levels_with(levels, counts)
    if levels is None and is_in_sample:
        if sample is None:
            sample = _tally_of_levels(read)
        sample = _tally_with_values(sample, counts, rows=rows, missing=missing,
                                    chunk_distinct=len(counts))
    read = _ColumnRead(rows=read.rows + rows, values=values, missing=read.missing + missing,
                       chunk_distinct=read.chunk_distinct + len(counts),
                       most_piece_distinct=max(read.most_piece_distinct, len(counts)),
                       levels=levels, sample=sample)
    if levels is not None and is_in_sample and values >= SAMPLE_VALUES:
        read = replace(read, sample=_tally_of_levels(read))
    return read


def _levels_with(levels: pd.Series, counts: pd.Series) -> pd.Series | None:
    """`levels` (each value's count, in the order first seen) with `counts` added, the values
    new to it after the rest; None where that makes more than MOST_LEVELS_HELD values."""
    is_new = ~counts.index.isin(levels.index)
    if len(levels) + int(is_new.sum()) > MOST_LEVELS_HELD:
        return None
    added = levels + counts.reindex(levels.index, fill_value=0)
    if not is_new.any():
        return added
    return pd.concat([added, counts[is_new]])


def _tally_of_levels(read: _ColumnRead) -> _Tally:
    """The tally of the rows `read` has counted in its levels, each value checked once. The
    levels are checked in batches of as many values as one piece held at most, so checking
    them holds no more at once than checking a piece would, however many levels there are."""
    tally = _Tally(rows=read.rows, missing=read.missing, chunk_distinct=read.chunk_distinct)
    batch = max(read.most_piece_distinct, 1)
    for start in range(0, len(read.levels), batch):
        tally = _tally_with_values(tally, read.levels.iloc[start:start + batch], rows=0,
                                   missing=0, chunk_distinct=0)
    return tally


def _tally_with_values(tally: _Tally, counts: pd.Series, *, rows: int, missing: int,
                       chunk_distinct: int) -> _Tally:
    """`tally` with more rows counted in: `rows` rows, `missing` of them always missing, the
    rest's values in `counts` (each value's count, indexed by value, in the order first seen),
    found as `chunk_distinct` distinct values in the pieces they were read in. Each value is
    checked once, whatever its count."""
    rows = tally.rows + rows
    missing = tally.missing + missing
    if len(counts) == 0:
        return replace(tally, rows=rows, missing=missing)
    # Each distinct value as Python's own str: one made by numpy, a numpy.str_, isn't one.
    values = pd.Series([str(value) for value in counts.index], dtype=object)
    counts = pd.Series(counts.to_numpy(), index=values.to_numpy())
    failures, strip_characters = _number_readings(tally, values, counts)
    undated, formats, zones = _date_readings(tally, values, counts)
    return _Tally(
        rows=rows, missing=missing, distinct=_counts_with(tally.distinct, counts),
        chunk_distinct=tally.chunk_distinct + chunk_distinct,
        length=tally.length + int((values.str.len().to_numpy() * counts.to_numpy()).sum()),
        spaced=tally.spaced + int(counts[values.str.contains(r"\s").to_numpy()].sum()),
        failures=failures, strip_characters=strip_characters, formats=formats,
        undated=undated, zones=zones)


def _counts_with(found: _Counts, counts: pd.Series) -> _Counts:
    """`found` with `counts` (each value's count, indexed by value) added, new values counted
    one by one only while there is room."""
    by_value = dict(found.by_value)
    is_known = counts.index.isin(list(by_value))
    for value, count in counts[is_known].items():
        by_value[value] += int(count)
    new = counts[~is_known]
    room = found.most - len(by_value)
    for value, count in new.iloc[:max(room, 0)].items():
        by_value[value] = int(count)
    return _Counts(most=found.most, by_value=by_value, total=found.total + int(counts.sum()),
                   is_whole=found.is_whole and len(new) <= room)


def _number_readings(tally: _Tally, values: pd.Series,
                     counts: pd.Series) -> tuple[dict[str, _Counts], set[str]]:
    """The tally's counts of the values that don't read as a boolean, a whole number, a
    number, a number once $ , % are removed, or a latitude or longitude other than 0, with
    this chunk's added; and which of those characters the last reading removed, in any chunk
    so far."""
    is_code = values.str.match(LEADING_ZERO).to_numpy()
    numbers = pd.to_numeric(values, errors="coerce").to_numpy(dtype=np.float64)
    without = values.str.replace(r"[$,%]", "", regex=True)
    stripped = pd.to_numeric(without, errors="coerce").to_numpy(dtype=np.float64)
    readings = {
        "boolean": values.str.strip().str.lower().isin(BOOLEAN_WORDS).to_numpy(),
        "integer": values.str.fullmatch(WHOLE_NUMBER).to_numpy() & ~is_code,
        "numeric": np.isfinite(numbers) & ~is_code,
        "stripped": np.isfinite(stripped) & ~without.str.match(LEADING_ZERO).to_numpy(),
    }
    for kind, (_, limit) in COORDINATE_TYPES.items():
        readings[kind] = readings["numeric"] & (np.abs(numbers) <= limit) & (numbers != 0)
    failures = {name: _counts_with(tally.failures[name], counts[~reads])
                for name, reads in readings.items()}
    strip_characters = set(tally.strip_characters)
    for character in STRIPPED_CHARACTERS:
        if values[readings["stripped"]].str.contains(character, regex=False).any():
            strip_characters.add(character)
    return failures, strip_characters


def _date_readings(tally: _Tally, values: pd.Series,
                   counts: pd.Series) -> tuple[_Counts, dict[str, _Counts], _Counts]:
    """The tally's counts, with this chunk's added, of the values no date or timestamp format
    reads, of the values each format reads, and of the time zone each ISO 8601 timestamp is
    written in."""
    keys = pd.Series(None, index=values.index, dtype=object)
    is_date_start = values.str.match(DATE_START).to_numpy()
    if is_date_start.any():
        keys[is_date_start] = _format_keys(values[is_date_start])
    is_dated = keys.notna().to_numpy()
    undated = _counts_with(tally.undated, counts[~is_dated])
    formats = dict(tally.formats)
    for key in keys[is_dated].unique():
        so_far = formats.get(key, _example_counts())
        formats[key] = _counts_with(so_far, counts[(keys == key).to_numpy()])
    zones = tally.zones
    is_iso = (keys == ISO_FORMAT).to_numpy()
    if is_iso.any():
        written_zones = values[is_iso].str.extract(ISO_TIMESTAMP)["zone"].fillna(NO_ZONE)
        by_zone = pd.Series(counts.to_numpy()[is_iso], index=written_zones.to_numpy())
        zones = _counts_with(tally.zones, by_zone.groupby(level=0, sort=False).sum())
    return undated, formats, zones


def _format_keys(values: pd.Series) -> np.ndarray:
    """Each value's date or timestamp format, the two joined by " or " where a day-first and
    a month-first format both read it, or None where no format does. Each shape is tried
    only on the values no shape before it matched."""
    keys = np.full(len(values), None, dtype=object)
    is_iso = values.str.fullmatch(ISO_TIMESTAMP).to_numpy()
    if is_iso.any():
        keys[is_iso] = np.where(_reads_as(values[is_iso], ISO_FORMAT), ISO_FORMAT, None)
    is_open = ~is_iso
    for shape, formats in _date_and_time_shapes():
        if not is_open.any():
            break
        is_shaped = is_open.copy()
        is_shaped[is_open] = values[is_open].str.fullmatch(shape).to_numpy()
        if not is_shaped.any():
            continue
        shaped = values[is_shaped]
        reads = [_reads_as(shaped, date_format) for date_format in formats]
        keys[is_shaped] = _keys_of_readings(formats, reads)
        is_open &= ~is_shaped
    return keys


def _date_and_time_shapes() -> list[tuple[str, tuple[str, ...]]]:
    """Every date shape, alone and followed by each time shape, with the formats that may
    read it."""
    shapes = []
    for date_shape, date_formats in DATE_SHAPES:
        shapes.append((date_shape, date_formats))
        for time_shape, time_format in TIME_SHAPES:
            formats = tuple(f"{date_format} {time_format}" for date_format in date_formats)
            shapes.append((f"{date_shape} {time_shape}", formats))
    return shapes


def _reads_as(values: pd.Series, date_format: str) -> np.ndarray:
    """Which values `date_format` reads as a real date: 2024-13-01 has its shape but isn't."""
    stamps = pd.to_datetime(values, format=date_format, errors="coerce", utc=True)
    return stamps.notna().to_numpy()


def _keys_of_readings(formats: tuple[str, ...], reads: list[np.ndarray]) -> np.ndarray:
    """Each value's format key from which of `formats` read it: one format, the two joined
    by " or " where both do, or None."""
    keys = np.full(len(reads[0]), None, dtype=object)
    for date_format, read in zip(formats, reads, strict=True):
        keys[read] = date_format
    if len(formats) == 2:
        keys[reads[0] & reads[1]] = " or ".join(formats)
    return keys


# What the counts propose


def _profile_of(column: str, tally: _Tally, rows: int) -> ColumnProfile:
    """The column's profile, from its tally once every chunk is read, of its `rows` rows."""
    present = tally.distinct.total
    candidates = _typed_candidates(tally)
    chosen = _coordinate_candidate(column, tally, present)
    if chosen is None:
        chosen = _chosen_candidate(candidates, present)
    closest = None
    if chosen is None:
        closest = _closest_candidate(candidates, present)
    share = _distinct_share(tally)
    change = _change_of(column, tally, chosen, closest, share)
    failures = _example_counts()
    markers: dict[str, int] = {}
    if chosen is not None and change["type"] == chosen.change["type"]:
        failures = chosen.failures
        markers = _markers_of(failures, str(change["type"]))
    values = present - sum(markers.values())
    failed = failures.total - sum(markers.values())
    levels = {value: count for value, count in tally.distinct.by_value.items()
              if value not in markers}
    return ColumnProfile(
        column=column, rows=rows, rows_checked=tally.rows, missing=tally.missing,
        missing_markers=markers, values=values, parsed=values - failed, failed=failed,
        failures=_most_common(failures.by_value, markers, FAILURE_EXAMPLES),
        distinct=len(levels), distinct_is_exact=tally.distinct.is_whole,
        distinct_share=share, top_levels=_most_common(levels, {}, TOP_LEVEL_COUNT),
        examples=list(levels)[:EXAMPLE_COUNT], mean_length=tally.length / max(present, 1),
        proposed_type=str(change["type"]), change=change,
        formats={key: counts.total for key, counts in tally.formats.items()},
        format_examples={key: list(counts.by_value)[:3]
                         for key, counts in tally.formats.items()},
        time_zones=dict(tally.zones.by_value),
        closest_change=_change_or_none(closest),
        closest_parsed=_parsed_or_none(closest, present),
        closest_failures=_closest_failures(closest),
        is_constant=len(levels) <= 1 and tally.distinct.is_whole,
        is_identifier=change["type"] == "identifier",
        is_grouping_candidate=(change["type"] == DEFAULT_TEXT_TYPE and len(levels) > MANY_LEVELS
                               and closest is None),
        is_day_or_month_ambiguous="format_choices" in change)


def _typed_candidates(tally: _Tally) -> list[_Candidate]:
    """Every type stricter than text the values may read as, in the order a tie is settled:
    boolean, integer, numeric, numeric once stripped, then each date and timestamp format."""
    candidates = [_Candidate(change={"type": "boolean"}, failures=tally.failures["boolean"]),
                  _Candidate(change={"type": "integer"}, failures=tally.failures["integer"]),
                  _Candidate(change={"type": "numeric"}, failures=tally.failures["numeric"])]
    if len(tally.strip_characters) > 0:
        removed = [character for character in STRIPPED_CHARACTERS
                   if character in tally.strip_characters]
        candidates.append(_Candidate(change={"type": "numeric", "strip": removed},
                                     failures=tally.failures["stripped"],
                                     needs_every_value=True))
    return candidates + _date_candidates(tally)


def _coordinate_candidate(column: str, tally: _Tally, present: int) -> _Candidate | None:
    """The latitude or longitude a column is proposed as, where its name says which and 99%
    of its values, markers aside, are in range; else None, and the column reads as any other
    number."""
    for kind, (pattern, _) in COORDINATE_TYPES.items():
        if re.search(pattern, column, flags=re.IGNORECASE) is not None:
            candidate = _Candidate(change={"type": kind}, failures=tally.failures[kind])
            if _is_eligible(candidate, present):
                return candidate
    return None


def _date_candidates(tally: _Tally) -> list[_Candidate]:
    """One candidate per date or timestamp format found, whose failures are the values no
    format reads and the values only other formats read."""
    formats = []
    for key in tally.formats:
        formats += [date_format for date_format in key.split(" or ")
                    if date_format not in formats]
    candidates = []
    for date_format in formats:
        failures = _merged_counts(_example_counts(), tally.undated)
        twin = None
        for key, counts in tally.formats.items():
            read_by = key.split(" or ")
            if date_format not in read_by:
                failures = _merged_counts(failures, counts)
            elif len(read_by) == 2:
                twin = read_by[1 - read_by.index(date_format)]
        kind = "date"
        if date_format == ISO_FORMAT or "%H" in date_format:
            kind = "timestamp"
        candidates.append(_Candidate(change={"type": kind, "format": date_format},
                                     failures=failures, twin_format=twin))
    return candidates


def _merged_counts(found: _Counts, more: _Counts) -> _Counts:
    """The counts of `found` and `more` added together, keeping every value counted one by
    one."""
    by_value = dict(found.by_value)
    for value, count in more.by_value.items():
        by_value[value] = by_value.get(value, 0) + count
    return _Counts(most=found.most, by_value=by_value, total=found.total + more.total,
                   is_whole=found.is_whole and more.is_whole)


def _failed_and_markers_of(candidate: _Candidate) -> tuple[int, int]:
    """How many values don't read as `candidate`, and how many are its missing markers."""
    markers = sum(_markers_of(candidate.failures, str(candidate.change["type"])).values())
    return candidate.failures.total - markers, markers


def _is_eligible(candidate: _Candidate, present: int) -> bool:
    """Whether at least 99% of the values present, its markers aside, read as `candidate`
    (every one, for a number once stripped)."""
    failed, markers = _failed_and_markers_of(candidate)
    values = present - markers
    if values <= 0:
        return False
    if candidate.needs_every_value and failed > 0:
        return False
    return (values - failed) * 100 >= PARSE_PERCENT * values


def _chosen_candidate(candidates: list[_Candidate], present: int) -> _Candidate | None:
    """The type proposed: of those 99% of the values read as, the one the fewest values fail,
    the first on a tie; None if none reaches 99%."""
    eligible = [candidate for candidate in candidates if _is_eligible(candidate, present)]
    if len(eligible) == 0:
        return None
    chosen = min(eligible, key=lambda candidate: _failed_and_markers_of(candidate)[0])
    if chosen.twin_format is None:
        return chosen
    fewest = _failed_and_markers_of(chosen)[0]
    for candidate in eligible:
        is_twin = candidate.change.get("format") == chosen.twin_format
        if is_twin and _failed_and_markers_of(candidate)[0] == fewest:
            choices = [chosen.change["format"], chosen.twin_format]
            return _Candidate(change={"type": chosen.change["type"], "format_choices": choices},
                              failures=chosen.failures)
    return chosen


def _closest_candidate(candidates: list[_Candidate], present: int) -> _Candidate | None:
    """The type the most values read as, where that is at least 90% of them; else None."""
    if present == 0:
        return None
    closest = min(candidates, key=lambda candidate: candidate.failures.total)
    if (present - closest.failures.total) * 100 < NEAR_PERCENT * present:
        return None
    return closest


def _change_or_none(candidate: _Candidate | None) -> dict[str, object] | None:
    """A candidate's change, or None for no candidate."""
    if candidate is None:
        return None
    return dict(candidate.change)


def _parsed_or_none(candidate: _Candidate | None, present: int) -> int | None:
    """How many of the values present read as a candidate, or None for no candidate."""
    if candidate is None:
        return None
    return present - candidate.failures.total


def _closest_failures(candidate: _Candidate | None) -> dict[str, int]:
    """Up to FAILURE_EXAMPLES of the values a candidate doesn't read, with their counts;
    none for no candidate."""
    if candidate is None:
        return {}
    return _most_common(candidate.failures.by_value, {}, FAILURE_EXAMPLES)


def _distinct_share(tally: _Tally) -> float:
    """The share of the values that differ from each other: exact while every distinct value
    is counted, else the distinct values found in each chunk, added up over the chunks."""
    if tally.distinct.total == 0:
        return 0.0
    if tally.distinct.is_whole:
        return len(tally.distinct.by_value) / tally.distinct.total
    return tally.chunk_distinct / tally.distinct.total


def _change_of(column: str, tally: _Tally, chosen: _Candidate | None,
               closest: _Candidate | None, share: float) -> dict[str, object]:
    """The type Proposal's change: an identifier by its name or its distinct share, else the
    stricter type chosen, else a text type."""
    present = tally.distinct.total
    if _has_identifier_name(column):
        return {"type": "identifier"}
    if chosen is not None:
        if chosen.change["type"] == "integer" and is_identifier(column, share, present):
            return {"type": "identifier"}
        return dict(chosen.change)
    return _text_change(tally, closest, share)


def _text_change(tally: _Tally, closest: _Candidate | None, share: float) -> dict[str, object]:
    """The change of a column no stricter type reads: ordinal where its values show their
    order, free text, an identifier where it is nearly unique, else categorical."""
    order = _order_of(tally.distinct)
    if order is not None:
        return {"type": "ordinal", "order": order}
    present = tally.distinct.total
    has_many_levels = len(tally.distinct.by_value) > MANY_LEVELS
    is_long = tally.length >= FREE_TEXT_LENGTH * present
    if has_many_levels and is_long and tally.spaced * 2 >= present:
        return {"type": "free text"}
    if closest is None and _is_nearly_unique(share, present):
        return {"type": "identifier"}
    return {"type": DEFAULT_TEXT_TYPE}


def _order_of(distinct: _Counts) -> list[str] | None:
    """The levels in the order they show, by a rank they start with or a scale's words;
    None where they show none. Never alphabetical."""
    levels = list(distinct.by_value)
    if not distinct.is_whole or not FEWEST_ORDINAL_LEVELS <= len(levels) <= MOST_ORDINAL_LEVELS:
        return None
    ranks = [RANKED_LEVEL.fullmatch(level) for level in levels]
    if all(rank is not None for rank in ranks):
        numbers = {level: int(rank.group(1)) for level, rank in zip(levels, ranks, strict=True)}
        if len(set(numbers.values())) == len(levels):
            return sorted(levels, key=lambda level: numbers[level])
    for scale in ORDER_SCALES:
        positions = {word: position for position, word in enumerate(scale)}
        if all(level.strip().casefold() in positions for level in levels):
            return sorted(levels, key=lambda level: positions[level.strip().casefold()])
    return None


def _is_marker(value: str, kind: str) -> bool:
    """Whether a value reads as a missing marker of a column of type `kind`: a word for
    missing, no letter or digit, or for a latitude or longitude, 0."""
    if value.strip().casefold() in MISSING_WORDS:
        return True
    if kind in COORDINATE_TYPES and _is_zero(value):
        return True
    return re.search(r"[^\W_]", value) is None


def _is_zero(value: str) -> bool:
    """Whether a value reads as the number 0."""
    try:
        return float(value) == 0
    except ValueError:
        return False


def _markers_of(failures: _Counts, kind: str) -> dict[str, int]:
    """The values proposed as missing markers of a column of type `kind`: the values that
    don't read, where every one of them, at most three, reads as a marker; else none."""
    if not failures.is_whole or not 0 < len(failures.by_value) <= MOST_MISSING_MARKERS:
        return {}
    if not all(_is_marker(value, kind) for value in failures.by_value):
        return {}
    return dict(failures.by_value)


def _most_common(counts: dict[str, int], leave_out: dict[str, int],
                 most: int) -> dict[str, int]:
    """Up to `most` of `counts`, the most common first, leaving out the values in
    `leave_out`."""
    kept = [(value, count) for value, count in counts.items() if value not in leave_out]
    kept.sort(key=lambda pair: -pair[1])
    return dict(kept[:most])


# The words a Proposal says


def _quoted(counts: dict[str, int]) -> str:
    """Values with their counts, as "N/A" (30), "-" (2)."""
    return ", ".join(f'"{value}" ({number_text(count)})' for value, count in counts.items())


def _reading_words(change: dict[str, object]) -> str:
    """How a type change reads values, as a Proposal says it."""
    words = TYPE_WORDS[str(change["type"])]
    if "strip" in change:
        removed = " and ".join(f'"{character}"' for character in change["strip"])
        words += f" once {removed} are removed"
    if "format" in change:
        words += f", written as {change['format']}"
    return words


def _type_evidence(profile: ColumnProfile) -> str:
    """Why the type is proposed, in plain sentences: what reads as it, what doesn't, and what
    else the column shows."""
    sentences = [_reading_sentence(profile)]
    # The evidence says first that its counts are of the first rows only, where they are; an
    # identifier's says only that nearly every value differs, which its first rows show as
    # well as every row.
    sample = sample_sentence(profile.column, profile.rows_checked, profile.rows)
    if sample != "" and profile.proposed_type != "identifier":
        sentences.insert(0, sample)
    if profile.failed > 0:
        sentences.append(f"{number_text(profile.failed)} don't, such as "
                         f"{_quoted(profile.failures)}. Accepting turns them into missing "
                         "values, and the Lineage records how many; or a Cleaning script can "
                         "fix them first.")
    if len(profile.missing_markers) > 0:
        sentences.append(f"Rejecting missing:{profile.column} leaves {_marker_words(profile)} "
                         "as values that don't read as this type.")
    if len(profile.formats) > 1:
        found = ", ".join(f"{key} ({number_text(count)})"
                          for key, count in profile.formats.items())
        sentences.append(f"Date formats found: {found}.")
    if profile.is_constant and profile.values > 0:
        sentences.append("Every value is the same, so it can tell no rows apart.")
    if profile.is_identifier:
        sentences.append("Accepting keeps it out of the Predictors; it is offered as the Unit "
                         f"key in unit_key:{profile.column}.")
    if profile.is_grouping_candidate:
        sentences.append(f"With over {MANY_LEVELS} levels, it is offered as a Grouping column "
                         f"(grouping:{profile.column}), and its top levels for models "
                         f"(top_levels:{profile.column}).")
    return " ".join(sentences)


def _reading_sentence(profile: ColumnProfile) -> str:
    """The first sentence of the type's evidence: what its values read as."""
    kind = profile.proposed_type
    if profile.values == 0:
        return f"Every value is missing ({_missing_words(profile)}), so nothing shows its type."
    if kind in TYPE_WORDS:
        return _typed_reading_sentence(profile)
    if profile.closest_change is not None:
        return (f"Proposed as {kind} only because no stricter type reads {PARSE_PERCENT}% of "
                "its values; the warning says which type nearly does.")
    return _text_reading_sentence(profile)


def _text_reading_sentence(profile: ColumnProfile) -> str:
    """What the values of a column read as text show: an order, written text, an identifier,
    or levels."""
    kind = profile.proposed_type
    if kind == "ordinal":
        order = ", ".join(profile.change["order"])
        return f"Its {number_text(profile.distinct)} levels show their order: {order}."
    if kind == "free text":
        mean_length = number_text(round(profile.mean_length))
        return (f"Its values are written text, with a mean of {mean_length} characters, most "
                "of them holding a space.")
    if kind == "identifier":
        return _identifier_sentence(profile)
    return f"Its values are text, with {_distinct_words(profile)}."


def _missing_words(profile: ColumnProfile) -> str:
    """How many values are NULL or empty, as a Proposal says it."""
    rows = number_text(profile.rows_checked)
    return f"{number_text(profile.missing)} of {rows} rows NULL or empty"


def _typed_reading_sentence(profile: ColumnProfile) -> str:
    """What share of the values read as the type proposed, and how."""
    share = (f"{percent_text(profile.parsed / profile.values, round_down=True)} of its "
             f"{number_text(profile.values)} values")
    if profile.missing > 0:
        share += f" ({_missing_words(profile)} aside)"
    if profile.is_day_or_month_ambiguous:
        return f"{share} read as dates both day first and month first."
    sentence = f"{share} read as {_reading_words(profile.change)}"
    if len(profile.missing_markers) > 0:
        sentence += (f", once {_marker_words(profile)} read as missing "
                     f"(missing:{profile.column})")
    return f"{sentence}."


def _distinct_words(profile: ColumnProfile) -> str:
    """How many distinct values the column has, as a Proposal says it."""
    if profile.distinct_is_exact:
        distinct = count_of(profile.distinct, "distinct value")
        return f"{distinct} in {number_text(profile.values)}"
    return f"more than {number_text(DISTINCT_CAP)} distinct values"


def _identifier_sentence(profile: ColumnProfile) -> str:
    """Why the column reads as an identifier: its name, or its values nearly all differ."""
    if profile.distinct_share < NEARLY_UNIQUE_SHARE:
        return (f'Its name, "{profile.column}", ends in id, as an identifier\'s name does; it '
                f"has {_distinct_words(profile)}.")
    if profile.distinct_is_exact:
        return f"Nearly every value is different: {_distinct_words(profile)}."
    return (f"Nearly every value is different: {_distinct_words(profile)}, and at least "
            f"{percent_text(NEARLY_UNIQUE_SHARE)} different within each batch of "
            "rows read at once.")


def _type_warnings(profile: ColumnProfile) -> list[str]:
    """What the person must decide about the type before it is used: each a sentence that
    says how."""
    warnings = []
    if profile.is_day_or_month_ambiguous:
        warnings.append(_day_or_month_warning(profile))
    if profile.proposed_type == "timestamp" and len(profile.time_zones) > 1:
        zones = ", ".join(f"{zone} ({number_text(count)})"
                          for zone, count in profile.time_zones.items())
        warning = (f"Its timestamps are written in {len(profile.time_zones)} time zones: "
                   f"{zones}, where Z means UTC. Accepting reads each as the moment it names, "
                   "in UTC.")
        if NO_ZONE in profile.time_zones:
            warning += (" A timestamp written with no zone is read as UTC: if that's wrong, "
                        "fix those with a Cleaning script first.")
        warnings.append(warning)
    if profile.closest_change is not None and profile.closest_parsed is not None:
        warnings.append(_closest_warning(profile, profile.closest_change,
                                         profile.closest_parsed))
    return warnings


def _day_or_month_warning(profile: ColumnProfile) -> str:
    """The warning for dates that read both day first and month first."""
    day_first, month_first = profile.change["format_choices"]
    examples = []
    for written in profile.format_examples.values():
        examples += written
    shown = examples[0]
    for example in examples:
        day, month = re.findall(r"\d+", example)[:2]
        if int(day) != int(month):
            shown = example
            break
    return (f'Every date reads both day first and month first, such as "{shown}", so the '
            "values can't say which. Change this Proposal to the right one: "
            f'{{"type": "date", "format": "{day_first}"}} for day first, or '
            f'{{"type": "date", "format": "{month_first}"}} for month first.')


def _closest_warning(profile: ColumnProfile, change: dict[str, object], parsed: int) -> str:
    """The warning for a column the type of `change` nearly reads: how near, which values it
    doesn't read, and how to choose it."""
    not_read = profile.values - parsed
    return (f"{percent_text(parsed / profile.values, round_down=True)} of its values read as "
            f"{_reading_words(change)}, short of the {PARSE_PERCENT}% a type needs, so it is "
            f"proposed as {profile.proposed_type} and offered in no other role. The "
            f"{number_text(not_read)} that don't read include "
            f"{_quoted(profile.closest_failures)}. To "
            f"read it as {change['type']} anyway, change this Proposal to "
            f"{json.dumps(change)}: those values become missing. Or fix them with a Cleaning "
            "script.")


def _marker_words(profile: ColumnProfile) -> str:
    """The missing markers, quoted and joined, as "N/A" or "N/A" and "-"."""
    return " and ".join(f'"{value}"' for value in profile.missing_markers)


def _marker_evidence(profile: ColumnProfile) -> str:
    """Why the missing markers are proposed."""
    if len(profile.missing_markers) == 1:
        which = "is the only value that keeps"
        looks = "it looks like a mark for missing"
        proposed = "it is proposed as a missing marker"
    else:
        which = "are the only values that keep"
        looks = "each looks like a mark for missing"
        proposed = "each is proposed as a missing marker"
    sample = sample_sentence(profile.column, profile.rows_checked, profile.rows)
    return (f"{sample} {_quoted(profile.missing_markers)} {which} {profile.column} from "
            f"reading as {TYPE_WORDS[profile.proposed_type]}, and {looks} (a word such as N/A "
            f"or none, or no letter or digit at all), so {proposed}: read as missing, like "
            "NULL and empty.").lstrip()


def _unit_key_evidence(profile: ColumnProfile) -> str:
    """Why the identifier is offered as the Unit key."""
    return (f"{_identifier_sentence(profile)} An identifier is kept out of the Predictors once "
            f"type:{profile.column} is accepted. It is offered as the Unit key: the identifier "
            "that names the same Unit, such as an order or a person, in every dataset that "
            "tracks it.")


def _grouping_evidence(profile: ColumnProfile) -> str:
    """Why the categorical column is offered as a Grouping column."""
    rows_each = profile.values / max(profile.distinct, 1)
    return (f"It has {_distinct_words(profile)}, over {MANY_LEVELS} levels, about "
            f"{number_text(round(rows_each))} values each. As a Grouping column each level "
            "makes one Segment, analysed apart from the rest, and the Split balances its three "
            "parts by it, unless split.strata in the Run file names other columns. This is a "
            "Decision of its own: "
            f"top_levels:{profile.column} decides how models use the column.")


def _top_levels_evidence(profile: ColumnProfile) -> str:
    """Why the top levels are kept for models and the rest grouped, and what it costs."""
    held = sum(profile.top_levels.values())
    counted = "of its values"
    if not profile.distinct_is_exact:
        counted = f"of its values, counting the first {number_text(DISTINCT_CAP)} levels seen"
    evidence = (f"For models, its {len(profile.top_levels)} most common levels, which hold "
                f"{percent_text(held / profile.values, round_down=True)} {counted}, are kept, "
                "and every other level "
                'is grouped as "other", holding the rest. This is a Decision of its own, '
                f"apart from grouping:{profile.column}.")
    if held * 2 < profile.values:
        evidence += (' Here "other" would hold most of the values: reject this to keep every '
                     "level, or change it to the levels you want kept.")
    return evidence
