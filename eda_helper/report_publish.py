"""Build a Report's new generation beside the last published one and switch readers to it
only once it checks out. The publisher chooses the Topics, writes the Data packet, library and
overview, and makes the one switch; the publication record (`report_history`) builds the Topic
pages, measures them and records the generation.

The packet also says where it came from, from what prepare saved with each Clean dataset, never
from the Study's files as they are now: each Cleaning script (`_write_cleaning_scripts`), each
row's place in the Raw data (`_write_rows`), and the trace, which leads every packet file back
to the Raw data's hashes (`_write_trace`)."""

import json
import re
import shutil
import tempfile
import warnings
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from . import page as html_page
from . import report, run_file
from .guide import ANCHOR_PREFIX
from .report_figures import register_drawing
from .report_results import RUN_RECORD, claims_of, ledger_entries_of, proposals_of
from .artifacts import artifact_id_of, packet_files_of, write_artifact
from .cache import is_column_folder, read_column_index
from .clean_dataset import PART_COLUMN, open_clean_dataset, read_preparation_evidence
from .comparing import compared_with_html
from .notes import NOTES_FILE, add_note_headings, read_notes
from .intervals import confidence_of
from .lineage import read_lineage
from .paths import CLEANING_FOLDER, LINEAGE_FILE, OVERVIEW, PACKET_FOLDER, RUN_FILE
from .read import SOURCE_ROWS_FILE
from .records import CleaningScriptRecord, LineageEntry, StepInputs
from .refusals import refuse
from .report_evidence import Evidence, EvidenceIndex, artifact_evidence
from .report_exposure import has_report, prior_exposure_of, record_exposure
from .report_gallery import GraphGallery, graph_gallery
from .report_history import (METRICS_SLOT, TopicPages, comparable_baseline, generation_metrics,
                             links_in, publication_of, saved_evidence, show_metrics,
                             verify_pages, write_drawings, write_page, write_publication)
from .report_library import library_pages
from .report_overview import render_overview
from .report_pages import TopicPage, page_pattern, page_warning, render_topic
from .report_prepare import preparation_id
from .report_topics import TOPICS, Contribution, PlannedTopic, Topic, planned_topics
from .rules import sentence_of
from .run_file import hash_of_file
from .run_summary import (REQUIREMENTS_FILE, VERSIONS_FILE, requirements_text,
                          software_versions)
from .steps_explore import MODELS_PROFILE, PROFILE, SEED
from .steps_explore_model_replay import _model_rows_again_of
from .text import number_text


_LIBRARY_LINK = re.compile(rf'href="(?:{page_pattern("library")})?#([^"]+)"')


# In the Data packet: the trace, each row's place in the Raw data, and the start of a column's
# name there, before a Target's, that marks the rows its models read.
TRACE_FILE = "trace.json"
ROWS_FILE = "rows.csv"
MODELS_READ = "models_read:"
# The trace's step for what no Workflow step made: the Report's own work.
REPORT_STEP = "report"


def _run_versions(run_folder: Path, *, rebuilt: bool) -> dict[str, str]:
    """The software versions the run last ran a step on, by name: this session's, or for a
    Report `rebuilt` with no step run, those the run saved. Each Model card holds the versions
    its own model was fitted on, which an earlier sitting may have run on."""
    saved = run_folder / PACKET_FOLDER / VERSIONS_FILE
    if rebuilt and saved.is_file():
        return json.loads(saved.read_text(encoding="utf-8"))
    return dict(software_versions())


def _write_versions(packet: Path, versions: dict[str, str]) -> None:
    """Write `versions` to `packet` as data and as a requirements file."""
    (packet / VERSIONS_FILE).write_text(json.dumps(versions, ensure_ascii=False, indent=1),
                                        encoding="utf-8", newline="\n")
    (packet / REQUIREMENTS_FILE).write_text(requirements_text(versions), encoding="utf-8",
                                            newline="\n")


def _write_packet(folder: Path, links: report.ReportLinks,
                  plan: report.ReportPlan) -> list[Evidence]:
    """Only this run's results belong to the candidate, even after a scope change."""
    packet = folder / PACKET_FOLDER
    for _, chart in plan.graphs:
        register_drawing(chart, links.drawn)
    entries = []
    for artifact in links.artifacts.values():
        write_artifact(artifact, packet)
        entries.append(artifact_evidence(artifact, PACKET_FOLDER))
    tables = {request.artifact_id: (request.table,) for request, _ in plan.graphs
              if request.table}
    return entries + [replace(item, requires=tables.get(item.key, ()))
                      for item in write_drawings(packet, links)]


@dataclass(frozen=True, kw_only=True)
class _CleanOrigin:
    """What prepare saved with the Clean dataset in `folder` of where it came from: each Raw
    data source it read, in order, with its path in the Study, its rows and its files' hashes,
    and each Cleaning script as it ran. One an older version wrote lacks some of these."""

    folder: Path
    sources: list[dict[str, object]]
    scripts: list[CleaningScriptRecord]

    def holds_rows(self) -> bool:
        """Whether prepare saved each row's place in the Raw data, and its sources' sizes."""
        return bool(self.sources) and (self.folder / SOURCE_ROWS_FILE).is_file()

    def raw_files(self) -> dict[str, dict[str, object]]:
        """Each Raw data file's size and hash, by its path in the Study."""
        records = {}
        for source in self.sources:
            path = str(source["path"])
            for file in source.get("files", []):
                # A folder's files each have their own path; a CSV file or a zip is the source.
                name = path if file["name"] == file["source"] else f"{path}/{file['name']}"
                records[name] = {"bytes": file["bytes"], "sha256": file["sha256"]}
        return records

    def made_from(self) -> list[str]:
        """What prepare made it from: each Raw data file, or a source whose files have no saved
        hash, and each Cleaning script."""
        unhashed = [str(source["path"]) for source in self.sources if not source.get("files")]
        return [*self.raw_files(), *unhashed,
                *(f"{CLEANING_FOLDER}/{script.file_name}" for script in self.scripts)]


def _clean_origins_of(inputs: StepInputs, links: report.ReportLinks,
                      content: dict[str, object]) -> list[_CleanOrigin]:
    """The Clean dataset this prepare run exported, or each one another Workflow's Run file
    names, that is in the Study. An export kept from its Checkpoint no longer names its Clean
    dataset, so that one is found by the preparation history the Report links to."""
    if inputs.study_folder is None:
        return []
    names = content["inputs"]["clean_datasets"]
    if "clean_dataset_export" in inputs.earlier:
        names = [item.name for item in inputs.earlier["clean_dataset_export"].study_items]
        if not names:
            names = [folder.name for folder in inputs.study_folder.glob("clean-*")
                     if preparation_id(folder.name) in links.artifacts]
    origins = []
    for name in names:
        if not is_column_folder(inputs.study_folder / name):
            continue
        folder = inputs.study_folder / name
        scripts = []
        if (folder / LINEAGE_FILE).is_file():
            _, scripts = read_lineage(folder, allow_empty=True)
        evidence = read_preparation_evidence(folder) or {}
        origins.append(_CleanOrigin(folder=folder, sources=evidence.get("sources", []),
                                    scripts=scripts))
    return origins


def _write_origins(packet: Path, inputs: StepInputs, links: report.ReportLinks,
                   content: dict[str, object], versions: dict[str, str]) -> list[_CleanOrigin]:
    """Write to `packet` the software `versions`, and the Cleaning scripts and rows of each
    Clean dataset the run made or read; return what prepare saved with each, for the trace."""
    _write_versions(packet, versions)
    origins = _clean_origins_of(inputs, links, content)
    _write_cleaning_scripts(packet, origins)
    _write_rows(packet, inputs, origins)
    return origins


def _write_cleaning_scripts(packet: Path, origins: list[_CleanOrigin]) -> None:
    """Write each Cleaning script to `packet` as prepare ran it, in a folder for each Clean
    dataset where the run read several, whose scripts may share a name."""
    for origin in origins:
        folder = packet / CLEANING_FOLDER
        if len(origins) > 1:
            folder /= origin.folder.name
        for script in origin.scripts:
            if script.text:
                folder.mkdir(parents=True, exist_ok=True)
                (folder / script.file_name).write_bytes(script.text.encode("utf-8"))


def _write_rows(packet: Path, inputs: StepInputs, origins: list[_CleanOrigin]) -> None:
    """Write `rows.csv` to `packet`: for each row of each Clean dataset, in its order, its Raw
    data source, its number there from 0, its part of the Split and, for each Target explore
    modelled, whether its models read the row. It holds no value of the data. A Clean dataset
    with no saved row numbers, as an older version wrote, has no rows here. The dataset's name
    is a column only where the run read several. Each dataset's rows are written before the
    next's are read."""
    numbered = [origin for origin in origins if origin.holds_rows()]
    modelled = _modelled_targets(inputs, [origin.folder.name for origin in numbered])
    for position, origin in enumerate(numbered):
        rows = _row_places_of(origin, inputs, modelled)
        if len(origins) > 1:
            rows.insert(0, "clean_dataset", origin.folder.name)
        rows.to_csv(packet / ROWS_FILE, mode="a", header=position == 0, index=False,
                    encoding="utf-8", lineterminator="\n")
        del rows


def _row_places_of(origin: _CleanOrigin, inputs: StepInputs,
                   modelled: list[tuple[dict[str, object], dict[str, object]]]) -> pd.DataFrame:
    """One Clean dataset's rows of `rows.csv`, with a mark for each of the `modelled` Targets,
    False throughout for one modelled on another dataset."""
    numbers = np.load(origin.folder / SOURCE_ROWS_FILE, allow_pickle=False)
    ends = np.cumsum([source["rows"] for source in origin.sources])
    codes = np.searchsorted(ends, numbers, side="right")
    places = pd.DataFrame({
        "source": pd.Categorical.from_codes(
            codes, [str(source["path"]) for source in origin.sources]),
        "row": numbers - np.concatenate([[0], ends[:-1]])[codes],
        "part": open_clean_dataset(origin.folder, [PART_COLUMN])[PART_COLUMN]})
    for profile, setup in modelled:
        places[f"{MODELS_READ}{profile['target']}"] = (
            _rows_models_read(inputs, profile, setup)
            if profile["dataset"] == origin.folder.name else False)
    return places


def _modelled_targets(inputs: StepInputs, datasets: list[str]
                      ) -> list[tuple[dict[str, object], dict[str, object]]]:
    """The explore profile and the models step's record of each Target explore modelled on one
    of `datasets`. A time to event, whose models keep no such record, is left out."""
    if "models" not in inputs.earlier:
        return []
    data_by_id = {}
    for result in inputs.earlier.values():
        data_by_id.update({artifact.id: artifact.data for artifact in result.artifacts})
    modelled = []
    for artifact_id, profile in data_by_id.items():
        if artifact_id.startswith(f"{PROFILE}-") and profile["dataset"] in datasets:
            setup = data_by_id.get(artifact_id_of(MODELS_PROFILE, profile["target"]))
            if setup is not None:
                modelled.append((profile, setup))
    return modelled


def _rows_models_read(inputs: StepInputs, profile: dict[str, object],
                      setup: dict[str, object]) -> np.ndarray:
    """Whether one Target's models read each row of its Clean dataset: the rows made again from
    the models step's record, as the steps after it make them, and let go of but for these
    marks. A Bayesian network, which may read other rows, isn't told apart."""
    rows = _model_rows_again_of(inputs.study_folder, profile, setup, seed=SEED,
                                level=confidence_of(inputs.run_file))
    return rows.part >= 0


def _write_trace(packet: Path, inputs: StepInputs, origins: list[_CleanOrigin],
                 content: dict[str, object]) -> None:
    """Write `trace.json` to `packet`, once its other files are final: `raw_data`, each Raw data
    file's size and hash as prepare read it; `steps`, what each step was given to read, the
    steps before it, the Run file and the run's data, and what each Clean dataset or Derived
    set was made from; and `files`, each packet file's hash and the step that made it."""
    raw_data = {}
    for origin in origins:
        raw_data.update(origin.raw_files())
    steps = {}
    given = [RUN_FILE]
    if "clean_dataset_export" in inputs.earlier:
        for origin in origins:
            given += origin.made_from()
    else:
        steps = {origin.folder.name: {"reads": origin.made_from()} for origin in origins}
        for name in content["inputs"]["derived_sets"]:
            folder = inputs.study_folder / name
            if is_column_folder(folder):
                steps[name] = {"reads": [read_column_index(folder)["clean_dataset"]]}
        given += [*steps, *content["inputs"]["causal_graphs"]]
    made_by = {}
    for step, result in inputs.earlier.items():
        if step == RUN_RECORD:
            continue
        steps[step] = {"reads": list(given)}
        given.append(step)
        for artifact in result.artifacts:
            for path in packet_files_of(artifact.id, packet):
                made_by[path] = step
    steps[REPORT_STEP] = {"reads": given}
    files = {path.relative_to(packet).as_posix(): {
                 "sha256": hash_of_file(path), "step": made_by.get(path, REPORT_STEP)}
             for path in sorted(packet.rglob("*")) if path.is_file()}
    (packet / TRACE_FILE).write_text(
        json.dumps({"raw_data": raw_data, "steps": steps, "files": files},
                   ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def _write_library(topics: TopicPages, pages: list[TopicPage],
                   links: report.ReportLinks, versions: dict[str, str]
                   ) -> tuple[list[Evidence], str]:
    """Resolve guide and ledger links only once the library has its final page breaks."""
    guides = dict.fromkeys(anchor for anchor in _LIBRARY_LINK.findall(topics.plan.opening)
                           if anchor.startswith(ANCHOR_PREFIX))
    for page in pages:
        html = (topics.folder / page.filename).read_text(encoding="utf-8")
        for anchor in _LIBRARY_LINK.findall(html):
            if anchor.startswith(ANCHOR_PREFIX):
                guides[anchor] = None
    plan = topics.plan
    library, entries = library_pages(topics.inputs, links, method_entries=plan.method_entries,
                                     versions=versions,
                                     generation_html=METRICS_SLOT,
                                     rows_dropped=plan.rows_dropped, lineage=plan.lineage,
                                     guide_keys=tuple(guides), assets=topics.assets,
                                     **topics.sizes)
    destinations = {entry.key: entry.destination for entry in entries}

    def resolve(match: re.Match[str]) -> str:
        anchor = match.group(1)
        if anchor in destinations:
            return f'href="{destinations[anchor]}"'
        return match.group()

    for group in topics.pages.values():
        for position, page in enumerate(group):
            path = topics.folder / page.filename
            html = path.read_text(encoding="utf-8")
            linked = _LIBRARY_LINK.sub(resolve, html)
            if linked != html:
                linked, warning = page_warning(linked, topics.sizes["warning_page_mib"],
                                               previously_warned=page.warning)
                group[position] = replace(page, warning=warning)
                path.write_text(linked, encoding="utf-8", newline="\n")
    for page in library:
        pages.append(write_page(topics.folder, page))
    return entries, _LIBRARY_LINK.sub(resolve, plan.opening)


def _finding_sections(topics: TopicPages, entries: list[Evidence]) -> list[Evidence]:
    """Route findings after pagination. A shared page needs all evidence it links."""
    wanted = {finding.evidence for finding in topics.plan.findings}
    destinations = {entry.destination: entry.key for entry in entries}
    sections = []
    for key, pages in topics.pages.items():
        for page in pages:
            selected = [section for section in page.section_keys
                        if f"{key}#{section}" in wanted]
            if not selected:
                continue
            html = (topics.folder / page.filename).read_text(encoding="utf-8")
            requires = tuple(sorted(destinations[href] for href in links_in(html, page.filename)
                                    if href in destinations))
            sections.extend(Evidence(key=f"{key}#{section}", requires=requires,
                                     destination=f"{page.filename}#{section}")
                            for section in selected)
    return sections


def finish_overview(folder: Path, html: str, warning_page_mib: int) -> str:
    """Include the overview itself in the HTML total, even when it needs a warning."""
    # A link to a place on the overview itself, a section's #id or a Report view's ?view=,
    # stays as it is.
    html = re.sub(r'href="(?![#?])', f'href="{folder.name}/', html)
    other = sum(path.stat().st_size for path in folder.glob("*.html"))
    # Reserve a fixed number of bytes so filling in the total cannot change it.
    slot = "#" * 32
    notice = (f'<p class="notice">HTML pages total {slot} MiB. '
              'Check the file size limit before sharing the Report.</p>')
    html = html.replace("</h1>", f"</h1>{notice}", 1)
    html, _ = page_warning(html, warning_page_mib)
    total = number_text((other + len(html.encode())) / 2**20)
    return html.replace(notice, notice.replace(slot, total).ljust(len(notice)), 1)


@dataclass(frozen=True, kw_only=True)
class _Selection:
    """The Topics a Report publishes: `plan` with the inapplicable Topics' reasons and only
    the graphs placed in a published Topic, the published Topics' `plans`, the Topics the Run
    file leaves out (`excluded`), the Workflows that fill each Topic this one never does
    (`elsewhere`), the gallery of the published Topics, and how many Topics apply
    (`applicable`)."""

    plan: report.ReportPlan
    plans: tuple[PlannedTopic, ...]
    excluded: frozenset[str]
    elsewhere: dict[str, list[str]]
    gallery: GraphGallery
    applicable: int


def _build_overview(topics: TopicPages, selection: _Selection,
                    pages: list[TopicPage], index: EvidenceIndex, opening: str
                    ) -> tuple[str, dict[str, object]]:
    """The overview's HTML and the record of it a share rebuilds it from, which names every
    Topic: as published, left out, inapplicable or filled `elsewhere`."""
    plans, excluded = selection.plans, selection.excluded
    navigation = f"<p>{html_page.link_html('library.html', 'Evidence library')}</p>"
    if topics.gallery.evidence:
        section = topics.gallery.index(pages)
        gallery = Topic(key="gallery", name=section.label, question="",
                        sections=(section.key,))
        for page in render_topic(gallery, context="", sections=[section],
                                 assets=topics.assets, **topics.sizes):
            pages.append(write_page(topics.folder, page))
        navigation += f"<p>{html_page.link_html('gallery.html', 'Graph gallery')}</p>"
    exposures = prior_exposure_of(topics.inputs.study_folder, list(topics.plan.previews))
    overview_record = {
        "warning_page_mib": topics.sizes["warning_page_mib"],
        "qualifications": topics.plan.qualifications,
        "questions": {item.key: item.question for item in plans},
        "excluded": sorted(excluded),
        "inapplicable": topics.plan.inapplicable,
        "elsewhere": selection.elsewhere,
        "exposures": [asdict(exposure) for exposure in exposures],
        "declared_tests_left_out": topics.plan.declared_tests_left_out,
        "findings": [asdict(item) for item in topics.plan.findings
                     if item.topic in topics.pages]}
    html = render_overview(plans, pages=topics.pages, index=index, excluded=excluded,
                           opening=opening, assets=topics.assets,
                           inapplicable=topics.plan.inapplicable,
                           elsewhere=selection.elsewhere, findings=topics.plan.findings,
                           exposures=exposures,
                           comparisons=_compared_with_sections(topics.inputs),
                           declared_tests_left_out=topics.plan.declared_tests_left_out)
    html = html.replace("</h1>", f"</h1>{navigation}", 1)
    html = finish_overview(topics.folder, html, topics.sizes["warning_page_mib"])
    return html, overview_record


def _selection(inputs: StepInputs, plan: report.ReportPlan,
               contributions: tuple[Contribution, ...], content: dict[str, object],
               fillers: Mapping[str, Sequence[str]]) -> _Selection:
    applicable = planned_topics(contributions, inputs.earlier, run_file=content)
    chosen = content["report"]["topics"]
    excluded = frozenset(item.key for item in applicable
                         if chosen is not None and item.key not in chosen)
    reasons = dict(plan.inapplicable)
    applicable_keys = {item.key for item in applicable}
    for contribution in contributions:
        if contribution.key not in applicable_keys:
            reasons.setdefault(contribution.key, "Does not apply to these Run file settings.")
    plan = replace(plan, inapplicable=reasons)
    omitted = excluded.union(reasons)
    plans = tuple(item for item in applicable if item.key not in omitted)
    for item in plans:
        if item.missing_evidence:
            missing = ", ".join(f'"{step}"' for step in item.missing_evidence)
            refuse(sentence_of("report_publish", "missing_evidence", topic=item.key,
                               steps=missing))
    built = graph_gallery(list(plan.graphs), packet_folder=PACKET_FOLDER,
                          notes=inputs.run_file[report.NOTES_SECTION],
                          extra_topics=plan.extra_topics)
    gallery = built.for_topics({item.key for item in plans})
    visible = tuple(pair for pair in plan.graphs if gallery.placements[pair[0].artifact_id])
    contributed = {item.key for item in contributions}
    elsewhere = {key: list(fillers.get(key, ())) for key in TOPICS if key not in contributed}
    return _Selection(plan=replace(plan, graphs=visible), plans=plans, excluded=excluded,
                      elsewhere=elsewhere, gallery=gallery,
                      applicable=len(applicable_keys - reasons.keys()))


def _prepare(folder: Path, inputs: StepInputs, plan: report.ReportPlan,
             contributions: tuple[Contribution, ...], content: dict[str, object],
             *, rebuilt: bool, fillers: Mapping[str, Sequence[str]],
             versions: dict[str, str]) -> None:
    start = perf_counter()
    settings = content["report"]
    sizes = {name: settings[name] for name in ("preferred_page_mib", "warning_page_mib")}
    selection = _selection(inputs, plan, contributions, content, fillers)
    plan, plans = selection.plan, selection.plans
    links = plan.links if plan.links is not None else report.links_of(inputs, [])
    dependencies = {item.key: item.depends_on for item in contributions}
    (folder / PACKET_FOLDER).mkdir()
    origins = _write_origins(folder / PACKET_FOLDER, inputs, links, content, versions)
    notes = folder.parent / NOTES_FILE
    if notes.is_file():
        shutil.copyfile(notes, folder / PACKET_FOLDER / NOTES_FILE)
    entries = _write_packet(folder, links, plan)
    lineage = plan.lineage if plan.lineage is not None else []
    names = _names_json(inputs, links, lineage, plan.data_names)
    block = f'<script type="application/json" id="{report.NAMES_ID}">{names}</script>'
    topics = TopicPages(folder=folder, inputs=inputs, plan=plan, gallery=selection.gallery,
                        sizes=sizes, links=links,
                        assets=report.page_assets(plan.css, links, block))
    topics.build(plans, dependencies, content, rebuilt=rebuilt)
    pages = []
    for item in plans:
        pages.extend(topics.pages[item.key])
        entries.extend(topics.drawings.get(item.key, []))
    artifacts = {entry.key for entry in entries}
    library, opening = _write_library(topics, pages, links, versions)
    entries.extend(library)
    entries.extend(_finding_sections(topics, entries))
    index = EvidenceIndex(entries)
    checking = perf_counter()
    index.verify(folder, [item.key for item in entries])
    verification = perf_counter() - checking
    overview, overview_record = _build_overview(topics, selection, pages, index, opening)
    (folder / OVERVIEW).write_text(overview, encoding="utf-8", newline="\n")
    checking = perf_counter()
    verify_pages(folder, pages, overview)
    verification += perf_counter() - checking
    add_note_headings(notes, topics.headings)
    if notes.is_file():
        if read_notes(notes) != inputs.run_file[report.NOTES_SECTION]:
            refuse(sentence_of("report_publish", "notes_changed", notes=NOTES_FILE))
        shutil.copyfile(notes, folder / PACKET_FOLDER / NOTES_FILE)
    _write_trace(folder / PACKET_FOLDER, inputs, origins, content)
    metrics = generation_metrics(topics, artifacts, selection.applicable, content, rebuilt)
    metrics["verification_seconds"] = verification
    metrics["assembly_seconds"] = perf_counter() - start - verification
    metrics.update(comparable_baseline(folder, metrics))
    show_metrics(folder, metrics)
    write_publication(folder, topics=topics.records(), overview=overview_record,
                      artifact_topics=plan.artifact_topics, evidence=entries, metrics=metrics)


def _refresh_packet(folder: Path) -> None:
    """Published pages never use the working packet. Keep unknown files intact."""
    working = folder.parent / PACKET_FOLDER
    current = folder / PACKET_FOLDER
    for source in current.rglob("*"):
        if source.is_file():
            destination = working / source.relative_to(current)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if hash_of_file(destination) != hash_of_file(source):
                shutil.copyfile(source, destination)
    for old in folder.parent.iterdir():
        manifest = publication_of(old)
        if old == folder or not manifest:
            continue
        entries = saved_evidence(manifest)
        cited = EvidenceIndex(entries).files([entry.key for entry in entries])
        files = [name for name in cited if name.startswith(f"{PACKET_FOLDER}/")]
        files += [script.relative_to(old).as_posix()
                  for script in (old / PACKET_FOLDER / CLEANING_FOLDER).rglob("*.py")]
        for name in files:
            if not (folder / name).exists():
                (folder.parent / name).unlink(missing_ok=True)
        shutil.rmtree(old)


def publish(run_folder: Path, inputs: StepInputs, plan: report.ReportPlan,
            contributions: tuple[Contribution, ...], content: dict[str, object],
            *, rebuilt: bool, output: Path | None = None,
            fillers: Mapping[str, Sequence[str]] | None = None) -> Path:
    """The only switch is the overview. Record exposure first to cover interruption.
    `fillers` names the Workflows that fill each Topic, for the index's rows of the Topics
    this Workflow never fills."""
    destination = run_folder if output is None else output
    entry = destination / OVERVIEW
    folder = Path(tempfile.mkdtemp(prefix="report-", dir=destination))
    try:
        _prepare(folder, inputs, plan, contributions, content, rebuilt=rebuilt,
                 fillers={} if fillers is None else fillers,
                 versions=_run_versions(run_folder, rebuilt=rebuilt))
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


def _compared_with_sections(inputs: StepInputs) -> list[html_page.ArticleSection]:
    """The "Compared with <run>" section, where the Run file's `compare_with` names an earlier
    run, refused unless it is a finished run of the same Workflow in the Study, with the
    paired difference the runner's loader gives (`report.PAIRED_SECTION`); none where it names
    none."""
    earlier = inputs.run_file.get("compare_with")
    if earlier is None or inputs.study_folder is None:
        return []
    body = compared_with_html(inputs.study_folder, report.run_name_of(inputs), str(earlier),
                              paired_loader=inputs.run_file.get(report.PAIRED_SECTION))
    return [html_page.ArticleSection(anchor=report.COMPARED_WITH,
                                     label=f"Compared with {earlier}",
                                     finding=body)]


def _names_json(inputs: StepInputs, links: report.ReportLinks, lineage: list[LineageEntry],
                data_names: list[str]) -> str:
    """The JSON of the page's data names (every name from the person's data or Run file it
    may show) and its Predictors, for the honesty checks."""
    names = [*data_names, *links.predictors, *inputs.columns]
    objective = inputs.run_file.get("objective", {})
    for target in objective.get("targets", []):
        names += [run_file.target_name(target["target"]), *target["predictors"]]
    for values in inputs.run_file.get("inputs", {}).values():
        if isinstance(values, list):
            names += values
    for proposal in proposals_of(inputs):
        names += proposal.columns
    for entry in lineage:
        names += [entry.column, *entry.raw_columns]
    for ledger_entry in ledger_entries_of(inputs):
        names += [*ledger_entry.columns, *_listed(ledger_entry.target)]
    for claim in claims_of(inputs):
        names += _listed(claim.target)
    return html_page.json_in_script({"data_names": sorted(set(names)),
                                     "predictors": links.predictors})


def _listed(name: str | None) -> list[str]:
    """`name` as a list of one, or an empty list for None."""
    if name is None:
        return []
    return [name]
