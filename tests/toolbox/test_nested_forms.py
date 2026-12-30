"""What tests/toolbox/nested_forms.py promises: how a form draws, reads and gets simpler."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from nested_forms import (
    above, chosen, crowded, gap, known, less, log, missing, over, past, plus, queue, root,
    times, total, turned,
)

TABLE = pd.DataFrame({
    "orders": [10.0, 20.0, 30.0, 40.0, 50.0], "staff": [10.0, 10.0, 10.0, 10.0, 10.0],
    "night": [True, False, True, False, True], "cold": [True, True, False, False, True],
})


def test_a_form_is_worked_out_from_the_inside_and_keeps_the_constants_it_learned() -> None:
    form = root(past(over("orders", "staff"), 0.5))
    drawn = form.learned(TABLE)
    assert drawn(TABLE) == pytest.approx([0, 0, 0, 1, np.sqrt(2)])
    # The break stays at 3 orders an hour, whatever rows are read.
    assert drawn(TABLE.assign(orders=70.0)) == pytest.approx([2] * 5)


@pytest.mark.parametrize(("form", "expected"), [
    (log(over("orders", "staff")), np.log([1, 2, 3, 4, 5])),
    (times("orders", "staff"), [100, 200, 300, 400, 500]),
    (total("orders", "staff"), [20, 30, 40, 50, 60]),
    (gap("orders", "staff"), [0, 10, 20, 30, 40]),
    (above("orders", 0.5), [0, 0, 0, 1, 1]),
    # The load is 0.9 at the 75th percentile, 40, and held at 0.95.
    (queue("orders", 0.75), [9 / 31, 9 / 11, 27 / 13, 9, 19]),
    # Half is left at the 50th percentile, 30.
    (crowded("orders", 0.5), [81 / 82, 81 / 97, 0.5, 81 / 337, 81 / 706]),
])
def test_each_step_draws_what_it_says(form: object, expected: list[float]) -> None:
    assert form.learned(TABLE)(TABLE) == pytest.approx(np.array(expected, dtype=float))


def test_a_sum_weighs_its_two_parts_on_one_scale() -> None:
    table = TABLE.assign(staff=TABLE["orders"] * 100)
    one = np.array([-2, -1, 0, 1, 2]) / np.sqrt(2)
    assert plus("orders", "staff", 0.5).learned(table)(table) == pytest.approx(one)
    assert less("orders", "staff", 0.25).learned(table)(table) == pytest.approx(one / 2)


def test_flags_turn_a_slope_by_whether_an_odd_number_are_on() -> None:
    drawn = turned("orders", "night", "cold").learned(TABLE)(TABLE)
    slope = np.array([-2, -1, 0, 1, 2]) / np.sqrt(2)
    assert drawn == pytest.approx(slope * [1, -1, -1, 1, 1])


def test_flags_choose_which_of_two_slopes_counts() -> None:
    table = TABLE.assign(pallets=[5.0, 4.0, 3.0, 2.0, 1.0])
    drawn = chosen("orders", "pallets", "night", "cold").learned(table)(table)
    assert drawn == pytest.approx(np.array([-2, 1, 0, 1, 2]) / np.sqrt(2))


def test_a_missing_value_counts_as_the_middle_and_can_be_a_flag() -> None:
    table = TABLE.assign(orders=[10.0, np.nan, 30.0, np.nan, 20.0])
    assert known("orders").learned(table)(table) == pytest.approx([10, 20, 30, 20, 20])
    assert missing("orders").learned(table)(table) == pytest.approx([0, 1, 0, 1, 0])


def test_a_form_says_itself_in_words_and_names_its_columns_once() -> None:
    form = root(past(over("orders", "staff"), 0.6))
    assert form.says() == (
        "the root of what is past the 60th percentile of (orders over staff)")
    assert over(form, "doors").says() == (
        "(the root of what is past the 60th percentile of (orders over staff)) over doors")
    assert plus("orders", form).columns() == ("orders", "staff")


def test_a_forms_breaks_are_where_what_it_reads_passes_them() -> None:
    form = root(past(over("orders", "staff"), 0.5))
    assert form.breaks(TABLE) == [("bend", "orders over staff", 3.0, 0.5)]
    assert above("orders", 0.5).breaks(TABLE) == [("jump", "orders", 30.0, 0.5)]
    assert past(log(over("orders", "staff")), 0.5).breaks(TABLE)[0][1] == (
        "the log of (orders over staff)")
    assert log("orders").breaks(TABLE) == []


def test_breaks_move_and_other_constants_stay() -> None:
    form = past(plus("orders", queue("staff", 0.9), 0.4), 0.7)
    assert form.with_breaks_moved(0.1).constants() == pytest.approx((0.8, 0.4, 0.9))
    assert form.with_breaks_moved(0.5).constants() == pytest.approx((0.97, 0.4, 0.9))


def test_leaving_a_step_out_gives_every_form_one_step_simpler() -> None:
    form = root(past(over("orders", "staff"), 0.5))
    assert [simpler.says() for simpler in form.with_a_step_left_out()] == [
        "what is past the 50th percentile of (orders over staff)",
        "the root of (orders over staff)",
        "the root of what is past the 50th percentile of orders",
        "the root of what is past the 50th percentile of staff"]


def test_a_column_can_be_swapped_for_another() -> None:
    form = root(past(over("orders", "staff"), 0.5))
    assert form.with_a_column_swapped("staff", "pallets") == root(
        past(over("orders", "pallets"), 0.5))


def test_leaving_a_flag_out_leaves_the_others() -> None:
    simpler = turned("orders", "night", "cold").with_a_step_left_out()
    assert simpler == ["orders", turned("orders", "cold"), turned("orders", "night")]
    assert turned("orders", "night").with_a_step_left_out() == ["orders"]


def test_a_forms_constants_can_be_read_and_set_in_one_order() -> None:
    form = past(plus("orders", queue("staff", 0.9), 0.4), 0.7)
    assert form.constants() == (0.7, 0.4, 0.9)
    assert form.with_constants((0.1, 0.2, 0.3)) == past(
        plus("orders", queue("staff", 0.3), 0.2), 0.1)
