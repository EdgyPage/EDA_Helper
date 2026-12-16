"""The Evidence library, indexed after the Report's page breaks are known."""

import re
from dataclasses import replace

from . import page as html_page
from . import report, report_pages
from .model_cards import CARD_PREFIX
from .records import LineageEntry, StepInputs
from .report_evidence import Evidence
from .report_explore_cards import _card_html
from .report_pages import Section, TopicPage, render_topic
from .report_topics import Topic
from .steps_effects import NETWORK_CARD_ID
from .steps_explore import PROFILE
from .text import number_text


def _ledger_sections(inputs: StepInputs, links: report.ReportLinks,
                     method_entries: dict[str, str], preferred_page_mib: int) -> list[Section]:
    """Give even anonymous tests anchors. Break long tables only between complete rows."""
    entries = report.ledger_entries_of(inputs)
    if not entries:
        return [Section(key="ledger", heading="Test ledger",
                        body=report._ledger_html([], links, method_entries, {}))]
    sections = []
    start = 0
    # Bound the temporary table and leave room for headings, navigation and links.
    batch_size = 256
    while start < len(entries):
        end = min(start + batch_size, len(entries))
        while True:
            local = replace(links, ledger_row_ids=links.ledger_row_ids[start:end])
            body = report._ledger_html(entries[start:end], local, method_entries, {})
            if end == start + 1 or len(body.encode()) <= preferred_page_mib * 2**19:
                break
            batch_size = (end - start) // 2
            end = start + batch_size
        heading = f"Test ledger, rows {number_text(start + 1)} to {number_text(end)}"
        sections.append(Section(key=f"tests-{start + 1}", heading=heading, body=body))
        start = end
    return sections


def _card_sections(links: report.ReportLinks) -> list[Section]:
    """Use the fitted design, falling back to the Target profile for older cards."""
    types = {item.data["target"]: item.data["target_type"]
             for item in links.artifacts.values() if item.id.startswith(f"{PROFILE}-")}
    sections = []
    for card in links.artifacts.values():
        if not card.id.startswith(f"{CARD_PREFIX}:"):
            continue
        if card.id.startswith(f"{NETWORK_CARD_ID}-"):
            body = (f"<p>{html_page.escaped_text(card.caption)} "
                    f"{report.citation_chips([card.id], links)}</p>")
        else:
            target = card.data["target"]
            kind = card.data.get("design", {}).get("target_type", types.get(target))
            body = _card_html(card, links, kind)
        sections.append(Section(key=f"card:{card.id}", heading=card.title, body=body))
    return sections


def _dependencies(section: Section, links: report.ReportLinks) -> tuple[str, ...]:
    """Include the linked packet files and shared explanations in selective exports."""
    requires = report.CITED.findall(section.body)
    if section.key.startswith("card:"):
        requires.append(section.key.removeprefix("card:"))
    if section.key == "run-summary":
        requires.extend(key for key in (report.RUN_SUMMARY_ID, report.SEARCH_COST_ID)
                        if key in links.artifacts)
    for anchor in report.RAIL_LINK.findall(section.body):
        if anchor.startswith(("lineage-", "guide-")):
            requires.append(anchor)
    return tuple(dict.fromkeys(requires))


def library_fragments(key: str, body: str) -> dict[str, str]:
    """The smallest independently shareable elements inside a library section."""
    if key.startswith("tests-"):
        pattern = r'<tr id="(ledger-[^"]+)"[^>]*>.*?</tr>'
    elif key == "lineage":
        pattern = (r'<details class="collapsed"><summary>Lineage of [^<]*</summary>'
                   r'<div id="(lineage-[^"]+)">.*?</details>')
    elif key == "methods":
        pattern = r'<section id="(guide-[^"]+)">.*?</section>'
    else:
        return {}
    pieces = {match[1]: match.group() for match in re.finditer(pattern, body, re.DOTALL)}
    if list(pieces) != _anchors(body):
        raise ValueError(f"Cannot isolate the evidence in {key}")
    return pieces


def _anchors(body: str) -> list[str]:
    return re.findall(r' id="((?:guide-|lineage-|ledger-)[^"]+)"', body)


def selected_body(html: str, key: str, included: dict[str, Evidence]) -> str:
    """Only keep the cited rows and explanations of shared library sections."""
    start = f'<section id="{html_page.escaped_text(key)}"><h2>'
    body = html.partition(start)[2].partition("</h2>\n")[2]
    # Methods is last and contains nested guide sections.
    if key == "methods":
        body, end, _ = body.rpartition("\n</section>\n")
    else:
        body, end, _ = body.partition("\n</section>\n")
    if not end:
        raise ValueError(f"Missing library section {key}")
    fragments = library_fragments(key, body)
    retained = "".join(html for anchor, html in fragments.items() if anchor in included)
    if key.startswith("tests-"):
        _, wrapper, table = body.partition('<div class="table-scroll">')
        header, opening, rows = table.partition("<tbody>")
        _, closing, footer = rows.partition("</tbody>")
        if not retained or not wrapper or not opening or not closing:
            raise ValueError(f"Cannot isolate the requested tests in {key}")
        return ("<p>Tests cited by the shared findings.</p>"
                f"{wrapper}{header}{opening}{retained}{closing}{footer}")
    if fragments:
        if not retained:
            raise ValueError(f"Cannot isolate the requested entries in {key}")
        return retained
    return body


def _indexed_pages(topic: Topic, sections: list[Section], links: report.ReportLinks,
                   assets: report_pages.PageAssets,
                   preferred_page_mib: int, warning_page_mib: int
                   ) -> tuple[list[TopicPage], list[Evidence]]:
    """Reflow with resolved links until their destination filenames stop changing."""
    anchors = {}
    for section in sections:
        anchors[section.key] = _anchors(section.body)
    destinations = {}

    def resolve(match: re.Match[str]) -> str:
        anchor = match.group(1)
        return f'href="{destinations.get(anchor, "")}#{anchor}"'

    # Start with the shortest links. Longer names can only push sections later.
    while True:
        linked = [replace(item, body=report.RAIL_LINK.sub(resolve, item.body))
                  for item in sections]
        pages = render_topic(topic, context="", sections=linked, assets=assets,
                             preferred_page_mib=preferred_page_mib,
                             warning_page_mib=warning_page_mib)
        filenames = {}
        for part in pages:
            filenames.update(dict.fromkeys(part.section_keys, part.filename))
        resolved = {}
        for key, ids in anchors.items():
            resolved.update(dict.fromkeys(ids, filenames[key]))
        if resolved == destinations:
            break
        destinations = resolved

    entries = []
    for section in sections:
        key = section.key
        filename = filenames[key]
        fragments = library_fragments(key, section.body)
        entries.append(Evidence(key=key, label=section.heading,
                                requires=(*fragments, *_dependencies(section, links)),
                                destination=f"{filename}#{key}"))
        for anchor in anchors[key]:
            fragment = replace(section, key=anchor, body=fragments[anchor])
            entries.append(Evidence(key=anchor, destination=f"{filename}#{anchor}",
                                    requires=_dependencies(fragment, links)))

    return pages, entries


def library_pages(inputs: StepInputs, links: report.ReportLinks, *,
                  method_entries: dict[str, str], preferred_page_mib: int,
                  assets: report_pages.PageAssets = report_pages.PageAssets(),
                  warning_page_mib: int = report_pages._DEFAULTS["warning_page_mib"],
                  lineage: list[LineageEntry] | None = None,
                  rows_dropped: list[tuple[str, int, int, str]] | None = None,
                  generation_html: str = "",
                  guide_keys: tuple[str, ...] = ()) -> tuple[list[TopicPage], list[Evidence]]:
    """Include the Topics' guide keys (such as guide-hedges-g) before pagination."""
    if rows_dropped is None:
        rows_dropped = []
    if lineage is None:
        lineage = []
        for result in inputs.earlier.values():
            lineage.extend(result.lineage_entries)
    sections = [
        Section(key="lineage", heading="Where each column came from",
                body=report._lineage_html(links, lineage, "column")),
        Section(key="inputs", heading="What the run read",
                body=report._what_it_read_html(inputs, links, rows_dropped)),
        Section(key="run-summary", heading="Run summary",
                body=generation_html + report._run_summary_html(links)),
        *_card_sections(links),
        *_ledger_sections(inputs, links, method_entries, preferred_page_mib)]
    linked = [key.removeprefix(report.ANCHOR_PREFIX) for key in guide_keys]
    for section in sections:
        linked.extend(report.GUIDE_LINK.findall(section.body))
    sections.append(Section(key="methods", heading="Methods",
                            body=report._methods_html(linked, links)))
    topic = Topic(key="library", question="Evidence library",
                  sections=tuple(section.key for section in sections))
    return _indexed_pages(topic, sections, links, assets, preferred_page_mib, warning_page_mib)
