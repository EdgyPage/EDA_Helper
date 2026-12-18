"""The page module: every page the Toolbox writes (the Report, the Dashboard, the Statistics
guide, the Study overview) is built from here. Ported from SQL-Composer's `html_page.py`; the
standard each page keeps is "HTML pages" in `docs/agents/standards.md`.

A page is `page(title, body, css, script)`: the head, the colour tokens and the base CSS come
from here, and `css` and `script` are the page's own pieces after them, in order: its own,
each graph kind's CSS from the chart files, and those it takes from here, such as
CAUSAL_GRAPH_CSS and CITATION_SCRIPT.

- **Colours:** COLOURS, written in `text.py` and re-exported here with `tokens_css`, is the
  one place a colour is written: Okabe–Ito for categories, viridis for scales, never jet or
  a rainbow. CSS names each as `var(--name)`, so a palette change is an edit to COLOURS
  alone. Text takes only the `text` tokens, never a series or scale colour, and colour is
  never the only cue: a mark also differs by shape, line or label.
- **Numbers:** the formatters from `text.py` are re-exported here for use on pages.
- **The article's parts**, which every page may use:
  - `article`, a page's `ArticleSection`s beside a sticky contents rail, one column below
    about 900 px. Each section has one shape: its Headline or plain label, its finding, its
    graph, then How we know, folded, which `how_we_know_html` writes with the Source line
    last in small monospace.
  - `collapsed`, a closed `<details>`.
  - `figure`, a graph with its caption, its data table and its own How we know.
  - `citation_chip` with `artifact_previews`, a link to the Artifact's Data packet file, which
    previews the Artifact on hover or keyboard focus when scripts run.
- **Tables:** `data_table` is the one function that writes a table of numbers and text.
- **Scripts:** ELEMENT_SCRIPT, its `make` and `svgElement`, is the one element builder,
  which `page` writes before a page's own script pieces.
- **Escapes:** `escaped_text` is the one function that escapes text a page shows, and
  `json_in_script` the one that writes JSON inside a `<script>`.
- **Checks:** `problems_in_page` lists where a page breaks the colour and `style=` rules. The
  offline rule has its own reader, `tools/offline_policy.py`, which a test runs on each page.

Nothing a page loads comes from outside its own file: no font, script, stylesheet or image.
"""

from __future__ import annotations

import html
import json
import math
import re
from dataclasses import dataclass
from pathlib import PurePosixPath

import numpy as np
import pandas as pd

from .records import ArtifactData
# Re-exported: numbers and colour tokens live in text.py, below the statistics modules
# that write numbers too.
from .text import (  # noqa: F401
    COLOURS, MINUS, duration_text, number_text, p_value_text, percent_text, tokens_css,
)

# The CSS every page starts with, after its tokens: the page, and the article's parts.
BASE_CSS = """\
*{box-sizing:border-box}
body{margin:0;font:15px/1.5 system-ui,sans-serif;color:var(--text);background:var(--page)}
header{padding:14px 24px;background:var(--surface);border-bottom:1px solid var(--rule)}
h1{font-size:20px;margin:0} h2{font-size:18px;margin:0 0 8px} h3{font-size:16px}
main{padding:16px 24px 64px}
a{color:var(--text-link)}
a:focus-visible,summary:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
.muted{color:var(--text-muted)} .num{text-align:right;font-variant-numeric:tabular-nums}
code,pre{font-family:ui-monospace,monospace} pre{background:var(--code-fill);padding:8px;\
overflow:auto}
table{border-collapse:collapse;background:var(--surface);font-size:13px}
th,td{border-bottom:1px solid var(--rule-faint);padding:4px 8px;text-align:left}
.article-grid{display:grid;grid-template-columns:200px minmax(0,1fr);gap:24px}
.contents{position:sticky;top:12px;align-self:start;max-height:calc(100vh - 24px);\
overflow:auto;font-size:14px}
.contents ol{padding-left:18px;margin:6px 0}
article>section{margin-bottom:32px}
.facts{color:var(--text-muted);font-size:14px}
.level{display:inline-block;padding:0 8px;border:1px solid var(--rule);border-radius:10px;\
background:var(--chip-fill);color:var(--text)}
details.collapsed{margin:8px 0;padding:4px 10px;background:var(--surface);\
border:1px solid var(--rule-faint);border-radius:6px}
details.collapsed>summary{cursor:pointer;color:var(--text-muted)}
.source-line{font:12px/1.4 ui-monospace,monospace;color:var(--text-muted);\
overflow-wrap:anywhere}
.figure{margin:12px 0;padding:10px;background:var(--surface);\
border:1px solid var(--rule-faint);border-radius:8px}
.chart{display:block;width:100%;max-width:560px;height:auto}
figcaption{font-size:12px;color:var(--text-muted)} .figure-files{display:block}
.cite{display:inline-block;margin:0 1px;padding:0 6px;font-size:12px;text-decoration:none;\
border:1px solid var(--text-link);border-radius:10px}
.cite:hover,.cite:focus{background:var(--chip-fill)}
.preview{position:absolute;z-index:10;width:400px;max-width:calc(100vw - 16px);padding:8px;\
font-size:12px;background:var(--surface);border:1px solid var(--rule);border-radius:8px;\
box-shadow:0 4px 16px var(--shadow)}
.preview .chart{max-width:100%} .preview-caption{color:var(--text-muted)}
@media (max-width:900px){.article-grid{grid-template-columns:minmax(0,1fr)}\
.contents{position:static}}"""

# The Causal graph's CSS, for the Report and the Dashboard, which both draw it: each Node a
# <g class="node"> holding its <rect> and its <text>, the last Node also "target", one with no
# Unit key also "keyless"; each edge a <path class="edge"> and its arrowhead a
# <path class="arrowhead">, drawn as a path of its own (an SVG marker would need url(), which
# the offline policy refuses); an edge the search found, not drawn by the person, also
# "found". A Node or edge on the path the person picked is "lit", the rest "dim".
CAUSAL_GRAPH_CSS = """\
.causal-graph{display:block;width:100%;height:auto}
.node rect{fill:var(--node-fill);stroke:var(--node-edge);stroke-width:1.5}
.node.target rect{stroke-width:3} .node.keyless rect{stroke-dasharray:5 3}
.node text{fill:var(--text);font-size:13px}
.node .findings{fill:var(--text-muted);font-size:11px}
.node:focus{outline:none} .node:focus-visible rect{stroke:var(--focus);stroke-width:3}
.edge{fill:none;stroke:var(--edge);stroke-width:1.5} .edge.found{stroke-dasharray:6 4}
.arrowhead{fill:var(--edge)}
.dim{opacity:.2} .node.lit rect,.edge.lit{stroke:var(--edge-lit);stroke-width:2.5}
.arrowhead.lit{fill:var(--edge-lit)}"""

# The one element builder every page's script uses, which page() writes first in each page
# that has a script: no other script piece calls createElement.
ELEMENT_SCRIPT = """\
// The element builder: every element a page's script makes is made here. Text is added as
// text, never as markup.

// A new element: `tag`, with `properties` set on it (such as className or textContent), and
// `children` added, each an element or text.
function make(tag, properties, children) {
  const element = Object.assign(document.createElement(tag), properties);
  element.append(...children);
  return element;
}

// A new SVG element `tag`, with `attributes` and `children`, in the namespace of the first
// <svg> the page holds, so the script writes no address.
function svgElement(tag, attributes, children) {
  const namespace = document.querySelector('svg').namespaceURI;
  const element = document.createElementNS(namespace, tag);
  for (const [name, value] of Object.entries(attributes)) {
    element.setAttribute(name, String(value));
  }
  element.append(...children);
  return element;
}
"""

# The Citation chips' script. A chip is <a class="cite" data-preview="<id>">, where <id> is
# the id of the <template> holding its Artifact's preview, as preview_id_of names it.
CITATION_SCRIPT = """\
// The Citation chips' script: a chip previews its Artifact (its title, graph and caption)
// while the mouse is over it or the keyboard is on it, and Escape closes the preview. With
// scripts off, a chip is a plain link to the Artifact's file in the Data packet. Plain
// JavaScript that any browser runs, with nothing to install or download.

// The one box every preview shows in, made the first time a preview opens.
function previewBox() {
  let box = document.getElementById('artifact-preview');
  if (!box) {
    box = make('div', {id: 'artifact-preview', className: 'preview', hidden: true}, []);
    box.setAttribute('role', 'tooltip');
    document.body.appendChild(box);
  }
  return box;
}

// Show the chip's preview just under it, kept inside the window's width. The preview is a
// copy of its <template>, whose text Python escaped, so no text becomes markup here.
function showPreview(chip) {
  const template = document.getElementById(chip.dataset.preview);
  if (!template) {
    return;
  }
  const box = previewBox();
  box.replaceChildren(template.content.cloneNode(true));
  box.hidden = false;
  const chipBounds = chip.getBoundingClientRect();
  const leftmost = window.scrollX + 8;
  const rightmost = window.scrollX + document.documentElement.clientWidth - box.offsetWidth - 8;
  const left = Math.max(leftmost, Math.min(window.scrollX + chipBounds.left, rightmost));
  box.style.left = left + 'px';
  box.style.top = (window.scrollY + chipBounds.bottom + 6) + 'px';
  chip.setAttribute('aria-describedby', box.id);
}

function hidePreview(chip) {
  chip.removeAttribute('aria-describedby');
  const box = document.getElementById('artifact-preview');
  if (!box) {
    return;
  }
  box.hidden = true;
  box.replaceChildren();
}

document.querySelectorAll('a.cite[data-preview]').forEach(chip => {
  // The chip's title is for a page without scripts: here the preview shows it.
  chip.removeAttribute('title');
  chip.addEventListener('mouseenter', () => showPreview(chip));
  chip.addEventListener('focus', () => showPreview(chip));
  chip.addEventListener('mouseleave', () => hidePreview(chip));
  chip.addEventListener('blur', () => hidePreview(chip));
  chip.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      hidePreview(chip);
    }
  });
});
"""

# What would end a page's <style> or <script> before its end tag.
END_OF_STYLE = re.compile(r"</style", re.IGNORECASE)
END_OF_SCRIPT = re.compile(r"</script", re.IGNORECASE)
# The start of a link that leaves the page's folder: a scheme such as javascript: or C:, or
# a path from the top of a drive or a site.
LEAVES_THE_FOLDER = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:|[/\\]")

# The column of a table that holds a draw's seed, which a table writes with no commas.
SEED_COLUMN = "seed"
# The test and adjustment column names in Report artifacts and Model cards.
P_VALUE_COLUMNS = frozenset({"p_value", "adjusted_p_value", "bh_adjusted_p_value",
                             "p-value", "adjusted p-value", "rank test p-value"})

# What json_in_script writes in place of each character that could end a <script> or a line
# of JavaScript.
SCRIPT_ESCAPES = {"<": "\\u003c", ">": "\\u003e", "&": "\\u0026", "\u2028": "\\u2028",
                  "\u2029": "\\u2029"}


_NUMERIC_TABLE_CLASS = "right-numbers"
_NUMERIC_TABLE_CSS = (f".{_NUMERIC_TABLE_CLASS}>tbody>tr>td:not([class])"
                      "{text-align:right;font-variant-numeric:tabular-nums}")


def page(title: str, body: str, css: list[str], script: list[str]) -> str:
    """An HTML page, whole: titled `title`, its CSS the colour tokens and BASE_CSS, then the
    pieces of `css` in order; `body` inside its <body>; then, if `script` has any piece, one
    <script> holding ELEMENT_SCRIPT, the element builder, then each piece in order. `body`
    and each piece are written as given, so any text in them is escaped already; a piece
    that would end its own <style> or <script> early is a ValueError."""
    for piece in css:
        if END_OF_STYLE.search(piece):
            raise ValueError(f"A CSS piece would end the page's <style> early: {piece[:80]}")
    for piece in script:
        if END_OF_SCRIPT.search(piece):
            raise ValueError(f"A script piece would end the page's <script> early: "
                             f"{piece[:80]}")
    table_css = extra_styles(body)
    styles = "\n".join([tokens_css(), BASE_CSS, *table_css, *css])
    head = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{escaped_text(title)}</title><style>\n{styles}\n</style></head><body>\n")
    if not script:
        return f"{head}{body}\n</body></html>\n"
    scripts = "\n".join([ELEMENT_SCRIPT, *script])
    return f"{head}{body}\n<script>\n{scripts}\n</script></body></html>\n"


def extra_styles(body: str) -> list[str]:
    """Styles included once when the page contains a numeric table."""
    return [_NUMERIC_TABLE_CSS] if f'{_NUMERIC_TABLE_CLASS}">' in body else []


def escaped_text(text: str) -> str:
    """`text`, from the person's data or Run file, escaped to show as text in a page, or as
    an attribute's value: & < > and both quotes become their HTML codes. The one function
    that escapes page text."""
    return html.escape(text, quote=True)


def link_html(href: str, label: str) -> str:
    """A link to `href` that reads `label`, both escaped as `escaped_text` escapes them. The
    one builder of a link to another file or place."""
    return f'<a href="{escaped_text(href)}">{escaped_text(label)}</a>'


def json_in_script(value: object) -> str:
    """`value`, any JSON value, written as JSON that is safe inside a page's `<script>`: each
    < > and & written as its code, so no text in it can end the script, and each line or
    paragraph separator too. The one function that escapes JSON in a script.

    NaN and infinity aren't JSON, so a value holding one is a ValueError: write None."""
    text = json.dumps(value, ensure_ascii=False, allow_nan=False)
    for character, code in SCRIPT_ESCAPES.items():
        text = text.replace(character, code)
    return text


# --- The article's parts ----------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class ArticleSection:
    """One section of an article, in the shape every section has. It opens with its
    `headline`, the sentence stating its finding, or, for a section with no single finding,
    its plain `label`. The contents rail always names it by `label`, even where a Headline
    opens it. Then come its `finding`, its essential `graph`, How we know, folded, holding
    `how_we_know` (its method and caveats) and `source_line` (its Source line, where it came
    from), and last the Analyst `note`, if written. `anchor`, `label`, `headline` and
    `source_line` are text, escaped here; the rest are HTML, written as given."""

    anchor: str
    label: str
    headline: str = ""
    finding: str = ""
    graph: str = ""
    how_we_know: str = ""
    source_line: str = ""
    note: str = ""

    def html(self) -> str:
        """The section's `<section>`, its id its anchor."""
        heading = self.headline
        if not heading:
            heading = self.label
        parts = (self.finding, self.graph, how_we_know_html(self.how_we_know, self.source_line),
                 self.note)
        return (f'<section id="{escaped_text(self.anchor)}">'
                f"<h2>{escaped_text(heading)}</h2>\n"
                f'{"".join(parts)}\n</section>')


def article(sections: list[ArticleSection]) -> str:
    """The article layout: a contents rail that links each section by its label, beside the
    sections, one under another. The rail stays in sight as the page scrolls; below about
    900 px wide the page is one column, with the rail above."""
    rail = "".join(f"<li>{link_html(f'#{section.anchor}', section.label)}</li>"
                   for section in sections)
    sections_html = "\n".join(section.html() for section in sections)
    return ('<div class="article-grid"><nav class="contents" aria-label="Contents">'
            f"<b>Contents</b><ol>{rail}</ol></nav>\n<article>\n{sections_html}\n"
            "</article></div>")


def how_we_know_html(method: str, source_line: str) -> str:
    """How we know, folded: `method`, the method and its caveats as HTML, written as given,
    so whoever built it escaped its text; then `source_line`, the Source line saying where the
    result came from, as text, escaped here and written in small monospace. Nothing where both
    are empty."""
    if not method and not source_line:
        return ""
    line = f'<p class="source-line">{escaped_text(source_line)}</p>' if source_line else ""
    return collapsed("How we know", f"{method}{line}")


@dataclass(frozen=True, kw_only=True)
class HtmlCell:
    """A cell of a data table given as HTML, written as it is, not escaped again, such as a
    link: `html` was escaped where it was built. `css_class` is the cell's own class, such as
    "n" for a cell saying its n; empty for none."""

    html: str
    css_class: str = ""


_NUMBER_CELL = '<td class="num">'
_TEXT_CELL = '<td class="text">'
_TABLE_CELL = "<td>"
_EMPTY_CELL = "<td></td>"
# Leave small savings alone. The table-level rule itself costs about this many bytes.
_LEAST_COMPACT_SAVING = 128


def data_table(data: pd.DataFrame, note: str = "", *, row_classes: list[str] | None = None,
               row_ids: list[str] | None = None, table_class: str = "",
               p_value_columns: frozenset[str] = frozenset()) -> str:
    """The HTML table of `data`, the one function that writes a table a page shows: its column
    names as headers, its text escaped, its numbers right-aligned as `number_text` writes
    them, a missing value empty; a seed column's numbers as they are, since a seed names a
    draw and is no amount (20240101, not 20,240,101); an `HtmlCell` as its HTML, with its own
    class. `note`, where given, is its caption; `row_classes`, where given, each row's class,
    one for each row (empty for none), as does `row_ids` for its anchor, and `table_class`
    gives the table's own class. A row class or id count that differs from the number of
    rows is a ValueError, a bug in the code that asked. `p_value_columns` marks
    the names of columns that contain p-values. A numeric-heavy table may align its numbers
    from one table class, when that takes fewer bytes than marking individual numeric cells."""
    head = "".join(f"<th>{escaped_text(str(name))}</th>" for name in data.columns)
    seeds = [str(name) == SEED_COLUMN for name in data.columns]
    p_values = [name in p_value_columns for name in data.columns]
    if row_classes is None:
        row_classes = [""] * len(data)
    if len(row_classes) != len(data):
        raise ValueError(f"{len(row_classes)} row classes for a table of {len(data)} rows: "
                         "give one for each row.")
    if row_ids is None:
        row_ids = [""] * len(data)
    if len(row_ids) != len(data):
        raise ValueError(f"{len(row_ids)} row ids for a table of {len(data)} rows: "
                         "give one for each row.")
    caption = ""
    if note:
        caption = f"<caption>{escaped_text(note)}</caption>"
    rows = []
    for values, row_class, row_id in zip(data.itertuples(index=False), row_classes, row_ids,
                                        strict=True):
        cells = [_table_cell(value, is_seed, is_p_value)
                 for value, is_seed, is_p_value in zip(values, seeds, p_values, strict=True)]
        anchor = f' id="{escaped_text(row_id)}"' if row_id else ""
        rows.append((f"<tr{anchor}{_class_attribute(row_class)}>", cells))
    table_class, compact = _table_alignment(rows, table_class)
    body = "".join(f"{opening}{''.join(map(_compact_cell, cells) if compact else cells)}</tr>"
                   for opening, cells in rows)
    return (f"<table{_class_attribute(table_class)}>{caption}<thead><tr>{head}</tr></thead>"
            f"<tbody>{body}</tbody></table>")


def data_preview(data: pd.DataFrame) -> str:
    """Show the ends of a long graph table whose full data is in its linked CSV."""
    end = 4
    if len(data) <= 2 * end:
        return data_table(data)
    shown = pd.concat([data.head(end), data.tail(end)])
    return data_table(shown, note="First and last four rows. The linked CSV gives every row.")


def _table_alignment(rows: list[tuple[str, list[str]]], table_class: str) -> tuple[str, bool]:
    """Choose table-level numeric alignment when it removes enough actual markup."""
    numeric_bytes = len(_NUMBER_CELL) - len(_TABLE_CELL)
    if not rows or len(rows) * len(rows[0][1]) * numeric_bytes < _LEAST_COMPACT_SAVING:
        return table_class, False
    numeric = 0
    unmarked_text = 0
    for _, cells in rows:
        numeric += sum(cell.startswith(_NUMBER_CELL) for cell in cells)
        unmarked_text += sum(cell.startswith(_TABLE_CELL) and cell != _EMPTY_CELL
                             for cell in cells)
    aligned_class = f"{table_class} {_NUMERIC_TABLE_CLASS}".strip()
    class_bytes = len(_class_attribute(aligned_class)) - len(_class_attribute(table_class))
    saved = (numeric * numeric_bytes - unmarked_text * (len(_TEXT_CELL) - len(_TABLE_CELL))
             - class_bytes)
    if saved >= _LEAST_COMPACT_SAVING:
        return aligned_class, True
    return table_class, False


def _compact_cell(cell: str) -> str:
    """Move numeric alignment to the table and retain left alignment on unmarked text."""
    if cell.startswith(_NUMBER_CELL):
        return f"{_TABLE_CELL}{cell[len(_NUMBER_CELL):]}"
    if cell.startswith(_TABLE_CELL) and cell != _EMPTY_CELL:
        return f"{_TEXT_CELL}{cell[len(_TABLE_CELL):]}"
    return cell


def _class_attribute(css_class: str) -> str:
    """An element's class attribute, escaped; nothing for an empty class."""
    if css_class == "":
        return ""
    return f' class="{escaped_text(css_class)}"'


def _table_cell(value: object, is_seed: bool, is_p_value: bool) -> str:
    """One cell of a data table: an `HtmlCell` as its HTML, with its class; a number
    right-aligned, a missing one empty, text escaped; a seed, `is_seed`, written whole with no
    commas."""
    if isinstance(value, HtmlCell):
        return f"<td{_class_attribute(value.css_class)}>{value.html}</td>"
    if value is None or value is pd.NA or value is pd.NaT:
        return _EMPTY_CELL
    if isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(
            value, (bool, np.bool_)):
        number = float(value)
        if math.isnan(number):
            return _EMPTY_CELL
        if is_seed:
            return f"{_NUMBER_CELL}{round(number)}</td>"
        shown = p_value_text(number, label=False) if is_p_value else number_text(number)
        return f"{_NUMBER_CELL}{escaped_text(shown)}</td>"
    return f"{_TABLE_CELL}{escaped_text(str(value))}</td>"


def collapsed(summary: str, body: str) -> str:
    """A section that starts closed, such as "How this was computed" or a Predictor's
    Lineage: `summary`, text escaped here, is the line a click opens it by; `body` is
    HTML."""
    return (f'<details class="collapsed"><summary>{escaped_text(summary)}</summary>{body}'
            "</details>")


def caption_id_of(artifact_id: str) -> str:
    """The id of the caption of the figure showing the Artifact `artifact_id`, which its
    graph's `aria-labelledby` names."""
    return f"caption-{artifact_id}"


def preview_id_of(artifact_id: str) -> str:
    """The id of the <template> holding the Artifact `artifact_id`'s preview, which
    CITATION_SCRIPT opens from a Citation chip."""
    return f"preview-{artifact_id}"


def figure(artifact: ArtifactData, method: str, packet_files: list[str], data_table: str,
           source_line: str) -> str:
    """A graph Artifact as a figure: its graph, then its caption, carrying the Artifact's id,
    title, caption and n and a link to each of `packet_files`, its files in the Data packet as
    the page links them; then `data_table`, the HTML <table> of the data the graph draws, in a
    closed section; then its How we know, folded. `method` is its bin or interval method,
    such as "Freedman–Diaconis bins of 0.25 km": HTML, so plain text is escaped by the caller
    first, and given its closing period here where it has none. `source_line` is where the
    graph came from, as text, which its SVG holds too as its `<desc>`. The Artifact's text and
    the Source line are escaped here; the method, the graph and the table are written as
    given, so whoever built them escaped their text."""
    if artifact.svg is None:
        raise ValueError(f"The Artifact {artifact.id} has no graph to show in a figure.")
    links = []
    for packet_file in packet_files:
        name = PurePosixPath(packet_file).name
        links.append(link_html(packet_href(packet_file), name))
    caption = (f'<figcaption id="{escaped_text(caption_id_of(artifact.id))}">'
               f'<b>{escaped_text(artifact.id)}</b> {escaped_text(artifact.title)}. '
               f"{escaped_text(artifact.caption)} "
               f'<span class="figure-n">n = {number_text(artifact.n)}</span>. '
               f'<span class="figure-files">Data packet: {" · ".join(links)}</span>'
               "</figcaption>")
    period = "" if method.endswith(".") else "."
    method_note = f'<p class="figure-method">{method}{period}</p>' if method else ""
    return (f'<figure class="figure">{artifact.svg}{caption}'
            f'{collapsed("The data behind this graph", data_table)}'
            f"{how_we_know_html(method_note, source_line)}</figure>")


def packet_href(packet_file: str) -> str:
    """`packet_file`, a path to a file in the Data packet from the page's folder, checked to
    be a link's href, for `link_html` to escape. A path that would leave that folder (a scheme
    such as `javascript:`, a drive, or a path from the top, `/`) is a ValueError: a Data packet
    file sits beside its page, and a first folder or file name with a colon would read as a
    scheme."""
    if LEAVES_THE_FOLDER.match(packet_file):
        raise ValueError(f"{packet_file} isn't a path from the page's folder.")
    return packet_file


def packet_link(packet_file: str) -> str:
    """`packet_file`, checked as `packet_href` checks it, escaped to be a link's href."""
    return escaped_text(packet_href(packet_file))


def citation_chip(artifact: ArtifactData, packet_file: str) -> str:
    """A Citation chip: a link, named by the Artifact's id, to its file in the Data packet,
    `packet_file`, as the page links it. With scripts off it is a plain link whose title is
    the Artifact's; with CITATION_SCRIPT it previews the Artifact on hover or keyboard focus,
    from the page's `artifact_previews`."""
    return (f'<a class="cite" href="{packet_link(packet_file)}" '
            f'data-artifact="{escaped_text(artifact.id)}" '
            f'data-preview="{escaped_text(preview_id_of(artifact.id))}" '
            f'title="{escaped_text(artifact.title)}">{escaped_text(artifact.id)}</a>')


def artifact_previews(artifacts: list[ArtifactData]) -> str:
    """The preview of each of `artifacts` that a Citation chip opens: its id and title, its
    graph if it has one, and its caption, each in a <template>, which a browser never shows
    by itself. A page holds one per Artifact its chips cite."""
    templates = []
    for artifact in artifacts:
        graph = ""
        if artifact.svg is not None:
            graph = artifact.svg
        templates.append(
            f'<template id="{escaped_text(preview_id_of(artifact.id))}">'
            f'<div class="preview-title"><b>{escaped_text(artifact.id)}</b> '
            f"{escaped_text(artifact.title)}</div>{graph}"
            f'<div class="preview-caption">{escaped_text(artifact.caption)}</div></template>')
    return "\n".join(templates)


# --- The checks a page passes ---------------------------------------------------------------

# The CSS properties that take a colour.
COLOUR_PROPERTIES = frozenset({
    "color", "background", "background-color", "fill", "stroke", "border", "border-top",
    "border-right", "border-bottom", "border-left", "border-color", "border-top-color",
    "border-right-color", "border-bottom-color", "border-left-color", "outline",
    "outline-color", "box-shadow", "text-shadow", "stop-color", "flood-color",
    "lighting-color", "caret-color", "accent-color", "text-decoration-color", "column-rule",
    "column-rule-color",
})
# The words a colour property's value may hold besides its tokens and its sizes.
NOT_COLOURS = frozenset({
    "none", "transparent", "currentcolor", "inherit", "initial", "unset", "solid", "dashed",
    "dotted", "double", "inset", "thin", "medium", "thick", "auto", "!important",
})
CSS_SIZE = re.compile(r"-?\d*\.?\d+(?:px|em|rem|%|pt|ex|ch|vw|vh)?")
WRITTEN_COLOUR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch"
                            r"|color)\(", re.IGNORECASE)
TOKEN_USE = re.compile(r"var\(\s*--([\w-]+)\s*\)")
STYLE_BLOCK = re.compile(r"<style[^>]*>(.*?)</style>", re.DOTALL | re.IGNORECASE)
CSS_RULE = re.compile(r"([^{}]*)\{([^{}]*)\}")
CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
# Markup a page or its script writes: a style= attribute, and a colour given as an
# attribute, such as fill="#f00", rather than by a class.
STYLE_ATTRIBUTE = re.compile(r"<[^<>]*?\sstyle\s*=", re.IGNORECASE)
COLOUR_ATTRIBUTE = re.compile(
    r"<[^<>]*?\s(?:fill|stroke|color|stop-color|flood-color|lighting-color|bgcolor)\s*=\s*"
    r"[\"']?(?!none\b|currentcolor\b|transparent\b)[^\s\"'>]*", re.IGNORECASE)
# A script setting a colour: through element.style, or as an attribute.
SCRIPT_COLOUR = re.compile(
    r"\.style\.(?:color|background|fill|stroke|border|outline)\w*\s*=(?!=)"
    r"|setAttribute\(\s*[\"'](?:fill|stroke|color|style)[\"']", re.IGNORECASE)
# The last part of a CSS selector that picks SVG text, whose fill is its text's colour.
SVG_TEXT = re.compile(r"(?:^|[\s>+~])(?:text|tspan)\b[^\s>+~]*$")


def problems_in_page(text: str) -> list[str]:
    """Each place the page `text` breaks the page rules a reader can't be trusted to see: a
    style= attribute; a colour written anywhere but the colour table, as CSS or as an
    attribute, or set by a script; a colour token the table doesn't hold, or one defined
    outside it; and text wearing a colour that isn't a `text` token. A page the module
    builds has none. Each is a sentence naming what it found; an empty list is a page that
    keeps the rules.

    SVG text takes its colour from `fill`, which the check reads as text's only under a
    selector naming the `text` or `tspan` element, so a chart's CSS writes `text.tick`, not
    `.tick`, for its labels. The offline rule is not read here: `tools/offline_policy.py`'s
    `external_references` reads a page for it."""
    problems = []
    tokens = tokens_css()
    if tokens not in text:
        problems.append("The page doesn't hold the colour table: build it with page.page.")
    for match in STYLE_ATTRIBUTE.finditer(text):
        problems.append(f"A style= attribute, where a class should be: {match.group()}")
    for match in COLOUR_ATTRIBUTE.finditer(text):
        problems.append(f"A colour given as an attribute, where a class should be: "
                        f"{match.group()}")
    for match in SCRIPT_COLOUR.finditer(text):
        problems.append(f"A script sets a colour: {match.group()}")
    for name in TOKEN_USE.findall(text):
        if name not in COLOURS:
            problems.append(f"var(--{name}) names no colour in the table.")
    for style in STYLE_BLOCK.findall(text):
        problems += problems_in_css(CSS_COMMENT.sub("", style.replace(tokens, "", 1)))
    return problems


def problems_in_css(css: str) -> list[str]:
    """Each declaration in `css`, the colour table taken out, that writes a colour or
    defines a token of its own, or gives text a colour that isn't a `text` token."""
    problems = []
    for selector, declarations in CSS_RULE.findall(css):
        for declaration in declarations.split(";"):
            name, _, value = declaration.partition(":")
            problem = problem_in_declaration(selector.strip(), name.strip().lower(),
                                             value.strip())
            if problem is not None:
                problems.append(problem)
    return problems


def problem_in_declaration(selector: str, name: str, value: str) -> str | None:
    """What is wrong with the CSS declaration `name: value` under `selector`, or None."""
    written = f"{selector}{{{name}:{value}}}"
    if name.startswith("--"):
        return f"A colour token defined outside the colour table: {written}"
    if WRITTEN_COLOUR.search(value):
        return f"A colour written outside the colour table: {written}"
    if name not in COLOUR_PROPERTIES:
        return None
    for word in re.split(r"[\s,()/]+", TOKEN_USE.sub(" ", value)):
        if word and word.lower() not in NOT_COLOURS and not CSS_SIZE.fullmatch(word):
            return f"A colour written outside the colour table: {written}"
    if is_text_colour(selector, name):
        for token in TOKEN_USE.findall(value):
            if not token.startswith("text"):
                return f"Text wearing a colour that isn't a text colour: {written}"
    return None


def is_text_colour(selector: str, name: str) -> bool:
    """Whether the declaration `name` under `selector` sets the colour of text: `color`, or
    the fill of SVG text."""
    if name == "color":
        return True
    if name != "fill":
        return False
    return any(SVG_TEXT.search(part.strip()) for part in selector.split(","))
