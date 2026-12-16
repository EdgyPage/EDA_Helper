"""Share selected Topics and their verifiable evidence from a published Report."""

import json
import re
import shutil
import tempfile
from dataclasses import asdict, replace
from itertools import chain
from pathlib import Path

from . import page, report, report_publish, run_summary
from .checkpoints import _sha256_of_file
from .graph_menu import REQUEST_ID_PREFIX
from .notes import HEADING, NOTES_FILE, NoteSection, read_notes
from .paths import OVERVIEW, PACKET_FOLDER
from .records import Exposure
from .refusals import refuse
from .report_evidence import Evidence, EvidenceIndex
from .report_library import selected_body
from .report_overview import Finding, render_overview
from .report_pages import CITED, _DEFAULTS, PageAssets, TopicPage, page_warning
from .report_topics import TOPICS


_LIBRARY = re.compile(r"library(?:-\d+)?\.html")
_NAMES = re.compile(rf'<script type="application/json" id="{report.NAMES_ID}">(.*?)</script>',
                    re.DOTALL)


def _roots(entries: list[Evidence], folder: Path, pages: dict[str, list[TopicPage]],
           findings: list[Finding]) -> list[str]:
    """Follow both Citation identities and ordinary links, including graph companions."""
    destinations = {}
    for item in entries:
        for href in (item.destination, *item.companions):
            destinations.setdefault(href, []).append(item.key)
    roots = [item.evidence for item in findings]
    for group in pages.values():
        for saved in group:
            html = (folder / saved.filename).read_text(encoding="utf-8")
            roots.extend(CITED.findall(html))
            for href in report_publish._links(html, saved.filename):
                if href.startswith("#"):
                    continue
                keys = destinations.get(href, [])
                if len(keys) > 1:
                    raise ValueError(f"Ambiguous evidence in {href}")
                if not keys and href.startswith(f"{PACKET_FOLDER}/"):
                    raise ValueError(f"Missing evidence record for {href}")
                roots.extend(keys)
    return roots


def _copy_packet(source: Path, folder: Path, entries: list[Evidence],
                 required: dict[str, Evidence], files: list[str]) -> None:
    """An indivisible packet file must belong only to included evidence."""
    packet = {name for name in files if name.startswith(f"{PACKET_FOLDER}/")}
    names = {name.casefold() for name in packet}
    for entry in entries:
        if entry.key in required:
            continue
        for name in (entry.destination.partition("#")[0], *entry.companions):
            if name.casefold() in names:
                raise ValueError(f"{name} also contains unrelated evidence for {entry.key}")
    for name in sorted(packet):
        if name.casefold() == f"{PACKET_FOLDER}/{NOTES_FILE}":
            raise ValueError("The full Analyst notes cannot serve as evidence.")
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, target)


def _write_notes(source: Path, folder: Path, pages: dict[str, list[TopicPage]]) -> None:
    headings = []
    for key, group in pages.items():
        for saved in group:
            for section in saved.section_keys:
                if section.startswith(f"{key}-{REQUEST_ID_PREFIX}"):
                    headings.append(section.removeprefix(f"{key}-"))
                else:
                    headings.append(NoteSection(topic=key, section=section).note_id())
    path = source / PACKET_FOLDER / NOTES_FILE
    if not path.is_file() or not path.resolve().is_relative_to(source.resolve()):
        raise ValueError(f"Missing Analyst notes in {NOTES_FILE}")
    notes = read_notes(path)
    text = "".join(f"{HEADING}{key}\n{notes.get(key, '')}\n\n"
                   for key in dict.fromkeys(headings))
    (folder / PACKET_FOLDER / NOTES_FILE).write_text(text, encoding="utf-8", newline="\n")


def _library_index(entries: list[Evidence], required: dict[str, Evidence], index: EvidenceIndex
                   ) -> tuple[dict[str, list[Evidence]], list[str]]:
    """Locate the containing sections for individually selected library entries."""
    groups = {"library.html": []}
    links = []
    for item in entries:
        filename, _, anchor = item.destination.partition("#")
        if _LIBRARY.fullmatch(filename):
            prefix = {"methods": "guide-", "lineage": "lineage-"}.get(anchor)
            if anchor.startswith("tests-"):
                prefix = "ledger-"
            selected = item.key in required
            if prefix:
                selected |= any(k.startswith(prefix) and k in required for k in item.requires)
            if item.label and selected:
                groups.setdefault(filename, []).append(item)
                if item.key not in required:
                    dependencies = tuple(k for k in item.requires if k in required)
                    required[item.key] = replace(item, requires=dependencies)
        elif item.key in required:
            links.append(f'<li><a href="{page.escaped_text(item.destination)}">'
                         f'{page.escaped_text(index.label(item.key))}</a></li>')
    return groups, links


def _write_library(source: Path, folder: Path, entries: list[Evidence],
                   required: dict[str, Evidence], index: EvidenceIndex,
                   warning_page_mib: int) -> list[TopicPage]:
    """Retain published anchors and previews, even when only part of a page travels."""
    groups, links = _library_index(entries, required, index)
    pages = []
    for filename, items in groups.items():
        sections = []
        original = ""
        if filename == "library.html":
            for name in groups:
                if name != filename:
                    links.append(f'<li><a href="{name}">{name}</a></li>')
            sections.append(("evidence", "Evidence for the selected Topics",
                             f'<ul>{"".join(links)}</ul>'))
        if items:
            original = (source / filename).read_text(encoding="utf-8")
            for item in items:
                body = selected_body(original, item.key, required)
                heading = "Test ledger" if item.key.startswith("tests-") else item.label
                sections.append((item.key, heading, body))
        content = f"<h1>Evidence library</h1>{page.article(sections)}"
        cited = {page.preview_id_of(key) for key in CITED.findall(content)}
        templates = re.finditer(r'<template id="([^"]+)">.*?</template>', original, re.DOTALL)
        content += "".join(match.group() for match in templates if match[1] in cited)
        scripts = [page.CITATION_SCRIPT] if cited else []
        html = page.page("Evidence library", content, [], scripts)
        html, warning = page_warning(html, warning_page_mib)
        (folder / filename).write_text(html, encoding="utf-8", newline="\n")
        pages.append(TopicPage(filename=filename, section_keys=tuple(s[0] for s in sections),
                               oversized_sections=(), warning=warning, html=""))
    return pages


def _write_overview(folder: Path, overview: dict[str, object],
                    pages: dict[str, list[TopicPage]], index: EvidenceIndex,
                    findings: list[Finding], names: str) -> str:
    plans = [replace(TOPICS[key], question=overview["questions"][key]) for key in pages]
    exposures = [Exposure(**item) for item in overview["exposures"]]
    opening = '<p><a href="library.html">Evidence library</a></p>'
    opening += "".join(f"<p>{page.escaped_text(text)}</p>"
                       for text in overview["qualifications"])
    html = render_overview(plans, pages=pages, index=index, findings=findings,
                           excluded=set(overview["excluded"]), failed=overview["failed"],
                           withheld=set(overview["withheld"]),
                           inapplicable=overview["inapplicable"], exposures=exposures,
                           opening=opening, assets=PageAssets(names=names))
    html = report_publish.finish_overview(folder, html, overview["warning_page_mib"])
    (folder / OVERVIEW).write_text(html, encoding="utf-8", newline="\n")
    return html


def _copy_topics(source: Path, folder: Path, topics: dict[str, dict[str, object]],
                 warning_page_mib: int
                 ) -> tuple[dict[str, list[TopicPage]], str]:
    """Remove the run-wide inventory of names from each selected page."""
    payload = page.json_in_script({"data_names": [], "predictors": []})
    names = f'<script type="application/json" id="{report.NAMES_ID}">{payload}</script>'
    pages = {}
    for key, data in topics.items():
        if not report_publish._check_pages(source, key, data):
            raise ValueError(f"Incomplete or changed pages for {key}")
        pages[key] = [TopicPage(**item) for item in data["pages"]]
        for position, saved in enumerate(pages[key]):
            path = source / saved.filename
            html = path.read_text(encoding="utf-8")
            cleaned, count = _NAMES.subn(names, html)
            if path.is_symlink() or count != 1:
                raise ValueError(f"Invalid Topic page {path.name}")
            target = folder / path.name
            cleaned, warning = page_warning(cleaned, warning_page_mib,
                                            previously_warned=saved.warning)
            pages[key][position] = replace(saved, warning=warning)
            data["pages"][position]["warning"] = warning
            target.write_text(cleaned, encoding="utf-8", newline="\n")
            data["hashes"][path.name] = _sha256_of_file(target)
    return pages, names


def _verify_sources(source: Path, manifest: dict[str, object], files: list[str]) -> None:
    sources = files.copy()
    if manifest["notes"]:
        sources.append(f"{PACKET_FOLDER}/{NOTES_FILE}")
    for name in sources:
        path = source / name
        if (path.resolve() != source.resolve() / name or not path.is_file()
                or _sha256_of_file(path) != manifest["hashes"].get(name)):
            raise ValueError(f"Missing or changed evidence in {name}")


def _select_topics(manifest: dict[str, object], selected: list[str] | None
                   ) -> dict[str, dict[str, object]]:
    """Restrict the overview and the pages to the same completed Topics."""
    if "hashes" not in manifest or "artifact_topics" not in manifest:
        refuse("This Report lacks sharing records. Start a new run and export Topics "
               "from its published Report. Even after a rebuild, export_topics reads "
               "the original Report.")
    saved = manifest["topics"]
    if selected is None:
        selected = list(saved)
    if not selected or isinstance(selected, str):
        raise ValueError("Choose a list of completed Topics.")
    for key in selected:
        if key not in TOPICS or key not in saved:
            raise ValueError(f"Missing completed Topic {key!r}")
    topics = {key: data for key, data in saved.items() if key in selected}
    overview = manifest["overview"]
    overview["withheld"] = sorted(set(overview.get("withheld", ())) | (saved.keys() - topics))
    overview["questions"] = {key: overview["questions"][key] for key in topics}
    overview["findings"] = [item for item in overview["findings"] if item["topic"] in topics]
    return topics


def _export(source: Path, candidate: Path, selected: list[str] | None) -> None:
    manifest = run_summary.publication_of(source)
    topics = _select_topics(manifest, selected)
    overview = manifest["overview"]
    findings = [Finding(**item) for item in overview["findings"]]
    folder = candidate / source.name
    (folder / PACKET_FOLDER).mkdir(parents=True)
    warning = overview.setdefault("warning_page_mib", _DEFAULTS["warning_page_mib"])
    pages, names = _copy_topics(source, folder, topics, warning)

    entries = [Evidence(**item) for item in manifest["evidence"]]
    index = EvidenceIndex(entries)
    roots = _roots(entries, folder, pages, findings)
    required = index.required(roots)
    index.verify(source, roots)
    files = index.files(roots)
    scopes = {}
    for key in required:
        if key in manifest["artifact_topics"]:
            scopes[key] = manifest["artifact_topics"][key]
            missing = set(scopes[key]) - topics.keys()
            if missing:
                raise ValueError(f"{key} contains evidence for other Topics. "
                                 f"Include {', '.join(sorted(missing))} to share it.")
    _verify_sources(source, manifest, files)
    _copy_packet(source, folder, entries, required, files)
    if manifest["notes"]:
        _write_notes(source, folder, pages)
    library = _write_library(source, folder, entries, required, index, warning)
    html = _write_overview(folder, overview, pages, index, findings, names)
    output = {"generation": folder.name, "run": candidate.name, "topics": topics,
              "overview": overview, "notes": manifest["notes"],
              "hashes": report_publish.evidence_hashes(folder), "artifact_topics": scopes,
              "evidence": [asdict(item) for item in required.values()]}
    (folder / run_summary.PUBLICATION).write_text(json.dumps(output), encoding="utf-8")
    EvidenceIndex(list(required.values())).verify(folder, list(required))
    all_pages = list(chain.from_iterable(pages.values()))
    report_publish._verify(folder, all_pages + library, html)
    (folder / OVERVIEW).rename(candidate / OVERVIEW)


def export_topics(run_folder: Path, destination: Path, topics: list[str] | None) -> Path:
    """Save completed Topics, their Analyst notes and supporting files in a new folder.

    For example, export_topics(run_folder, destination, ["eda"]) saves EDA.
    Pass None for every published Topic.
    Review the notes and evidence before sending the whole destination folder.
    The returned path opens its overview.
    """
    source = report_publish.published_generation(run_folder)
    if destination.exists() or destination.is_symlink():
        refuse("Choose a new folder for the shared Report. The destination already exists.")
    if destination.resolve().is_relative_to(source.resolve()):
        refuse("Choose a folder outside the published Report for the shared copy.")
    try:
        with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
            candidate = Path(temporary) / destination.name
            _export(source, candidate, topics)
            candidate.rename(destination)
    except (OSError, KeyError, TypeError, ValueError) as error:
        refuse(f"Cannot verify the selected Topics. {error} "
               "Check the selection and restore the complete published Report before sharing.")
    return destination / OVERVIEW
