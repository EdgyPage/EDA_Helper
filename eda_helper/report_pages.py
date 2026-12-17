"""Standalone Report pages, with each finding and its evidence kept together."""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from .page import (CITATION_SCRIPT, article, artifact_previews, escaped_text, extra_styles,
                   link_html, page)
from .records import ArtifactData
from .report_topics import Topic
from .rules import RULES
from .text import number_text


REPORT_DEFAULTS = RULES["run_file"]["later_keys"]["section_keys"]["report"]
CITED = re.compile(r'data-artifact="([^"]+)"')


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
    """Body HTML includes the summary, warnings, methods and essential previews.

    Only additional detail HTML with a local evidence link can give way to save space.
    """

    key: str
    heading: str
    body: str
    detail: str = ""
    detail_href: str = ""

    def content(self, compact: bool) -> tuple[str, str, str]:
        link = ""
        if self.detail_href:
            link = f"<p>{link_html(self.detail_href, 'Detailed evidence')}</p>"
        detail = "" if compact and link else self.detail
        return self.key, self.heading, "".join((self.body, detail, link))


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
    for number, (group, more) in enumerate(groups, start=1):
        body = f"{opening}{_navigation(topic, number, more)}{article(group)}"
        html = assets.render(topic.question, body)
        size = len(html.encode())
        html, warning = page_warning(html, warning_page_mib, size=size)
        keys = tuple(key for key, _, _ in group)
        pages.append(TopicPage(filename=page_filename(topic.key, number), html=html,
                               section_keys=keys,
                               oversized_sections=keys if size > preferred else (),
                               warning=warning))
    return pages


def _page_groups(topic: Topic, opening: str, sections: list[Section], assets: PageAssets,
                 preferred: int) -> Iterator[tuple[list[tuple[str, str, str]], bool]]:
    """Yield each page's sections and whether another page follows."""
    number = 1
    # Count each contribution once, including its contents link. The shared layout
    # separates adjacent sections with one newline and adds numeric table CSS once.
    empty_size = len(article([]).encode())
    fixed = len(assets.render(topic.question, f"{opening}{article([])}").encode())
    initial = set(assets.citations(opening))
    seen = initial.copy()
    context_styles = extra_styles(opening)
    group = []
    size = fixed
    styles = context_styles
    for index, section in enumerate(sections):
        item = section.content(compact=True)
        fragment = article([item])
        contribution = len(fragment.encode()) - empty_size
        item_styles = extra_styles(fragment)
        style_size = _style_bytes(item_styles)
        more = index + 1 < len(sections)
        navigation = _navigation(topic, number, more)
        candidate = size + contribution + (1 if group else 0)
        cited = assets.citations(fragment)
        candidate += _preview_bytes(cited, seen)
        if not styles:
            candidate += style_size
        if group and candidate + len(navigation.encode()) > preferred:
            yield group, True
            number += 1
            group = []
            styles = context_styles
            candidate = fixed + contribution + (0 if styles else style_size)
            seen = initial.copy()
            candidate += _preview_bytes(cited, seen)
        seen.update(cited)
        group.append(item)
        size = candidate
        if not styles:
            styles = item_styles

    if number == 1 and _detail_fits(sections, preferred - size, styles, assets, seen):
        group = [section.content(compact=False) for section in sections]
    yield group, False
