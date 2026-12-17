"""Review a Study offline without changing a publication or losing comments."""

import json
import re
import sys
from pathlib import Path

import pytest

from tools import code_audit, offline_policy, review_output
from tools.review_output import collect, main, mark

ROOT = Path(__file__).resolve().parents[2]
OVERLAY_DATA = re.compile(r'<script type="application/json" id="mk-data">(.*?)</script>',
                          re.DOTALL)
PAGE = "run-explore-first-1/report-abcd1234/errors.html"
OTHER = "run-explore-first-1/report-abcd1234/library.html"
POINTER = re.compile(r"eda_helper/\w+\.py:\d+")


def _files(folder: Path) -> dict[Path, bytes]:
    return {file.relative_to(folder): file.read_bytes()
            for file in folder.rglob("*") if file.is_file()}


def test_mark_links_copies_of_both_runs_and_keeps_notes_and_evidence(tmp_path: Path) -> None:
    study = tmp_path / "study"
    review = tmp_path / "review"
    runs = ["run-explore-first-1", "run-explore-second-1"]
    for run in runs:
        folder = study / run / "report-abcd1234"
        (folder / "packet").mkdir(parents=True)
        (folder / "packet/count.csv").write_bytes(f"label,count\n{run},2\n".encode())
        for page, link in [
            (folder.parent / "overview.html", "report-abcd1234/errors.html#errors"),
            (folder / "errors.html", "library.html#counts"),
            (folder / "library.html", "packet/count.csv"),
        ]:
            page.write_text(
                '<html><title>Counts &amp; totals</title><body>'
                '<section id="errors"><h2 id="counts">Counts</h2>'
                f'<aside class="analyst-note">Keep {run}</aside>'
                f'<a href="{link}">Details</a></section></body></html>', encoding="utf-8")

    original = _files(study)
    start = mark(study, review)
    assert start.parent == review
    index = start.read_text(encoding="utf-8")
    assert "Explore · First · Run 1" in index
    assert index.count("Data packet · 1 file<") == 2
    assert index.count('type="search"') == 2
    assert "tools.review_output collect" in index
    for run in runs:
        assert f'{run}/overview.html' in index
        assert f'{run}/report-abcd1234/errors.html">Counts &amp; totals</a>' in index
    for path, contents in original.items():
        copy = review / path
        if path.suffix == ".html":
            html = copy.read_text(encoding="utf-8")
            assert contents.decode().split("<body>")[1].split("</body>")[0] in html
            assert "Download comments" in html
            assert "<script" in html
        else:
            assert copy.read_bytes() == contents
    assert not offline_policy.scan(review)
    assert _files(study) == original
    start.write_bytes(b"previous review")
    with pytest.raises(FileExistsError):
        mark(study, review)
    assert start.read_bytes() == b"previous review"


def test_collect_keeps_latest_save_per_page_with_reused_comment_ids(tmp_path: Path) -> None:
    first = "run-explore-first-1/report-1/errors.html"
    library = "run-explore-first-1/report-1/library.html"
    second = "run-explore-second-1/report-1/errors.html"
    exports = []
    for minute, (page, text) in enumerate([
        (first, "Original wording"), (library, "Show units"),
        (second, "Check total"), (first, "Explain café counts"),
    ]):
        time = f"2026-01-01T10:0{minute}:00Z"
        comment = {"id": "1", "page": page, "anchor": "counts-by-site", "quote": "",
                   "kind": "wording", "text": text, "author": "user", "view": "",
                   "round": 1, "source": "", "artifact": "table:totals"}
        file = tmp_path / f"comments-{minute}.json"
        file.write_text(json.dumps({"report": page, "saved": time, "comments": [comment]}),
                        encoding="utf-8")
        exports.append(file)
    output = tmp_path / "feedback.md"
    collect(list(reversed(exports)), output)
    markdown = output.read_text(encoding="utf-8")
    assert "Original wording" not in markdown
    for page, text in [(first, "Explain café counts"), (library, "Show units"),
                       (second, "Check total")]:
        assert markdown.count(text) == 1
        before = markdown.split(text)[0]
        assert before.rfind(page) >= 0
        assert before.rfind(page) == max(before.rfind(p) for p in (first, library, second))
    assert "table:totals" in markdown
    assert "counts-by-site" in markdown
    with pytest.raises(FileExistsError):
        collect(exports[:1], output)
    assert output.read_text(encoding="utf-8") == markdown


def _line(path: str, text: str) -> int:
    """The number of the first line of the repo's file `path` that holds `text`."""
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    return next(number for number, line in enumerate(lines, 1) if text in line)


def _reviewed_study(tmp_path: Path) -> Path:
    """A Study of one run whose pages hold a section whose id eda_helper writes whole, one it
    writes from a prefix, one it never writes, and a table with its file in the Data packet."""
    study = tmp_path / "study"
    folder = study / "run-explore-first-1/report-abcd1234"
    (folder / "packet/table").mkdir(parents=True)
    (folder / "packet/table/totals.csv").write_text("site,total\nnorth,2\n", encoding="utf-8")
    body = ('<main><section id="lineage"><h2>Where the data came from</h2>'
            '<p>Read once.</p></section>'
            '<section id="target-order_5f_value-models"><h3>Models</h3>'
            '<div class="artifact-table" data-artifact="table:totals"><b>table:totals</b>'
            '<table><tr><td>north</td><td>2</td></tr></table></div></section>'
            '<section id="qqx-unmatched"><h2>Odd</h2><p>Odd words.</p></section>'
            '<a href="report-abcd1234/errors.html#lineage">Errors</a></main>')
    for page, title in [(folder.parent / "overview.html", "Overview"),
                        (folder / "errors.html", "Errors"),
                        (folder / "library.html", "Library")]:
        page.write_text(f"<html><head><title>{title}</title></head><body>{body}</body></html>",
                        encoding="utf-8")
    return study


def _given(tmp_path: Path) -> Path:
    """Comments two personas made on one page, as the sweep's collect writes them."""
    comments = [
        {"id": "g1", "page": PAGE, "anchor": "lineage", "quote": "Read once.",
         "kind": "question", "text": "Read once from which file?", "author": "ops-manager",
         "view": "", "round": 1, "source": "", "artifact": ""},
        {"id": "g2", "page": PAGE, "anchor": "target-order_5f_value-models", "quote": "",
         "kind": "missing", "text": "Say which model did best.", "author": "analyst",
         "view": "", "round": 1, "source": "", "artifact": "table:totals"},
    ]
    path = tmp_path / "given.json"
    path.write_text(json.dumps({"comments": comments}), encoding="utf-8")
    return path


def _overlay_data(page: Path) -> str:
    """The data `mark` wrote into a page for its overlay, as plain JSON text."""
    found = OVERLAY_DATA.search(page.read_text(encoding="utf-8"))
    assert found, page
    return json.dumps(json.loads(found[1]), ensure_ascii=False)


def _part(markdown: str, name: str) -> str:
    """The one heading of `markdown` that names `name`, with all beneath it up to the next
    heading of its level or above."""
    lines = markdown.splitlines()
    starts = [number for number, line in enumerate(lines)
              if line.startswith("#") and name in line]
    assert len(starts) == 1, (name, [lines[number] for number in starts])
    level = len(lines[starts[0]]) - len(lines[starts[0]].lstrip("#"))
    end = next((number for number in range(starts[0] + 1, len(lines))
                if lines[number].startswith("#")
                and len(lines[number]) - len(lines[number].lstrip("#")) <= level), len(lines))
    return "\n".join(lines[starts[0]:end])


def test_the_docstring_writes_the_one_comment_schema() -> None:
    schema = review_output.__doc__
    for word in ["id", "page", "anchor", "quote", "kind", "text", "author", "view", "round",
                 "source", "artifact", "user", "ops-manager", "logistics-director", "analyst",
                 "wording", "wrong", "missing", "question", "praise", "--comments"]:
        assert re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", schema), word


def test_mark_writes_given_comments_code_pointers_and_packet_files_into_pages(
        tmp_path: Path) -> None:
    study = _reviewed_study(tmp_path)
    review = tmp_path / "review"
    mark(study, review, comments=_given(tmp_path))
    page = _overlay_data(review / PAGE)
    for text in ["Read once from which file?", "Say which model did best.", "ops-manager",
                 "analyst"]:
        assert text in page
    assert "Read once from which file?" not in _overlay_data(review / OTHER)
    assert POINTER.search(page)
    assert "confident" in page
    assert f"eda_helper/report.py:{_line('eda_helper/report.py', 'return f\"target-')}" in page
    assert "likely" in page
    assert "packet/table/totals.csv" in page
    html = (review / PAGE).read_text(encoding="utf-8")
    assert "Save to file" in html
    assert "showSaveFilePicker" in html
    assert "Download comments" in html
    assert not offline_policy.scan(review)


def test_mark_takes_given_comments_from_the_command_line(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    study = _reviewed_study(tmp_path)
    review = tmp_path / "review"
    monkeypatch.setattr(sys, "argv", ["review_output", "mark", "--comments",
                                      str(_given(tmp_path)), str(study), str(review)])
    main()
    assert "Say which model did best." in _overlay_data(review / PAGE)


def test_collect_joins_the_browsers_export_and_given_comments_by_section_with_pointers(
        tmp_path: Path) -> None:
    study = _reviewed_study(tmp_path)
    review = tmp_path / "review"
    given = _given(tmp_path)
    mark(study, review, comments=given)
    own = [
        {"id": "c1", "page": PAGE, "anchor": "lineage", "quote": "", "kind": "wording",
         "text": "Name the source file.", "author": "user", "view": "", "round": 1,
         "source": "", "artifact": ""},
        {"id": "c2", "page": PAGE, "anchor": "qqx-unmatched", "quote": "Odd words.",
         "kind": "wrong", "text": "This heading is odd.", "author": "user", "view": "",
         "round": 1, "source": "", "artifact": ""},
    ]
    export = tmp_path / "errors-comments.json"
    export.write_text(json.dumps({"report": PAGE, "saved": "2026-12-17T10:00:00Z",
                                  "review": "r1", "comments": own}), encoding="utf-8")
    elsewhere = tmp_path / "library-comments.json"
    elsewhere.write_text(json.dumps({
        "report": OTHER, "saved": "2026-12-17T10:01:00Z", "review": "r1",
        "comments": [{**own[0], "id": "c1", "page": OTHER, "text": "Library wording."}]}),
        encoding="utf-8")
    output = tmp_path / "feedback.md"
    collect([export, given, elsewhere], output)
    markdown = output.read_text(encoding="utf-8")
    for text in ["Name the source file.", "This heading is odd.", "Read once from which file?",
                 "Say which model did best.", "Library wording."]:
        assert markdown.count(text) == 1, text
    page = _part(markdown, PAGE)
    assert "Library wording." not in page
    lineage = _part(page, "lineage")
    for text in ["Name the source file.", "Read once from which file?", "user", "ops-manager"]:
        assert text in lineage
    assert POINTER.search(lineage)
    assert "confident" in lineage
    models = _part(page, "target-order_5f_value-models")
    for text in ["Say which model did best.", "analyst", "table:totals", "likely",
                 f"eda_helper/report.py:{_line('eda_helper/report.py', 'return f\"target-')}"]:
        assert text in models
    unmatched = _part(page, "qqx-unmatched")
    assert "This heading is odd." in unmatched
    assert "not found" in unmatched
    assert not POINTER.search(unmatched)


def test_one_overlay_marks_up_reports_and_passes_the_offline_and_code_audits() -> None:
    assert not (ROOT / "Prototype/feedback").exists()
    owners = {"tools/review_output.py", "tools/review_overlay.html",
              "tests/repo/test_review_output.py"}
    marking = {path.relative_to(ROOT).as_posix() for path in code_audit.files_to_read(ROOT)
               if path.suffix in {".py", ".html", ".js"}
               and 'id="mk-data"' in path.read_text(encoding="utf-8", errors="replace")}
    assert marking <= owners
    overlay = ["tools/review_output.py", "tools/review_overlay.html"]
    assert not offline_policy.scan(ROOT, overlay)
    for path in overlay:
        file = ROOT / path
        assert not code_audit.findings_in_file(ROOT, file.read_bytes(), path, file.suffix)
