"""`eh.example_study(folder)` end to end (build ticket 32): it makes a Study through
`new_study`, with the example's Raw data in `raw/` (ticket 22), that opens again and takes a
run as any Study does."""

from __future__ import annotations

from pathlib import Path

import pytest

import eda_helper as eh
from eda_helper.refusals import Refused
from eda_helper.study import Study


def test_the_example_study_is_a_study_that_opens_and_takes_a_run(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = tmp_path / "example"
    study = eh.example_study(folder)
    assert isinstance(study, Study)
    assert sorted(path.name for path in folder.iterdir()) == [
        "cleaning", "dashboard.html", "overview.html", "raw"]
    assert sorted(path.name for path in (folder / "raw").iterdir()) == [
        "orders.zip", "staffing-1.csv", "staffing-2.csv"]
    opened = eh.open_study(folder)
    opened.new_run("prepare", "first-look")
    capsys.readouterr()
    eh.open_study(folder).open_run("first-look")
    printed = capsys.readouterr().out
    assert printed.startswith("Opened the run run-prepare-first-look-1.\nNone of this run's 7 "
                              "steps is done yet.")
    assert "run-prepare-first-look-1" in (folder / "overview.html").read_text(encoding="utf-8")


def test_the_example_study_goes_only_in_a_new_or_empty_folder(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("mine", encoding="utf-8")
    with pytest.raises(Refused, match="isn't empty"):
        eh.example_study(tmp_path)
