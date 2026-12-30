"""Share selected Topics and their verifiable evidence from a published Report."""

import re
import shutil
import tempfile
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from itertools import chain
from pathlib import Path

from . import page, reader_notes, report
from .graph_menu import REQUEST_ID_PREFIX
from .notes import HEADING, NOTES_FILE, NoteSection, read_notes
from .paths import OVERVIEW, PACKET_FOLDER
from .predict_script import without_scripts
from .records import Exposure
from .refusals import refuse
from .report_decided import KEY as DECIDED
from .report_decided import resolve_life_links
from .report_evidence import Evidence, EvidenceIndex
from .report_history import (EVIDENCE_HASHES, TopicRecord, check_pages, copy_publication,
                             links_in, published_generation, publication_of, saved_evidence,
                             saved_topics, verify_pages, write_publication)
from .report_exposure import has_historical_report
from .report_library import LEDGER_KEY_PREFIX, LINEAGE_KEY, METHODS_KEY, selected_body
from .report_publish import finish_overview, with_page_total
from .report_overview import Finding, WrittenFinding, finding_of, render_overview
from .report_pages import (CITED, REPORT_DEFAULTS, PageAssets, TopicPage, page_pattern,
                           page_warning)
from .report_topics import TOPICS
from .rules import sentence_of
from .run_file import hash_of_file


_LIBRARY = re.compile(page_pattern("library"))
_NAMES = re.compile(rf'<script type="application/json" id="{report.NAMES_ID}">(.*?)</script>',
                    re.DOTALL)


def _roots(entries: list[Evidence], folder: Path, pages: dict[str, list[TopicPage]],
           findings: list[Finding | WrittenFinding]) -> list[str]:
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
            for href in links_in(html, saved.filename):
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
            prefix = {METHODS_KEY: "guide-", LINEAGE_KEY: "lineage-"}.get(anchor)
            if anchor.startswith(LEDGER_KEY_PREFIX):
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
            links.append(f"<li>{page.link_html(item.destination, index.label(item.key))}</li>")
    return groups, links


def _write_library(source: Path, folder: Path, entries: list[Evidence],
                   required: dict[str, Evidence], index: EvidenceIndex,
                   warning_page_mib: int, reader_notes_of: str, *,
                   has_lives: bool) -> list[TopicPage]:
    """Retain published anchors and previews, even when only part of a page travels, and links
    to a model's life only where the page that holds them travels too (`has_lives`). A model's
    scripts stay in the run's own Data packet, so no card names them."""
    groups, links = _library_index(entries, required, index)
    pages = []
    for filename, items in groups.items():
        sections = []
        original = ""
        if filename == "library.html":
            for name in groups:
                if name != filename:
                    links.append(f"<li>{page.link_html(name, name)}</li>")
            sections.append(page.ArticleSection(
                anchor="evidence", label="Evidence for the selected Topics",
                finding=f'<ul>{"".join(links)}</ul>'))
        if items:
            original = (source / filename).read_text(encoding="utf-8")
            for item in items:
                body = selected_body(original, item.key, required)
                ledger = item.key.startswith(LEDGER_KEY_PREFIX)
                heading = "Test ledger" if ledger else item.label
                sections.append(page.ArticleSection(anchor=item.key, label=heading,
                                                    finding=body))
        content = f"<h1>Evidence library</h1>{page.article(sections)}"
        if not has_lives:
            content = resolve_life_links(content, filename, {})
        cited = {page.preview_id_of(key) for key in CITED.findall(content)}
        templates = re.finditer(r'<template id="([^"]+)">.*?</template>', original, re.DOTALL)
        content += "".join(match.group() for match in templates if match[1] in cited)
        content = without_scripts(content)
        scripts = [page.CITATION_SCRIPT] if cited else []
        html = page.page("Evidence library", content, [], scripts, views=True)
        if reader_notes_of:
            name = reader_notes.page_name_in(reader_notes_of, filename)
            html = reader_notes.with_overlay(html, page=name)
        html, warning = page_warning(html, warning_page_mib)
        (folder / filename).write_text(html, encoding="utf-8", newline="\n")
        keys = tuple(section.anchor for section in sections)
        pages.append(TopicPage(filename=filename, section_keys=keys, oversized_sections=(),
                               warning=warning, html=""))
    return pages


def _write_overview(folder: Path, overview: dict[str, object],
                    pages: dict[str, list[TopicPage]], index: EvidenceIndex,
                    findings: list[Finding | WrittenFinding], assets: PageAssets) -> str:
    plans = [replace(TOPICS[key], question=overview["questions"][key]) for key in pages]
    exposures = [Exposure(**item) for item in overview["exposures"]]
    opening = f"<p>{page.link_html('library.html', 'Evidence library')}</p>"
    opening += "".join(f"<p>{page.escaped_text(text)}</p>"
                       for text in overview["qualifications"])
    html = render_overview(plans, pages=pages, index=index, findings=findings,
                           excluded=set(overview["excluded"]),
                           withheld=set(overview["withheld"]),
                           inapplicable=overview["inapplicable"], exposures=exposures,
                           # An overview an older Toolbox saved names no other Workflows.
                           elsewhere=overview.get("elsewhere", {}),
                           opening=opening, assets=assets,
                           # An overview an older Toolbox saved holds no count: its page then
                           # names no declared tests left out, as that Toolbox's page did.
                           declared_tests_left_out=overview.get("declared_tests_left_out", 0),
                           findings_left_out=overview.get("findings_left_out", ""))
    html = finish_overview(folder, html, overview["warning_page_mib"])
    (folder / OVERVIEW).write_text(html, encoding="utf-8", newline="\n")
    return html


def _copy_topics(source: Path, folder: Path, topics: dict[str, TopicRecord],
                 warning_page_mib: int) -> tuple[dict[str, TopicRecord], str]:
    """Remove the run-wide inventory of names from each selected page, what it says of a
    model's scripts, which stay in the run's own Data packet, and its links to a model's life
    where the page that holds them isn't selected."""
    payload = page.json_in_script({"data_names": [], "predictors": []})
    names = f'<script type="application/json" id="{report.NAMES_ID}">{payload}</script>'
    copied = {}
    for key, record in topics.items():
        if not check_pages(source, key, record):
            raise ValueError(f"Incomplete or changed pages for {key}")
        pages = []
        hashes = dict(record.hashes)
        for saved in record.pages:
            path = source / saved.filename
            html = path.read_text(encoding="utf-8")
            cleaned, count = _NAMES.subn(names, html)
            if path.is_symlink() or count != 1:
                raise ValueError(f"Invalid Topic page {path.name}")
            cleaned = without_scripts(cleaned)
            if DECIDED not in topics:
                cleaned = resolve_life_links(cleaned, path.name, {})
            target = folder / path.name
            cleaned, warning = page_warning(cleaned, warning_page_mib,
                                            previously_warned=saved.warning)
            pages.append(replace(saved, warning=warning))
            target.write_text(cleaned, encoding="utf-8", newline="\n")
            hashes[path.name] = hash_of_file(target)
        copied[key] = replace(record, pages=tuple(pages), hashes=hashes)
    return copied, names


def _verify_sources(source: Path, manifest: dict[str, object], files: list[str]) -> None:
    sources = files.copy()
    if manifest["notes"]:
        sources.append(f"{PACKET_FOLDER}/{NOTES_FILE}")
    for name in sources:
        path = source / name
        if (path.resolve() != source.resolve() / name or not path.is_file()
                or hash_of_file(path) != manifest[EVIDENCE_HASHES].get(name)):
            raise ValueError(f"Missing or changed evidence in {name}")


def _select_topics(manifest: dict[str, object], selected: list[str] | None
                   ) -> dict[str, TopicRecord]:
    """Restrict the overview and the pages to the same completed Topics."""
    if EVIDENCE_HASHES not in manifest or "artifact_topics" not in manifest:
        refuse(sentence_of("report_share", "no_sharing_records"))
    saved = saved_topics(manifest)
    if not saved:
        refuse(sentence_of("report_share", "none_completed"))
    if selected is None:
        selected = list(saved)
    if not selected or isinstance(selected, str):
        refuse(sentence_of("report_share", "not_a_list"))
    for key in selected:
        if key not in TOPICS or key not in saved:
            refuse(sentence_of("report_share", "not_completed", topic=key,
                               completed=", ".join(f'"{name}"' for name in saved)))
    topics = {key: data for key, data in saved.items() if key in selected}
    overview = manifest["overview"]
    overview["withheld"] = sorted(set(overview.get("withheld", ())) | (saved.keys() - topics))
    overview["questions"] = {key: overview["questions"][key] for key in topics}
    overview["findings"] = [item for item in overview["findings"] if item["topic"] in topics]
    return topics


def _export(source: Path, candidate: Path, selected: list[str] | None) -> None:
    manifest = publication_of(source)
    topics = _select_topics(manifest, selected)
    overview = manifest["overview"]
    findings = [finding_of(item) for item in overview["findings"]]
    folder = candidate / source.name
    (folder / PACKET_FOLDER).mkdir(parents=True)
    warning = overview.setdefault("warning_page_mib", REPORT_DEFAULTS["warning_page_mib"])
    topics, names = _copy_topics(source, folder, topics, warning)
    pages = {key: list(record.pages) for key, record in topics.items()}

    entries = saved_evidence(manifest)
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
                others = ", ".join(f'"{name}"' for name in sorted(missing))
                refuse(sentence_of("report_share", "other_topics", key=key, topics=others))
    _verify_sources(source, manifest, files)
    _copy_packet(source, folder, entries, required, files)
    if manifest["notes"]:
        _write_notes(source, folder, pages)
    published = (source.parent / OVERVIEW).read_text(encoding="utf-8")
    reader_notes_of = source.parent.name if reader_notes.page_name_of(published) else ""
    library = _write_library(source, folder, entries, required, index, warning, reader_notes_of,
                             has_lives=DECIDED in topics)
    html = _write_overview(folder, overview, pages, index, findings,
                           PageAssets(names=names, reader_notes_of=reader_notes_of))
    write_publication(folder, topics=topics, overview=overview, artifact_topics=scopes,
                      evidence=list(required.values()), metrics={})
    EvidenceIndex(list(required.values())).verify(folder, list(required))
    all_pages = list(chain.from_iterable(pages.values()))
    verify_pages(folder, all_pages + library, html)
    (folder / OVERVIEW).rename(candidate / OVERVIEW)


def export_topics(run_folder: Path, destination: Path, topics: list[str] | None) -> Path:
    """Save completed Topics, their Analyst notes and supporting files in a new folder.

    For example, export_topics(run_folder, destination, ["eda"]) saves EDA.
    Pass None for every published Topic.
    Review the notes and evidence before sending the whole destination folder.
    The returned path opens its overview.
    """
    if has_historical_report(run_folder) and not (run_folder / OVERVIEW).is_file():
        refuse(sentence_of("report_share", "only_report_html"))
    return _save_copy(run_folder, destination, partial(_export, selected=topics))


def copy_with_notes(run_folder: Path, destination: Path) -> Path:
    """Copy the whole published Report to a new folder, each page with the Reader notes.

    The published files stay as they are. The returned path opens the copy's overview.
    """
    return _save_copy(run_folder, destination, _copy_with_notes)


def _copy_with_notes(source: Path, candidate: Path) -> None:
    """The copy's record holds its own pages' hashes, so it can be checked as the Report is."""
    run = source.parent.name
    folder = copy_publication(source, candidate)
    manifest = publication_of(folder, run)
    warning_page_mib = manifest["overview"].get("warning_page_mib",
                                                REPORT_DEFAULTS["warning_page_mib"])
    warned = {}
    for path in (candidate / OVERVIEW, *sorted(folder.glob("*.html"))):
        html = reader_notes.with_overlay(path.read_text(encoding="utf-8"),
                                         page=reader_notes.page_name_in(run, path.name))
        html, warned[path.name] = page_warning(html, warning_page_mib, previously_warned=True)
        path.write_text(html, encoding="utf-8", newline="\n")
    overview = with_page_total(folder, (candidate / OVERVIEW).read_text(encoding="utf-8"))
    (candidate / OVERVIEW).write_text(overview, encoding="utf-8", newline="\n")
    topics = {}
    for key, record in saved_topics(manifest).items():
        pages = tuple(replace(saved, warning=warned[saved.filename]) for saved in record.pages)
        hashes = {name: hash_of_file(folder / name) for name in record.hashes}
        topics[key] = replace(record, pages=pages, hashes=hashes)
    write_publication(folder, topics=topics, overview=manifest["overview"],
                      artifact_topics=manifest.get("artifact_topics", {}),
                      evidence=saved_evidence(manifest), metrics=manifest.get("metrics", {}))


def _save_copy(run_folder: Path, destination: Path, write: Callable[[Path, Path], None]
               ) -> Path:
    """Save what `write` makes of the published generation as the new folder `destination`,
    whole or not at all, and return its overview."""
    source = published_generation(run_folder)
    if destination.exists() or destination.is_symlink():
        refuse(sentence_of("report_share", "destination_exists", destination=destination))
    if destination.resolve().is_relative_to(source.resolve()):
        refuse(sentence_of("report_share", "destination_inside", destination=destination))
    try:
        with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
            candidate = Path(temporary) / destination.name
            _write_copy(write, source, candidate)
            candidate.rename(destination)
    except OSError:
        refuse(sentence_of("report_share", "cannot_write", destination=destination))
    return destination / OVERVIEW


def _write_copy(write: Callable[[Path, Path], None], source: Path, candidate: Path) -> None:
    """Write the copy into `candidate`, naming a fault of the published Report in words.

    A failure writing into `candidate`'s own temporary folder passes on as the destination's
    fault.
    """
    try:
        write(source, candidate)
        return
    except OSError as error:
        if _is_destination_fault(error, candidate):
            raise
        fault = sentence_of("report_share", "fault_unreadable", name=Path(error.filename).name)
    except KeyError as error:
        fault = sentence_of("report_share", "fault_missing_entry", entry=error.args[0])
    except TypeError:
        fault = sentence_of("report_share", "fault_wrong_kind")
    except ValueError as error:
        fault = str(error).rstrip(". ")
    refuse(sentence_of("report_share", "cannot_verify", error=fault))


def _is_destination_fault(error: OSError, candidate: Path) -> bool:
    """Whether `error` came from writing the shared copy, not from reading the Report.

    `candidate.parent` is the temporary folder made for this export alone, so only a write
    into it, or an error naming no file, is the destination's.
    """
    return not error.filename or Path(error.filename).is_relative_to(candidate.parent)
