"""Review Reports on a separate copy, and gather every reviewer's comments in one file.

    .venv/Scripts/python -m tools.review_output mark [--comments GIVEN.json] FOLDER NEW_DIR

FOLDER is a Study, whose runs' published Reports are copied, or any folder of Report pages.
Open the new directory's index.html. On a page, choose Comment beside a section heading, graph,
table or Model card; selected text becomes the comment's quote. Each comment says where its
text came from in eda_helper's code. Save to file keeps a JSON file of the page's comments up
to date, where the browser allows it; Download comments saves one. The latest save of each page
includes edits and deletions. Combine the saved files, and any given comments, with

    .venv/Scripts/python -m tools.review_output collect NEW_FEEDBACK.md FIRST.json SECOND.json

The comment schema, one for people and agents: each comment is a JSON object of

- id: the comment's id, unique within its page's file.
- page: the page's path in the review directory, such as run-x/report-y/errors.html.
- anchor: the id of the element the comment is on, a section or a heading.
- quote: the text the comment is on, or empty.
- kind: wording, wrong, missing, question or praise.
- text: the comment.
- author: user, or a persona: ops-manager, logistics-director or analyst.
- view: the Report view it was made in; empty until Report views exist.
- round: the review round, a whole number.
- source: where the commented text came from, as eda_helper/<file>.py:<line> locations
  marked (confident) when eda_helper writes the id whole and (likely) when it writes the id's
  start; "not found" when neither; empty for collect to fill in from the anchor.
- artifact: the Artifact id the comment is on, such as table:totals, or empty.

A page saves {"report": page, "saved": time, "review": id, "sections": [...], "comments":
[...]}. Comments a page did not make, such as a persona's, come in a file {"comments": [...]}:
mark --comments writes each into its page, where the panel shows it read-only beside the
page's own, filtered by author, and collect reads the file beside the pages' saves.

The persona sweep: agents read Reports as three personas, each with the brief
.claude/agents/report-reader.md, do each Report's tasks and comment on its pages, one round at a
time:

    .venv/Scripts/python -m tools.review_output brief ROUND FOLDER
    .venv/Scripts/python -m tools.review_output collect-answers ROUND
    .venv/Scripts/python -m tools.review_output score ROUND

brief copies the pages of FOLDER, as mark takes it, to .eval-local/report-readability/ROUND/,
writes each page once per view read as a text file beside its copy (render), and writes one
message file per persona, Report and view the persona reads: its own view of a Report with
views, the analyst all three, and Evidence of one without. Each message is the persona's tasks
from the Report's tasks file, then the Report's page index, each page's text file, title,
path, length in words and headings with their ids. It prints one line per agent to spawn. Each
agent opens the pages it needs and writes an answers file, listing the pages it opened.
collect-answers turns the round's answers into a comments file for mark --comments; score
grades the tasks and writes .scratch/report-readability/reports/ROUND.md.

The baseline every round reads is made once, in a new folder, in about 90 minutes:

    .venv/Scripts/python -m tools.review_output study FOLDER

study makes the example Study in FOLDER/practice/ and runs it to each Report as the end-to-end
walks do, at the Toolbox's normal settings: prepare on the orders (the README tutorial's Split,
its seed fixed, so the baseline is the same each time) and on the staffing, describe, the
tutorial's explore run and effects. It marks the Study into FOLDER/review/ and records the
commit, the date and each run's folder in FOLDER/made.json. `study --every-workflow FOLDER` adds
periods, experiment and forecast, for a review of every Workflow.

A Report's tasks file is tools/report_tasks/<name>.toml, named for the group mark lists its
pages under (a Study's run folder), and holds [[task]] tables of

- id: the task's id, unique within its file.
- persona: ops-manager, logistics-director or analyst.
- request: what the persona is asked, as the message gives it.
- answer: the right answer: a number, a level or column name, or "yes" or "no".
- grade: number (right when the answer gives a number within tolerance of it), name (right
  when the answer names it) or yes-no (right when the answer starts with it).
- tolerance: how far a number may be from the right one; number tasks only.
- from: where the right answer comes from: an Artifact id, such as graph:late-share, or a
  publication.json key, written publication.json: <key>.
"""

import argparse
import ast
import dataclasses
import json
import re
import shutil
import sys
import tomllib
from collections import Counter
from datetime import datetime
from functools import partial
from html import unescape
from html.parser import HTMLParser
from itertools import chain
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote
from uuid import uuid4

from eda_helper.artifacts import ARTIFACT_ID
from eda_helper.page import (ELEMENT_SCRIPT, article, collapsed, escaped_text, json_in_script,
                             page as render_page)
from eda_helper.run_file import RUN_FOLDER_PATTERN
from eda_helper.report_history import published_folder
from eda_helper.example import example_study

ROOT = Path(__file__).resolve().parents[1]
# The folders `study` puts on Python's path to import the end-to-end walks, which import
# their neighbours from them as they do under pytest: tools/, tests/ and tests/toolbox/.
WALK_FOLDERS = [ROOT / "tools", ROOT / "tests", ROOT / "tests" / "toolbox"]
# What `study` writes beside the Study it makes: the record of what made it, and the folder
# of the Study's marked copy.
MADE = "made.json"
REVIEW_FOLDER = "review"
OVERLAY = Path(__file__).with_name("review_overlay.html")
IDENTIFIERS = re.compile(r'<(?:section|h[123]|div)[^>]* id="([^"]+)"'
                         r'|data-artifact="([^"]+)"|<b>([\w-]+:[\w.-]+)</b>')
FIELDS = ("id", "page", "anchor", "quote", "kind", "text", "author", "view", "round", "source",
          "artifact")
KINDS = ("wording", "wrong", "missing", "question", "praise")
AUTHORS = ("user", "ops-manager", "logistics-director", "analyst")

# The persona sweep's places, its personas and the Report views a round reads (D29). A page has
# views when its <html> declares them; one without is shown in every view as Evidence, which
# shows all a page holds but its hidden parts. Each persona reads its own view of a Report with
# views (D21), and the analyst all three, to check that Brief and Decide lose nothing it needs.
SWEEP = ".eval-local/report-readability"
TASKS = "tools/report_tasks"
SCORECARDS = ".scratch/report-readability/reports"
PERSONAS = AUTHORS[1:]
VIEWS = ("brief", "decide", "evidence")
DEFAULT_VIEW = "evidence"
PERSONA_VIEWS = {"ops-manager": ("brief",), "logistics-director": ("decide",), "analyst": VIEWS}
HAS_VIEWS = re.compile(r"<html\b[^>]*\sdata-views=")
READER = "report-reader | haiku"
TASK_KEYS = ("id", "persona", "request", "answer", "grade", "tolerance", "from")
GRADES = ("number", "name", "yes-no")
VERDICTS = ("right", "wrong", "not found")
CRITERIA = (
    "1. Principal findings: every overview leads with 3 to 5, each with a number and its "
    "interval, or one line saying there are none",
    "2. Headline: every section opens with a Headline or a plain label",
    "3. figure: every Topic page draws at least one figure, unless its Topic is marked as "
    "having nothing to draw",
    "4. How we know is folded by default",
    "5. Analyst note: at most one empty Analyst note control a page",
    "6. 60 words: in Brief and Decide, at most about 60 words before the first Headline",
)
# The views D14's sixth criterion judges, and how many words it lets a page show before its
# first Headline.
WORD_LIMITED_VIEWS = ("brief", "decide")
WORDS_BEFORE_HEADLINE = 60

# How render reads a page: what it leaves out, what starts a line, and the ids it keeps (those
# a comment anchors on, as IDENTIFIERS finds them).
UNSEEN = ("head", "style", "script", "template", "svg", "nav", "button", "noscript", "textarea",
          "select")
VOID = ("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
        "track", "wbr")
HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
BLOCKS = ("address", "article", "aside", "blockquote", "br", "caption", "dd", "details", "div",
          "dl", "dt", "figcaption", "figure", "footer", "form", "header", "hr", "li", "main",
          "ol", "p", "pre", "section", "summary", "table", "tr", "ul", *HEADINGS)
ANCHORED = ("section", "h1", "h2", "h3", "div")
FOLDED = "[folded: "
RENDERED_ID = re.compile(r"\{#([^{}\s]+)\}")
PUBLICATION_KEY = re.compile(r"publication\.json: \S+")

# How the sweep reads an answers file, a numeric answer and a page's HTML.
ANSWER_HEADING = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.MULTILINE)
PAGES_OPENED = "Pages opened"
PAGE_TITLE = re.compile(r"<title>(.*?)</title>", re.DOTALL)
HEADING_WITH_ID = re.compile(r"^(#{1,6}) (.+\{#[^{}\s]+\})$", re.MULTILINE)
COMMENT_LINE = re.compile(r"- \[(?P<kind>[\w ]+)\] #(?P<key>\S+?): (?P<text>.+)")
# A number as an answer or a page writes it, its minus a hyphen or the Report's U+2212.
NUMBER = re.compile(r"[-\u2212]?\d[\d,]*(?:\.\d+)?")
INTERVAL = re.compile(r"\d[\d.,]*%?\s*(?:to|–)\s*-?\d")
FINDINGS = re.compile(r'<section\b[^>]*\bid="findings"[^>]*>(.*?)</section>', re.DOTALL)
FIRST_SECTION = re.compile(r'<section\b[^>]*\bid="([^"]+)"')
SECTION_OPENING = re.compile(r"<section\b[^>]*>\s*<([a-z][a-z0-9]*)")
ITEM = re.compile(r"<li\b[^>]*>(.*?)</li>", re.DOTALL)
PARAGRAPH = re.compile(r"<p\b[^>]*>(.*?)</p>", re.DOTALL)
WARNING = re.compile(r'<p\b[^>]*\bclass="warning"[^>]*>(.*?)</p>', re.DOTALL)
CHIP = re.compile(r'<a\b[^>]*\bclass="cite"[^>]*\bdata-artifact="([^"]+)"')
TEMPLATE = re.compile(r"<template\b.*?</template>", re.DOTALL)
HOW_WE_KNOW_SHOWN = re.compile(r"<h[1-6]\b[^>]*>\s*How we know"
                               r"|<details\b[^>]*\bopen\b[^>]*>\s*<summary>\s*How we know")


class Group(NamedTuple):
    """Pages the start page lists together, by their paths in the review directory, and the
    path of the Data packet folder they cite."""
    name: str
    pages: list[str]
    packet: str


class Task(NamedTuple):
    """A persona's task on one Report, as its tasks file gives it; `source` is its `from`."""
    id: str
    persona: str
    request: str
    answer: int | float | str
    grade: str
    tolerance: int | float | None
    source: str


class Answers(NamedTuple):
    """An answers file as read: each task's answer and where it was found, by the task's id;
    its comments, each (kind, id, text); its lines that are none of these; and the page files
    its `## Pages opened` lists, in order, or None when it has no such part."""
    by_task: dict[str, tuple[str, str]]
    comments: list[tuple[str, str, str]]
    unread: list[str]
    opened: list[str] | None


class Agent(NamedTuple):
    """One agent of a round: the persona, the Report and view it reads, the Report's pages, the
    persona's tasks on it, and its message and answers files in the round's folder."""
    persona: str
    report: str
    view: str
    pages: list[str]
    tasks: list[Task]
    message_file: str
    answers_file: str


class Answered(NamedTuple):
    """One agent of a round, with the answers file it wrote, as read."""
    agent: Agent
    answers: Answers


class Graded(NamedTuple):
    """One task's verdict in a round, with the answer given, the right one and where the
    persona found it."""
    task: str
    persona: str
    report: str
    view: str
    verdict: str
    answer: str
    right: str
    found_at: str


def _locations() -> dict[str, list[str]]:
    """eda_helper's literal strings that could be an id, and where each is written: the one
    index of where a Report's ids come from."""
    locations: dict[str, list[str]] = {}
    for path in sorted((ROOT / "eda_helper").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
                continue
            if re.fullmatch(r"[\w.-]+(?::[\w.-]*)?", node.value):
                location = f"eda_helper/{path.name}:{node.lineno}"
                found = locations.setdefault(node.value, [])
                if location not in found:
                    found.append(location)
    return locations


def _source(key: str, locations: dict[str, list[str]]) -> str:
    """Where eda_helper writes the id `key`: its literal, confident; else the longest literal
    ending in - or : that it starts with, likely; else not found."""
    if key in locations:
        return ", ".join(locations[key][:4]) + " (confident)"
    for size in range(len(key) - 1, 2, -1):
        prefix = key[:size]
        if prefix in locations and prefix.endswith(("-", ":")):
            return ", ".join(locations[prefix][:4]) + " (likely)"
    return "not found"


def _check(comment: dict[str, object]) -> dict[str, object]:
    """`comment`, refused unless it holds the schema's fields, a kind and an author."""
    if set(comment) != set(FIELDS):
        raise ValueError(f"A comment holds {sorted(comment)}; the schema holds {list(FIELDS)}.")
    if comment["kind"] not in KINDS:
        raise ValueError(f"Comment {comment['id']}'s kind is {comment['kind']}; "
                         f"choose one of {', '.join(KINDS)}.")
    if comment["author"] not in AUTHORS:
        raise ValueError(f"Comment {comment['id']}'s author is {comment['author']}; "
                         f"choose one of {', '.join(AUTHORS)}.")
    if type(comment["round"]) is not int:
        raise ValueError(f"Comment {comment['id']}'s round is {comment['round']!r}; "
                         "write a whole number.")
    return comment


def _load(path: Path) -> dict[str, object]:
    """The comments file `path`, a page's save or given comments, refused unless it holds a
    list of comments."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("comments"), list):
        raise ValueError(f'{path} holds no "comments" list: it is not a comments file.')
    return data


def _packet_files(packet: Path) -> dict[str, list[Path]]:
    """Each file of a Data packet, by the Artifact id it holds: packet/table/totals.csv is
    table:totals."""
    files: dict[str, list[Path]] = {}
    for path in sorted(packet.glob("*/*")):
        if path.is_file():
            files.setdefault(f"{path.parent.name}:{path.stem}", []).append(path)
    return files


def _annotate(target: Path, data: dict[str, object], locations: dict[str, list[str]],
              packets: dict[str, list[Path]], template: str) -> str:
    """Write the overlay into the page `target`, with `data` and each of its ids' sources and
    packet files, and return the page's label for the start page."""
    html = target.read_text(encoding="utf-8")
    relative = Path(data["report"])
    keys = sorted({unescape(match[match.lastindex]) for match in IDENTIFIERS.finditer(html)})
    files = {}
    for key in keys:
        if key in packets:
            files[key] = [path.relative_to(target.parent).as_posix() for path in packets[key]]
    data = {**data, "sources": {key: _source(key, locations) for key in keys}, "packets": files}
    overlay = f'<script type="application/json" id="mk-data">{json_in_script(data)}</script>\n'
    overlay += template.replace("START_LINK", "../" * (len(relative.parts) - 1) + "index.html")
    before, end, after = html.rpartition("</body>")
    if not end:
        raise ValueError(f"Missing closing body in {relative}")
    target.write_text(before + overlay + end + after, encoding="utf-8", newline="\n")
    title = re.search(r"<title>(.*?)</title>", html, re.DOTALL)
    label = unescape(title[1]) if title else target.stem.replace("-", " ").capitalize()
    part = re.search(r"-(\d+)$", target.stem)
    if part:
        label += f" · Page {part[1]}"
    return label


def _link(path: Path, label: str) -> str:
    return f'<a href="{quote(path.as_posix())}">{escaped_text(label)}</a>'


_INDEX_CSS = """
main{max-width:1160px;margin:auto;overflow-wrap:anywhere}
article>section{padding:18px;background:var(--surface);border:1px solid var(--rule);
border-radius:8px;scroll-margin-top:12px}
article>section>ul{padding-left:20px}
li{margin-block:6px}
details ul{max-height:20rem;overflow:auto;padding-left:22px}
input{font:inherit;width:min(100%,24rem);padding:4px;margin:8px 0}
"""
_FILTER = """
for (const field of document.querySelectorAll('details input')) {
  const packet = field.closest('details');
  const files = packet.querySelectorAll('li');
  field.addEventListener('input', () => {
    const query = field.value.trim().toLowerCase();
    let count = 0;
    for (const file of files) {
      file.hidden = !file.textContent.toLowerCase().includes(query);
      if (!file.hidden) count++;
    }
    packet.querySelector('output').textContent = count + ' of ' + files.length + ' shown';
  });
}
"""
_INSTRUCTIONS = """
<header><h1>Review Reports</h1></header>
<main>
<ol>
<li>Open a Report page. Select text and choose <b>Comment</b> beside its heading, table,
graph or Model card. For a citation, choose <b>+</b> beside it.</li>
<li>Choose <b>Save to file</b> to keep a JSON file of the page's comments up to date, or
<b>Download comments</b> before leaving each reviewed page. Keep the JSON files together. Use
<b>All runs and Data packets</b> to return here.</li>
<li>To combine feedback, run this command from the repository with your JSON file
paths, any given comments' file, and a new Markdown filename. The latest save for each page
replaces earlier ones, including edits and deletions.
<pre><code>\
.venv/Scripts/python -m tools.review_output collect feedback.md first.json second.json\
</code></pre>
</li></ol>
"""


def _packet(folder: Path, destination: Path) -> str:
    links = [_link(path.relative_to(destination), path.relative_to(folder.parent).as_posix())
             for path in sorted(folder.rglob("*")) if path.is_file()]
    count = len(links)
    items = "".join(f"<li>{link}</li>" for link in links)
    search = '<label>Find a file <input type="search"></label> <output></output>'
    return collapsed(f"Data packet · {count} {'file' if count == 1 else 'files'}",
                     f"{search}<ul>{items}</ul>")


def _run_label(run: str) -> str:
    match = RUN_FOLDER_PATTERN.fullmatch(run)
    if match:
        name = match[2].replace("-", " ").capitalize()
        return f"{match[1].capitalize()} · {name} · Run {match[3]}"
    return run


def _study(study: Path) -> tuple[list[tuple[Path, Path]], list[Group]]:
    """What to copy from a Study, each source with its path in the review directory, and its
    pages: each run's published overview and the Report it links."""
    copies: list[tuple[Path, Path]] = []
    groups = []
    for entry in sorted(study.glob("run-*/overview.html")):
        folder = published_folder(entry)
        if folder == entry.parent:
            raise ValueError(f"No Report linked from {entry}")
        run = entry.parent.name
        copies.extend([(folder, Path(run, folder.name)), (entry, Path(run, entry.name))])
        pages = [f"{run}/{entry.name}"]
        for page in sorted(folder.glob("*.html")):
            pages.append(f"{run}/{folder.name}/{page.name}")
        groups.append(Group(run, pages, f"{run}/{folder.name}/packet"))
    return copies, groups


def _folder(folder: Path) -> tuple[list[tuple[Path, Path]], list[Group]]:
    """What to copy from a folder of Report pages, the whole folder, and its pages, by the
    folder that holds them, beside that folder's Data packet."""
    if (folder / "index.html").exists():
        raise ValueError("The folder holds an index.html: the review's start page takes that "
                         "name. Rename it.")
    by_folder: dict[str, list[str]] = {}
    for page in sorted(folder.rglob("*.html")):
        relative = page.relative_to(folder)
        if "packet" not in relative.parts:
            by_folder.setdefault(relative.parent.as_posix(), []).append(relative.as_posix())
    if not by_folder:
        raise ValueError("No Report pages in this folder.")
    groups = [Group(name, pages, f"{name}/packet") for name, pages in by_folder.items()]
    return [(folder, Path())], groups


def _review(folder: Path) -> tuple[list[tuple[Path, Path]], list[Group]]:
    """What to copy from `folder`, a Study or a folder of Report pages, each source with its
    path in the review directory, and its pages by group."""
    if any(folder.glob("run-*/overview.html")):
        return _study(folder)
    return _folder(folder)


def _given(comments: Path | None, pages: set[str]) -> dict[str, list[dict[str, object]]]:
    """The comments of the file `comments` by page, each refused unless it keeps the schema
    and its page is one of `pages`."""
    given: dict[str, list[dict[str, object]]] = {}
    if comments is None:
        return given
    for comment in _load(comments)["comments"]:
        if _check(comment)["page"] not in pages:
            raise ValueError(f"Comment {comment['id']} is on {comment['page']}, "
                             "which is not a page of this folder.")
        given.setdefault(comment["page"], []).append(comment)
    return given


def mark(folder: Path, destination: Path, comments: Path | None = None) -> Path:
    """Copy a Study's published Reports, or a folder of Report pages, to a new review
    directory, each page with the comment overlay and the comments `comments` gives it."""
    if destination.resolve().is_relative_to(folder.resolve()):
        raise ValueError("Choose a review folder outside the folder it reviews.")
    copies, groups = _review(folder)
    given = _given(comments, set(chain.from_iterable(group.pages for group in groups)))
    rounds = [comment["round"] for comment in chain.from_iterable(given.values())]
    destination.mkdir(parents=True)
    for source, place in copies:
        if source.is_dir():
            shutil.copytree(source, destination / place, dirs_exist_ok=True)
        else:
            shutil.copyfile(source, destination / place)
    template = OVERLAY.read_text(encoding="utf-8").replace("ELEMENT_SCRIPT", ELEMENT_SCRIPT)
    locations = _locations()
    every_page = {"review": uuid4().hex, "round": max(rounds, default=0), "fields": FIELDS,
              "kinds": KINDS}
    sections = []
    for group in groups:
        packet = destination / group.packet
        packets = _packet_files(packet)
        links = ["<ul>"]
        for page in group.pages:
            data = {**every_page, "report": page, "given": given.get(page, [])}
            label = _annotate(destination / page, data, locations, packets, template)
            links.append(f"<li>{_link(Path(page), label)}</li>")
        links.append("</ul>")
        if packet.is_dir():
            links.append(_packet(packet, destination))
        sections.append((group.name, _run_label(group.name), "\n".join(links)))
    start = destination / "index.html"
    body = _INSTRUCTIONS + article(sections) + "</main>"
    start.write_text(render_page("Review Reports", body, [_INDEX_CSS], [_FILTER]),
                     encoding="utf-8")
    return start


def _read(files: list[Path]) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """The latest save of each page in each review, and the given files' comments."""
    saves: dict[tuple[str, str], dict[str, object]] = {}
    given = []
    for path in files:
        data = _load(path)
        if "report" not in data:
            given.extend(data["comments"])
            continue
        key = data.get("review", ""), data["report"]
        if key not in saves or (datetime.fromisoformat(data["saved"])
                                > datetime.fromisoformat(saves[key]["saved"])):
            saves[key] = data
    return [saves[key] for key in sorted(saves)], given


def _feedback(comment: dict[str, object], locations: dict[str, list[str]]) -> list[str]:
    about = f'**{comment["kind"]}** · {comment["author"]} · round {comment["round"]}'
    if comment["view"]:
        about += f' · view {comment["view"]}'
    if comment["artifact"]:
        about += f' · {comment["artifact"]}'
    lines = [f'{about} ({comment["id"]})', ""]
    if comment["quote"]:
        lines.extend("> " + line for line in comment["quote"].splitlines())
        lines.append("")
    source = comment["source"] or _source(comment["anchor"], locations)
    lines.extend([comment["text"], "", f"Source: {source}", ""])
    return lines


def collect(files: list[Path], output: Path) -> Path:
    """One feedback file from each page's latest save and the given comments: by page, then
    by section in page order, each comment with where its text came from in eda_helper."""
    saves, given = _read(files)
    sections: dict[str, list[str]] = {}
    comments = []
    for data in saves:
        sections.setdefault(data["report"], data.get("sections", []))
        comments.extend(data["comments"])
    comments.extend(given)
    pages: dict[str, dict[str, list[dict[str, object]]]] = {}
    for comment in comments:
        anchors = pages.setdefault(_check(comment)["page"], {})
        anchors.setdefault(comment["anchor"], []).append(comment)
    locations = _locations() if not all(comment["source"] for comment in comments) else {}
    lines = ["# Report feedback", ""]
    for page in sorted(pages):
        lines.extend([f"## {page}", ""])
        order = {anchor: rank for rank, anchor in enumerate(sections.get(page, []))}
        for anchor in sorted(pages[page], key=lambda name: order.get(name, len(order))):
            lines.extend([f"### {anchor}", ""])
            for comment in pages[page][anchor]:
                lines.extend(_feedback(comment, locations))
    with output.open("x", encoding="utf-8") as stream:
        stream.write("\n".join(lines))
    return output


# --- The persona sweep: render, brief, collect_answers, score ---------------------------------


class _Element(NamedTuple):
    """An element of a page as `_Tree` reads it: its tag, its attributes, and what it holds,
    its text and elements in their order."""
    tag: str
    attributes: dict[str, str | None]
    holds: list["_Element | str"]

    @property
    def classes(self) -> list[str]:
        """The element's classes, none when it has no `class`."""
        return str(self.attributes.get("class") or "").split()


class _Tree(HTMLParser):
    """A page, or part of one, read into its elements, for `_PageText` to read in a view's
    order. An end tag closes each element opened since its start; one with no start is
    ignored."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Element("", {}, [])
        # The elements started and not yet ended, outermost first.
        self.unclosed = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        element = _Element(tag, dict(attrs), [])
        self.unclosed[-1].holds.append(element)
        if tag not in VOID:
            self.unclosed.append(element)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.unclosed[-1].holds.append(_Element(tag, dict(attrs), []))

    def handle_endtag(self, tag: str) -> None:
        for at in range(len(self.unclosed) - 1, 0, -1):
            if self.unclosed[at].tag == tag:
                del self.unclosed[at:]
                return

    def handle_data(self, data: str) -> None:
        self.unclosed[-1].holds.append(data)


class _PageText:
    """A page's text as `render` writes it in the view `view`, read element by element. With
    `everything`, hidden parts and parts the view leaves out are read too, as the cross-check
    reads what a page holds."""

    def __init__(self, view: str, everything: bool) -> None:
        self.view = view
        self.everything = everything
        self.lines: list[str] = []
        self.pieces: list[str] = []
        self.wrap = ("", "")
        self.ids: list[str] = []
        # Each `<details>` the piece read is in, outermost first: whether the view folds it.
        self.details_folded: list[bool] = []
        self.in_caption = False
        self.caption_id = ""

    def read(self, element: _Element) -> None:
        """Read what the element `element` holds, in the order the view reads it."""
        for part in sorted(element.holds, key=lambda part: not self._is_first(part)):
            if isinstance(part, str):
                self.pieces.append(part)
            elif not self._is_unseen(part):
                self._read_element(part)

    def text(self) -> str:
        """The page's text, once it is all read."""
        self._flush()
        return "\n".join(self.lines)

    def _lists_view(self, element: _Element, attribute: str) -> bool:
        """Whether the element's attribute `attribute` lists the view read."""
        return self.view in str(element.attributes.get(attribute) or "").split()

    def _is_first(self, part: "_Element | str") -> bool:
        """Whether the view reads `part` before its siblings: its `data-first` lists the
        view."""
        return isinstance(part, _Element) and self._lists_view(part, "data-first")

    def _is_unseen(self, element: _Element) -> bool:
        if element.tag in UNSEEN or str(element.attributes.get("id")).startswith("mk-"):
            return True
        if self.everything:
            return False
        if "hidden" in element.attributes:
            return True
        return "data-show" in element.attributes and not self._lists_view(element, "data-show")

    def _read_element(self, element: _Element) -> None:
        """Read the element `element`: a Citation chip as its id; a badge as its text in
        brackets; another link as its words, then its target in brackets; a figure's or a
        table's label in bold as its id."""
        tag, attributes = element.tag, element.attributes
        if tag == "a" and "cite" in element.classes:
            self.pieces.append(f"[cite: {attributes.get('data-artifact')}]")
            return
        if tag in BLOCKS:
            self._flush()
        if tag in ANCHORED and attributes.get("id"):
            self.ids.append(str(attributes["id"]))
        self._open(element)
        first_piece = len(self.pieces)
        self.read(element)
        self._close(element, first_piece)

    def _close(self, element: _Element, first_piece: int) -> None:
        """End the element `element`, whose text is the pieces from `first_piece` on: what its
        closing adds or replaces, and how the next line is marked."""
        tag = element.tag
        if tag == "b":
            self._close_bold(first_piece)
        elif tag == "figcaption":
            self._close_caption()
        elif tag == "span" and "badge" in element.classes:
            words = _one_line("".join(self.pieces[first_piece:]))
            self.pieces[first_piece:] = [f"[{words}] "]
        elif tag == "a" and element.attributes.get("href"):
            self.pieces.append(f" ({element.attributes['href']})")
        if tag in BLOCKS:
            self._flush()
        if tag == "details":
            self.details_folded.pop()
        if tag in ("li", "summary", *HEADINGS):
            self.wrap = ("", "")

    def _open(self, element: _Element) -> None:
        """Start the element `element`: how its first line is marked, or what it adds. A
        `<details>` whose `data-open` lists the view is read open, its summary a plain line."""
        tag = element.tag
        if tag == "li":
            self.wrap = ("- ", "")
        elif tag in HEADINGS:
            self.wrap = ("#" * int(tag[1]) + " ", "")
        elif tag == "summary" and (not self.details_folded or self.details_folded[-1]):
            self.wrap = (FOLDED, "]")
        elif tag == "details":
            self.details_folded.append(not self._lists_view(element, "data-open"))
        elif tag == "figcaption":
            self.in_caption = True
            self.caption_id = ""
        elif tag in ("td", "th") and "".join(self.pieces).strip():
            self.pieces.append(" | ")
        elif tag == "span" and self.in_caption:
            self.pieces.append(" ")

    def _close_bold(self, first_piece: int) -> None:
        """An Artifact id in bold, the pieces from `first_piece` on, a figure's or a table's
        label, is kept as an id."""
        label = "".join(self.pieces[first_piece:]).strip()
        if ARTIFACT_ID.fullmatch(label):
            del self.pieces[first_piece:]
            if self.in_caption:
                self.caption_id = label
            else:
                self.pieces.append(f"{{#{label}}}")

    def _close_caption(self) -> None:
        """A figure's caption is one line, `[graph: <title>. <caption>]` and its id."""
        kind = "graph"
        if self.caption_id:
            kind = self.caption_id.split(":")[0]
            self.ids.append(self.caption_id)
        self.wrap = (f"[{kind}: ", "]")
        self.in_caption = False

    def _flush(self) -> None:
        """End the line being read: write it, marked, indented under each fold it is in, with
        the ids of the elements it opens."""
        words = " ".join("".join(self.pieces).split())
        self.pieces = []
        if not words:
            return
        before, after = self.wrap
        level = self.details_folded.count(True)
        if before == FOLDED:
            level -= 1
        ids = "".join(f" {{#{key}}}" for key in self.ids)
        if before.startswith("#") and self.lines:
            self.lines.append("")
        self.lines.append("  " * level + before + words + after + ids)
        self.wrap = ("", "")
        self.ids = []


def _text_of(html: str, view: str = DEFAULT_VIEW, everything: bool = False) -> str:
    """The text of `html`, a page or part of one, as `render` writes it in the view `view`;
    with `everything`, its hidden parts and the parts the view leaves out too."""
    tree = _Tree()
    tree.feed(html)
    tree.close()
    reader = _PageText(view, everything)
    reader.read(tree.root)
    return reader.text()


def _one_line(text: str) -> str:
    """`text` with each run of spaces and line breaks made one space."""
    return " ".join(text.split())


def _has_views(html: str) -> bool:
    """Whether the page `html` declares Report views on its `<html>` (D29)."""
    return HAS_VIEWS.search(html) is not None


def render(page: Path, view: str = DEFAULT_VIEW) -> str:
    """The page `page` as text, as the view `view` shows it, for an agent to read: each
    section's heading marked as in Markdown, with its id in braces, `{#late-share}`; each figure
    as `[graph: <title>. <caption>] {#graph:<name>}`; each Citation chip as `[cite: <id>]`;
    each badge as `[<its text>]`; each other link as its words, then its target in brackets;
    each folded part as `[folded: <summary>]`, what it holds indented under it. Hidden parts,
    graphs' own text, styles, scripts, the contents rail and the review overlay are left out.

    A page whose `<html>` declares views is read as D29's attributes say: an element whose
    `data-show` doesn't list the view is left out, a `<details>` whose `data-open` lists it is
    read open, and an element whose `data-first` lists it is read before its siblings. A page
    without views is shown in every view as Evidence."""
    if view not in VIEWS:
        raise ValueError(f"{view} is not a Report view; the views are {', '.join(VIEWS)}.")
    html = page.read_text(encoding="utf-8")
    if not _has_views(html):
        view = DEFAULT_VIEW
    return _text_of(html, view)


def _task(entry: dict[str, object], path: Path) -> Task:
    """The task `entry` of the tasks file `path`, refused unless it keeps the format."""
    where = f"{path.name}, task {entry.get('id')}"
    grade = entry.get("grade")
    if grade not in GRADES:
        raise ValueError(f"{where}: grade is {grade!r}; choose one of {', '.join(GRADES)}.")
    keys = set(TASK_KEYS)
    if grade != "number":
        keys.discard("tolerance")
    if set(entry) != keys:
        raise ValueError(f"{where} holds {sorted(entry)}; a {grade} task holds {sorted(keys)}.")
    if entry["persona"] not in PERSONAS:
        raise ValueError(f"{where}: persona is {entry['persona']!r}; choose one of "
                         f"{', '.join(PERSONAS)}.")
    for key in ("id", "request", "from"):
        if not isinstance(entry[key], str) or not entry[key].strip():
            raise ValueError(f"{where}: write its {key} as text.")
    if not (ARTIFACT_ID.fullmatch(entry["from"]) or PUBLICATION_KEY.fullmatch(entry["from"])):
        raise ValueError(f"{where}: from is {entry['from']!r}; write an Artifact id, such as "
                         "graph:late-share, or publication.json: <key>.")
    _check_answer(entry, grade, where)
    return Task(entry["id"], entry["persona"], entry["request"], entry["answer"], grade,
                entry.get("tolerance"), entry["from"])


def _check_answer(entry: dict[str, object], grade: str, where: str) -> None:
    """Refuse the task `entry`, at `where`, unless its answer is one its grade can grade."""
    answer = entry["answer"]
    is_number = type(answer) in (int, float)
    if grade == "number" and not (is_number and type(entry["tolerance"]) in (int, float)):
        raise ValueError(f"{where}: a number task's answer and tolerance are numbers.")
    if grade == "name" and not (isinstance(answer, str) and answer.strip()):
        raise ValueError(f"{where}: a name task's answer is the name, as text.")
    if grade == "yes-no" and answer not in ("yes", "no"):
        raise ValueError(f'{where}: a yes-no task\'s answer is "yes" or "no".')


def read_tasks(path: Path) -> list[Task]:
    """The tasks of the tasks file `path`, each refused unless it keeps the format the module's
    docstring gives, which grades each answer without a model."""
    entries = tomllib.loads(path.read_text(encoding="utf-8")).get("task")
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{path.name} holds no [[task]] tables.")
    tasks = [_task(entry, path) for entry in entries]
    ids = [task.id for task in tasks]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{path.name} gives a task id twice: give each task its own.")
    return tasks


def _round_folder(root: Path, round_number: int) -> Path:
    """The folder of the sweep's round `round_number`, in the tree at `root`."""
    if type(round_number) is not int or round_number < 0:
        raise ValueError(f"{round_number!r} is not a round: rounds are 0, 1, 2 and on.")
    return root / SWEEP / str(round_number)


def _source_of(page: str, copies: list[tuple[Path, Path]]) -> Path:
    """The file the page `page`, by its path in the review directory, is copied from."""
    for source, place in copies:
        if Path(page) == place:
            return source
        if source.is_dir() and Path(page).is_relative_to(place):
            return source / Path(page).relative_to(place)
    raise ValueError(f"Nothing to copy {page} from.")


def _page_file(page: str, view: str) -> str:
    """The text file, by its path in the round's folder, that holds the page `page` as the
    view `view` shows it: beside the page's copy, shared by every agent of that view."""
    return f"pages/{page.removesuffix('.html')}.{view}.txt"


def _page_text(place: Path, page: str, view: str) -> str:
    """The text of the page `page` as the view `view` shows it, from its text file in the
    round's folder `place`."""
    return (place / _page_file(page, view)).read_text(encoding="utf-8")


def _words(text: str) -> int:
    """The length in words of a page's text, as the page index and the scorecard count it."""
    return len(text.split())


def _heading_entry(level: str, heading: str) -> str:
    """The line of a page index's Headings list for the heading `heading` at the Markdown
    level `level`: a page's `##` sections at the list's first depth, each deeper level one
    further in."""
    depth = max(len(level) - 2, 0)
    return f"    {'  ' * depth}- {heading}\n"


def _index_entry(place: Path, page: str, view: str) -> str:
    """The page `page`'s entry in a message's page index: its text file in the view `view`,
    then its title, its path, its length in words and each heading with its id."""
    text = _page_text(place, page, view)
    title = PAGE_TITLE.search((place / "pages" / page).read_text(encoding="utf-8"))
    headings = "".join(_heading_entry(level, heading)
                       for level, heading in HEADING_WITH_ID.findall(text))
    if not headings:
        headings = "    - none\n"
    return (f"- `{place / _page_file(page, view)}`\n"
            f"  - Title: {_one_line(unescape(title[1])) if title else Path(page).stem}\n"
            f"  - Path: {page}\n"
            f"  - Length: {_words(text):,} words\n"
            f"  - Headings:\n{headings}")


def _message(place: Path, persona: str, view: str, tasks: list[Task], pages: list[str]) -> str:
    """One agent's message file: the persona's tasks, then the page index of the Report
    `pages` in the view `view`, the Report overview's page first."""
    requests = "".join(f"### {task.id}\n\n{task.request}\n\n" for task in tasks)
    overviews = [page for page in pages if Path(page).name == "overview.html"]
    overview_first = overviews + [page for page in pages if page not in overviews]
    index = "\n".join(_index_entry(place, page, view) for page in overview_first)
    return (f"# A Report in its {view.capitalize()} view, for the {persona}\n\n"
            "This file holds your tasks, then the Report's page index. Open only the pages "
            "your tasks need, as your brief says.\n\n"
            f"## Your tasks\n\n{requests}## The Report's pages\n\n"
            f"Each page is a text file in the round's folder, {place}. For each, the index "
            "gives its file, its title, its path in the Report, its length in words, and its "
            "headings, each with the id in braces that names its section. To say where you "
            "found something, write the page's path, `#` and that id, such as "
            "`<path>#findings`. The Report overview comes first, as a reader opens it first."
            f"\n\n{index}")


def _brief_report(place: Path, group: Group, tasks: list[Task]) -> list[Agent]:
    """Write each page of the Report `group` as its text file in each view a persona reads it
    in, then a message file for each persona with tasks on the Report, in each of its views,
    and return each agent. A persona reads a Report with views in its own views
    (`PERSONA_VIEWS`), and one without in Evidence."""
    views_of = dict.fromkeys(PERSONAS, (DEFAULT_VIEW,))
    if any(_has_views((place / "pages" / page).read_text(encoding="utf-8"))
           for page in group.pages):
        views_of = PERSONA_VIEWS
    tasked = {task.persona for task in tasks}
    agents = []
    for view in VIEWS:
        readers = [persona for persona in PERSONAS if persona in tasked
                   and view in views_of[persona]]
        if readers:
            for page in group.pages:
                (place / _page_file(page, view)).write_text(
                    render(place / "pages" / page, view), encoding="utf-8")
        for persona in readers:
            theirs = [task for task in tasks if task.persona == persona]
            stem = f"{group.name.replace('/', '-')}.{persona}.{view}"
            agent = Agent(persona, group.name, view, group.pages, theirs,
                          f"{stem}.message.md", f"{stem}.answers.md")
            (place / agent.message_file).write_text(
                _message(place, persona, view, theirs, group.pages), encoding="utf-8")
            agents.append(agent)
    return agents


def _record_of(agent: Agent) -> dict[str, object]:
    """The agent `agent` as round.json records it, each task as its fields."""
    return {**agent._asdict(), "tasks": [task._asdict() for task in agent.tasks]}


def _agent_of(record: dict[str, object]) -> Agent:
    """The agent round.json records as `record`, which `_record_of` wrote."""
    return Agent(**{**record, "tasks": [Task(**task) for task in record["tasks"]]})


def brief(root: Path, round_number: int, folder: Path) -> list[str]:
    """Start the sweep's round `round_number` on the Reports of `folder`, which `mark` takes:
    copy their pages, write each page once per view read as a text file, write one message
    file per persona, Report and view the persona reads (`_brief_report`), each the persona's
    tasks from the Report's tasks file and the Report's page index in that view, and return
    one line per agent to spawn, `report-reader | haiku | <prompt>`. A Report with no tasks
    file is left out; a round started before is refused."""
    place = _round_folder(root, round_number)
    if place.exists():
        raise ValueError(f"Round {round_number} is started already: brief the next round.")
    copies, groups = _review(folder)
    tasked = [group for group in groups if (root / TASKS / f"{group.name}.toml").exists()]
    if not tasked:
        raise ValueError(f"No Report of {folder} has a tasks file in {TASKS}/.")
    for group in tasked:
        for page in group.pages:
            (place / "pages" / page).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(_source_of(page, copies), place / "pages" / page)
    agents = []
    for group in tasked:
        tasks = read_tasks(root / TASKS / f"{group.name}.toml")
        agents.extend(_brief_report(place, group, tasks))
    record = json.dumps({"agents": [_record_of(agent) for agent in agents]}, indent=2)
    (place / "round.json").write_text(record, encoding="utf-8")
    lines = []
    for agent in agents:
        lines.append(f"{READER} | You are the {agent.persona}. Read "
                     f"{place / agent.message_file}, then write your answers to "
                     f"{place / agent.answers_file}.")
    return lines


def _read_answers(path: Path) -> Answers:
    """The answers file `path`: under each `## <task id>`, its `Answer:` and `Found at:` lines
    and comment lines, `- [<kind>] #<id>: <text>`; under `## Comments`, comment lines; under
    `## Pages opened`, a list of page files."""
    parts = ANSWER_HEADING.split(path.read_text(encoding="utf-8"))
    by_task = {}
    comments = []
    opened = None
    unread = [line.strip() for line in parts[0].splitlines() if line.strip()]
    for heading, body in zip(parts[1::2], parts[2::2]):
        if heading == PAGES_OPENED:
            listed = [line.strip() for line in body.splitlines() if line.strip()]
            opened = [line.removeprefix("- ").strip(" `") for line in listed
                      if line.startswith("- ")]
            unread.extend(line for line in listed if not line.startswith("- "))
            continue
        answer = ""
        found_at = ""
        for line in body.splitlines():
            text = line.strip()
            comment = COMMENT_LINE.fullmatch(text)
            if text.startswith("Answer:"):
                answer = text.removeprefix("Answer:").strip()
            elif text.startswith("Found at:"):
                found_at = text.removeprefix("Found at:").strip()
            elif comment and comment["kind"] in KINDS:
                comments.append((comment["kind"], comment["key"], comment["text"].strip()))
            elif text:
                unread.append(text)
        if heading != "Comments":
            by_task[heading] = (answer, found_at)
    return Answers(by_task, comments, unread, opened)


def _agents_with_answers(root: Path, round_number: int) -> list[Answered]:
    """Each agent of the round `round_number`, as `brief` recorded it, with its answers;
    refused while an agent has written none."""
    place = _round_folder(root, round_number)
    record = place / "round.json"
    if not record.exists():
        raise ValueError(f"There is no round {round_number}: start one with brief.")
    entries = json.loads(record.read_text(encoding="utf-8"))["agents"]
    agents = [_agent_of(entry) for entry in entries]
    missing = [agent.answers_file for agent in agents
               if not (place / agent.answers_file).exists()]
    if missing:
        raise ValueError(f"Round {round_number} has no answers in {', '.join(missing)} yet: "
                         "spawn its agents first.")
    return [Answered(agent, _read_answers(place / agent.answers_file)) for agent in agents]


def _ids_shown(place: Path, agent: Agent) -> dict[str, tuple[str, str, str]]:
    """Each id the agent's pages show in its view, with its page, the section a comment on it
    anchors on and the Artifact it names, or empty."""
    shown = {}
    for page in agent.pages:
        anchor = ""
        for key in RENDERED_ID.findall(render(place / "pages" / page, agent.view)):
            if ARTIFACT_ID.fullmatch(key):
                shown.setdefault(key, (page, anchor, key))
            else:
                anchor = key
                shown.setdefault(key, (page, key, ""))
    return shown


def _comments_with_pages(place: Path, round_number: int, answered: list[Answered]
                         ) -> tuple[list[dict[str, object]], list[str]]:
    """The round's comments in the comment schema, each on the page whose text shows its id,
    and the comments on an id no page of the persona's view shows."""
    comments = []
    unplaced = []
    for agent, answers in answered:
        shown = _ids_shown(place, agent)
        for kind, key, text in answers.comments:
            if key not in shown:
                unplaced.append(f"{agent.persona} on {agent.report}: #{key}: {text}")
                continue
            page, anchor, artifact = shown[key]
            comments.append({"id": f"r{round_number}-{len(comments) + 1}", "page": page,
                             "anchor": anchor, "quote": "", "kind": kind, "text": text,
                             "author": agent.persona, "view": agent.view,
                             "round": round_number, "source": "", "artifact": artifact})
    return comments, unplaced


def collect_answers(root: Path, round_number: int) -> Path:
    """The round `round_number`'s comments, from its answers files, in a comments file that
    `mark --comments` shows on the pages and `collect` reads: each by its persona, on the page
    whose text shows its id. `score` lists a comment on an id no page shows."""
    place = _round_folder(root, round_number)
    comments, _ = _comments_with_pages(place, round_number,
                                       _agents_with_answers(root, round_number))
    locations = _locations()
    for comment in comments:
        comment["source"] = _source(comment["artifact"] or comment["anchor"], locations)
    output = place / "comments.json"
    output.write_text(json.dumps({"comments": comments}, indent=2, ensure_ascii=False),
                      encoding="utf-8")
    return output


def _verdict_of(task: Task, answer: str) -> str:
    """Right, wrong or not found: `answer` graded against `task`, without a model."""
    if not answer or answer.strip(" .").lower() == "not found":
        return "not found"
    if task.grade == "number":
        numbers = [float(number.replace(",", "").replace("\u2212", "-"))
                   for number in NUMBER.findall(answer)]
        is_right = any(abs(number - task.answer) <= task.tolerance for number in numbers)
    elif task.grade == "name":
        name = re.compile(rf"(?<![\w-]){re.escape(task.answer)}(?![\w-])", re.IGNORECASE)
        is_right = name.search(answer) is not None
    else:
        said = re.match(r"\W*(yes|no)\b", answer, re.IGNORECASE)
        is_right = said is not None and said[1].lower() == task.answer
    if is_right:
        return "right"
    return "wrong"


def _grade_tasks(answered: list[Answered]) -> list[Graded]:
    """Each task of the round, graded."""
    graded = []
    for agent, answers in answered:
        for task in agent.tasks:
            answer, found_at = answers.by_task.get(task.id, ("", ""))
            graded.append(Graded(task.id, agent.persona, agent.report, agent.view,
                                 _verdict_of(task, answer), answer, str(task.answer),
                                 found_at))
    return graded


def _row(cells: list[object]) -> str:
    """A Markdown table's row of `cells`."""
    return "| " + " | ".join(str(cell).replace("|", "\\|") for cell in cells) + " |"


def _task_lines(graded: list[Graded]) -> list[str]:
    """The scorecard's Tasks part: each task's verdict, then the verdicts counted by persona,
    Report and view."""
    lines = ["## Tasks", "", _row(["Task", "Persona", "Report", "View", "Verdict", "Answer",
                                   "Right answer", "Found at"]), _row(["---"] * 8)]
    lines.extend(_row(list(row)) for row in graded)
    lines.extend(["", "### By persona, Report and view", "",
                  _row(["Persona", "Report", "View", "Right", "Wrong", "Not found"]),
                  _row(["---"] * 6)])
    counts = Counter((row.persona, row.report, row.view, row.verdict) for row in graded)
    for persona, report, view in dict.fromkeys((row.persona, row.report, row.view)
                                               for row in graded):
        verdicts = [counts[(persona, report, view, verdict)] for verdict in VERDICTS]
        lines.append(_row([persona, report, view, *verdicts]))
    return [*lines, ""]


def _opened_of(agent: Agent, opened: list[str]) -> tuple[list[str], list[str]]:
    """The pages, each once and in order, whose text files the list `opened` of the agent's
    answers names, and the entries that name no page file of its Report's view."""
    files = {_page_file(page, agent.view): page for page in agent.pages}
    pages = []
    unnamed = []
    for entry in opened:
        page = _page_of_entry(files, entry.replace("\\", "/"))
        if page is None:
            unnamed.append(entry)
        elif page not in pages:
            pages.append(page)
    return pages, unnamed


def _page_of_entry(files: dict[str, str], name: str) -> str | None:
    """The page whose file, among `files` (each page file to its page), the entry `name` is
    or ends in, or None if it names none."""
    for file, page in files.items():
        if name == file or name.endswith(f"/{file}"):
            return page
    return None


def _page_lines(place: Path, answered: list[Answered]) -> list[str]:
    """The scorecard's Pages part: how many pages each agent opened and their words, by
    persona, Report and view, and each listed entry that names no page file; then each page's
    length in words in each view, the longest first."""
    reports = _reports_of(answered)
    words = {}
    for report, view in _views_of(answered):
        for page in reports[report]:
            words[(page, view)] = _words(_page_text(place, page, view))
    lines = ["## Pages", "", "### Pages opened, by persona, Report and view", "",
             _row(["Persona", "Report", "View", "Pages opened", "Words"]), _row(["---"] * 5)]
    no_page = []
    for agent, answers in answered:
        if answers.opened is None:
            lines.append(_row([agent.persona, agent.report, agent.view,
                               "none listed: no `## Pages opened`", ""]))
            continue
        pages, unnamed = _opened_of(agent, answers.opened)
        no_page.extend(f"- {agent.persona} on {agent.report}: {entry}" for entry in unnamed)
        total = sum(words[(page, agent.view)] for page in pages)
        lines.append(_row([agent.persona, agent.report, agent.view, len(pages), f"{total:,}"]))
    if no_page:
        lines.extend(["", "Pages opened that name no page file of the Report's view, left out "
                      "of the counts:", "", *no_page])
    lines.extend(["", "### Each page's length, the longest first", "",
                  _row(["Page", "View", "Words"]), _row(["---"] * 3)])
    for (page, view), count in sorted(words.items(), key=lambda item: -item[1]):
        lines.append(_row([page, view, f"{count:,}"]))
    return [*lines, ""]


def _comment_lines(comments: list[dict[str, object]], unplaced: list[str],
                   answered: list[Answered]) -> list[str]:
    """The scorecard's Comments part: the comments counted by kind and by page, then those on
    an id no page shows and the answers files' lines that are no answer and no comment."""
    kinds = Counter(comment["kind"] for comment in comments)
    lines = ["## Comments", "", _row(["Kind", "Comments"]), _row(["---"] * 2)]
    lines.extend(_row([kind, kinds[kind]]) for kind in KINDS)
    lines.extend(["", _row(["Page", *KINDS]), _row(["---"] * (len(KINDS) + 1))])
    by_page = Counter((comment["page"], comment["kind"]) for comment in comments)
    for page in sorted({comment["page"] for comment in comments}):
        lines.append(_row([page, *[by_page[(page, kind)] for kind in KINDS]]))
    if unplaced:
        lines.extend(["", "Comments on an id no page of the persona's view shows, left out of "
                      "the comments file:", ""])
        lines.extend(f"- {line}" for line in unplaced)
    unread = []
    for agent, answers in answered:
        unread.extend(f"- {agent.persona} on {agent.report}: {line}"
                      for line in answers.unread)
    if unread:
        lines.extend(["", "Lines of the answers files that are no answer and no comment:", "",
                      *unread])
    return [*lines, ""]


def _leads_with_findings(html: str, text: str) -> bool:
    """D14's first criterion on an overview, its HTML `html` and its text `text`."""
    section = FINDINGS.search(html)
    if section is None:
        return "no principal finding" in text.lower()
    items = ITEM.findall(section[1])
    has_intervals = all(INTERVAL.search(_text_of(item, everything=True)) for item in items)
    leads = FIRST_SECTION.search(html)[1] == "findings"  # FINDINGS found, so it finds one
    return leads and 3 <= len(items) <= 5 and has_intervals


def _first_five_criteria(page: str, html: str) -> dict[str, bool | None]:
    """D14's first five criteria on one page, its path `page` and its HTML `html`: each holds,
    True, or fails, False, or is None where it does not apply."""
    text = _text_of(html)
    findings = None
    figure = None
    if Path(page).name == "overview.html":
        findings = _leads_with_findings(html, text)
    else:
        figure = "<figure" in html or "nothing to draw" in text.lower()
    openings = SECTION_OPENING.findall(html)
    headline = None
    if openings:
        headline = all(tag in HEADINGS for tag in openings)
    folded = None
    if "How we know" in html:
        folded = HOW_WE_KNOW_SHOWN.search(html) is None
    return {CRITERIA[0]: findings, CRITERIA[1]: headline, CRITERIA[2]: figure,
            CRITERIA[3]: folded, CRITERIA[4]: html.count('class="note-slot"') <= 1}


def _words_before_headline(text: str) -> int:
    """How many words a page's text `text` shows before its first section's heading."""
    count = 0
    for line in text.splitlines():
        if line.startswith("## "):
            break
        if not line.startswith("# "):
            count += len(line.split())
    return count


def _reports_of(answered: list[Answered]) -> dict[str, list[str]]:
    """Each Report the round read, with its pages."""
    reports = {}
    for agent, _ in answered:
        reports.setdefault(agent.report, agent.pages)
    return reports


def _views_of(answered: list[Answered]) -> list[tuple[str, str]]:
    """Each Report and view the round read."""
    return list(dict.fromkeys((agent.report, agent.view) for agent, _ in answered))


def _first_five_held(place: Path, answered: list[Answered]
                     ) -> tuple[Counter[str], dict[str, list[str]]]:
    """D14's first five criteria on the round's pages: how many pages hold each, and which
    fail each; the sixth's entries are left empty."""
    passing: Counter[str] = Counter()
    failing: dict[str, list[str]] = {criterion: [] for criterion in CRITERIA}
    for page in chain.from_iterable(_reports_of(answered).values()):
        html = (place / "pages" / page).read_text(encoding="utf-8")
        for criterion, holds in _first_five_criteria(page, html).items():
            if holds is True:
                passing[criterion] += 1
            elif holds is False:
                failing[criterion].append(page)
    return passing, failing


def _headline_words(place: Path, answered: list[Answered]) -> list[tuple[str, str, int]]:
    """Each page of the round in each view it was read in, with how many words its text shows
    before its first heading, which D14's sixth criterion limits."""
    reports = _reports_of(answered)
    words = []
    for report, view in _views_of(answered):
        for page in reports[report]:
            text = render(place / "pages" / page, view)
            words.append((page, view, _words_before_headline(text)))
    return words


def _criteria_lines(place: Path, answered: list[Answered]) -> list[str]:
    """The scorecard's part on D14's six criteria: how many pages hold and fail each, and which
    fail. The sixth is judged in Brief and Decide only; in another view, the part gives the
    most words a page shows before its first heading."""
    passing, failing = _first_five_held(place, answered)
    unjudged = []
    for page, view, words in _headline_words(place, answered):
        if view not in WORD_LIMITED_VIEWS:
            unjudged.append(words)
        elif words <= WORDS_BEFORE_HEADLINE:
            passing[CRITERIA[5]] += 1
        else:
            failing[CRITERIA[5]].append(f"{page} ({view}, {words} words)")
    lines = ["## Structural criteria (D14)", "",
             _row(["Criterion", "Pages that hold", "Pages that fail", "Which fail"]),
             _row(["---"] * 4)]
    for criterion in CRITERIA:
        lines.append(_row([criterion, passing[criterion], len(failing[criterion]),
                           ", ".join(failing[criterion])]))
    if unjudged:
        lines.extend(["", "Criterion 6 is judged in Brief and Decide only; in Evidence, a page "
                      f"shows at most {max(unjudged)} words before its first heading."])
    return [*lines, ""]


def _hidden_of(html: str, shown: str) -> list[str]:
    """What the page `html` holds that its text in a view, `shown`, leaves out: each Principal
    finding and each warning or limitation beside one, a Topic page's warnings, and each
    Citation chip. A folded part is shown."""
    page_html = TEMPLATE.sub("", html)
    held = []
    section = FINDINGS.search(page_html)
    if section is not None:
        for item in ITEM.findall(section[1]):
            held.extend(_text_of(paragraph, everything=True)
                        for paragraph in PARAGRAPH.findall(item))
    held.extend(_text_of(warning, everything=True) for warning in WARNING.findall(page_html))
    flat = _one_line(shown)
    hidden = [_one_line(text) for text in held if _one_line(text) not in flat]
    for key, count in Counter(unescape(key) for key in CHIP.findall(page_html)).items():
        if shown.count(f"[cite: {key}]") < count:
            hidden.append(f"Citation chip {key}")
    return hidden


def _cross_check_lines(place: Path, answered: list[Answered]) -> list[str]:
    """The scorecard's part on D18's cross-check: for each Report and view, each Principal
    finding, warning or Citation chip a page hides, or a pass."""
    reports = _reports_of(answered)
    lines = ["## Cross-check: no view hides a Principal finding, a warning beside it, or a "
             "Citation chip (D18)", ""]
    for report, view in _views_of(answered):
        hidden = []
        for page in reports[report]:
            path = place / "pages" / page
            hidden.extend(f"- {report} · {view} · {page}: fail, hides {item}"
                          for item in _hidden_of(path.read_text(encoding="utf-8"),
                                                 render(path, view)))
        if not hidden:
            hidden = [f"- {report} · {view}: pass; every Principal finding, warning and "
                      "Citation chip is shown or folded"]
        lines.extend(hidden)
    return [*lines, ""]


def _figures_of(graded: list[Graded], comments: list[dict[str, object]]) -> Counter[str]:
    """A round's figures to set beside another's: tasks by verdict, comments by kind."""
    figures = Counter(row.verdict for row in graded)
    figures.update(f"{comment['kind']} comments" for comment in comments)
    return figures


def _against_lines(root: Path, round_number: int, figures: Counter[str]) -> list[str]:
    """The round's figures beside the last round's before it."""
    earlier = [int(path.name) for path in (root / SWEEP).iterdir()
               if path.name.isdigit() and int(path.name) < round_number]
    if not earlier:
        return ["## Against the last round", "", "This is the first round.", ""]
    last = max(earlier)
    answered = _agents_with_answers(root, last)
    comments, _ = _comments_with_pages(_round_folder(root, last), last, answered)
    before = _figures_of(_grade_tasks(answered), comments)
    lines = [f"## Against round {last}", "",
             _row(["", f"Round {last}", f"Round {round_number}"]), _row(["---"] * 3)]
    for name in [*VERDICTS, *[f"{kind} comments" for kind in KINDS]]:
        lines.append(_row([name, before[name], figures[name]]))
    return [*lines, ""]


def score(root: Path, round_number: int) -> Path:
    """Score the round `round_number` into its scorecard, beside the last round's figures:
    each task right, wrong or not found, by persona, Report and view; the pages each agent
    opened and their words, and each page's length; the comments by kind and by page; D14's
    structural criteria read from the pages; and D18's cross-check, that no view hides a
    Principal finding, a warning beside it or a Citation chip."""
    place = _round_folder(root, round_number)
    answered = _agents_with_answers(root, round_number)
    graded = _grade_tasks(answered)
    comments, unplaced = _comments_with_pages(place, round_number, answered)
    lines = [f"# Persona sweep, round {round_number}", "",
             f"Scored by `tools/review_output.py score {round_number}` from the answers in "
             f"`{SWEEP}/{round_number}/`.", ""]
    lines.extend(_task_lines(graded))
    lines.extend(_page_lines(place, answered))
    lines.extend(_comment_lines(comments, unplaced, answered))
    lines.extend(_criteria_lines(place, answered))
    lines.extend(_cross_check_lines(place, answered))
    lines.extend(_against_lines(root, round_number, _figures_of(graded, comments)))
    card = root / SCORECARDS / f"{round_number}.md"
    card.parent.mkdir(parents=True, exist_ok=True)
    card.write_text("\n".join(lines), encoding="utf-8")
    return card


# The full walks on the prepared orders that `study` runs: the baseline's, and with
# `every_workflow` the rest, so one Study holds a run of every Workflow.
BASELINE_WORKFLOW = ("example-describe", "example-effects")
EVERY_WORKFLOW = (*BASELINE_WORKFLOW, "example-periods", "example-experiment",
                  "example-forecast")


def study(folder: Path, *, explore: bool = True, every_workflow: bool = False) -> Path:
    """Make the baseline in the new folder `folder`: the example Study, its runs at the
    Toolbox's settings answered as the end-to-end walks answer them (tests/toolbox/
    explore_walks.py), each to its Report: prepare on the orders as the README tutorial
    prepares them (its Split's seed fixed, so the baseline is the same each time), then on the
    staffing with the README's Causal graph drawn, describe on the orders, the tutorial's
    explore run (unless `explore` is False) and effects on the staffing; with
    `every_workflow`, periods, experiment and forecast too. Mark the Study into
    `folder/review/`, and record the commit, the date and each run's folder, from `folder`, in
    `folder/made.json`; return its path."""
    sys.path[:0] = [str(place) for place in WALK_FOLDERS if str(place) not in sys.path]
    import explore_walks as walks
    from export_main import git

    folder.mkdir(parents=True)
    practice = folder / walks.PRACTICE
    example_study(practice)
    go = partial(walks.go_to_the_end, decide=walks.decide_the_dates)
    prepared = walks.OrdersRun("prepare", "orders", walks.tutorial_edit("split"))
    walks.orders_run_walked(practice, prepared, go)
    walks.prepared_staffing(practice, go)
    explored = walks.OrdersRun("explore", walks.TUTORIAL_EXPLORE_RUN,
                               walks.tutorial_edit("objective"))
    walked = EVERY_WORKFLOW if every_workflow else BASELINE_WORKFLOW
    for orders_run in [*([explored] if explore else []),
                       *(walks.ORDERS_RUNS[name] for name in walked)]:
        # At the Toolbox's resamples, the staffing already prepared above.
        walks.orders_run_walked(
            practice, dataclasses.replace(orders_run, fewer_resamples=False, before=None), go)
    mark(practice, folder / REVIEW_FOLDER)
    runs = [run.relative_to(folder).as_posix() for run in sorted(practice.iterdir())
            if RUN_FOLDER_PATTERN.fullmatch(run.name)]
    record = {"commit": git(ROOT, "rev-parse", "HEAD"),
              "date": datetime.now().isoformat(timespec="seconds"), "runs": runs}
    (folder / MADE).write_text(json.dumps(record, indent=2), encoding="utf-8")
    return folder / MADE


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    marking = commands.add_parser("mark")
    marking.add_argument("--comments", type=Path, help="a JSON file of comments for the pages")
    marking.add_argument("folder", type=Path)
    marking.add_argument("destination", type=Path)
    collecting = commands.add_parser("collect")
    collecting.add_argument("output", type=Path)
    collecting.add_argument("files", nargs="+", type=Path)
    briefing = commands.add_parser("brief")
    briefing.add_argument("round", type=int)
    briefing.add_argument("folder", type=Path)
    commands.add_parser("collect-answers").add_argument("round", type=int)
    commands.add_parser("score").add_argument("round", type=int)
    making = commands.add_parser("study")
    making.add_argument("--every-workflow", action="store_true",
                        help="also run periods, experiment and forecast")
    making.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.command == "mark":
        print(mark(args.folder, args.destination, args.comments))
    elif args.command == "collect":
        print(collect(args.files, args.output))
    elif args.command == "brief":
        print("\n".join(brief(ROOT, args.round, args.folder)))
    elif args.command == "collect-answers":
        print(collect_answers(ROOT, args.round))
    elif args.command == "study":
        print(study(args.folder, every_workflow=args.every_workflow))
    else:
        print(score(ROOT, args.round))


if __name__ == "__main__":
    main()
