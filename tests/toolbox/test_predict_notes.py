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


def gaps_of(names: list[str], *where: int) -> list[Note]:
    """What is noted where the rows `where` read nothing of a dataset that gives `names`, each
    of which is then filled with its place."""
    unusual: list[Note] = []
    note_unusual(unusual, GAP, "clean-visits-1 has no row of the same customer", rows(*where),
                 about=("clean-visits-1", *names), is_outside=True)
    for place, name in enumerate(names):
        note_unusual(unusual, GAP, f"{name} has no value", rows(*where), about=(name,),
                     fill=f"{place}, the Training median")
    return unusual


def test_every_value_that_was_filled_is_named_up_to_five() -> None:
    start = "outside Training: clean-visits-1 has no row of the same customer, so "
    for count, end in ((2, ""), (5, ""), (7, "; and 2 more")):
        names = [f"visit_{place}" for place in range(count)]
        reasons, is_outside = settled(gaps_of(names, 1),
                                      lacking={name: [False] * COUNT for name in names})
        named = "; ".join(f"{name} with {place}, the Training median"
                          for place, name in enumerate(names[:5]))
        assert reasons == ["", f"{start}{count} values are filled: {named}{end}", "", ""]
        assert is_outside == [False, True, False, False]


def test_a_row_is_told_only_of_the_values_filled_on_it() -> None:
    unusual = gaps_of(["cost", "minutes"], 0, 1)
    unusual[-1] = unusual[-1].of(np.array([True, False]))
    reasons, _ = settled(unusual, lacking={name: [False] * COUNT
                                           for name in ("cost", "minutes")})
    assert "2 values are filled" in reasons[0]
    assert reasons[1].endswith("so cost is filled with 0, the Training median")


def test_a_row_with_no_prediction_that_read_nothing_is_outside_too() -> None:
    reasons, is_outside = settled(gaps_of(["cost"], 2)[:1],
                                  lacking={"cost": rows(2).tolist()})
    assert reasons[2].startswith("no prediction, since clean-visits-1 has no row")
    assert is_outside == [False, False, True, False]


def test_the_interval_of_a_row_that_read_nothing_is_said_to_be_measured_on_others() -> None:
    unusual = gaps_of(["cost"], 1, 2)
    settled(unusual, lacking={"cost": rows(1).tolist()})
    predict_notes.note_width_unmeasured(unusual, ~rows(1))
    reasons = predict_notes.reasons_of(unusual, COUNT)
    assert "may be too narrow" in reasons[2] and reasons[0] == ""
    assert "too narrow" not in reasons[1], "It has no prediction."


def test_the_same_prediction_on_every_row_is_said_first_with_its_likely_cause(
        capsys: pytest.CaptureFixture[str]) -> None:
    clue = "No customer is in both."
    unusual: list[Note] = []
    note_unusual(unusual, GAP, "clean-visits-1 has no row", rows(0, 1, 2, 3), if_alike=clue)
    alike = {"prediction": np.full(COUNT, 441.0)}
    predict_notes.tell_what_was_unusual("out.csv", alike, unusual)
    printed = capsys.readouterr().out
    assert printed.startswith(f"Every row got the same prediction. {clue}\n")
    assert "run from" not in printed and "The prediction is 441." in printed
    predict_notes.tell_what_was_unusual("out.csv", alike, [])
    assert capsys.readouterr().out.startswith("Every row got the same prediction.\n")
    predict_notes.tell_what_was_unusual("out.csv", {"prediction": np.arange(4.0)}, unusual)
    assert "same prediction" not in capsys.readouterr().out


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


def test_what_is_made_from_a_date_counts_and_the_date_itself_doesn_t() -> None:
    days = pd.to_datetime(["2025-01-02", "2025-02-01", "2025-03-05", None])
    reasons, is_outside = settled(
        [], {"day": days, "week": [1.0, 5.0, 10.0, np.nan]},
        ranges={"week": [2.0, 9.0], "day": ["2025-01-06T00:00:00", "2025-03-01T00:00:00"]},
        made_from={"week": ["day"]})
    assert reasons == ["outside Training: week 1, 1 below the lowest there (2)", "",
                       "outside Training: week 10, 1 above the highest there (9)", ""]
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
