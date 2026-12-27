"""How a predicting script reads another dataset's rows (0.6 build ticket 26), piece by piece.
`test_replay_joined.py` runs whole scripts that do."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import scaling

from eda_helper import predict_linked
from eda_helper.predict_notes import Note

VISITS = "clean-visits-1"


def times(*texts: str | None) -> pd.Series:
    return pd.Series(np.array([np.datetime64(text or "NaT", "s") for text in texts]))


def category(*levels: str | None) -> pd.Series:
    return pd.Series(pd.Categorical(levels))


def joined(shipped: pd.Series, visited: pd.Series, only_dates: list[str]
           ) -> tuple[dict[str, pd.Series], list[Note]]:
    """What orders of one customer, by when each was `shipped`, read of that customer's visits,
    each with its place as its cost, and what is noted of them."""
    orders = {"customer": category(*["a"] * len(shipped)), "shipped": shipped}
    visits = {"customer": category(*["a"] * len(visited)), "visited": visited,
              "cost": pd.Series(np.arange(len(visited), dtype=np.float64))}
    notes: list[Note] = []
    predict_linked.add_linked_rows(
        orders, visits, notes, dataset=VISITS, keys=["customer"], known_at="visited",
        outcome_time="shipped", last_values={"cost": "last_cost"},
        summaries={"since": {"kind": "time_since_last", "column": None}}, only_dates=only_dates)
    return orders, notes


def test_a_new_row_reads_the_same_whatever_rows_come_with_it(
        capsys: pytest.CaptureFixture[str]) -> None:
    """The run's times had hours. One new row dated with none can't turn hours into days."""
    visits = times("2025-03-01 20:00:00", "2025-03-04 09:00:00")
    alone, _ = joined(times("2025-03-04"), visits, [])
    assert "No new row has an hour in shipped" in capsys.readouterr().out
    beside, _ = joined(times("2025-03-04", "2025-03-04 10:00:00"), visits, [])
    assert "has an hour" not in capsys.readouterr().out
    for made in (alone, beside):
        assert (made["last_cost"][0], made["since"][0]) == (0.0, 52.0)
        assert len(made["last_cost"]) == len(made["shipped"])
    assert beside["since"][1] == 1.0


def test_an_hour_is_taken_off_a_date_that_had_none_in_the_run(
        capsys: pytest.CaptureFixture[str]) -> None:
    made, _ = joined(times("2025-03-04 08:00:00"), times("2025-03-01", "2025-03-04 09:00:00"),
                     ["known_at", "outcome_time"])
    assert (made["last_cost"][0], made["since"][0]) == (1.0, 0.0)
    assert "own day" in capsys.readouterr().out


def test_a_row_that_reads_none_names_the_dataset_and_the_time() -> None:
    _, (note,) = joined(times("2025-03-01 08:00:00", "2025-03-09 08:00:00"),
                        times("2025-03-04 09:00:00"), [])
    assert note.rows.tolist() == [0]
    assert note.words == f"{VISITS} has no row of the same customer known before its shipped"


def with_given(study: list[tuple[str, int]], given: list[tuple[str, int]],
               fixed_by: list[str] | None = None) -> list[tuple[str, int]]:
    tables = [{"customer": category(*[key for key, _ in rows]),
               "cost": pd.Series([cost for _, cost in rows], dtype=np.float64)}
              for rows in (study, given)]
    both = predict_linked.with_given_rows(*tables, fixed_by)
    return list(zip(both["customer"].astype(object), both["cost"].astype(int), strict=True))


def test_a_given_row_the_study_has_counts_once_and_others_are_added() -> None:
    assert with_given([("a", 1), ("a", 1), ("b", 2)], [("a", 1), ("c", 3), ("b", 5)]) == [
        ("a", 1), ("a", 1), ("b", 2), ("c", 3), ("b", 5)]
    # As many as there are in the file that holds the most.
    assert with_given([("a", 1)], [("a", 1), ("a", 1)]) == [("a", 1), ("a", 1)]


def test_a_given_row_of_a_fixed_dataset_replaces_those_of_its_key() -> None:
    assert with_given([("a", 1), ("b", 2), ("a", 4)], [("a", 7)], ["customer"]) == [
        ("b", 2), ("a", 7)]


def test_how_many_rows_the_study_and_a_file_share_is_said(
        capsys: pytest.CaptureFixture[str]) -> None:
    three, two = ({"cost": pd.Series(np.zeros(count))} for count in (3, 2))
    predict_linked.tell_rows_in_both(three, two, {"cost": pd.Series(np.zeros(4))}, "newer.csv",
                                     VISITS, None)
    said = capsys.readouterr().out
    assert "1 row of newer.csv counted once" in said and "every column the model reads" in said
    predict_linked.tell_rows_in_both(three, two, three, "newer.csv", VISITS, ["customer"])
    assert f"2 rows of {VISITS} in the Study gave way" in capsys.readouterr().out
    predict_linked.tell_rows_in_both(three, two, {"cost": pd.Series(np.zeros(5))}, "newer.csv",
                                     VISITS, None)
    assert capsys.readouterr().out == ""


def test_the_rows_prepare_would_leave_out_are_left_out() -> None:
    columns = {"customer": category("a", "a", "a", "b", None, None),
               "cost": pd.Series([1.0, 1.0, 2.0, -3.0, 5.0, 6.0])}
    nothing = {"copies": False, "repeated": [], "failing": []}
    for asked, left_out in (({"copies": True}, [1]), ({"repeated": ["customer"]}, [2]),
                            ({"failing": ["cost >= 0"]}, [3])):
        found = predict_linked.left_out_rows_of(columns, **nothing | asked)
        assert np.flatnonzero(found).tolist() == left_out


def test_an_argument_it_doesn_t_know_is_named_with_those_it_does(tmp_path: Path) -> None:
    files = {VISITS: str(tmp_path / "none.csv")}
    asked = predict_linked.linked_files_asked_for([], files, True)
    assert asked == predict_linked.LinkedFiles(files={VISITS: None}, add_study_rows=True)
    asked = predict_linked.linked_files_asked_for(
        [f"{VISITS}=newer.csv", predict_linked.WITHOUT_STUDY_ROWS], files, True)
    assert asked == predict_linked.LinkedFiles(files={VISITS: Path("newer.csv")},
                                               add_study_rows=False)
    for wrong in ("--without-the-study", "clean-visit-1=newer.csv"):
        with pytest.raises(ValueError, match=wrong) as refused:
            predict_linked.linked_files_asked_for([wrong], files, True)
        assert VISITS in str(refused.value)


# --- How it grows -----------------------------------------------------------------------------


# How many of the Study's rows of another dataset there are to each new row, and of a file's.
STUDY_TO_EACH, GIVEN_TO_EACH = 4, 1


def given_rows_job(rows: int) -> Callable[[], None]:
    """A job that reads for `rows` new rows the Study's rows of another dataset and a file's,
    half of them in both."""
    rng = np.random.default_rng(26)
    count, half = STUDY_TO_EACH * rows, GIVEN_TO_EACH * rows // 2
    keys = [f"A{number:07d}" for number in range(rows // 2)]
    start = np.datetime64("2025-01-01T00:00:00", "s")

    def rows_of(size: int) -> dict[str, pd.Series]:
        return {"customer": pd.Series(pd.Categorical.from_codes(
                    rng.integers(0, len(keys), size), keys)),
                "at": pd.Series(start + rng.integers(0, 10**7, size)),
                "cost": pd.Series(rng.normal(0, 1, size))}

    study, newer, orders = rows_of(count), rows_of(half), rows_of(rows)
    given = {name: pd.concat([column.iloc[:half], newer[name]], ignore_index=True)
             for name, column in study.items()}

    def job() -> None:
        both = predict_linked.with_given_rows(study, given, None)
        assert len(both["cost"]) == count + half
        predict_linked.add_linked_rows(
            dict(orders), both, [], dataset=VISITS, keys=["customer"], known_at="at",
            outcome_time="at", last_values={"cost": "last_cost"},
            summaries={"mean_cost": {"kind": "mean", "column": "cost"}})

    return job


@pytest.mark.scaling
def test_reading_a_given_file_with_the_study_s_rows_scales_with_the_rows() -> None:
    scaling.check_time_scales(given_rows_job, scaling.ROWS, turns=12)


@pytest.mark.scaling
def test_the_memory_of_reading_a_given_file_grows_with_the_rows_alone() -> None:
    scaling.check_peak_grows_at_most(given_rows_job, scaling.ROWS, bytes_each=900)
