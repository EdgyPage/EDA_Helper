"""Reader notes, `eda_helper/reader_notes.py`: the overlay a Report carries, in which a reader
writes notes that stay in their browser and in the file they save.

The published pages are read here. What the overlay's note store does was run in Node 22 by
`reader_notes_check.mjs`, which records what held for which script: the record is held here to
the script that ships."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
import report_checks
from test_refusals import worded_in_rules
from test_run import Calls, edit_run_file, publication_run

import code_audit
import offline_policy
from eda_helper import notebooks, reader_notes
from eda_helper.refusals import Refused
from eda_helper.report_history import published_generation
from eda_helper.run import Run
from eda_helper.workflows import WORKFLOWS

HERE = Path(__file__).parent
TEMPLATE = Path(reader_notes.__file__).with_name("reader_notes.html")
STORE = re.compile(r'<script id="reader-notes-store">(.*?)</script>', re.DOTALL)
DATA = re.compile(r'<script type="application/json" id="reader-notes-data">(.*?)</script>',
                  re.DOTALL)
# Every id and class of the overlay starts so, which tells its parts from the Report's.
MARK = "reader-note"
PAGE = ('<!doctype html>\n<html lang="en"><head><title>T</title></head><body>\n{body}\n'
        '</body></html>\n')

Publish = Callable[..., tuple[Run, Path]]


@pytest.fixture
def publish(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Publish:
    """Publishes a small run's Report, its Reader notes on or off, or as a new Run file has
    them."""
    def make(workflow: str = "explore", on: bool | None = None,
             calls: Calls | None = None) -> tuple[Run, Path]:
        run, folder = publication_run(tmp_path, monkeypatch, workflow,
                                      Calls() if calls is None else calls, [], [])
        if on is not None:
            set_notes(folder, on)
        run.go()
        return run, folder
    return make


def set_notes(folder: Path, on: bool) -> None:
    edit_run_file(folder, lambda content: content["report"].update(reader_notes=on))


def pages_of(folder: Path) -> dict[str, str]:
    """Each page of the Report published in `folder`, by its filename."""
    pages = [folder / "overview.html", *published_generation(folder).glob("*.html")]
    return {path.name: path.read_text(encoding="utf-8") for path in pages}


def names_in(folder: Path) -> dict[str, str | None]:
    """What each page's overlay calls the page, None for a page with no overlay."""
    return {name: reader_notes.page_name_of(html) for name, html in pages_of(folder).items()}


def files_in(folder: Path) -> dict[str, str]:
    """Each file's hash, by its path in `folder`."""
    return {path.relative_to(folder).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in folder.rglob("*") if path.is_file()}


# --- The published pages ----------------------------------------------------------------------


@pytest.mark.parametrize("workflow", ["explore", "describe"])
def test_every_page_of_a_report_carries_the_overlay_unless_turned_off(
        publish: Publish, workflow: str) -> None:
    _, folder = publish(workflow)
    names = names_in(folder)
    assert {"overview.html", "eda.html", "library.html"} <= set(names)
    assert names == {name: f"{folder.name}/{name}" for name in names}
    assert not report_checks.problems_in_report(folder / "overview.html", is_effects=False)


def test_turned_off_a_page_holds_nothing_of_the_overlay_and_no_step_runs_again(
        publish: Publish) -> None:
    calls = Calls()
    run, folder = publish(calls=calls)
    on = pages_of(folder)
    set_notes(folder, False)
    run.go()
    off = pages_of(folder)
    assert set(off) == set(on)
    for name, html in off.items():
        assert reader_notes.page_name_of(html) is None, name
        assert MARK not in html, name
    # Turned on, a page is the page without it and the overlay, in one place at its end.
    before, end = off["eda.html"].rsplit("</body>", 1)
    assert on["eda.html"].startswith(before)
    assert on["eda.html"].endswith("</body>" + end)
    assert calls.steps_called() == ["measure"]


def test_a_page_keeps_its_name_when_the_report_is_published_again(publish: Publish) -> None:
    # Notes are kept by the page's name, so a new publication must not lose them.
    run, folder = publish()
    first, names = published_generation(folder).name, names_in(folder)
    edit_run_file(folder, lambda content: content["objective"].update(question="Why late?"))
    run.go()
    assert published_generation(folder).name != first
    assert names_in(folder) == names


def test_every_page_with_the_overlay_passes_the_offline_policy_and_code_audit(
        publish: Publish) -> None:
    _, folder = publish()
    assert reader_notes.page_name_of(pages_of(folder)["eda.html"])
    assert not offline_policy.scan(folder)
    for path in folder.rglob("*.html"):
        assert not code_audit.findings_in_file(folder, path.read_bytes(),
                                               path.relative_to(folder).as_posix(), ".html")


def test_the_overlay_opens_as_one_small_button_and_says_where_notes_are_kept() -> None:
    html = reader_notes.with_overlay(PAGE.format(body="<h1>Orders</h1>"),
                                     page="run-explore-a-1/eda.html")
    overlay = [element for element in report_checks.elements_of(report_checks.tree_of(html))
               if element.attributes.get("id", "").startswith(MARK)]
    toggle, = [element for element in overlay if element.attributes.get("aria-expanded")]
    assert toggle.tag == "button"
    assert toggle.attributes["aria-expanded"] == "false"
    assert "hidden" not in toggle.attributes
    panel, = [element for element in overlay
              if element.attributes["id"] == toggle.attributes["aria-controls"]]
    assert "hidden" in panel.attributes
    words = " ".join(report_checks.text_of(panel).split())
    assert re.search(r"kept in this browser", words)
    assert re.search(r"[Cc]learing (?:the|this|your) browser", words)
    assert "Report's own files" in words.replace("’", "'")
    printed = re.search(r"@media print\s*\{(.*?\})\s*\}", html, re.DOTALL)
    assert printed and MARK in printed[1] and "display:none" in printed[1].replace(" ", "")


def test_a_business_readers_overlay_holds_nothing_of_development(publish: Publish) -> None:
    _, folder = publish()
    data = json.loads(DATA.search(pages_of(folder)["eda.html"])[1])
    assert data["page"] == f"{folder.name}/eda.html"
    assert not {"kinds", "sources", "round", "review"} & set(data)


def test_adding_the_overlay_twice_leaves_one_and_a_page_without_a_body_is_refused() -> None:
    page = PAGE.format(body="<p>Type &lt;/body&gt;</p>")
    once = reader_notes.with_overlay(page, page="a/</script><b>.html")
    assert reader_notes.page_name_of(page) is None
    assert reader_notes.page_name_of(once) == "a/</script><b>.html"
    assert reader_notes.with_overlay(once, page="a/</script><b>.html") == once
    with pytest.raises(ValueError, match="body"):
        reader_notes.with_overlay("<p>Orders</p>", page="a/eda.html")


# --- A Report already published, and the packet to share --------------------------------------


def test_a_published_report_gets_the_overlay_as_a_copy_by_one_call(
        publish: Publish, tmp_path: Path) -> None:
    calls = Calls()
    run, folder = publish(on=False, calls=calls)
    before = files_in(folder)
    entry = run.copy_with_notes(tmp_path / "with-notes")
    assert entry == tmp_path / "with-notes" / "overview.html"
    assert files_in(folder) == before
    assert calls.steps_called() == ["measure"]
    names = names_in(entry.parent)
    assert names == {name: f"{folder.name}/{name}" for name in pages_of(folder)}
    source, copy = published_generation(folder), published_generation(entry.parent)
    packet = {name: held for name, held in files_in(source).items() if "packet/" in name}
    assert packet
    assert packet.items() <= files_in(copy).items()
    assert not report_checks.problems_in_report(entry, is_effects=False)


def test_a_copy_with_notes_never_writes_over_a_folder_or_in_the_report(
        publish: Publish, tmp_path: Path) -> None:
    run, folder = publish(on=False)
    taken = tmp_path / "taken"
    taken.mkdir()
    before = files_in(folder)
    for destination in (taken, published_generation(folder) / "copy"):
        with pytest.raises(Refused, match=re.escape(destination.name)):
            run.copy_with_notes(destination)
    assert list(taken.iterdir()) == []
    assert files_in(folder) == before


def test_a_copy_of_a_damaged_report_says_what_to_restore_and_that_publishing_again_mends_it(
        publish: Publish, tmp_path: Path) -> None:
    calls = Calls()
    run, folder = publish(on=False, calls=calls)
    (published_generation(folder) / "eda.html").unlink()
    with pytest.raises(Refused) as refused:
        run.copy_with_notes(tmp_path / "with-notes")
    message = str(refused.value)
    assert worded_in_rules(message)
    for words in ("whole folder", "overview.html", "packet", "run.go()"):
        assert words in message, words
    assert not (tmp_path / "with-notes").exists()
    # What the refusal says to do with no complete copy.
    run.go()
    assert run.copy_with_notes(tmp_path / "with-notes").is_file()
    assert calls.steps_called() == ["measure"]


def test_a_run_with_only_report_html_gets_no_copy_and_the_docstring_says_so(
        publish: Publish, tmp_path: Path) -> None:
    run, folder = publish(on=False)
    shutil.rmtree(published_generation(folder))
    (folder / "overview.html").unlink()
    (folder / "report.html").write_bytes(b"Original Report")
    with pytest.raises(Refused, match="start a new run"):
        run.copy_with_notes(tmp_path / "with-notes")
    words = " ".join(Run.copy_with_notes.__doc__.split())
    assert "report.html" in words and "start a new run" in words


@pytest.mark.parametrize("on", [True, False])
def test_the_packet_to_share_has_the_overlay_as_the_report_does(
        publish: Publish, tmp_path: Path, on: bool) -> None:
    run, folder = publish(on=on)
    edit_run_file(folder, lambda content: content["report"].update(export_topics=["eda"]))
    shared = names_in(run.export_topics(tmp_path / "share").parent)
    published = names_in(folder)
    assert {"overview.html", "eda.html", "library.html"} <= set(shared)
    assert shared == {name: published[name] for name in shared}
    assert set(shared.values()) == {f"{folder.name}/{name}" if on else None for name in shared}


# --- The note store, run in Node --------------------------------------------------------------


def store_script() -> str:
    return STORE.search(TEMPLATE.read_text(encoding="utf-8"))[1]


def checked() -> dict[str, object]:
    record = HERE / "reader_notes_checked.json"
    assert record.is_file(), "Run node tests/toolbox/reader_notes_check.mjs"
    return json.loads(record.read_text(encoding="utf-8"))


def test_a_note_made_edited_saved_and_opened_again_is_the_same_in_the_script_that_ships(
        publish: Publish) -> None:
    record = checked()
    assert record["script"] == hashlib.sha256(store_script().encode()).hexdigest(), (
        "The note store changed: run node tests/toolbox/reader_notes_check.mjs")
    source = (HERE / "reader_notes_check.mjs").read_text(encoding="utf-8")
    assert set(record["checks"]) == set(
        re.findall(r"^  '([^']+)'\(\) \{$", source, re.MULTILINE))
    assert [name for name, held in record["checks"].items() if not held] == []
    _, folder = publish()
    assert store_script() in pages_of(folder)["eda.html"]


def test_a_saved_file_holds_the_notes_and_nothing_of_the_computer() -> None:
    saved = json.loads(checked()["saved"])
    assert saved["report"] == "run-explore-orders-1/eda.html"
    assert [note["text"] for note in saved["comments"]] == [
        "Name the site, café <b>north</b>.", "Show the units."]
    assert set(saved) <= {"report", "saved", "review", "sections", "comments"}
    for note in saved["comments"]:
        assert set(note) <= {"id", "page", "anchor", "artifact", "quote", "text", "time"}


# --- Where a person reads of it ---------------------------------------------------------------


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
def test_each_notebook_names_the_setting_and_the_copy(workflow: str) -> None:
    notebook = json.loads(notebooks.notebook_text(workflow, f"run-{workflow}-a-1", "orders"))
    text = "".join(line for cell in notebook["cells"] for line in cell["source"])
    assert "`report.reader_notes`" in text
    assert "run.copy_with_notes" in text
