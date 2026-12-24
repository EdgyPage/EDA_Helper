"""The missingness profile, `eda_helper/missing_data.py`: the most common patterns of columns
missing together, with their row counts (`missing_patterns`), and, for each Predictor with 1%
of its rows missing or more, the Target's difference between the rows where it is missing and
the rows where it isn't, with a Unit-resampled interval at the run's level
(`missing_differences`), and the sentence that says it as a finding about the data
(`missing_difference_sentence`). prepare's and explore's steps call them, and `describe`
reuses the patterns. The fills a model may read: each worked out on the Training rows only
(`fitted_fill`), its indicator (`indicator_name`), its Lineage sentence
(`fill_lineage_sentence`), a model's n with its filled values (`filled_n_text`), and the
median fill explore proposes past 10% of the Training part (`fill_costs_of`,
`fill_proposal_of`). Every test makes its own synthetic columns.
"""

from __future__ import annotations

import functools
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import build_guide
import scaling
from eda_helper import intervals, missing_data
from eda_helper.refusals import Refused
from eda_helper.text import number_text
from eda_helper.wording import banned_phrases_in

ROOT = Path(__file__).resolve().parents[2]
GUIDE_ENTRY = ROOT / "docs" / "guide" / "missingness-and-the-target.md"
FILL_GUIDE_ENTRY = ROOT / "docs" / "guide" / "filling-missing-values.md"
SEED = 41
LEVEL = 0.95
# Resamples in the timed tests: enough to measure each resample's cost, few enough to run.
TIMED_RESAMPLES = 100


def pattern_rows(table: pd.DataFrame) -> list[tuple[str, int]]:
    """Each pattern of a patterns table as (its columns missing, its rows)."""
    return list(zip(table["columns missing"], table["rows"].astype(int), strict=True))


def missing_at(rows: int, positions: list[int] | np.ndarray) -> np.ndarray:
    """A mask of `rows` rows, true at `positions`."""
    mask = np.zeros(rows, dtype=bool)
    mask[np.asarray(positions, dtype=np.int64)] = True
    return mask


# --- The patterns of columns missing together -------------------------------------------------


def test_each_pattern_of_columns_missing_together_is_counted_most_common_first() -> None:
    rows = 40
    # a alone on 5 rows, a with b on 3, c alone on 2, b, c and d together on 1.
    a_missing = missing_at(rows, range(0, 8))
    b_missing = missing_at(rows, [5, 6, 7, 20])
    c_missing = missing_at(rows, [10, 11, 20])
    d_missing = missing_at(rows, [20])
    numbers = pd.Series(np.where(a_missing, np.nan, 1.5))
    words = pd.Series(np.where(b_missing, None, "x"), dtype=object)
    levels = pd.Series(pd.Categorical(np.where(c_missing, None, "north"),
                                      categories=["north", "south"]))
    dates = pd.Series(np.where(d_missing, np.datetime64("NaT", "D"),
                               np.datetime64("2025-01-01")).astype("datetime64[ns]"))
    table = missing_data.missing_patterns({"a": numbers, "b": words, "c": levels, "d": dates})
    assert list(table.columns) == ["columns missing", "rows"]
    assert pattern_rows(table) == [("a", 5), ("a, b", 3), ("c", 2), ("b, c, d", 1)]


def test_only_the_ten_most_common_patterns_are_kept() -> None:
    # Twelve columns, each missing alone on a different number of rows: 12 down to 1.
    rows = 200
    columns = {}
    start = 0
    for number in range(12):
        count = 12 - number
        columns[f"c{number:02d}"] = pd.Series(
            np.where(missing_at(rows, range(start, start + count)), np.nan, 0.0))
        start += count
    table = missing_data.missing_patterns(columns)
    assert pattern_rows(table) == [(f"c{number:02d}", 12 - number) for number in range(10)]


def test_the_rows_in_sets_past_the_ten_listed_are_counted_beside_them() -> None:
    # Twelve columns, each missing alone on 12 down to 1 rows: 78 rows miss a value, and the
    # ten sets listed hold 75 of them, so 3 sit in sets past the ten.
    rows = 200
    columns = {}
    start = 0
    for number in range(12):
        count = 12 - number
        columns[f"c{number:02d}"] = pd.Series(
            np.where(missing_at(rows, range(start, start + count)), np.nan, 0.0))
        start += count
    table = missing_data.missing_patterns(columns)
    assert missing_data.unlisted_rows_sentence(table, 78) == (
        "3 more rows miss values in rarer sets, past the 10 listed.")
    assert missing_data.unlisted_rows_sentence(table, 75) == ""


def test_data_with_nothing_missing_has_no_pattern() -> None:
    table = missing_data.missing_patterns({"a": pd.Series([1.0, 2.0]),
                                           "b": pd.Series(["x", "y"], dtype=object)})
    assert list(table.columns) == ["columns missing", "rows"]
    assert table.empty


# --- The Target where a Predictor is missing --------------------------------------------------


def number_data(rows: int = 20_000, seed: int = 5, gap: float = 3.0
                ) -> tuple[dict[str, pd.Series], np.ndarray]:
    """A number Target and a Predictor missing on 5% of rows, where the Target is `gap`
    higher; and each row its own Unit."""
    rng = np.random.default_rng(seed)
    missing = rng.random(rows) < 0.05
    target = rng.normal(50, 4, rows) + gap * missing
    predictor = np.where(missing, np.nan, rng.normal(10, 2, rows))
    columns = {"order_value": pd.Series(target), "distance_km": pd.Series(predictor)}
    return columns, np.arange(rows)


def yes_no_data(rows: int = 20_000, seed: int = 6) -> tuple[dict[str, pd.Series], np.ndarray]:
    """A yes/no Target, as the Clean dataset reads one (a category of False and True, some of
    it missing), late 30% of the time where a Predictor is missing and 20% where it isn't;
    and each row its own Unit."""
    rng = np.random.default_rng(seed)
    missing = rng.random(rows) < 0.05
    late = rng.random(rows) < np.where(missing, 0.30, 0.20)
    codes = late.astype(np.int64)
    codes[rng.random(rows) < 0.02] = -1
    target = pd.Series(pd.Categorical.from_codes(codes, categories=[False, True]))
    predictor = pd.Series(np.where(missing, np.nan, rng.normal(10, 2, rows)))
    return {"late": target, "price": predictor}, np.arange(rows)


def test_a_number_target_s_mean_difference_where_a_predictor_is_missing() -> None:
    columns, units = number_data()
    (found,) = missing_data.missing_differences(columns, "order_value", ["distance_km"], units,
                                                yes_no=False, seed=SEED, level=LEVEL)
    target = columns["order_value"].to_numpy()
    missing = columns["distance_km"].isna().to_numpy()
    assert (found.target, found.predictor) == ("order_value", "distance_km")
    assert found.measure == "mean difference"
    assert found.estimate == pytest.approx(target[missing].mean() - target[~missing].mean(),
                                           rel=1e-9)
    assert (found.rows_missing, found.rows_present) == (missing.sum(), (~missing).sum())
    low, high = found.interval
    assert low < found.estimate < high
    assert 0 <= found.p_value <= 1


def test_a_yes_no_target_s_difference_in_rate_is_in_points_its_missing_rows_left_out() -> None:
    columns, units = yes_no_data()
    (found,) = missing_data.missing_differences(columns, "late", ["price"], units, yes_no=True,
                                                seed=SEED, level=LEVEL)
    known = columns["late"].notna().to_numpy()
    late = columns["late"].to_numpy(dtype=object)[known].astype(bool)
    missing = columns["price"].isna().to_numpy()[known]
    assert found.measure == "difference in rate"
    # Points: the difference of the two rates, each a percentage.
    assert found.estimate == pytest.approx(
        100 * (late[missing].mean() - late[~missing].mean()), rel=1e-9)
    assert (found.rows_missing, found.rows_present) == (missing.sum(), (~missing).sum())
    low, high = found.interval
    assert low < found.estimate < high


def test_only_a_predictor_with_1_percent_of_its_rows_missing_or_more_is_measured() -> None:
    rows = 10_000
    rng = np.random.default_rng(8)
    columns = {"order_value": pd.Series(rng.normal(50, 4, rows))}
    for name, count in (("at_one_percent", 100), ("just_under", 99), ("none_missing", 0)):
        columns[name] = pd.Series(np.where(missing_at(rows, range(count)), np.nan, 1.0))
    found = missing_data.missing_differences(
        columns, "order_value", ["just_under", "at_one_percent", "none_missing"],
        np.arange(rows), yes_no=False, seed=SEED, level=LEVEL)
    assert [difference.predictor for difference in found] == ["at_one_percent"]


def test_the_interval_is_at_the_level_given() -> None:
    columns, units = number_data()

    def interval_at(level: float) -> tuple[float, float]:
        (found,) = missing_data.missing_differences(columns, "order_value", ["distance_km"],
                                                    units, yes_no=False, seed=SEED,
                                                    level=level)
        return found.interval

    narrow, wide = interval_at(0.80), interval_at(0.99)
    assert wide[1] - wide[0] > narrow[1] - narrow[0]


def test_the_interval_resamples_whole_units() -> None:
    # Rows come in Units of 50 that share their Target and their missingness: the interval
    # that resamples whole Units is far wider than one that treats each row as its own.
    rng = np.random.default_rng(9)
    unit_count, per_unit = 400, 50
    units = np.repeat(np.arange(unit_count), per_unit)
    unit_missing = rng.random(unit_count) < 0.2
    target = np.repeat(rng.normal(50, 4, unit_count), per_unit) + rng.normal(0, 0.1,
                                                                           len(units))
    predictor = np.where(np.repeat(unit_missing, per_unit), np.nan, 1.0)
    columns = {"order_value": pd.Series(target), "distance_km": pd.Series(predictor)}

    def width_with(given: np.ndarray) -> float:
        (found,) = missing_data.missing_differences(columns, "order_value", ["distance_km"],
                                                    given, yes_no=False, seed=SEED,
                                                    level=LEVEL)
        return found.interval[1] - found.interval[0]

    assert width_with(units) > 3 * width_with(np.arange(len(units)))


def test_the_same_seed_gives_the_same_interval() -> None:
    columns, units = number_data()
    first, second = (missing_data.missing_differences(columns, "order_value", ["distance_km"],
                                                      units, yes_no=False, seed=SEED,
                                                      level=LEVEL)[0].interval
                     for _ in range(2))
    assert first == second


# --- The sentence -----------------------------------------------------------------------------


def difference(**changes: object) -> missing_data.MissingDifference:
    """A finding of late's rate where price is missing, with `changes`."""
    fields = {"predictor": "price", "target": "late", "measure": "difference in rate",
              "estimate": 4.1, "interval": (2.8, 5.3), "p_value": 0.0004,
              "rows_missing": 1_200, "rows_present": 48_000}
    fields.update(changes)
    return missing_data.MissingDifference(**fields)


def test_a_yes_no_finding_says_how_much_more_often_in_points() -> None:
    sentence = missing_data.missing_difference_sentence(difference())
    assert sentence.startswith("Rows missing price are late 4.1 points more often (2.8 to 5.3)")


def test_a_yes_no_finding_the_other_way_says_less_often() -> None:
    sentence = missing_data.missing_difference_sentence(
        difference(estimate=-4.1, interval=(-5.3, -2.8)))
    assert sentence.startswith("Rows missing price are late 4.1 points less often (2.8 to 5.3)")


def test_an_interval_that_reaches_both_ways_says_which_way_each_end_goes() -> None:
    # 89's reader: "1.744 lower (-15.21 to 17.69)" beside the effect's "-17.69 to 15.21" read
    # as two intervals that disagree.
    lower = missing_data.missing_difference_sentence(
        difference(predictor="distance_km", target="order_value", measure="mean difference",
                   estimate=-1.744, interval=(-17.69, 15.21)))
    assert "1.744 lower (from 17.69 lower to 15.21 higher) than rows" in lower
    more = missing_data.missing_difference_sentence(difference(estimate=0.4, interval=(-1, 2)))
    assert "0.4 points more often (from 1 less to 2 more) than rows" in more


def test_a_number_finding_says_how_much_higher_or_lower_in_the_target_s_units() -> None:
    higher = missing_data.missing_difference_sentence(
        difference(predictor="distance_km", target="order_value", measure="mean difference",
                   estimate=12.3, interval=(8.1, 16.4)), units="dollars")
    assert higher.startswith("Rows missing distance_km")
    assert "order_value" in higher
    assert "12.3 dollars higher" in higher
    assert "(8.1 to 16.4)" in higher
    lower = missing_data.missing_difference_sentence(
        difference(predictor="distance_km", target="order_value", measure="mean difference",
                   estimate=-12.3, interval=(-16.4, -8.1)), units="dollars")
    assert "12.3 dollars lower" in lower


def test_each_sentence_is_a_finding_about_the_data_never_a_cause() -> None:
    for finding, units in ((difference(), ""),
                           (difference(estimate=-0.5, interval=(-2.0, 1.0)), ""),
                           (difference(target="order_value", measure="mean difference",
                                       estimate=12.3, interval=(8.1, 16.4)), "dollars")):
        sentence = missing_data.missing_difference_sentence(finding, units=units)
        assert banned_phrases_in(sentence, is_effects=False, inside_conditional=False) == []
        for word in ("because", "due to", "leads to", "results in", "makes"):
            assert word not in sentence.lower(), (word, sentence)


def test_the_sentence_writes_its_numbers_as_every_number_a_person_reads() -> None:
    sentence = missing_data.missing_difference_sentence(
        difference(estimate=12.34567, interval=(2.0004, 1234.6)))
    assert number_text(12.34567) in sentence
    assert f"({number_text(2.0004)} to {number_text(1234.6)})" in sentence


# --- Fills: a model's missing values given a value, worked out on the Training part only -----


def number_column(training: list[float], other: list[float]) -> tuple[pd.Series, np.ndarray]:
    """`price`, a number column of the Training rows `training` then the other parts' rows
    `other`, and the mask of its Training rows."""
    series = pd.Series([*training, *other], name="price", dtype="float64")
    return series, np.array([True] * len(training) + [False] * len(other))


# Training holds 1, 1, 2, 8 and 8.5 beside a missing value; the Validation and Confirmation
# rows, far larger, would move each fill if it read them.
TRAINING_PRICES = [1.0, 1.0, 2.0, 8.0, 8.5, np.nan]
OTHER_PRICES = [500.0, 500.0, 500.0, 900.0, np.nan]


@pytest.mark.parametrize(("how", "value"), [("mean", 4.1), ("median", 2.0), ("mode", 1.0)])
def test_a_number_fill_is_worked_out_on_the_training_rows_only(how: str, value: float) -> None:
    series, training = number_column(TRAINING_PRICES, OTHER_PRICES)
    measured = series.copy()
    fill = missing_data.fitted_fill(series, how, training)
    assert fill.column == "price"
    assert fill.how == how
    assert fill.value == pytest.approx(value)
    assert fill.indicator == "price_was_missing"
    pd.testing.assert_series_equal(series, measured)


def test_a_category_s_fill_is_missing_as_its_own_level() -> None:
    site = pd.Series(pd.Categorical(["north", None, "south", "north", None]), name="site")
    fill = missing_data.fitted_fill(site, "missing_level", np.array([True, True, True, False,
                                                                    False]))
    assert fill.how == "missing_level"
    assert fill.value == missing_data.MISSING_LEVEL


@pytest.mark.parametrize(("column", "how"), [("site", "median"), ("site", "mean"),
                                             ("site", "mode"), ("price", "missing_level")])
def test_a_fill_that_does_not_suit_its_column_is_refused_naming_the_column(column: str,
                                                                           how: str) -> None:
    columns = {"site": pd.Series(pd.Categorical(["north", None, "south"]), name="site"),
               "price": pd.Series([1.0, np.nan, 3.0], name="price")}
    with pytest.raises(Refused, match=column):
        missing_data.fitted_fill(columns[column], how, np.array([True, True, True]))


def test_the_indicator_is_named_for_the_column_it_marks() -> None:
    assert missing_data.indicator_name("price") == "price_was_missing"


@pytest.mark.parametrize(("how", "shown"), [("median", "12.4"), ("mode", "12.4"),
                                            ("mean", "12.5")])
def test_a_fill_s_lineage_sentence_names_its_value_its_rows_and_its_indicator(
        how: str, shown: str) -> None:
    series, training = number_column([10.0, 12.4, 12.4, 15.2, np.nan], [99.0])
    fill = missing_data.fitted_fill(series, how, training)
    sentence = missing_data.fill_lineage_sentence(fill, 34_100)
    assert sentence == (f"filled with the Training {how} {shown} where missing (34,100 rows); "
                        "price_was_missing marks them")
    assert banned_phrases_in(sentence, is_effects=False, inside_conditional=False) == []


def test_a_model_s_n_says_how_many_of_its_rows_hold_a_filled_value() -> None:
    assert missing_data.filled_n_text(196_400, 8_210) == (
        "n = 196,400 rows (8,210 with a filled value)")
    assert "filled" not in missing_data.filled_n_text(196_400, 0)


# The rows of the columns a fill's Proposal reads: the first TRAINING_ROWS are the Training
# part's rows that hold the Target, the rest the other parts'.
TRAINING_ROWS = 1_000
OTHER_ROWS = 500


def costly_columns(price_missing: int) -> tuple[dict[str, pd.Series], np.ndarray]:
    """Columns whose missing values cost Training rows, and the mask of those rows: `price`
    missing on its first `price_missing` rows; `weight` on 60 Training rows, 20 of them where
    price is missing too when `price_missing` is 120, and on every row of the other parts;
    `region`, a category, on 200 rows, which its own level keeps; `size` on none."""
    rows = TRAINING_ROWS + OTHER_ROWS
    price = np.ones(rows)
    price[:price_missing] = np.nan
    weight = np.ones(rows)
    weight[100:160] = np.nan
    weight[TRAINING_ROWS:] = np.nan
    region = np.zeros(rows, dtype=np.int8)
    region[200:400] = -1
    columns = {"price": pd.Series(price, name="price"),
               "weight": pd.Series(weight, name="weight"),
               "region": pd.Series(pd.Categorical.from_codes(region, ["east", "west"]),
                                   name="region"),
               "size": pd.Series(np.ones(rows), name="size")}
    return columns, np.arange(rows) < TRAINING_ROWS


PREDICTORS = ["size", "weight", "region", "price"]


def test_each_number_predictor_s_cost_is_the_training_rows_it_misses_most_first() -> None:
    columns, training = costly_columns(120)
    costs = missing_data.fill_costs_of(columns, PREDICTORS, training)
    assert list(zip(costs["predictor"], costs["rows"].astype(int), strict=True)) == [
        ("price", 120), ("weight", 60)]


def test_no_fill_is_proposed_while_complete_rows_drop_10_percent_of_training_or_less() -> None:
    # price and weight together miss 100 of the 1,000 Training rows: 10%, not more.
    columns, training = costly_columns(40)
    assert missing_data.fill_proposal_of(columns, "late", PREDICTORS, training,
                                         "table:fill-costs-late") is None


def test_past_10_percent_the_median_fill_is_proposed_ranked_by_the_rows_each_column_costs(
) -> None:
    # price and weight together miss 160 of the 1,000 Training rows: 16%.
    columns, training = costly_columns(120)
    proposal = missing_data.fill_proposal_of(columns, "late", PREDICTORS, training,
                                             "table:fill-costs-late")
    assert proposal is not None
    assert proposal.id == "fill:late"
    assert proposal.columns == ["price", "weight"]
    assert proposal.change == {"fills": {"price": "median", "weight": "median"}}
    assert proposal.artifact_ids == ["table:fill-costs-late"]
    evidence = proposal.evidence
    assert evidence.index("price") < evidence.index("weight")
    assert "median" in evidence
    assert "price_was_missing" in evidence and "weight_was_missing" in evidence
    assert banned_phrases_in(evidence, is_effects=False, inside_conditional=False) == []


# --- The Statistics guide entry ---------------------------------------------------------------


def test_the_guide_entry_explains_the_finding_and_why_little_s_test_is_left_out() -> None:
    text = GUIDE_ENTRY.read_text(encoding="utf-8")
    entry = build_guide.entry_of("missingness-and-the-target", text)
    assert entry.name == "missingness-and-the-target"
    assert "Little" in text
    assert "MCAR" in text


def test_the_guide_entry_on_fills_says_what_each_fill_puts_and_how_it_is_counted() -> None:
    text = FILL_GUIDE_ENTRY.read_text(encoding="utf-8")
    entry = build_guide.entry_of("filling-missing-values", text)
    assert entry.name == "filling-missing-values"
    for words in ("mean", "median", "mode", "own level", "Training", "_was_missing",
                  "with a filled value", "10%"):
        assert words in text, words


# --- Fills in the search ---------------------------------------------------------------


def search_fill_columns() -> tuple[dict[str, pd.Series], np.ndarray]:
    price, training = number_column(TRAINING_PRICES, OTHER_PRICES)
    sites = ["north", "south", None, "north", "north", "south",
             "south", "north", None, None, None]
    site = pd.Series(pd.Categorical(sites), name="site")
    return {"price": price, "site": site}, np.flatnonzero(training)


def test_the_search_offers_each_simple_fill_but_iterative_only_with_allowance() -> None:
    columns, training = search_fill_columns()
    columns["weight"] = pd.Series([1.0, 3.0, 1.0, np.nan, 6.0, 2.0, *([8.0] * 5)])
    predictors = list(columns)
    choices = missing_data.fill_choices(columns, predictors, training)
    affordable = missing_data.fill_choices(columns, predictors, training, allow_iterative=True)
    assert set(choices) == {"none", "mean", "median", "mode", "missing_level"}
    assert set(affordable) == {*choices, "iterative"}


@pytest.mark.parametrize(("choice", "column", "value"), [
    ("mean", "price", 4.1), ("median", "price", 2.0), ("mode", "price", 1.0),
    ("missing_level", "site", "(missing)"),
])
def test_a_search_fill_replays_its_training_value_and_marks_only_filled_rows(
        choice: str, column: str, value: float | str) -> None:
    columns, training = search_fill_columns()
    plan = missing_data.fitted_search_fill(columns, [column], choice, training)
    fill, = plan.fills
    expected = pytest.approx(value) if isinstance(value, float) else value
    assert fill.value == expected
    assert fill.indicator == f"{column}_was_missing"

    # The observed replay value can equal a fill, but only the missing row gets the mark.
    replay = pd.Series([value, None, value], name=column)
    if column == "site":
        replay = pd.Series(pd.Categorical(["south", None, "north"]), name=column)
    measured = replay.copy()
    result = plan.apply({column: replay})
    assert result.columns[column].iloc[1] == expected
    pd.testing.assert_series_equal(replay, measured)
    np.testing.assert_array_equal(result.indicators[fill.indicator], [0, 1, 0])
    np.testing.assert_array_equal(result.filled, [False, True, False])
    assert missing_data.filled_n_text(len(replay), int(result.filled.sum())) == (
        "n = 3 rows (1 with a filled value)")


def test_a_fill_is_kept_only_if_it_beats_dropping_rows_on_paired_validation() -> None:
    # The predictions are planted against a zero Target. The caller's maximum absolute error
    # judges both fits on their shared positions, even when extra predictions score very well.
    predictions = {
        "none": pd.Series({54: 4.0, 31: 6.0}),
        "mean": pd.Series({31: 5.0, 54: 3.0, 80: 100.0}),
        "median": pd.Series({31: 7.0, 54: 0.0, 80: 0.0, 90: 0.0}),
        "mode": pd.Series({31: 6.0, 54: 4.0, 80: 0.0}),
        "missing_level": pd.Series({80: 0.0}),
    }

    def worst_error(predicted: pd.Series) -> float:
        return float(predicted.abs().max())

    comparisons = missing_data.compare_fill_choices(list(predictions), predictions.__getitem__,
                                                    worst_error)
    by_choice = {trial.choice: trial for trial in comparisons}
    assert by_choice["mean"].kept
    assert (by_choice["mean"].paired_rows, by_choice["mean"].extra_rows) == (2, 1)
    assert not by_choice["median"].kept
    assert (by_choice["median"].paired_rows, by_choice["median"].extra_rows) == (2, 2)
    assert not by_choice["mode"].kept
    assert not by_choice["missing_level"].kept
    assert by_choice["missing_level"].paired_rows == 0


def iterative_columns(rows: int) -> dict[str, pd.Series]:
    weight = np.random.default_rng(SEED).uniform(1, 10, rows)
    price = 2 * weight + 3
    price[::5] = np.nan
    return {"price": pd.Series(price, name="price"),
            "weight": pd.Series(weight, name="weight")}


def test_an_iterative_fill_learns_from_training_and_replays_on_new_rows() -> None:
    columns = iterative_columns(318)
    training = np.arange(300)
    columns["price"].iloc[300:] = -100_000.0
    columns["weight"].iloc[300:] = 100_000.0
    plan = missing_data.fitted_search_fill(
        columns, list(columns), "iterative", training, seed=SEED)

    replay = {"price": pd.Series([np.nan, 19.0], name="price"),
              "weight": pd.Series([12.0, 3.0], name="weight")}
    result = plan.apply(replay)
    assert result.columns["price"].tolist() == pytest.approx([27.0, 19.0], abs=0.001)
    np.testing.assert_array_equal(result.indicators["price_was_missing"], [1, 0])
    np.testing.assert_array_equal(result.filled, [True, False])
    assert pd.isna(replay["price"].iloc[0])


@pytest.mark.slow
def test_the_iterative_training_fit_stops_at_the_two_hundred_thousand_row_sample() -> None:
    training = np.arange(200_100)
    columns = iterative_columns(len(training))
    plan = missing_data.fitted_search_fill(
        columns, list(columns), "iterative", training, seed=SEED)
    assert plan.training_rows == 200_000


# --- Scaling: time grows with the rows and the Predictors, memory holds one at a time --------


def pattern_columns(rows: int) -> dict[str, pd.Series]:
    """Eight columns of `rows` rows, each missing on a few percent of them, seeded."""
    rng = np.random.default_rng(11)
    return {f"c{number}": pd.Series(np.where(rng.random(rows) < 0.03 * (number + 1), np.nan,
                                             1.0))
            for number in range(8)}


class MadeOnReading(Mapping[str, pd.Series]):
    """A Target and `count` Predictors of `rows` rows, each Predictor made when it is read
    and held by nobody else, as the Clean dataset maps a column from its file."""

    def __init__(self, rows: int, count: int) -> None:
        self._rows = rows
        self._names = ["order_value", *[f"p{number:02d}" for number in range(count)]]
        self._target = pd.Series(np.random.default_rng(12).normal(50, 4, rows))

    def __getitem__(self, name: str) -> pd.Series:
        if name == "order_value":
            return self._target
        if name not in self._names:
            raise KeyError(name)
        rng = np.random.default_rng(int(name[1:]))
        return pd.Series(np.where(rng.random(self._rows) < 0.05, np.nan, 1.0))

    def __iter__(self) -> Iterator[str]:
        return iter(self._names)

    def __len__(self) -> int:
        return len(self._names)


def finding_job_at(rows_of: Callable[[int], int], count_of: Callable[[int], int]
                   ) -> Callable[[int], Callable[[], object]]:
    """The finding over `count_of(size)` Predictors of `rows_of(size)` rows, made before it
    is timed."""

    def job_at(size: int) -> Callable[[], object]:
        columns = MadeOnReading(rows_of(size), count_of(size))
        predictors = [name for name in columns if name != "order_value"]
        return functools.partial(missing_data.missing_differences, columns, "order_value",
                                 predictors, np.arange(rows_of(size)), yes_no=False,
                                 seed=SEED, level=LEVEL)

    return job_at


@pytest.fixture
def fewer_resamples(monkeypatch: pytest.MonkeyPatch) -> None:
    """The bootstraps at TIMED_RESAMPLES resamples: each costs the same, so the time still
    grows as the rows and the Predictors do."""
    monkeypatch.setattr(intervals, "RESAMPLES", TIMED_RESAMPLES)


@pytest.mark.scaling
@pytest.mark.slow
def test_the_patterns_take_at_most_two_and_a_half_times_as_long_at_twice_the_rows() -> None:

    def job_at(rows: int) -> Callable[[], object]:
        return functools.partial(missing_data.missing_patterns, pattern_columns(rows))

    scaling.check_time_scales(job_at, scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.usefixtures("fewer_resamples")
def test_the_finding_takes_at_most_two_and_a_half_times_as_long_at_twice_the_rows() -> None:
    scaling.check_time_scales(finding_job_at(lambda rows: rows, lambda rows: 2), scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.usefixtures("fewer_resamples")
def test_the_finding_takes_at_most_two_and_a_half_times_as_long_at_twice_the_predictors(
) -> None:
    scaling.check_time_scales(
        finding_job_at(lambda count: scaling.ROWS[0], lambda count: count), (2, 4))


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.usefixtures("fewer_resamples")
def test_the_finding_holds_its_memory_flat_as_the_predictors_double() -> None:
    scaling.check_peak_flat(finding_job_at(lambda count: scaling.ROWS[0], lambda count: count),
                            (4, 8))


def search_fill_job_at(rows: int, count: int) -> Callable[[], object]:
    rng = np.random.default_rng(SEED)
    columns = {}
    for number in range(count):
        name = f"price_{number}"
        values = rng.normal(50, 4, rows)
        values[number::10] = np.nan
        columns[name] = pd.Series(values, name=name)
    return functools.partial(missing_data.fitted_search_fill, columns, list(columns), "mean",
                             np.arange(rows))


@pytest.mark.scaling
@pytest.mark.slow
def test_fitting_search_fills_scales_with_training_rows() -> None:
    scaling.check_time_scales(lambda rows: search_fill_job_at(rows, 4), scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_fitting_search_fills_scales_with_predictors_and_keeps_working_memory_flat() -> None:
    job_at = functools.partial(search_fill_job_at, scaling.ROWS[0])
    scaling.check_time_scales(job_at, (4, 8))
    scaling.check_peak_flat(job_at, (4, 8))


def test_an_all_missing_replay_row_gets_the_training_means_in_any_batch() -> None:
    columns = iterative_columns(300)
    columns["no_measurements"] = pd.Series(np.nan, index=range(300))
    plan = missing_data.fitted_search_fill(
        columns, list(columns), "iterative", np.arange(300), seed=SEED)
    replay = {"price": pd.Series([np.nan, np.nan, 19.0]),
              "weight": pd.Series([12.0, np.nan, 3.0]),
              "no_measurements": pd.Series([np.nan, np.nan, 4.0])}
    alone = plan.apply(replay, batch_rows=1)
    together = plan.apply(replay, batch_rows=3)

    for name in ("price", "weight"):
        assert together.columns[name].iloc[1] == pytest.approx(columns[name].mean())
        pd.testing.assert_series_equal(alone.columns[name], together.columns[name])
        np.testing.assert_array_equal(alone.indicators[f"{name}_was_missing"],
                                      together.indicators[f"{name}_was_missing"])
    pd.testing.assert_series_equal(together.columns["no_measurements"],
                                   replay["no_measurements"])
    assert "no_measurements_was_missing" not in together.indicators
    np.testing.assert_array_equal(together.filled, [True, True, False])


def test_a_selected_number_fill_replays_on_a_predictor_complete_in_training() -> None:
    columns, training = search_fill_columns()
    columns["weight"] = pd.Series([2, 4, 2, 4, 2, 4, None, 100, 100, 100, 100], dtype="Int64")
    columns["no_measurements"] = pd.Series(pd.NA, index=range(11), dtype="Int64")
    predictors = ["price", "weight", "no_measurements"]
    plan = missing_data.fitted_search_fill(columns, predictors, "mean", training)
    assert missing_data.fill_choices(columns, predictors[1:], training) == ["none"]

    replay = {name: columns[name].iloc[[6, 7]] for name in predictors}
    result = plan.apply(replay)
    assert result.columns["weight"].tolist() == [3.0, 100.0]
    assert result.columns["weight"].index.equals(replay["weight"].index)
    assert "weight_was_missing" not in result.indicators
    assert pd.isna(replay["weight"].iloc[0])
    pd.testing.assert_series_equal(result.columns["no_measurements"], replay["no_measurements"])
    np.testing.assert_array_equal(result.filled, [True, False])


def test_class_probability_columns_and_original_validation_positions_reach_the_loss() -> None:
    actual = pd.Series({54: 1, 31: 0, 80: 2, 90: 1})
    classes = ["north", "south", "west"]
    dropping = pd.DataFrame([[0.6, 0.3, 0.1], [0.4, 0.3, 0.3]],
                            index=[54, 31], columns=classes)
    filled = pd.DataFrame([[0.5, 0.4, 0.1], [0.3, 0.3, 0.4], [0.3, 0.1, 0.6],
                           [0.8, np.nan, 0.2]], index=[31, 54, 80, 90], columns=classes)

    def class_loss(chances: pd.DataFrame) -> float:
        assert chances.index.tolist() == [54, 31]
        assert chances.columns.tolist() == classes
        codes = actual.loc[chances.index]
        predicted_actual = chances.to_numpy()[np.arange(len(chances)), codes]
        return float(-np.log(predicted_actual).mean())

    predictions = {"none": dropping, "mean": filled}
    trial, = missing_data.compare_fill_choices(list(predictions), predictions.__getitem__,
                                                class_loss)
    assert trial.kept
    assert (trial.paired_rows, trial.extra_rows) == (2, 1)


def test_the_default_iterative_replay_batch_shrinks_as_the_fitted_width_grows(
        monkeypatch: pytest.MonkeyPatch) -> None:
    training = np.arange(300)
    replay_rows = 6_000
    columns = iterative_columns(replay_rows)
    for index in range(6):
        columns[f"extra_{index}"] = columns["weight"] + index
    narrow = missing_data.fitted_search_fill(columns, list(columns)[:4], "iterative", training)
    wide = missing_data.fitted_search_fill(columns, list(columns), "iterative", training)
    largest = {}
    original = missing_data._iterative_matrix

    def measured_matrix(columns: dict[str, pd.Series], names: list[str],
                        rows: np.ndarray | slice) -> np.ndarray:
        matrix = original(columns, names, rows)
        count, width = matrix.shape
        largest[width] = max(count, largest.get(width, 0))
        return matrix

    monkeypatch.setattr(missing_data, "free_memory_bytes", lambda: 2**28)
    monkeypatch.setattr(missing_data, "_iterative_matrix", measured_matrix)
    narrow.apply(columns)
    wide.apply(columns)
    assert largest[8] < largest[4] < replay_rows
    assert largest[8] * 8 <= largest[4] * 4 + 4
