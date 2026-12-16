"""Build and check a Report beside the last successful generation before switching readers."""

import hashlib
import json
import re
import shutil
import tempfile
import warnings
from dataclasses import asdict, dataclass, field, replace
from functools import partial
from html.parser import HTMLParser
from pathlib import Path

from . import read, report, run_file
from .artifacts import write_artifact
from .checkpoints import _sha256_of_file
from .notes import NOTES_FILE, NoteSection, add_note_headings, attach_page_notes, read_notes
from .paths import OVERVIEW, PACKET_FOLDER, toolbox_version
from .records import StepInputs
from .report_build import PageJob, _fingerprint_of, build_batches
from .report_evidence import Evidence, EvidenceIndex, artifact_evidence
from .report_exposure import has_report, prior_exposure, record_exposure
from .report_gallery import GraphGallery, graph_gallery
from .report_library import library_pages
from .report_overview import render_overview
from .report_pages import PageAssets, TopicPage, render_topic
from .report_topics import TOPICS, Contribution, PlannedTopic, Topic, planned_topics


_MANIFEST = "publication.json"
_GENERATION = r"report-[a-z0-9_]{8}"
_LIBRARY_LINK = re.compile(r'href="(?:library(?:-\d+)?\.html)?#([^"]+)"')


class _Links(HTMLParser):
    """Read real attributes so plain text in notes and code examples is harmless."""

    def __init__(self, filename: str) -> None:
        super().__init__()
        self.filename = filename
        self.links: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name in ("href", "src") and value is not None:
                self.links.add(value)
            if name == "class" and value and "cite-missing" in value.split():
                raise ValueError(
                    f"Missing Citation in a generated finding on {self.filename}. "
                    "Keep your Analyst notes. Report this page name to the Toolbox "
                    "maintainer. Any previous Report remains available.")


def _links(html: str, filename: str) -> set[str]:
    parser = _Links(filename)
    parser.feed(html)
    parser.close()
    return parser.links


def _verify(folder: Path, pages: list[TopicPage], overview: str) -> None:
    """Check even hand-built links that name no registered Citation."""
    paths = set()
    for href in _links(overview, OVERVIEW):
        if not href.startswith("#"):
            if not href.startswith(f"{folder.name}/"):
                raise ValueError(f"Link outside this Report {href!r}")
            paths.add(href.removeprefix(f"{folder.name}/"))
        else:
            paths.add(f"{OVERVIEW}{href}")
    for page in pages:
        html = (folder / page.filename).read_text(encoding="utf-8")
        for href in _links(html, page.filename):
            if href.partition("#")[0] == OVERVIEW:
                raise ValueError("The overview is outside the Topic folder.")
            paths.add(f"{page.filename}{href}" if href.startswith("#") else href)
    entries = [Evidence(key=path, destination=path) for path in paths]
    EvidenceIndex(entries).verify(folder, list(paths))


def _read_manifest(folder: Path) -> dict[str, object]:
    """A name alone never makes a directory safe to remove."""
    if not re.fullmatch(_GENERATION, folder.name):
        return {}
    if folder.is_symlink() or folder.is_junction():
        return {}
    try:
        data = json.loads((folder / _MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or data.get("generation") != folder.name:
        return {}
    if data.get("run") != folder.parent.name:
        return {}
    return data


def _read_previous(entry: Path) -> tuple[Path, dict[str, dict[str, object]]]:
    if entry.is_file():
        found = re.search(rf'href="({_GENERATION})/', entry.read_text(encoding="utf-8"))
        if found:
            folder = entry.parent / found.group(1)
            return folder, _read_manifest(folder).get("topics", {})
    return entry.parent, {}


@dataclass(frozen=True, kw_only=True)
class _Topics:
    """Keep the page index in memory and the rendered HTML on disk."""

    folder: Path
    inputs: StepInputs
    plan: report.ReportPlan
    gallery: GraphGallery
    links: report.ReportLinks
    assets: PageAssets
    sizes: dict[str, int]
    drawings: dict[str, list[Evidence]] = field(default_factory=dict)
    pages: dict[str, list[TopicPage]] = field(default_factory=dict)
    headings: list[str] = field(default_factory=list)
    jobs: dict[str, PageJob] = field(default_factory=dict)
    declared: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def render(self, topic: PlannedTopic) -> str:
        assets = self.assets
        if topic.uses_links:
            links = replace(self.links, drawn={})
            sections = topic.renderer(self.inputs, links)
            assets = report.page_assets(self.assets.css, links, self.assets.names)
            self.drawings[topic.key] = _write_drawings(self.folder / PACKET_FOLDER, links)
        else:
            sections = topic.renderer(self.inputs)
        if not sections:
            raise ValueError(f"Missing required page for Topic {topic.key}")
        identities = [NoteSection(topic=topic.key, section=s.key) for s in sections]
        self.headings.extend(item.note_id() for item in identities)
        slots, = attach_page_notes(self.folder / PACKET_FOLDER / NOTES_FILE, [identities])
        annotated = []
        for section, slot in zip(sections, slots, strict=True):
            annotated.append(replace(section, body=f"{section.body}{slot}"))
        annotated.extend(self.gallery.sections.get(topic.key, []))
        definition = replace(TOPICS[topic.key], question=topic.question)
        pages = render_topic(definition, context=self.plan.context, sections=annotated,
                             assets=assets, **self.sizes)
        self.pages[topic.key] = [replace(pages[0], html="")]
        for page in pages[1:]:
            self.pages[topic.key].append(_write_page(self.folder, page))
        return pages[0].html

    def reuse(self, key: str, old: Path, metadata: dict[str, object]) -> None:
        self.pages[key] = []
        for saved in metadata["pages"]:
            page = TopicPage(**saved)
            shutil.copyfile(old / page.filename, self.folder / page.filename)
            self.pages[key].append(page)
        self.headings.extend(metadata["headings"])
        self.drawings[key] = [Evidence(**item) for item in metadata.get("drawings", [])]
        for name in _drawing_files(self.drawings[key]):
            target = self.folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(old / name, target)

    def _hash_inputs(self, content: dict[str, object]) -> str:
        # Selection changes which pages exist, not the findings on a retained page.
        sections = dict(content, report=self.sizes)
        digest = hashlib.sha256(run_file.hash_of(sections).encode())
        digest.update(self.assets.names.encode())
        digest.update(json.dumps(self.assets.css).encode())
        for path in sorted((self.folder / PACKET_FOLDER).rglob("*")):
            if path.is_file() and path.name != NOTES_FILE:
                digest.update(path.relative_to(self.folder).as_posix().encode())
                digest.update(_sha256_of_file(path).encode())
        return digest.hexdigest()

    def build(self, plans: tuple[PlannedTopic, ...], dependencies: dict[str, tuple[str, ...]],
              content: dict[str, object], *, rebuilt: bool) -> dict[str, dict[str, object]]:
        old, saved = _read_previous(self.folder.parent / OVERVIEW) if rebuilt else (None, {})
        notes = self.inputs.run_file[report.NOTES_SECTION]
        previous = {}
        shared = self._hash_inputs(content)
        for topic in plans:
            key = topic.key
            filename = f"{key}.html"
            metadata = saved.get(key, {})
            if metadata and _check_pages(old, key, metadata):
                previous[filename] = metadata["fingerprint"]
            links = tuple(f"{other}.html" for other in dependencies[key])
            self.declared[key] = links
            links += tuple(metadata.get("references", []))
            annotations = {name: note for name, note in notes.items()
                           if name.startswith(f"{key}.")}
            for graph, placements in self.gallery.placements.items():
                if key in placements:
                    annotations[graph] = notes.get(graph)
            fields = (shared, toolbox_version(), self.plan.context, topic.question,
                      json.dumps(annotations, ensure_ascii=False, sort_keys=True))
            visible = sum(len(value.encode()) for value in fields)
            visible += sum(len(s.body.encode()) for s in self.gallery.sections.get(key, []))
            estimate = max(self.sizes["preferred_page_mib"] * 2**20, visible)
            if filename in previous:
                width = sum((old / page["filename"]).stat().st_size
                            for page in metadata["pages"])
                estimate = max(estimate, width)
            render = partial(self.render, topic)
            self.jobs[key] = PageJob(filename=filename, inputs=fields, links=links,
                                     estimated_bytes=estimate, render=render)
        result = {}
        jobs = list(self.jobs.values())
        # Without a memory reading a zero budget admits just one Topic at a time.
        available = read._available_memory_bytes()
        budget = 0 if available is None else available
        for batch in build_batches(jobs, previous=previous, available_bytes=budget,
                                   memory_share=content["report"]["memory_share"]):
            for item in batch:
                key = item.filename.removesuffix(".html")
                if item.html is None:
                    self.reuse(key, old, saved[key])
                else:
                    (self.folder / item.filename).write_text(item.html, encoding="utf-8",
                                                            newline="\n")
                result[key] = self._metadata(key)
            del item, batch
        return result

    def _metadata(self, key: str) -> dict[str, object]:
        drawings = self.drawings.get(key, [])
        hashes = {name: _sha256_of_file(self.folder / name)
                  for name in _drawing_files(drawings)}
        return {
            "headings": [h for h in self.headings if h.startswith(f"{key}.")],
            "drawings": [asdict(d) for d in drawings],
            "drawing_hashes": hashes,
            "pages": [asdict(page) for page in self.pages[key]],
        }


def _drawing_files(drawings: list[Evidence]) -> list[str]:
    files = EvidenceIndex(drawings).files([entry.key for entry in drawings])
    if any(not name.startswith(f"{PACKET_FOLDER}/") for name in files):
        raise ValueError("A saved drawing is outside the Data packet.")
    return sorted(files)


def _check_pages(folder: Path, key: str, metadata: dict[str, object]) -> bool:
    for number, saved in enumerate(metadata["pages"], start=1):
        suffix = "" if number == 1 else f"-{number}"
        name = f"{key}{suffix}.html"
        if saved["filename"] != name or not (folder / name).is_file():
            return False
        if metadata["hashes"].get(name) != _sha256_of_file(folder / name):
            return False
    drawings = [Evidence(**item) for item in metadata.get("drawings", [])]
    for name in _drawing_files(drawings):
        if not (folder / name).is_file() or (
                metadata["drawing_hashes"].get(name) != _sha256_of_file(folder / name)):
            return False
    return bool(metadata["pages"])


def _write_packet(folder: Path, links: report.ReportLinks,
                  plan: report.ReportPlan) -> list[Evidence]:
    """Only this run's results belong to the candidate, even after a scope change."""
    packet = folder / PACKET_FOLDER
    for _, chart in plan.graphs:
        report.register_drawing(chart, links.drawn)
    entries = []
    for artifact in links.artifacts.values():
        write_artifact(artifact, packet)
        entries.append(artifact_evidence(artifact, PACKET_FOLDER))
    return entries + _write_drawings(packet, links)


def _write_drawings(packet: Path, links: report.ReportLinks) -> list[Evidence]:
    entries = []
    for chart in links.drawn.values():
        write_artifact(chart.artifact, packet, graph_css=chart.css)
        entries.append(artifact_evidence(chart.artifact, PACKET_FOLDER))
    return entries


def _write_page(folder: Path, page: TopicPage) -> TopicPage:
    (folder / page.filename).write_text(page.html, encoding="utf-8", newline="\n")
    return replace(page, html="")


def _write_library(topics: _Topics, pages: list[TopicPage],
                   links: report.ReportLinks) -> tuple[list[Evidence], str]:
    """Resolve guide and ledger links only once the library has its final page breaks."""
    guides = dict.fromkeys(anchor for anchor in _LIBRARY_LINK.findall(topics.plan.opening)
                           if anchor.startswith(report.ANCHOR_PREFIX))
    for page in pages:
        html = (topics.folder / page.filename).read_text(encoding="utf-8")
        for anchor in _LIBRARY_LINK.findall(html):
            if anchor.startswith(report.ANCHOR_PREFIX):
                guides[anchor] = None
    plan = topics.plan
    library, entries = library_pages(topics.inputs, links, method_entries=plan.method_entries,
                                     rows_dropped=plan.rows_dropped, lineage=plan.lineage,
                                     guide_keys=tuple(guides), assets=topics.assets,
                                     **topics.sizes)
    destinations = {entry.key: entry.destination for entry in entries}

    def resolve(match: re.Match[str]) -> str:
        anchor = match.group(1)
        if anchor in destinations:
            return f'href="{destinations[anchor]}"'
        return match.group()

    for page in pages:
        path = topics.folder / page.filename
        html = path.read_text(encoding="utf-8")
        linked = _LIBRARY_LINK.sub(resolve, html)
        if linked != html:
            path.write_text(linked, encoding="utf-8", newline="\n")
    for page in library:
        pages.append(_write_page(topics.folder, page))
    return entries, _LIBRARY_LINK.sub(resolve, plan.opening)


def _build_overview(topics: _Topics, plans: tuple[PlannedTopic, ...], excluded: set[str],
                    pages: list[TopicPage], index: EvidenceIndex, opening: str) -> str:
    navigation = '<p><a href="library.html">Evidence library</a></p>'
    if topics.gallery.evidence:
        section = topics.gallery.index(pages)
        gallery = Topic(key="gallery", question=section.heading, sections=(section.key,))
        for page in render_topic(gallery, context="", sections=[section],
                                 assets=topics.assets, **topics.sizes):
            pages.append(_write_page(topics.folder, page))
        navigation += '<p><a href="gallery.html">Graph gallery</a></p>'
    exposures = []
    for scope in topics.plan.previews:
        exposures.extend(prior_exposure(topics.folder.parent.parent, scope))
    html = render_overview(plans, pages=topics.pages, index=index, excluded=excluded,
                           opening=opening, assets=topics.assets,
                           inapplicable=topics.plan.inapplicable, failed=topics.plan.failed,
                           findings=topics.plan.findings, exposures=exposures,
                           comparisons=report._compared_with_sections(topics.inputs))
    html = html.replace("</h1>", f"</h1>{navigation}", 1)
    return re.sub(r'href="(?!#)', f'href="{topics.folder.name}/', html)


def _selection(inputs: StepInputs, plan: report.ReportPlan,
               contributions: tuple[Contribution, ...], content: dict[str, object]
               ) -> tuple[report.ReportPlan, tuple[PlannedTopic, ...], set[str], GraphGallery]:
    applicable = planned_topics(contributions, inputs.earlier, run_file=content)
    chosen = content["report"]["topics"]
    excluded = {t.key for t in applicable if chosen is not None and t.key not in chosen}
    reasons = dict(plan.inapplicable)
    applicable_keys = {item.key for item in applicable}
    for contribution in contributions:
        if contribution.key not in applicable_keys:
            reasons.setdefault(contribution.key, "Does not apply to these Run file settings.")
    plan = replace(plan, inapplicable=reasons)
    omitted = excluded.union(reasons, plan.failed)
    plans = tuple(item for item in applicable if item.key not in omitted)
    for item in plans:
        if item.missing_evidence:
            missing = ", ".join(item.missing_evidence)
            raise ValueError(
                f"Missing evidence for Topic {item.key}. Check that these steps finished "
                f"and call run.go() again once they succeed. Steps missing results include "
                f"{missing}. Any previous Report remains available.")
    gallery = graph_gallery(list(plan.graphs), packet_folder=PACKET_FOLDER,
                            notes=inputs.run_file[report.NOTES_SECTION],
                            extra_topics=plan.extra_topics)
    for placements in gallery.placements.values():
        for key in omitted.union(set(placements) - applicable_keys):
            placements.pop(key, None)
    gallery.evidence[:] = [g for g in gallery.evidence if gallery.placements[g.key]]
    visible = tuple(pair for pair in plan.graphs if gallery.placements[pair[0].artifact_id])
    return replace(plan, graphs=visible), plans, excluded, gallery


def _prepare(folder: Path, inputs: StepInputs, plan: report.ReportPlan,
             contributions: tuple[Contribution, ...], content: dict[str, object],
             *, rebuilt: bool) -> None:
    settings = content["report"]
    sizes = {name: settings[name] for name in ("preferred_page_mib", "warning_page_mib")}
    plan, plans, excluded, gallery = _selection(inputs, plan, contributions, content)
    links = plan.links if plan.links is not None else report.links_of(inputs, [])
    dependencies = {item.key: item.depends_on for item in contributions}
    (folder / PACKET_FOLDER).mkdir()
    notes = folder.parent / NOTES_FILE
    if notes.is_file():
        shutil.copyfile(notes, folder / PACKET_FOLDER / NOTES_FILE)
    entries = _write_packet(folder, links, plan)
    lineage = plan.lineage if plan.lineage is not None else []
    names = report._names_json(inputs, links, lineage, plan.data_names)
    block = f'<script type="application/json" id="{report.NAMES_ID}">{names}</script>'
    topics = _Topics(folder=folder, inputs=inputs, plan=plan, gallery=gallery, sizes=sizes,
                     links=links, assets=report.page_assets(plan.css, links, block))
    saved = topics.build(plans, dependencies, content, rebuilt=rebuilt)
    pages = []
    for item in plans:
        pages.extend(topics.pages[item.key])
        entries.extend(topics.drawings.get(item.key, []))
    library, opening = _write_library(topics, pages, links)
    entries.extend(library)
    index = EvidenceIndex(entries)
    index.verify(folder, [item.key for item in entries])
    overview = _build_overview(topics, plans, excluded, pages, index, opening)
    (folder / OVERVIEW).write_text(overview, encoding="utf-8", newline="\n")
    _verify(folder, pages, overview)
    add_note_headings(notes, topics.headings)
    if notes.is_file():
        if read_notes(notes) != inputs.run_file[report.NOTES_SECTION]:
            raise ValueError("Analyst notes changed during publication. Call run.go() again.")
        shutil.copyfile(notes, folder / PACKET_FOLDER / NOTES_FILE)
    _save_index(topics, saved, entries)


def _save_index(topics: _Topics, saved: dict[str, dict[str, object]],
                entries: list[Evidence]) -> None:
    folder = topics.folder
    owners = {}
    for key, pages in topics.pages.items():
        owners.update(dict.fromkeys((page.filename for page in pages), f"{key}.html"))
    for key, pages in topics.pages.items():
        references = set()
        for page in pages:
            html = (folder / page.filename).read_text(encoding="utf-8")
            for href in _links(html, page.filename):
                owner = owners.get(href.partition("#")[0])
                if owner and owner != f"{key}.html":
                    references.add(owner)
        saved[key]["references"] = sorted(references)
        links = topics.declared[key] + tuple(sorted(references))
        saved[key]["fingerprint"] = _fingerprint_of(replace(topics.jobs[key], links=links))
        saved[key]["hashes"] = {p.filename: _sha256_of_file(folder / p.filename) for p in pages}
    manifest = {"generation": folder.name, "run": folder.parent.name, "topics": saved,
                "evidence": [asdict(entry) for entry in entries]}
    (folder / _MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=1),
                                    encoding="utf-8", newline="\n")


def _refresh_packet(folder: Path) -> None:
    """Published pages never use the working packet. Keep unknown files intact."""
    working = folder.parent / PACKET_FOLDER
    current = folder / PACKET_FOLDER
    for source in current.rglob("*"):
        if source.is_file():
            destination = working / source.relative_to(current)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if _sha256_of_file(destination) != _sha256_of_file(source):
                shutil.copyfile(source, destination)
    for old in folder.parent.iterdir():
        manifest = _read_manifest(old)
        if old == folder or not manifest:
            continue
        entries = [Evidence(**entry) for entry in manifest["evidence"]]
        files = EvidenceIndex(entries).files([entry.key for entry in entries])
        for name in files:
            if name.startswith(f"{PACKET_FOLDER}/") and not (folder / name).exists():
                (folder.parent / name).unlink(missing_ok=True)
        shutil.rmtree(old)


def publish(run_folder: Path, inputs: StepInputs, plan: report.ReportPlan,
            contributions: tuple[Contribution, ...], content: dict[str, object],
            *, rebuilt: bool) -> Path:
    """The only switch is the overview. Record exposure first to cover interruption."""
    entry = run_folder / OVERVIEW
    folder = Path(tempfile.mkdtemp(prefix="report-", dir=run_folder))
    try:
        _prepare(folder, inputs, plan, contributions, content, rebuilt=rebuilt)
        record_exposure(run_folder, list(plan.previews), replacing=has_report(run_folder))
        (folder / OVERVIEW).replace(entry)
    except BaseException:
        # An interrupt can arrive just after the rename completed.
        if not entry.is_file() or f"{folder.name}/" not in entry.read_text(encoding="utf-8"):
            shutil.rmtree(folder)
        raise
    try:
        _refresh_packet(folder)
    except OSError as error:
        warnings.warn(f"Report published. Call run.go() again to finish cleanup. {error}",
                      stacklevel=2)
    return entry
