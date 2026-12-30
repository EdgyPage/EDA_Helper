"""Review a Study offline without changing a publication or losing comments."""

import copy
import json
import re
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from typing import NamedTuple

import pandas as pd
import pytest

from eda_helper import example as example_data
from eda_helper import intervals, reader_notes
from eda_helper.page import (ArticleSection, article, citation_chip, collapsed, figure,
                             page as render_page)
from eda_helper.records import ArtifactData
from eda_helper.report_history import published_folder
from eda_helper.run_file import read_run_file
from tools import code_audit, local_paths, offline_policy, review_output
from tools.export_main import git
from tools.review_output import AUTHORS, collect, main, mark

ROOT = Path(__file__).resolve().parents[2]
OVERLAY_DATA = re.compile(
    r'<script type="application/json" id="reader-notes-data">(.*?)</script>', re.DOTALL)
PAGE = "run-explore-first-1/report-abcd1234/errors.html"
OTHER = "run-explore-first-1/report-abcd1234/library.html"
POINTER = re.compile(r"eda_helper/[\w/]+\.py:\d+")

sys.path.insert(0, str(ROOT / "tests" / "toolbox"))

import explore_walks  # noqa: E402  (tests/toolbox, put on the path above)


def _files(folder: Path) -> dict[Path, bytes]:
    return {file.relative_to(folder): file.read_bytes()
            for file in folder.rglob("*") if file.is_file()}


def test_an_id_written_in_a_folder_of_the_toolbox_is_found_at_its_path() -> None:
    """Such as the run log's file, which `run_log/log.py` writes."""
    text = (ROOT / "eda_helper/run_log/log.py").read_text(encoding="utf-8")
    line = text[:text.index('"run-log.csv"')].count("\n") + 1
    assert f"eda_helper/run_log/log.py:{line}" in review_output._locations()["run-log.csv"]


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
            assert "Save to file" in html
            assert reader_notes.page_name_of(html) == path.as_posix()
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
    assert not (ROOT / "tools/review_overlay.html").exists()
    owners = {"eda_helper/reader_notes.py", "eda_helper/reader_notes.html",
              "tests/repo/test_review_output.py", "tests/toolbox/test_reader_notes.py"}
    marking = {path.relative_to(ROOT).as_posix() for path in code_audit.files_to_read(ROOT)
               if path.suffix in {".py", ".html", ".js"}
               and 'id="reader-notes-data"' in path.read_text(encoding="utf-8",
                                                              errors="replace")}
    assert marking <= owners
    overlay = ["tools/review_output.py", "eda_helper/reader_notes.py",
               "eda_helper/reader_notes.html"]
    assert not offline_policy.scan(ROOT, overlay)
    for path in overlay:
        file = ROOT / path
        assert not code_audit.findings_in_file(ROOT, file.read_bytes(), path, file.suffix)


# --- A prototype, and the feedback saved in it ------------------------------------------------


def _saved(folder: Path, name: str, page: str, text: str, minute: int = 0) -> None:
    """Save one note on `page` in `folder`, as the overlay's file of the page holds it."""
    note = {"id": "c1", "page": page, "anchor": "lineage", "quote": "Read once.",
            "kind": "wording", "text": text, "author": "user", "view": "", "round": 1,
            "source": "eda_helper/report.py:12 (confident)", "artifact": ""}
    (folder / name).write_text(json.dumps(
        {"report": page, "saved": f"2026-12-26T10:{minute:02}:00Z", "review": "r1",
         "sections": ["lineage"], "comments": [note]}), encoding="utf-8")


def test_one_command_makes_a_dated_prototype_of_a_study(tmp_path: Path) -> None:
    study = _reviewed_study(tmp_path)
    before = _files(study)
    root = tmp_path / "root"
    start = review_output.prototype(root, "orders", "Is the headline <clear>?", study)
    made = start.parent
    assert start == root / "Prototype" / f"{date.today().isoformat()}-orders" / "index.html"
    assert (made / "feedback").is_dir()
    index = start.read_text(encoding="utf-8")
    assert "Is the headline &lt;clear&gt;?" in index
    assert "feedback/" in index
    for page in (PAGE, OTHER, "run-explore-first-1/overview.html"):
        assert f'href="{page}"' in index
        assert reader_notes.page_name_of((made / page).read_text(encoding="utf-8")) == page
    # What only development needs: the kinds of comment, the round and where text came from.
    data = json.loads(OVERLAY_DATA.search((made / PAGE).read_text(encoding="utf-8"))[1])
    assert data["kinds"] == list(review_output.KINDS)
    assert "round" in data
    assert POINTER.search(data["sources"]["lineage"])
    assert not offline_policy.scan(made)
    assert _files(study) == before
    held = _files(made)
    with pytest.raises(FileExistsError):
        review_output.prototype(root, "orders", "Again", study)
    assert _files(made) == held


def test_a_prototype_lists_its_design_variants_apart_to_compare(tmp_path: Path) -> None:
    root, (first, second) = _variants(tmp_path, ["a", "b"])
    start = review_output.prototype(root, "cards", "Which card reads faster?", first, second)
    index = start.read_text(encoding="utf-8")
    for name in ("a", "b"):
        assert f'href="{name}/{SHIFTS}"' in index
        html = (start.parent / name / SHIFTS).read_text(encoding="utf-8")
        assert f"Design {name} words." in html
        assert reader_notes.page_name_of(html) == f"{name}/{SHIFTS}"


def test_one_command_reads_a_prototypes_feedback_into_the_effort(tmp_path: Path) -> None:
    study = _reviewed_study(tmp_path)
    made = review_output.prototype(tmp_path / "root", "orders", "Clear?", study).parent
    _saved(made / "feedback", "old.json", PAGE, "Superseded words.")
    _saved(made / "feedback", "new.json", PAGE, "Name the source file.", minute=5)
    _saved(made / "feedback", "library.json", OTHER, "Show the units.")
    effort = tmp_path / "root/.scratch/a-map"
    effort.mkdir(parents=True)
    written = review_output.read_feedback(made, effort)
    assert written.is_relative_to(effort)
    assert made.name in written.as_posix()
    markdown = written.read_text(encoding="utf-8")
    assert "Superseded words." not in markdown
    for page, text in [(PAGE, "Name the source file."), (OTHER, "Show the units.")]:
        part = _part(markdown, page)
        assert text in part
        assert "> Read once." in part
        assert "eda_helper/report.py:12 (confident)" in part


def test_feedback_gives_a_note_s_earlier_wordings(tmp_path: Path) -> None:
    # Opening a file in the overlay keeps the wording it replaces in the note's `earlier`.
    study = _reviewed_study(tmp_path)
    made = review_output.prototype(tmp_path / "root", "orders", "Clear?", study).parent
    _saved(made / "feedback", "notes.json", PAGE, "Name the source file.")
    saved = made / "feedback/notes.json"
    data = json.loads(saved.read_text(encoding="utf-8"))
    data["comments"][0]["earlier"] = [{"quote": "", "text": "Say where from.", "time": ""}]
    saved.write_text(json.dumps(data), encoding="utf-8")
    effort = tmp_path / "root/.scratch/a-map"
    effort.mkdir(parents=True)
    part = _part(review_output.read_feedback(made, effort).read_text(encoding="utf-8"), PAGE)
    assert part.index("Name the source file.") < part.index("Earlier wording: Say where from.")


def test_feedback_from_a_prototype_with_no_saved_notes_says_so(tmp_path: Path) -> None:
    made = review_output.prototype(tmp_path / "root", "orders", "Clear?",
                                   _reviewed_study(tmp_path)).parent
    effort = tmp_path / "effort"
    effort.mkdir()
    with pytest.raises(ValueError, match="feedback"):
        review_output.read_feedback(made, effort)
    assert list(effort.iterdir()) == []


@pytest.mark.parametrize("typed", [
    "See C:" + "\\Users\\" + "someone\\orders.csv", "Ask pat" + "@" + "orders-team.org",
    "Zebulon asked for this."])
def test_a_path_or_name_typed_in_a_note_is_caught_before_a_file_is_written(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, typed: str) -> None:
    monkeypatch.setattr(local_paths, "own_names", lambda: ("zebulon",))
    made = review_output.prototype(tmp_path / "root", "orders", "Clear?",
                                   _reviewed_study(tmp_path)).parent
    _saved(made / "feedback", "errors.json", PAGE, typed)
    effort = tmp_path / "effort"
    effort.mkdir()
    with pytest.raises(ValueError, match="c1"):
        review_output.read_feedback(made, effort)
    assert not [path for path in effort.rglob("*") if path.is_file()]


def test_a_prototype_and_its_feedback_run_from_the_command_line(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    study = _reviewed_study(tmp_path)
    root = tmp_path / "root"
    (root / ".scratch/a-map").mkdir(parents=True)
    monkeypatch.setattr(review_output, "ROOT", root)
    monkeypatch.setattr(sys, "argv", ["review_output", "prototype", "orders", "Clear?",
                                      str(study)])
    main()
    made, = (root / "Prototype").iterdir()
    _saved(made / "feedback", "errors.json", PAGE, "Name the source file.")
    monkeypatch.setattr(sys, "argv", ["review_output", "feedback", str(made), "a-map"])
    main()
    written, = (root / ".scratch/a-map").rglob("*.md")
    assert "Name the source file." in written.read_text(encoding="utf-8")


def test_the_agents_instructions_point_to_how_a_prototype_is_made() -> None:
    assert "docs/agents/prototypes.md" in (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    text = (ROOT / "docs/agents/prototypes.md").read_text(encoding="utf-8")
    for command in ("tools.review_output prototype", "tools.review_output feedback"):
        assert command in text
    assert "Prototype/" in text and ".scratch/" in text


# --- The persona sweep: render, brief, collect, score --------------------------------------

SWEEP_RUN = "run-explore-orders-1"
SHIFTS = f"{SWEEP_RUN}/report-abcd1234/shifts.html"
SWEEP_OVERVIEW = f"{SWEEP_RUN}/overview.html"
SWEEP_LIBRARY = f"{SWEEP_RUN}/report-abcd1234/library.html"
TOPIC_QUESTION = "When do night orders run late?"
HEADING_LINE = re.compile(r"^#+ (?P<name>.+?) \{#(?P<key>[^{}\s]+)\}$", re.MULTILINE)
BRIEF_LINE = re.compile(r"Read (?P<message>.+?), then write your answers to "
                        r"(?P<answers>.+?)\.\s*$")
VERDICTS = ("right", "wrong", "not found")
SWEEP_TASKS = """
[[task]]
id = "ops-late"
persona = "ops-manager"
request = "What share of night orders run late, in percent?"
answer = 12.5
grade = "number"
tolerance = 0.5
from = "graph:late-share"

[[task]]
id = "ops-shift"
persona = "ops-manager"
request = "Which shift runs late most often?"
answer = "night"
grade = "name"
from = "graph:late-share"

[[task]]
id = "ops-sunday"
persona = "ops-manager"
request = "Does the Report warn about Sunday orders?"
answer = "yes"
grade = "yes-no"
from = "publication.json: findings"

[[task]]
id = "ops-cost"
persona = "ops-manager"
request = "What does one late order cost the site?"
answer = 40
grade = "number"
tolerance = 1
from = "publication.json: costs"

[[task]]
id = "director-fund"
persona = "logistics-director"
request = "Is the night finding reliable enough to fund a fix?"
answer = "yes"
grade = "yes-no"
from = "publication.json: findings"

[[task]]
id = "analyst-rows"
persona = "analyst"
request = "How many orders does the late-share graph draw?"
answer = 400
grade = "number"
tolerance = 0
from = "graph:late-share"
"""


def _late_share() -> ArtifactData:
    svg = ('<svg viewBox="0 0 10 10" role="img"><title>Night 12%</title>'
           '<text x="1" y="9">Shift axis</text></svg>')
    return ArtifactData(id="graph:late-share", kind="graph", title="Late share by shift",
                        caption="Night runs late most often.", n=400,
                        data=pd.DataFrame({"shift": ["day", "night"], "late": [0.08, 0.12]}),
                        svg=svg)


def _findings(warning: str) -> str:
    """A Principal findings list of one finding, `warning` the HTML of its warning."""
    return ('<ol><li><p>Night shifts run late on 12.4% of orders (10.9% to 13.9%). '
            '<a href="report-abcd1234/shifts.html#late-share">See evidence</a></p>'
            f"{warning}</li></ol>")


def _sweep_run(study: Path, run: str, warning: str) -> None:
    """A run of `study` whose overview leads with one finding and its warning, `warning`,
    and whose Report has a Topic page with a figure, a Citation chip, a folded How we know
    and a hidden draft line."""
    folder = study / run / "report-abcd1234"
    (folder / "packet/graph").mkdir(parents=True)
    (folder / "packet/graph/late-share.csv").write_text("shift,late\nday,0.08\nnight,0.12\n",
                                                        encoding="utf-8")
    overview = article([
        ArticleSection(anchor="findings", label="Principal findings",
                       finding=_findings(warning)),
        ArticleSection(anchor="topics", label="Topic index",
                       finding=('<ul><li><a href="report-abcd1234/shifts.html">Shifts</a>'
                                '</li></ul>')),
    ])
    (study / run / "overview.html").write_text(
        render_page("Report overview", f"<h1>Report overview</h1>{overview}", [], []),
        encoding="utf-8")
    artifact = _late_share()
    graph = figure(artifact, "Share of orders", ["packet/graph/late-share.csv"],
                   "<table><tr><td>night</td><td>0.12</td></tr></table>", "From orders.csv")
    chip = citation_chip(artifact, "packet/graph/late-share.csv")
    body = (f"<p>Night orders run late on 12.4% of orders {chip}.</p>{graph}"
            f'{collapsed("How we know", "<p>Shares of 400 orders by shift.</p>")}'
            "<p hidden>Draft wording for later.</p>")
    topic = article([ArticleSection(anchor="late-share", label="Night runs late most often",
                                    finding=body)])
    (folder / "shifts.html").write_text(
        render_page(TOPIC_QUESTION, f"<h1>{TOPIC_QUESTION}</h1>{topic}", [], []),
        encoding="utf-8")


def _sweep_study(tmp_path: Path) -> tuple[Path, Path]:
    """A repo root holding the run's tasks file, and a Study of that one run."""
    root = tmp_path / "root"
    (root / "tools/report_tasks").mkdir(parents=True)
    (root / f"tools/report_tasks/{SWEEP_RUN}.toml").write_text(SWEEP_TASKS, encoding="utf-8")
    study = tmp_path / "study"
    _sweep_run(study, SWEEP_RUN, "<p><strong>Warning</strong> — Few orders on Sundays.</p>")
    return root, study


def _briefed(lines: list[str]) -> dict[str, tuple[Path, Path]]:
    """Each line `brief` printed, by the persona it names: its message and answers files."""
    briefed = {}
    for line in lines:
        assert line.startswith("report-reader | haiku | "), line
        persona = next(name for name in AUTHORS[1:] if name in line)
        found = BRIEF_LINE.search(line)
        assert found, line
        briefed[persona] = Path(found["message"]), Path(found["answers"])
    return briefed


def _answers(shift: str) -> dict[str, str]:
    """Each persona's answers file: the ops manager's has one right number, `shift` as the
    shift, one right yes and one not found, and two comments."""
    return {
        "ops-manager": (
            "## ops-late\n\nAnswer: About 12.4%\n"
            f"Found at: {SHIFTS}#late-share\n"
            "- [question] #late-share: Is late past the promised hour?\n\n"
            f"## ops-shift\n\nAnswer: {shift}\nFound at: {SHIFTS}#late-share\n\n"
            f"## ops-sunday\n\nAnswer: Yes\nFound at: {SWEEP_OVERVIEW}#findings\n\n"
            "## ops-cost\n\nAnswer: Not found. The page gives a 12.4% share, not a cost.\n"
            "Found at: not found\n\n"
            "## Comments\n\n- [missing] #findings: Say what to change on the floor.\n"),
        "logistics-director": (
            "## director-fund\n\nAnswer: Yes, minding the Sunday warning.\n"
            f"Found at: {SWEEP_OVERVIEW}#findings\n\n## Comments\n\n"),
        "analyst": (
            "## analyst-rows\n\nAnswer: 400\n"
            f"Found at: {SHIFTS}#late-share\n\n## Comments\n\n"),
    }


def _verdict(card: str, task: str) -> str:
    """The one verdict the scorecard `card` gives the task `task`."""
    lines = [line for line in card.splitlines() if task in line]
    given = {verdict for line in lines for verdict in VERDICTS
             if verdict in line and not (verdict == "right" and "not found" in line)}
    assert len(given) == 1, (task, lines)
    return given.pop()


def test_render_writes_a_marked_up_page_as_text_with_its_ids_graphs_and_folds(
        tmp_path: Path) -> None:
    _, study = _sweep_study(tmp_path)
    review = tmp_path / "review"
    mark(study, review)
    text = review_output.render(review / SHIFTS)
    assert "#late-share" in text
    assert "[graph: Late share by shift. Night runs late most often" in text
    assert "[folded: How we know]" in text
    assert "Shares of 400 orders by shift." in text
    assert "[folded: The data behind this graph]" in text
    assert "Night orders run late on 12.4% of orders" in text
    assert "graph:late-share" in text
    for unseen in ["Draft wording for later.", "Shift axis", "Download comments", "<"]:
        assert unseen not in text, unseen
    assert review_output.render(review / SHIFTS, "evidence") == text
    assert "#findings" in review_output.render(review / SWEEP_OVERVIEW)


def test_the_sweep_briefs_collects_into_marked_comments_and_scores_each_task(
        tmp_path: Path) -> None:
    root, study = _sweep_study(tmp_path)
    briefed = _briefed(review_output.brief(root, 0, study))
    assert set(briefed) == {"ops-manager", "logistics-director", "analyst"}
    round_folder = root / ".eval-local/report-readability/0"
    message, answers = briefed["ops-manager"]
    assert message.is_relative_to(round_folder) and answers.is_relative_to(round_folder)
    assert "evidence" in message.name
    text = message.read_text(encoding="utf-8")
    for shown in ["ops-late", "What share of night orders run late, in percent?",
                  "ops-cost", SHIFTS, SWEEP_OVERVIEW, "#late-share"]:
        assert shown in text, shown
    for hidden in ["director-fund", "How many orders does the late-share graph draw?",
                   "tolerance", "publication.json: costs", "Draft wording for later."]:
        assert hidden not in text, hidden
    for persona, written in _answers("Day").items():
        briefed[persona][1].write_text(written, encoding="utf-8")

    collected = review_output.collect_answers(root, 0)
    comments = json.loads(collected.read_text(encoding="utf-8"))["comments"]
    assert {comment["text"] for comment in comments} == {
        "Is late past the promised hour?", "Say what to change on the floor."}
    by_text = {comment["text"]: comment for comment in comments}
    question = by_text["Is late past the promised hour?"]
    assert (question["page"], question["anchor"], question["kind"]) == (
        SHIFTS, "late-share", "question")
    missing = by_text["Say what to change on the floor."]
    assert (missing["page"], missing["anchor"], missing["kind"]) == (
        SWEEP_OVERVIEW, "findings", "missing")
    for comment in comments:
        assert set(comment) == set(review_output.FIELDS)
        assert (comment["author"], comment["round"], comment["view"]) == (
            "ops-manager", 0, "evidence")
    assert len({(comment["page"], comment["id"]) for comment in comments}) == len(comments)
    review = tmp_path / "review"
    mark(study, review, comments=collected)
    given = json.loads(_overlay_data(review / SHIFTS))["given"]
    assert [comment["text"] for comment in given] == ["Is late past the promised hour?"]
    assert "Say what to change on the floor." in _overlay_data(review / SWEEP_OVERVIEW)

    card_path = review_output.score(root, 0)
    assert card_path == root / ".scratch/report-readability/reports/0.md"
    card = card_path.read_text(encoding="utf-8")
    assert [_verdict(card, task) for task in ["ops-late", "ops-shift", "ops-sunday", "ops-cost",
                                              "director-fund", "analyst-rows"]] == [
        "right", "wrong", "right", "not found", "right", "right"]
    for named in ["ops-manager", "logistics-director", "analyst", SWEEP_RUN, "evidence",
                  "question", "missing", SHIFTS, SWEEP_OVERVIEW]:
        assert named in card, named
    criteria = _part(card, "criteria")
    for criterion in ["Principal findings", "Headline", "figure", "How we know",
                      "Analyst note", "60 words"]:
        assert criterion in criteria, criterion

    later = _briefed(review_output.brief(root, 1, study))
    for persona, written in _answers("Night").items():
        later[persona][1].write_text(written, encoding="utf-8")
    second = review_output.score(root, 1).read_text(encoding="utf-8")
    assert any("right" in line for line in second.splitlines() if "ops-shift" in line)
    assert "round 0" in second.lower()


def _with_library(study: Path) -> None:
    """Give the sweep's run a long Evidence library page: 3,000 entries, a page an agent reads
    in parts."""
    entries = "".join(f"<p>Entry {number}: late share of night orders by depot and week.</p>"
                      for number in range(3000))
    library = article([ArticleSection(anchor="entries", label="Every Artifact",
                                      finding=entries)])
    (study / SWEEP_LIBRARY).write_text(
        render_page("Evidence library", f"<h1>Evidence library</h1>{library}", [], []),
        encoding="utf-8")


def _page_files(round_folder: Path, study: Path, pages: list[str]) -> dict[str, Path]:
    """Each page's text file in the round's folder, by the page's path: the one file that
    holds the page as `render` writes it in the Evidence view."""
    written = [path for path in round_folder.rglob("*") if path.is_file()
               and path.suffix not in (".html", ".json", ".csv")
               and not path.name.endswith((".message.md", ".answers.md"))]
    files = {}
    for page in pages:
        text = review_output.render(study / page, "evidence").strip()
        holding = [path for path in written
                   if path.read_text(encoding="utf-8").strip() == text]
        assert len(holding) == 1, (page, holding)
        files[page] = holding[0]
    return files


def _index_entries(message: str, round_folder: Path, files: dict[str, Path]) -> dict[str, str]:
    """Each page's entry in the message's page index, by the page's path: the lines from the
    one naming its text file up to the one naming the next page's, as the index gives each
    page as its text file, then its title, headings and words."""
    lines = message.replace("\\", "/").splitlines()
    starts = {}
    for page, path in files.items():
        name = path.relative_to(round_folder).as_posix()
        naming = [number for number, line in enumerate(lines) if name in line]
        assert naming, (page, name)
        starts[page] = naming[0]
    order = sorted(starts, key=starts.get)
    ends = [starts[page] for page in order[1:]] + [len(lines)]
    return {page: "\n".join(lines[starts[page]:end]) for page, end in zip(order, ends)}


def _shows(text: str, number: int) -> bool:
    """Whether `text` shows the whole number `number`, written with or without thousands
    commas."""
    plain = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    return re.search(rf"(?<![\d.]){number}(?!\d)", plain) is not None


def _words(path: Path) -> int:
    """The length in words of the page text file `path`."""
    return len(path.read_text(encoding="utf-8").split())


def test_brief_indexes_the_pages_and_writes_each_page_once_as_its_own_file(
        tmp_path: Path) -> None:
    root, study = _sweep_study(tmp_path)
    _with_library(study)
    briefed = _briefed(review_output.brief(root, 0, study))
    round_folder = root / ".eval-local/report-readability/0"
    pages = [SWEEP_OVERVIEW, SWEEP_LIBRARY, SHIFTS]
    files = _page_files(round_folder, study, pages)
    assert len(set(files.values())) == len(pages)
    message = briefed["ops-manager"][0].read_text(encoding="utf-8")
    for task in ["ops-late", "What share of night orders run late, in percent?", "ops-cost"]:
        assert task in message, task
    entries = _index_entries(message, round_folder, files)
    assert next(iter(entries)) == SWEEP_OVERVIEW
    titles = {SWEEP_OVERVIEW: "Report overview", SWEEP_LIBRARY: "Evidence library",
              SHIFTS: TOPIC_QUESTION}
    for page, entry in entries.items():
        assert page in entry, (page, entry)
        assert titles[page] in entry, (page, entry)
        assert _shows(entry, _words(files[page])), (page, entry)
        headings = HEADING_LINE.findall(files[page].read_text(encoding="utf-8"))
        assert headings, page
        for name, key in headings:
            assert name in entry and f"#{key}" in entry, (page, name, key, entry)
    for page_text in ["Night orders run late on 12.4% of orders", "[graph:", "[folded:",
                      "Shares of 400 orders by shift.", "Entry 2999:", "Draft wording"]:
        assert page_text not in message, page_text
    for persona, (other, _) in briefed.items():
        assert _index_entries(other.read_text(encoding="utf-8"), round_folder, files), persona


def _opened(message: str, round_folder: Path, path: Path) -> str:
    """The page text file `path` as the message's page index names it."""
    name = re.escape(path.relative_to(round_folder).as_posix())
    found = re.search(rf"[^\s`'\"()\[\]<>|]*{name}", message.replace("\\", "/"))
    assert found, path
    return found[0]


def test_score_counts_the_pages_each_agent_opened_and_lists_pages_longest_first(
        tmp_path: Path) -> None:
    root, study = _sweep_study(tmp_path)
    _with_library(study)
    briefed = _briefed(review_output.brief(root, 0, study))
    round_folder = root / ".eval-local/report-readability/0"
    files = _page_files(round_folder, study, [SWEEP_OVERVIEW, SWEEP_LIBRARY, SHIFTS])
    message = briefed["ops-manager"][0].read_text(encoding="utf-8")
    opened = {page: _opened(message, round_folder, path) for page, path in files.items()}
    written = _answers("Night")
    written["ops-manager"] += (f"\n## Pages opened\n\n- {opened[SWEEP_OVERVIEW]}\n"
                               f"- {opened[SHIFTS]}\n")
    written["logistics-director"] += (f"\n## Pages opened\n\n- {opened[SWEEP_OVERVIEW]}\n"
                                      f"- {opened[SWEEP_LIBRARY]}\n")
    for persona, text in written.items():
        briefed[persona][1].write_text(text, encoding="utf-8")
    card = review_output.score(root, 0).read_text(encoding="utf-8")
    words = {page: _words(path) for page, path in files.items()}
    for persona, seen in [("ops-manager", [SWEEP_OVERVIEW, SHIFTS]),
                          ("logistics-director", [SWEEP_OVERVIEW, SWEEP_LIBRARY])]:
        total = sum(words[page] for page in seen)
        rows = [line for line in card.splitlines()
                if persona in line and SWEEP_RUN in line and "evidence" in line
                and _shows(line, total) and _shows(line, 2)]
        assert rows, (persona, total)
    assert any("analyst" in line and "pages opened" in line.lower()
               for line in card.splitlines()), "the analyst opened no listed pages"
    assert "no answer and no comment" not in card, "the pages opened are read as answers"
    names = {page: path.relative_to(round_folder).as_posix() for page, path in files.items()}
    longest_first = sorted(words, key=words.get, reverse=True)
    listed = []
    for page in longest_first:
        at = [number for number, line in enumerate(card.splitlines())
              if (page in line or names[page] in line) and _shows(line, words[page])]
        assert at, (page, words[page])
        listed.append(at[0])
    assert listed == sorted(listed), list(zip(longest_first, listed))


def test_score_cross_checks_that_a_view_folds_a_warning_but_never_hides_it(
        tmp_path: Path) -> None:
    root = tmp_path / "root"
    study = tmp_path / "study"
    (root / "tools/report_tasks").mkdir(parents=True)
    task = SWEEP_TASKS.split("[[task]]")[-1]
    runs = {"run-explore-folded-1": ('<details class="collapsed"><summary>Caveats</summary>'
                                     "<p><strong>Warning</strong> — Few orders on Sundays."
                                     "</p></details>"),
            "run-explore-hidden-1": ("<p hidden><strong>Warning</strong> — Few orders on "
                                     "Sundays.</p>")}
    for run, warning in runs.items():
        _sweep_run(study, run, warning)
        (root / f"tools/report_tasks/{run}.toml").write_text(f"[[task]]{task}",
                                                             encoding="utf-8")
    for line in review_output.brief(root, 0, study):
        found = BRIEF_LINE.search(line)
        assert found, line
        Path(found["answers"]).write_text("## analyst-rows\n\nAnswer: 400\nFound at: not found"
                                          "\n\n## Comments\n\n", encoding="utf-8")
    check = _part(review_output.score(root, 0).read_text(encoding="utf-8"), "Cross-check")
    folded = [line for line in check.splitlines() if "run-explore-folded-1" in line]
    hidden = [line for line in check.splitlines() if "run-explore-hidden-1" in line]
    assert not any("fail" in line.lower() for line in folded), folded
    assert any("fail" in line.lower() for line in hidden), hidden
    assert "Few orders on Sundays." in check


PLAIN_HTML = '<html lang="en">'
VIEWS_HTML = '<html lang="en" data-views="brief decide evidence">'
METHOD = ('<section id="method" data-show="evidence"><h2>Method detail</h2>'
          "<p>Welch's test on 400 orders.</p></section>")


def _viewed(html: str) -> str:
    """The page `html`, declaring D29's three Report views on its `<html>`."""
    assert PLAIN_HTML in html
    return html.replace(PLAIN_HTML, VIEWS_HTML, 1)


def _with_views(study: Path, run: str = SWEEP_RUN) -> None:
    """Make the run's pages declare their views, and give its Topic page a section only the
    Evidence view shows."""
    overview = study / run / "overview.html"
    overview.write_text(_viewed(overview.read_text(encoding="utf-8")), encoding="utf-8")
    topic = study / run / "report-abcd1234/shifts.html"
    html = topic.read_text(encoding="utf-8").replace("</h1>", f"</h1>{METHOD}", 1)
    topic.write_text(_viewed(html), encoding="utf-8")


def _agents(lines: list[str]) -> dict[tuple[str, str], tuple[Path, Path]]:
    """Each line `brief` printed, by the persona it names and the view its message is in: its
    message and answers files."""
    agents = {}
    for line in lines:
        assert line.startswith("report-reader | haiku | "), line
        persona = next(name for name in AUTHORS[1:] if name in line)
        found = BRIEF_LINE.search(line)
        assert found, line
        message = Path(found["message"])
        views = [view for view in review_output.VIEWS if view in message.name]
        assert len(views) == 1, (message.name, views)
        agents[persona, views[0]] = message, Path(found["answers"])
    assert len(agents) == len(lines), lines
    return agents


def _order(text: str, parts: list[str]) -> list[str]:
    """The lines `parts` in the order the text `text` reads them."""
    lines = text.splitlines()
    at = {part: [number for number, line in enumerate(lines) if part in line] for part in parts}
    assert all(len(numbers) == 1 for numbers in at.values()), at
    return sorted(parts, key=lambda part: at[part][0])


def test_render_reads_each_views_shown_parts_open_folds_and_first_parts(
        tmp_path: Path) -> None:
    assert review_output.VIEWS == ("brief", "decide", "evidence")
    body = ("<h1>Views</h1>"
            '<section id="lead"><h2>Lead</h2><p>Shared line.</p>'
            '<p data-show="evidence">Evidence only line.</p>'
            '<p data-show="brief decide">Brief and Decide line.</p>'
            '<details class="collapsed" data-open="brief"><summary>How we know</summary>'
            "<p>Inside the fold.</p></details>"
            '<div><p>Sibling A.</p><p>Sibling B.</p><p data-first="decide">Moved one.</p>'
            '<p>Sibling C.</p><p data-first="decide evidence">Moved two.</p></div></section>'
            f"{METHOD}")
    page = tmp_path / "views.html"
    page.write_text(_viewed(render_page("Views", body, [], [])), encoding="utf-8")
    texts = {view: review_output.render(page, view) for view in review_output.VIEWS}
    for view, text in texts.items():
        assert "Shared line." in text and "## Lead {#lead}" in text, view
        shown = view == "evidence"
        assert ("Evidence only line." in text) is shown, view
        assert ("Brief and Decide line." in text) is not shown, view
        assert ("## Method detail {#method}" in text) is shown, view
        assert ("Welch's test on 400 orders." in text) is shown, view
    brief_lines = texts["brief"].splitlines()
    assert "[folded:" not in texts["brief"]
    assert "How we know" in brief_lines and "Inside the fold." in brief_lines
    for view in ("decide", "evidence"):
        assert "[folded: How we know]" in texts[view], view
        assert "  Inside the fold." in texts[view].splitlines(), view
    siblings = ["Sibling A.", "Sibling B.", "Moved one.", "Sibling C.", "Moved two."]
    assert _order(texts["brief"], siblings) == siblings
    assert _order(texts["decide"], siblings) == [
        "Moved one.", "Moved two.", "Sibling A.", "Sibling B.", "Sibling C."]
    assert _order(texts["evidence"], siblings) == [
        "Moved two.", "Sibling A.", "Sibling B.", "Moved one.", "Sibling C."]


def test_render_shows_a_page_without_views_the_same_in_every_view(tmp_path: Path) -> None:
    _, study = _sweep_study(tmp_path)
    review = tmp_path / "review"
    mark(study, review)
    for page in [SHIFTS, SWEEP_OVERVIEW]:
        evidence = review_output.render(review / page, "evidence")
        for view in review_output.VIEWS:
            assert review_output.render(review / page, view) == evidence, (page, view)


def test_render_reads_a_badge_as_a_bracketed_word_and_a_link_with_its_target(
        tmp_path: Path) -> None:
    target = "report-sf5fdvnq/packet/test/grid-order_value-priority-welch_anova.json"
    chip = citation_chip(_late_share(), "packet/graph/late-share.csv")
    body = ('<h1>Tests</h1><section id="tests"><h2>Tests run</h2>'
            '<p><span class="badge primary">Primary</span>order_value</p>'
            f'<p><a href="{target}">See evidence</a></p>'
            '<p><a href="#tests">Back to the tests</a></p>'
            f"<p>Night orders run late {chip}.</p></section>")
    page = tmp_path / "tests.html"
    page.write_text(render_page("Tests", body, [], []), encoding="utf-8")
    text = review_output.render(page)
    assert "[Primary] order_value" in text
    assert f"See evidence ({target})" in text
    assert "Back to the tests (#tests)" in text
    assert "[cite: graph:late-share]" in text
    assert "late-share.csv" not in text


def test_brief_briefs_each_persona_on_its_own_view_and_the_analyst_on_all_three(
        tmp_path: Path) -> None:
    root, study = _sweep_study(tmp_path)
    _with_views(study)
    agents = _agents(review_output.brief(root, 0, study))
    assert set(agents) == {("ops-manager", "brief"), ("logistics-director", "decide"),
                           ("analyst", "brief"), ("analyst", "decide"),
                           ("analyst", "evidence")}
    messages = {key: paths[0].read_text(encoding="utf-8") for key, paths in agents.items()}
    for view in review_output.VIEWS:
        message = messages["analyst", view]
        assert "How many orders does the late-share graph draw?" in message, view
        assert "ops-late" not in message and "director-fund" not in message, view
    assert "ops-late" in messages["ops-manager", "brief"]
    assert "director-fund" in messages["logistics-director", "decide"]
    assert "#method" in messages["analyst", "evidence"]
    for key in [("ops-manager", "brief"), ("logistics-director", "decide"),
                ("analyst", "brief"), ("analyst", "decide")]:
        assert "#method" not in messages[key], key

    plain_root, plain_study = _sweep_study(tmp_path / "plain")
    plain = _agents(review_output.brief(plain_root, 0, plain_study))
    assert set(plain) == {(persona, "evidence") for persona in review_output.PERSONAS}


def test_score_cross_check_fails_a_view_whose_data_show_hides_a_principal_finding(
        tmp_path: Path) -> None:
    root, study = _sweep_study(tmp_path)
    _with_views(study)
    overview = study / SWEEP_OVERVIEW
    html = overview.read_text(encoding="utf-8")
    assert "<li><p>Night shifts" in html
    overview.write_text(html.replace("<li><p>Night shifts",
                                     '<li><p data-show="evidence">Night shifts', 1),
                        encoding="utf-8")
    for (persona, _), (_, answers) in _agents(review_output.brief(root, 0, study)).items():
        answers.write_text(_answers("Night")[persona], encoding="utf-8")
    check = _part(review_output.score(root, 0).read_text(encoding="utf-8"), "Cross-check")
    by_view = {view: [line for line in check.splitlines() if re.search(rf"· {view}\b", line)]
               for view in ("brief", "decide", "evidence")}
    for view in ("brief", "decide"):
        assert any("fail" in line.lower() and SWEEP_OVERVIEW in line
                   and "Night shifts run late on 12.4% of orders" in line
                   for line in by_view[view]), (view, check)
    assert by_view["evidence"], check
    assert not any("fail" in line.lower() for line in by_view["evidence"]), check


def test_report_tasks_keep_one_format_that_grades_without_a_model(tmp_path: Path) -> None:
    committed = sorted((ROOT / "tools/report_tasks").glob("*.toml"))
    assert committed
    for path in committed:
        assert review_output.read_tasks(path), path
    good = SWEEP_TASKS.split("[[task]]")[1]
    for broken in [good.replace('"ops-manager"', '"manager"'),
                   good.replace("tolerance = 0.5\n", ""),
                   good.replace('grade = "number"', 'grade = "guess"'),
                   good.replace('from = "graph:late-share"\n', "")]:
        path = tmp_path / "broken.toml"
        path.write_text(f"[[task]]{broken}", encoding="utf-8")
        with pytest.raises(ValueError):
            review_output.read_tasks(path)


# The baseline's Reports, by the run folder `mark` groups each one's pages under, and where the
# maintainer's run of `study` put the frozen baseline (git-ignored, so only on the computer that
# made it: a worktree names the main checkout's copy in Prototype/BASELINE.txt).
BASELINE_REPORTS = ("run-describe-orders-1", "run-explore-order-value-1",
                    "run-effects-staffing-1")
# The Reports with a judge set: the baseline's, and those that have that set alone. The last two
# are a bakery's, which tests/toolbox/bakery_runs.py adds to the baseline's Study.
JUDGED_REPORTS = (*BASELINE_REPORTS, "run-experiment-channel-and-priority-1",
                  "run-forecast-site-values-1", "run-explore-refunds-1",
                  "run-effects-oven-heat-1")
PAGES_TABLE = ("Saved page", "Round", "View", "Status", "Why", "Decision")
FROZEN_AT = re.compile(r"\bcommit ([0-9a-f]{7,40})\b")
PUBLICATION = "publication.json: "


def _baseline_folder() -> Path:
    pointer = ROOT / "Prototype" / "BASELINE.txt"
    if pointer.is_file():
        return Path(pointer.read_text(encoding="utf-8").strip())
    return ROOT / "Prototype" / "report-readability" / "baseline"


needs_the_baseline = pytest.mark.skipif(
    not (_baseline_folder() / review_output.MADE).is_file(),
    reason="the frozen baseline is git-ignored: only the computer that made it holds it")


def _baseline_rows() -> list[dict[str, str]]:
    """The Prototype pages table's `baseline` rows, by column; a row the table's columns don't
    fit fails, so an edit that breaks the table is not read past."""
    log = (ROOT / ".scratch/report-readability/decisions.md").read_text(encoding="utf-8")
    table = log.split("## Prototype pages", 1)[1]
    rows = [tuple(cell.strip() for cell in line.strip().strip("|").split("|"))
            for line in table.splitlines() if line.startswith("|")]
    assert rows[0] == PAGES_TABLE, rows[0]
    assert all(set(cell) <= set("-:") for cell in rows[1]), rows[1]
    for row in rows[2:]:
        assert len(row) == len(PAGES_TABLE), f"a Prototype pages row of {len(row)} cells: {row}"
    return [dict(zip(PAGES_TABLE, row)) for row in rows[2:] if row[3] == "baseline"]


def test_each_baseline_report_has_its_tasks_for_every_persona() -> None:
    for report in BASELINE_REPORTS:
        path = ROOT / review_output.TASKS / f"{report}.toml"
        assert path.is_file(), f"{report} has no tasks file"
        tasks = review_output.read_tasks(path)
        counts = Counter(task.persona for task in tasks)
        for persona in review_output.PERSONAS:
            assert 3 <= counts[persona] <= 4, (report, persona, counts[persona])


def test_the_prototype_pages_table_freezes_each_baseline_report_at_a_commit() -> None:
    rows = _baseline_rows()
    for report in JUDGED_REPORTS:
        mine = [row for row in rows if report in row["Saved page"]]
        assert len(mine) == 1, f"{report} needs one baseline row in the Prototype pages table"
        assert mine[0]["Saved page"].strip("`").startswith("baseline/"), mine[0]
        assert FROZEN_AT.search(mine[0]["Why"]), f"{report}'s row names no commit"


class _FrozenRun(NamedTuple):
    """A baseline Report as its frozen run holds it: the run's overview, its Report's folder
    and publication.json, and the text a reader sees on its pages."""
    overview: Path
    report: Path
    publication: dict[str, object]

    @classmethod
    def of(cls, run: Path) -> "_FrozenRun":
        report = published_folder(run / "overview.html")
        publication = json.loads((report / "publication.json").read_text(encoding="utf-8"))
        assert isinstance(publication.get("topics"), dict), f"{report}: no topics"
        assert isinstance(publication.get("overview"), dict), f"{report}: no overview"
        return cls(run / "overview.html", report, publication)

    def pages(self) -> list[Path]:
        return [self.overview, *sorted(self.report.glob("*.html"))]

    def packet_text(self) -> str:
        return "\n".join(file.read_text(encoding="utf-8", errors="replace")
                         for file in sorted((self.report / "packet").rglob("*"))
                         if file.is_file() and file.suffix in (".csv", ".json", ".md", ".txt"))

    def pages_of(self, task: review_output.Task) -> list[Path]:
        """The reader's pages the task's `from` sits on: a Topic's page for a publication.json
        key under its Topic, the run's overview for a key under the overview, an Artifact id's
        pages; none where the key is under neither."""
        key = _publication_key(task)
        if key is None:
            return [page for page in self.pages()
                    if task.source in page.read_text(encoding="utf-8")]
        parts = key.split(".")
        topics = [part for part in parts if part in self.publication["topics"]]
        if topics:
            return [self.report / f"{topics[0]}.html"]
        if parts[0] in ("overview", *self.publication["overview"]):
            return [self.overview]
        return []


def _publication_key(task: review_output.Task) -> str | None:
    """The task's `from` as a dotted publication.json key, or None for an Artifact id."""
    if task.source.startswith(PUBLICATION):
        return task.source.removeprefix(PUBLICATION)
    return None


def _publication_has(data: object, key: str) -> bool:
    """Whether `key`, dotted, names a value somewhere in the publication.json `data`."""
    def resolves(start: object) -> bool:
        for part in key.split("."):
            if not isinstance(start, dict) or part not in start:
                return False
            start = start[part]
        return True
    stack = [data]
    while stack:
        item = stack.pop()
        if resolves(item):
            return True
        if isinstance(item, dict):
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
    return False


# The judge set (D32): the kinds of task that need a careful reading. The comment line right
# above each [[task]] of a judge file names its one kind, `# <kind>: <why>`.
JUDGE = "judge"
JUDGE_KINDS = ("held or not", "how sure", "contradiction", "two pages", "trap", "next step",
               "why", "switch")
KIND_LINE = re.compile(rf"# (?P<kind>{'|'.join(JUDGE_KINDS)}):")
STRESS = "stress"
STRESS_KINDS = ("decide", "combine", "beyond", "conflict", "cold", "follow-up", "deep",
                "across")
# The stress kinds whose answer a reader works out from two places, which no one page holds.
WORKED_OUT = ("combine", "across")


def _judge_file(report: str, task_set: str = JUDGE) -> Path:
    """The tasks file of the set `task_set` of the baseline Report `report`, which it must
    have."""
    path = ROOT / review_output.TASKS / f"{report}.{task_set}.toml"
    assert path.is_file(), f"{report} has no {task_set} set"
    return path


def _baseline_tasks(report: str) -> list[review_output.Task]:
    """Every set of the frozen Report `report`'s tasks, as a message lists them."""
    tasks = review_output._tasks_of(ROOT, report)
    sets = {review_output.FIND, JUDGE, STRESS} if report in BASELINE_REPORTS else {JUDGE}
    assert {task.task_set for task in tasks} == sets, report
    return tasks


def _answer_text(task: review_output.Task, pages: list[Path], packet: str,
                 views: tuple[str, ...] = (review_output.DEFAULT_VIEW,)) -> str:
    """What a reader of `task` reads its answer in: the pages `pages` as each view of `views`
    shows them, and for the analyst the packet `packet` too."""
    seen = "\n".join(review_output.render(page, view) for page in pages for view in views)
    return f"{seen}\n{packet}" if task.persona == "analyst" else seen


def _kinds_named(path: Path, kind_line: re.Pattern = KIND_LINE) -> list[str | None]:
    """The kind each [[task]] of the tasks file `path` names, in order, from the first line of
    the comments right above it; None where those comments name no kind."""
    kinds: list[str | None] = []
    first_comment: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped == "[[task]]":
            found = kind_line.match(first_comment) if first_comment else None
            kinds.append(found["kind"] if found else None)
        if not stripped.startswith("#"):
            first_comment = None
        elif first_comment is None:
            first_comment = stripped
    return kinds


def test_each_baseline_report_has_judge_tasks_of_four_kinds_for_every_persona() -> None:
    """D32, D33, D47: three to twelve judge tasks for each persona on each Report, each naming
    its kind; a persona's together use four of the eight kinds, and each Report gives each
    persona a switch into a view deeper than its own (the analyst, who reads all three, any
    view)."""
    kinds_of: dict[str, set[str]] = {persona: set() for persona in review_output.PERSONAS}
    for report in JUDGED_REPORTS:
        path = _judge_file(report)
        tasks = review_output.read_tasks(path, JUDGE)
        kinds = _kinds_named(path)
        assert len(kinds) == len(tasks), path
        counts = Counter(task.persona for task in tasks)
        for task, kind in zip(tasks, kinds):
            where = f"{path.name}, task {task.id}"
            assert kind is not None, f"{where}: its comment line names none of {JUDGE_KINDS}"
            kinds_of[task.persona].add(kind)
            assert (kind == "switch") == (task.switch_to is not None), (
                f"{where}: a switch task, and only a switch task, gives switch_to")
            if task.switch_to is not None and task.persona != "analyst":
                own = review_output.PERSONA_VIEWS[task.persona][0]
                assert (review_output.VIEWS.index(task.switch_to)
                        > review_output.VIEWS.index(own)), f"{where}: switch_to is not deeper"
        for persona in review_output.PERSONAS:
            assert 3 <= counts[persona] <= 12, (report, persona, counts[persona])
            assert any(task.persona == persona and task.switch_to for task in tasks), (
                f"{report}: {persona} has no switch task")
    for persona, kinds in kinds_of.items():
        assert len(kinds) >= 4, (persona, sorted(kinds))


@needs_the_baseline
def test_every_baseline_task_grades_right_against_its_frozen_run() -> None:
    """Each task of every set, find, judge and stress, has its `from` resolve on a reader's
    page, of its Report or of one it compares with, and each number or name answer is on the
    pages its `from` sits on (for the analyst, or in the packet), graded as a reader's answer
    is; a follow-up's, which may sit in the packet alone, for any persona. A yes-no answer is
    the reader's judgement, which no text holds, and a stress answer worked out from two places
    is on no one page: of those, only the `from` is checked."""
    baseline = _baseline_folder()
    made = json.loads((baseline / review_output.MADE).read_text(encoding="utf-8"))
    for row in _baseline_rows():
        if any(report in row["Saved page"] for report in JUDGED_REPORTS):
            assert made["commit"].startswith(FROZEN_AT.search(row["Why"])[1]), row
    for report in JUDGED_REPORTS:
        frozen = _FrozenRun.of(baseline / "practice" / report)
        packet = frozen.packet_text()
        kinds = _stress_kinds(report)
        unfigured = False
        for task in _baseline_tasks(report):
            where = f"{report}, {task.task_set} task {task.id}"
            key = _publication_key(task)
            if key is not None:
                assert _publication_has(frozen.publication, key), where
            runs = [frozen, *(_FrozenRun.of(baseline / "practice" / name)
                              for name in task.also)]
            pages = _pages_of_any(runs, task)
            assert pages, f"{where}: its from is on none of the Report's pages"
            unfigured |= any("<figure" not in page.read_text(encoding="utf-8")
                             for page in pages)
            kind = kinds.get(task.id) if task.task_set == STRESS else None
            if task.grade == "yes-no" or kind in WORKED_OUT:
                continue
            seen = _answer_text(task, pages, packet)
            if kind == "follow-up":
                seen = f"{seen}\n{packet}"
            assert review_output._verdict_of(task, seen) == "right", (
                f"{where}: the pages its from sits on do not hold its answer")
        assert unfigured or report not in BASELINE_REPORTS, (
            f"{report}: no task sits on a page that draws no figure")


def _stress_kinds(report: str) -> dict[str, str]:
    """The kind of each stress task of the frozen Report `report`, by the task's id; none for a
    Report with no stress set."""
    if report not in BASELINE_REPORTS:
        return {}
    path = _judge_file(report, STRESS)
    return {task.id: kind for task, kind in zip(review_output.read_tasks(path, STRESS),
                                                _kinds_named(path, STRESS_KIND_LINE))
            if kind is not None}


def _pages_of_any(runs: list["_FrozenRun"], task: review_output.Task) -> list[Path]:
    """The pages its `from` sits on, in the first of the runs `runs` it sits on at all."""
    for run in runs:
        pages = run.pages_of(task)
        if pages:
            return pages
    return []


def _assert_a_follow_up(task: review_output.Task, pages: list[Path], packet: str,
                        where: str) -> None:
    """D35: a follow-up's answer is not in its persona's own view of the pages its `from` sits
    on, and is in the Evidence view of them or in the packet: the Report holds it, past what
    the persona's view summarises."""
    own = review_output.PERSONA_VIEWS[task.persona]
    seen = "\n".join(review_output.render(page, view) for page in pages for view in own)
    assert review_output._verdict_of(task, seen) != "right", (
        f"{where}: a follow-up its persona's own view already answers")
    deeper = "\n".join(review_output.render(page, "evidence") for page in pages)
    assert review_output._verdict_of(task, f"{deeper}\n{packet}") == "right", (
        f"{where}: neither the Evidence view nor the packet holds its answer")


@needs_the_baseline
def test_every_judge_and_stress_answer_is_reachable_in_its_personas_view() -> None:
    """Each judge and stress task's `from` sits on a frozen page, of its Report or of one it
    compares with, and each number or name answer is in the view the persona finds it in: the
    one its switch_to names, else the persona's own (the analyst's three, with the packet). A
    follow-up's is past its persona's own view (`_assert_a_follow_up`); an answer worked out
    from two places is on no one page, so only its `from` is checked."""
    practice = _baseline_folder() / "practice"
    for report in JUDGED_REPORTS:
        run = _FrozenRun.of(practice / report)
        packet = run.packet_text()
        kinds = _stress_kinds(report)
        for task in [task for task in _baseline_tasks(report)
                     if task.task_set != review_output.FIND]:
            where = f"{report}, task {task.id}"
            kind = kinds.get(task.id) if task.task_set == STRESS else None
            runs = [run, *(_FrozenRun.of(practice / name) for name in task.also)]
            pages = _pages_of_any(runs, task)
            assert pages, f"{where}: its from is on none of the frozen pages"
            if task.grade == "yes-no" or kind in WORKED_OUT:
                continue
            if kind == "follow-up":
                _assert_a_follow_up(task, pages, packet, where)
                continue
            views = ((task.switch_to,) if task.switch_to
                     else review_output.PERSONA_VIEWS[task.persona])
            seen = _answer_text(task, pages, packet, views)
            assert review_output._verdict_of(task, seen) == "right", (
                f"{where}: the {'/'.join(views)} view does not hold its answer")


def test_the_report_reader_brief_names_three_personas_on_haiku() -> None:
    brief = (ROOT / ".claude/agents/report-reader.md").read_text(encoding="utf-8")
    front = brief.split("---")[1]
    for line in ["name: report-reader", "model: haiku", "tools: Read, Write"]:
        assert line in front, line
    words = brief.lower()
    for persona, budget, question in [
            ("ops-manager", "5 minutes", "what do i change on the floor?"),
            ("logistics-director", "15 minutes", "what is reliable enough to fund?"),
            ("analyst", "an hour", "what is the evidence, and what do i run next?")]:
        part = _part(brief, persona)
        assert budget in part.lower() and question in part.lower(), persona
    for rule in ["found at:", "## comments", "not found", "once"]:
        assert rule in words, rule


def test_the_report_reader_brief_opens_pages_from_the_index_one_at_a_time() -> None:
    brief = (ROOT / ".claude/agents/report-reader.md").read_text(encoding="utf-8")
    words = " ".join(brief.lower().split())
    for rule in ["message file first", "index", "offset", "limit", "round's folder",
                 "run nothing", "## pages opened", "in order, once", "data packet",
                 "only when no page answers"]:
        assert rule in words, rule
    for gone in ["no other file", "=== page", "read the message file, once"]:
        assert gone not in words, gone


# The baseline's runs but its explore run, which the full walks cover, by run folder: each with
# the Run file edit the end-to-end walks give it, which `study` reads from the same place. The
# orders are prepared as the README tutorial prepares them, its Split's seed fixed, so the
# baseline is the same each time it is made.
BASELINE_BUT_EXPLORE = {
    "run-prepare-orders-1": explore_walks.tutorial_edit("split"),
    "run-prepare-staffing-1": explore_walks.name_the_staffing,
    "run-describe-orders-1": explore_walks.name_described_orders,
    "run-effects-staffing-1": explore_walks.estimate_staffing,
}


def test_study_makes_the_baseline_runs_with_the_walks_settings_marks_and_records_them(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # A small Study: a tenth of the example's orders, the bootstraps at the walks' resamples,
    # and no explore run.
    monkeypatch.setattr(example_data, "QUIET_DAY_ORDERS",
                        {site: orders / 10
                         for site, orders in example_data.QUIET_DAY_ORDERS.items()})
    monkeypatch.setattr(intervals, "RESAMPLES", explore_walks.RESAMPLES)
    folder = tmp_path / "baseline"
    made = review_output.study(folder, explore=False)

    assert made == folder / "made.json"
    record = json.loads(made.read_text(encoding="utf-8"))
    head = git(ROOT, "rev-parse", "HEAD")
    assert record["commit"] == head
    datetime.fromisoformat(record["date"])
    runs = [Path(folder, run) for run in record["runs"]]
    assert sorted(run.name for run in runs) == sorted(BASELINE_BUT_EXPLORE)
    review = folder / "review"
    assert (review / "index.html").is_file()
    for run in runs:
        overview = run / "overview.html"
        report = published_folder(overview)
        assert report != run, f"{run.name} has no Report"
        pages = sorted(page.name for page in report.glob("*.html"))
        assert pages, f"{run.name}'s Report has no pages"
        marked = review / run.name
        assert (marked / "overview.html").is_file(), run.name
        assert sorted(page.name for page in (marked / report.name).glob("*.html")) == pages
        content = read_run_file(run / "run.json")
        edited = copy.deepcopy(content)
        BASELINE_BUT_EXPLORE[run.name](edited)
        assert edited == content, f"{run.name} was not made with the walks' settings"


def test_study_runs_from_the_command_line(tmp_path: Path,
                                          monkeypatch: pytest.MonkeyPatch) -> None:
    called = []

    def made(folder: Path, **settings: object) -> Path:
        called.append((folder, settings))
        return folder / "made.json"

    monkeypatch.setattr(review_output, "study", made)
    monkeypatch.setattr(sys, "argv", ["review_output", "study", str(tmp_path / "baseline")])
    main()
    monkeypatch.setattr(sys, "argv", ["review_output", "study", "--every-workflow",
                                      str(tmp_path / "every")])
    main()
    assert called == [(tmp_path / "baseline", {"every_workflow": False}),
                      (tmp_path / "every", {"every_workflow": True})]


def test_study_is_the_one_way_to_make_a_review_study() -> None:
    assert not (ROOT / "tools" / "review_study.py").exists()
    # Every full walk on the prepared orders is one `study --every-workflow` can run.
    assert set(review_output.EVERY_WORKFLOW) == set(explore_walks.ORDERS_RUNS)


def test_a_number_answer_reads_the_pages_minus_sign_as_a_minus() -> None:
    # The Report writes a negative number with U+2212, as in "−0.9"; read as 0.9 it would
    # grade a fall as a rise.
    task = review_output.Task(id="t", persona="analyst", request="", answer=-0.9,
                              grade="number", tolerance=0.05, source="graph:g")
    assert review_output._verdict_of(task, "\u22120.9 percentage points") == "right"
    assert review_output._verdict_of(task, "-0.9") == "right"
    assert review_output._verdict_of(task, "0.9") == "wrong"


# Ticket 11: the sweep compares design variants, each a Study folder named for its folder, and
# briefs every persona on every view of each with --every-view (D32); a task may switch views
# (D33), and the scorecard lists what breaks a switch between two views of a page.
PAGE_FILE = re.compile(r"`([^`\n]+?\.txt)`")
TASK_HEADING = re.compile(r"^#{2,3} ")
JUDGE_TASKS = """
[[task]]
id = "ops-hold"
persona = "ops-manager"
request = "Does the night finding hold, given the Sunday warning?"
answer = "yes"
grade = "yes-no"
from = "publication.json: findings"
"""
SWITCH_TASK = """
[[task]]
id = "ops-method"
persona = "ops-manager"
request = "Which test compared the shifts?"
answer = "Welch"
grade = "name"
from = "graph:late-share"
switch_to = "evidence"
"""
OPS_TASKS = ("ops-late", "ops-shift", "ops-sunday", "ops-cost")


def _design(name: str) -> str:
    """A section only the design variant `name` holds."""
    return f'<section id="design"><h2>Design {name}</h2><p>Design {name} words.</p></section>'


def _variants(tmp_path: Path, names: list[str]) -> tuple[Path, list[Path]]:
    """A repo root holding the run's tasks file, and one Study per design variant, each a
    folder named `names`' entry holding the sweep's run with views, its Topic page holding a
    section of its own."""
    root = tmp_path / "root"
    (root / "tools/report_tasks").mkdir(parents=True)
    (root / f"tools/report_tasks/{SWEEP_RUN}.toml").write_text(SWEEP_TASKS, encoding="utf-8")
    folders = []
    for name in names:
        study = tmp_path / name
        _sweep_run(study, SWEEP_RUN, "<p><strong>Warning</strong> — Few orders on Sundays.</p>")
        _with_views(study)
        topic = study / SHIFTS
        html = topic.read_text(encoding="utf-8")
        topic.write_text(html.replace(METHOD, METHOD + _design(name)), encoding="utf-8")
        folders.append(study)
    return root, folders


def _round_agents(root: Path, round_number: int) -> list[dict[str, object]]:
    """Each agent round.json records for the round `round_number`."""
    record = root / f".eval-local/report-readability/{round_number}/round.json"
    return json.loads(record.read_text(encoding="utf-8"))["agents"]


def _named_files(message: str) -> list[Path]:
    """Each page text file the message `message` names."""
    return [Path(name) for name in PAGE_FILE.findall(message)]


def _names(text: str, variant: str) -> bool:
    """Whether `text` names the variant `variant` as a word of its own."""
    return re.search(rf"(?<![\w-]){re.escape(variant)}(?![\w-])", text) is not None


def _tables(markdown: str) -> list[dict[str, str]]:
    """Each row of each Markdown table in `markdown`, by its table's headers."""
    rows = []
    header = None
    for line in markdown.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
        elif any(cell.strip("-: ") for cell in cells):
            rows.append(dict(zip(header, cells)))
    return rows


def _is_variant(cell: str, variant: str) -> bool:
    """Whether the table cell `cell` names the variant `variant`."""
    return cell.strip("`* ").lower().removeprefix("variant ").strip() == variant


def _set_counts(markdown: str, persona: str, task_set: str,
                variant: str | None = None) -> set[tuple[int, ...]]:
    """Each count of right, wrong and not found the tables of `markdown` give the persona's
    tasks of the set `task_set`, of the variant `variant` if given: from a row naming the set,
    under Right, Wrong and Not found, or from a row's columns naming the set and a verdict."""
    found = set()
    for row in _tables(markdown):
        if persona not in row.values():
            continue
        if variant is not None and not any(_is_variant(cell, variant) for cell in row.values()):
            continue
        if task_set in row.values():
            columns = {header.lower(): cell for header, cell in row.items()}
            if all(verdict in columns for verdict in VERDICTS):
                found.add(tuple(int(columns[verdict]) for verdict in VERDICTS))
            continue
        by_verdict = {verdict: [cell for header, cell in row.items()
                                if task_set in header.lower()
                                and header.lower().endswith(verdict)]
                      for verdict in VERDICTS}
        if all(len(cells) == 1 for cells in by_verdict.values()):
            found.add(tuple(int(by_verdict[verdict][0]) for verdict in VERDICTS))
    return found


def _heading_part(card: str, word: str) -> str:
    """The scorecard's one part, of the highest level, whose heading holds `word` in any
    case, with the parts beneath it."""
    headings = [line for line in card.splitlines()
                if line.startswith("#") and word in line.lower()]
    assert headings, word
    level = min(len(line) - len(line.lstrip("#")) for line in headings)
    highest = [line for line in headings if len(line) - len(line.lstrip("#")) == level]
    assert len(highest) == 1, (word, highest)
    return _part(card, highest[0].lstrip("#").strip())


def test_brief_takes_variant_folders_from_the_command_line_with_every_view(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    called = []

    def briefed(root: Path, round_number: int, *folders: Path, **settings: object) -> list[str]:
        called.append((root, round_number, folders, settings))
        return []

    monkeypatch.setattr(review_output, "brief", briefed)
    first, second = tmp_path / "a", tmp_path / "b"
    monkeypatch.setattr(sys, "argv", ["review_output", "brief", "--every-view", "3", str(first),
                                      str(second)])
    main()
    monkeypatch.setattr(sys, "argv", ["review_output", "brief", "3", str(first)])
    main()
    assert called == [(review_output.ROOT, 3, (first, second), {"every_view": True}),
                      (review_output.ROOT, 3, (first,), {"every_view": False})]


def test_brief_every_view_briefs_every_persona_on_every_view_of_each_variant_apart(
        tmp_path: Path) -> None:
    root, folders = _variants(tmp_path, ["b", "c"])
    lines = review_output.brief(root, 0, *folders, every_view=True)
    place = root / ".eval-local/report-readability/0"
    agents = _round_agents(root, 0)
    assert len(lines) == len(agents)
    assert sorted((agent["persona"], agent["view"], agent["variant"]) for agent in agents) == \
        sorted((persona, view, variant) for persona in review_output.PERSONAS
               for view in review_output.VIEWS for variant in ("b", "c"))
    messages = {place / agent["message_file"]: agent for agent in agents}
    assert len({agent["answers_file"] for agent in agents}) == len(agents)
    for line in lines:
        found = BRIEF_LINE.search(line)
        assert found, line
        assert Path(found["message"]) in messages, line
    for path, agent in messages.items():
        variant = agent["variant"]
        other = {"b": "c", "c": "b"}[variant]
        message = path.read_text(encoding="utf-8")
        persona_tasks = [task.split('"')[1] for task in SWEEP_TASKS.split("id = ")[1:]
                         if f'persona = "{agent["persona"]}"' in task]
        for task in persona_tasks:
            assert task in message, (path.name, task)
        files = _named_files(message)
        assert files, path.name
        texts = [file.read_text(encoding="utf-8") for file in files]
        assert any(f"Design {variant} words." in text for text in texts), path.name
        for file, text in zip(files, texts):
            assert f"Design {other} words." not in text, (path.name, file)
            assert _names(file.relative_to(place).as_posix(), variant), (path.name, file)


def test_a_judge_tasks_file_beside_the_find_one_is_briefed_unmarked_and_counted_apart(
        tmp_path: Path) -> None:
    root, study = _sweep_study(tmp_path)
    (root / f"tools/report_tasks/{SWEEP_RUN}.judge.toml").write_text(JUDGE_TASKS,
                                                                    encoding="utf-8")
    briefed = _briefed(review_output.brief(root, 0, study))
    message = briefed["ops-manager"][0].read_text(encoding="utf-8")
    for shown in [*OPS_TASKS, "ops-hold",
                  "Does the night finding hold, given the Sunday warning?"]:
        assert shown in message, shown
    # The message names the round's folder, under this test's own folder, whose name holds
    # "judge"; the sets go unmarked in what the message says.
    said = message.replace(str(tmp_path), "")
    assert "judge" not in said.lower()
    assert re.search(r"\bfind\b", said, re.IGNORECASE) is None
    assert "ops-hold" not in briefed["analyst"][0].read_text(encoding="utf-8")
    written = _answers("Day")
    written["ops-manager"] += ("\n## ops-hold\n\nAnswer: Yes\n"
                               f"Found at: {SWEEP_OVERVIEW}#findings\n")
    for persona, text in written.items():
        briefed[persona][1].write_text(text, encoding="utf-8")
    card = review_output.score(root, 0).read_text(encoding="utf-8")
    assert _verdict(card, "ops-hold") == "right"
    assert _set_counts(card, "ops-manager", "find") == {(2, 1, 1)}
    assert _set_counts(card, "ops-manager", "judge") == {(1, 0, 0)}


def test_score_sets_the_variants_side_by_side_in_the_folders_order_ranking_none(
        tmp_path: Path) -> None:
    root, folders = _variants(tmp_path, ["c", "b"])
    review_output.brief(root, 0, *folders)
    place = root / ".eval-local/report-readability/0"
    agents = _round_agents(root, 0)
    assert {agent["variant"] for agent in agents} == {"b", "c"}
    shift = {"c": "Day", "b": "Night"}
    for agent in agents:
        (place / agent["answers_file"]).write_text(
            _answers(shift[agent["variant"]])[agent["persona"]], encoding="utf-8")

    comments = json.loads(review_output.collect_answers(root, 0).read_text(
        encoding="utf-8"))["comments"]
    assert sorted(comment["round"] for comment in comments) == ["0b", "0b", "0c", "0c"]
    for comment in comments:
        assert set(comment) == set(review_output.FIELDS)
        assert (comment["author"], comment["view"]) == ("ops-manager", "brief")
    for name, study in zip(["c", "b"], folders):
        own = place / f"comments.{name}.json"
        assert {comment["round"] for comment in json.loads(
            own.read_text(encoding="utf-8"))["comments"]} == {f"0{name}"}
        review = tmp_path / f"review-{name}"
        mark(study, review, comments=own)
        marked = " ".join(_overlay_data(page) for page in review.rglob("*.html")
                          if OVERLAY_DATA.search(page.read_text(encoding="utf-8")))
        rounds = re.findall(r'"round":\s*"(0[bc])"', marked)
        assert rounds and set(rounds) == {f"0{name}"}

    card = review_output.score(root, 0).read_text(encoding="utf-8")
    side = _heading_part(card, "variants side by side")
    for word in ["question", "pages opened", "words"]:
        assert word in side.lower(), word
    for word in ["best", "rank", "winner", "better", "worse"]:
        assert word not in side.lower(), word
    rows = _tables(side)
    for persona, views in review_output.PERSONA_VIEWS.items():
        at = {variant: [number for number, row in enumerate(rows) if persona in row.values()
                        and any(_is_variant(cell, variant) for cell in row.values())]
              for variant in ("c", "b")}
        assert len(at["c"]) == len(at["b"]) == len(views), (persona, at)
        assert all(first < then for first, then in zip(at["c"], at["b"])), (persona, at)
    assert _set_counts(side, "ops-manager", "find", "b") == {(3, 0, 1)}
    assert _set_counts(side, "ops-manager", "find", "c") == {(2, 1, 1)}
    task_rows = [row for row in _tables(card) if "ops-late" in row.values()]
    assert len(task_rows) == 2, task_rows
    assert [variant for variant in ("c", "b") for row in task_rows
            if any(_is_variant(cell, variant) for cell in row.values())] == ["c", "b"]
    check = _heading_part(card, "cross-check").splitlines()[1:]
    for variant in ("b", "c"):
        assert any(_names(line, variant) for line in check), (variant, check)


def test_a_switch_task_lists_the_view_it_switches_to_and_is_scored_apart(
        tmp_path: Path) -> None:
    root, study = _sweep_study(tmp_path)
    _with_views(study)
    (root / f"tools/report_tasks/{SWEEP_RUN}.toml").write_text(SWEEP_TASKS + SWITCH_TASK,
                                                               encoding="utf-8")
    agents = _agents(review_output.brief(root, 0, study))
    message = agents["ops-manager", "brief"][0].read_text(encoding="utf-8")
    files = _named_files(message)
    texts = {file: file.read_text(encoding="utf-8") for file in files}
    deeper = [file for file, text in texts.items() if "## Method detail {#method}" in text]
    own = [file for file, text in texts.items()
           if "Night runs late most often" in text and "{#method}" not in text]
    assert len(deeper) == 1 and len(own) == 1, files
    lines = message.replace("\\", "/").splitlines()
    first = next(number for number, line in enumerate(lines) if deeper[0].as_posix() in line)
    heading = max(number for number in range(first) if TASK_HEADING.match(lines[number]))
    region = "\n".join(lines[heading:first + 1])
    assert "ops-method" in region, region
    for other in OPS_TASKS:
        assert other not in region, (other, region)
    director = agents["logistics-director", "decide"][0].read_text(encoding="utf-8")
    assert not any("{#method}" in file.read_text(encoding="utf-8")
                   for file in _named_files(director))

    for (persona, _), (_, answers) in agents.items():
        answers.write_text(_answers("Night")[persona], encoding="utf-8")
    opened = "\n".join(f"- {file}" for file in (own[0], deeper[0]))
    agents["ops-manager", "brief"][1].write_text(
        _answers("Night")["ops-manager"] + "\n## ops-method\n\nAnswer: Welch's test\n"
        f"Found at: {SHIFTS}#method\n\n## Pages opened\n\n{opened}\n", encoding="utf-8")
    card = review_output.score(root, 0).read_text(encoding="utf-8")
    assert _verdict(card, "ops-method") == "right"
    switches = _heading_part(card, "switch task")
    assert "ops-manager" in switches and "evidence" in switches and "brief" in switches
    assert "name no page file" not in card

    broken = tmp_path / "switch.toml"
    broken.write_text(SWITCH_TASK.replace('"evidence"', '"sideways"'), encoding="utf-8")
    with pytest.raises(ValueError):
        review_output.read_tasks(broken)
    good = tmp_path / "good.toml"
    good.write_text(SWITCH_TASK, encoding="utf-8")
    assert review_output.read_tasks(good)


def _blocks(part: str, page: str, pages: list[str]) -> str:
    """Each run of the part's lines that starts at a line naming `page` and stops before the
    next line naming another of `pages`."""
    lines = part.splitlines()
    held = []
    for number, line in enumerate(lines):
        if page not in line:
            continue
        end = next((later for later in range(number + 1, len(lines))
                    if any(other in lines[later] for other in pages if other != page)),
                   len(lines))
        held.extend(lines[number:end])
    return "\n".join(held)


def test_score_lists_what_breaks_a_switch_between_views_and_a_smooth_page(
        tmp_path: Path) -> None:
    root, study = _sweep_study(tmp_path)
    _with_views(study)
    topic = study / SHIFTS
    breaks = ('<section id="steps" data-show="brief evidence"><h2>Next steps</h2>'
              "<p>Call the depot.</p></section>"
              '<section id="depots"><h2>Depots</h2>'
              '<p>Read <a href="#method">the method</a>.</p>'
              '<ol><li>Depot North</li><li>Depot South</li><li data-first="decide">Depot East'
              "</li></ol></section>")
    topic.write_text(topic.read_text(encoding="utf-8").replace(METHOD, METHOD + breaks),
                     encoding="utf-8")
    for (persona, _), (_, answers) in _agents(review_output.brief(root, 0, study)).items():
        answers.write_text(_answers("Night")[persona], encoding="utf-8")
    card = review_output.score(root, 0).read_text(encoding="utf-8")
    part = _heading_part(card, "transition")
    pages = [SWEEP_OVERVIEW, SHIFTS]
    broken = _blocks(part, SHIFTS, pages)
    assert "brief" in broken.lower() and "decide" in broken.lower(), part
    lines = broken.splitlines()
    assert any("steps" in line for line in lines), part
    assert any("link" in line.lower() and "method" in line for line in lines), part
    assert any(re.search("reorder|number", line, re.IGNORECASE) and "depot" in line.lower()
               for line in lines), part
    smooth = _blocks(part, SWEEP_OVERVIEW, pages)
    assert "smooth" in smooth.lower(), part
    for mark_of_a_break in ["steps", "link", "reorder", "method"]:
        assert mark_of_a_break not in smooth.lower(), (mark_of_a_break, part)


def test_a_transition_names_a_long_folds_first_ids_and_counts_the_rest(
        tmp_path: Path) -> None:
    root, study = _sweep_study(tmp_path)
    _with_views(study)
    topic = study / SHIFTS
    entries = "".join(f'<p id="entry-{number}">Entry {number}.</p>' for number in range(1, 13))
    fold = f'<details data-open="decide"><summary>Entries</summary>{entries}</details>'
    topic.write_text(topic.read_text(encoding="utf-8").replace(METHOD, METHOD + fold),
                     encoding="utf-8")
    for (persona, _), (_, answers) in _agents(review_output.brief(root, 0, study)).items():
        answers.write_text(_answers("Night")[persona], encoding="utf-8")
    part = _heading_part(review_output.score(root, 0).read_text(encoding="utf-8"),
                         "transition")
    lines = [line for line in part.splitlines() if "#entry-1" in line]
    assert lines, part
    for line in lines:
        assert "#entry-12" not in line and "9 more" in line, line


STRESS_KIND_LINE = re.compile(rf"# (?P<kind>{'|'.join(STRESS_KINDS)}):")
LINK_IN_REQUEST = re.compile(r"[\w./-]+\.html#[\w:-]+")


def test_each_baseline_report_has_stress_tasks_that_name_their_kind_for_every_persona() -> None:
    """D35: two to four stress tasks for each persona on each Report, each naming one of the
    eight kinds; a persona's together use four kinds or more, a follow-up and an across among
    them. A beyond task asks after a claim the Report doesn't make, so its answer is no; a cold
    task starts the reader at a page and id its request names; an across task, and only one,
    names the other baseline Reports it compares with; and no stress task repeats a find or
    judge task's request."""
    kinds_of: dict[str, set[str]] = {persona: set() for persona in review_output.PERSONAS}
    for report in BASELINE_REPORTS:
        path = _judge_file(report, STRESS)
        tasks = review_output.read_tasks(path, STRESS)
        kinds = _kinds_named(path, STRESS_KIND_LINE)
        assert len(kinds) == len(tasks), path
        others = {task.request for task in review_output._tasks_of(ROOT, report)
                  if task.task_set != STRESS}
        counts = Counter(task.persona for task in tasks)
        for task, kind in zip(tasks, kinds):
            where = f"{path.name}, task {task.id}"
            assert kind is not None, f"{where}: its comment line names none of {STRESS_KINDS}"
            kinds_of[task.persona].add(kind)
            assert task.request not in others, f"{where}: repeats another set's task"
            if kind == "beyond":
                assert (task.grade, task.answer) == ("yes-no", "no"), where
            if kind == "cold":
                assert LINK_IN_REQUEST.search(task.request), f"{where}: names no page and id"
            assert (kind == "across") == bool(task.also), (
                f"{where}: an across task, and only an across task, gives also")
            assert set(task.also) <= set(BASELINE_REPORTS) - {report}, where
        for persona in review_output.PERSONAS:
            assert 2 <= counts[persona] <= 4, (report, persona, counts[persona])
    for persona, kinds in kinds_of.items():
        assert len(kinds) >= 4, (persona, sorted(kinds))
        assert "follow-up" in kinds and "across" in kinds, (persona, sorted(kinds))


# D35: a stress task may compare Reports; its reader's index lists the other Report's pages too.
OTHER_RUN = "run-describe-orders-2"
ACROSS_TASK = f"""
[[task]]
id = "ops-across"
persona = "ops-manager"
request = "Does the other Report find the same night share of late orders as this one?"
answer = "yes"
grade = "yes-no"
from = "graph:late-share"
also = ["{OTHER_RUN}"]
"""


def test_a_task_that_compares_reports_lists_the_other_reports_pages_for_its_reader(
        tmp_path: Path) -> None:
    root, study = _sweep_study(tmp_path)
    _sweep_run(study, OTHER_RUN, "<p><strong>Warning</strong> — Few orders on Mondays.</p>")
    (root / f"tools/report_tasks/{SWEEP_RUN}.stress.toml").write_text(ACROSS_TASK,
                                                                      encoding="utf-8")
    tasks = review_output._tasks_of(root, SWEEP_RUN)
    across = next(task for task in tasks if task.id == "ops-across")
    assert across.also == (OTHER_RUN,)
    assert all(task.also == () for task in tasks if task is not across)
    place = root / ".eval-local/report-readability/0"
    agents = _agents(review_output.brief(root, 0, study))
    ops_message = agents["ops-manager", "evidence"][0].read_text(encoding="utf-8")
    named = [str(path) for path in _named_files(ops_message)]
    assert any(OTHER_RUN in name for name in named), ops_message
    for name in named:
        assert (place / name).is_file(), name
    analyst = agents["analyst", "evidence"][0].read_text(encoding="utf-8")
    assert not any(OTHER_RUN in str(path) for path in _named_files(analyst)), analyst

    missing = tmp_path / "missing.toml"
    missing.write_text(ACROSS_TASK.replace(OTHER_RUN, "run-nowhere-1"), encoding="utf-8")
    (root / f"tools/report_tasks/{SWEEP_RUN}.stress.toml").write_text(
        missing.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(ValueError, match="run-nowhere-1"):
        review_output.brief(root, 1, study)


PACKET_FILE = re.compile(r"`([^`\n]+?\.(?:csv|json))`")


def test_every_reader_is_offered_its_reports_data_packet_after_its_pages(
        tmp_path: Path) -> None:
    """D35: a follow-up's answer may sit only in the Data packet, so every message lists the
    packet's files, copied into the round's folder, after the page index; a reader comparing
    Reports is offered the other Report's packet too."""
    root, study = _sweep_study(tmp_path)
    _sweep_run(study, OTHER_RUN, "<p><strong>Warning</strong> — Few orders on Mondays.</p>")
    (root / f"tools/report_tasks/{SWEEP_RUN}.stress.toml").write_text(ACROSS_TASK,
                                                                      encoding="utf-8")
    agents = _agents(review_output.brief(root, 0, study))
    for (persona, _), (message_file, _) in agents.items():
        message = message_file.read_text(encoding="utf-8")
        files = [Path(name) for name in PACKET_FILE.findall(message)]
        assert files, (persona, message)
        assert message.index("Data packet") > message.index("The Report's pages"), persona
        for file in files:
            assert file.is_file(), file
            assert file.read_text(encoding="utf-8").startswith("shift,late"), file
        assert any(SWEEP_RUN in str(file) for file in files), persona
        assert any(OTHER_RUN in str(file) for file in files) == (persona == "ops-manager"), (
            persona)


def test_score_counts_the_packet_files_a_reader_opened_and_quotes_no_absolute_path(
        tmp_path: Path) -> None:
    """D35 measures who opens the Data packet, so a packet file the reader lists is counted
    for that reader; any other entry is quoted relative to the repo, or by its name alone
    when it lies outside it, since the scorecard is committed and holds no local path."""
    root, study = _sweep_study(tmp_path)
    agents = _agents(review_output.brief(root, 0, study))
    message_file, answers_file = agents["ops-manager", "evidence"]
    packet_file = PACKET_FILE.findall(message_file.read_text(encoding="utf-8"))[0]
    elsewhere = tmp_path / "elsewhere" / "notes.txt"
    for (persona, _), (_, written) in agents.items():
        written.write_text(_answers("Night")[persona], encoding="utf-8")
    answers_file.write_text(
        _answers("Night")["ops-manager"]
        + f"\n## Pages opened\n\n- {packet_file}\n- {elsewhere}\n", encoding="utf-8")
    card = review_output.score(root, 0).read_text(encoding="utf-8")
    rows = [row for row in _tables(_heading_part(card, "pages opened, by persona"))
            if "ops-manager" in row.values()]
    assert [row["Packet files opened"] for row in rows] == ["1"], rows
    assert "notes.txt" in card
    for absolute in [str(tmp_path), tmp_path.as_posix(), str(root)]:
        assert absolute not in card, absolute
