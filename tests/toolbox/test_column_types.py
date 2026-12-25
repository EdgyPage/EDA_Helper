"""Types inferred from strings, `eda_helper/column_types.py`: the Toolbox's own string pass
proposes each column's type from chunks of Raw data strings, holding only counts, a capped set
of distinct values and examples, and checks each different value once, or a column of too many
on a sample. Every test makes its own synthetic chunks, but one that reads the example's."""

from __future__ import annotations

import functools
import json
from collections.abc import Callable
from dataclasses import FrozenInstanceError, asdict
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import scaling
from eda_helper import column_types
from eda_helper.column_types import ColumnProfile
from eda_helper.example import write_example_raw_data
from eda_helper.read import raw_chunks
from eda_helper.records import Proposal


def chunks_of(columns: dict[str, list[str | None]], size: int = 1000) -> list[pd.DataFrame]:
    """The columns as Raw data arrives: chunks of `size` rows, every value a string."""
    table = pd.DataFrame(columns, dtype=object)
    return [table.iloc[start:start + size] for start in range(0, len(table), size)]


def profile_of(values: list[str | None], column: str = "x", size: int = 1000) -> ColumnProfile:
    """The one column's profile, read in chunks of `size` rows."""
    [profile] = column_types.column_profiles(chunks_of({column: values}, size))
    return profile


def proposals_of(profile: ColumnProfile) -> dict[str, Proposal]:
    """Every Proposal made for the one column, by id."""
    proposals = (column_types.type_proposals([profile])
                 + column_types.role_proposals([profile]))
    return {proposal.id: proposal for proposal in proposals}


def strings(numbers: np.ndarray, pattern: str) -> list[str]:
    """Each number written by `pattern`, such as "{:.2f}"."""
    return [pattern.format(number) for number in numbers]


def dates(start: str, days: int, pattern: str) -> list[str]:
    """`days` days from `start`, each written by the strftime `pattern`."""
    return list(pd.date_range(start, periods=days, freq="D").strftime(pattern))


RNG = np.random.default_rng(3)
WORDS = ("customer", "called", "about", "late", "delivery", "wrong", "box", "refund", "asked",
         "again", "driver", "door", "parcel", "missing", "item")


def sentences(count: int) -> list[str]:
    """Written notes, each a different sentence."""
    return [" ".join(RNG.choice(WORDS, 6)) + f" on order {number}" for number in range(count)]


# Strings that show each of the nine types, and the change each is proposed with.
NINE_TYPES = [
    (strings(RNG.integers(-50, 500, 3000), "{}"), {"type": "integer"}),
    (strings(RNG.normal(100, 20, 3000), "{:.2f}"), {"type": "numeric"}),
    (list(RNG.choice(["yes", "no", "Yes", "NO", "Y", "n"], 3000)), {"type": "boolean"}),
    (dates("2024-01-01", 700, "%Y-%m-%d"), {"type": "date", "format": "%Y-%m-%d"}),
    (dates("2024-01-01", 700, "%Y-%m-%d 10:%M:%S"),
     {"type": "timestamp", "format": "ISO8601"}),
    (list(RNG.choice(["north", "south", "east"], 3000)), {"type": "categorical"}),
    (list(RNG.choice(["High", "Low", "Medium"], 3000)),
     {"type": "ordinal", "order": ["Low", "Medium", "High"]}),
    ([f"ORD-{number:06d}" for number in RNG.permutation(3000)], {"type": "identifier"}),
    (sentences(3000), {"type": "free text"}),
]


@pytest.mark.parametrize(("values", "change"), NINE_TYPES,
                         ids=[change["type"] for _, change in NINE_TYPES])
def test_each_of_the_nine_types_is_proposed_from_strings_that_show_it(
        values: list[str], change: dict[str, object]) -> None:
    profile = profile_of(values)
    assert profile.change == change
    assert profile.proposed_type == change["type"]
    assert profile.failed == 0
    proposal = proposals_of(profile)["type:x"]
    assert proposal.change == change
    assert proposal.step == "type_proposals"
    assert proposal.columns == ["x"]
    assert proposal.warn == []


@pytest.mark.parametrize(("values", "proposed_type"), [
    (["7"] * 500, "integer"),
    (["north"] * 500 + [None] * 20, "categorical"),
    (["2024-03-01"] * 500, "date"),
])
def test_a_constant_column_is_flagged_whatever_its_type(values: list[str | None],
                                                        proposed_type: str) -> None:
    profile = profile_of(values)
    assert profile.proposed_type == proposed_type
    assert profile.is_constant
    assert "Every value is the same" in proposals_of(profile)["type:x"].evidence
    assert not profile_of(["7"] * 499 + ["8"]).is_constant


def test_currency_and_percentages_are_read_as_numbers_once_stripped_when_every_value_fits(
        ) -> None:
    money = strings(RNG.normal(2000, 600, 3000), "${:,.2f}")
    assert profile_of(money).change == {"type": "numeric", "strip": ["$", ","]}
    shares = strings(RNG.uniform(0, 100, 3000), "{:.1f}%")
    assert profile_of(shares).change == {"type": "numeric", "strip": ["%"]}
    one_misfit = profile_of([*money[:-1], "about $5"])
    assert one_misfit.proposed_type != "numeric"
    assert one_misfit.closest_change == {"type": "numeric", "strip": ["$", ","]}


@pytest.mark.parametrize(("values", "proposed_type", "marker"), [
    (strings(RNG.integers(0, 40, 2000), "{}") + ["N/A"] * 300, "integer", "N/A"),
    (dates("2024-01-01", 600, "%Y-%m-%d") + ["-"] * 30, "date", "-"),
])
def test_a_value_that_alone_keeps_a_column_from_parsing_is_proposed_as_its_missing_marker(
        values: list[str], proposed_type: str, marker: str) -> None:
    profile = profile_of(values)
    assert profile.proposed_type == proposed_type
    assert profile.missing_markers == {marker: values.count(marker)}
    assert profile.failed == 0
    proposal = proposals_of(profile)["missing:x"]
    assert proposal.change == {"missing": [marker]}
    assert proposal.columns == ["x"]
    assert f'"{marker}"' in proposal.evidence
    # In a text column nothing keeps it from parsing, so no marker is proposed.
    text = profile_of(list(RNG.choice(["north", "south"], 500)) + ["N/A"] * 50)
    assert text.missing_markers == {}
    assert "missing:x" not in proposals_of(text)


def test_a_type_is_proposed_at_99_percent_with_every_failure_listed() -> None:
    numbers = strings(RNG.integers(0, 100, 990), "{}.5")
    junk = [f"{number}kg" for number in range(15)]
    at_99 = profile_of([*numbers, *junk[:10]])
    assert at_99.proposed_type == "numeric"
    assert at_99.parsed == 990
    assert at_99.failed == 10
    assert at_99.failures == dict.fromkeys(junk[:10], 1)
    evidence = proposals_of(at_99)["type:x"].evidence
    # A share has one decimal place, including when it is a whole percentage.
    assert "99.0% of its 1,000 values" in evidence
    assert '"0kg" (1)' in evidence
    more_numbers = strings(RNG.integers(0, 100, 2000), "{}.5")
    over_ten = profile_of([*more_numbers, *junk, *junk[:2]])
    assert over_ten.failed == 17
    assert len(over_ten.failures) == 10
    assert over_ten.failures["0kg"] == 2


def test_a_profile_is_frozen_once_made() -> None:
    profile = profile_of(strings(RNG.integers(0, 100, 50), "{}.5"))
    with pytest.raises(FrozenInstanceError):
        profile.rows = 0


def test_a_column_that_parses_at_98_9_percent_gets_no_proposal_of_that_type() -> None:
    values = strings(RNG.integers(0, 100, 989), "{}.5") + [f"{n}kg" for n in range(11)]
    profile = profile_of(values)
    assert profile.proposed_type != "numeric"
    assert profile.closest_change == {"type": "numeric"}
    assert profile.closest_parsed == 989
    proposal = proposals_of(profile)["type:x"]
    assert proposal.change["type"] != "numeric"
    [warning] = proposal.warn
    # 98.9%, never rounded up to the 99% it falls short of.
    assert "98.9%" in warning
    assert "99%" in warning
    assert '"0kg" (1)' in warning
    assert len(profile.closest_failures) == 10
    assert not profile.is_identifier
    assert not profile.is_grouping_candidate


def test_a_column_whose_type_changes_across_chunks_is_read_whole() -> None:
    values = strings(RNG.integers(0, 100, 1000), "{}") + strings(RNG.normal(size=1000),
                                                                  "{:.3f}")
    assert profile_of(values, size=1000).change == {"type": "numeric"}
    # Day first shows only in the second chunk: the first alone reads both ways.
    days = dates("2024-01-01", 12, "%d/%m/%Y") * 50 + dates("2024-01-13", 600, "%d/%m/%Y")
    assert profile_of(days, size=600).change == {"type": "date", "format": "%d/%m/%Y"}


def test_each_date_format_found_is_listed_with_its_count() -> None:
    values = dates("2024-01-01", 995, "%Y-%m-%d") + dates("2026-01-01", 5, "%Y/%m/%d")
    profile = profile_of(values)
    assert profile.change == {"type": "date", "format": "%Y-%m-%d"}
    assert profile.formats == {"%Y-%m-%d": 995, "%Y/%m/%d": 5}
    assert profile.failed == 5
    assert "2026/01/01" in profile.failures
    assert "%Y/%m/%d (5)" in proposals_of(profile)["type:x"].evidence


def test_a_day_or_month_ambiguity_is_always_left_to_the_users_decision() -> None:
    ambiguous = dates("2024-01-01", 12, "%d/%m/%Y") * 100
    profile = profile_of(ambiguous)
    assert profile.is_day_or_month_ambiguous
    assert profile.change == {"type": "date", "format_choices": ["%d/%m/%Y", "%m/%d/%Y"]}
    [warning] = proposals_of(profile)["type:x"].warn
    assert "day first" in warning
    assert "month first" in warning
    # The example shown reads as two different dates; 01/01/2024 wouldn't show the problem.
    assert '"02/01/2024"' in warning
    month_first = profile_of(dates("2024-01-01", 400, "%m/%d/%Y"))
    assert not month_first.is_day_or_month_ambiguous
    assert month_first.change == {"type": "date", "format": "%m/%d/%Y"}


def test_timestamps_are_kept_as_written_unless_their_time_zones_are_mixed() -> None:
    one_zone = dates("2024-01-01", 500, "%Y-%m-%dT08:30:00Z")
    kept = profile_of(one_zone)
    assert kept.change == {"type": "timestamp", "format": "ISO8601"}
    assert kept.time_zones == {"Z": 500}
    assert proposals_of(kept)["type:x"].warn == []
    mixed = profile_of(one_zone + dates("2024-06-01", 300, "%Y-%m-%d 08:30:00+05:00"))
    assert mixed.proposed_type == "timestamp"
    assert mixed.time_zones == {"Z": 500, "+05:00": 300}
    [warning] = proposals_of(mixed)["type:x"].warn
    assert "time zones" in warning
    assert "+05:00 (300)" in warning


@pytest.mark.parametrize(("levels", "order"), [
    (["3 - High", "1 - Low", "2 - Medium"], ["1 - Low", "2 - Medium", "3 - High"]),
    (["High", "Low", "Medium"], ["Low", "Medium", "High"]),
    (["L", "XL", "S", "M"], ["S", "M", "L", "XL"]),
    (["Agree", "Strongly disagree", "Neutral", "Disagree", "Strongly agree"],
     ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]),
])
def test_an_ordinal_order_is_proposed_from_the_values_where_they_show_it(
        levels: list[str], order: list[str]) -> None:
    profile = profile_of(list(np.tile(levels, 200)))
    assert profile.change == {"type": "ordinal", "order": order}


def test_an_order_the_values_dont_show_is_left_for_the_user_never_alphabetical() -> None:
    profile = profile_of(list(np.tile(["red", "green", "blue"], 200)))
    assert profile.change == {"type": "categorical"}
    assert "order" not in proposals_of(profile)["type:x"].change


def test_a_categorical_column_over_50_levels_is_a_grouping_column_candidate() -> None:
    sites = [f"site {letter}{number}" for letter in "ab" for number in range(30)]
    weights = np.linspace(3, 1, len(sites))
    values = list(RNG.choice(sites, 6000, p=weights / weights.sum()))
    profile = profile_of(values)
    assert profile.proposed_type == "categorical"
    assert profile.is_grouping_candidate
    proposals = proposals_of(profile)
    assert proposals["grouping:x"].change == {"grouping_column_candidate": True}
    assert proposals["grouping:x"].step == "column_proposals"
    assert "the Split tries to balance its three parts by x" in proposals["grouping:x"].evidence
    top = proposals["top_levels:x"].change
    assert top["other"] == "other"
    assert top["top_levels"] == list(profile.top_levels)[:20]
    assert len(top["top_levels"]) == 20
    assert '"other" would hold most of the values' in proposals["top_levels:x"].evidence
    fifty = profile_of(list(RNG.choice(sites[:50], 6000)))
    assert not fifty.is_grouping_candidate
    assert "grouping:x" not in proposals_of(fifty)


@pytest.mark.parametrize(("column", "values"), [
    ("unit_id", [f"U{number:04d}" for number in RNG.integers(0, 200, 3000)]),
    ("OrderId", strings(RNG.integers(0, 90, 3000), "{}")),
    ("order_number", strings(RNG.permutation(3000) + 100000, "{}")),
    ("code", [f"K{number:05d}X" for number in RNG.permutation(3000)]),
])
def test_an_identifier_is_kept_out_of_the_predictors_and_offered_as_a_unit_key(
        column: str, values: list[str]) -> None:
    profile = profile_of(values, column=column)
    assert profile.proposed_type == "identifier"
    assert profile.is_identifier
    proposals = proposals_of(profile)
    assert proposals[f"type:{column}"].change == {"type": "identifier"}
    assert proposals[f"unit_key:{column}"].change == {"unit_key": column}
    assert "Predictors" in proposals[f"unit_key:{column}"].evidence


@pytest.mark.parametrize("column", ["paid", "valid", "PAID", "idea"])
def test_a_name_that_only_contains_id_doesnt_make_an_identifier(column: str) -> None:
    assert not column_types.is_identifier(column, distinct_share=0.1, values=3000)
    assert column_types.is_identifier("customer_id", distinct_share=0.1, values=3000)
    assert column_types.is_identifier("x", distinct_share=0.99, values=3000)


def test_a_number_written_with_a_leading_zero_is_a_code_not_a_number() -> None:
    codes = [f"{number:05d}" for number in RNG.integers(0, 40, 2000)]
    assert profile_of(codes).proposed_type == "categorical"


def test_nothing_is_dropped_silently() -> None:
    values = (strings(RNG.integers(0, 100, 2000), "{}.25") + ["N/A"] * 10 + ["NULL"] * 7
              + ["", "  "] * 5 + [None] * 3 + ["12,5kg"] * 4)
    profile = profile_of(values, size=700)
    assert profile.rows == len(values)
    assert profile.missing == 7 + 10 + 3
    assert profile.missing_markers == {}
    accounted = (profile.missing + sum(profile.missing_markers.values()) + profile.parsed
                 + profile.failed)
    assert accounted == profile.rows
    assert profile.proposed_type == "numeric"
    assert profile.failures == {"N/A": 10, "12,5kg": 4}


def test_a_column_with_every_value_missing_says_so_and_proposes_no_marker() -> None:
    profile = profile_of(["NULL", "", None] * 100)
    assert profile.missing == 300
    assert profile.values == 0
    assert profile.is_constant
    proposals = proposals_of(profile)
    assert list(proposals) == ["type:x"]
    assert proposals["type:x"].evidence.startswith("Every value is missing (300 of 300 rows")


def test_proposal_ids_are_stable_from_run_to_run() -> None:
    columns = {"amount": strings(RNG.integers(0, 50, 1200), "{}") + ["N/A"] * 50,
               "site": list(RNG.choice(["north", "south"], 1250))}
    ids = []
    for _ in range(2):
        profiles = column_types.column_profiles(chunks_of(columns, 400))
        ids.append([proposal.id for proposal in column_types.type_proposals(profiles)])
    assert ids[0] == ids[1] == ["type:amount", "missing:amount", "type:site"]


def test_the_profile_doesnt_grow_with_the_row_count_past_its_caps() -> None:
    sizes = []
    for rows in (20_000, 200_000):
        columns = {"note": [f"N{number:07d}" for number in range(rows)],
                   "amount": [f"{number}.5kg" for number in range(rows)]}
        profiles = column_types.column_profiles(chunks_of(columns, 10_000))
        sizes.append(len(json.dumps([asdict(profile) for profile in profiles])))
        assert len(profiles[0].top_levels) <= 20
        assert len(profiles[1].failures) <= 10
    assert sizes[1] < sizes[0] * 1.05


def test_the_profile_is_data_prepares_column_cards_and_the_types_form_read() -> None:
    profile = profile_of(strings(RNG.integers(0, 9, 600), "{}") + ["NULL"] * 4)
    record = json.loads(json.dumps(asdict(profile)))
    assert record["column"] == "x"
    assert record["distinct"] == 9
    assert record["distinct_is_exact"]
    assert len(record["examples"]) == 5
    assert sum(record["top_levels"].values()) == 600


def test_one_distinct_value_is_said_in_the_singular() -> None:
    """The beginner reader's stop on prepare's Report (build 44): "with 1 distinct values"."""
    evidence = proposals_of(profile_of(["north"] * 300, column="site"))["type:site"].evidence
    assert "1 distinct values" not in evidence
    assert "1 distinct value in 300" in evidence


def test_the_identifier_name_patterns_are_read_in_their_stated_case() -> None:
    for pattern, in_any_case in column_types.IDENTIFIER_NAME_PATTERNS:
        assert isinstance(pattern, str)
        assert isinstance(in_any_case, bool)
    assert column_types.is_identifier("Order ID", 0.0, 0)
    assert not column_types.is_identifier("ordersid", 0.0, 0)


# --- Each different value checked once; too many checked on a sample --------------------------


def values_checked(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """How many different values each run of the number checks is given, as the pass goes."""
    sizes = []
    number_readings = column_types._number_readings

    def counted(tally: object, values: pd.Series, counts: pd.Series) -> object:
        sizes.append(len(values))
        return number_readings(tally, values, counts)

    monkeypatch.setattr(column_types, "_number_readings", counted)
    return sizes


def test_each_different_value_is_checked_once_however_many_rows_and_chunks_hold_it(
        monkeypatch: pytest.MonkeyPatch) -> None:
    sizes = values_checked(monkeypatch)
    levels = [f"supplier-{number:04d}" for number in range(300)]
    values = list(RNG.choice(levels, 30_000)) + ["N/A"] * 40 + [None, "", " NULL "] * 20
    profile = profile_of(values, size=1_000)
    # 30 chunks of 1,000 rows, each holding nearly every level, and 301 values checked.
    assert sum(sizes) == 301
    assert profile.rows == profile.rows_checked == len(values)
    assert profile.missing == 60
    assert profile.values == 30_040


def test_the_values_held_are_checked_no_more_at_once_than_a_chunk_holds(
        monkeypatch: pytest.MonkeyPatch) -> None:
    sizes = values_checked(monkeypatch)
    # 6,000 different values in chunks of 1,000 rows: checking them holds what checking one
    # chunk would, whatever the rows, so the memory the pass takes stays flat as they grow.
    profile_of([f"ORD-{number:05d}" for number in range(6_000)], size=1_000)
    assert sum(sizes) == 6_000
    assert max(sizes) <= 1_000


# Columns with something for each check to find: markers, values that don't read, NULL and
# empty values, formats found only in later chunks, time zones, and many levels.
MESSY_COLUMNS = [
    strings(RNG.integers(0, 40, 4_000), "{}") + ["N/A"] * 50 + [None, "", "  "] * 30,
    strings(RNG.normal(2000, 600, 4_000), "${:,.2f}") + ["about $5", "n.a."] * 3,
    dates("2024-01-01", 12, "%d/%m/%Y") * 200 + dates("2024-01-13", 900, "%d/%m/%Y"),
    dates("2024-01-01", 900, "%Y-%m-%dT08:30:00+05:00") + dates("2024-01-01", 900,
                                                                "%Y-%m-%dT08:30:00Z"),
    [f"site {number}" for number in RNG.integers(0, 120, 4_000)] + ["-"] * 9,
    strings(RNG.integers(0, 100, 3_956), "{}.5") + [f"{number}kg" for number in range(44)],
]


@pytest.mark.parametrize("values", [values for values, _ in NINE_TYPES] + MESSY_COLUMNS)
def test_checking_each_value_once_proposes_what_checking_each_chunk_s_values_does(
        values: list[str | None], monkeypatch: pytest.MonkeyPatch) -> None:
    once = profile_of(values, size=700)
    # Holding no levels, the pass checks each chunk's values as the chunk comes: the way it
    # read every column before it counted each value first.
    monkeypatch.setattr(column_types, "MOST_LEVELS_HELD", 0)
    each_chunk = profile_of(values, size=700)
    assert asdict(once) == asdict(each_chunk)
    assert proposals_of(once) == proposals_of(each_chunk)


def test_every_type_proposal_on_the_example_is_what_checking_each_chunk_s_values_gives(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (orders, *_) = write_example_raw_data(tmp_path)

    def proposals() -> list[Proposal]:
        chunks = [chunk for _, chunk in raw_chunks([orders])]
        profiles = column_types.column_profiles(chunks)
        return column_types.type_proposals(profiles) + column_types.role_proposals(profiles)

    once = proposals()
    monkeypatch.setattr(column_types, "MOST_LEVELS_HELD", 0)
    assert once == proposals()


def small_sample(monkeypatch: pytest.MonkeyPatch) -> None:
    """A column with more than 500 different values is checked on its first rows holding
    2,000 values, so a test of the sample stays small."""
    monkeypatch.setattr(column_types, "MOST_LEVELS_HELD", 500)
    monkeypatch.setattr(column_types, "SAMPLE_VALUES", 2_000)


def test_a_column_of_too_many_different_values_is_checked_on_its_first_rows(
        monkeypatch: pytest.MonkeyPatch) -> None:
    small_sample(monkeypatch)
    numbers = strings(RNG.normal(100, 20, 6_000), "{:.2f}")
    # Values that don't read come only after the sample, and some rows have no value.
    values = [None] * 300 + numbers[:2_000] + ["", None] * 50 + numbers[2_000:] + ["kg"] * 9
    profile = profile_of(values, size=1_000)
    assert profile.rows == len(values)
    assert profile.rows_checked == 2_300
    assert profile.missing == 300
    assert profile.values == profile.parsed == 2_000
    assert profile.failed == 0
    assert profile.change == {"type": "numeric"}
    evidence = proposals_of(profile)["type:x"].evidence
    assert evidence.startswith(
        "x has more than 500 distinct values, too many to check one by one, so only its "
        "first 2,300 of 6,409 rows were checked: the rows up to its 2,000th value present, the "
        "top of the data rather than a random sample. The counts that follow are of those "
        "rows; a value in a later row that doesn't read as the type accepted becomes missing, "
        "and the Lineage records how many.")
    assert "100.0% of its 2,000 values (300 of 2,300 rows NULL or empty aside)" in evidence
    assert column_types.sampled_columns_sentence(["x"]) == (
        "x has more than 500 distinct values, so only its first rows were checked, the rows "
        "up to its 2,000th value present, the top of the data rather than a random sample, and "
        "its line in this form describes those rows.")
    assert column_types.sampled_columns_sentence(["x", "y"]).startswith(
        "x and y each have more than 500 distinct values, so only the first rows of each were "
        "checked")


def test_a_category_and_missing_markers_read_from_the_first_rows_say_so(
        monkeypatch: pytest.MonkeyPatch) -> None:
    small_sample(monkeypatch)
    codes = profile_of([f"K{code:04d}" for code in RNG.integers(0, 900, 6_000)], size=1_000)
    numbers = strings(RNG.normal(100, 20, 6_000), "{:.2f}")
    weights = profile_of(numbers[:1_980] + ["N/A"] * 20 + numbers, size=1_000)
    assert (codes.proposed_type, weights.missing_markers) == ("categorical", {"N/A": 20})
    for profile, ids in ((codes, ["type:x"]), (weights, ["type:x", "missing:x"])):
        assert profile.rows_checked < profile.rows
        sample = column_types.sample_sentence("x", profile.rows_checked, profile.rows)
        proposals = proposals_of(profile)
        for proposal_id in ids:
            assert proposals[proposal_id].evidence.startswith(sample)


def test_a_column_checked_on_every_row_says_nothing_of_a_sample(
        monkeypatch: pytest.MonkeyPatch) -> None:
    small_sample(monkeypatch)
    profile = profile_of(strings(RNG.normal(100, 20, 1_900), "{:.2f}"))
    assert profile.rows_checked == profile.rows == 1_900
    assert "sample" not in proposals_of(profile)["type:x"].evidence
    assert column_types.sample_sentence("x", 1_900, 1_900) == ""


def test_the_sample_ends_at_the_same_row_whatever_the_chunks_size(
        monkeypatch: pytest.MonkeyPatch) -> None:
    small_sample(monkeypatch)
    values = strings(RNG.normal(100, 20, 5_000), "{:.3f}")
    for row in range(0, 5_000, 7):
        values[row] = None
    values[2_100] = "N/A"
    profiles = [profile_of(values, size=size) for size in (300, 1_700, 5_000)]
    for profile in profiles[1:]:
        assert profile.rows_checked == profiles[0].rows_checked
        assert profile.missing == profiles[0].missing
        assert profile.parsed == profiles[0].parsed
        assert profile.failures == profiles[0].failures
        assert profile.examples == profiles[0].examples


def test_a_column_with_no_value_in_its_first_rows_is_checked_on_its_first_values(
        monkeypatch: pytest.MonkeyPatch) -> None:
    """A column added part way through the data, missing before it, is still read from
    2,000 of its values, not from 2,000 rows of none."""
    small_sample(monkeypatch)
    values = [None] * 4_000 + strings(RNG.normal(100, 20, 3_000), "{:.2f}")
    profile = profile_of(values, size=1_000)
    assert profile.rows_checked == 6_000
    assert profile.values == 2_000
    assert profile.change == {"type": "numeric"}


def test_a_column_that_passes_the_levels_held_after_its_sample_is_read_from_the_sample(
        monkeypatch: pytest.MonkeyPatch) -> None:
    small_sample(monkeypatch)
    few = list(RNG.choice([f"supplier-{number:03d}" for number in range(100)], 4_000))
    values = few + [f"new-{number:05d}" for number in range(3_000)]
    profile = profile_of(values, size=1_000)
    first = profile_of(values[:2_000], size=1_000)
    assert asdict(profile) == {**asdict(first), "rows": len(values)}
    assert profile.rows_checked == 2_000


@pytest.mark.parametrize(("column", "values"), [
    ("order_id", [f"ORD-{number:07d}" for number in RNG.permutation(60_000)]),
    ("reference", strings(RNG.permutation(60_000) + 1_000_000, "{}")),
    ("customer_id", [f"C{number:05d}" for number in RNG.integers(0, 40_000, 60_000)]),
])
def test_an_identifier_s_type_proposal_is_the_same_from_its_sample_as_from_every_row(
        column: str, values: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(column_types, "SAMPLE_VALUES", 20_000)
    sampled = profile_of(values, column=column, size=5_000)
    assert sampled.rows_checked == 20_000
    monkeypatch.setattr(column_types, "SAMPLE_VALUES", len(values))
    every_row = profile_of(values, column=column, size=5_000)
    assert every_row.rows_checked == len(values)
    assert sampled.change == {"type": "identifier"}
    assert proposals_of(sampled) == proposals_of(every_row)


LOCATION_RNG = np.random.default_rng(41)
LATITUDES = strings(LOCATION_RNG.uniform(-60, 70, 1000), "{:.5f}")
LONGITUDES = strings(LOCATION_RNG.uniform(-170, 170, 1000), "{:.5f}")


@pytest.mark.parametrize(("column", "values", "proposed_type"), [
    ("lat", LATITUDES, "latitude"),
    ("latitude", LATITUDES, "latitude"),
    ("store_lat", LATITUDES, "latitude"),
    ("lon", LONGITUDES, "longitude"),
    ("lng", LONGITUDES, "longitude"),
    ("long", LONGITUDES, "longitude"),
    ("store_lon", LONGITUDES, "longitude"),
])
def test_a_latitude_or_longitude_is_proposed_by_its_name_and_range(
        column: str, values: list[str], proposed_type: str) -> None:
    profile = profile_of(values, column)
    assert profile.proposed_type == proposed_type
    assert profile.change == {"type": proposed_type}
    assert profile.failed == 0
    proposal = proposals_of(profile)[f"type:{column}"]
    assert proposal.change == {"type": proposed_type}
    assert proposed_type in proposal.evidence


@pytest.mark.parametrize(("column", "values"), [
    # A coordinate's name, but most values past its range: a plain number.
    ("lat", strings(LOCATION_RNG.uniform(100, 300, 1000), "{:.5f}")),
    ("lon", strings(LOCATION_RNG.uniform(200, 900, 1000), "{:.5f}")),
    # A coordinate's range, but not its name.
    ("price", LATITUDES),
    ("lateness", LATITUDES),
])
def test_a_number_without_both_a_coordinate_s_name_and_range_stays_a_number(
        column: str, values: list[str]) -> None:
    assert profile_of(values, column).proposed_type == "numeric"


def test_a_coordinate_past_90_or_180_is_counted_as_failed() -> None:
    past_90 = ["91.1", "-92.2", "93.3", "94.4", "-95.5"]
    latitude = profile_of([*LATITUDES[:995], *past_90], "lat")
    assert latitude.proposed_type == "latitude"
    assert latitude.failed == 5
    assert latitude.failures == dict.fromkeys(past_90, 1)
    past_180 = ["181.1", "-182.2", "183.3"]
    longitude = profile_of([*LONGITUDES[:997], *past_180], "lon")
    assert longitude.proposed_type == "longitude"
    assert longitude.failed == 3
    assert longitude.failures == dict.fromkeys(past_180, 1)


def test_a_place_at_0_0_is_proposed_as_a_missing_marker() -> None:
    columns = {"store_lat": [*LATITUDES[:970], *["0"] * 30],
               "store_lon": [*LONGITUDES[:970], *["0"] * 30]}
    profiles = column_types.column_profiles(chunks_of(columns))
    proposals = {proposal.id: proposal for proposal in column_types.type_proposals(profiles)
                 + column_types.role_proposals(profiles)}
    for profile, proposed_type in zip(profiles, ("latitude", "longitude"), strict=True):
        assert profile.proposed_type == proposed_type
        assert profile.missing_markers == {"0": 30}
        assert proposals[f"missing:{profile.column}"].change == {"missing": ["0"]}


def profiling_job_at(columns_at: Callable[[int], dict[str, list[str]]]
                     ) -> Callable[[int], Callable[[], object]]:
    """The scaling check's job maker: profiling the columns `columns_at` makes at a size, in
    chunks of 10,000 rows, the chunks made before the job is timed."""

    def job_at(size: int) -> Callable[[], object]:
        chunks = chunks_of(columns_at(size), 10_000)
        return functools.partial(column_types.column_profiles, chunks)

    return job_at


def columns_of_rows(rows: int) -> dict[str, list[str]]:
    """An identifier, a number of many different values, and a category of 3,000 levels,
    `rows` of each."""
    rng = np.random.default_rng(5)
    levels = [f"supplier-{number:04d}" for number in range(3_000)]
    return {"order_id": [f"ORD-{number:07d}" for number in range(rows)],
            "amount": strings(rng.lognormal(4, 1, rows), "{:.2f}"),
            "supplier": list(rng.choice(levels, rows))}


def columns_of_levels(levels: int) -> dict[str, list[str]]:
    """A category of `levels` levels over 500,000 rows."""
    rng = np.random.default_rng(5)
    names = [f"supplier-{number:05d}" for number in range(levels)]
    return {"supplier": list(rng.choice(names, scaling.ROWS[1]))}


@pytest.mark.scaling
@pytest.mark.slow
def test_profiling_takes_at_most_two_and_a_half_times_as_long_at_twice_the_rows() -> None:
    scaling.check_time_scales(profiling_job_at(columns_of_rows), scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_profiling_takes_at_most_two_and_a_half_times_as_long_at_twice_the_levels() -> None:
    scaling.check_time_scales(profiling_job_at(columns_of_levels), (3_000, 6_000))
