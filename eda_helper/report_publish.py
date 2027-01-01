"""Build a Report's new generation beside the last published one and switch readers to it
only once it checks out. The publisher chooses the Topics, writes the Data packet, library and
overview, and makes the one switch; the publication record (`report_history`) builds the Topic
pages, measures them and records the generation.

The packet also says where it came from, from what prepare saved with each Clean dataset, never
from the Study's files as they are now: each Cleaning script (`_write_cleaning_scripts`), each
row's place in the Raw data (`_write_rows`), the run log, from which the Replay scripts that
make a model again are written (`replay_recipe.write_replay_scripts`), and those that predict
new rows with one (`predict_script.write_predict_scripts`), and the trace, which leads every
packet file back to the Raw data's hashes (`_write_trace`)."""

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
from .artifacts import artifact_id_of, artifact_of, packet_files_of, write_artifact
from .cache import is_column_folder, read_column_index
from .clean_dataset import (CONFIRMATION, LEFT_OUT_COLUMN, PART_COLUMN, PARTS, SPLIT_COLUMNS,
                            VALIDATION, WEIGHT_COLUMN, CleanOrigin, open_clean_dataset,
                            read_clean_origin, read_split_units)
from .comparing import compared_with_html
from .notes import NOTES_FILE, add_note_headings, read_notes
from .intervals import confidence_of
from .model_cards import CARD_PREFIX
from .paths import CLEANING_FOLDER, OVERVIEW, PACKET_FOLDER, RUN_FILE
from .predict_script import (PREDICT_FOLDER, no_script_lines, say_what_helps,
                             write_predict_scripts)
from .read import SOURCE_ROWS_FILE, sources_and_rows
from .records import LineageEntry, LogRow, StepInputs, StepResult
from .refusals import refuse
from .replay_recipe import (GUIDE_ENTRY, README_FILE, REPLAY_FOLDER, _artifact_data_of,
                            category_rows_mark_of, modelled_targets, rows_mark_of,
                            write_replay_scripts)
from .replay_script import BRANCH_BY, REPORT_PREFIX, ROWS_FILE, SPLIT_UNIT, SPLIT_UNITS
from .report_decided import NO_LOG, page_of_each_life, resolve_life_links
from .report_decided import KEY as DECIDED
from .report_evidence import Evidence, EvidenceIndex, artifact_evidence
from .report_exposure import has_report, prior_exposure_of, record_exposure
from .report_gallery import GraphGallery, graph_gallery
from .report_history import (METRICS_SLOT, TopicPages, comparable_baseline, generation_metrics,
                             links_in, publication_of, saved_evidence, show_metrics,
                             verify_pages, write_drawings, write_page, write_publication)
from .report_library import library_pages
from .report_overview import render_overview
from .report_pages import PageAssets, TopicPage, page_pattern, page_warning, render_topic
from .report_prepare import preparation_id
from .report_topics import TOPICS, Contribution, PlannedTopic, Topic, planned_topics
from .rules import sentence_of
from .run_log import read_log
from .run_log.log import write_log
from .run_log.register import write_register
from .performance_log import write_performance_log
from .run_log.trace import REPORT_STEP, write_trace
from .run_file import hash_of_file
from .run_summary import (REQUIREMENTS_FILE, VERSIONS_FILE, requirements_text,
                          software_versions)
from .steps_describe import CAPABILITY_READ_ID
from .steps_explore import CATEGORY_PROFILE, SEED
from .steps_explore_model_replay import (_model_rows_again_of, _network_curve_rows_of,
                                         is_in_category)
from .steps_explore_model_rows import _shared_scoring_rows
from .steps_explore_model_time_to_event import followed_rows_mark_of
from .steps_explore_run_log import CONFIRMED_SCORES, units_with_copies_of
from .suite_models import BAYESIAN_NETWORK_ROW
from .text import number_text


_LIBRARY_LINK = re.compile(rf'href="(?:{page_pattern("library")})?#([^"]+)"')


def _no_script_text(workflow: str) -> str:
    """What the Report of a run of `workflow` that holds no run log says of its Replay scripts.
    prepare writes none itself, so its Report names explore."""
    then = "explore" if workflow == "prepare" else workflow
    return ("A Replay script is made from the log, so none of its models has one. A new run "
            "writes a log. To get a Replay script, start a new run of prepare, and then "
            f"{then} again in a new run.")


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


def _clean_origins_of(inputs: StepInputs, links: report.ReportLinks,
                      content: dict[str, object]) -> list[CleanOrigin]:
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
        origins.append(read_clean_origin(inputs.study_folder / name))
    return origins


def _write_reproduction(packet: Path, inputs: StepInputs, plan: report.ReportPlan,
                        links: report.ReportLinks, content: dict[str, object],
                        versions: dict[str, str], log: list[LogRow] | None
                        ) -> tuple[list[CleanOrigin], report.ReportPlan, report.ReportLinks]:
    """Make the folder `packet` and write to it the software `versions`, the Cleaning scripts
    and rows of each Clean dataset the run made or read, the run's `log`, and of its models the
    Replay scripts and the scripts that predict new rows. Return what prepare saved with each
    Clean dataset, for the trace, `plan` with its opening ending in what the Report says of
    those scripts, or that the run has no log, and `links` with each model's scripts and why
    one has none."""
    packet.mkdir()
    _write_versions(packet, versions)
    origins = _clean_origins_of(inputs, links, content)
    _write_cleaning_scripts(packet, origins)
    _write_rows(packet, inputs, origins)
    if log is None:
        guide = report.guide_link(GUIDE_ENTRY, links, fallback="")
        text = f"{NO_LOG} {_no_script_text(content['workflow'])}"
        replay_html = f"<p>{html_page.escaped_text(text)} {guide}</p>"
    else:
        write_log(packet, log)
        write_register(packet, log, packet.parents[1].name)
        write_performance_log(packet, log, packet.parents[1].name)
        replay_html = write_replay_scripts(packet, log, links,
                                           workflow=content["workflow"])
        # The packet is in the Report's new folder, inside the run's.
        scripts, predict_html = write_predict_scripts(
            packet, packet.parents[1], log, _artifact_data_of(inputs), origins, links)
        links = replace(links, scripts=scripts)
        replay_html += predict_html + say_what_helps(packet, links)
    return origins, replace(plan, opening=f"{plan.opening}{replay_html}"), links


def _write_cleaning_scripts(packet: Path, origins: list[CleanOrigin]) -> None:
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


def _write_rows(packet: Path, inputs: StepInputs, origins: list[CleanOrigin]) -> None:
    """Write `rows.csv` to `packet`: for each row of each Clean dataset, in its order, its Raw
    data source, its number there from 0, its part of the Split, whether the Split left it out
    (`left_out`) and its `weight`, where the Split has them, and, for each Target explore
    modelled, whether its models read the row, whether its Bayesian network did, and the row's
    Unit by number, where a model needs it and the Unit key doesn't give it, or a describe run
    read a capability, whose interval draws whole Units. It holds no value of the data. A Clean
    dataset with no saved row numbers, as an older version wrote, has no rows here. The
    dataset's name is a column only where the run read several. Each dataset's rows are written
    before the next's are read."""
    numbered = [origin for origin in origins if origin.holds_rows()]
    modelled = modelled_targets(inputs, [origin.folder.name for origin in numbered])
    charted = inputs.earlier.get("weekly_charts", StepResult())
    reads_capability = any(artifact.id.startswith(CAPABILITY_READ_ID)
                           for artifact in charted.artifacts)
    for position, origin in enumerate(numbered):
        rows = _row_places_of(origin, inputs, modelled)
        units = read_split_units(origin.folder, len(rows)) if reads_capability else None
        if units is not None:
            rows[SPLIT_UNITS] = units
        if len(origins) > 1:
            rows.insert(0, "clean_dataset", origin.folder.name)
        rows.to_csv(packet / ROWS_FILE, mode="a", header=position == 0, index=False,
                    encoding="utf-8", lineterminator="\n")
        del rows


def _row_places_of(origin: CleanOrigin, inputs: StepInputs,
                   modelled: list[tuple[dict[str, object], dict[str, object]]]) -> pd.DataFrame:
    """One Clean dataset's rows of `rows.csv`, with a mark for each of the `modelled` Targets,
    False throughout for one modelled on another dataset."""
    places_read = np.load(origin.folder / SOURCE_ROWS_FILE, allow_pickle=False)
    codes, rows = sources_and_rows(places_read)
    columns_there = {entry["name"] for entry in read_column_index(origin.folder)["columns"]}
    split = open_clean_dataset(origin.folder, [
        name for name in SPLIT_COLUMNS
        if name in columns_there])
    places = pd.DataFrame({
        "source": pd.Categorical.from_codes(
            codes, [str(source["path"]) for source in origin.sources]),
        "row": rows,
        "part": split[PART_COLUMN]})
    for name, written_as in ((LEFT_OUT_COLUMN, "left_out"), (WEIGHT_COLUMN, "weight")):
        if name in split:
            places[written_as] = split[name]
    for profile, setup in modelled:
        marks = {rows_mark_of(profile["target"]): False}
        if setup.get("causal_graph") is not None:
            marks[rows_mark_of(profile["target"], BAYESIAN_NETWORK_ROW)] = False
        if profile["dataset"] == origin.folder.name:
            marks |= _rows_models_read(inputs, profile, setup)
        for name, read in marks.items():
            places[name] = read
        units = units_with_copies_of(inputs.study_folder, profile, setup)
        if units is not None:
            is_own = profile["dataset"] == origin.folder.name
            places[f"{SPLIT_UNIT}{profile['target']}"] = units if is_own else ""
        categories = _category_records_of(inputs, str(profile["target"]))
        if categories:
            _mark_categories(places, inputs, profile, categories,
                             is_own=profile["dataset"] == origin.folder.name)
    return places


def _category_records_of(inputs: StepInputs, target: str) -> list[dict[str, object]]:
    """The models step's record of each category's own search of `target`."""
    return [artifact.data for artifact in inputs.earlier["models"].artifacts
            if artifact.id.startswith(f"{CATEGORY_PROFILE}-")
            and artifact.data["target"] == target]


def _mark_categories(places: pd.DataFrame, inputs: StepInputs, profile: dict[str, object],
                     categories: list[dict[str, object]], *, is_own: bool) -> None:
    """Add to `places`, the rows of one Clean dataset, the number of the category search each is
    of, 0 for none, and whether that search's models read it, from the record of each of the
    `categories`. No row is of two, so one column of each serves them all. Where the dataset
    isn't the Target's own (`is_own`), no row is of any."""
    number_of_row = np.zeros(len(places), dtype=np.int64)
    is_read = np.zeros(len(places), dtype=bool)
    if is_own:
        for setup in categories:
            inside = is_in_category(inputs.study_folder, profile, setup["category"])
            number_of_row[inside] = setup["category"]["number"]
            is_read |= _rows_models_read(inputs, profile, setup)[rows_mark_of(
                str(profile["target"]))]
    places[f"{BRANCH_BY}{profile['target']}"] = number_of_row
    places[category_rows_mark_of(str(profile["target"]))] = is_read


def _rows_models_read(inputs: StepInputs, profile: dict[str, object],
                      setup: dict[str, object]) -> dict[str, np.ndarray]:
    """Whether one Target's models were fitted on each row of its Clean dataset or scored on
    it, by the mark's name in `rows.csv`: the rows made again from the models step's record, as
    the steps after it make them, and let go of but for these marks. A Bayesian network, fitted
    on the rows that hold the graph's columns, has a mark of its own. Where it was scored, every
    model was scored only on the rows they can all predict."""
    target = profile["target"]
    if profile.get("time_to_event"):
        return {rows_mark_of(target): followed_rows_mark_of(inputs.study_folder, profile)}
    level = confidence_of(inputs.run_file)
    rows = _model_rows_again_of(inputs.study_folder, profile, setup, seed=SEED, level=level)
    version = setup.get("causal_graph")
    if version is None:
        return {rows_mark_of(target): rows.part >= 0}
    graph_rows = _network_curve_rows_of(inputs.study_folder, profile, setup, version, seed=SEED,
                                        level=level)
    limited = [VALIDATION]
    confirmed = artifact_of(inputs.earlier.get("confirmation", StepResult()),
                            artifact_id_of(CONFIRMED_SCORES, target), missing_ok=True)
    # The Confirmation part is narrowed only where the network was in question there too.
    in_confirmation = np.count_nonzero(rows.part == PARTS.index(CONFIRMATION))
    if confirmed is not None and confirmed.data["rows"].iloc[0] != in_confirmation:
        limited.append(CONFIRMATION)
    for split in limited:
        shared = _shared_scoring_rows(rows, graph_rows, split)
        # With no row they can all predict, the network was skipped and the others kept theirs.
        if shared is not None:
            graph_rows = _shared_scoring_rows(graph_rows, rows, split)
            rows = shared
    return {rows_mark_of(target): rows.part >= 0,
            rows_mark_of(target, BAYESIAN_NETWORK_ROW): graph_rows.part >= 0}


def _write_trace(packet: Path, inputs: StepInputs, origins: list[CleanOrigin],
                 content: dict[str, object]) -> None:
    """Write the trace of `packet` (`run_log.trace.write_trace`), from its Clean datasets'
    `origins`, what the Run file `content` names and each step's Artifacts."""
    raw_data = {}
    for origin in origins:
        raw_data.update(origin.raw_files())
    steps = {}
    given = [RUN_FILE]
    if "clean_dataset_export" in inputs.earlier:
        for origin in origins:
            given += origin.made_from()
    else:
        steps = {origin.folder.name: {"given": origin.made_from()} for origin in origins}
        for name in content["inputs"]["derived_sets"]:
            folder = inputs.study_folder / name
            if is_column_folder(folder):
                steps[name] = {"given": [read_column_index(folder)["clean_dataset"]]}
        given += [*steps, *content["inputs"]["causal_graphs"]]
    made_by = {}
    for step, result in inputs.earlier.items():
        if step == RUN_RECORD:
            continue
        steps[step] = {"given": list(given)}
        given.append(step)
        for artifact in result.artifacts:
            for path in packet_files_of(artifact.id, packet):
                made_by[path.relative_to(packet).as_posix()] = step
    steps[REPORT_STEP] = {"given": given}
    write_trace(packet, raw_data=raw_data, steps=steps, made_by=made_by)


def _write_library(topics: TopicPages, pages: list[TopicPage],
                   links: report.ReportLinks, versions: dict[str, str]
                   ) -> tuple[list[Evidence], str]:
    """Resolve guide and ledger links, and those to a model's life, only once the library and
    the Topics have their final page breaks."""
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
    lives = page_of_each_life({item.filename: (topics.folder / item.filename).read_text(
        encoding="utf-8") for item in topics.pages.get(DECIDED, [])})

    def resolve(match: re.Match[str]) -> str:
        anchor = match.group(1)
        if anchor in destinations:
            return f'href="{destinations[anchor]}"'
        return match.group()

    for group in topics.pages.values():
        for position, page in enumerate(group):
            path = topics.folder / page.filename
            html = path.read_text(encoding="utf-8")
            linked = resolve_life_links(_LIBRARY_LINK.sub(resolve, html), page.filename, lives)
            if linked != html:
                linked, warning = page_warning(linked, topics.sizes["warning_page_mib"],
                                               previously_warned=page.warning)
                group[position] = replace(page, warning=warning)
                path.write_text(linked, encoding="utf-8", newline="\n")
    for page in library:
        page = replace(page, html=resolve_life_links(page.html, page.filename, lives))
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
    # Reserve a fixed number of bytes so filling in the total cannot change it.
    notice = (f'<p class="notice">HTML pages total {"#" * 32} MiB. '
              'Check the file size limit before sharing the Report.</p>')
    html = html.replace("</h1>", f"</h1>{notice}", 1)
    html, _ = page_warning(html, warning_page_mib)
    return with_page_total(folder, html)


_PAGE_TOTAL = re.compile(r'(<p class="notice">HTML pages total )\S+( MiB\. [^<]*</p>) *')


def with_page_total(folder: Path, overview: str) -> str:
    """The `overview` with the size of every page in `folder` and its own in its notice, in
    the bytes the notice has."""
    size = sum(path.stat().st_size for path in folder.glob("*.html")) + len(overview.encode())

    def filled(notice: re.Match[str]) -> str:
        return f"{notice[1]}{number_text(size / 2**20)}{notice[2]}".ljust(len(notice[0]))

    return _PAGE_TOTAL.sub(filled, overview, count=1)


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


def _build_overview(run: str, topics: TopicPages, selection: _Selection,
                    pages: list[TopicPage], index: EvidenceIndex, opening: str
                    ) -> tuple[str, dict[str, object]]:
    """The overview's HTML of the run named `run` and the record of it a share rebuilds it
    from, which names every Topic: as published, left out, inapplicable or filled
    `elsewhere`."""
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
    exposures = prior_exposure_of(topics.inputs.study_folder, list(topics.plan.previews),
                                  run=run)
    overview_record = {
        "warning_page_mib": topics.sizes["warning_page_mib"],
        "qualifications": topics.plan.qualifications,
        "questions": {item.key: item.question for item in plans},
        "excluded": sorted(excluded),
        "inapplicable": topics.plan.inapplicable,
        "elsewhere": selection.elsewhere,
        "exposures": [asdict(exposure) for exposure in exposures],
        "declared_tests_left_out": topics.plan.declared_tests_left_out,
        "findings_left_out": topics.plan.findings_left_out,
        "findings": [asdict(item) for item in topics.plan.findings
                     if item.topic in topics.pages]}
    html = render_overview(plans, pages=topics.pages, index=index, excluded=excluded,
                           opening=opening, assets=topics.assets,
                           inapplicable=topics.plan.inapplicable,
                           elsewhere=selection.elsewhere, findings=topics.plan.findings,
                           exposures=exposures,
                           comparisons=_compared_with_sections(topics.inputs),
                           declared_tests_left_out=topics.plan.declared_tests_left_out,
                           findings_left_out=topics.plan.findings_left_out)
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


def _links_with_log(inputs: StepInputs, plan: report.ReportPlan, content: dict[str, object],
                    log: list[LogRow] | None) -> report.ReportLinks:
    """What the Report's parts link to, with the run's Workflow and its `log`."""
    links = plan.links if plan.links is not None else report.links_of(inputs, [])
    return replace(links, workflow=content["workflow"], log=log)


def _page_assets(inputs: StepInputs, plan: report.ReportPlan, links: report.ReportLinks, *,
                 carries_notes: bool) -> PageAssets:
    """What every page of the Report shares: its styles, its Artifacts, the names its text may
    hold and, where it `carries_notes`, the run its Reader notes are kept by."""
    lineage = plan.lineage if plan.lineage is not None else []
    names = _names_json(inputs, links, lineage, plan.data_names)
    block = f'<script type="application/json" id="{report.NAMES_ID}">{names}</script>'
    return replace(report.page_assets(plan.css, links, block),
                   reader_notes_of=report.run_name_of(inputs) if carries_notes else "")


def _prepare(folder: Path, inputs: StepInputs, plan: report.ReportPlan,
             contributions: tuple[Contribution, ...], content: dict[str, object],
             *, run: str, rebuilt: bool, fillers: Mapping[str, Sequence[str]],
             versions: dict[str, str], log: list[LogRow] | None) -> report.ReportLinks:
    """Write the whole Report of the run named `run` to `folder`. Return what its parts link
    to, which say of each script the run couldn't write why."""
    start = perf_counter()
    settings = content["report"]
    sizes = {name: settings[name] for name in ("preferred_page_mib", "warning_page_mib")}
    selection = _selection(inputs, plan, contributions, content, fillers)
    plan, plans = selection.plan, selection.plans
    links = _links_with_log(inputs, plan, content, log)
    dependencies = {item.key: item.depends_on for item in contributions}
    packet = folder / PACKET_FOLDER
    origins, plan, links = _write_reproduction(packet, inputs, plan, links, content, versions,
                                               log)
    notes = folder.parent / NOTES_FILE
    if notes.is_file():
        shutil.copyfile(notes, packet / NOTES_FILE)
    entries = _write_packet(folder, links, plan)
    topics = TopicPages(folder=folder, inputs=inputs, plan=plan, gallery=selection.gallery,
                        sizes=sizes, links=links,
                        assets=_page_assets(inputs, plan, links,
                                            carries_notes=settings["reader_notes"]))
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
    overview, overview_record = _build_overview(run, topics, selection, pages, index, opening)
    (folder / OVERVIEW).write_text(overview, encoding="utf-8", newline="\n")
    checking = perf_counter()
    verify_pages(folder, pages, overview)
    verification += perf_counter() - checking
    add_note_headings(notes, topics.headings)
    if notes.is_file():
        if read_notes(notes) != inputs.run_file[report.NOTES_SECTION]:
            refuse(sentence_of("report_publish", "notes_changed", notes=NOTES_FILE))
        shutil.copyfile(notes, packet / NOTES_FILE)
    _write_trace(packet, inputs, origins, content)
    metrics = generation_metrics(topics, artifacts, selection.applicable, content, rebuilt)
    metrics["verification_seconds"] = verification
    metrics["assembly_seconds"] = perf_counter() - start - verification
    metrics.update(comparable_baseline(folder, metrics))
    show_metrics(folder, metrics)
    write_publication(folder, topics=topics.records(), overview=overview_record,
                      artifact_topics=plan.artifact_topics, evidence=entries, metrics=metrics)
    return links


def _scripts_in(old: Path) -> list[str]:
    """The README and each script of the packet of the Report's folder `old`, by its path there,
    and the file each Replay script leaves its result in. One of an earlier Report would be read
    as the new one's."""
    packet = old / PACKET_FOLDER
    files = [packet / README_FILE, *(packet / CLEANING_FOLDER).rglob("*.py"),
             *(packet / PREDICT_FOLDER).glob("*.*")]
    for path in (packet / REPLAY_FOLDER).glob("*.*"):
        files.append(path)
        if path.suffix == ".py":
            files.append(path.with_name(f"{path.stem}-result.json"))
    return [path.relative_to(old).as_posix() for path in files]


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
    _remove_stale_cards_and_cache(working, current)
    for old in folder.parent.iterdir():
        manifest = publication_of(old)
        if old == folder or not manifest:
            continue
        entries = saved_evidence(manifest)
        cited = EvidenceIndex(entries).files([entry.key for entry in entries])
        files = [name for name in cited if name.startswith(f"{PACKET_FOLDER}/")]
        for name in [*files, *_scripts_in(old)]:
            if not (folder / name).exists():
                (folder.parent / name).unlink(missing_ok=True)
        shutil.rmtree(old)


def _remove_stale_cards_and_cache(working: Path, current: Path) -> None:
    """Remove from the packet `working` each Model card that isn't in `current`, of a fit that a
    later go of the models step no longer made, and Python's own copy of each functions file a
    Replay script imported when it was run."""
    for card in (working / CARD_PREFIX).glob("*.json"):
        if not (current / CARD_PREFIX / card.name).exists():
            card.unlink()
    for scripts in (REPLAY_FOLDER, PREDICT_FOLDER):
        shutil.rmtree(working / scripts / "__pycache__", ignore_errors=True)


def publish(run_folder: Path, inputs: StepInputs, plan: report.ReportPlan,
            contributions: tuple[Contribution, ...], content: dict[str, object],
            *, rebuilt: bool, output: Path | None = None,
            fillers: Mapping[str, Sequence[str]] | None = None) -> Path:
    """The only switch is the overview. Record exposure first to cover interruption.
    `fillers` names the Workflows that fill each Topic, for the index's rows of the Topics
    this Workflow never fills. Each script the run couldn't write is printed, with why."""
    destination = run_folder if output is None else output
    entry = destination / OVERVIEW
    folder = Path(tempfile.mkdtemp(prefix=REPORT_PREFIX, dir=destination))
    try:
        links = _prepare(folder, inputs, plan, contributions, content, run=run_folder.name,
                         rebuilt=rebuilt,
                         fillers={} if fillers is None else fillers,
                         versions=_run_versions(run_folder, rebuilt=rebuilt),
                         log=read_log(run_folder / PACKET_FOLDER))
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
    for line in no_script_lines(links):
        print(line)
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
