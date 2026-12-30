"""The Report plan, shared links, sections and page notices.

Each Workflow returns a ReportPlan. The publisher uses it to assemble the overview,
Topics and Evidence library.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import chain

from . import page, report_results
from .artifacts import packet_path_of
from .charts_distributions import Chart
from .guide import ANCHOR_PREFIX, PAGE, anchor_of
from .intervals import confidence_of, level_text
from .run_log.lineage import is_open
from .paths import PACKET_FOLDER
from .records import (
    ArtifactData, ExposureScope, GraphRequest, LedgerEntry, LineageEntry, LogRow, StepInputs,
)
from .report_claims import NumberClaim
from .report_overview import Finding, WrittenFinding
from .report_pages import PageAssets, Section, page_filename
from .run_file import LATER_KEYS, target_units_of
from .run_summary import ARTIFACT_ID as RUN_SUMMARY_ID
from .suite_tests import ledger_id_of
from .wording import count_of, joined_as_list, level_words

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
# The runner supplies each shared Target's paired difference, where `compare_with` names an
# earlier run (`comparing.PairedLoader`).
PAIRED_SECTION = "load_paired_targets"
# Local links resolved by the Evidence library.
RAIL_LINK = re.compile(r'href="#([^"]+)"')
# The anchor of the section comparing this run with the earlier run its Run file names.
COMPARED_WITH = "compared-with"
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
    size of each test's adjustment family. The publisher adds the run's `workflow`, its run
    log, `log`, None where the run holds none, and `scripts`, the Data packet's files that make
    a model again and that predict new rows with it, by the model's identifier. `no_script` says
    why each model, or script of a run's estimates, that should have a script has none, as the
    end of a sentence: by the packet's folder the script would be in, then by its name."""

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
    workflow: str = ""
    log: list[LogRow] | None = None
    scripts: dict[str, list[str]] = field(default_factory=dict)
    # The writer of each kind of script fills in its own folder's, as it writes them.
    no_script: dict[str, dict[str, str]] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class ReportPlan:
    """A Workflow's opening findings, evidence and held-out results made available.

    Supply drawings alongside their requests for the gallery. Use links for other
    drawings and to share the Workflow's Predictor names with the Evidence library.
    Keep material qualifications in plain text for selective sharing. Record the
    Topics represented together in a single Artifact in artifact_topics. Where the
    findings leave out some of the run's declared tests, `declared_tests_left_out` says how
    many, for the overview to say so. Where they are the first of more results of their kind,
    `findings_left_out` says of how many, and where the rest are.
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
    findings_left_out: str = ""


# The confidence level of a Report not handed the Objective (a prepare run's), whose page
# names no interval of its own: the Run file's default.
DEFAULT_LEVEL = LATER_KEYS["section_keys"]["objective"]["confidence"]


def links_of(inputs: StepInputs, predictors: list[str]) -> ReportLinks:
    """What the Report's parts link to, from `inputs`, as a Report function is given them:
    every Artifact of every result, the runner's record included; `predictors`, each of which
    the page gives a Lineage; the step titles the runner's record holds; and the titles of
    the Statistics guide's entries; what each graph's Source line names
    (`report_figures.drawn_from`); and the run's confidence level, where the Objective is
    handed over."""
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


# --- Anchors and links ------------------------------------------------------------------------


def _ledger_links_of(inputs: StepInputs
                     ) -> tuple[dict[str, LedgerEntry], dict[str, str], list[str],
                                dict[str, int]]:
    """Each named ledger row, its HTML anchor in ledger order, and its adjustment size."""
    claimed_ids = {claim.ledger_id for claim in report_results.claims_of(inputs)
                   if claim.ledger_id is not None}
    entries = report_results.ledger_entries_of(inputs)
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
    each model, the held-out Period effects of each search, the pairs tried for a dependence and
    the dependences made again are adjusted per table.
    """
    table = None
    if entry.artifact_id is not None and entry.artifact_id.startswith(
            ("table:segments-", "table:held-out-effects-", "table:interaction-candidates-",
             "table:effect-dependence-", "table:dependence-confirmation-")):
        table = entry.artifact_id
    return entry.family, entry.target, table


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


def guide_links(entries: Sequence[str], links: ReportLinks) -> str:
    """A sentence's closing links to the Statistics guide's `entries`, as a method."""
    named = ", ".join(guide_link(entry, links) for entry in entries)
    return f'<span class="method">The Statistics guide explains: {named}</span>.'


def available_guide_links(entries: Sequence[str], links: ReportLinks) -> str:
    """Link just the entries present in this version of the Statistics guide."""
    available = [entry for entry in entries if entry in links.guide_titles]
    return guide_links(available, links) if available else ""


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


def evidence_html(artifact_ids: list[str], links: ReportLinks) -> str:
    """A paragraph of the Citation chips of `artifact_ids`, each opening its Data packet
    file."""
    return f"<p>Evidence: {citation_chips(artifact_ids, links)}</p>"


def ledger_link(ledger_id: str, links: ReportLinks) -> str:
    """A link to the Test ledger row `ledger_id`."""
    return page.link_html(f"#{links.ledger_anchors[ledger_id]}", "Test ledger row")


def proposal_anchor_of(proposal_id: str) -> str:
    """The anchor of the Proposal `proposal_id` where it shows, such as
    "proposal-type_3a_site"."""
    return f"proposal-{_anchor_text(proposal_id)}"


# --- The page -------------------------------------------------------------------------------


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


def page_assets(css: list[str], links: ReportLinks, names: str = "") -> PageAssets:
    """Include shared and chart styles once, even when drawings share a frame."""
    chart_css = chain.from_iterable(chart.css for chart in links.drawn.values())
    pieces = list(dict.fromkeys([*css, *chart_css, page.CAUSAL_GRAPH_CSS, REPORT_CSS]))
    return PageAssets(css=pieces, artifacts=links.artifacts, names=names)


def topic_notices(inputs: StepInputs, links: ReportLinks, levels: tuple[int, ...] = (), *,
                  other_intervals: str = "") -> str:
    """Overview context and warnings that must survive any Topic selection, among them the
    line on the intervals' level. That is the run's level, unless a Workflow passes the
    percent `levels` its intervals are at instead; `other_intervals`, where given, is a
    sentence on those of another kind."""
    return (f"{_objective_html(inputs)}"
            f"{_confidence_html(inputs, links, levels, other_intervals)}"
            f"{_open_proposals_notice(inputs)}"
            f"{_reopened_notice(links)}")


def _objective_html(inputs: StepInputs) -> str:
    question = inputs.run_file.get("objective", {}).get("question", "")
    if not question:
        return ""
    return f"<p><b>The Objective:</b> {page.escaped_text(question)}</p>"


def _confidence_html(inputs: StepInputs, links: ReportLinks, levels: tuple[int, ...],
                     other_intervals: str) -> str:
    if "objective" not in inputs.run_file:
        return ""
    if levels:
        stated = joined_as_list([level_text(level / 100) for level in levels], "or")
        return f"<p>Each interval in this Report names its level, {stated}.</p>"
    said = f"{_level_sentence(links.level)} {other_intervals}".rstrip()
    return f"<p>{page.escaped_text(said)}</p>"


def _level_sentence(level: float) -> str:
    """The overview's interval level and corresponding hypothesis test cutoff."""
    return (f"Every interval here is a {level_words(level, 'interval')}. Hypothesis tests are "
            f"{level_words(level, 'judged')}.")


def _open_proposals_notice(inputs: StepInputs) -> str:
    """Name open Proposals and link to the Decisions in the Evidence library."""
    open_ids = [proposal.id for proposal in report_results.proposals_of(inputs)
                if is_open(report_results.decision_of(proposal.id, inputs))]
    if not open_ids:
        return ""
    named = ", ".join(page.escaped_text(key) for key in open_ids)
    named = f"{named}. See {page.link_html(_LIBRARY_INPUTS, 'Decisions so far')}"
    stands = "it" if len(open_ids) == 1 else "them"
    return (f'<p class="notice">{count_of(len(open_ids), "Proposal")} still open, for a later '
            f"run: {named}. The results here stand without {stands}.</p>")


def _reopened_notice(links: ReportLinks) -> str:
    """A notice when the Confirmation part was opened more than once for any piece, pointing
    to where that is told; empty otherwise."""
    if report_results.OPENINGS_ID not in links.artifacts:
        return ""
    counts = links.artifacts[report_results.OPENINGS_ID].data["piece"].value_counts()
    if not (counts > 1).any():
        return ""
    return ('<p class="notice">The Confirmation part was opened more than once, so a score '
            'read from it may not be a fair check: see '
            f"{page.link_html(_LIBRARY_INPUTS, 'What the run read, dropped and decided')}.</p>")
