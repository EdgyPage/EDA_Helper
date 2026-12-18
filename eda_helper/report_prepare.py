"""Prepare Topics built from step results and the Clean dataset's saved Training summaries.

Evidence for the four Topics, each heading below held by one: the Data quality Topic holds the
Raw data and the Data quality heading; Data preparation holds each column, the Types form and
the transforms; Population and sampling holds the Split; and Before and after preparation holds
the heading of its own name:

- **The Raw data**: each source as read, with its rows and columns, and each Cleaning script
  that ran on it (`profile:raw-data` and `table:cleaning-scripts`, each with `-<folder>` per
  Batch folder).
- **Each column**: one card per column, those needing a Decision first (an open Proposal, then
  a Proposal that asked for the person's reason): its proposed against its decided type, its
  missing values by marker, the values that didn't read as its type with their counts, its
  distinct count, a category's levels drawn from its profile (the 10 with the most rows, then
  "Other"), a number's or a date's histogram drawn from its bins (`table:histograms`), a
  number's skew or a date's span, a link to its Lineage so far, and each Proposal
  on it, read-only, with its evidence and Decision (`profile:columns`,
  `table:column-summary`).
- **The Types form**, whole (`table:types-form`).
- **Data quality**: each data quality rule with its failing rows and what was done with them,
  the duplicate rows and repeated Unit keys found, the rows left out, and the step's
  Proposals (`table:quality-rules`, `profile:data-quality`).
- **The transforms**: each transform's table and Proposal (`table:power-transforms`,
  `table:date-columns`, `table:combinations`).
- **The Split**: the sentence on what its Confirmation score means, its Proposal with its
  parts' sizes and the rows its buffers cost, each part's rows and Units by stratum, its match
  checks and its merged strata (`table:split-coverage`, `-checks`, `-merges`).
- **Before and after preparation**: population counts and comparable Training distributions.

Its graphs draw each column's missing share (Data quality), every row of the Split by its
part, those left out of fitting and scoring among them, and each column's missing share in the
Raw beside the Clean Training rows, from the saved summaries (Before and after preparation).

The library adds rows dropped at each step and why, every Decision, every sample, run
times, and each Clean dataset column's Lineage. The Report computes nothing beyond what it
shows; each graph is drawn from an Artifact of the Data packet, and its caption links that
file.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import page, report, report_shared_topics
from .artifacts import artifact_id_of
from .charts_distributions import CSS as CHART_CSS, split_parts_chart
from .charts_findings import DOTS_CSS
from .charts_quality import missing_shares_chart
from .clean_dataset import PART_COLUMN, read_preparation_evidence
from .paths import RAW_FOLDER
from .records import ArtifactData, StepInputs
from .report_pages import Section, nothing_to_draw_note
from .report_prepare_cards import _columns_html, missing_shares_figure
from .report_prepare_shared import (
    _artifacts_of, _clean_dataset_columns, _clean_dataset_name, _profiles, _result, _sources_of,
)
from .report_prepare_types_and_split import (
    _kept_duplicates_html, _split_html, _transforms_html, _types_form_html,
)
from .report_shared_topics import Part
from .steps_prepare import (
    CLEANING_SCRIPTS_ID, DATA_QUALITY_ID, LEFT_OUT_COLUMN, PROFILE_ID, QUALITY_RULES_ID,
    RAW_PROFILE_ID, SPLIT_COVERAGE_ID, SPLIT_MERGES_ID,
)
from .text import number_text, percent_text
from .wording import count_of, joined_as_list


PREPARE_SCOPE = ("Prepare proposes changes and you decide. The checks describe the rows "
                 "in this run, and this run makes no claim. Where a graph draws a share "
                 "with its interval, the interval shows how precisely these rows measure "
                 "that share.")
PREPARE_CONTEXT = f"<p>{PREPARE_SCOPE}</p>"
# The ids of the Split's and Before and after preparation's essential graphs.
SPLIT_GRAPH_ID = "graph:split-parts"
IMPACT_GRAPH_ID = "graph:raw-and-clean-missing"

# The cards' CSS, after the shell's.
PREPARE_CSS = """\
.column-card{margin:14px 0;padding:6px 12px;border:1px solid var(--rule-faint);\
border-radius:8px}
.column-card h3{margin:6px 0}
.card-flag{font-weight:600}
.confirmation-sentence{font-weight:600}"""


def prepare_report(inputs: StepInputs) -> report.ReportPlan:
    """Plan the overview and library. Draw cards only when Data preparation is selected."""
    columns = _clean_dataset_columns(inputs)
    links = report.links_of(inputs, columns)
    graphs, notices, seconds = report.requested_graphs(inputs, links)
    evidence = register_preparation(_clean_folder(inputs), links)
    opening = _opening_html(inputs, links, columns, evidence)
    return report.ReportPlan(
        graph_seconds=seconds,
        graphs=graphs,
        extra_topics={request.artifact_id: ("data_preparation",) for request, _ in graphs},
        context=PREPARE_CONTEXT, qualifications=(PREPARE_SCOPE,),
        links=links, lineage=report.decided_lineage(inputs),
        findings=tuple(_principal_findings()), rows_dropped=_rows_dropped(inputs, links),
        data_names=_data_names(inputs, links), css=[*CHART_CSS, DOTS_CSS, PREPARE_CSS],
        opening=f"{opening}{report.topic_notices(inputs, links)}{notices}")


def _principal_findings() -> list[report.Finding]:
    """Prepare's Principal findings: none, as it makes no claim (PREPARE_SCOPE), so its
    overview says it has none. Each Workflow chooses what leads its Report in a function of
    this name."""
    return []


def data_quality(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Show source checks alongside the rows and rules they cover."""
    return report_shared_topics.data_quality([
        Part(key="raw-data", heading="The Raw data", body=_raw_data_html(inputs, links)),
        Part(key="data-quality", heading="Data quality",
             body=_data_quality_html(inputs, links), graph=missing_shares_figure(links))])


def data_preparation(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Trace changes to their rules, Proposals and Decisions."""
    columns = _clean_dataset_columns(inputs)
    quality = links.artifacts[DATA_QUALITY_ID].data
    exclusions = (f"<p>Of {number_text(quality['rows'])} rows checked, "
                  f"{number_text(quality['rows_left_out'])} were left out and "
                  f"{number_text(quality['rows_kept'])} kept. "
                  f"{report.citation_chips([DATA_QUALITY_ID], links)}</p>")
    rules = links.artifacts[QUALITY_RULES_ID]
    if len(rules.data):
        exclusions = f"{exclusions}{report.artifact_table_html(rules)}"
    exclusions = f"{exclusions}{_quality_decisions(inputs, links)}"
    lineage = ", ".join(report.predictor_link(column) for column in columns)
    return [Section(key="exclusions", label="Rows left out", finding=exclusions),
            Section(key="columns", label="Each column", finding=_columns_html(inputs, links)),
            Section(key="types-form", label="The Types form", finding=_types_form_html(links)),
            Section(key="transforms", label="The transforms",
                    finding=_transforms_html(inputs, links)),
            Section(key="changes", label="How each Clean dataset column was made",
                    finding=("<p>Select a column to see its Lineage in the library. It shows "
                          "what changed and why, with the evidence and your Decisions. "
                          f"{lineage}.</p>"))]


def population_and_sampling(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Describe the represented rows and the Split Decision."""
    return [Section(key="split", label="The Split", finding=_split_html(inputs, links),
                    graph=_split_figure(links))]


def _split_figure(links: report.ReportLinks) -> str:
    """Every row of the Split by its part, then those left out of fitting and scoring: the
    coverage table counts each part's rows but those, and its n every row."""
    coverage = links.artifacts[SPLIT_COVERAGE_ID]
    by_part = coverage.data.groupby("part", sort=False)["rows"].sum()
    rows_by_part = {str(part).capitalize(): int(rows) for part, rows in by_part.items()}
    chart = split_parts_chart(rows_by_part, coverage.n - sum(rows_by_part.values()),
                              LEFT_OUT_COLUMN, SPLIT_GRAPH_ID,
                              drawn_for=report.drawn_from(links, SPLIT_COVERAGE_ID))
    return report.add_figure(chart, links, sources=[coverage])


def _clean_folder(inputs: StepInputs) -> Path | None:
    name = _clean_dataset_name(inputs)
    if inputs.study_folder is None or name is None:
        return None
    return inputs.study_folder / name


def preparation_id(name: str) -> str:
    """The packet id of a Clean dataset's saved preparation history."""
    return artifact_id_of("profile:preparation", name)


def register_preparation(folder: Path | None, links: report.ReportLinks) -> str | None:
    """Freeze this dataset's preparation history in the packet before page reuse checks."""
    saved = None if folder is None else read_preparation_evidence(folder)
    if saved is None:
        return None
    key = preparation_id(folder.name)
    links.artifacts[key] = ArtifactData(
        id=key, kind="test result", title=f"Preparation history for {folder.name}",
        caption="Source counts, missing values, types, Cleaning scripts, quality rules, "
                "Decisions, the Split and Training summaries saved with the Clean dataset.",
        n=saved["clean_rows"], data=saved)
    links.made_by[key] = "clean_dataset_export"
    return key


def preparation_impact(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Compare Training distributions only where the saved history allows it."""
    name = _clean_dataset_name(inputs)
    key = preparation_id(name) if name is not None else None
    if key not in links.artifacts:
        key = None
    return [Section(key="distribution_shifts", label="Before and after preparation",
                    finding=impact_html(links, key), graph=impact_graph(links, key))]


_HISTORY_ROWS = 20
_HISTORY_CHARACTERS = 200


def _history_cell(value: object) -> object:
    """Keep long reasons and lists readable. The cited profile holds the whole value."""
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False, indent=1)
    if isinstance(value, str) and len(value) > _HISTORY_CHARACTERS:
        return f"{value[:_HISTORY_CHARACTERS]}…"
    return value


def _history_html(saved: dict[str, object], citation: str) -> str:
    """Preview the saved choices and actions, even when Training cannot be compared."""
    shown = []
    for key, heading, label in (("types", "Column types", "column"),
                                ("quality_rules", "Quality rules", None),
                                ("decisions", "Preparation decisions", "Proposal"),
                                ("scripts", "Cleaning scripts", None)):
        shown.append(f"<h3>{heading}</h3>")
        history = saved.get(key)
        if history is None:
            shown.append("<p>This history was not saved.</p>")
            continue
        if not history:
            shown.append("<p>The profile records no entries.</p>")
            continue
        if key == "quality_rules":
            shown.append("<p>A row can fail several rules. Adding the exclusions can "
                         "count the same row more than once.</p>")
        if label is None:
            records = history[:_HISTORY_ROWS]
        else:
            records = []
            for name, fields in history.items():
                records.append({label: name, **fields})
                if len(records) == _HISTORY_ROWS:
                    break
        rows = []
        for record in records:
            rows.append({field.replace("_", " "): _history_cell(value)
                         for field, value in record.items()})
        shown.append(f"<p>Showing {number_text(len(rows))} of "
                     f"{number_text(len(history))} entries. "
                     f"See the full profile for values shortened with … {citation}</p>")
        shown.append(f'<div class="table-scroll">{page.data_table(pd.DataFrame(rows))}</div>')
    return "\n".join(shown)


def impact_graph(links: report.ReportLinks, artifact_id: str | None) -> str:
    """Each column's missing share in the Raw beside the Clean Training rows, from the
    Training summaries saved with the Clean dataset, `artifact_id`'s history; a line saying
    why there is nothing to draw where neither summary was saved."""
    training = {}
    if artifact_id is not None:
        training = links.artifacts[artifact_id].data.get("training") or {}
    records = []
    for key, label in ((RAW_FOLDER, "Raw"), ("clean", "Clean")):
        for column, values in (training.get(key) or {}).get("columns", {}).items():
            records.append({"part": f"{label} Training", "column": column,
                            "missing": values["missing"],
                            "rows": values["missing"] + values["present"]})
    if not records:
        return nothing_to_draw_note("No Training summary was saved with the Clean dataset, so "
                                    "the Raw and the Clean data can't be drawn side by side.")
    history = links.artifacts[artifact_id]
    chart = missing_shares_chart(pd.DataFrame(records), IMPACT_GRAPH_ID,
                                 drawn_for=report.drawn_from(links, artifact_id))
    caption = (f"{chart.artifact.caption} The Raw Training panel counts the Training rows "
               "before preparation and the Clean Training panel after it, each from the "
               "summary saved with the Clean dataset.")
    return report.add_figure(chart, links, sources=[history], caption=caption)


def impact_html(links: report.ReportLinks, artifact_id: str | None) -> str:
    """Cite the packet snapshot behind population counts and Training distributions."""
    if artifact_id is None:
        return ("<p>Training comparisons are unavailable. There is no saved preparation "
                "history for this Clean dataset.</p>")
    saved = links.artifacts[artifact_id].data
    raw_rows = sum(source["rows"] for source in saved["sources"])
    quality = saved["quality"]
    training = saved.get("training") or {}
    citation = report.citation_chips([artifact_id], links)
    shown = [f"<p>The Clean dataset profile records {number_text(raw_rows)} Raw rows, "
             f"{number_text(quality['rows'])} checked after cleaning and "
             f"{number_text(saved['clean_rows'])} kept after quality checks. "
             f"The Split left {number_text(saved['split_left_out'])} of the retained rows "
             f"out of fitting and scoring. {citation}</p>",
             _history_html(saved, citation), "<h3>Training distributions</h3>"]
    rows = []
    for key, label in ((RAW_FOLDER, "Raw"), ("clean", "Clean")):
        population = training.get(key)
        if population is None:
            reason = training.get("reason") if key == RAW_FOLDER else None
            if not reason:
                reason = "No summary was saved."
            shown.append(f"<p>{label} Training comparison unavailable. "
                         f"{page.escaped_text(reason)}</p>")
            continue
        for column, detail in population.get("incomplete", {}).items():
            shown.append(f"<p>{label} Training comparison unavailable for "
                         f"{page.escaped_text(column)}. The column covered "
                         f"{number_text(detail['covered_rows'])} of "
                         f"{number_text(population['rows'])} rows. "
                         f"{page.escaped_text(detail['reason'])}</p>")
        for column, values in population["columns"].items():
            shares = [f"{level} ({percent_text(share)})"
                      for level, share in values.get("shares", {}).items()]
            rows.append({"column": column, "Training": label, "rows": population["rows"],
                         "missing": values["missing"], "present": values["present"],
                         "mean": number_text(values["mean"]) if "mean" in values else "–",
                         "range": number_text(values["range"]) if "range" in values else "–",
                         "level shares": ", ".join(shares) if shares else "–"})
    if rows:
        shown.append("<p>The table uses Training rows only. Means and level shares use present "
                     "values. A dash means the profile has no summary for that measure.</p>")
        shown.append(f'<div class="table-scroll">{page.data_table(pd.DataFrame(rows))}</div>')
    return "\n".join(shown)


# --- The Summary's opening and the Raw data ---------------------------------------------------


def _opening_html(inputs: StepInputs, links: report.ReportLinks, columns: list[str],
                  evidence: str | None) -> str:
    """Show what the run read and made and the scope of its checks."""
    sources = _sources_of(inputs)
    rows = sum(source["rows"] for source in sources)
    read_columns = len(_profiles(links))
    name = _clean_dataset_name(inputs)
    made = "a Clean dataset"
    if name is not None:
        made = f"the Clean dataset {name}"
    quality = links.artifacts[DATA_QUALITY_ID].data
    kept = "every row"
    if quality["rows_left_out"] > 0:
        kept = (f"{number_text(quality['rows_kept'])} rows, the data quality step having left "
                f"out {number_text(quality['rows_left_out'])}")
    citations = [a.id for a in _artifacts_of(inputs, "raw_data_profile", RAW_PROFILE_ID)]
    citations.extend([PROFILE_ID, DATA_QUALITY_ID])
    warnings = [_kept_duplicates_html(inputs, links)]
    for rule in links.artifacts[QUALITY_RULES_ID].data.to_dict("records"):
        if rule["failing rows"] > 0:
            warnings.append(f'<p class="notice">{count_of(rule["failing rows"], "row")} '
                            f'failed {page.escaped_text(rule["rule"])}. '
                            f"{report.citation_chips([QUALITY_RULES_ID], links)}</p>")
    if evidence is not None:
        citations.append(evidence)
        left = links.artifacts[evidence].data["split_left_out"]
        if left > 0:
            warnings.append(f'<p class="notice">The Split left {count_of(left, "row")} '
                            f"out of fitting and scoring. "
                            f"{report.citation_chips([evidence], links)}</p>")
    for proposal in _result(inputs, "split_proposal").proposals:
        for warning in proposal.warn:
            warnings.append(f'<p class="notice">{page.escaped_text(warning)} '
                            f"{report.citation_chips(proposal.artifact_ids, links)}</p>")
    return (f"<p>This prepare run read {number_text(rows)} rows from "
            f"{count_of(len(sources), 'Raw data source')}, with "
            f"{count_of(read_columns, 'column')} once any Cleaning script had run, and "
            f"exported {page.escaped_text(made)}: {kept}, in "
            f"{count_of(len(columns), 'column')}, among them {PART_COLUMN}, which names each "
            f"row's part of the Split. {report.citation_chips(citations, links)}</p>"
            f"{PREPARE_CONTEXT}{''.join(warnings)}")


def _raw_data_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """Each Raw data source as read, by Batch folder where there are some, and each Cleaning
    script run on it."""
    shown = []
    for artifact in _artifacts_of(inputs, "raw_data_profile", RAW_PROFILE_ID):
        read = artifact.data
        table = pd.DataFrame(
            [{"source": source["source"], "path in the Study": source["path"],
              "rows": source["rows"], "columns": len(source["columns"])}
             for source in read["sources"]])
        where = ""
        if read["batch"] is not None:
            where = f" from the Batch folder {page.escaped_text(str(read['batch']))}"
        shown.append(f'<div class="numbers"><p>Each source was read{where} with every '
                     'value as a string (<span class="n">n = '
                     f'{number_text(artifact.n)}</span> rows). Evidence: '
                     f"{report.citation_chips([artifact.id], links)}</p>"
                     f'<div class="table-scroll">{page.data_table(table)}</div></div>')
    scripts = _artifacts_of(inputs, "cleaning_scripts", CLEANING_SCRIPTS_ID)
    if not scripts:
        shown.append("<p>No Cleaning script ran on this Raw data.</p>")
    for artifact in scripts:
        shown.append(report.artifact_table_html(artifact))
    return "\n".join(shown)


# --- The data quality rules -------------------------------------------------------------------


def _data_quality_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """Each data quality rule, its failing rows and what was done with them; the duplicate
    rows and repeated Unit keys found; the rows left out; and the step's Proposals."""
    quality = links.artifacts[DATA_QUALITY_ID].data
    rules = links.artifacts[QUALITY_RULES_ID]
    shown = ["<p>Each data quality rule in the Run file's <code>quality_rules</code> is "
             "checked on every row once each column's type is decided. A rule marked "
             "<code>leave_out</code> leaves the rows that fail it out of the Clean dataset, "
             "with their count; one marked <code>refuse</code> stops the run where any row "
             "fails it. A row missing a value a comparison reads isn't counted as failing "
             "it: the column's card counts its missing values.</p>"]
    if len(rules.data) == 0:
        shown.append("<p>The Run file's <code>quality_rules</code> names no rule, so no row "
                     "was checked against one. Evidence: "
                     f"{report.citation_chips([QUALITY_RULES_ID], links)}</p>")
    else:
        shown.append(report.artifact_table_html(rules))
    duplicates = quality["duplicate_rows"]
    found = "No duplicate row was found"
    if duplicates > 0:
        found = f"{count_of(duplicates, 'duplicate row')} found"
    repeats = [f"{page.escaped_text(column)} repeats on {count_of(rows, 'row')}"
               for column, rows in quality["repeated_unit_keys"].items()]
    repeated = "no Unit key repeats"
    if repeats:
        repeated = joined_as_list(repeats)
    shown.append(f"<p>{found}, each repeating an earlier row in every column; {repeated} "
                 "(not counting duplicate rows). Of the "
                 f"{count_of(quality['rows'], 'row')} checked, "
                 f"{number_text(quality['rows_left_out'])} were left out of the Clean dataset "
                 f"and {number_text(quality['rows_kept'])} kept. Evidence: "
                 f"{report.citation_chips([DATA_QUALITY_ID], links)}</p>")
    shown.append(_quality_decisions(inputs, links))
    return "\n".join(shown)


def _quality_decisions(inputs: StepInputs, links: report.ReportLinks) -> str:
    """Keep the same Decision and evidence beside checks and exclusions."""
    return "".join(report.proposal_html(item, report.decision_of(item.id, inputs), links)
                   for item in _result(inputs, "data_quality").proposals)


# --- Rows dropped, and the data's names -------------------------------------------------------


def _rows_dropped(inputs: StepInputs, links: report.ReportLinks
                  ) -> list[tuple[str, int, int, str]]:
    """Each step of prepare that reads every row, and the rows it drops and why: the data
    quality step's, and none at the others; each Cleaning script's drop is the shell's."""
    read = sum(source["rows"] for source in _sources_of(inputs))
    quality = links.artifacts[DATA_QUALITY_ID].data
    kept = quality["rows_kept"]
    titles = links.step_titles
    return [(titles.get("raw_data_profile", "raw data profile"), read, read,
             "every row of every source is read as strings; none is dropped as it is read"),
            (titles.get("data_quality", "data quality"), quality["rows"], kept,
             "each row failing a data quality rule marked leave_out is left out, and each "
             "duplicate row or row repeating a Unit key whose Proposal was accepted"),
            (titles.get("clean_dataset_export", "clean dataset export"), kept, kept,
             "prepare drops no other row: a value that doesn't read as its column's type is "
             "made missing, never dropped, and the rows the Split leaves out of fitting and "
             f"scoring keep their part, marked in {LEFT_OUT_COLUMN}")]


def _data_names(inputs: StepInputs, links: report.ReportLinks) -> list[str]:
    """The names from the person's data and Run file the page shows beyond its columns, for
    the honesty checks: each level, missing marker, value that didn't read and example of a
    column's profile, each source and Batch folder, each stratum, the Clean dataset's name,
    and each Decision's reason, the person's own words. An empty one is left out, as it
    names nothing."""
    names = []
    for profile in _profiles(links):
        names += [*profile["top_levels"], *profile["missing_markers"], *profile["failures"],
                  *profile["examples"]]
    for artifact in _artifacts_of(inputs, "raw_data_profile", RAW_PROFILE_ID):
        names.append(str(artifact.data["batch"]))
    for source in _sources_of(inputs):
        names += [source["source"], source["path"]]
    for artifact_id in (SPLIT_COVERAGE_ID, SPLIT_MERGES_ID):
        names += [str(stratum) for stratum in links.artifacts[artifact_id].data["stratum"]]
    clean_name = _clean_dataset_name(inputs)
    if clean_name is not None:
        names.append(clean_name)
    names += report.reasons_of(inputs)
    return [name for name in dict.fromkeys(names) if name]
