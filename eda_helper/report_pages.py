"""Standalone Report pages, with each finding and its evidence kept together.

Every section has one shape: its Headline, from `report_claims`, or a
plain label where it has no single finding; its finding; its essential graph, the one showing
the number its Headline states; How we know, folded; and its Analyst note, if written. A
Headline states its claim with its interval; under it come how sure the claim is and its
pointer, a link to where its detail is. A page's sections with no note yet share one
control, after its content, listing each by its label beside its notes.md heading.

Every page is read in the three Report views, which `page` names and says what each shows:
each section in the views its `show` lists, and in a finding, each table and each caption
`page.figure` writes folded in Brief (the essential graph, outside the finding, shows its
caption whole), the line of numbers under a claim from Decide on, and a method, with the
punctuation around it, in Evidence alone. Where a section has a Headline,
Evidence alone opens with the trail of the page's sections, after the Topic's question. A page
printed in a view that leaves parts out says Evidence holds them."""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from . import reader_notes
from .notes import EmptyNote, note_control, note_control_growth, note_html
from .page import (CITATION_SCRIPT, LOG_FILTERS_CSS, LOG_FILTERS_SCRIPT, OPENING_VIEW,
                   PERFORMANCE_LOG_SCRIPT, VIEW_SHOWS, VIEWS, ArticleSection, article,
                   artifact_previews, escaped_text, extra_styles, link_html, packet_href, page)
from .records import ArtifactData
from .report_claims import NumberClaim, Pointer, headline_text, how_sure_text, pointer_text
from .report_topics import Topic
from .rules import RULES
from .text import number_text


REPORT_DEFAULTS = RULES["run_file"]["later_keys"]["section_keys"]["report"]
CITED = re.compile(r'data-artifact="([^"]+)"')

# A page printed in a view that leaves parts out says so under the view's name, which the
# Report views' CSS prints first, and above the page's heading. A page leaves parts out where
# a part of it is shown only in some views, or folded in some.
_LEAVES_PARTS_OUT = re.compile(r'\sdata-(?:show|open)="')
_SHORTENED_HEADINGS = ",".join(f"html[data-view={view}] h1::before" for view in VIEWS
                             if view != OPENING_VIEW)
_LEFT_OUT_NOTICE = (f"content:'This view can leave parts out: the {OPENING_VIEW.title()} "
                    f"view shows {VIEW_SHOWS[OPENING_VIEW]}.';display:block;margin:0 0 12px;"
                    "font-size:13px;font-weight:400;color:var(--text-muted)")
PRINT_CSS = f"@media print{{{_SHORTENED_HEADINGS}{{{_LEFT_OUT_NOTICE}}}}}"


def needs_print_notice(html: str) -> bool:
    """Whether a page holding `html` leaves parts out in some view, so prints the notice
    `PRINT_CSS` writes."""
    return _LEAVES_PARTS_OUT.search(html) is not None


def _views_from(first: str) -> str:
    """The Report views from `first` on, as a `data-show` or `data-open` attribute lists them:
    each view shows all the one before it does."""
    return " ".join(VIEWS[VIEWS.index(first):])


@dataclass(frozen=True, kw_only=True)
class PageAssets:
    """Only embed previews for the Citations on this page."""

    css: list[str] = field(default_factory=list)
    artifacts: dict[str, ArtifactData] = field(default_factory=dict)
    names: str = ""
    # The run's folder name on a Report whose pages carry the Reader notes, else "".
    reader_notes_of: str = ""

    def citations(self, body: str) -> dict[str, ArtifactData]:
        return {key: self.artifacts[key] for key in CITED.findall(body)
                if key in self.artifacts}

    def render(self, title: str, body: str, filename: str = "") -> str:
        """The whole page. `filename` names it in its run's folder, for its Reader notes."""
        previews = artifact_previews(list(self.citations(body).values()))
        if previews:
            body = f"{body}\n{previews}"
        body = f"{body}{self.names}"
        styles = [PRINT_CSS] if needs_print_notice(body) else []
        scripts = [CITATION_SCRIPT] if self.artifacts else []
        if " data-filter=" in body or " data-life=" in body:
            styles.append(LOG_FILTERS_CSS)
        if ' id="log-shown"' in body:
            scripts.append(LOG_FILTERS_SCRIPT)
        if ' class="performance-log"' in body:
            scripts.append(PERFORMANCE_LOG_SCRIPT)
        html = page(title, body, [*self.css, *styles], scripts, views=True)
        if not self.reader_notes_of:
            return html
        name = reader_notes.page_name_in(self.reader_notes_of, filename)
        return reader_notes.with_overlay(html, page=name)


# Each part of a finding a view leaves out, by its opening tag less its ">", and the first
# view that shows it: a view shows it from there on, as each view shows all the one before
# it does.
SHOWN_FROM = {'<p class="claim-numbers"': "decide", '<span class="method"': "evidence",
              '<p class="method"': "evidence"}
# A method's span with the punctuation that is there for it, which the span takes in so a
# view hiding the span leaves no stray mark: the "; " or ": " leading into it, else the "."
# closing it.
METHOD_SPAN = re.compile(
    r'(?P<lead>[;:] )?<span class="method">(?P<text>.*?)</span>(?P<close>\.?)', re.DOTALL)
# A finding's table, which Brief folds: an Artifact's table with its caption, its title the
# fold's label, or else a table in its scroll box, unless a fold already holds it.
TABLE = re.compile(r'(?P<artifact><div class="artifact-table numbers"><p><b>[^<]*</b> '
                   r'(?P<title>[^<]*?)\. .*?</table></div></div>)'
                   r'|(?<!</summary>)'
                   r'(?P<scrolled><div class="table-scroll"[^>]*>.*?</table></div>)',
                   re.DOTALL)
# The fold Brief shows a table or a graph's caption in.
_FOLD_OPEN = f'<details class="collapsed" data-open="{_views_from("decide")}" open>'
# A graph's caption, which Brief folds under its Artifact id and title (`page.figure`).
CAPTION = re.compile(r'(?P<open><figcaption id="[^"]*">)(?P<title><b>[^<]*</b> [^<]*?\. )'
                     r'(?P<rest>.*?)</figcaption>', re.DOTALL)


def _table_fold(match: re.Match[str]) -> str:
    """The table `TABLE` found in its fold, labelled by its title where it is an Artifact's."""
    if match["artifact"]:
        return (f"{_FOLD_OPEN}<summary>The table: {match['title']}</summary>"
                f"{match['artifact']}</details>")
    return f"{_FOLD_OPEN}<summary>The table</summary>{match['scrolled']}</details>"


def _caption_fold(match: re.Match[str]) -> str:
    """The graph's caption `CAPTION` found, its words past the title in a fold."""
    return (f"{match['open']}{_FOLD_OPEN}<summary>{match['title'].rstrip()}</summary>"
            f"{match['rest']}</details></figcaption>")


# A fold a Workflow writes closed (`page.collapsed`), and a part shown from Decide on.
_CLOSED_FOLD = '<details class="collapsed">'
_FROM_DECIDE = f'data-show="{_views_from("decide")}"'
_FOLD_TAG = re.compile(r"(<details\b[^>]*>|</details>)")


def _opened_from_decide(finding: str) -> str:
    """The finding `finding` with each fold its Workflow wrote closed that holds a part shown
    from Decide on, such as a claim's numbers, open from Decide on, as `_FOLD_OPEN` opens a
    table: else Decide would show no more than Brief."""
    parts = _FOLD_TAG.split(finding)
    starts = []
    for index, part in enumerate(parts):
        if part.startswith("<details"):
            starts.append(index)
        elif part == "</details>" and starts:
            start = starts.pop()
            if parts[start] == _CLOSED_FOLD and _FROM_DECIDE in "".join(parts[start:index]):
                parts[start] = _FOLD_OPEN
    return "".join(parts)


def _method_with_its_punctuation(match: re.Match[str]) -> str:
    """The method's span holding the punctuation `METHOD_SPAN` found around it."""
    if match["lead"]:
        return f'<span class="method">{match["lead"]}{match["text"]}</span>{match["close"]}'
    return f'<span class="method">{match["text"]}{match["close"]}</span>'


def _in_views(finding: str) -> str:
    """The finding's HTML as the Report views show it: each table and each caption
    `page.figure` writes in it folded in Brief, the line of numbers under a claim from Decide
    on, with any fold that holds it, and a method, with its punctuation, in Evidence alone."""
    finding = METHOD_SPAN.sub(_method_with_its_punctuation, finding)
    for tag, first in SHOWN_FROM.items():
        finding = finding.replace(f"{tag}>", f'{tag} data-show="{_views_from(first)}">')
    return CAPTION.sub(_caption_fold, TABLE.sub(_table_fold, _opened_from_decide(finding)))


def _pointer_href(pointer: Pointer, key: str) -> str:
    """Where a Headline's pointer links, the place its words name: its Data packet file, or,
    for a table, the section `key` that shows it."""
    return packet_href(pointer.file) if pointer.file else f"#{key}"


def _preview_bytes(cited: dict[str, ArtifactData], seen: set[str]) -> int:
    """Each template follows one newline, including the first."""
    return sum(1 + len(artifact_previews([item]).encode())
               for key, item in cited.items() if key not in seen)


@dataclass(frozen=True, kw_only=True)
class Section:
    """One section of a Topic page.

    - `label`: the plain label the page shows for it and the contents rail names it by.
    - `headline`: the claim its Headline states, where it has a single finding; how sure
      the claim is and its pointer, as a link, show under it.
    - `finding`: its finding's HTML, with its summary, warnings and Citation chips.
    - `graph`: its essential graph's figure.
    - `how_we_know`: the HTML of its method and caveats, shown folded.
    - `source_line`: its Source line, where it came from, as text, shown folded after them.
    - `note_id`: the id its Analyst note goes under in notes.md, on a `## <note_id>` line;
      `note`: the note written there, None where none is.
    - `detail`: more HTML, which a page short of space leaves out where `detail_href` is set;
      `detail_href`: a local file of the same evidence, which the section links to either way.
    - `show`: the Report views that show it, by default all of them; a view that
      leaves it out shows a stub that switches to one that shows it.

    A Headline points at a table or a Data packet file, never at a section.
    """

    key: str
    label: str
    finding: str
    headline: NumberClaim | None = None
    graph: str = ""
    how_we_know: str = ""
    source_line: str = ""
    note_id: str = ""
    note: str | None = None
    detail: str = ""
    detail_href: str = ""
    show: tuple[str, ...] = VIEWS

    def __post_init__(self) -> None:
        if self.headline is not None and self.headline.pointer.section:
            raise ValueError(
                f"The Headline of section {self.key!r} points at a section. A Headline points "
                "at a table or a Data packet file, never at a section. Report this "
                "to the Toolbox maintainer.")

    def content(self, compact: bool) -> ArticleSection:
        """The section as the page shows it."""
        link = ""
        if self.detail_href:
            link = f"<p>{link_html(self.detail_href, 'Detailed evidence')}</p>"
        detail = "" if compact and link else self.detail
        finding = _in_views("".join((self.finding, detail, link)))
        headline = ""
        if self.headline is not None:
            claim = self.headline
            headline = headline_text(claim)
            how_sure = how_sure_text(claim.how_sure, claim.unit, level=claim.level)
            href = _pointer_href(claim.pointer, self.key)
            finding = (f'<p class="how-sure">{escaped_text(how_sure)}</p>'
                       f'<p class="pointer">{link_html(href, pointer_text(claim.pointer))}</p>'
                       f"{finding}")
        note = "" if self.note is None else note_html(self.note)
        return ArticleSection(anchor=self.key, label=self.label, headline=headline,
                              finding=finding, graph=self.graph,
                              how_we_know=self.how_we_know, source_line=self.source_line,
                              note=note, show=self.show)

    def empty_note(self) -> EmptyNote | None:
        """The section as the page's note control lists it, where it takes a note and has none
        yet, else None."""
        if not self.note_id or self.note is not None:
            return None
        return EmptyNote(label=self.label, note_id=self.note_id)


@dataclass(frozen=True, kw_only=True)
class TopicPage:
    filename: str
    html: str
    section_keys: tuple[str, ...]
    oversized_sections: tuple[str, ...]
    warning: bool


def nothing_to_draw_note(why: str) -> str:
    """A section's line in its graph's place, saying `why` it has nothing to draw."""
    return f'<p class="nothing-to-draw">{escaped_text(why)}</p>'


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
                 assets: PageAssets, seen: set[str], printed: bool) -> bool:
    """Check optional detail before materializing a potentially large page, whose print
    notice is `printed` already."""
    for section in sections:
        if not section.detail_href or not section.detail:
            continue
        shown = _in_views(section.detail)
        if len(shown) > remaining:
            return False
        remaining -= len(shown.encode())
        if not printed and needs_print_notice(shown):
            remaining -= PRINT_BYTES
            printed = True
        cited = assets.citations(section.detail)
        remaining -= _preview_bytes(cited, seen)
        seen.update(cited)
        if not styles:
            styles = extra_styles(section.detail)
            remaining -= _style_bytes(styles)
        if remaining < 0:
            return False
    return True


TRAIL_START = ('<div class="trail" data-show="evidence"><p><b>'
               "Each part's Headline, where it has one, and where its evidence is:</b></p><ol>")
TRAIL_END = "</ol></div>"
# The bytes the trail's frame and the print notice's CSS each add to a page, once: the CSS
# with the newline that parts it from the page's other styles.
TRAIL_BYTES = len(f"{TRAIL_START}{TRAIL_END}".encode())
PRINT_BYTES = len(PRINT_CSS.encode()) + 1


def _trail_item(section: ArticleSection) -> str:
    """The section's line in the page's trail: its Headline's claim, where it has one, and a
    link to it by its label."""
    claim = f"{escaped_text(section.headline)} " if section.headline else ""
    return f"<li>{claim}{link_html(f'#{section.anchor}', section.label)}</li>"


def _trail(topic: Topic, sections: list[ArticleSection]) -> str:
    """The page's answer to the Topic's question and the trail of its evidence, which Evidence
    alone opens with after the question: each section's line, in the page's order. Nothing on
    a page that answers no question, like the library, or where no section has a Headline,
    since the trail would only repeat the contents."""
    if not topic.question or not any(section.headline for section in sections):
        return ""
    return f"{TRAIL_START}{''.join(_trail_item(section) for section in sections)}{TRAIL_END}"


def _check_section_keys(topic: Topic, sections: list[Section]) -> None:
    seen = set()
    for section in sections:
        if section.key in seen:
            raise ValueError(
                f"Duplicate section {section.key!r} in Topic {topic.key!r}. "
                "Report this to the Toolbox maintainer. Leave your Run file unchanged."
            )
        seen.add(section.key)


SUBTITLE = '<p class="subtitle muted">'
# A page's heading: its `<h1>` and, on a Topic's page, the subtitle under it.
HEADING_END = re.compile(rf'</h1>(?:{re.escape(SUBTITLE)}[^<]*</p>)?')


def title_and_heading(topic: Topic) -> tuple[str, str]:
    """The Topic's page title and heading: a reader finds a Topic by its short name, so the
    name leads and its question is the subtitle. A page that answers no question, like the
    library, is titled by its name alone."""
    name = escaped_text(topic.name)
    if not topic.question:
        return topic.name, f"<h1>{name}</h1>"
    return (f"{topic.name}: {topic.question}",
            f"<h1>{name}</h1>{SUBTITLE}{escaped_text(topic.question)}</p>")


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
    heading = HEADING_END.search(html)
    if heading is None:
        raise ValueError("A Report page has no <h1> heading, so the Toolbox built it wrong: "
                         "please report this as a bug")
    return f"{html[:heading.end()]}{notice}{html[heading.end():]}", True


def render_topic(topic: Topic, *, context: str, sections: list[Section],
                 assets: PageAssets = PageAssets(),
                 preferred_page_mib: int = REPORT_DEFAULTS["preferred_page_mib"],
                 warning_page_mib: int = REPORT_DEFAULTS["warning_page_mib"]
                 ) -> list[TopicPage]:
    """Repeat the heading and the context HTML on every page of the Topic, and end each with
    why the Topic draws no graph, where it draws none: at the top it would keep the reader
    from the first Headline."""
    _check_section_keys(topic, sections)
    preferred = preferred_page_mib * 2**20
    title, heading = title_and_heading(topic)
    no_graph = nothing_to_draw_note(topic.no_graph) if topic.no_graph else ""
    opening = f"{heading}{context}"
    pages = []

    groups = _page_groups(topic, title, f"{opening}{no_graph}", sections, assets, preferred)
    for number, (group, empty_notes, more) in enumerate(groups, start=1):
        body = (f"{opening}{_trail(topic, group)}{_navigation(topic, number, more)}"
                f"{article(group)}{no_graph}{note_control(empty_notes)}")
        filename = page_filename(topic.key, number)
        html = assets.render(title, body, filename)
        size = len(html.encode())
        html, warning = page_warning(html, warning_page_mib, size=size)
        keys = tuple(item.anchor for item in group)
        pages.append(TopicPage(filename=filename, html=html,
                               section_keys=keys,
                               oversized_sections=keys if size > preferred else (),
                               warning=warning))
    return pages


def _section_bytes(item: ArticleSection) -> tuple[str, int]:
    """The section's article fragment and the bytes it adds to a page: its fragment less the
    empty article's."""
    fragment = article([item])
    return fragment, len(fragment.encode()) - len(article([]).encode())


@dataclass(frozen=True, kw_only=True)
class _TrailAndNotice:
    """What a page's sections so far add to it beyond their articles: whether it has a trail
    (`trailed`), which every section's line joins once one section has a Headline; the bytes
    of those lines (`lines`), counted before the page has a trail; and whether it has the
    print notice (`printed`)."""

    trailed: bool = False
    lines: int = 0
    printed: bool = False

    def added_bytes_and_record(self, topic: Topic, item: ArticleSection, fragment: str
                               ) -> tuple[int, "_TrailAndNotice"]:
        """The bytes `item`, its article `fragment`, adds to the page beyond its article, and
        the page's record with it: its line in the trail, the trail's frame and every earlier
        section's line where it is the first with a Headline, and the print notice where it,
        or the trail, is the first to leave parts out."""
        line = len(_trail_item(item).encode()) if topic.question else 0
        trailed = self.trailed
        added = line if trailed else 0
        if not trailed and topic.question and item.headline:
            added, trailed = TRAIL_BYTES + self.lines + line, True
        printed = self.printed
        if not printed and (trailed or needs_print_notice(fragment)):
            added, printed = added + PRINT_BYTES, True
        return added, _TrailAndNotice(trailed=trailed, lines=self.lines + line,
                                      printed=printed)


def _empty_page_bytes(topic: Topic, title: str, opening: str, assets: PageAssets) -> int:
    """The bytes of the Topic's first page before any section is on it."""
    html = assets.render(title, f"{opening}{article([])}", page_filename(topic.key, 1))
    return len(html.encode())


def _page_groups(topic: Topic, title: str, opening: str, sections: list[Section],
                 assets: PageAssets, preferred: int
                 ) -> Iterator[tuple[list[ArticleSection], list[EmptyNote], bool]]:
    """Yield each page's sections, its empty notes and whether another page follows."""
    number = 1
    # Count each contribution once, including its contents link. The shared layout
    # separates adjacent sections with one newline and adds numeric table CSS once.
    fixed = _empty_page_bytes(topic, title, opening, assets)
    new_page_record = _TrailAndNotice(printed=needs_print_notice(f"{opening}{assets.names}"))
    page_record = new_page_record
    initial = set(assets.citations(opening))
    seen = initial.copy()
    context_styles = extra_styles(opening)
    group: list[ArticleSection] = []
    empty_notes: list[EmptyNote] = []
    size, styles = fixed, context_styles
    for index, section in enumerate(sections):
        item = section.content(compact=True)
        empty_note = section.empty_note()
        fragment, contribution = _section_bytes(item)
        item_styles = extra_styles(fragment)
        style_size = _style_bytes(item_styles)
        more = index + 1 < len(sections)
        navigation = _navigation(topic, number, more)
        extra_bytes, record_with_item = page_record.added_bytes_and_record(
            topic, item, fragment)
        candidate = (size + contribution + extra_bytes + (1 if group else 0)
                     + note_control_growth(empty_note, empty_notes))
        cited = assets.citations(fragment)
        candidate += _preview_bytes(cited, seen)
        if not styles:
            candidate += style_size
        if group and candidate + len(navigation.encode()) > preferred:
            yield group, empty_notes, True
            number += 1
            group, empty_notes, styles = [], [], context_styles
            extra_bytes, record_with_item = new_page_record.added_bytes_and_record(
                topic, item, fragment)
            candidate = (fixed + contribution + extra_bytes + (0 if styles else style_size)
                         + note_control_growth(empty_note, empty_notes))
            seen = initial.copy()
            candidate += _preview_bytes(cited, seen)
        seen.update(cited)
        group.append(item)
        if empty_note is not None:
            empty_notes.append(empty_note)
        size, page_record = candidate, record_with_item
        if not styles:
            styles = item_styles

    if number == 1 and _detail_fits(sections, preferred - size, styles, assets, seen,
                                    page_record.printed):
        group = [section.content(compact=False) for section in sections]
    yield group, empty_notes, False
