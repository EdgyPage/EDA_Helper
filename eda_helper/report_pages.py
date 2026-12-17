"""Standalone Report pages, with each finding and its evidence kept together.

Every section has one shape: its Headline, from `report_claims`, or a
plain label where it has no single finding; its finding; its essential graph, the one showing
the number its Headline states; How we know, folded; and its Analyst note, if written. A
page's sections with no note yet share one control naming their notes.md headings."""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from .notes import HEADING, NOTES_FILE, note_html
from .page import (CITATION_SCRIPT, ArticleSection, article, artifact_previews, escaped_text,
                   extra_styles, link_html, page)
from .records import ArtifactData
from .report_claims import NumberClaim, headline_text
from .report_topics import Topic
from .rules import RULES
from .text import number_text


REPORT_DEFAULTS = RULES["run_file"]["later_keys"]["section_keys"]["report"]
CITED = re.compile(r'data-artifact="([^"]+)"')
# The page's one control for its sections with no Analyst note yet, so an empty note shows
# once a page rather than as a box in each section: its opening and closing, around one item
# a note id, so its size is theirs plus each item's.
NOTE_CONTROL_START = (
    '<div class="note-slot"><p class="note-label">Analyst notes not written yet</p>'
    f"<p>To add your note on a part of this page, open {NOTES_FILE} in this run's folder and "
    "write the note under that part's line from the list below. Each line starts with ## and "
    "names the part by its id, not by its title on this page, so copy it exactly. To note one "
    "graph, add a line of your own: ## and the graph's id, the bold text its caption opens "
    "with, such as ## graph:box-delivery_days-by-site. The next run.go() shows each note in "
    "its part. The parts with no note yet, each by its line in notes.md:</p><ul>")
NOTE_CONTROL_END = "</ul></div>"


@dataclass(frozen=True, kw_only=True)
class PageAssets:
    """Only embed previews for the Citations on this page."""

    css: list[str] = field(default_factory=list)
    artifacts: dict[str, ArtifactData] = field(default_factory=dict)
    names: str = ""

    def citations(self, body: str) -> dict[str, ArtifactData]:
        return {key: self.artifacts[key] for key in CITED.findall(body)
                if key in self.artifacts}

    def render(self, title: str, body: str) -> str:
        previews = artifact_previews(list(self.citations(body).values()))
        if previews:
            body = f"{body}\n{previews}"
        return page(title, f"{body}{self.names}", self.css,
                    [CITATION_SCRIPT] if self.artifacts else [])


def _preview_bytes(cited: dict[str, ArtifactData], seen: set[str]) -> int:
    """Each template follows one newline, including the first."""
    return sum(1 + len(artifact_previews([item]).encode())
               for key, item in cited.items() if key not in seen)


@dataclass(frozen=True, kw_only=True)
class Section:
    """One section of a Topic page.

    - `heading`: the plain label the page shows for it and the contents rail names it by.
    - `headline`: the claim its Headline states, where it has a single finding.
    - `body`: its finding's HTML, with its summary, warnings and Citation chips.
    - `graph`: its essential graph's figure.
    - `how_we_know`: the HTML of its method and caveats, shown folded.
    - `provenance`: its Source line, where it came from, as text, shown folded after them.
    - `note_id`: the id its Analyst note goes under in notes.md, on a `## <note_id>` line;
      `note`: the note written there, None where none is.
    - `detail`: more HTML, which a page short of space leaves out where `detail_href` is set;
      `detail_href`: a local file of the same evidence, which the section links to either way.

    A Headline points at a table or a Data packet file, never at a section.
    """

    key: str
    heading: str
    body: str
    headline: NumberClaim | None = None
    graph: str = ""
    how_we_know: str = ""
    provenance: str = ""
    note_id: str = ""
    note: str | None = None
    detail: str = ""
    detail_href: str = ""

    def __post_init__(self) -> None:
        if self.headline is not None and self.headline.pointer.section:
            raise ValueError(
                f"The Headline of section {self.key!r} points at a section. A Headline points "
                "at a table or a Data packet file, never at a section. Report this "
                "to the Toolbox maintainer.")

    def content(self, compact: bool) -> ArticleSection:
        link = ""
        if self.detail_href:
            link = f"<p>{link_html(self.detail_href, 'Detailed evidence')}</p>"
        detail = "" if compact and link else self.detail
        headline = "" if self.headline is None else headline_text(self.headline)
        note = "" if self.note is None else note_html(self.note_id, self.note)
        return ArticleSection(anchor=self.key, label=self.heading, headline=headline,
                              finding="".join((self.body, detail, link)), graph=self.graph,
                              how_we_know=self.how_we_know, provenance=self.provenance,
                              note=note)

    def unwritten_note_id(self) -> str:
        """The section's note id where it takes a note and has none yet, else empty."""
        return self.note_id if self.note is None else ""


def _note_item(note_id: str) -> str:
    """The note control's line for `note_id`: its heading in notes.md."""
    return f"<li><code>{escaped_text(f'{HEADING}{note_id}')}</code></li>"


def note_control(note_ids: list[str]) -> str:
    """The page's one control for its sections with no Analyst note yet, naming notes.md and
    each of `note_ids`' headings; nothing where every section's note is written."""
    if not note_ids:
        return ""
    return f'{NOTE_CONTROL_START}{"".join(map(_note_item, note_ids))}{NOTE_CONTROL_END}'


_NOTE_CONTROL_BYTES = len(note_control([""]).encode()) - len(_note_item("").encode())


@dataclass(frozen=True, kw_only=True)
class TopicPage:
    filename: str
    html: str
    section_keys: tuple[str, ...]
    oversized_sections: tuple[str, ...]
    warning: bool


def page_filename(key: str, number: int) -> str:
    """The file name of page `number` of the Topic or library `key`: `key.html` for the
    first, `key-2.html` for the second, and so on. The one builder of a page's file name."""
    suffix = "" if number == 1 else f"-{number}"
    return f"{key}{suffix}.html"


def page_pattern(key: str) -> str:
    """A regular expression matching the file name of every page of `key`, as
    `page_filename` names them."""
    return rf"{re.escape(key)}(?:-\d+)?\.html"


def _navigation(topic: Topic, number: int, more: bool) -> str:
    if number == 1 and not more:
        return ""
    links = []
    if number > 1:
        links.append(link_html(page_filename(topic.key, number - 1), "Previous page"))
    links.append(f"Page {number}")
    if more:
        links.append(link_html(page_filename(topic.key, number + 1), "Next page"))
    return f'<nav aria-label="Topic pages">{" · ".join(links)}</nav>'


def _style_bytes(styles: list[str]) -> int:
    return sum(len(style.encode()) + 1 for style in styles)


def _detail_fits(sections: list[Section], remaining: int, styles: list[str],
                 assets: PageAssets, seen: set[str]) -> bool:
    """Check optional detail before materializing a potentially large page."""
    for section in sections:
        if not section.detail_href or not section.detail:
            continue
        if len(section.detail) > remaining:
            return False
        remaining -= len(section.detail.encode())
        cited = assets.citations(section.detail)
        remaining -= _preview_bytes(cited, seen)
        seen.update(cited)
        if not styles:
            styles = extra_styles(section.detail)
            remaining -= _style_bytes(styles)
        if remaining < 0:
            return False
    return True


def _check_section_keys(topic: Topic, sections: list[Section]) -> None:
    seen = set()
    for section in sections:
        if section.key in seen:
            raise ValueError(
                f"Duplicate section {section.key!r} in Topic {topic.key!r}. "
                "Report this to the Toolbox maintainer. Leave your Run file unchanged."
            )
        seen.add(section.key)


def page_warning(html: str, warning_page_mib: int, *, size: int | None = None,
                 previously_warned: bool = False
                 ) -> tuple[str, bool]:
    """Check the finished page, including any changes made for sharing."""
    if previously_warned:
        html = re.sub(r'<p class="notice size-warning">[^<]*</p>', "", html, count=1)
        size = None
    if size is None:
        size = len(html.encode())
    if size <= warning_page_mib * 2**20:
        return html, False
    notice = (f'<p class="notice size-warning">This page exceeds '
              f'{number_text(warning_page_mib)} MiB and may open slowly.</p>')
    return html.replace("</h1>", f"</h1>{notice}", 1), True


def render_topic(topic: Topic, *, context: str, sections: list[Section],
                 assets: PageAssets = PageAssets(),
                 preferred_page_mib: int = REPORT_DEFAULTS["preferred_page_mib"],
                 warning_page_mib: int = REPORT_DEFAULTS["warning_page_mib"]
                 ) -> list[TopicPage]:
    """Repeat the question and context HTML on every page of the Topic."""
    _check_section_keys(topic, sections)
    preferred = preferred_page_mib * 2**20
    opening = f"<h1>{escaped_text(topic.question)}</h1>{context}"
    pages = []

    groups = _page_groups(topic, opening, sections, assets, preferred)
    for number, (group, note_ids, more) in enumerate(groups, start=1):
        body = (f"{opening}{_navigation(topic, number, more)}{article(group)}"
                f"{note_control(note_ids)}")
        html = assets.render(topic.question, body)
        size = len(html.encode())
        html, warning = page_warning(html, warning_page_mib, size=size)
        keys = tuple(item.anchor for item in group)
        pages.append(TopicPage(filename=page_filename(topic.key, number), html=html,
                               section_keys=keys,
                               oversized_sections=keys if size > preferred else (),
                               warning=warning))
    return pages


def _note_bytes(note_id: str, note_ids: list[str]) -> int:
    """What the empty note `note_id` adds to the note control of a page whose empty notes
    so far are `note_ids`: its line, and the control itself if it is the page's first."""
    if not note_id:
        return 0
    return len(_note_item(note_id).encode()) + (0 if note_ids else _NOTE_CONTROL_BYTES)


def _page_groups(topic: Topic, opening: str, sections: list[Section], assets: PageAssets,
                 preferred: int) -> Iterator[tuple[list[ArticleSection], list[str], bool]]:
    """Yield each page's sections, its empty notes' ids and whether another page follows."""
    number = 1
    # Count each contribution once, including its contents link. The shared layout
    # separates adjacent sections with one newline and adds numeric table CSS once.
    empty_size = len(article([]).encode())
    fixed = len(assets.render(topic.question, f"{opening}{article([])}").encode())
    initial = set(assets.citations(opening))
    seen = initial.copy()
    context_styles = extra_styles(opening)
    group: list[ArticleSection] = []
    note_ids: list[str] = []
    size = fixed
    styles = context_styles
    for index, section in enumerate(sections):
        item = section.content(compact=True)
        empty_note = section.unwritten_note_id()
        fragment = article([item])
        contribution = len(fragment.encode()) - empty_size
        item_styles = extra_styles(fragment)
        style_size = _style_bytes(item_styles)
        more = index + 1 < len(sections)
        navigation = _navigation(topic, number, more)
        candidate = (size + contribution + (1 if group else 0)
                     + _note_bytes(empty_note, note_ids))
        cited = assets.citations(fragment)
        candidate += _preview_bytes(cited, seen)
        if not styles:
            candidate += style_size
        if group and candidate + len(navigation.encode()) > preferred:
            yield group, note_ids, True
            number += 1
            group = []
            note_ids = []
            styles = context_styles
            candidate = (fixed + contribution + (0 if styles else style_size)
                         + _note_bytes(empty_note, note_ids))
            seen = initial.copy()
            candidate += _preview_bytes(cited, seen)
        seen.update(cited)
        group.append(item)
        if empty_note:
            note_ids.append(empty_note)
        size = candidate
        if not styles:
            styles = item_styles

    if number == 1 and _detail_fits(sections, preferred - size, styles, assets, seen):
        group = [section.content(compact=False) for section in sections]
    yield group, note_ids, False
