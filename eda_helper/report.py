"""Shared Report content built from the run's saved results and Artifacts.

Each Workflow returns a ReportPlan. The publisher uses it to assemble the overview,
Topics and Evidence library. These helpers render claims, Proposals, figures,
requested graphs and evidence, escaping names from the data and Run file.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from itertools import chain
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from . import page
from .artifacts import packet_path_of
from .cache import read_column_index
from .charts_distributions import Chart, DrawnFor
from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, open_clean_dataset, rows_in_parts
from .effect_sizes import TWO_SIDED, bound_text, direction_of
from .graph_menu import (
    REQUEST_ID_TABLE_PREFIX,
    columns_of,
    datasets_requests_read,
    graph_chart,
    request_of,
)
from .guide import ANCHOR_PREFIX, PAGE, anchor_of
from .intervals import confidence_of, level_text
from .lineage import decision_in, read_lineage, run_lineage_of
from .paths import PACKET_FOLDER
from .records import GRAPH_REQUEST, ArtifactData, Claim, Decision, GraphRequest, LedgerEntry
from .records import LineageEntry, Proposal, StepInputs, StepResult
from .records import ExposureScope
from .report_claims import NumberClaim
from .report_overview import Finding, WrittenFinding
from .report_pages import PageAssets, Section, page_filename
from .refusals import Refused, refuse
from .run_file import (LATER_KEYS, MODEL_GRAPH_KIND, MOST_GRAPHS, one_clean_dataset,
                       refuse_beyond_training, target_units_of)
from .run_summary import ARTIFACT_ID as RUN_SUMMARY_ID
from .rules import sentence_of
from .suite_tests import STANDARD_TESTS, TESTS, ledger_id_of, ledger_note_of
from .text import number_text, p_value_text
from .wording import count_of, joined_as_list, level_words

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
# The seed of whatever a requested graph samples, such as a hexbin's dots, so a Report built
# again draws the same.
REQUEST_SEED = 0
# The words before the list of Graph requests the Report couldn't draw, each with why.
NOT_DRAWN_HEADING = "Not drawn, and why"
# The id of the JSON block listing the page's data names and Predictors.
NAMES_ID = "report-names"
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
# Local links resolved by the Evidence library.
RAIL_LINK = re.compile(r'href="#([^"]+)"')
# The anchor of the section comparing this run with the earlier run its Run file names.
COMPARED_WITH = "compared-with"
TEST_TITLES = {row.name: row.title for row in [*TESTS, *STANDARD_TESTS]}
HOW_COMPUTED = "How this was computed"
# A guide entry's heading on the guide's page, after its anchor.
GUIDE_HEADING = re.compile(rf'<section id="{ANCHOR_PREFIX}([^"]+)"><h2>(.*?)</h2>')
GUIDE_LINK = re.compile(rf'href="#{ANCHOR_PREFIX}([^"]+)"')
# A character an anchor can't hold as it is: anything but a letter, a digit or "-".
NOT_IN_AN_ANCHOR = re.compile(r"[^A-Za-z0-9-]")
# The library page's section of what the run read and decided.
_LIBRARY_INPUTS = f"{page_filename('library', 1)}#inputs"

# The Report's own CSS, after the page module's: claims and their badges, Proposals, notices,
# the Test ledger, the Methods appendix, the Analyst notes, and each page's one control listing
# the notes not written yet, which shows on screen and never in print.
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
    # The publisher writes each drawing to the Data packet once, by its id.
    drawn: dict[str, Chart] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class ReportPlan:
    """A Workflow's opening findings, evidence and held-out results made available.

    Supply drawings alongside their requests for the gallery. Use links for other
    drawings and to share the Workflow's Predictor names with the Evidence library.
    Keep material qualifications in plain text for selective sharing. Record the
    Topics represented together in a single Artifact in artifact_topics. Where the
    findings leave out some of the run's declared tests, `declared_tests_left_out` says how
    many, for the overview to say so.
    """

    context: str
    opening: str = ""
    css: list[str] = field(default_factory=list)
    data_names: list[str] = field(default_factory=list)
    findings: tuple[Finding | WrittenFinding, ...] = ()
    previews: tuple[ExposureScope, ...] = ()
    inapplicable: dict[str, str] = field(default_factory=dict)
    links: ReportLinks | None = None
    graphs: tuple[tuple[GraphRequest, Chart], ...] = ()
    graph_seconds: float | None = None
    extra_topics: dict[str, tuple[str, ...]] = field(default_factory=dict)
    method_entries: dict[str, str] = field(default_factory=dict)
    rows_dropped: list[tuple[str, int, int, str]] = field(default_factory=list)
    lineage: list[LineageEntry] | None = None
    qualifications: tuple[str, ...] = ()
    artifact_topics: dict[str, tuple[str, ...]] = field(default_factory=dict)
    declared_tests_left_out: int = 0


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


def plan_of(inputs: StepInputs, links: ReportLinks, scope: str, notices: str,
            levels: tuple[int, ...] = (), **fields: object) -> ReportPlan:
    """A Workflow's ReportPlan whose context is its `scope`, a paragraph of plain text that is
    also its one qualification, and whose opening is that context, the notices every Topic
    selection keeps (`topic_notices`), then the Graph requests' `notices`; the plan's other
    fields are `fields`. A Workflow whose intervals are not at the run's level passes the
    levels they are at, in percent such as 80 and 95, as `levels`."""
    context = f"<p>{scope}</p>"
    opening = f"{context}{topic_notices(inputs, links, levels)}{notices}"
    return ReportPlan(context=context, qualifications=(scope,), links=links,
                      opening=opening, **fields)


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


def source_sentence(read: str, source_id: str) -> str:
    """A graph's caption's sentence on the step Artifact it was `read` from ("Drawn",
    "Counted", "Bins"): its id, and where its file is among the figure's Data packet links,
    after the graph's own."""
    return f"{read} from {source_id}, its file listed after the graph's own under Data packet."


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


def results_of(inputs: StepInputs) -> dict[str, StepResult]:
    """Each step's result, by its step's name, in step order, the runner's record left out."""
    return {name: result for name, result in inputs.earlier.items() if name != RUN_RECORD}


def steps_lineage(inputs: StepInputs) -> list[LineageEntry]:
    """Every Lineage entry the run's steps returned, in step order."""
    return list(chain.from_iterable(
        result.lineage_entries for result in results_of(inputs).values()))


def decided_lineage(inputs: StepInputs, *, changing_no_column: tuple[str, ...] = ()
                    ) -> list[LineageEntry]:
    """The run's Lineage as the runner writes it into the Clean dataset and the run's
    `lineage.json` (`lineage.run_lineage_of`), from the steps' results and the Run file's
    Decisions; a Decision on a Proposal in `changing_no_column` changes no column."""
    lineage, _ = run_lineage_of(results_of(inputs), inputs.run_file.get("decisions", {}),
                                changing_no_column=changing_no_column)
    return lineage


def clean_folder_of(inputs: StepInputs) -> Path:
    """The folder of the one Clean dataset an experiment or forecast run read, as
    `folder_lineage` takes it."""
    return inputs.study_folder / one_clean_dataset(inputs.run_file)


def folder_lineage(folders: Iterable[Path]) -> list[LineageEntry]:
    """The Lineage of each Clean dataset or Derived set in `folders`, as its folder holds it,
    in their order: what a run that changes no column shows, and what the run read before its
    own steps."""
    return list(chain.from_iterable(read_lineage(folder)[0] for folder in folders))


def reasons_of(inputs: StepInputs) -> list[str]:
    """Each Decision's reason, in the person's own words."""
    return [str(decision["reason"]) for decision in inputs.run_file["decisions"].values()]


def claims_of(inputs: StepInputs) -> list[Claim]:
    """Every claim the run's steps made, in step order."""
    claims = []
    for result in results_of(inputs).values():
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
    for result in results_of(inputs).values():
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


def columns_html(columns: list[str], links: ReportLinks) -> str:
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
    numbers = claim_numbers(claim, links.level, p_value, effect_label)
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
            f"{assumptions_html(claim.assumptions)}{greyed}"
            f'<p class="claim-links"><span class="method">Method: {methods}</span>. '
            f"Evidence: {citation_chips(claim.citations, links)}{test_link}</p></div>")


def ledger_link(ledger_id: str, links: ReportLinks) -> str:
    """A link to the Test ledger row `ledger_id`."""
    return page.link_html(f"#{links.ledger_anchors[ledger_id]}", "Test ledger row")


def _claim_test_of(claim: Claim, links: ReportLinks) -> tuple[str, str]:
    """A Claim's Test ledger link and p-value sentence where it names a test."""
    ledger_id = claim.ledger_id
    if ledger_id is None or ledger_id not in links.ledger:
        return "", ""
    return (f" {ledger_link(ledger_id, links)}.",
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


def claim_numbers(claim: Claim, level: float, p_value: str,
                   effect_label: str = "Effect") -> str:
    """A claim's numbers: its effect in business units first, then standardized, its
    estimate only where it is neither, its interval at confidence `level` beside whichever
    shows the estimate, then its n. A tested Claim ends with the interval, n and the ledger's
    p-values."""
    parts, estimate_part = _claim_effects(claim)
    sample = f'<span class="n">n = {number_text(claim.n)}</span>'
    if claim.interval is not None and estimate_part is not None:
        low, high = claim.interval
        interval = (f"{level_words(level, 'interval')} {number_text(low)} to "
                    f"{number_text(high)}")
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


def assumptions_html(assumptions: dict[str, bool]) -> str:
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
    return f", for {columns_html(columns, links)}"


def _change_text(change: dict[str, object]) -> str:
    """A Proposal's change as plain text: "transform = log; base = 10"."""
    return "; ".join(f"{key} = {value_text(value)}" for key, value in change.items())


def value_text(value: object) -> str:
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
        answer = f"Changed to {page.escaped_text(value_text(decision.new_value))}"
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
    """Show the inline drawing where supplied, keeping the full graph in the packet, and the
    data it draws: its own table, or, where it made none, its Artifact's data's."""
    artifact = chart.artifact
    inline = artifact if chart.inline_svg is None else replace(artifact, svg=chart.inline_svg)
    table = chart.data_table or page.data_table(artifact.data)
    return page.figure(inline, page.escaped_text(method), files, table, chart.source_line)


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
    link = page.link_html(page.packet_href(data_file), data_file.rsplit('/', 1)[-1])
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


def target_sections(bodies: list[tuple[str, str]]) -> list[Section]:
    """One section per Target, each `(target, body)` with its body's HTML, after an index of
    them all."""
    links = "".join(f"<li>{page.link_html(f'#{target_anchor_of(target)}', target)}</li>"
                    for target, _ in bodies)
    index = Section(key="targets", label="Targets",
                    finding=f"<p>Each Target has its own section:</p><ol>{links}</ol>")
    return [index, *(Section(key=target_anchor_of(target), label=f"Target: {target}",
                             finding=body) for target, body in bodies)]


def section(key: str, heading: str, body: str, *, of: str | None = None,
            headline: NumberClaim | None = None, graph: str = "") -> Section:
    """A section of a Workflow's Topic, its `key` unique in the Topic, with its `headline`
    and its essential `graph` where it has them; one about a single Target or dataset, `of`,
    is keyed after its anchor and headed by its name."""
    if of is not None:
        key, heading = f"{target_anchor_of(of)}-{key}", f"{of} — {heading}"
    return Section(key=key, label=heading, finding=body, headline=headline, graph=graph)


# --- The page -------------------------------------------------------------------------------


def page_assets(css: list[str], links: ReportLinks, names: str = "") -> PageAssets:
    """Include shared and chart styles once, even when drawings share a frame."""
    chart_css = chain.from_iterable(chart.css for chart in links.drawn.values())
    pieces = list(dict.fromkeys([*css, *chart_css, page.CAUSAL_GRAPH_CSS, REPORT_CSS]))
    return PageAssets(css=pieces, artifacts=links.artifacts, names=names)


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


def _requested_chart(request: GraphRequest, inputs: StepInputs, links: ReportLinks,
                     drawn_for: DrawnFor) -> Chart:
    """The graph `request` asks for, drawn from the run table it names or the columns it
    names; refused where it can't be drawn."""
    refuse_beyond_training(inputs.run_file, request.kind, request.parts)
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
        keep = rows_in_parts(split, request.parts)
    else:
        part = open_clean_dataset(folders[0], [PART_COLUMN])[PART_COLUMN]
        keep = part.isin(request.parts).to_numpy()
    positions = np.flatnonzero(keep)
    return {column: series.iloc[positions].reset_index(drop=True)
            for column, series in opened_columns.items()}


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


def topic_notices(inputs: StepInputs, links: ReportLinks, levels: tuple[int, ...] = ()) -> str:
    """Overview context and warnings that must survive any Topic selection, among them the
    line on the intervals' level. That is the run's level, unless a Workflow passes the
    percent `levels` its intervals are at instead."""
    return (f"{_objective_html(inputs)}{_confidence_html(inputs, links, levels)}"
            f"{_open_proposals_notice(inputs)}"
            f"{_reopened_notice(links)}")


def _objective_html(inputs: StepInputs) -> str:
    question = inputs.run_file.get("objective", {}).get("question", "")
    if not question:
        return ""
    return f"<p><b>The Objective:</b> {page.escaped_text(question)}</p>"


def _confidence_html(inputs: StepInputs, links: ReportLinks, levels: tuple[int, ...]) -> str:
    if "objective" not in inputs.run_file:
        return ""
    if levels:
        stated = joined_as_list([level_text(level / 100) for level in levels], "or")
        return f"<p>Each interval in this Report names its level, {stated}.</p>"
    return f"<p>{page.escaped_text(_level_sentence(links.level))}</p>"


def _level_sentence(level: float) -> str:
    """The overview's interval level and corresponding hypothesis test cutoff."""
    return (f"Every interval here is a {level_words(level, 'interval')}. Hypothesis tests are "
            f"{level_words(level, 'judged')}.")


def _open_proposals_notice(inputs: StepInputs) -> str:
    """Name open Proposals and link to the Decisions in the Evidence library."""
    open_ids = [proposal.id for proposal in proposals_of(inputs)
                if _is_open(decision_of(proposal.id, inputs))]
    if not open_ids:
        return ""
    named = ", ".join(page.escaped_text(key) for key in open_ids)
    named = f"{named}. See {page.link_html(_LIBRARY_INPUTS, 'Decisions so far')}"
    return (f'<p class="notice">{count_of(len(open_ids), "Proposal")} still open, each '
            f"waiting for a Decision: {named}.</p>")


def _reopened_notice(links: ReportLinks) -> str:
    """A notice when the Confirmation part was opened more than once for any piece, pointing
    to where that is told; empty otherwise."""
    if OPENINGS_ID not in links.artifacts:
        return ""
    counts = links.artifacts[OPENINGS_ID].data["piece"].value_counts()
    if not (counts > 1).any():
        return ""
    return ('<p class="notice">The Confirmation part was opened more than once, so a score '
            'read from it may not be a fair check: see '
            f"{page.link_html(_LIBRARY_INPUTS, 'What the run read, dropped and decided')}.</p>")


def _is_open(decision: Decision | None) -> bool:
    """Whether a Proposal with `decision` waits for one: it has none, or a stale one."""
    return decision is None or decision.stale


