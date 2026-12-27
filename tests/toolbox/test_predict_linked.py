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


NOW = pd.Timestamp("2025-03-10 12:00:00")


def asked(read_to: pd.Timestamp = NOW, *, is_as_of: bool = False) -> predict_linked.LinkedFiles:
    return predict_linked.LinkedFiles(files={VISITS: None}, add_study_rows=True,
                                      read_to=read_to, is_as_of=is_as_of)


def joined(shipped: pd.Series, visited: pd.Series, only_dates: list[str],
           linked_files: predict_linked.LinkedFiles | None = None, *,
           promised: pd.Series | None = None, customers: pd.Series | None = None
           ) -> tuple[dict[str, pd.Series], list[Note]]:
    """What orders of one customer, by when each was `shipped`, read of that customer's visits,
    each with its place as its cost, and what is noted of them. `promised` is an earlier
    cutoff, and `customers` each order's own."""
    orders = {"customer": category(*["a"] * len(shipped)) if customers is None else customers,
              "shipped": shipped}
    if promised is not None:
        orders["promised"] = promised
    visits = {"customer": category(*["a"] * len(visited)), "visited": visited,
              "cost": pd.Series(np.arange(len(visited), dtype=np.float64))}
    notes: list[Note] = []
    predict_linked.add_linked_rows(
        orders, visits, notes, linked_files or asked(), dataset=VISITS, keys=["customer"],
        known_at="visited", outcome_time="shipped",
        earlier_cutoff=None if promised is None else "promised",
        last_values={"cost": "last_cost"},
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


OUTCOMES = times("2025-03-02 08:00:00", None, None, "2025-03-05 08:00:00")
VISITED = times("2025-03-01 20:00:00", "2025-03-04 09:00:00", "2025-03-09 09:00:00")


def test_a_row_with_no_outcome_time_reads_every_row_known_by_now(
        capsys: pytest.CaptureFixture[str]) -> None:
    made, notes = joined(OUTCOMES, VISITED, [])
    assert made["last_cost"].tolist() == [0.0, 2.0, 2.0, 1.0]
    assert made["since"].tolist() == [12.0, 27.0, 27.0, 23.0]
    assert made["shipped"].isna().tolist() == [False, True, True, False]
    assert notes == []
    said = capsys.readouterr().out
    assert ("2 of 4 rows have no shipped yet. Each reads the rows of "
            f"{VISITS} known by now") in said
    assert "2025-03-10 12:00" in said and "later than now" not in said


def test_a_row_with_no_outcome_time_reads_by_its_earlier_cutoff_where_it_has_one(
        capsys: pytest.CaptureFixture[str]) -> None:
    promised = times("2025-03-08 08:00:00", "2025-03-05 09:00:00", None, None)
    made, (note,) = joined(OUTCOMES, VISITED, [], promised=promised)
    # The last has an outcome time and no promised, so it reads nothing, as in the run.
    np.testing.assert_array_equal(made["last_cost"], [0.0, 1.0, 2.0, np.nan])
    np.testing.assert_array_equal(made["since"], [12.0, 24.0, 27.0, np.nan])
    assert note.rows.tolist() == [3]
    assert note.words == f"no row of {VISITS} is read for a row with no promised"
    said = " ".join(capsys.readouterr().out.split())
    assert "1 of 4 rows has no shipped yet but a promised" in said


@pytest.mark.parametrize("only_dates", [[], ["outcome_time"]])
def test_as_of_a_time_no_row_reads_what_came_after_it(
        capsys: pytest.CaptureFixture[str], only_dates: list[str]) -> None:
    at = asked(pd.Timestamp("2025-03-04 08:00:00"), is_as_of=True)
    made, _ = joined(OUTCOMES, VISITED, only_dates, at)
    assert made["last_cost"].tolist() == [0.0] * 4
    said = capsys.readouterr().out
    assert "AS_OF" in said and "known by now" not in said


def test_a_row_dated_later_than_now_is_not_read_and_counted(
        capsys: pytest.CaptureFixture[str]) -> None:
    made, _ = joined(times(None), VISITED, [], asked(pd.Timestamp("2025-03-05 08:00:00")))
    assert made["last_cost"].tolist() == [1.0]
    assert f"1 row of {VISITS} is dated later than now" in capsys.readouterr().out


def test_a_row_that_gets_no_value_is_outside_training() -> None:
    """It has no key, its key was never seen, or the rows it reads hold no value."""
    orders = {"customer": category("a", "b", None, "c")}
    visits = {"customer": category("a", "c"), "cost": pd.Series([1.0, np.nan]),
              "kind": category("x", None)}
    notes: list[Note] = []
    predict_linked.add_linked_rows(
        orders, visits, notes, asked(), dataset=VISITS, keys=["customer"], known_at=None,
        last_values={"cost": "last_cost", "kind": "last_kind"})
    assert [(note.words, note.rows.tolist(), note.is_outside) for note in notes] == [
        (f"no row of {VISITS} is read for a row with no customer", [2], True),
        (f"{VISITS} has no row of the same customer", [1], True),
        (f"the rows of {VISITS} it reads give it no value", [3], True)]
    assert not any(note.if_alike for note in notes)


def test_where_no_key_is_in_both_files_an_example_of_each_is_kept() -> None:
    _, (_, note) = joined(times(None, None), VISITED, [], customers=category(None, "A-7"))
    assert note.rows.tolist() == [1]
    assert "customer 'A-7'" in note.if_alike and "customer 'a'" in note.if_alike
    assert VISITS in note.if_alike


@pytest.mark.parametrize("text, expected", [
    ("2025-03-04", "2025-03-04 23:59:59"), ("2025-03-04 17:30", "2025-03-04 17:30:00")])
def test_as_of_is_read_as_a_time_and_a_date_as_its_whole_day(text: str, expected: str) -> None:
    read_to, is_as_of = predict_linked.time_read_to(text)
    assert is_as_of and read_to == pd.Timestamp(expected)


def test_as_of_is_now_where_it_is_empty_and_refused_where_it_is_no_time() -> None:
    read_to, is_as_of = predict_linked.time_read_to("")
    assert not is_as_of and abs(pd.Timestamp.now() - read_to) < pd.Timedelta(minutes=5)
    for wrong in ("last week", "2025-03-04 10:00+02:00"):
        with pytest.raises(ValueError, match="AS_OF"):
            predict_linked.time_read_to(wrong)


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
    newer = tmp_path / "newer.csv"
    newer.write_text("customer\na\n", encoding="utf-8")
    files = {VISITS: predict_linked.linked_file_of(VISITS)}

    def asked_for(options: list[str], named: dict[str, str] = files
                  ) -> tuple[dict[str, Path | None], bool]:
        found = predict_linked.linked_files_asked_for(options, named, True, "")
        return found.files, found.add_study_rows

    assert asked_for([]) == ({VISITS: None}, True)
    assert asked_for([f"{VISITS}={newer}", predict_linked.WITHOUT_STUDY_ROWS]) == (
        {VISITS: newer}, False)
    for wrong in ("--without-the-study", "clean-visit-1=newer.csv", "visits=newer.csv"):
        with pytest.raises(ValueError, match=wrong) as refused:
            asked_for([wrong])
        assert VISITS in str(refused.value)
    # A file meant to be read is never passed over, wherever it was named.
    with pytest.raises(ValueError, match="gone.csv"):
        asked_for([f"{VISITS}={tmp_path / 'gone.csv'}"])
    with pytest.raises(ValueError, match="gone.csv"):
        asked_for([], {VISITS: "gone.csv"})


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
            dict(orders), both, [], asked(), dataset=VISITS, keys=["customer"], known_at="at",
            outcome_time="at", last_values={"cost": "last_cost"},
            summaries={"mean_cost": {"kind": "mean", "column": "cost"}})

    return job


@pytest.mark.scaling
def test_reading_a_given_file_with_the_study_s_rows_scales_with_the_rows() -> None:
    scaling.check_time_scales(given_rows_job, scaling.ROWS, turns=12)


@pytest.mark.scaling
def test_the_memory_of_reading_a_given_file_grows_with_the_rows_alone() -> None:
    scaling.check_peak_grows_at_most(given_rows_job, scaling.ROWS, bytes_each=900)
