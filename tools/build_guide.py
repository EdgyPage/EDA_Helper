"""Build the Statistics guide's page, `eda_helper/guide.html`, from its Markdown entries.

    .venv/Scripts/python tools/build_guide.py

Each entry is one Markdown file in `docs/guide/`, named for its anchor: `welch-t.md` is shown
at `#guide-welch-t`. A file whose name starts with `_`, such as the template, is not an entry.
Each entry copies `docs/guide/_template.md`: its title, then four lines (its level, Green Belt,
Black Belt or Beyond; its kind, Method or Idea; what it runs as; and whether its sources were
checked first-hand), then its parts, each a `##` heading, in the order of `PARTS`. "Going
further" may be left out of a Green Belt entry only.

Only the Markdown the template uses is read: paragraphs, `-` lists, `code` and **bold**. The
build refuses the other Markdown an author might reach for in a part (another heading, a
numbered list, a `*` or `+` list, a code fence, a quote, a table, a rule, a `[link](...)`)
and an address with its `https://`, which would make the page reach off itself: write a
source's address without it, as plain text a reader types on another computer.

The page is built by the Toolbox's page module, `eda_helper/page.py`: an introduction, then
the Model library, a table of every row of the models table (`suite_models.MODELS`, whose
data is `eda_helper/rules.json`'s) and the out rows with their reasons, then the Graph menu, a
table of every kind of graph a Graph request may ask for (`graph_menu.MENU`, whose data is
`rules.json`'s too), then the Ideas, then the Methods, each sorted by name. It records the
fingerprint of everything it was built from (`sources_fingerprint_of`): the export
(`tools/export_main.py`) refuses a page whose fingerprint is not its sources' now, and a page
holding an entry whose sources were not checked. Only the build tickets a build map's Notes
name rebuild the page; every other ticket adds its Markdown entry alone. Since `page.py`,
`suite_models.py`, `graph_menu.py` and `rules.json` are among the sources, a change to one
leaves the page to rebuild too.
"""

from __future__ import annotations

import hashlib
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from eda_helper.graph_menu import MenuKind
    from eda_helper.suite_models import ModelRow

ROOT = Path(__file__).resolve().parent.parent
GUIDE_FOLDER = "docs/guide"
PAGE = "eda_helper/guide.html"
# The files the page is built by, besides its entries: a change to one changes the page.
BUILT_BY = ("eda_helper/page.py", "eda_helper/guide.py", "tools/build_guide.py",
            "eda_helper/suite_models.py", "eda_helper/graph_menu.py", "eda_helper/rules.json")
LEVELS = ("Green Belt", "Black Belt", "Beyond")
KINDS = ("Method", "Idea")
# The four lines under an entry's title, in order.
FACTS = ("Level", "Kind", "Runs as", "Source checked")
# An entry's parts, each a `##` heading, in order (v1-29 Q118).
PARTS = ("What it is", "When the Toolbox runs or proposes it",
         "What it assumes, and how the Toolbox checks", "Its effect size, and how to read it",
         "What it can't tell you", "Going further", "Sources")
OPTIONAL_FOR_GREEN_BELT = "Going further"
IDEA_RUNS_AS = "an Idea"
# A Method's "Runs as" names a suite-table row, `suite_tests: welch_t`, or, with no row, a
# function, `collinearity.vif` (gap G5), each in backticks, joined by commas.
ROW_OR_FUNCTION = re.compile(r"suite_\w+: \w+|\w+\.\w+")
NAMED = re.compile(r"`([^`]+)`")
# A fact's line, such as "Level: Black Belt"; a line that isn't one continues the fact above.
FACT_LINE = re.compile(r"^(\w[\w ]*): ", re.MULTILINE)
# What an entry may not hold in a part: Markdown the build doesn't read, and an address that
# would make the page reach off itself.
NOT_READ = re.compile(r"^(?:#|\d+\.\s|[*+]\s|```|>|\||---)|\]\(", re.MULTILINE)
ADDRESS = re.compile(r"\b(?:https?|ftp)://", re.IGNORECASE)
CODE = re.compile(r"(`[^`]+`)")
BOLD = re.compile(r"\*\*(.+?)\*\*")
FINGERPRINT = re.compile(r"<!-- guide sources: (sha256:[0-9a-f]{64}) -->")
SOURCE_CHECK = re.compile(r'data-entry="([^"]+)" data-source-checked="(yes|no)"')
ABOUT_ANCHOR = "about-this-guide"
ABOUT = """\
<p>Each entry explains one method the Toolbox runs, or one idea behind how it reports, for a
reader who knows statistics at Six Sigma Green Belt level. A Report links each method it uses
to its entry here, and copies the entries it uses into its Methods appendix, so they match the
Toolbox that ran.</p>
<ul><li><strong>Level</strong> says how far past Green Belt the entry goes: Green Belt, Black
Belt, or Beyond. The further past Green Belt, the more its "Going further" part explains.</li>
<li>The <strong>Model library</strong> comes first: every model the Toolbox can fit, in one
table. Then the <strong>Ideas</strong>: why the Toolbox reports as it does. Then the
<strong>Methods</strong>, each naming where the Toolbox runs it: a row of one of its tables,
such as <code>suite_distributions: normal</code> (its tables list the tests, models,
transforms, distributions and control charts), or a function, such as
<code>collinearity.vif_table</code>.</li>
<li><strong>Source checked</strong> says whether every source the entry lists was read
first-hand ("yes") or not yet ("no"). Each source's address is written out for you to open on
a computer with a network; this page loads nothing from outside its own file.</li></ul>"""
MODEL_LIBRARY_ANCHOR = "model-library"
MODEL_LIBRARY = """\
<p>Every model the Toolbox can fit, one row each: the name the Run file's <code>suite</code>
and a Report call it, with its title, what it is for, the Target types it takes ("no
Target" for a model that predicts none), and its tier: <strong>always
run</strong> for every Target its type allows; <strong>proposed</strong>, fitted once a
Decision accepts its Proposal; <strong>run when named</strong> in the Run file's
<code>suite</code>; or <strong>out</strong>, never run. Its family is the kind of model it is;
its stated cost is in big O, in the sizes a Run plan states; each vetted setting shows its
default, then the least and most it may be set to. The model's name links to its entry.</p>"""
MODEL_LIBRARY_HEADINGS = ("Model", "What it is for", "Target types", "Tier", "Family",
                          "Stated cost", "Settings")
GRAPH_MENU_ANCHOR = "graph-menu"
# The Graph menu's introduction, a template its group rule fills: `most` levels at most, and
# past that the `shown` levels with the most rows.
GRAPH_MENU = """\
<p>Every kind of graph you can ask a run's Report for in the Run file's <code>graphs</code>
list, one row each: the name a Graph request gives as its <code>kind</code>, with its title,
what it shows and what it draws. A kind drawn from columns takes a <code>y</code> column and
maybe an <code>x</code> column, each a number, category or date column; a kind drawn from a run
table draws the Data packet table its <code>table</code> names, whose id starts as shown and
goes on with the Target's name, then for a model's table the model's, such as
<code>table:calibration-late-logit</code> or <code>table:node-effects-late</code>. A
request whose columns don't fit its kind is refused, naming the kinds that do fit. A kind that
takes a group draws one series for each level of the category column its <code>group</code>
names, up to {most} levels; past {most} levels, it draws the top {shown} levels by rows and
the rest together as "Other".</p>"""
GRAPH_MENU_HEADINGS = ("Kind", "What it shows", "What it draws", "Takes a group")
GUIDE_CSS = """\
article h3{margin:18px 0 6px}"""


@dataclass(frozen=True)
class Entry:
    """One Statistics guide entry, read from its Markdown: its `name` (the file's, without
    `.md`), its `title`, its four facts, and each part as its heading and its Markdown.
    `runs_as` is each row or function a Method names; an Idea names none."""

    name: str
    title: str
    level: str
    kind: str
    runs_as: list[str]
    source_checked: bool
    parts: list[tuple[str, str]]


# --- Reading an entry -------------------------------------------------------------------------


def entries_in(folder: Path) -> list[Entry]:
    """Every entry in `folder`, sorted by name: each `.md` file whose name doesn't start with
    `_`."""
    return [entry_of(path.stem, path.read_text(encoding="utf-8"))
            for path in sorted(folder.glob("*.md")) if not path.name.startswith("_")]


def entry_of(name: str, text: str) -> Entry:
    """The entry `name`, read from its Markdown `text`; a ValueError naming its file and what
    to write instead where the text doesn't keep the template's shape."""
    where = f"{GUIDE_FOLDER}/{name}.md"
    text = text.replace("\r\n", "\n")
    if not text.startswith("# "):
        raise ValueError(f"{where} must start with its title, as `# <title>`.")
    title, rest = text[2:].split("\n", 1)
    facts_text, *part_texts = re.split(r"^## ", rest, flags=re.MULTILINE)
    facts = facts_of(where, facts_text)
    parts = [parts_text.split("\n", 1) for parts_text in part_texts]
    parts = [(heading.strip(), markdown.strip()) for heading, markdown in parts]
    check_parts(where, facts["Level"], parts)
    return Entry(name=name, title=title.strip(), level=facts["Level"], kind=facts["Kind"],
                 runs_as=runs_as_of(where, facts["Kind"], facts["Runs as"]),
                 source_checked=facts["Source checked"] == "yes", parts=parts)


def facts_of(where: str, facts_text: str) -> dict[str, str]:
    """The four facts under an entry's title, by name, each over one line or more; a
    ValueError where one is missing, out of order, or not one of its values."""
    found = FACT_LINE.split(facts_text.strip())
    names = found[1::2]
    values = [" ".join(value.split()) for value in found[2::2]]
    if found[0].strip() or names != list(FACTS):
        raise ValueError(f"{where} must have, under its title, the lines "
                         f"{', '.join(f'{name}:' for name in FACTS)}, in that order, as the "
                         "template has them.")
    facts = dict(zip(names, values, strict=True))
    allowed = {"Level": LEVELS, "Kind": KINDS, "Source checked": ("yes", "no")}
    for name, values_allowed in allowed.items():
        if facts[name] not in values_allowed:
            raise ValueError(f"{where} says {name}: {facts[name]}, but it must be one of "
                             f"{', '.join(values_allowed)}.")
    return facts


def runs_as_of(where: str, kind: str, runs_as: str) -> list[str]:
    """Each row or function a Method's `runs_as` names; none for an Idea, whose `runs_as`
    must be "an Idea". A ValueError for anything else."""
    if kind == "Idea":
        if runs_as != IDEA_RUNS_AS:
            raise ValueError(f'{where} is an Idea, so its "Runs as" line must say '
                             f'"{IDEA_RUNS_AS}".')
        return []
    named = NAMED.findall(runs_as)
    left_over = NAMED.sub("", runs_as).replace(",", "").strip()
    has_no_name = len(named) == 0
    has_text_left_over = left_over != ""
    is_every_name_a_row_or_function = all(ROW_OR_FUNCTION.fullmatch(name) for name in named)
    if has_no_name or has_text_left_over or not is_every_name_a_row_or_function:
        raise ValueError(
            f'{where} is a Method, so its "Runs as" line must name, in backticks and joined by '
            "commas, each suite-table row it runs as, such as `suite_tests: welch_t`, or, with "
            "no row, its function, such as `collinearity.vif_table`.")
    return named


def check_parts(where: str, level: str, parts: list[tuple[str, str]]) -> None:
    """Refuse, with a ValueError, parts that aren't the template's in its order (Going
    further left out only at Green Belt), an empty part, and a part holding Markdown the
    build doesn't read or an address with its scheme."""
    expected = list(PARTS)
    headings = [heading for heading, _ in parts]
    if level == "Green Belt" and OPTIONAL_FOR_GREEN_BELT not in headings:
        expected.remove(OPTIONAL_FOR_GREEN_BELT)
    if headings != expected:
        raise ValueError(f"{where} must have the parts {', '.join(expected)}, each a `##` "
                         "heading, in that order; Going further may be left out at Green Belt "
                         "only.")
    for heading, markdown in parts:
        check_part(where, heading, markdown)


def check_part(where: str, heading: str, markdown: str) -> None:
    """Refuse, with a ValueError, the part `heading` if it is empty, holds Markdown the build
    doesn't read, or holds an address with its scheme."""
    if not markdown:
        raise ValueError(f'{where} has nothing under "{heading}": write the part.')
    not_read = NOT_READ.search(markdown)
    if not_read:
        line_start = markdown.rfind("\n", 0, not_read.start()) + 1
        line = markdown[line_start:].split("\n", 1)[0]
        raise ValueError(f'{where} has, under "{heading}", Markdown the guide doesn\'t read: '
                         f'"{line}". Use paragraphs, `-` lists, `code` and **bold** only.')
    address = ADDRESS.search(markdown)
    if address:
        raise ValueError(f'{where} has, under "{heading}", an address with its '
                         f'"{address.group()}", which would make the page reach off itself. '
                         "Write the address without it, such as en.wikipedia.org/wiki/...")


# --- The Markdown an entry may use ------------------------------------------------------------


def html_of(markdown: str) -> str:
    """The HTML of one part's Markdown: paragraphs split by blank lines, and `-` lists whose
    items may run on over several lines, each text escaped, with `code` and **bold** inside."""
    shown = []
    for block in re.split(r"\n\s*\n", markdown.strip()):
        paragraph: list[str] = []
        items: list[str] = []
        for line in block.split("\n"):
            if line.startswith("- "):
                items.append(line[2:].strip())
            elif items:
                items[-1] += " " + line.strip()
            else:
                paragraph.append(line.strip())
        if paragraph:
            shown.append(f"<p>{inline_html_of(' '.join(paragraph))}</p>")
        if items:
            shown.append("<ul>" + "".join(f"<li>{inline_html_of(item)}</li>" for item in items)
                         + "</ul>")
    return "\n".join(shown)


def inline_html_of(text: str) -> str:
    """One paragraph or list item's text as HTML, escaped: `code` shown as written, and
    **bold** outside it."""
    escaped_text = toolbox_page_module().escaped_text
    shown = []
    for piece in CODE.split(text):
        if CODE.fullmatch(piece):
            shown.append(f"<code>{escaped_text(piece[1:-1])}</code>")
        else:
            shown.append(BOLD.sub(r"<strong>\1</strong>", escaped_text(piece)))
    return "".join(shown)


# --- The page ---------------------------------------------------------------------------------


def toolbox_page_module() -> ModuleType:
    """The Toolbox's page module, `eda_helper.page`, imported only when a page is built, so
    the export can import this file to read a page's fingerprint and source checks without
    importing the checkout's Toolbox."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from eda_helper import page

    return page


def guide_page(root: Path, models: tuple[ModelRow, ...] | None = None,
               menu: tuple[MenuKind, ...] | None = None) -> str:
    """The guide's page, built from the entries in `root`'s docs/guide/: an introduction,
    then the Model library of `models` (the models table, `suite_models.MODELS`, unless
    given others), then the Graph menu of `menu` (`graph_menu.MENU`, unless given others),
    then each Idea, then each Method, by name, every one at its anchor, with the fingerprint
    of what it was built from."""
    page = toolbox_page_module()
    from eda_helper.guide import anchor_of

    if models is None:
        from eda_helper import suite_models

        models = suite_models.MODELS
    if menu is None:
        from eda_helper import graph_menu

        menu = graph_menu.MENU
    entries = entries_in(root / GUIDE_FOLDER)
    ordered = ([entry for entry in entries if entry.kind == "Idea"]
               + [entry for entry in entries if entry.kind == "Method"])
    sections = [
        page.ArticleSection(anchor=ABOUT_ANCHOR, label="About this guide", finding=ABOUT),
        page.ArticleSection(anchor=MODEL_LIBRARY_ANCHOR, label="Model library",
                            finding=model_library_html(models)),
        page.ArticleSection(anchor=GRAPH_MENU_ANCHOR, label="Graph menu",
                            finding=graph_menu_html(menu))]
    sections += [page.ArticleSection(anchor=anchor_of(entry.name), label=entry.title,
                                     finding=entry_html(entry, anchor_of(entry.name)))
                 for entry in ordered]
    body = (f"<!-- guide sources: {sources_fingerprint_of(root)} -->\n"
            "<header><h1>The Statistics guide</h1><p class=\"muted\">The methods EDA Helper "
            "runs and the ideas behind its Reports, explained for a Six Sigma Green Belt "
            "reader.</p></header>\n<main>" + page.article(sections) + "</main>")
    return page.page("The Statistics guide", body, [GUIDE_CSS], [])


def model_library_html(models: tuple[ModelRow, ...]) -> str:
    """The Model library's body on the page: its introduction, one table row for each of
    `models`, in their order, then each out row with why it is out."""
    escaped_text = toolbox_page_module().escaped_text
    from eda_helper.suite_models import OUT

    head = "".join(f"<th>{escaped_text(name)}</th>" for name in MODEL_LIBRARY_HEADINGS)
    rows = "\n".join(model_row_html(row) for row in models)
    out = "".join(f"<li><strong>{escaped_text(row.title)}</strong> "
                  f"(<code>{escaped_text(row.name)}</code>): {escaped_text(row.out_reason)}."
                  "</li>" for row in models if row.tier == OUT)
    return (f"{MODEL_LIBRARY}\n<table><thead><tr>{head}</tr></thead><tbody>\n{rows}\n"
            f"</tbody></table>\n<h3>Why the out rows are out</h3>\n<ul>{out}</ul>")


def model_row_html(row: ModelRow) -> str:
    """One model's row of the Model library's table: its name, linked to its entry, and its
    title, what it is for, its Target types, tier, family, stated cost in big O and
    its settings."""
    escaped_text = toolbox_page_module().escaped_text
    from eda_helper.costs import big_o_of
    from eda_helper.guide import anchor_of

    settings = "none"
    if row.settings:
        settings = "; ".join(
            f"<code>{escaped_text(setting.name)}</code> = {escaped_text(setting.default_text)} "
            f"({escaped_text(setting.range_text)})"
            for setting in row.settings)
    target_types = "no Target"
    if row.target_types:
        target_types = ", ".join(row.target_types)
    cells = [f'<a href="#{escaped_text(anchor_of(row.guide_entry))}"><code>'
             f"{escaped_text(row.name)}</code></a> ({escaped_text(row.title)})",
             escaped_text(row.purpose), escaped_text(target_types),
             escaped_text(row.tier), escaped_text(row.family),
             escaped_text(big_o_of(row.name)), settings]
    return (f'<tr data-model="{escaped_text(row.name)}">'
            + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>")


def graph_menu_html(menu: tuple[MenuKind, ...]) -> str:
    """The Graph menu's body on the page: its introduction, with the group rule, then one
    table row for each kind of `menu`, in its order."""
    escaped_text = toolbox_page_module().escaped_text
    from eda_helper.graph_menu import MOST_GROUP_LEVELS

    head = "".join(f"<th>{escaped_text(name)}</th>" for name in GRAPH_MENU_HEADINGS)
    rows = "\n".join(menu_kind_html(kind) for kind in menu)
    introduction = GRAPH_MENU.format(most=MOST_GROUP_LEVELS, shown=MOST_GROUP_LEVELS - 1)
    return (f"{introduction}\n<table><thead><tr>{head}</tr></thead><tbody>\n{rows}\n"
            "</tbody></table>")


def menu_kind_html(kind: MenuKind) -> str:
    """One kind's row of the Graph menu's table: its name and title, what it shows, what it
    draws (its columns' types, or the run table it draws from) and, last, whether it takes a
    group, "yes" or "no"."""
    escaped_text = toolbox_page_module().escaped_text
    if kind.table is not None:
        draws = f"the run table <code>{escaped_text(kind.table)}-…</code>"
    elif kind.x is None:
        draws = f"<code>y</code>: a {escaped_text(kind.y)} column"
    else:
        draws = (f"<code>y</code>: a {escaped_text(kind.y)} column; <code>x</code>: a "
                 f"{escaped_text(kind.x)} column")
    group = "no"
    if kind.group:
        group = "yes"
    cells = [f"<code>{escaped_text(kind.name)}</code> ({escaped_text(kind.title)})",
             escaped_text(kind.purpose), draws, group]
    return (f'<tr data-kind="{escaped_text(kind.name)}">'
            + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>")


def entry_html(entry: Entry, anchor: str) -> str:
    """An entry's body on the page: its facts line, then each part under its heading."""
    escaped_text = toolbox_page_module().escaped_text
    kind = "An Idea."
    if entry.runs_as:
        kind = "A Method, run as " + ", ".join(f"<code>{escaped_text(name)}</code>"
                                               for name in entry.runs_as) + "."
    checked = "no"
    if entry.source_checked:
        checked = "yes"
    facts = (f'<p class="facts" data-entry="{escaped_text(anchor)}" '
             f'data-source-checked="{checked}"><span class="level">{escaped_text(entry.level)}'
             f"</span> {kind} Source checked: {checked}.</p>")
    parts = [f"<h3>{escaped_text(heading)}</h3>\n{html_of(markdown)}"
             for heading, markdown in entry.parts]
    return "\n".join([facts, *parts])


def write_guide_page(root: Path) -> None:
    """Build the guide's page from `root`'s entries and write it to `root`'s
    eda_helper/guide.html."""
    (root / PAGE).write_text(guide_page(root), encoding="utf-8", newline="\n")


# --- What the export reads --------------------------------------------------------------------


def sources_fingerprint_of(root: Path) -> str:
    """The fingerprint of everything the guide's page is built from, in `root`: each entry's
    Markdown and each file of BUILT_BY, read with LF line ends, so a checkout with CRLF ones
    gives the same."""
    paths = [path.relative_to(root).as_posix()
             for path in sorted((root / GUIDE_FOLDER).glob("*.md"))
             if not path.name.startswith("_")]
    digest = hashlib.sha256()
    for path in [*paths, *BUILT_BY]:
        text = (root / path).read_text(encoding="utf-8").replace("\r\n", "\n")
        digest.update(f"{path}\0{text}\0".encode())
    return f"sha256:{digest.hexdigest()}"


def sources_fingerprint_in(page_text: str) -> str | None:
    """The fingerprint a guide page records of the sources it was built from; None for a
    page that records none."""
    found = FINGERPRINT.search(page_text)
    if found is None:
        return None
    return found.group(1)


def unchecked_entries_in(page_text: str) -> list[str]:
    """The anchor of each entry on a guide page whose sources were not checked first-hand."""
    return [anchor for anchor, checked in SOURCE_CHECK.findall(page_text) if checked == "no"]


def main(arguments: list[str]) -> int:
    if arguments:
        print(__doc__)
        return 2
    try:
        write_guide_page(ROOT)
    except ValueError as why:
        print(f"The guide wasn't built: {why}", file=sys.stderr)
        return 1
    print(f"Built {PAGE} from {len(entries_in(ROOT / GUIDE_FOLDER))} entries.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
