"""What a predicting script says of each row (`predict_notes`): one reason for one cause, the
most serious first, and which rows are outside what the Training rows held."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from eda_helper import predict_notes
from eda_helper.predict_notes import ASIDE, GAP, NO_PREDICTION, OUTSIDE, Note, note_unusual

COUNT = 4


def settled(unusual: list[Note], columns: dict[str, list[object]] | None = None,
            lacking: dict[str, list[bool]] | None = None,
            ranges: dict[str, list[object]] | None = None,
            made_from: dict[str, list[str]] | None = None,
            read_as: dict[str, str | None] | None = None) -> tuple[list[str], list[bool]]:
    """What the cell of each of `COUNT` rows says once `unusual` is settled, and which rows are
    outside Training's."""
    columns = columns or {"km": [1.0] * COUNT}
    held = {name: pd.Series(values) for name, values in columns.items()}
    predict_notes.settle_notes(
        unusual, held, {name: np.array(rows) for name, rows in (lacking or {}).items()},
        ranges=ranges or {}, made_from=made_from or {}, read_as=read_as or {})
    in_order = predict_notes.without_rows_taken_out(unusual)
    return (predict_notes.reasons_of(in_order, COUNT).tolist(),
            predict_notes.is_outside_of(in_order, COUNT).tolist())


def rows(*places: int) -> np.ndarray:
    """A mark of the rows at `places`."""
    return np.isin(np.arange(COUNT), places)


def test_all_that_follows_from_one_missing_column_is_one_reason() -> None:
    unusual: list[Note] = []
    note_unusual(unusual, GAP, "the file has no column priority", rows(0, 1, 2, 3),
                 about=("priority",))
    everywhere, nowhere = [True] * COUNT, [False] * COUNT
    reasons, is_outside = settled(
        unusual, {"priority_code": [-1.0] * COUNT, "km": [1.0] * COUNT},
        lacking={"priority_bins": everywhere, "priority_code": nowhere, "km": nowhere},
        ranges={"priority_code": [0.0, 2.0], "km": [0.0, 5.0]},
        made_from={"priority_bins": ["priority"], "priority_code": ["priority"]})
    assert reasons == ["no prediction, since the file has no column priority (used for "
                       "priority_bins and priority_code)"] * COUNT
    assert not any(is_outside), "A code for missing is no number outside Training's."


def test_a_gap_that_was_filled_is_told_once_with_what_filled_it() -> None:
    unusual: list[Note] = []
    note_unusual(unusual, GAP, "km is missing", rows(1), about=("km",))
    note_unusual(unusual, GAP, "km has no value, so it is filled with 5", rows(1),
                 about=("km",), fill="5, the Training median")
    reasons, _ = settled(unusual, lacking={"km": [False] * COUNT})
    assert reasons == ["", "km is missing, so filled with 5, the Training median", "", ""]


def test_a_history_is_told_of_only_where_the_model_feels_it() -> None:
    """The lag is filled on both rows; the mean of the last days has no fill, and only row 2
    lacks it."""
    unusual: list[Note] = []
    note_unusual(unusual, GAP, "customer has no amount in the 7 days before", rows(0, 2),
                 about=("mean", "count"), only_if_felt=True)
    note_unusual(unusual, GAP, "customer has no last amount", rows(1), about=("lag",),
                 only_if_felt=True)
    note_unusual(unusual, GAP, "lag has no value", rows(1), about=("lag",), fill="3")
    reasons, _ = settled(unusual, lacking={"mean": [False, False, True, False],
                                           "lag": [False] * COUNT})
    assert reasons == ["",
                       "customer has no last amount (used for lag), so lag is filled with 3",
                       "no prediction, since customer has no amount in the 7 days before (used "
                       "for mean)", ""]


def test_a_row_outside_names_each_column_and_how_far_the_furthest_is() -> None:
    reasons, is_outside = settled(
        [], {"km": [1.0, 30.0, 30.0, np.nan], "kg": [50.0, 50.0, 90.0, 50.0]},
        ranges={"km": [0.0, 10.0], "kg": [40.0, 80.0]})
    assert reasons == [
        "", "outside Training: km 30, 20 above the highest there (10)",
        "outside Training: km, kg; the furthest is km 30, 20 above the highest there (10)", ""]
    assert is_outside == [False, True, True, False]


def test_a_date_outside_counts_and_what_is_made_from_it_doesn_t() -> None:
    days = pd.to_datetime(["2025-01-02", "2025-02-01", "2025-03-05", None])
    reasons, is_outside = settled(
        [], {"day": days, "week": [1.0, 5.0, 10.0, np.nan]},
        ranges={"week": [2.0, 9.0], "day": ["2025-01-06T00:00:00", "2025-03-01T00:00:00"]},
        made_from={"week": ["day"]})
    assert reasons[0] == ("outside Training: day 2025-01-02, 4 days before the first there "
                          "(2025-01-06)")
    assert reasons[2] == ("outside Training: day 2025-03-05, 4 days after the last there "
                          "(2025-03-01)")
    assert is_outside == [True, False, True, False]


@pytest.mark.parametrize("other", [None, "rare"])
def test_a_new_level_is_outside_and_told_once(other: str | None) -> None:
    unusual: list[Note] = []
    note_unusual(unusual, OUTSIDE, "a level of site that no Training row held", rows(2),
                 np.array(["site 'x'"] * COUNT), about=("site",))
    reasons, is_outside = settled(unusual, lacking={"site": rows(2).tolist() if other is None
                                                    else [False] * COUNT},
                                  read_as={"site": other})
    assert is_outside == [False, False, True, False]
    expected = ("outside Training: site 'x', a level no Training row held, read as 'rare'"
                if other else "no prediction, since the model has no way to read site 'x', a "
                "level no Training row held")
    assert reasons == ["", "", expected, ""]


def test_the_most_serious_comes_first_and_a_row_taken_out_says_only_that() -> None:
    unusual: list[Note] = []
    note_unusual(unusual, ASIDE, "one more thing", rows(0, 1))
    note_unusual(unusual, GAP, "kg is missing", rows(0, 1), about=("kg",))
    note_unusual(unusual, NO_PREDICTION, predict_notes.TAKEN_OUT, rows(1))
    reasons, is_outside = settled(unusual, {"km": [30.0, 30.0, 1.0, 1.0]},
                                  ranges={"km": [0.0, 10.0]})
    assert reasons[0].split(" | ") == [
        "outside Training: km 30, 20 above the highest there (10)", "kg is missing",
        "one more thing"]
    assert reasons[1] == predict_notes.TAKEN_OUT
    assert is_outside == [True, False, False, False]


def test_what_is_printed_is_rounded_and_counts_the_rows_with_no_prediction(
        capsys: pytest.CaptureFixture[str]) -> None:
    level = predict_notes.LEVEL_COLUMN
    predict_notes.tell_what_was_unusual(
        "out.csv", {"prediction": np.array([375.77679694533003, np.nan]),
                    level: np.array([0.9, np.nan])}, [])
    printed = capsys.readouterr().out
    assert "1 of 2 got a prediction." in printed
    assert "The prediction is 375.8." in printed and "375.77" not in printed
    assert "at the 90% level" in printed
    predict_notes.tell_what_was_unusual("out.csv", {"prediction": np.full(2, np.nan)}, [])
    assert "0 of 2 got a prediction, and the lines below say why." in capsys.readouterr().out
