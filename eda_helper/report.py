"""The Report's shell: the article layout every Workflow's Report is built in, from
the steps' results and their Artifacts only. It computes nothing beyond counting what the
results hold; the one script is the Citation chips' preview.

A Workflow's Report function (`report_prepare.py` and the other three) builds its own
sections from these parts and hands them to `report_page`, which writes the whole page:

- **The header** names the Raw data or Clean datasets the run read, and warns when the page
  is over 10 MB.
- **Summary**, first: the Objective's question and every claim, each with its badge
  (primary, exploratory, or "Checked on Confirmation" for an exploratory claim checked on the
  Confirmation part), its n, its effect in business units then standardized, each assumption
  checked and whether it held, its Citation chips and its Statistics guide links
  (`claim_html`). A claim where no test's assumptions hold is shown greyed with its reason,
  never dropped. Open Proposals are counted. A one-sided interval, a declared hypothesis's,
  is written as its one bound and the direction its open end shows (`one_sided_text`), never
  with an endless end.
- **The Workflow's own sections**, in its order: one per topic, and one per Target with an
  index (`target_sections`). Each claim is repeated in the section whose evidence it rests
  on; each Proposal shows inline, read-only, with its evidence, id and Decision, an open one
  flagged (`proposal_html`); "How this was computed" is collapsed (`how_computed`); a graph is
  a figure (`add_figure`) and a table an Artifact table (`artifact_table_html`); a model on
  a mix of transformed and untransformed Predictors says which is which and why
  (`model_predictors_html`); a calendar effect the data can't explain is named plainly
  (`calendar_effect_sentence`).
- **Graphs you asked for**, where the Run file's `graphs` asks for any: each Graph request's
  graph, in the order written, drawn from the columns it names of the first Clean dataset
  the Run file names and the Derived sets the run read, on the Training or Validation rows
  it names (never the Confirmation part's), or from the run table it names, each a figure
  whose Source line names the request (`graph_menu`). A request asking for the same graph as
  an earlier one is drawn once; past the first `run_file.MOST_GRAPHS` the rest are listed by
  id, not drawn. The Workflow's own graphs are always shown; the requested ones are shown
  until the page would pass `REQUESTS_PAGE_BYTES`, and each after that is its title, Source
  line and a link to its SVG in the Data packet, which holds every requested graph. A request
  that can't be drawn, such as one from a run table no step wrote, is listed under
  `NOT_DRAWN_HEADING` with why, and the rest of the page stands, so fixing it in the Run file
  rebuilds the Report with no step run (`go()` checks each request against the data before
  any step runs, so few reach here).
- **Compared with <run>**, where the Run file's `compare_with` names an earlier finished run
  of the same Workflow: what differs in the two Run files, each shared Target's model scores
  side by side and each step's seconds, read from the two runs' folders
  (`comparing.compared_with_html`, which refuses any other `compare_with`).
- **Each Predictor's Lineage**, collapsed, which every Predictor link opens.
- **What the run read, dropped and decided**, always shown: the inputs, rows dropped at each
  step and why, every Decision (and how many were accepted in bulk), every sample with its
  size and seed, and how many times the Confirmation part was opened.
- **Run summary**: each piece of each step, as the runner measured it (its sitting, its start
  and end in UTC, its seconds, memory peak, rows by columns, stated cost and count of work),
  every line in a collapsed table, and the Toolbox's, Python's and each library's version.
- **The appendices**: the Test ledger, every test the run made, shown or not, a one-sided
  test's row naming its direction, with each Run plan warning's reason; and the Methods
  appendix, collapsed, the Statistics guide's entry for every method and idea the page links,
  copied from the guide so it matches the version that ran.

**Analyst notes**, the person's own words from the run's `notes.md` (`notes.py`), which the
runner hands the page under `NOTES_SECTION`: each shows under its section, or under the
requested graph whose id its heading names, styled and labelled as the person's, never a claim
or a Citation; a note under an id that is not on the page is left out. Each section, and each
requested graph, with no note shows a muted placeholder where its note would go, naming its id
and `notes.md`; printing leaves the placeholders out, not the notes. `section_ids_of` reads a
page's section ids back, for the runner to give `notes.md` a heading for each.

Every text from the person's data or Run file is escaped (`page.escaped_text`). The page lists
its data names and Predictors in a JSON block, `report-names`, for the honesty checks a test
runs on it (`tests/toolbox/report_checks.py`), which this module's HTML is written for: see
that module for the classes each check reads.
"""

from __future__ import annotations

import html
import json
import re
from collections import Counter
from dataclasses import dataclass, field, replace
from itertools import chain
from time import perf_counter

import numpy as np
import pandas as pd

from . import page
from .artifacts import CHECK_METHOD, packet_path_of
from .cache import read_column_index
from .charts_distributions import Chart, DrawnFor
from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, eligible_part_rows, open_clean_dataset
from .comparing import compared_with_html
from .effect_sizes import TWO_SIDED, bound_text, direction_of
from .graph_menu import (
    REQUEST_ID_TABLE_PREFIX,
    columns_of,
    datasets_requests_read,
    graph_chart,
    guide_entry_of,
    request_of,
)
from .guide import ANCHOR_PREFIX, PAGE, anchor_of, entries_of
from .intervals import confidence_of
from .lineage import decision_in, lineage_of, read_lineage
from .notes import NOTES_FILE as NOTES_FILE
from .notes import note_html
from .paths import PACKET_FOLDER
from .records import GRAPH_REQUEST, ArtifactData, Claim, Decision, GraphRequest, LedgerEntry
from .records import LineageEntry, Proposal, StepInputs, StepResult
from .records import ExposureScope
from .report_overview import Finding
from .report_pages import CITED, PageAssets
from .refusals import Refused, refuse
from .run_file import (LATER_KEYS, MODEL_GRAPH_KIND, MOST_GRAPHS, eda_only, target_name,
                       target_units_of)
from .run_summary import ARTIFACT_ID as RUN_SUMMARY_ID
from .rules import sentence_of
from .run_summary import SEARCH_COST_ID, search_cost_warning
from .run_summary import operations_text, sizes_named, software_versions
from .suite_tests import STANDARD_TESTS, TESTS, ledger_id_of, ledger_note_of
from .text import duration_text, number_text, p_value_text
from .wording import count_of, joined_as_list, level_words, sample_size_text

# What the runner names, which run.py imports from here: its own record among the results,
# and that record's Artifact of each opening of the Confirmation part; its other Artifact is
# the Run summary (`run_summary.ARTIFACT_ID`). The Data packet's folder beside the Report is
# `paths.PACKET_FOLDER`.
RUN_RECORD = "run_record"
OPENINGS_ID = "table:confirmation-openings"
# What the id of a Proposal of prepare's transform step starts with: a Lineage entry whose
# Decision is on one says its column was transformed (an entry the export step made, of the
# new column), or left as it was (the transform step's own, of the column offered one).
TRANSFORM_PROPOSAL_PREFIX = "transform:"
# A Report over this many bytes warns in its own header.
WARN_BYTES = 10 * 1024 * 1024
MEBIBYTE = 1024 * 1024
# The most bytes a page reaches with its requested graphs shown: past it, each later one shows
# as its title, Source line and a link to its SVG in the Data packet.
REQUESTS_PAGE_BYTES = 5 * MEBIBYTE
# The seed of whatever a requested graph samples, such as a hexbin's dots, so a Report built
# again draws the same.
REQUEST_SEED = 0
# The words before the list of Graph requests the Report couldn't draw, each with why.
NOT_DRAWN_HEADING = "Not drawn, and why"
# The id of the JSON block listing the page's data names and Predictors.
NAMES_ID = "report-names"
# The Test ledger's methods that record a data Decision, not a test: no guide entry.
DATA_CHECKS = (CHECK_METHOD,)
# The guide entry of each family's adjustment of its p-values.
# Each kind of input a Run file names, and how the Report names it.
INPUT_WORDS = {"clean_datasets": "Clean datasets", "raw_data_sources": "Raw data",
               "batch_folders": "Batch folders", "derived_sets": "Derived sets",
               "causal_graphs": "Causal graphs"}
# The inputs that are data, which a graph's Source line names, in the order it names them.
DATA_INPUTS = ("clean_datasets", "derived_sets", "raw_data_sources", "batch_folders")
# The section of the Run file the runner adds for the Report: the run's folder name, which
# each graph's Source line names.
RUN_FOLDER_SECTION = "run_folder"
# The section of the Run file the runner adds for the Report: the Analyst notes of the run's
# notes.md, each its text by the id of the section or Graph request it is written under.
NOTES_SECTION = "analyst_notes"
# The runner supplies the saved fitting evidence for one requested curve at a time.
MODEL_CURVE_SECTION = "load_model_curve"
# The runner supplies each shared Target's paired difference, where `compare_with` names an
# earlier run (`comparing.PairedLoader`).
PAIRED_SECTION = "load_paired_targets"
# The id of the element holding every section, for a link to the notes: report.html#notes.
NOTES_ANCHOR = "notes"
# Each section's id, as the contents rail `page.article` writes links it.
CONTENTS_RAIL = re.compile(r'<nav class="contents".*?</nav>', re.DOTALL)
RAIL_LINK = re.compile(r'href="#([^"]+)"')
# Each section the shell writes, by its anchor and heading.
SUMMARY = ("summary", "Summary")
LINEAGE = ("lineage", "Each Predictor's Lineage")
# The section of the graphs the Run file's Graph requests ask for, by its anchor and heading.
REQUESTED = ("graphs-you-asked-for", "Graphs you asked for")
# What stands in the requested graphs' section until the rest of the page is measured, so the
# section shows as many graphs as fit under REQUESTS_PAGE_BYTES.
REQUESTED_PLACEHOLDER = "<!--graphs you asked for-->"
# The anchor of the section comparing this run with the earlier run its Run file names.
COMPARED_WITH = "compared-with"
WHAT_IT_READ = ("what-it-read", "What the run read, dropped and decided")
# The Run summary's section keeps its anchor from before it was named so: links and tests
# that read the section by it still find it.
RUN_SUMMARY = ("run-times-and-versions", "Run summary")
TEST_LEDGER = ("test-ledger", "Test ledger")
TEST_TITLES = {row.name: row.title for row in [*TESTS, *STANDARD_TESTS]}
METHODS = ("methods", "Methods: the Statistics guide's entries")
HOW_COMPUTED = "How this was computed"
# A guide entry's heading on the guide's page, after its anchor.
GUIDE_HEADING = re.compile(rf'<section id="{ANCHOR_PREFIX}([^"]+)"><h2>(.*?)</h2>')
GUIDE_LINK = re.compile(rf'href="#{ANCHOR_PREFIX}([^"]+)"')
# A character an anchor can't hold as it is: anything but a letter, a digit or "-".
NOT_IN_AN_ANCHOR = re.compile(r"[^A-Za-z0-9-]")

# The Report's own CSS, after the page module's: claims and their badges, Proposals, notices,
# the Test ledger, the Methods appendix, and the Analyst notes with their placeholders, which
# show on screen and never in print.
REPORT_CSS = """\
.claim{margin:10px 0;padding:8px 12px;background:var(--surface);\
border:1px solid var(--rule-faint);border-radius:8px}
.claim p,.proposal p{margin:4px 0}
.claim.greyed{background:var(--greyed-fill);color:var(--text-muted)}
.badge{display:inline-block;margin-right:6px;padding:0 8px;font-size:12px;\
border-radius:10px;color:var(--text)}
.badge.primary{background:var(--primary-fill)}
.badge.exploratory{background:var(--exploratory-fill)}
.badge.checked{background:var(--exploratory-fill);border:1px solid var(--proposal-edge)}
.claim-numbers,.assumptions,.claim-links,.greyed-reason{font-size:13px}
.proposal{margin:10px 0;padding:8px 12px;background:var(--surface);\
border-left:4px solid var(--proposal-edge)}
.proposal.open{border-left-color:var(--open-edge)}
.open-flag{font-weight:600}
.notice{margin:8px 0;padding:6px 10px;background:var(--surface);\
border:1px solid var(--open-edge);border-radius:6px}
.table-scroll{overflow-x:auto;margin:8px 0}
.ledger td{vertical-align:top}
.figure-source{display:block}
ol.lineage{margin:6px 0;padding-left:22px}
#methods section h2{font-size:16px;margin-top:20px}
.analyst-note{margin:10px 0;padding:6px 12px;border-left:4px dashed var(--open-edge)}
.analyst-note p{margin:4px 0}
.note-label{font-size:12px;font-weight:600;color:var(--text-muted)}
.note-text{white-space:pre-wrap;font-style:italic}
.note-slot{margin:10px 0;padding:6px 12px;font-size:13px;color:var(--text-muted);\
border-left:4px dashed var(--rule-faint)}
.note-slot p{margin:4px 0}
@media print{.note-slot{display:none}}"""


@dataclass(frozen=True, kw_only=True)
class ReportLinks:
    """What a Report's parts link to, gathered once from the run's results: each Artifact a
    Citation chip may open, by its id; the Predictors, each with its Lineage on the page;
    each step's title, by its function's name; and each Statistics guide entry's title, by
    its name. What every graph's Source line and axes say comes with them: the run's folder
    name, `run`; the data it read, `datasets`, by name; each Target's units the Objective
    names, by its column; and the step that made each Artifact, by its id, `made_by`. The
    run's confidence level, `level`, is the one every interval the page names is at.
    `ledger` finds a Claim's test by ID, `ledger_anchors` links each ID to its page anchor,
    `ledger_row_ids` lists the anchors in row order, and `adjustment_counts` gives the
    size of each test's adjustment family."""

    artifacts: dict[str, ArtifactData]
    predictors: list[str]
    step_titles: dict[str, str]
    guide_titles: dict[str, str]
    run: str
    datasets: list[str]
    units: dict[str, str]
    made_by: dict[str, str]
    level: float
    ledger: dict[str, LedgerEntry] = field(default_factory=dict)
    ledger_anchors: dict[str, str] = field(default_factory=dict)
    ledger_row_ids: list[str] = field(default_factory=list)
    adjustment_counts: dict[str, int] = field(default_factory=dict)
    # Each graph the Report's parts drew, by its id, kept as `add_figure` shows it, for
    # `report_page` to hand the runner, which writes each into the Data packet.
    drawn: dict[str, Chart] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class ReportPlan:
    """A Workflow's opening findings, evidence and held-out results made available.

    Supply drawings alongside their requests for the gallery. Use links for other
    drawings and to share the Workflow's Predictor names with the Evidence library.
    Keep material qualifications in plain text for selective sharing. Record the
    Topics represented together in a single Artifact in artifact_topics.
    """

    context: str
    opening: str = ""
    css: list[str] = field(default_factory=list)
    data_names: list[str] = field(default_factory=list)
    findings: tuple[Finding, ...] = ()
    previews: tuple[ExposureScope, ...] = ()
    inapplicable: dict[str, str] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)
    links: ReportLinks | None = None
    graphs: tuple[tuple[GraphRequest, Chart], ...] = ()
    graph_seconds: float | None = None
    extra_topics: dict[str, tuple[str, ...]] = field(default_factory=dict)
    method_entries: dict[str, str] = field(default_factory=dict)
    rows_dropped: list[tuple[str, int, int, str]] = field(default_factory=list)
    lineage: list[LineageEntry] | None = None
    qualifications: tuple[str, ...] = ()
    artifact_topics: dict[str, tuple[str, ...]] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class ReportPage:
    """What a Workflow's Report function returns: the page's HTML, `text`, and each graph
    it drew from the steps' Artifacts, `charts`, which the runner writes into the Data packet
    beside it (`artifacts.write_artifact`), so every file a figure links is there."""

    text: str
    charts: list[Chart]


# The confidence level of a Report not handed the Objective (a prepare run's), whose page
# names no interval of its own: the Run file's default.
DEFAULT_LEVEL = LATER_KEYS["section_keys"]["objective"]["confidence"]


def exposure_scopes(inputs: StepInputs, datasets: dict[str, list[str | None]]
                    ) -> tuple[ExposureScope, ...]:
    """Share each Split across its Targets. A Unit can span rows, so it cannot
    establish row identity across versions of a Clean dataset."""
    if inputs.study_folder is None:
        return ()
    scopes = []
    for dataset, targets in datasets.items():
        folder = inputs.study_folder / dataset
        split = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
        lineage, _ = read_lineage(folder, allow_empty=True)
        for target in dict.fromkeys(targets):
            scopes.append(ExposureScope(dataset=dataset, target=target, columns=split,
                                        lineage=lineage, row_ids=None))
    return tuple(scopes)


def links_of(inputs: StepInputs, predictors: list[str]) -> ReportLinks:
    """What the Report's parts link to, from `inputs`, as a Report function is given them:
    every Artifact of every result, the runner's record included; `predictors`, each of which
    the page gives a Lineage; the step titles the runner's record holds; and the titles of
    the Statistics guide's entries; what each graph's Source line names (`drawn_from`); and
    the run's confidence level, where the Objective is handed over."""
    artifacts = {}
    made_by = {}
    for step, result in inputs.earlier.items():
        for artifact in result.artifacts:
            artifacts[artifact.id] = artifact
            made_by[artifact.id] = step
    step_titles = {}
    if RUN_SUMMARY_ID in artifacts:
        lines = artifacts[RUN_SUMMARY_ID].data
        step_titles = dict(zip(lines["step"], lines["title"], strict=True))
    shown = PAGE.read_text(encoding="utf-8")
    guide_titles = dict(GUIDE_HEADING.findall(shown))
    units = {}
    level = DEFAULT_LEVEL
    if "objective" in inputs.run_file:
        units = target_units_of(inputs.run_file["objective"])
        level = confidence_of(inputs.run_file)
    ledger, anchors, row_ids, adjustment_counts = _ledger_links_of(inputs)
    return ReportLinks(artifacts=artifacts, predictors=list(predictors),
                       step_titles=step_titles, guide_titles=guide_titles,
                       run=run_name_of(inputs), datasets=_datasets_read(inputs), units=units,
                       made_by=made_by, level=level, ledger=ledger, ledger_anchors=anchors,
                       ledger_row_ids=row_ids, adjustment_counts=adjustment_counts)


def run_name_of(inputs: StepInputs) -> str:
    """The run's folder name, as a graph's Source line names the run, from the sections the
    runner hands the Report (`RUN_FOLDER_SECTION`); "this run" where it hands none."""
    return str(inputs.run_file.get(RUN_FOLDER_SECTION, "this run"))


def _datasets_read(inputs: StepInputs) -> list[str]:
    """The data the run read, each by the name its Run file gives: its Clean datasets, Derived
    sets, Raw data and Batch folders."""
    named = inputs.run_file.get("inputs", {})
    datasets = []
    for key in DATA_INPUTS:
        datasets += [str(name) for name in named.get(key, [])]
    return datasets


def drawn_from(links: ReportLinks, source_id: str, *,
               ledger_ids: list[str] | None = None) -> DrawnFor:
    """What a graph drawn from the step Artifact `source_id` is drawn for: this run, the data
    it read, its Targets' units, the step that made `source_id` and the run's confidence
    level. An id no step made is a
    ValueError, a bug in the Report that asked. `ledger_ids` names the tests whose claims
    are drawn, where the figure has any."""
    if source_id not in links.made_by:
        raise ValueError(f"No step made the Artifact {source_id}, so no Source line can name "
                         "the step a graph of it was drawn by.")
    return DrawnFor(run=links.run, datasets=links.datasets, made_by=links.made_by[source_id],
                    units=links.units, level=links.level,
                    tests=_source_tests_of(links, ledger_ids or []))


def _source_tests_of(links: ReportLinks, ledger_ids: list[str]) -> tuple[tuple[str, str], ...]:
    """The test names and Test ledger IDs named on a graph's Source line."""
    methods = ((links.ledger[row].method, row) for row in dict.fromkeys(ledger_ids)
               if row in links.ledger)
    return tuple((TEST_TITLES.get(method, method), row) for method, row in methods)


def effect_ledger_id_of(row: dict[str, object], table_id: str,
                        links: ReportLinks) -> str | None:
    """Find the tested Claim's ledger row for an Effects table row, including older notes."""
    if row.get("note") or not row.get("reaches_target", True):
        return None
    fields = [str(row[key]) for key in ("graph", "node", "exposure", "segment")]
    ledger_id = ledger_id_of(table_id, ledger_note_of(*fields))
    if ledger_id in links.ledger:
        return ledger_id
    # Older Checkpoints can have the same fields joined without quoting.
    older_id = ledger_id_of(table_id, ", ".join(fields))
    if older_id in links.ledger:
        return older_id
    return None


# --- What the results hold, in step order ----------------------------------------------------


def _results_of(inputs: StepInputs) -> list[tuple[str, StepResult]]:
    """Each step's result, by its step's name, in step order, the runner's record left out."""
    return [(name, result) for name, result in inputs.earlier.items() if name != RUN_RECORD]


def claims_of(inputs: StepInputs) -> list[Claim]:
    """Every claim the run's steps made, in step order."""
    claims = []
    for _, result in _results_of(inputs):
        claims += result.claims
    return claims


def ledger_entries_of(inputs: StepInputs) -> list[LedgerEntry]:
    """Every Test ledger entry, the steps' in step order, then the runner's (each warning of
    a decided Run plan)."""
    entries = []
    for result in inputs.earlier.values():
        entries += result.ledger_entries
    return entries


def _ledger_links_of(inputs: StepInputs
                     ) -> tuple[dict[str, LedgerEntry], dict[str, str], list[str],
                                dict[str, int]]:
    """Each named ledger row, its HTML anchor in ledger order, and its adjustment size."""
    claimed_ids = {claim.ledger_id for claim in claims_of(inputs)
                   if claim.ledger_id is not None}
    entries = ledger_entries_of(inputs)
    artifact_counts = Counter(entry.artifact_id for entry in entries)
    ledger = {}
    anchors = {}
    row_ids = []
    adjustment_counts = {}
    for result in inputs.earlier.values():
        family_counts = Counter(_adjustment_group(entry) for entry in result.ledger_entries
                                if entry.adjusted_p_value is not None)
        for entry in result.ledger_entries:
            artifact_id = entry.artifact_id
            ledger_id = ""
            if artifact_id is not None:
                shared_id = ledger_id_of(artifact_id, entry.note)
                if shared_id in claimed_ids:
                    ledger_id = shared_id
                elif artifact_counts[artifact_id] == 1:
                    ledger_id = artifact_id
            row_ids.append(f"ledger-{len(row_ids) + 1}")
            if ledger_id and ledger_id not in ledger:
                ledger[ledger_id] = entry
                adjustment_counts[ledger_id] = family_counts[_adjustment_group(entry)]
                anchors[ledger_id] = row_ids[-1]
    return ledger, anchors, row_ids, adjustment_counts


def _adjustment_group(entry: LedgerEntry) -> tuple[str, str | None, str | None]:
    """The family and Target whose p-values were adjusted together. The Segment tests of
    each model and the held-out Period effects of each search are adjusted per table.
    """
    table = None
    if entry.artifact_id is not None and entry.artifact_id.startswith(
            ("table:segments-", "table:held-out-effects-", "table:interaction-candidates-")):
        table = entry.artifact_id
    return entry.family, entry.target, table


def proposals_of(inputs: StepInputs) -> list[Proposal]:
    """Every Proposal the run's steps made, in step order."""
    proposals = []
    for _, result in _results_of(inputs):
        proposals += result.proposals
    return proposals


def decision_of(proposal_id: str, inputs: StepInputs) -> Decision | None:
    """The Decision the Run file holds for the Proposal `proposal_id`, or None while it has
    none."""
    return decision_in(inputs.run_file.get("decisions", {}), proposal_id)


# --- Anchors and links ------------------------------------------------------------------------


def _anchor_text(name: str) -> str:
    """`name` as part of an anchor: letters, digits and "-" kept, any other character written
    as "_", its code in hex, and "_", so two names never share an anchor."""
    return NOT_IN_AN_ANCHOR.sub(_escaped_character, name)


def _escaped_character(match: re.Match[str]) -> str:
    """The matched character as an anchor writes it: "_20_" for a space."""
    return f"_{ord(match.group()):x}_"


def lineage_anchor_of(column: str) -> str:
    """The anchor of the Lineage of the Predictor `column`, such as "lineage-site"."""
    return f"lineage-{_anchor_text(column)}"


def target_anchor_of(target: str) -> str:
    """The anchor of the section of the Target `target`, such as "target-minutes"."""
    return f"target-{_anchor_text(target)}"


def predictor_link(column: str) -> str:
    """The Predictor `column`'s name, as a link to its Lineage on the page."""
    return (f'<a class="predictor" href="#{lineage_anchor_of(column)}">'
            f"{page.escaped_text(column)}</a>")


def column_html(column: str, links: ReportLinks) -> str:
    """A column's name: a link to its Lineage where it is a Predictor, else its name."""
    if column in links.predictors:
        return predictor_link(column)
    return f"<code>{page.escaped_text(column)}</code>"


def _columns_html(columns: list[str], links: ReportLinks) -> str:
    """Columns' names, each as `column_html` writes it, joined by commas."""
    return ", ".join(column_html(column, links) for column in columns)


def guide_link(entry: str, links: ReportLinks, *, fallback: str | None = None) -> str:
    """A link to the Statistics guide's entry `entry`, by its name ("hedges-g") or its anchor
    ("guide-hedges-g"), named by its title. Use the plain `fallback` if the bundled Guide
    lacks the entry."""
    name = entry.removeprefix(ANCHOR_PREFIX)
    if fallback is not None and name not in links.guide_titles:
        return page.escaped_text(fallback)
    title = page.escaped_text(name)
    if name in links.guide_titles:
        title = links.guide_titles[name]
    return f'<a href="#{anchor_of(page.escaped_text(name))}">{title}</a>'


def citation_chips(citations: list[str], links: ReportLinks) -> str:
    """A Citation chip for each of `citations`, Artifact ids, opening its Data packet file. A
    Citation the run's results hold no Artifact for is shown as missing, which the honesty
    checks find; so is a claim with no Citation."""
    if not citations:
        return '<span class="cite-missing">no Citation</span>'
    chips = []
    for citation in citations:
        if citation in links.artifacts:
            artifact = links.artifacts[citation]
            data_file = packet_path_of(artifact, PACKET_FOLDER)[0]
            chips.append(page.citation_chip(artifact, data_file))
        else:
            chips.append(f'<span class="cite-missing">{page.escaped_text(citation)}: no '
                         "Artifact of the run has this id</span>")
    return " ".join(chips)


# --- Claims -----------------------------------------------------------------------------------


def claim_html(claim: Claim, links: ReportLinks, *, group_label: str | None = None,
               effect_label: str = "Effect") -> str:
    """One claim, as the Summary and the section of its evidence both show it: its badge
    (Primary, Exploratory, or Checked on Confirmation) and text; its effect in business
    units, then standardized, with its interval at the run's level and n; each assumption
    checked and whether it held; why it is greyed, where no test's assumptions hold; its
    methods' guide links and its Citation chips. A group supplying the common text, method
    and Evidence can give each member a `group_label` and place its numbers in a list."""
    test_link, p_value = _claim_test_of(claim, links)
    numbers = _claim_numbers(claim, links.level, p_value, effect_label)
    if group_label is not None:
        return (f'<li class="claim numbers"><span class="claim-text">'
                f"{page.escaped_text(group_label)}</span>. {numbers}{test_link}</li>")
    badge = '<span class="badge exploratory">Exploratory</span>'
    kind = "exploratory"
    if claim.checked_on_confirmation:
        badge = '<span class="badge checked">Checked on Confirmation</span>'
    if claim.primary:
        badge = '<span class="badge primary">Primary</span>'
        kind = "primary"
    classes = ["claim", kind, "numbers"]
    greyed = ""
    if claim.greyed_reason is not None:
        classes.insert(1, "greyed")
        greyed = (f'<p class="greyed-reason">Shown greyed: the assumptions of the tests that '
                  f"could back this claim don't hold here, since "
                  f"{page.escaped_text(claim.greyed_reason.rstrip('.'))}. It is kept so you "
                  "can see it was looked at; don't rest a conclusion on it.</p>")
    methods = "not linked to the Statistics guide"
    if claim.guide_entries:
        # An entry the bundled guide doesn't hold yet is named plainly, by its file's name.
        methods = ", ".join(guide_link(entry, links, fallback=entry.replace("-", " "))
                            for entry in claim.guide_entries)
    return (f'<div class="{" ".join(classes)}">'
            f'<p class="claim-text">{badge}{page.escaped_text(claim.text)}</p>'
            f'<p class="claim-numbers">{numbers}</p>'
            f"{_assumptions_html(claim.assumptions)}{greyed}"
            f'<p class="claim-links"><span class="method">Method: {methods}</span>. '
            f"Evidence: {citation_chips(claim.citations, links)}{test_link}</p></div>")


def _claim_test_of(claim: Claim, links: ReportLinks) -> tuple[str, str]:
    """A Claim's Test ledger link and p-value sentence where it names a test."""
    ledger_id = claim.ledger_id
    if ledger_id is None or ledger_id not in links.ledger:
        return "", ""
    anchor = links.ledger_anchors[ledger_id]
    return (f' <a href="#{anchor}">Test ledger row</a>.',
            _claim_p_value(links.ledger[ledger_id], links.adjustment_counts[ledger_id]))


def _claim_p_value(entry: LedgerEntry, adjustment_count: int) -> str:
    """The original p-value, followed by its adjusted value and the tests it allows for."""
    if entry.p_value is None:
        return ""
    original = p_value_text(entry.p_value)
    if entry.adjusted_p_value is None:
        return original
    adjusted = p_value_text(entry.adjusted_p_value, label=False)
    if entry.family == "declared":
        if adjustment_count == 1:
            return f"{original}, {adjusted} after Holm's adjustment over 1 declared hypothesis"
        hypotheses = number_text(adjustment_count)
        return (f"{original}, {adjusted} after Holm's adjustment over "
                f"{hypotheses} declared hypotheses")
    return (f"{original}, {adjusted} after Benjamini-Hochberg "
            f"over {count_of(adjustment_count, 'test')}")


def _claim_numbers(claim: Claim, level: float, p_value: str,
                   effect_label: str = "Effect") -> str:
    """A claim's numbers: its effect in business units first, then standardized, its
    estimate only where it is neither, its CI at confidence `level` beside whichever shows the
    estimate, then its n. A tested Claim ends with the interval, n and the ledger's p-values."""
    parts, estimate_part = _claim_effects(claim)
    sample = f'<span class="n">n = {number_text(claim.n)}</span>'
    if claim.interval is not None and estimate_part is not None:
        low, high = claim.interval
        form = "interval" if p_value else "CI"
        interval = f"{level_words(level, form)} {number_text(low)} to {number_text(high)}"
        if direction_of(claim.interval) != TWO_SIDED:
            interval = one_sided_text(claim.interval, level)
        if p_value:
            if estimate_part == 0 and claim.units and direction_of(claim.interval) == TWO_SIDED:
                interval += f" {claim.units}"
            shown = page.escaped_text("; ".join(parts))
            return (f"{page.escaped_text(effect_label)}: {shown} "
                    f"({page.escaped_text(interval)}, {sample}; "
                    f"{page.escaped_text(p_value)}).")
        parts[estimate_part] += f" ({interval})"
    shown = page.escaped_text("; ".join(parts))
    if p_value:
        tested = f"({sample}; {page.escaped_text(p_value)})."
        if shown:
            return f"{page.escaped_text(effect_label)}: {shown} {tested}"
        return tested
    if not shown:
        return f"{sample}."
    return f"{page.escaped_text(effect_label)}: {shown}; {sample}."


def _claim_effects(claim: Claim) -> tuple[list[str], int | None]:
    """The formatted effects and the position of the one with the Claim's interval."""
    parts = []
    estimate_part = None
    if claim.effect_in_units is not None:
        parts.append(f"{number_text(claim.effect_in_units)} {claim.units}".strip())
        if claim.estimate == claim.effect_in_units:
            estimate_part = 0
    if claim.effect_standardized is not None:
        parts.append(f"{claim.standardized_measure} "
                     f"{number_text(claim.effect_standardized)}".strip())
        if estimate_part is None and claim.estimate == claim.effect_standardized:
            estimate_part = len(parts) - 1
    if claim.estimate is not None and estimate_part is None:
        parts.append(f"estimate {number_text(claim.estimate)}")
        estimate_part = len(parts) - 1
    return parts, estimate_part


def one_sided_text(interval: tuple[float, float], level: float) -> str:
    """The bound and declared direction of a one-sided interval at confidence `level`.
    "95% lower bound 0.9, one-sided: greater" has an endless upper end.
    "95% upper bound 2.7, one-sided: less" has an endless lower end."""
    return f"{bound_text(interval, level)}, one-sided: {direction_of(interval)}"


def _assumptions_html(assumptions: dict[str, bool]) -> str:
    """Each assumption checked, and whether it held; nothing where none was checked."""
    if not assumptions:
        return ""
    checked = []
    for assumption, held in assumptions.items():
        result = "did not hold"
        if held:
            result = "held"
        checked.append(f"{page.escaped_text(assumption)} ({result})")
    return f'<p class="assumptions">Assumptions checked: {"; ".join(checked)}.</p>'


def claims_html(claims: list[Claim], links: ReportLinks) -> str:
    """Each of `claims`, in order; a sentence saying so where there is none."""
    if not claims:
        return "<p>This run makes no claim.</p>"
    return "\n".join(claim_html(claim, links) for claim in claims)


# --- Proposals --------------------------------------------------------------------------------


# What a Proposal a later pass of its step no longer made says beside its evidence.
NO_LONGER_MADE = ("The step that made this Proposal ran again with the Proposals you "
                  "accepted, and no longer made it: the evidence above is from when it was "
                  "made.")


def proposal_html(proposal: Proposal, decision: Decision | None, links: ReportLinks) -> str:
    """One Proposal, read-only, where its evidence shows: its id, its columns and the change
    it offers, its evidence with its Citation chips, its checks, whether a later pass of its
    step no longer made it (NO_LONGER_MADE), and its Decision; an open one, with no Decision
    or a stale one, flagged with how to answer it."""
    classes = "proposal"
    if _is_open(decision):
        classes = "proposal open"
    checks = ""
    for sentence in proposal.refuse:
        checks += (f"<p><b>Refused as it stands:</b> {page.escaped_text(sentence)} It can be "
                   "changed or rejected, not accepted.</p>")
    for sentence in proposal.warn:
        checks += f"<p><b>Warning:</b> {page.escaped_text(sentence)}</p>"
    if proposal.no_longer_made:
        change = f'run.decide("{proposal.id}", "reject", reason="...")'
        checks += (f"<p>{NO_LONGER_MADE} Its Decision stands until you change it, such as "
                   f"with <code>{page.escaped_text(change)}</code>.</p>")
    return (f'<div class="{classes}" id="{proposal_anchor_of(proposal.id)}">'
            f"<p><b>Proposal</b> <code>{page.escaped_text(proposal.id)}</code>"
            f"{_for_columns_html(proposal.columns, links)} (change: "
            f"{page.escaped_text(_change_text(proposal.change))}).</p>"
            f"<p>{page.escaped_text(proposal.evidence)} Evidence: "
            f"{citation_chips(proposal.artifact_ids, links)}</p>{checks}"
            f"{_decision_html(proposal, decision)}</div>")


def proposal_anchor_of(proposal_id: str) -> str:
    """The anchor of the Proposal `proposal_id` where it shows, such as
    "proposal-type_3a_site"."""
    return f"proposal-{_anchor_text(proposal_id)}"


def _for_columns_html(columns: list[str], links: ReportLinks) -> str:
    """", for" and the columns a Proposal changes, linked; nothing where it names none, such
    as a Causal graph's Proposal."""
    if not columns:
        return ""
    return f", for {_columns_html(columns, links)}"


def _change_text(change: dict[str, object]) -> str:
    """A Proposal's change as plain text: "transform = log; base = 10"."""
    return "; ".join(f"{key} = {_value_text(value)}" for key, value in change.items())


def _value_text(value: object) -> str:
    """A Run file value as text: text as it is, anything else as JSON."""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def _decision_html(proposal: Proposal, decision: Decision | None) -> str:
    """The line saying a Proposal's Decision, or that it is open and how to answer it."""
    how = _how_to_answer(proposal)
    if decision is None:
        return f'<p class="decision open-flag">Open: waiting for its Decision. {how}</p>'
    date = page.escaped_text(decision.date)
    if decision.stale:
        return (f'<p class="decision open-flag">Open again: its evidence changed after the '
                f"Decision of {date}, so it waits for a new one. {how}</p>")
    answer = {"accept": "Accepted", "reject": "Rejected"}.get(decision.answer, "Changed")
    if decision.answer == "change":
        answer = f"Changed to {page.escaped_text(_value_text(decision.new_value))}"
    if decision.made_in_bulk:
        answer += " in bulk, by run.accept_all(),"
    reason = ", with no reason given"
    if decision.reason:
        reason = f". The reason given: {page.escaped_text(decision.reason.rstrip('.'))}"
    return f'<p class="decision"><b>{answer}</b> on {date}{reason}.</p>'


def _how_to_answer(proposal: Proposal) -> str:
    """How to answer an open Proposal: the call to write in the notebook, with a reason
    where its warning needs one, and the answers it can take."""
    if proposal.refuse:
        call = f'run.decide("{proposal.id}", "reject")'
        answers = 'The answer can also be the value to use instead of the one proposed.'
    elif proposal.warn:
        call = f'run.decide("{proposal.id}", <answer>, reason="...")'
        answers = ('Its warning needs your reason. The answer is "accept", "reject", or the '
                   "value to use instead, such as a change its warning gives.")
    else:
        call = f'run.decide("{proposal.id}", "accept")'
        answers = 'The answer can also be "reject", or the value to use instead.'
    return (f"Answer it in the Dashboard, or in the notebook with "
            f"<code>{page.escaped_text(call)}</code>. {answers}")


# --- Figures, tables and the Workflow's own parts --------------------------------------------


def add_figure(chart: Chart, links: ReportLinks, *, sources: list[ArtifactData] | None = None,
               caption: str = "", method: str = "") -> str:
    """Add a graph the Report drew to `links.drawn`, and return it as a figure: the graph,
    its caption with its id, n, method and Data packet files (its own SVG and data, then those
    of `sources`, the step Artifacts it was drawn from), and the data it draws in a closed
    section (`page.figure`).

    `caption` and `method`, where given, replace the chart's own. The chart is kept in
    `links.drawn`, so the runner writes its files into the Data packet; a second graph of a
    different drawing under the same id is a ValueError, as its files would be one. So is a
    chart with no Source line, or with two series or more and no legend: a graph can't be
    shown without them."""
    artifact = chart.artifact
    if caption != "":
        artifact = replace(artifact, caption=" ".join(caption.split()))
        chart = replace(chart, artifact=artifact)
    if method == "":
        method = chart.method
    add_packet_figure(chart, links)
    files = packet_path_of(artifact, PACKET_FOLDER)
    if sources is not None:
        for source in sources:
            files += packet_path_of(source, PACKET_FOLDER)
    return figure_preview(chart, method, files)


def figure_preview(chart: Chart, method: str, files: list[str]) -> str:
    """Show the inline drawing where supplied, keeping the full graph in the packet."""
    artifact = chart.artifact
    inline = artifact if chart.inline_svg is None else replace(artifact, svg=chart.inline_svg)
    return page.figure(inline, method, files, chart.data_table, chart.source_line)


def add_packet_figure(chart: Chart, links: ReportLinks) -> None:
    """Register a chart for the Data packet, with its Source line, legend and unique drawing."""
    register_drawing(chart, links.drawn)


def register_drawing(chart: Chart, drawn: dict[str, Chart]) -> None:
    """Check each drawing before recording it under its unique graph id."""
    artifact = chart.artifact
    if chart.source_line.strip() == "":
        raise ValueError(f"The graph {artifact.id} has no Source line: build it with "
                         "charts_distributions.source_line_of.")
    if len(chart.series) >= 2 and not chart.legend:
        raise ValueError(f"The graph {artifact.id} draws {len(chart.series)} series and "
                         "has no legend to name them.")
    earlier = drawn.get(artifact.id)
    if earlier is not None and earlier.artifact.svg != artifact.svg:
        raise ValueError(f"The Report drew two different graphs under the id {artifact.id}, "
                         "so one would overwrite the other's files in the Data packet.")
    drawn[artifact.id] = chart


def artifact_table_html(artifact: ArtifactData) -> str:
    """A table Artifact as the page shows it: its id, title, caption, n and Data packet file,
    then every row of its table, text escaped and numbers right-aligned."""
    data_file = packet_path_of(artifact, PACKET_FOLDER)[0]
    link = (f'<a href="{page.packet_link(data_file)}">'
            f"{page.escaped_text(data_file.rsplit('/', 1)[-1])}</a>")
    table = page.data_table(artifact.data, p_value_columns=page.P_VALUE_COLUMNS)
    return (f'<div class="artifact-table numbers"><p><b>{page.escaped_text(artifact.id)}</b> '
            f"{page.escaped_text(artifact.title)}. {page.escaped_text(artifact.caption)} "
            f'<span class="n">n = {number_text(artifact.n)}</span>. Data packet: {link}</p>'
            f'<div class="table-scroll">{table}</div></div>')


def chart_notes_of(table: pd.DataFrame) -> tuple[int, list[str]]:
    """A control chart's rows left out for having no value, and its notes, as a step's
    control chart table keeps them in its first row (`rows_missing`, `notes`), for drawing
    the chart again from the table."""
    notes = [str(note) for note in table["notes"].iloc[:1] if str(note)]
    return int(table["rows_missing"].iloc[0]), notes


def how_computed(body: str) -> str:
    """"How this was computed", collapsed: `body` is its HTML."""
    return page.collapsed(HOW_COMPUTED, body)


def model_predictors_html(predictors: list[str], lineage: list[LineageEntry],
                          links: ReportLinks) -> str:
    """A model's Predictors, each linking its Lineage, saying which were transformed and
    which were left as they were, and why, from each Predictor's own Lineage entries on a
    transform's Proposal; a model on a mix of the two says so first."""
    items = []
    kinds = set()
    for predictor in predictors:
        kind, reason = _transform_of(predictor, lineage)
        kinds.add(kind)
        items.append(f"<li>{predictor_link(predictor)} ({kind}): "
                     f"{page.escaped_text(reason)}</li>")
    opening = "This model's Predictors, and whether each was transformed:"
    if "transformed" in kinds and len(kinds) > 1:
        opening = ("Some of this model's Predictors were transformed (such as by a log) and "
                   "some were not, so their coefficients are in different units and can't be "
                   "compared by size. Which is which, and why:")
    return f'<div class="model-predictors"><p>{opening}</p><ul>{"".join(items)}</ul></div>'


def _transform_of(predictor: str, lineage: list[LineageEntry]) -> tuple[str, str]:
    """Whether `predictor` was "transformed", "left as it was" when a transform was offered,
    or never offered one, with the reason its Lineage gives."""
    for entry in reversed(lineage):
        on_a_transform = (entry.decision_id is not None
                          and entry.decision_id.startswith(TRANSFORM_PROPOSAL_PREFIX))
        if entry.column == predictor and on_a_transform:
            if entry.left_as_it_was:
                return "left as it was", entry.reason
            return "transformed", entry.reason
    return "used as it was read", "no transform was offered for it"


def calendar_effect_sentence(span: str, seen: str) -> str:
    """The plain sentence for a calendar effect the data can't explain: `span`
    names when (such as "the weeks of 23 and 30 December 2024") and `seen` what the data show
    then (such as "minutes ran 40% above the rest of the year"). It is named, never modelled
    away."""
    return (f"Not explained by the data: {span}, when {seen}. No column in this run accounts "
            f"for it; its rows stay in every result above. What it was, such as a holiday "
            f"or a staffing change, is yours to judge.")


def target_sections(bodies: list[tuple[str, str]]) -> list[tuple[str, str, str]]:
    """One section per Target, each `(target, body)` with its body's HTML, after an index of
    them all, as `page.article` takes sections."""
    links = "".join(f'<li><a href="#{target_anchor_of(target)}">'
                    f"{page.escaped_text(target)}</a></li>" for target, _ in bodies)
    sections = [("targets", "Targets", f"<p>Each Target has its own section:</p><ol>{links}"
                                       "</ol>")]
    for target, body in bodies:
        sections.append((target_anchor_of(target), f"Target: {target}", body))
    return sections


# --- The page -------------------------------------------------------------------------------


def report_page(*, title: str, inputs: StepInputs, links: ReportLinks,
                sections: list[tuple[str, str, str]], lineage: list[LineageEntry],
                method_entries: dict[str, str], rows_dropped: list[tuple[str, int, int, str]],
                data_names: list[str], css: list[str], opening: str = "",
                lineage_of_what: str = "Predictor",
                summary_claims: list[Claim] | None = None,
                ledger_context: dict[str, tuple[str, str]] | None = None) -> ReportPage:
    """A Report's whole page, from the Workflow's `sections` (each its anchor, heading and
    body's HTML, in order) and the run's `inputs`.

    `lineage` holds the entries the Predictors' Lineage is read from; `method_entries` the
    Statistics guide entry of each Test ledger method, by method name, where its name isn't
    an entry's own; `rows_dropped` each drop the results don't record, as (step, rows in,
    rows out, why), beside each Cleaning script's; `data_names` the names from the person's
    data the page shows beyond its columns, such as levels, Segments and Nodes; `css` the
    CSS pieces its graphs need, each written once however often given; `opening` HTML placed
    at the top of the Summary, before its claims, such as a timeline or a Causal graph;
    `summary_claims`, where supplied, are the Claims the Summary prints before the sections.
    `ledger_context` gives a short name and common note for methods with many similar rows;
    `lineage_of_what` the word for the columns the Lineage section lists, such as "Clean
    dataset column" in prepare's Report, whose `part` is no Predictor. A page over
    WARN_BYTES warns in its header. The graphs the sections drew (`links.drawn`) are returned
    beside the page, for the runner to write into the Data packet."""
    requested = _requested_graphs(inputs, links)
    requested_sections = []
    if requested is not None:
        requested_sections = [(*REQUESTED, REQUESTED_PLACEHOLDER)]
        data_names = [*data_names, *requested.names]
    claims = claims_of(inputs) if summary_claims is None else summary_claims
    body_sections = [(*SUMMARY, _summary_html(inputs, links, opening, claims)), *sections,
                     *requested_sections, *_compared_with_sections(inputs),
                     (LINEAGE[0], f"Each {lineage_of_what}'s Lineage",
                      _lineage_html(links, lineage, lineage_of_what)),
                     (*WHAT_IT_READ, _what_it_read_html(inputs, links, rows_dropped)),
                     (*RUN_SUMMARY, _run_summary_html(links)),
                     (*TEST_LEDGER, _ledger_html(ledger_entries_of(inputs), links,
                                                 method_entries, ledger_context or {}))]
    linked = "".join(body for _, _, body in body_sections)
    if requested is not None:
        linked = linked.replace(REQUESTED_PLACEHOLDER, "".join(requested.guide_links))
    body_sections.append((*METHODS, _methods_html(GUIDE_LINK.findall(linked), links)))
    notes = _notes_of(inputs)
    body_sections = [(anchor, heading, f"{body}{note_html(anchor, notes.get(anchor))}")
                     for anchor, heading, body in body_sections]
    # The one element report.html#notes links to, holding every section and its note.
    article = f'<div id="{NOTES_ANCHOR}">{page.article(body_sections)}</div>'
    cited_ids = dict.fromkeys(CITED.findall(article))
    cited = [links.artifacts[artifact_id] for artifact_id in cited_ids
             if artifact_id in links.artifacts]
    names = _names_json(inputs, links, lineage, data_names)
    main = (f"<main>{article}</main>\n{page.artifact_previews(cited)}\n"
            f'<script type="application/json" id="{NAMES_ID}">{names}</script>')
    return _finish_report_page(title, inputs, links, main, css, requested)


def page_assets(css: list[str], links: ReportLinks, names: str = "") -> PageAssets:
    """Include shared and chart styles once, even when drawings share a frame."""
    chart_css = chain.from_iterable(chart.css for chart in links.drawn.values())
    pieces = list(dict.fromkeys([*css, *chart_css, page.CAUSAL_GRAPH_CSS, REPORT_CSS]))
    return PageAssets(css=pieces, artifacts=links.artifacts, names=names)


def _finish_report_page(title: str, inputs: StepInputs, links: ReportLinks, main: str,
                        css: list[str], requested: RequestedGraphs | None) -> ReportPage:
    """Apply the page size limits and include the styles of every graph it drew."""
    # Each piece once: the graphs' modules share some, such as their frame's.
    charts = list(links.drawn.values())
    css_pieces = page_assets(css, links).css
    text = page.page(title, f"{_header_html(title, inputs, '')}{main}", css_pieces,
                     [page.CITATION_SCRIPT])
    if requested is not None:
        placeholder_bytes = len(REQUESTED_PLACEHOLDER.encode("utf-8"))
        body = _requested_html(requested, len(text.encode("utf-8")) - placeholder_bytes)
        main = main.replace(REQUESTED_PLACEHOLDER, body)
        text = text.replace(REQUESTED_PLACEHOLDER, body)
    size = len(text.encode("utf-8"))
    if size <= WARN_BYTES:
        return ReportPage(text=text, charts=charts)
    # The first build only measured the page: the second carries the warning in its header.
    mebibytes = number_text(round(size / MEBIBYTE, 1))
    warning = (f'<p class="notice size-warning">This Report is {mebibytes} MiB, '
               f"so it may open slowly. Each graph and table it cites is also a file in its "
               f"Data packet folder, {PACKET_FOLDER}/.</p>")
    text = page.page(title, f"{_header_html(title, inputs, warning)}{main}", css_pieces,
                     [page.CITATION_SCRIPT])
    return ReportPage(text=text, charts=charts)


@dataclass(frozen=True, kw_only=True)
class RequestedGraphs:
    """The graphs the Run file's Graph requests ask for, as the page may show them: each
    request drawn, in the order written, a duplicate left out, as its figure, `figures`, and
    as the link that stands for it past the size limit, `link_items`; notices about requests
    past the limit and requests that couldn't be drawn; and the names from the person's
    data they show, `names`, for the honesty checks. `guide_links` supplies their Statistics
    guide entries to the Methods appendix while the request section is still a placeholder."""

    figures: list[str]
    link_items: list[str]
    notices: str
    names: list[str]
    guide_links: list[str]


def requested_graphs(inputs: StepInputs, links: ReportLinks
                     ) -> tuple[tuple[tuple[GraphRequest, Chart], ...], str, float]:
    """Return unique drawings, notices and elapsed seconds for processing requests."""
    started = perf_counter()
    requests: dict[str, GraphRequest] = {}
    not_drawn: list[tuple[str, str]] = []
    for number, item in enumerate(inputs.run_file.get("graphs", []), start=1):
        label = f"graphs item {number}"
        try:
            request = request_of(item, label=label)
        except Refused as refused:
            not_drawn.append((label, str(refused)))
            continue
        requests.setdefault(request.artifact_id, request)
    drawn_for = DrawnFor(run=links.run, datasets=links.datasets, made_by=GRAPH_REQUEST,
                         units=links.units, level=links.level)
    ordered = list(requests.values())
    pairs = []
    for request in ordered[:MOST_GRAPHS]:
        try:
            chart = _requested_chart(request, inputs, links, drawn_for)
        except Refused as refused:
            not_drawn.append((request.artifact_id, str(refused)))
            continue
        pairs.append((request, chart))
    past = _past_limit_html(ordered[MOST_GRAPHS:])
    return tuple(pairs), f"{past}{_not_drawn_html(not_drawn)}", perf_counter() - started


def _requested_graphs(inputs: StepInputs, links: ReportLinks) -> RequestedGraphs | None:
    """Build a single-page Report's graph captions and links."""
    pairs, notices, _ = requested_graphs(inputs, links)
    if not pairs and not notices:
        return None
    notes = _notes_of(inputs)
    figures = []
    link_items = []
    guides = {}
    names = []
    for request, chart in pairs:
        if request.table:
            names.append(request.table)
        names += columns_of(request)
        note = note_html(request.artifact_id, notes.get(request.artifact_id), noun="graph")
        entry = guide_entry_of(request)
        guide = ""
        if entry in links.guide_titles:
            guide = f"<p>Read {guide_link(entry, links)} in the Statistics guide.</p>"
            guides[entry] = guide
        caption = ""
        if request.kind == MODEL_GRAPH_KIND:
            caption = f"{chart.artifact.caption} The plotted rows come from Validation."
        figures.append(add_figure(chart, links, caption=caption) + guide + note)
        link_items.append(_graph_link_html(chart) + guide + note)
    return RequestedGraphs(figures=figures, link_items=link_items,
                           notices=notices, names=names,
                           guide_links=list(guides.values()))


def _requested_chart(request: GraphRequest, inputs: StepInputs, links: ReportLinks,
                     drawn_for: DrawnFor) -> Chart:
    """The graph `request` asks for, drawn from the run table it names or the columns it
    names; refused where it can't be drawn."""
    analysis = inputs.run_file.get("analysis", {})
    training = eda_only(inputs.run_file) or (
        inputs.run_file.get("workflow", "describe") == "describe"
        and analysis.get("describe") == "training")
    if training and (request.kind == MODEL_GRAPH_KIND or "validation" in request.parts):
        refuse("This analysis uses eligible Training rows only. Choose Training alone "
               "for column graphs. Model curves need Validation in full Explore.")
    if request.kind == MODEL_GRAPH_KIND:
        load = inputs.run_file.get(MODEL_CURVE_SECTION)
        if not callable(load):
            refuse("A model curve needs a saved model from this run.")
        return graph_chart(request, load(request), drawn_for=drawn_for, seed=REQUEST_SEED)
    if request.table:
        table = _run_table_of(request, links)
        if request.kind == "effects" and "segment" in table:
            # The graph uses the last row for each exposure under each graph.
            drawn = table.drop_duplicates(["graph", "node", "exposure"], keep="last")
            drawn_ids = [effect_ledger_id_of(row, request.table, links)
                         for row in drawn.to_dict("records")]
            ledger_ids = [ledger_id for ledger_id in drawn_ids if ledger_id is not None]
            drawn_for = replace(drawn_for, tests=_source_tests_of(links, ledger_ids))
        return graph_chart(request, table, drawn_for=drawn_for, seed=REQUEST_SEED)
    return graph_chart(request, _request_columns(request, inputs), drawn_for=drawn_for,
                       seed=REQUEST_SEED)


def _run_table_of(request: GraphRequest, links: ReportLinks) -> pd.DataFrame:
    """The Data packet table `request` draws from, refused where no step of the run made it."""
    table = links.artifacts.get(str(request.table))
    if table is None or not isinstance(table.data, pd.DataFrame):
        tables = [artifact_id for artifact_id, artifact in links.artifacts.items()
                  if artifact_id.startswith(REQUEST_ID_TABLE_PREFIX)
                  and isinstance(artifact.data, pd.DataFrame)]
        tables_text = "none"
        if tables:
            tables_text = joined_as_list(tables)
        refuse(f"The Graph request {request.artifact_id} draws from {request.table}, but this "
               f"run wrote no such table. Its tables are: {tables_text}.")
    return table.data


def _request_columns(request: GraphRequest, inputs: StepInputs) -> dict[str, pd.Series]:
    """The columns `request` names, read from the first Clean dataset the Run file names and
    its Derived sets, at the versions the run read, on only the rows of the parts it names.
    Only those columns and Split metadata are opened; a column none of them holds is
    refused, naming the columns they do."""
    dataset_names = datasets_requests_read(inputs.run_file)
    if inputs.study_folder is None or not dataset_names:
        refuse(f"The Graph request {request.artifact_id} draws columns of a Clean dataset, but "
               "the Run file's inputs name none.")
    folders = [inputs.study_folder / str(name) for name in dataset_names]
    named = columns_of(request)
    opened_columns: dict[str, pd.Series] = {}
    for folder in folders:
        wanted = [column for column in named if column not in opened_columns]
        opened_columns.update(open_clean_dataset(folder, wanted))
    missing = [column for column in named if column not in opened_columns]
    if missing:
        held_names = []
        for folder in folders:
            held_names += [str(entry["name"]) for entry in read_column_index(folder)["columns"]]
        read_from = f"of {joined_as_list([str(name) for name in dataset_names])}"
        refuse(sentence_of("graph_menu", "no_column", column=missing[0], read_from=read_from,
                           columns=", ".join(held_names)))
    if "analysis" in inputs.run_file:
        split = open_clean_dataset(folders[0], [PART_COLUMN, LEFT_OUT_COLUMN])
        keep = np.logical_or.reduce([eligible_part_rows(split, part) for part in request.parts])
    else:
        part = open_clean_dataset(folders[0], [PART_COLUMN])[PART_COLUMN]
        keep = part.isin(request.parts).to_numpy()
    positions = np.flatnonzero(keep)
    return {column: series.iloc[positions].reset_index(drop=True)
            for column, series in opened_columns.items()}


def _graph_link_html(chart: Chart) -> str:
    """A requested graph as it shows past the size limit: its id, title and Source line, and a
    link to its SVG in the Data packet."""
    svg_file = packet_path_of(chart.artifact, PACKET_FOLDER)[0]
    return (f'<p class="graph-link"><b>{page.escaped_text(chart.artifact.id)}</b> '
            f"{page.escaped_text(chart.artifact.title)}. Open the graph: "
            f'<a href="{page.packet_link(svg_file)}">'
            f"{page.escaped_text(svg_file.rsplit('/', 1)[-1])}</a>"
            f'<span class="figure-source">{page.escaped_text(chart.source_line)}</span></p>')


def _requested_html(requested: RequestedGraphs, rest_bytes: int) -> str:
    """The requested graphs' section body, on a page whose other parts are `rest_bytes`: its
    graphs shown in order while the page stays under REQUESTS_PAGE_BYTES, each after that as
    its link, with a line after the opening sentence saying how many are links; then the
    requests past the most drawn, listed; then each request that couldn't be drawn, with why
    and what to do."""
    opening = ("<p>The graphs this run's Graph requests ask for, in the order they are written "
               "in the Run file. Each says under it what it was drawn from.</p>")
    fixed_bytes = rest_bytes + len(f"{opening}{requested.notices}".encode("utf-8"))
    shown = _figures_shown(requested, fixed_bytes)
    total = len(requested.figures)
    return (f"{opening}{_links_notice(total - shown, total)}"
            f"{''.join(requested.figures[:shown])}{''.join(requested.link_items[shown:])}"
            f"{requested.notices}")


def _past_limit_html(excess: list[GraphRequest]) -> str:
    """List requests beyond the Report's drawing limit."""
    if not excess:
        return ""
    listed = "".join(f"<li><b>{page.escaped_text(request.artifact_id)}</b></li>"
                     for request in excess)
    return (f"<p>A Report draws only the first {number_text(MOST_GRAPHS)} Graph requests. "
            f"Not drawn: the {count_of(len(excess), 'request')} after them, listed "
            f"here.</p><ul>{listed}</ul>")


def _not_drawn_html(not_drawn: list[tuple[str, str]]) -> str:
    """The list of the Graph requests the Report couldn't draw, each its id (or its place in
    the list) with why, after a line saying how to fix them without running a step; none
    where every request was drawn."""
    if not not_drawn:
        return ""
    listed = "".join(f"<li><b>{page.escaped_text(name)}</b> {page.escaped_text(why)}</li>"
                     for name, why in not_drawn)
    return (f'<p class="notice">{NOT_DRAWN_HEADING}: '
            f"{count_of(len(not_drawn), 'Graph request')}. The rest of this Report stands. Fix "
            "each in the Run file's graphs and run go() again: the Report is rebuilt with no "
            f"step run.</p><ul>{listed}</ul>")


def _figures_shown(requested: RequestedGraphs, fixed_bytes: int) -> int:
    """How many of `requested`'s figures, the first in order, a page of `fixed_bytes` besides
    them shows while it stays under REQUESTS_PAGE_BYTES, each after them a link and the notice
    before the figures saying how many are."""
    figure_bytes = [len(figure.encode("utf-8")) for figure in requested.figures]
    link_bytes = [len(link.encode("utf-8")) for link in requested.link_items]
    total = len(figure_bytes)
    shown = 0
    while shown < total:
        notice_bytes = len(_links_notice(total - shown - 1, total).encode("utf-8"))
        page_bytes = (fixed_bytes + notice_bytes + sum(figure_bytes[:shown + 1])
                      + sum(link_bytes[shown + 1:]))
        if page_bytes > REQUESTS_PAGE_BYTES:
            break
        shown += 1
    return shown


def _links_notice(linked: int, total: int) -> str:
    """The line after the requested graphs' section's opening sentence when `linked` of its
    `total` graphs show as links; none when none does."""
    if linked == 0:
        return ""
    mebibytes = number_text(round(REQUESTS_PAGE_BYTES / MEBIBYTE, 1))
    return (f'<p class="notice">{linked} of {total} graphs are shown as links, to keep this '
            f"page under {mebibytes} MiB. Each is drawn in full in its file in the Data packet "
            f"folder, {PACKET_FOLDER}/.</p>")


def _notes_of(inputs: StepInputs) -> dict[str, str]:
    """The Analyst notes the runner handed the page, by id; none for a page handed none."""
    return inputs.run_file.get(NOTES_SECTION, {})


def section_ids_of(text: str) -> list[str]:
    """The id of each section of the Report page `text`, in order, as its contents rail links
    them; none for a page without a rail."""
    rail = CONTENTS_RAIL.search(text)
    if rail is None:
        return []
    return [html.unescape(anchor) for anchor in RAIL_LINK.findall(rail.group())]


def _compared_with_sections(inputs: StepInputs) -> list[tuple[str, str, str]]:
    """The "Compared with <run>" section, where the Run file's `compare_with` names an earlier
    run, refused unless it is a finished run of the same Workflow in the Study, with the
    paired difference the runner's loader gives (PAIRED_SECTION); none where it names none."""
    earlier = inputs.run_file.get("compare_with")
    if earlier is None or inputs.study_folder is None:
        return []
    body = compared_with_html(inputs.study_folder, run_name_of(inputs), str(earlier),
                              paired_loader=inputs.run_file.get(PAIRED_SECTION))
    return [(COMPARED_WITH, f"Compared with {earlier}", body)]


def _header_html(title: str, inputs: StepInputs, warning: str) -> str:
    """The page's header: its title, what the run read, and `warning`, if any."""
    return (f"<header><h1>{page.escaped_text(title)}</h1>"
            f'<p class="muted">{_read_text(inputs)} Every Decision it rests on is listed under '
            f'<a href="#{WHAT_IT_READ[0]}">{WHAT_IT_READ[1]}</a>.</p>{warning}</header>\n')


def _read_text(inputs: StepInputs) -> str:
    """The sentence naming each input the run read, from its Run file, escaped."""
    named = inputs.run_file.get("inputs", {})
    parts = []
    for key, words in INPUT_WORDS.items():
        if named.get(key):
            parts.append(f"{words}: {', '.join(named[key])}")
    if not parts:
        return "The Run file names no input."
    return page.escaped_text(f"This run read {'; '.join(parts)}.")


def _names_json(inputs: StepInputs, links: ReportLinks, lineage: list[LineageEntry],
                data_names: list[str]) -> str:
    """The JSON of the page's data names (every name from the person's data or Run file it
    may show) and its Predictors, for the honesty checks."""
    names = [*data_names, *links.predictors, *inputs.columns]
    objective = inputs.run_file.get("objective", {})
    for target in objective.get("targets", []):
        names += [target_name(target["target"]), *target["predictors"]]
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
    return page.json_in_script({"data_names": sorted(set(names)),
                                "predictors": links.predictors})


def _capitalised(text: str) -> str:
    """`text` with its first letter upper case and the rest as it was."""
    return text[:1].upper() + text[1:]


def _listed(name: str | None) -> list[str]:
    """`name` as a list of one, or an empty list for None."""
    if name is None:
        return []
    return [name]


def _summary_html(inputs: StepInputs, links: ReportLinks, opening: str,
                  claims: list[Claim]) -> str:
    """The Summary: the Objective's question, what the badges mean where there is a claim,
    the run's confidence level where the Objective is handed over, beside `opening`, which
    Proposals are still open, whether the Confirmation part was opened more
    than once, and the Summary's Claims."""
    shown = _objective_html(inputs)
    if claims:
        shown += ('<p class="muted">A <span class="badge primary">Primary</span> claim is '
                  "about a hypothesis declared in the Objective before the run saw its "
                  "results, or is the Confirmation part's check of one. An "
                  '<span class="badge exploratory">Exploratory</span> claim is anything else '
                  "the run found: something to confirm on the Confirmation part or in a later "
                  "run's Objective. A greyed claim is one whose tests' "
                  "assumptions don't hold here: it is kept, and says why beside it.</p>")
    if any(claim.checked_on_confirmation for claim in claims):
        shown += ('<p class="muted">A <span class="badge checked">Checked on '
                  "Confirmation</span> claim is a chosen model's score on the Confirmation "
                  "part: a fair score, since no choosing saw those rows, but exploratory, "
                  "since the run chose that model itself on the Validation part.</p>")
    rendered = ""
    if claims or not claims_of(inputs):
        rendered = claims_html(claims, links)
    return (f"{shown}{_confidence_html(inputs, links)}{opening}{_open_proposals_notice(inputs)}"
            f"{_reopened_notice(links)}{rendered}")


def topic_notices(inputs: StepInputs, links: ReportLinks) -> str:
    """Overview context and warnings that must survive any Topic selection."""
    return (f"{_objective_html(inputs)}{_confidence_html(inputs, links)}"
            f"{_open_proposals_notice(inputs, library=True)}"
            f"{_reopened_notice(links, library=True)}")


def _objective_html(inputs: StepInputs) -> str:
    question = inputs.run_file.get("objective", {}).get("question", "")
    if not question:
        return ""
    return f"<p><b>The Objective:</b> {page.escaped_text(question)}</p>"


def _confidence_html(inputs: StepInputs, links: ReportLinks) -> str:
    if "objective" not in inputs.run_file:
        return ""
    return f"<p>{page.escaped_text(_level_sentence(links.level))}</p>"


def _level_sentence(level: float) -> str:
    """The Summary's interval level and corresponding hypothesis test cutoff."""
    return (f"Every interval here is a {level_words(level, 'interval')}. Hypothesis tests are "
            f"{level_words(level, 'judged')}.")


def _open_proposals_notice(inputs: StepInputs, *, library: bool = False) -> str:
    """A notice naming each Proposal still open, each linking where it shows; empty when
    none is."""
    open_ids = [proposal.id for proposal in proposals_of(inputs)
                if _is_open(decision_of(proposal.id, inputs))]
    if not open_ids:
        return ""
    if library:
        named = ", ".join(page.escaped_text(key) for key in open_ids)
        named = f'{named}. See <a href="library.html#inputs">Decisions so far</a>'
    else:
        named = ", ".join(f'<a href="#{proposal_anchor_of(proposal_id)}">'
                          f"{page.escaped_text(proposal_id)}</a>" for proposal_id in open_ids)
    return (f'<p class="notice">{count_of(len(open_ids), "Proposal")} still open, each '
            f"waiting for a Decision: {named}.</p>")


def _reopened_notice(links: ReportLinks, *, library: bool = False) -> str:
    """A notice when the Confirmation part was opened more than once for any piece, pointing
    to where that is told; empty otherwise."""
    if OPENINGS_ID not in links.artifacts:
        return ""
    counts = links.artifacts[OPENINGS_ID].data["piece"].value_counts()
    if not (counts > 1).any():
        return ""
    href = "library.html#inputs" if library else f"#{WHAT_IT_READ[0]}"
    return ('<p class="notice">The Confirmation part was opened more than once, so a score '
            f'read from it may not be a fair check: see <a href="{href}">'
            f"{WHAT_IT_READ[1]}</a>.</p>")


def _is_open(decision: Decision | None) -> bool:
    """Whether a Proposal with `decision` waits for one: it has none, or a stale one."""
    return decision is None or decision.stale


def _lineage_html(links: ReportLinks, lineage: list[LineageEntry], lineage_of_what: str
                  ) -> str:
    """Each Predictor's Lineage, collapsed, at the anchor its links open: each step that made
    it from its Raw data columns, with its reason, evidence and Decision. `lineage_of_what`
    is the word for what the Predictors are, such as "Predictor"."""
    shown = [f"<p>Each {page.escaped_text(lineage_of_what)}'s steps from its Raw data "
             "columns, with the reason for each, its evidence and the Decision on it. Open "
             "one to read it.</p>"]
    for predictor in links.predictors:
        items = [_lineage_item(entry, links) for entry in lineage_of(lineage, predictor)]
        steps = "<p>No step is recorded as changing it: it is used as it was read.</p>"
        if items:
            steps = f'<ol class="lineage">{"".join(items)}</ol>'
        # The anchor sits inside the closed section, so a link to it opens the section.
        shown.append(f'<details class="collapsed"><summary>Lineage of '
                     f"{page.escaped_text(predictor)}</summary>"
                     f'<div id="{lineage_anchor_of(predictor)}">{steps}</div></details>')
    return "\n".join(shown)


def _lineage_item(entry: LineageEntry, links: ReportLinks) -> str:
    """One step of a Lineage: its title, the column it made, its reason, the columns it was
    made from, its Decision and its evidence."""
    title = links.step_titles.get(entry.step, entry.step.replace("_", " "))
    if entry.decision_id is not None and entry.decision_id.startswith("interaction:"):
        title = "Models step"
    left = ""
    if entry.left_as_it_was:
        left = " (left as it was)"
    decision = ""
    if entry.decision_id is not None:
        decision = f" Decision: <code>{page.escaped_text(entry.decision_id)}</code>"
        if entry.accepted_in_bulk:
            decision += ", accepted in bulk"
        decision += "."
    evidence = ""
    if entry.artifact_id in links.artifacts:
        evidence = f" Evidence: {citation_chips([entry.artifact_id], links)}"
    elif entry.artifact_id is not None:
        evidence = (f" Evidence: <code>{page.escaped_text(entry.artifact_id)}</code>, in the "
                    "Data packet of the run that made it.")
    return (f"<li><b>{page.escaped_text(_capitalised(title))}</b>{left}, making "
            f"<code>{page.escaped_text(entry.column)}</code>: "
            f"{page.escaped_text(entry.reason.rstrip('.'))}. Made from "
            f"{page.escaped_text(', '.join(entry.raw_columns))}.{decision}{evidence}</li>")


def _what_it_read_html(inputs: StepInputs, links: ReportLinks,
                       rows_dropped: list[tuple[str, int, int, str]]) -> str:
    """What every Report shows: what the run read, the rows dropped at each step
    and why, every Decision, every sample with its size and seed, and how many times the
    Confirmation part was opened."""
    return (f"<p>{_read_text(inputs)}</p>"
            f"<h3>Rows dropped</h3>{_rows_dropped_html(inputs, rows_dropped)}"
            f"<h3>Every Decision</h3>{_decisions_html(inputs)}"
            f"<h3>Samples</h3>{_samples_html(inputs, links)}"
            f"<h3>The Confirmation part</h3>{_openings_html(links)}")


def _rows_dropped_html(inputs: StepInputs, rows_dropped: list[tuple[str, int, int, str]]
                       ) -> str:
    """A table of each drop of rows: each Cleaning script's, then `rows_dropped`."""
    drops = []
    for _, result in _results_of(inputs):
        for script in result.cleaning_scripts:
            drops.append((f"Cleaning script {script.file_name}", script.rows_in,
                          script.rows_out, f"dropped by the Cleaning script for "
                          f"{script.raw_source}; its code says why"))
    drops += rows_dropped
    if not drops:
        return "<p>No step of this run reported dropping a row.</p>"
    table = pd.DataFrame(drops, columns=["step", "rows in", "rows out", "why"])
    table.insert(3, "rows dropped", table["rows in"] - table["rows out"])
    return f'<div class="table-scroll">{page.data_table(table)}</div>'


def _decisions_html(inputs: StepInputs) -> str:
    """A table of every Decision the Run file holds, and how many were accepted in bulk."""
    decisions = [decision_of(proposal_id, inputs)
                 for proposal_id in inputs.run_file.get("decisions", {})]
    if not decisions:
        return "<p>No Decision has been made in this run.</p>"
    rows = []
    for decision in decisions:
        new_value = ""
        if decision.answer == "change":
            new_value = _value_text(decision.new_value)
        how = "one by one"
        if decision.made_in_bulk:
            how = "in bulk, by run.accept_all()"
        if decision.stale:
            how += "; stale, asked again"
        rows.append((decision.proposal_id, decision.answer, new_value, decision.reason,
                     decision.date, how))
    table = pd.DataFrame(rows, columns=["Proposal", "answer", "new value", "reason", "date",
                                        "how"])
    bulk = len([decision for decision in decisions if decision.made_in_bulk])
    verb = "were"
    if bulk == 1:
        verb = "was"
    return (f'<div class="table-scroll">{page.data_table(table)}</div>'
            f"<p>{count_of(bulk, 'Decision')} {verb} accepted in bulk, by "
            "<code>run.accept_all()</code>.</p>")


def _samples_html(inputs: StepInputs, links: ReportLinks) -> str:
    """Each sample a step drew, with its step, size, population, method and seed."""
    items = []
    for name, result in _results_of(inputs):
        title = links.step_titles.get(name, name.replace("_", " "))
        for sample in result.samples:
            items.append(f"<li>{page.escaped_text(_capitalised(title))} step: "
                         f"{page.escaped_text(sample_size_text(sample))}</li>")
    if not items:
        return "<p>No step drew a sample: each read every row it names.</p>"
    return f"<ul>{''.join(items)}</ul>"


def _openings_html(links: ReportLinks) -> str:
    """How many times the Confirmation part was opened for each Target or Batch folder, with
    a notice where it was opened more than the once it is meant for."""
    if OPENINGS_ID not in links.artifacts:
        return "<p>The runner's record of the Confirmation part wasn't given.</p>"
    openings = links.artifacts[OPENINGS_ID].data
    if len(openings) == 0:
        return "<p>The Confirmation part was not opened in this run.</p>"
    shown = []
    for piece, count in openings["piece"].value_counts(sort=False).items():
        times = count_of(int(count), "time")
        if count > 1:
            shown.append(f'<p class="notice">For {page.escaped_text(str(piece))}, the '
                         f"Confirmation part was opened {times}. It is meant to be opened "
                         "once, to confirm: a score from a later opening may follow choices "
                         "made after seeing the first, so it can't be read as a fair "
                         "check.</p>")
        else:
            shown.append(f"<p>For {page.escaped_text(str(piece))}, the Confirmation part was "
                         f"opened {times}.</p>")
    return "".join(shown) + citation_chips([OPENINGS_ID], links)


def _run_summary_html(links: ReportLinks) -> str:
    """The Run summary, from the runner's record: how many lines and sittings it holds, then
    every line, collapsed, each in words (`_run_summary_table`), and each size the stated
    costs name with what it counts; what the search cost beside what it bought, where it ran
    (`_search_cost_html`); and the software that ran."""
    lines_html = "<p>The runner's Run summary wasn't given.</p>"
    if RUN_SUMMARY_ID in links.artifacts:
        artifact = links.artifacts[RUN_SUMMARY_ID]
        lines = artifact.data
        sittings = count_of(lines["sitting"].nunique(), "sitting")
        shown = replace(artifact, data=_run_summary_table(lines))
        line_count = count_of(len(lines), "line")
        opened = page.collapsed(f"Open the {line_count} of the Run summary",
                                artifact_table_html(shown))
        sizes = "".join(f"<li><code>{page.escaped_text(name)}</code>: "
                        f"{page.escaped_text(meaning)}</li>"
                        for name, meaning in sizes_named(lines["big_o"].tolist()))
        lines_html = (
            "<p>When each step of this run started and ended, how long it took and Python's "
            f"memory peak while it ran: one line for each piece of each step, {line_count} in "
            f"{sittings}. Each line also shows the step's stated cost, the Toolbox's own big O "
            "formula for its work, filled in with this run's sizes, and the operations that "
            "formula estimates. The seconds show what happened in this run. For a larger "
            "run, use the sizes in each formula to see how its work changes. A step whose "
            "formula needs a size the Toolbox couldn't read names that size as not known, and "
            f"its operations aren't counted.</p>{opened}")
        if sizes:
            lines_html += f"<p>The sizes the stated costs name:</p><ul>{sizes}</ul>"
    versions = "".join(f"<li>{page.escaped_text(name)}: {page.escaped_text(version)}</li>"
                       for name, version in software_versions())
    return f"{lines_html}{_search_cost_html(links)}<h3>Software</h3><ul>{versions}</ul>"


def _search_cost_html(links: ReportLinks) -> str:
    """What the search cost beside what it bought, its warning first as a notice where it went
    past its budget; empty where no search ran."""
    if SEARCH_COST_ID not in links.artifacts:
        return ""
    artifact = links.artifacts[SEARCH_COST_ID]
    warning = search_cost_warning(artifact)
    notice = ""
    if warning is not None:
        notice = f'<p class="notice">{page.escaped_text(warning)}</p>'
    return f"<h3>The search</h3>{notice}{artifact_table_html(artifact)}"


def _run_summary_table(lines: pd.DataFrame) -> pd.DataFrame:
    """The Run summary's lines as the page shows them: each step by its title, each sitting
    and count of work in words, and its rows by columns together, or "no Clean dataset read"
    where a piece read none (prepare reads Raw data). A loop over pieces, one line each."""
    return pd.DataFrame([_run_summary_cells(line) for line in lines.to_dict("records")])


def _run_summary_cells(line: dict[str, object]) -> dict[str, object]:
    """One line of the Run summary, `line`, as the page shows it."""
    size = "no Clean dataset read"
    if line["rows"] != 0:
        size = f"{number_text(line['rows'])} × {number_text(line['columns'])}"
    return {"Step": line["title"], "Piece": line["piece"],
            "Sitting": f"sitting {line['sitting']}", "Start (UTC)": line["start"],
            "End (UTC)": line["end"],
            "Seconds": page.HtmlCell(html=duration_text(line["seconds"], None),
                                     css_class="num"),
            "Memory peak (MiB)": line["memory_peak_mib"], "Rows × columns": size,
            "Stated cost": line["big_o"], "Operations": operations_text(line["operations"])}


def _ledger_html(entries: list[LedgerEntry], links: ReportLinks,
                 method_entries: dict[str, str], context: dict[str, tuple[str, str]]) -> str:
    """The Test ledger: every test the run made, whether the Report shows its result or not,
    each with its method's guide link, its numbers and n, and each Run plan warning with the
    reason its Decision gave."""
    if not entries:
        return "<p>The run made no test.</p>"
    rows = [_ledger_row(entry, links, method_entries, context.get(entry.method))
            for entry in entries]
    methods = {entry.method for entry in entries}
    shared = "".join(f"<p>{page.escaped_text(short)} means {page.escaped_text(method)}. "
                     f"{page.escaped_text(note)}</p>"
                     for method, (short, note) in context.items() if method in methods)
    row_classes = [_ledger_row_class(entry) for entry in entries]
    table = page.data_table(pd.DataFrame(rows), row_classes=row_classes,
                            row_ids=links.ledger_row_ids, table_class="ledger")
    return ("<p>Every test the run made, whether the Report shows its result or not, and each "
            "Run plan warning with the reason its Decision gave. A test not shown is one no "
            "claim rests on; it was not left out for its p-value. Where an adjustment was "
            f"made, the adjusted p-value allows for the tests in its family: "
            f"{guide_link('holm', links)} for declared hypotheses and "
            f"{guide_link('benjamini-hochberg', links)} for exploratory tests.</p>{shared}"
            f'<div class="table-scroll">{table}</div>')


def _ledger_row_class(entry: LedgerEntry) -> str:
    """A Test ledger row's class: a row with an estimate or a p-value shows numbers."""
    if entry.estimate is not None or entry.p_value is not None:
        return "ledger-row numbers"
    return "ledger-row"


def _ledger_row(entry: LedgerEntry, links: ReportLinks, method_entries: dict[str, str],
                context: tuple[str, str] | None,
                ) -> dict[str, page.HtmlCell]:
    """One row of the Test ledger, each cell its HTML, by its column; a row with an estimate
    or a p-value says its n."""
    n_cell = page.HtmlCell(html="")
    if entry.n is not None:
        n_cell = page.HtmlCell(html=f"n = {number_text(entry.n)}", css_class="n")
    estimate = ""
    if entry.estimate is not None:
        estimate = number_text(entry.estimate)
    if entry.interval is not None:
        low, high = entry.interval
        interval = f"{number_text(low)} to {number_text(high)}"
        if direction_of(entry.interval) != TWO_SIDED:
            interval = one_sided_text(entry.interval, links.level)
        estimate += f" ({interval})"
    target = ""
    if entry.target is not None:
        target = page.escaped_text(entry.target)
    shown = "Not shown"
    if entry.shown:
        shown = "Shown"
    short, note = entry.method, entry.note
    if context is not None:
        label, common = context
        if not entry.shown:
            short = label
        note = note.removesuffix(f". {common}")
    return {"Target": page.HtmlCell(html=target),
            "Method": _ledger_method_cell(entry.method, links, method_entries, short),
            "Columns": page.HtmlCell(html=_columns_html(entry.columns, links)),
            "n": n_cell,
            f"Estimate ({level_words(links.level, 'CI')})": page.HtmlCell(
                html=page.escaped_text(estimate)),
            "p": page.HtmlCell(html=_p_text(entry.p_value)),
            "p, adjusted": page.HtmlCell(html=_p_text(entry.adjusted_p_value)),
            "In the Report": page.HtmlCell(html=shown),
            "Note": page.HtmlCell(html=page.escaped_text(note))}


def _ledger_method_cell(method: str, links: ReportLinks, method_entries: dict[str, str],
                        label: str,
                        ) -> page.HtmlCell:
    """The ledger's method cell: the method linking its guide entry; a data check, which
    records a Decision rather than a test, saying so; a method with no entry, unlinked."""
    if method in DATA_CHECKS:
        return page.HtmlCell(html=f"{page.escaped_text(method)}: a check on a column's role, "
                                  "not a test")
    entry = method_entries.get(method, method)
    if entry not in links.guide_titles:
        return page.HtmlCell(html=page.escaped_text(label), css_class="method")
    return page.HtmlCell(html=f'<a href="#{anchor_of(entry)}">{page.escaped_text(label)}</a>',
                         css_class="method")


def _p_text(p_value: float | None) -> str:
    """An escaped p-value in a ledger cell, empty where there is none."""
    if p_value is None:
        return ""
    return page.escaped_text(p_value_text(p_value, label=False))


def _methods_html(linked: list[str], links: ReportLinks) -> str:
    """Copy the linked Statistics guide entries in first-use order from the version that ran."""
    names = [name for name in dict.fromkeys(linked) if name in links.guide_titles]
    if not names:
        return "<p>This Report links no Statistics guide entry.</p>"
    entries = "\n".join(entries_of(names))
    opened = page.collapsed(f"Open the {count_of(len(names), 'explanation')}", entries)
    return ("<p>Each method and idea this Report links, copied from the Statistics guide when "
            "the Report was written, so it matches the version of the Toolbox that ran.</p>"
            f"{opened}")
