"""Review a Study offline without changing a publication or losing comments."""

import json
from pathlib import Path

import pytest

from tools import offline_policy


def _files(folder: Path) -> dict[Path, bytes]:
    return {file.relative_to(folder): file.read_bytes()
            for file in folder.rglob("*") if file.is_file()}


def test_mark_links_copies_of_both_runs_and_keeps_notes_and_evidence(tmp_path: Path) -> None:
    from tools.review_output import mark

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
    from tools.review_output import collect

    first = "run-explore-first-1/report-1/errors.html"
    library = "run-explore-first-1/report-1/library.html"
    second = "run-explore-second-1/report-1/errors.html"
    exports = []
    for minute, (page, text) in enumerate([
        (first, "Original wording"), (library, "Show units"),
        (second, "Check total"), (first, "Explain café counts"),
    ]):
        time = f"2026-01-01T10:0{minute}:00Z"
        comment = {"id": "1", "section": "counts-by-site", "artifact": "table:totals",
                   "key": "artifact:table:totals:2", "row": "test-9",
                   "text": text, "time": time}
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
    assert "artifact:table:totals:2" in markdown
    assert "#test-9" in markdown
    with pytest.raises(FileExistsError):
        collect(exports[:1], output)
    assert output.read_text(encoding="utf-8") == markdown
