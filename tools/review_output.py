"""Review published Reports on a separate copy of a Study.

    .venv/Scripts/python -m tools.review_output mark STUDY NEW_DIRECTORY

Open index.html. Download comments from each reviewed page. The latest download
for each page includes edits and deletions. Combine the saved files with

    .venv/Scripts/python -m tools.review_output collect NEW_FEEDBACK.md FIRST.json SECOND.json
"""

import argparse
import ast
import json
import re
import shutil
from datetime import datetime
from html import unescape
from pathlib import Path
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


def _locations() -> dict[str, list[str]]:
    """Literal Report keys and Artifact prefixes, as hints for the maintainer."""
    locations: dict[str, list[str]] = {}
    for path in sorted((ROOT / "eda_helper").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
                continue
            if re.fullmatch(r"[\w.-]+(?::[\w.-]*)?", node.value):
                location = f"eda_helper/{path.name}:{node.lineno}"
                locations.setdefault(node.value, []).append(location)
    return locations


def _source(key: str, locations: dict[str, list[str]]) -> str:
    for size in range(len(key), 2, -1):
        prefix = key[:size]
        if prefix in locations and (prefix == key or prefix.endswith(("-", ":"))):
            return ", ".join(locations[prefix][:4])
    return ""


def _annotate(target: Path, relative: Path, review: str, locations: dict[str, list[str]],
              template: str) -> str:
    html = target.read_text(encoding="utf-8")
    keys = {unescape(match[match.lastindex]) for match in IDENTIFIERS.finditer(html)}
    sources = {key: _source(key, locations) for key in keys}
    data = {"report": relative.as_posix(), "review": review, "sources": sources}
    blob = json_in_script(data)
    overlay = f'<script type="application/json" id="mk-data">{blob}</script>\n'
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
<li>Open a Report overview or jump to a Topic. Select text and choose <b>Comment</b>
beside its heading, table or figure. For a citation, choose <b>+</b> beside it.</li>
<li>Choose <b>Download comments</b> before leaving each reviewed page. Keep the JSON
files together. Use <b>All runs and Data packets</b> to return here.</li>
<li>To combine feedback, run this command from the repository with your JSON file
paths and a new Markdown filename. The latest download for each page replaces
earlier ones, including edits and deletions.
<pre><code>\
.venv/Scripts/python -m tools.review_output collect feedback.md first.json second.json\
</code></pre>
</li></ol>
"""


def _packet(folder: Path, destination: Path) -> str:
    links = [_link(path.relative_to(destination), path.relative_to(folder).as_posix())
             for path in sorted((folder / "packet").rglob("*")) if path.is_file()]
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


def mark(study: Path, destination: Path) -> Path:
    """Copy only published Reports and their evidence to a new review directory."""
    if destination.resolve().is_relative_to(study.resolve()):
        raise ValueError("Choose a review folder outside the Study.")
    entries = sorted(study.glob("run-*/overview.html"))
    if not entries:
        raise ValueError("No published run overviews in this Study.")
    destination.mkdir(parents=True)
    template = OVERLAY.read_text(encoding="utf-8").replace("ELEMENT_SCRIPT", ELEMENT_SCRIPT)
    locations = _locations()
    review = uuid4().hex
    sections = []
    for entry in entries:
        folder = published_folder(entry)
        if folder == entry.parent:
            raise ValueError(f"No Report linked from {entry}")
        run = entry.parent.name
        copy = destination / run / folder.name
        shutil.copytree(folder, copy)
        overview = destination / run / entry.name
        shutil.copyfile(entry, overview)
        relative = overview.relative_to(destination)
        _annotate(overview, relative, review, locations, template)
        links = [f"<b>{_link(relative, 'Report overview')}</b><ul>"]
        for target in sorted(copy.glob("*.html")):
            relative = target.relative_to(destination)
            label = _annotate(target, relative, review, locations, template)
            links.append(f"<li>{_link(relative, label)}</li>")
        links.extend(["</ul>", _packet(copy, destination)])
        sections.append((run, _run_label(run), "\n".join(links)))
    start = destination / "index.html"
    body = _INSTRUCTIONS + article(sections) + "</main>"
    html = render_page("Review Reports", body, [_INDEX_CSS], [_FILTER])
    start.write_text(html, encoding="utf-8")
    return start


def _latest(exports: list[Path]) -> dict[tuple[str, str], dict[str, object]]:
    pages: dict[tuple[str, str], dict[str, object]] = {}
    for path in exports:
        data = json.loads(path.read_text(encoding="utf-8"))
        key = data.get("review", ""), data["report"]
        if key not in pages or (datetime.fromisoformat(data["saved"])
                                > datetime.fromisoformat(pages[key]["saved"])):
            pages[key] = data
    return pages


def _feedback(comment: dict[str, object]) -> list[str]:
    target = comment["section"]
    if comment.get("artifact"):
        target += " · " + comment["artifact"]
    if comment.get("key"):
        target += f' · {comment["key"]}'
    if comment.get("row"):
        target += f' · #{comment["row"]}'
    lines = [f"### {target}", "", f'{comment["time"]} · {comment.get("kind", "comment")} '
             f'({comment["id"]})', ""]
    if comment.get("quote"):
        lines.extend("> " + line for line in comment["quote"].splitlines())
        lines.append("")
    lines.extend([comment["text"], ""])
    if comment.get("pointer"):
        lines.extend(["Possible source — " + comment["pointer"], ""])
    if comment.get("packet"):
        lines.extend(["Data packet — " + ", ".join(comment["packet"]), ""])
    return lines


def collect(exports: list[Path], output: Path) -> Path:
    """Compile each page's latest snapshot, including revisions and deletions."""
    lines = ["# Report feedback", ""]
    for (review, page), data in sorted(_latest(exports).items()):
        lines.extend([f"## {page}", ""])
        if review:
            lines.extend([f"Review {review}", ""])
        for comment in data["comments"]:
            lines.extend(_feedback(comment))
    with output.open("x", encoding="utf-8") as stream:
        stream.write("\n".join(lines))
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    copy = commands.add_parser("mark")
    copy.add_argument("study", type=Path)
    copy.add_argument("destination", type=Path)
    combine = commands.add_parser("collect")
    combine.add_argument("output", type=Path)
    combine.add_argument("exports", nargs="+", type=Path)
    args = parser.parse_args()
    if args.command == "mark":
        print(mark(args.study, args.destination))
    else:
        print(collect(args.exports, args.output))


if __name__ == "__main__":
    main()
