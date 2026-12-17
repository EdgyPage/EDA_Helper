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
"""

import argparse
import ast
import json
import re
import shutil
from datetime import datetime
from html import unescape
from itertools import chain
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote
from uuid import uuid4

from eda_helper.page import (ELEMENT_SCRIPT, article, collapsed, escaped_text, json_in_script,
                             page as render_page)
from eda_helper.run_file import RUN_FOLDER_PATTERN
from eda_helper.report_history import published_folder

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = Path(__file__).with_name("review_overlay.html")
IDENTIFIERS = re.compile(r'<(?:section|h[123]|div)[^>]* id="([^"]+)"'
                         r'|data-artifact="([^"]+)"|<b>([\w-]+:[\w.-]+)</b>')
FIELDS = ("id", "page", "anchor", "quote", "kind", "text", "author", "view", "round", "source",
          "artifact")
KINDS = ("wording", "wrong", "missing", "question", "praise")
AUTHORS = ("user", "ops-manager", "logistics-director", "analyst")


class Group(NamedTuple):
    """Pages the start page lists together, by their paths in the review directory, and the
    path of the Data packet folder they cite."""
    name: str
    pages: list[str]
    packet: str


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
    is_study = any(folder.glob("run-*/overview.html"))
    copies, groups = _study(folder) if is_study else _folder(folder)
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
    args = parser.parse_args()
    if args.command == "mark":
        print(mark(args.folder, args.destination, args.comments))
    else:
        print(collect(args.files, args.output))


if __name__ == "__main__":
    main()
