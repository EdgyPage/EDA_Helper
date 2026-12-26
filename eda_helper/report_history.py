"""The publication record of a Report's generations: the one place it is written, read and
checked. Topic pages are built here beside the published generation, keeping each Topic whose
saved record still matches its files, and the record measures the build; the publisher
(`report_publish`) switches readers to the new generation. Published Reports are preserved as
snapshots, and compatible Checkpoints recovered without running steps."""

import hashlib
import json
import re
import shutil
import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from functools import partial
from html.parser import HTMLParser
from pathlib import Path

from . import page as html_page
from . import read, report, run_file, run_summary
from .artifacts import write_artifact
from .checkpoints import saved_result
from .notes import NOTES_FILE, NoteSection, add_note_headings, read_notes
from .paths import (OVERVIEW, PACKET_FOLDER, REBUILD_STEM, SNAPSHOTS_FOLDER, next_version_name,
                    toolbox_version)
from .records import StepInputs, StepResult
from .refusals import refuse
from .report_build import PageJob, build_batches, fingerprint_of
from .report_evidence import Evidence, EvidenceIndex, artifact_evidence
from .report_gallery import GraphGallery
from .report_pages import CITED, PageAssets, TopicPage, page_filename, render_topic
from .report_topics import TOPICS, PlannedTopic
from .rules import sentence_of
from .run_file import hash_of_file
from .text import number_text


PUBLICATION = "publication.json"
GENERATION = r"report-[a-z0-9_]{8}"
# The manifest's key for the final bytes of the library and the Data packet.
EVIDENCE_HASHES = "hashes"
# The space the Evidence library reserves for the generation's metrics, filled once measured.
METRICS_SPACE = 1024
METRICS_SLOT = "<p>Report generation</p>".ljust(METRICS_SPACE)


def _evidence_of(saved: dict[str, object]) -> Evidence:
    return Evidence(key=saved["key"], destination=saved["destination"],
                    label=saved.get("label", ""), requires=tuple(saved.get("requires", ())),
                    companions=tuple(saved.get("companions", ())))


@dataclass(frozen=True, kw_only=True)
class TopicRecord:
    """One published Topic in the manifest: its pages and drawings, the hashes that show its
    files unchanged, and the fingerprint that lets a later build keep it."""

    headings: tuple[str, ...]
    drawings: tuple[Evidence, ...]
    drawing_hashes: dict[str, str]
    references: tuple[str, ...]
    pages: tuple[TopicPage, ...]
    fingerprint: str
    hashes: dict[str, str]

    @classmethod
    def read(cls, saved: dict[str, object]) -> "TopicRecord":
        """The record of the manifest's saved form, `written`'s inverse."""
        pages = tuple(
            TopicPage(filename=page["filename"], html=page["html"],
                      section_keys=tuple(page["section_keys"]),
                      oversized_sections=tuple(page["oversized_sections"]),
                      warning=page["warning"])
            for page in saved["pages"])
        return cls(headings=tuple(saved["headings"]),
                   drawings=tuple(_evidence_of(item) for item in saved.get("drawings", ())),
                   drawing_hashes=dict(saved.get("drawing_hashes", {})),
                   references=tuple(saved.get("references", ())), pages=pages,
                   fingerprint=saved["fingerprint"], hashes=dict(saved["hashes"]))

    def written(self) -> dict[str, object]:
        """The manifest's saved form of the record."""
        return {"headings": list(self.headings),
                "drawings": [asdict(item) for item in self.drawings],
                "drawing_hashes": dict(self.drawing_hashes),
                "references": list(self.references),
                "pages": [asdict(page) for page in self.pages],
                "fingerprint": self.fingerprint, "hashes": dict(self.hashes)}


def publication_of(folder: Path, run: str | None = None) -> dict[str, object]:
    """A name alone never makes a directory safe to remove."""
    if not re.fullmatch(GENERATION, folder.name):
        return {}
    if folder.is_symlink() or folder.is_junction():
        return {}
    try:
        data = json.loads((folder / PUBLICATION).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or data.get("generation") != folder.name:
        return {}
    if run is None:
        run = folder.parent.name
    if data.get("run") != run:
        return {}
    return data


def published_folder(entry: Path) -> Path:
    """Follow only the generation selected by the published overview."""
    if entry.is_file():
        found = re.search(rf'href="({GENERATION})/', entry.read_text(encoding="utf-8"))
        if found:
            return entry.parent / found.group(1)
    return entry.parent


def _published(run_folder: Path) -> tuple[Path, dict[str, object]]:
    """The run's published generation and its record, empty before publication."""
    folder = published_folder(run_folder / OVERVIEW)
    return folder, publication_of(folder)


def report_metrics(run_folder: Path) -> dict[str, object]:
    """Return the current generation's measurements, empty before publication."""
    _, manifest = _published(run_folder)
    return manifest.get("metrics", {})


def saved_topics(manifest: dict[str, object]) -> dict[str, TopicRecord]:
    """Each Topic the manifest records, by key; none for an empty manifest."""
    return {key: TopicRecord.read(saved) for key, saved in manifest.get("topics", {}).items()}


def saved_evidence(manifest: dict[str, object]) -> list[Evidence]:
    """The Evidence the manifest records, in its order."""
    return [_evidence_of(item) for item in manifest["evidence"]]


def evidence_hashes(folder: Path) -> dict[str, str]:
    """Record the final bytes, including library metrics and Analyst notes."""
    files = [*folder.glob("library*.html"), *(folder / PACKET_FOLDER).rglob("*")]
    return {file.relative_to(folder).as_posix(): hash_of_file(file)
            for file in files if file.is_file()}


def write_publication(folder: Path, *, topics: dict[str, TopicRecord],
                      overview: dict[str, object], artifact_topics: dict[str, object],
                      evidence: list[Evidence], metrics: dict[str, object]) -> None:
    """Write the generation `folder`'s record, once its pages and packet are final."""
    manifest = {"generation": folder.name, "run": folder.parent.name,
                "topics": {key: record.written() for key, record in topics.items()},
                "overview": overview, EVIDENCE_HASHES: evidence_hashes(folder),
                "artifact_topics": artifact_topics,
                "notes": (folder / PACKET_FOLDER / NOTES_FILE).is_file(),
                "evidence": [asdict(entry) for entry in evidence], "metrics": metrics}
    (folder / PUBLICATION).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def published_generation(run_folder: Path) -> Path:
    """Locate the generation linked from the overview, ignoring unfinished candidates."""
    folder, manifest = _published(run_folder)
    if not manifest:
        refuse(sentence_of("report_history", "no_published_report"))
    return folder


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


def links_in(html: str, filename: str) -> set[str]:
    parser = _Links(filename)
    parser.feed(html)
    parser.close()
    return parser.links


# A link to a place on its own page: a section's #id, a Report view's ?view=, or both.
_ON_ITS_PAGE = re.compile(r"(?:\?view=(?P<view>[a-z]+))?(?P<section>(?:#.*)?)")


def _own_page_path_of(href: str, filename: str) -> str | None:
    """`href` as a path from `filename`'s folder, where it links to a place on `filename`
    itself; else None."""
    found = _ON_ITS_PAGE.fullmatch(href)
    if not href or found is None or found["view"] not in (None, *html_page.VIEWS):
        return None
    return f"{filename}{found['section']}"


def verify_pages(folder: Path, pages: list[TopicPage], overview: str) -> None:
    """Check even hand-built links that name no registered Citation."""
    paths = set()
    for href in links_in(overview, OVERVIEW):
        own = _own_page_path_of(href, OVERVIEW)
        if own is None:
            if not href.startswith(f"{folder.name}/"):
                raise ValueError(f"Link outside this Report {href!r}")
            own = href.removeprefix(f"{folder.name}/")
        paths.add(own)
    for page in pages:
        html = (folder / page.filename).read_text(encoding="utf-8")
        for href in links_in(html, page.filename):
            if href.partition("#")[0] == OVERVIEW:
                raise ValueError("The overview is outside the Topic folder.")
            own = _own_page_path_of(href, page.filename)
            if own is None:
                own = href
            paths.add(own)
    # The overview's packet line links the Data packet's folder, the one folder a page links.
    if f"{PACKET_FOLDER}/" in paths:
        paths.remove(f"{PACKET_FOLDER}/")
        if not (folder / PACKET_FOLDER).is_dir():
            raise ValueError(
                f"The overview links the Data packet's folder, {PACKET_FOLDER}/, but {folder} "
                "holds no such folder: publish the Report again to write it.")
    entries = [Evidence(key=path, destination=path) for path in paths]
    EvidenceIndex(entries).verify(folder, list(paths))


def drawing_files(drawings: Sequence[Evidence]) -> list[str]:
    files = EvidenceIndex(list(drawings)).files([entry.key for entry in drawings])
    if any(not name.startswith(f"{PACKET_FOLDER}/") for name in files):
        raise ValueError("A saved drawing is outside the Data packet.")
    return sorted(files)


def check_pages(folder: Path, key: str, record: TopicRecord) -> bool:
    """Whether the Topic `key`'s pages and drawings in `folder` are those `record` saved."""
    for number, page in enumerate(record.pages, start=1):
        name = page_filename(key, number)
        if page.filename != name or not (folder / name).is_file():
            return False
        if record.hashes.get(name) != hash_of_file(folder / name):
            return False
    for name in drawing_files(record.drawings):
        if not (folder / name).is_file() or (
                record.drawing_hashes.get(name) != hash_of_file(folder / name)):
            return False
    return bool(record.pages)


def verify_snapshot(folder: Path, run: str) -> None:
    """Check the staged copy against the original publication before naming it."""
    manifest = publication_of(folder, run)
    overview = (folder.parent / OVERVIEW).read_text(encoding="utf-8")
    if f'href="{folder.name}/' not in overview:
        raise ValueError("The Report changed during the copy.")
    pages = []
    for key, record in saved_topics(manifest).items():
        if not check_pages(folder, key, record):
            raise ValueError(f"Incomplete Topic {key}")
        pages.extend(record.pages)
    entries = saved_evidence(manifest)
    EvidenceIndex(entries).verify(folder, [item.key for item in entries])
    if manifest.get("notes", True) and not (folder / PACKET_FOLDER / NOTES_FILE).is_file():
        raise ValueError("Missing Analyst notes.")
    # Publication checks overview anchors before moving the entry up one level.
    shutil.copyfile(folder.parent / OVERVIEW, folder / OVERVIEW)
    verify_pages(folder, pages, overview)
    (folder / OVERVIEW).unlink()


def write_drawings(packet: Path, links: report.ReportLinks) -> list[Evidence]:
    """Write each drawing `links` holds to the Data packet `packet`, with its Evidence."""
    entries = []
    for chart in links.drawn.values():
        write_artifact(chart.artifact, packet, graph_css=chart.css)
        entries.append(artifact_evidence(chart.artifact, PACKET_FOLDER))
    return entries


def write_page(folder: Path, page: TopicPage) -> TopicPage:
    """Write `page` to `folder` and keep its index entry without the HTML."""
    (folder / page.filename).write_text(page.html, encoding="utf-8", newline="\n")
    return replace(page, html="")


class TopicPages:
    """Build each Topic's pages in a new generation, keeping the page index in memory and the
    rendered HTML on disk. A Topic whose saved record still matches its files and inputs is
    copied from the published generation instead of rendered."""

    def __init__(self, *, folder: Path, inputs: StepInputs, plan: report.ReportPlan,
                 gallery: GraphGallery, links: report.ReportLinks, assets: PageAssets,
                 sizes: dict[str, int]) -> None:
        self.folder = folder
        self.inputs = inputs
        self.plan = plan
        self.gallery = gallery
        self.links = links
        self.assets = assets
        self.sizes = sizes
        self.drawings: dict[str, list[Evidence]] = {}
        self.pages: dict[str, list[TopicPage]] = {}
        self.headings: list[str] = []
        self.jobs: dict[str, PageJob] = {}
        self.declared: dict[str, tuple[str, ...]] = {}
        self.reused: set[str] = set()

    def render(self, topic: PlannedTopic) -> str:
        links = replace(self.links, drawn={})
        sections = topic.renderer(self.inputs, links)
        assets = replace(report.page_assets(self.assets.css, links, self.assets.names),
                         reader_notes_of=self.assets.reader_notes_of)
        self.drawings[topic.key] = write_drawings(self.folder / PACKET_FOLDER, links)
        if not sections:
            raise ValueError(f"Missing required page for Topic {topic.key}")
        note_ids = [NoteSection(topic=topic.key, section=s.key).note_id() for s in sections]
        self.headings.extend(note_ids)
        notes_path = self.folder / PACKET_FOLDER / NOTES_FILE
        add_note_headings(notes_path, note_ids)
        notes = read_notes(notes_path)
        annotated = [replace(section, note_id=note_id, note=notes.get(note_id))
                     for section, note_id in zip(sections, note_ids, strict=True)]
        annotated.extend(self.gallery.sections.get(topic.key, []))
        definition = replace(TOPICS[topic.key], question=topic.question)
        pages = render_topic(definition, context=self.plan.context, sections=annotated,
                             assets=assets, **self.sizes)
        self.pages[topic.key] = [replace(pages[0], html="")]
        for page in pages[1:]:
            self.pages[topic.key].append(write_page(self.folder, page))
        return pages[0].html

    def reuse(self, key: str, old: Path, record: TopicRecord) -> None:
        self.reused.add(key)
        self.pages[key] = []
        for page in record.pages:
            shutil.copyfile(old / page.filename, self.folder / page.filename)
            self.pages[key].append(page)
        self.headings.extend(record.headings)
        self.drawings[key] = list(record.drawings)
        for name in drawing_files(record.drawings):
            target = self.folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(old / name, target)

    def _hash_inputs(self, content: dict[str, object]) -> str:
        # Selection changes which pages exist, not the findings on a retained page.
        sections = dict(content, report=self.sizes)
        digest = hashlib.sha256(run_file.hash_of(sections).encode())
        digest.update(self.assets.names.encode())
        digest.update(self.assets.reader_notes_of.encode())
        digest.update(json.dumps(self.assets.css).encode())
        for path in sorted((self.folder / PACKET_FOLDER).rglob("*")):
            if path.is_file() and path.name != NOTES_FILE:
                digest.update(path.relative_to(self.folder).as_posix().encode())
                digest.update(hash_of_file(path).encode())
        return digest.hexdigest()

    def build(self, plans: tuple[PlannedTopic, ...], dependencies: dict[str, tuple[str, ...]],
              content: dict[str, object], *, rebuilt: bool) -> None:
        old, manifest = _published(self.folder.parent) if rebuilt else (None, {})
        saved = saved_topics(manifest)
        notes = self.inputs.run_file[report.NOTES_SECTION]
        previous = {}
        shared = self._hash_inputs(content)
        for topic in plans:
            key = topic.key
            filename = f"{key}.html"
            record = saved.get(key)
            if record is not None and check_pages(old, key, record):
                previous[filename] = record.fingerprint
            links = tuple(f"{other}.html" for other in dependencies[key])
            self.declared[key] = links
            if record is not None:
                links += record.references
            annotations = {name: note for name, note in notes.items()
                           if name.startswith(f"{key}.")}
            for graph, placements in self.gallery.placements.items():
                if key in placements:
                    annotations[graph] = notes.get(graph)
            fields = (shared, toolbox_version(), self.plan.context, topic.question,
                      json.dumps(annotations, ensure_ascii=False, sort_keys=True))
            visible = sum(len(value.encode()) for value in fields)
            visible += sum(len(s.finding.encode()) for s in self.gallery.sections.get(key, []))
            estimate = max(self.sizes["preferred_page_mib"] * 2**20, visible)
            if filename in previous:
                width = sum((old / page.filename).stat().st_size for page in record.pages)
                estimate = max(estimate, width)
            render = partial(self.render, topic)
            self.jobs[key] = PageJob(filename=filename, inputs=fields, links=links,
                                     estimated_bytes=estimate, render=render)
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
            del item, batch

    def records(self) -> dict[str, TopicRecord]:
        """Each built Topic's record, once its pages are final."""
        folder = self.folder
        owners = {}
        for key, pages in self.pages.items():
            owners.update(dict.fromkeys((page.filename for page in pages), f"{key}.html"))
        records = {}
        for key, pages in self.pages.items():
            references = set()
            for page in pages:
                html = (folder / page.filename).read_text(encoding="utf-8")
                for href in links_in(html, page.filename):
                    owner = owners.get(href.partition("#")[0])
                    if owner and owner != f"{key}.html":
                        references.add(owner)
            links = self.declared[key] + tuple(sorted(references))
            drawings = self.drawings.get(key, [])
            records[key] = TopicRecord(
                headings=tuple(h for h in self.headings if h.startswith(f"{key}.")),
                drawings=tuple(drawings),
                drawing_hashes={name: hash_of_file(folder / name)
                                for name in drawing_files(drawings)},
                references=tuple(sorted(references)), pages=tuple(pages),
                fingerprint=fingerprint_of(replace(self.jobs[key], links=links)),
                hashes={page.filename: hash_of_file(folder / page.filename) for page in pages})
        return records


def generation_metrics(topics: TopicPages, artifacts: set[str], applicable: int,
                       content: dict[str, object], rebuilt: bool) -> dict[str, object]:
    """The generation's sizes and counts, for its record; the caller adds its times."""
    folder = topics.folder
    links = topics.links
    packet = folder / PACKET_FOLDER
    sizes = [path.stat().st_size for path in folder.glob("*.html")]
    shared = set()
    seen = set()
    for key, pages in topics.pages.items():
        used = {graph for graph, places in topics.gallery.placements.items() if key in places}
        for page in pages:
            html = (folder / page.filename).read_text(encoding="utf-8")
            used.update(CITED.findall(html))
        shared.update(seen & used)
        seen.update(used)
    rows = columns = 0
    summary = links.artifacts.get(run_summary.ARTIFACT_ID)
    if summary is not None and len(summary.data):
        rows = int(summary.data["rows"].max())
        columns = int(summary.data["columns"].max())
    return {"applicable_topics": applicable,
            "generated_topics": len(topics.pages), "topic_keys": sorted(topics.pages),
            "graph_keys": sorted(links.drawn), "retained": sorted(topics.reused),
            "rebuilt_topics": len(topics.pages) - len(topics.reused),
            "pages": len(sizes), "unique_artifacts": len(artifacts),
            "reused_artifacts": len(shared & artifacts),
            "html_bytes": sum(sizes), "largest_page_bytes": max(sizes),
            "packet_bytes": sum(p.stat().st_size for p in packet.rglob("*") if p.is_file()),
            "graph_seconds": topics.plan.graph_seconds, "generation_ratio": None,
            "incremental": rebuilt,
            "workload": run_summary.workload_key(content, rows, columns)}


def _generation_cost(metrics: dict[str, object]) -> float | None:
    if metrics.get("graph_seconds") is None:
        return None
    return sum(metrics[key] for key in ("graph_seconds", "assembly_seconds",
                                        "verification_seconds"))


def comparable_baseline(folder: Path, metrics: dict[str, object]) -> dict[str, object]:
    """The newest published generation of the study with matching settings and counts, as
    the record's `generation_ratio`, `baseline`, `baseline_generation` and `baseline_seconds`;
    empty when none has a time to compare."""
    current = _generation_cost(metrics)
    if current is None:
        return {}
    study = folder.parent.parent
    for candidate in reversed(run_file.runs_of(study)):
        run = study / candidate.folder_name
        generation, manifest = _published(run)
        baseline = manifest.get("metrics", {})
        if not all(metrics[key] == baseline.get(key) for key in (
                "workload", "topic_keys", "graph_keys", "retained", "unique_artifacts",
                "incremental")):
            continue
        seconds = _generation_cost(baseline)
        if seconds:
            return {"generation_ratio": current / seconds, "baseline": run.name,
                    "baseline_generation": generation.name, "baseline_seconds": seconds}
    return {}


def _comparison_text(metrics: dict[str, object]) -> str:
    if metrics.get("baseline") is None:
        return "No comparable generation time is available."
    return (f"Generation took {number_text(metrics['generation_ratio'])}× the time of "
            f"{metrics['baseline']} ({metrics['baseline_generation']}, "
            f"{number_text(metrics['baseline_seconds'])} seconds) "
            "with matching settings and counts.")


def show_metrics(folder: Path, metrics: dict[str, object]) -> None:
    """Fill the space reserved before pagination without changing any page size."""
    comparison = _comparison_text(metrics)
    labels = ("Applicable Topics", "Generated Topics", "Rebuilt Topics", "Pages",
              "Unique Artifacts", "Reused Artifacts", "HTML bytes", "Largest page bytes",
              "Packet bytes", "Graph seconds", "Assembly seconds", "Verification seconds")
    lines = []
    for label in labels:
        value = metrics[label.lower().replace(" ", "_")]
        lines.append(f"{label} {number_text(value) if value is not None else 'unmeasured'}")
    text = (f"{'. '.join(lines)}. Rebuilt Topics include every Topic written from scratch, "
            "including all Topics on first publication. Graph time covers requested drawings. "
            f"Assembly covers page and packet preparation. {comparison}")
    body = f'<p class="generation-metrics">{html_page.escaped_text(text)}</p>'
    for path in folder.glob("library*.html"):
        html = path.read_text(encoding="utf-8")
        if METRICS_SLOT in html:
            padding = " " * (METRICS_SPACE - len(body.encode()))
            path.write_text(html.replace(METRICS_SLOT, body + padding, 1), encoding="utf-8",
                            newline="\n")
            return
    raise ValueError("The Evidence library has no space for the Run summary.")


def snapshot(run_folder: Path, name: str) -> Path:
    """Copy only the generation linked from the published overview, including its packet."""
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]*", name):
        refuse(sentence_of("report_history", "snapshot_name", name=name))
    if name.endswith(" "):
        refuse(sentence_of("report_history", "trailing_space", name=name))
    generation = published_generation(run_folder)
    parent = run_folder / SNAPSHOTS_FOLDER
    parent.mkdir(exist_ok=True)
    destination = parent / name
    if destination.exists():
        refuse(sentence_of("report_history", "snapshot_exists", name=name))
    with tempfile.TemporaryDirectory(dir=parent) as temporary:
        candidate = Path(temporary) / name
        try:
            copy_publication(generation, candidate)
        except (OSError, ValueError, KeyError, TypeError):
            refuse(sentence_of("report_history", "incomplete_copy"))
        candidate.rename(destination)
    return destination / OVERVIEW


def copy_publication(generation: Path, candidate: Path) -> Path:
    """Copy the published `generation` and its overview to the new folder `candidate`, check
    the copy against the publication's record, and return the copied generation."""
    candidate.mkdir()
    shutil.copyfile(generation.parent / OVERVIEW, candidate / OVERVIEW)
    copied = candidate / generation.name
    shutil.copytree(generation, copied)
    verify_snapshot(copied, generation.parent.name)
    return copied


def saved_results(run_folder: Path, fingerprints: dict[str, str]) -> dict[str, StepResult]:
    """Require every current step's completed Checkpoint before creating a new Report."""
    results = {}
    for step, fingerprint in fingerprints.items():
        try:
            result = saved_result(run_folder, step, fingerprint)
        except (OSError, ValueError, KeyError, TypeError, EOFError):
            result = None
        if result is None:
            refuse(sentence_of("report_history", "missing_saved_evidence", step=step))
        results[step] = result
    return results


@contextmanager
def rebuild_folder(run_folder: Path) -> Iterator[Path]:
    """Keep changes to notes and the working packet inside a new, numbered folder."""
    folder = run_folder / next_version_name(run_folder, REBUILD_STEM)
    folder.mkdir()
    try:
        notes = run_folder / NOTES_FILE
        if notes.is_file():
            shutil.copyfile(notes, folder / NOTES_FILE)
        yield folder
    except BaseException:
        shutil.rmtree(folder)
        raise
