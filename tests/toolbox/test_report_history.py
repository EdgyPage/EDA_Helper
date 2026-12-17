"""A saved Report remains readable after edits and a move."""

import shutil
from itertools import count
from pathlib import Path

import pytest
import scaling
from test_refusals import worded_in_rules
from test_run import Calls, notes_text, publication_run, published_orders, write_note

import eda_helper as eh
from eda_helper.refusals import Refused


def test_snapshot_keeps_the_published_pages_notes_and_evidence_after_replacement(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = Calls()
    faults = []
    run, folder = publication_run(tmp_path, monkeypatch, "explore", calls, [], faults)
    run.go()
    first = published_orders(folder, 3)
    write_note(folder, "eda.distributions", "Check backorders")
    run.go()
    assert not first.parent.exists()
    previous = published_orders(folder, 3)
    original = notes_text(folder)
    entry = run.snapshot_report("baseline")
    assert entry.name == "overview.html"
    assert "baseline" in entry.parts
    write_note(folder, "eda.distributions", "Added December")
    (folder / "checkpoints/measure.json").unlink()
    faults.append("recount")
    run.go()
    current = published_orders(folder, 4)
    assert "Added December" in current.read_text(encoding="utf-8")
    assert not previous.parent.exists()
    with pytest.raises(Refused, match="baseline") as refused:
        run.snapshot_report("baseline")
    assert worded_in_rules(str(refused.value))
    saved = published_orders(entry.parent, 3)
    page = saved.read_text(encoding="utf-8")
    assert "Check backorders" in page and "Added December" not in page
    assert (saved.parent / "packet/notes.md").read_text(encoding="utf-8") == original
    assert calls.steps_called() == ["measure", "measure"]


@pytest.mark.parametrize("missing", ["eda.html", "packet/table/counts.csv", "packet/notes.md"])
def test_snapshot_refuses_an_incomplete_copy(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing: str) -> None:
    run, folder = publication_run(tmp_path, monkeypatch, "explore", Calls(), [], [])
    run.go()
    with pytest.raises(Refused, match="trailing") as refused:
        run.snapshot_report("baseline ")
    assert worded_in_rules(str(refused.value))
    with pytest.raises(Refused) as refused:
        run.snapshot_report("-baseline")
    assert worded_in_rules(str(refused.value))
    (published_orders(folder, 3).parent / missing).unlink()
    with pytest.raises(Refused, match="incomplete") as refused:
        run.snapshot_report("baseline")
    assert worded_in_rules(str(refused.value))
    assert not list(folder.rglob("baseline"))


@pytest.mark.scaling
def test_snapshot_cost_as_packet_files_double(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, folder = publication_run(tmp_path, monkeypatch, "explore", Calls(), [], [])
    run.go()
    packet = published_orders(folder, 3).parent / "packet"
    names = count()

    def job_at(files: int):
        for index in range(files):
            (packet / f"extra-{index}.csv").write_bytes(b"n\n" + b"1\n" * 2048)
        entry = run.snapshot_report(str(next(names)))
        assert len(list(entry.parent.rglob("extra-*.csv"))) == files
        return lambda: run.snapshot_report(str(next(names)))

    scaling.check_time_scales(job_at, (32, 64))


@pytest.mark.parametrize("missing", [False, True])
def test_moved_historical_run_only_rebuilds_on_request_from_saved_results(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing: bool) -> None:
    calls = Calls()
    study = tmp_path / "original"
    study.mkdir()
    run, folder = publication_run(study, monkeypatch, "explore", calls, [], [])
    run.go()
    shutil.rmtree(published_orders(folder, 3).parent)
    (folder / "overview.html").unlink()
    for path in folder.glob("exposure-*"):
        path.unlink()
    (folder / "report.html").write_bytes(b"Original Report")
    (folder / "packet").mkdir(exist_ok=True)
    (folder / "packet/orders.csv").write_bytes(b"orders\n3\n")
    if missing:
        (folder / "checkpoints/measure.json").unlink()
    moved = study.rename(tmp_path / "moved")
    folder = moved / folder.name
    originals = {path: path.read_bytes() for path in folder.rglob("*") if path.is_file()}
    reopened = eh.open_study(moved).open_run("orders")
    with pytest.raises(Refused, match="rebuild_report"):
        reopened.go()
    with pytest.raises(Refused, match="overview.html") as refused:
        reopened.snapshot_report("baseline")
    assert worded_in_rules(str(refused.value))
    assert not list(folder.rglob("overview.html"))
    if missing:
        with pytest.raises(Refused, match="measure") as refused:
            reopened.rebuild_report()
        assert worded_in_rules(str(refused.value))
        assert not list(folder.rglob("overview.html"))
    else:
        entry = reopened.rebuild_report()
        assert entry.name == "overview.html"
        published_orders(entry.parent, 3)
        assert f"Run {folder.name} — unknown" in entry.read_text(encoding="utf-8")
    assert calls.steps_called() == ["measure"]
    for path, content in originals.items():
        assert path.read_bytes() == content
