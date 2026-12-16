"""Prepare Topics built from step results and the Clean dataset's saved Training summaries.

Evidence for the four Topics:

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

- **Preparation impact**: population counts and comparable Training distributions.

The library adds rows dropped at each step and why, every Decision, every sample, run
times, and each Clean dataset column's Lineage. The Report computes nothing beyond what it
shows; each graph is drawn from an Artifact of the Data packet, and its caption links that
file.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import page, report
from .artifacts import artifact_id_of
from .cache import Histogram
from .charts_distributions import CSS as CHART_CSS
from .charts_distributions import MOST_LEVELS, histogram_chart_of, level_counts_chart_of_counts
from .clean_dataset import PART_COLUMN, read_preparation_evidence
from .column_types import sample_sentence, sampled_columns_sentence
from .lineage import GOING_AHEAD, run_lineage_of, stands
from .paths import RAW_FOLDER, RUN_FILE
from .records import ArtifactData, LineageEntry, Proposal, StepInputs, StepResult
from .report_pages import Section
from .run_file import read_run_file
from .steps_prepare import (
    CLEANING_SCRIPTS_ID,
    COLUMN_SUMMARY_ID,
    COMBINATIONS_ID,
    CONFIRMED_TYPES_FORM_ID,
    CONFIRMATION_SENTENCE_KEY,
    DATA_QUALITY_ID,
    DATE_COLUMNS_ID,
    DUPLICATES_ID,
    HISTOGRAMS_ID,
    LEFT_OUT_COLUMN,
    MISSING_PATTERNS_ID,
    POWER_TRANSFORMS_ID,
    PROFILE_ID,
    QUALITY_RULES_ID,
    RAW_PROFILE_ID,
    SPLIT_CHECKS_ID,
    SPLIT_COVERAGE_ID,
    SPLIT_MERGES_ID,
    SPLIT_PROPOSAL_ID,
    TYPES_FORM_ID,
)
from .suite_transforms import transform_row
from .text import number_text, percent_text
from .wording import count_of, joined_as_list

# The steps whose Proposals are about one column, shown in its card.
COLUMN_STEPS = ("type_proposals", "column_proposals")
# The decided types whose levels a card draws from the column's profile.
LEVEL_TYPES = ("categorical", "ordinal", "boolean")
# The Statistics guide's entries on the Split, and on reading a number column's skew.
SPLIT_ENTRIES = ("the-split", "standardized-mean-difference", "ks-statistic",
                 "stratum-weights")
SKEW_ENTRY = "skew-and-qq-correlation"
# The guide entry on a histogram's bins, which `cache.histogram_of` chooses by the
# Freedman–Diaconis rule, its `rule` saying so.
HISTOGRAM_ENTRY = "freedman-diaconis-bins"
FREEDMAN_DIACONIS = "Freedman–Diaconis"
# A table of the Split with more rows than this is shown collapsed.
LONG_TABLE_ROWS = 30
# The flag on a card of a column that needed the person's own Decision.
OPEN_FLAG = "This column waits for your Decision: a Proposal on it is still open."
PREPARE_SCOPE = ("Prepare proposes changes and you decide. The checks describe the rows "
                 "in this run. This run makes no claim about a wider population.")
PREPARE_CONTEXT = f"<p>{PREPARE_SCOPE}</p>"
WARNED_FLAG = ("This column needed your own Decision: a Proposal on it carried a warning, "
               "which run.accept_all() doesn't answer.")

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
        links=links, lineage=_run_lineage_of(inputs), rows_dropped=_rows_dropped(inputs, links),
        data_names=_data_names(inputs, links), css=[*CHART_CSS, PREPARE_CSS],
        opening=f"{opening}{report.topic_notices(inputs, links)}{notices}")


def data_quality(inputs: StepInputs) -> list[Section]:
    """Show source checks alongside the rows and rules they cover."""
    links = report.links_of(inputs, _clean_dataset_columns(inputs))
    return [Section(key="raw-data", heading="The Raw data", body=_raw_data_html(inputs, links)),
            Section(key="data-quality", heading="Data quality",
                    body=_data_quality_html(inputs, links))]


def data_preparation(inputs: StepInputs,
                     links: report.ReportLinks | None = None) -> list[Section]:
    """Trace changes to their rules, Proposals and Decisions."""
    columns = _clean_dataset_columns(inputs)
    if links is None:
        links = report.links_of(inputs, columns)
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
    return [Section(key="exclusions", heading="Rows left out", body=exclusions),
            Section(key="columns", heading="Each column", body=_columns_html(inputs, links)),
            Section(key="types-form", heading="The Types form", body=_types_form_html(links)),
            Section(key="transforms", heading="The transforms",
                    body=_transforms_html(inputs, links)),
            Section(key="changes", heading="How each Clean dataset column was made",
                    body=("<p>Select a column to see its Lineage in the library. It shows "
                          "what changed and why, with the evidence and your Decisions. "
                          f"{lineage}.</p>"))]


def population_and_sampling(inputs: StepInputs) -> list[Section]:
    """Describe the represented rows and the Split Decision."""
    links = report.links_of(inputs, _clean_dataset_columns(inputs))
    return [Section(key="split", heading="The Split", body=_split_html(inputs, links))]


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
    if folder is None or not (folder / "profile.json").is_file():
        return None
    saved = read_preparation_evidence(folder)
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


def preparation_impact(inputs: StepInputs,
                       links: report.ReportLinks | None = None) -> list[Section]:
    """Compare Training distributions only where the saved history allows it."""
    if links is None:
        links = report.links_of(inputs, [])
        register_preparation(_clean_folder(inputs), links)
    name = _clean_dataset_name(inputs)
    key = preparation_id(name) if name is not None else None
    if key not in links.artifacts:
        key = None
    return [Section(key="distribution_shifts", heading="Before and after preparation",
                    body=impact_html(links, key))]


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


def impact_html(links: report.ReportLinks, artifact_id: str | None) -> str:
    """Cite the packet snapshot behind population counts and Training distributions."""
    if artifact_id is None:
        return ("<p>Training comparisons are unavailable. There is no saved preparation "
                "history for this Clean dataset.</p>")
    saved = links.artifacts[artifact_id].data
    raw_rows = sum(source["rows"] for source in saved["sources"])
    quality = saved["quality"]
    training = saved.get("training")
    if training is None:
        training = {}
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


# --- What the results hold --------------------------------------------------------------------


def _result(inputs: StepInputs, step: str) -> StepResult:
    """The result of prepare's step `step`."""
    return inputs.earlier[step]


def _artifacts_of(inputs: StepInputs, step: str, artifact_id: str) -> list[ArtifactData]:
    """The Artifacts of `step` whose id is `artifact_id`, or starts with it and a "-" (one
    for each Batch folder)."""
    return [artifact for artifact in _result(inputs, step).artifacts
            if artifact.id == artifact_id or artifact.id.startswith(f"{artifact_id}-")]


def _sources_of(inputs: StepInputs) -> list[dict[str, object]]:
    """Each Raw data source step 1 read, from every Batch folder: its file name, its path in
    the Study, its rows and its columns."""
    sources = []
    for artifact in _artifacts_of(inputs, "raw_data_profile", RAW_PROFILE_ID):
        sources += artifact.data["sources"]
    return sources


def _profiles(links: report.ReportLinks) -> list[dict[str, object]]:
    """Each column's profile, as step 3 read it: its fields as `column_types.ColumnProfile`
    names them, as JSON values (the Artifact's data, as its file holds it)."""
    return links.artifacts[PROFILE_ID].data["profiles"]


def _summary_rows(links: report.ReportLinks) -> dict[str, dict[str, object]]:
    """Each column's row of the column summary, by its name: its decided type, rows, missing
    rows and distinct count."""
    summary = links.artifacts[COLUMN_SUMMARY_ID].data
    return {row["column"]: row for row in summary.to_dict("records")}


def _is_dropped(column: str, inputs: StepInputs) -> bool:
    """Whether a Decision accepted (or changed) dropping `column` from the Clean dataset, as
    the export reads it."""
    decision = report.decision_of(f"drop:{column}", inputs)
    return stands(decision)


def _clean_dataset_columns(inputs: StepInputs) -> list[str]:
    """The Clean dataset's columns, each given its Lineage on the page: each column read
    (but one dropped), each new column the export made, and `part`. It reads the profile
    from the results, since the page's links are made from these columns."""
    profiles = inputs.earlier["type_proposals"].artifacts
    (profile,) = [artifact for artifact in profiles if artifact.id == PROFILE_ID]
    kept = [entry["column"] for entry in profile.data["profiles"]
            if not _is_dropped(entry["column"], inputs)]
    made = [record.column for record in _result(inputs, "clean_dataset_export").change_records]
    return [*kept, *made, PART_COLUMN]


def _run_lineage_of(inputs: StepInputs) -> list[LineageEntry]:
    """The run's Lineage, as the runner writes it into the Clean dataset and the run's
    `lineage.json`, from the steps' results and the Run file's Decisions."""
    results = {step: result for step, result in inputs.earlier.items()
               if step != report.RUN_RECORD}
    lineage, _ = run_lineage_of(results, inputs.run_file.get("decisions", {}))
    return lineage


def _clean_dataset_name(inputs: StepInputs) -> str | None:
    """The name of the Clean dataset this run exported: as the export handed it to the
    runner, or, where the export was kept from its Checkpoint, the Study's Clean dataset whose
    copy of the Run file holds this run's inputs and Decisions (the newest version, where
    several do); None where there is none."""
    items = _result(inputs, "clean_dataset_export").study_items
    if len(items) > 0:
        return items[0].name
    if inputs.study_folder is None:
        return None
    made = [folder for folder in inputs.study_folder.glob("clean-*")
            if _is_made_by(folder / RUN_FILE, inputs)]
    if len(made) == 0:
        return None
    return max(made, key=_version_of).name


def _version_of(folder: Path) -> int:
    """The version a Clean dataset's folder name ends in: 3 for `clean-orders-3`."""
    return int(folder.name.rsplit("-", 1)[-1])


def _is_made_by(copied_run_file: Path, inputs: StepInputs) -> bool:
    """Whether the Run file copied into a Clean dataset holds this run's inputs and
    Decisions."""
    if not copied_run_file.is_file():
        return False
    copied = read_run_file(copied_run_file)
    return (copied.get("inputs") == inputs.run_file["inputs"]
            and copied.get("decisions") == inputs.run_file["decisions"])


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


# --- Each column's card -----------------------------------------------------------------------


def _columns_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """One card per column, those needing a Decision first: a Proposal still open, then a
    Proposal with a warning or a refusal, which `run.accept_all()` doesn't answer; the rest
    in the data's order."""
    open_cards = []
    open_links = []
    warned_cards = []
    decided_cards = []
    for position, profile in enumerate(_profiles(links)):
        proposals = _column_proposals(inputs, str(profile["column"]))
        pending = _open_proposal_links(proposals, inputs)
        if pending:
            open_links.extend(pending)
            open_cards.append(_card_html(inputs, links, profile, proposals, position,
                                         OPEN_FLAG))
        elif _has_warning(proposals):
            warned_cards.append(_card_html(inputs, links, profile, proposals, position,
                                           WARNED_FLAG))
        else:
            decided_cards.append(_card_html(inputs, links, profile, proposals, position, ""))
    opening = ("<p>One card per column, as read. Cards of columns that needed your own "
               "Decision come first: a Proposal still open, then one with a warning, which "
               "<code>run.accept_all()</code> doesn't answer. Each card shows the type "
               "proposed and the type decided; the rows missing and why; the values that "
               "didn't read as the type; its distinct values and the first of them; a "
               "category's rows at each level; a number's or a date's histogram, with a "
               "number's skew or a date's first and last day; and each Proposal on the "
               "column, with its evidence and Decision.</p>")
    if open_links:
        opening += f'<p class="notice">Waiting for a Decision on {", ".join(open_links)}.</p>'
    return "\n".join([opening, _patterns_html(links), *open_cards, *warned_cards,
                      *decided_cards])


def _patterns_html(links: report.ReportLinks) -> str:
    """The most common sets of columns missing together on the Clean dataset's rows, beside
    each card's own count, or a sentence where no row misses a value."""
    patterns = links.artifacts[MISSING_PATTERNS_ID]
    chips = report.citation_chips([MISSING_PATTERNS_ID], links)
    if len(patterns.data) == 0:
        return (f"<p>No row of the Clean dataset misses a value in any column read. Evidence: "
                f"{chips}</p>")
    return ("<p>Each card counts its own column's missing values; the table below shows which "
            "columns go missing on the same rows. Each row is counted once, under the set of "
            "every column it misses. Where rows missing one column miss another too, filling "
            f"or dropping one touches the other. Evidence: {chips}</p>"
            f"{report.artifact_table_html(patterns)}")


def _column_proposals(inputs: StepInputs, column: str) -> list[Proposal]:
    """The Proposals on `column` alone: its type, missing markers, drop, "was missing" column
    and role."""
    proposals = []
    for step in COLUMN_STEPS:
        proposals += [proposal for proposal in _result(inputs, step).proposals
                      if proposal.columns == [column]]
    return proposals


def _open_proposal_links(proposals: list[Proposal], inputs: StepInputs) -> list[str]:
    """Link to the inline Proposals with missing or stale Decisions."""
    pending = []
    for proposal in proposals:
        decision = report.decision_of(proposal.id, inputs)
        if decision is None or decision.stale:
            pending.append(f'<a href="#{report.proposal_anchor_of(proposal.id)}">'
                           f'{page.escaped_text(proposal.id)}</a>')
    return pending


def _has_warning(proposals: list[Proposal]) -> bool:
    """Whether any of `proposals` warns or refuses, so the person answered it themselves."""
    return any(len(proposal.warn) > 0 or len(proposal.refuse) > 0 for proposal in proposals)


def _card_html(inputs: StepInputs, links: report.ReportLinks, profile: dict[str, object],
               proposals: list[Proposal], position: int, flag: str) -> str:
    """One column's card, under `flag` where it needed a Decision."""
    column = str(profile["column"])
    flagged = ""
    if flag:
        flagged = f'<p class="card-flag">{flag}</p>'
    shown_proposals = "".join(
        report.proposal_html(proposal, report.decision_of(proposal.id, inputs), links)
        for proposal in proposals)
    return (f'<div class="column-card" id="column-{position}">'
            f'<h3 class="card-heading"><code>{page.escaped_text(column)}</code></h3>{flagged}'
            f"{_types_line(inputs, links, profile)}{_counts_html(profile, links)}"
            f"{_failures_html(profile)}{_distribution_html(inputs, links, profile, position)}"
            f"{shown_proposals}</div><!-- end of card -->")


def _types_line(inputs: StepInputs, links: report.ReportLinks,
                profile: dict[str, object]) -> str:
    """The type proposed and the type decided (with the value its Decision changed it to),
    a link to the currency entry where the type removes characters, and the column's
    Lineage (or that it was dropped)."""
    column = str(profile["column"])
    decided = page.escaped_text(str(_summary_rows(links)[column]["decided_type"]))
    decision = report.decision_of(f"type:{column}", inputs)
    if stands(decision, ("change",)):
        decided += (", as its Decision changed it to "
                    f"{page.escaped_text(json.dumps(decision.new_value, ensure_ascii=False))}")
    guide = ""
    if "strip" in profile["change"]:
        link = report.guide_link("currency-and-percentages", links)
        guide = (' <span class="method">It reads as numbers once characters such as "$" are '
                 f"removed: see {link}</span>.")
    where = f"How it was made: its Lineage, {report.predictor_link(column)}."
    if _is_dropped(column, inputs):
        where = (f"Dropped: it isn't in the Clean dataset, since drop:"
                 f"{page.escaped_text(column)} was accepted.")
    return (f"<p>Proposed type: {page.escaped_text(str(profile['proposed_type']))}. Decided "
            f"type: {decided}.{guide} {where}</p>")


def _counts_html(profile: dict[str, object], links: report.ReportLinks) -> str:
    """The column's rows checked, saying so where only its first rows were: those NULL or
    empty, those read as missing through each marker, those present that didn't read as its
    type, how many are missing in all and how many read; and its distinct values, counted up
    to the profile's cap."""
    parts = [f"{number_text(profile['missing'])} NULL or empty"]
    missing = int(profile["missing"])
    for marker, count in profile["missing_markers"].items():
        parts.append(f'{number_text(count)} read as missing through the marker '
                     f'"{page.escaped_text(marker)}"')
        missing += int(count)
    if profile["failed"] > 0:
        parts.append(f"{number_text(profile['failed'])} present that didn't read as "
                     f"{page.escaped_text(str(profile['proposed_type']))}, so made missing")
        missing += int(profile["failed"])
    distinct = count_of(int(profile["distinct"]), "distinct value")
    if not profile["distinct_is_exact"]:
        counted = number_text(int(profile["distinct"]))
        distinct = f"{counted} or more distinct values (counted up to {counted})"
    parsed = number_text(profile["parsed"])
    read = f"{'; '.join(parts)}. So {number_text(missing)} are missing in all, and {parsed}"
    if missing == 0:
        read = f"none is missing, and all {parsed}"
    rows = number_text(profile["rows_checked"])
    of_rows = "Of its rows"
    sample = sample_sentence(str(profile["column"]), int(profile["rows_checked"]),
                             int(profile["rows"]))
    if sample != "":
        of_rows = f"{page.escaped_text(sample)} Of the rows checked"
    return (f'<p class="numbers">{of_rows} (<span class="n">n = {rows}</span>): '
            f"{read} read as its type. It has {distinct}. Evidence: "
            f"{report.citation_chips([PROFILE_ID, COLUMN_SUMMARY_ID], links)}</p>")


def _failures_html(profile: dict[str, object]) -> str:
    """The values present that didn't read as the proposed type, with their counts: every
    one, or the ten most common; nothing where every value read."""
    failed = int(profile["failed"])
    if failed == 0:
        return ""
    examples = ", ".join(f'"{page.escaped_text(value)}" ({number_text(count)})'
                         for value, count in profile["failures"].items())
    which = "They are, with their counts:"
    if sum(profile["failures"].values()) < failed:
        which = "The most common, with their counts:"
    return (f"<p>{count_of(failed, 'value')} didn't read as "
            f"{page.escaped_text(str(profile['proposed_type']))} and became missing values. "
            f"{which} {examples}.</p>")


# --- A column's distribution ------------------------------------------------------------------


def _distribution_html(inputs: StepInputs, links: report.ReportLinks,
                       profile: dict[str, object], position: int) -> str:
    """What the column's values look like, from what the Data packet holds of them: its
    first different values as read; a category's rows at each level, drawn from its
    profile; a number's or a date's histogram, drawn from the bins the transform step
    counted; a number's skew; a date's first and last day."""
    column = str(profile["column"])
    decided = str(_summary_rows(links)[column]["decided_type"])
    examples = "; ".join(str(value) for value in profile["examples"])
    shown = (f"<p>The first different values it holds, as read: "
             f"{page.escaped_text(examples)}.</p>")
    if decided in LEVEL_TYPES and profile["values"] > 0:
        return f"{shown}{_levels_figure(inputs, links, profile, decided, position)}"
    shown += _histogram_figure(links, profile, position)
    measured = _row_for_column(links, POWER_TRANSFORMS_ID, "predictor", column)
    if measured is not None:
        shown += (f'<p class="numbers">Its skew is {number_text(measured["skew"])}, and the '
                  "correlation of its normal Q–Q plot is "
                  f'{number_text(measured["qq_correlation"])}, where 1 is a straight line '
                  f'(<span class="n">n = {number_text(int(measured["rows"]))}</span>; '
                  f'<span class="method">{report.guide_link(SKEW_ENTRY, links)}</span>). '
                  f'{page.escaped_text(str(measured["reason"]))} Evidence: '
                  f"{report.citation_chips([POWER_TRANSFORMS_ID], links)}</p>")
    dated = _row_for_column(links, DATE_COLUMNS_ID, "column", column)
    if dated is not None:
        shown += (f'<p class="numbers">Its dates run from '
                  f'{page.escaped_text(str(dated["first_date"]))} to '
                  f'{page.escaped_text(str(dated["last_date"]))} (<span class="n">n = '
                  f'{number_text(int(dated["rows_present"]))}</span> rows with a date). '
                  "Evidence: "
                  f"{report.citation_chips([DATE_COLUMNS_ID], links)}</p>")
    return shown


def _row_for_column(links: report.ReportLinks, artifact_id: str, key: str,
                    column: str) -> dict[str, object] | None:
    """The row of the table Artifact `artifact_id` whose `key` is `column`; None where the
    run made no such table or it has no such row."""
    if artifact_id not in links.artifacts:
        return None
    for row in links.artifacts[artifact_id].data.to_dict("records"):
        if row[key] == column:
            return row
    return None


def _levels_figure(inputs: StepInputs, links: report.ReportLinks, profile: dict[str, object],
                   decided: str, position: int) -> str:
    """A category's rows at each level, as `level_counts_chart_of_counts` draws them, from
    the counts its profile keeps. Where the profile counts every level, the chart draws them all
    (its 10 with the most rows, then the rest as Other); where it keeps only its levels with
    the most rows, the 10 with the most rows are drawn and every other value present is one
    Other bar, its rows the values present less those counted. The graph's data is the
    profile, so its caption links that file."""
    column = str(profile["column"])
    levels, rows, method = _levels_and_rows(inputs, profile, decided)
    no_value = int(profile["rows_checked"]) - int(profile["values"])
    chart = level_counts_chart_of_counts(
        rows, levels, no_value, column, artifact_id_of("graph:levels", str(position)),
        drawn_for=report.drawn_from(links, PROFILE_ID), ordered=method != "",
        added_caption=(f"Each level is a value as read, after any Cleaning script. Counts "
                       f"from {PROFILE_ID}, linked here after the graph's own files."))
    if method == "":
        method = chart.method
    return report.add_figure(chart, links, sources=[links.artifacts[PROFILE_ID]],
                             method=method)


def _histogram_figure(links: report.ReportLinks, profile: dict[str, object],
                      position: int) -> str:
    """A number's or a date's histogram, as `histogram_chart_of` draws it, from the bins
    the transform step counted over every row (a date's as days since its first day), whose
    file its caption links, then the guide entry on its bins where the Freedman–Diaconis rule
    chose them; nothing for a column it has no bins for."""
    if HISTOGRAMS_ID not in links.artifacts:
        return ""
    column = str(profile["column"])
    bins = links.artifacts[HISTOGRAMS_ID].data
    rows = bins[bins["column"] == column]
    if len(rows) == 0:
        return ""
    edges = np.append(rows["bin start"].to_numpy(dtype=float),
                      float(rows["bin end"].iloc[-1]))
    counts = rows["rows"].to_numpy(dtype=np.int64)
    histogram = Histogram(edges=edges, counts=counts, n=int(counts.sum()),
                          rule=str(rows["bins"].iloc[0]))
    chart = histogram_chart_of(
        histogram, int(profile["rows"]), column,
        artifact_id_of("graph:histogram", str(position)),
        drawn_for=report.drawn_from(links, HISTOGRAMS_ID),
        x_title=str(rows["measured as"].iloc[0]),
        added_caption=f"Bins from {HISTOGRAMS_ID}, linked here after the graph's own "
                      "files.")
    figure = report.add_figure(chart, links, sources=[links.artifacts[HISTOGRAMS_ID]])
    if not histogram.rule.startswith(FREEDMAN_DIACONIS):
        return figure
    return (f'{figure}<p><span class="method">The Statistics guide explains its bins: '
            f"{report.guide_link(HISTOGRAM_ENTRY, links)}</span>.</p>")


def _levels_and_rows(inputs: StepInputs, profile: dict[str, object], decided: str
                     ) -> tuple[list[str], list[int], str]:
    """The levels to draw, their rows, and the method where it isn't the chart's own (empty
    where it is). An ordinal's levels keep their decided order. A column with more levels
    than its profile counts one by one gets its MOST_LEVELS levels with the most rows, then
    one "Other" level holding every other value present, in that order."""
    counts = profile["top_levels"]
    order = _order_of(inputs, profile, decided)
    levels = [level for level in order if level in counts]
    levels += [level for level in counts if level not in levels]
    rows = [int(counts[level]) for level in levels]
    rows_left = int(profile["values"]) - sum(rows)
    if rows_left == 0:
        method = ""
        if len(order) > 0:
            method = "Every level, in the levels' own order"
        return levels, rows, method
    levels_left = int(profile["distinct"]) - MOST_LEVELS
    other = f"Other ({count_of(levels_left, 'level')})"
    if not profile["distinct_is_exact"]:
        other = f"Other ({number_text(levels_left)} or more levels)"
    kept_rows = rows[:MOST_LEVELS]
    return ([*levels[:MOST_LEVELS], other],
            [*kept_rows, int(profile["values"]) - sum(kept_rows)],
            f"The {MOST_LEVELS} levels with the most rows, most rows first, then every other "
            "value present as Other: its rows are the values present less those of the "
            f"levels the profile counts one by one")


def _order_of(inputs: StepInputs, profile: dict[str, object], decided: str) -> list[str]:
    """An ordinal's levels in their decided order: the order its type Decision gave, or else
    the one proposed; empty for any other type."""
    if decided != "ordinal":
        return []
    order = list(profile["change"].get("order", []))
    decision = report.decision_of(f"type:{profile['column']}", inputs)
    if stands(decision, ("change",)):
        if isinstance(decision.new_value, list):
            order = list(decision.new_value)
        elif isinstance(decision.new_value, dict):
            order = list(decision.new_value.get("order", order))
    return [str(level) for level in order]


# --- The Types form, the transforms and the Split ---------------------------------------------


def _types_form_html(links: report.ReportLinks) -> str:
    """The Types form, whole: one row per column, made to be pasted into Copilot in place of
    data rows, with a sentence naming each column of which only the first rows were
    checked."""
    form = links.artifacts.get(CONFIRMED_TYPES_FORM_ID, links.artifacts[TYPES_FORM_ID])
    preview = ""
    if "will get" in form.data:
        type_used = "proposed type"
        if COLUMN_SUMMARY_ID in links.artifacts:
            type_used = "confirmed type"
        preview = (
            f"<p><strong>Will get</strong> previews the features for the {type_used}. "
            "Explore checks which features apply after the Split. Features marked on are "
            "offered by default where eligible. For example, a number's missing indicator "
            "needs enough missing values in Training. A check can propose other features "
            "for your Decision. Request features marked when named in "
            "<code>columns.features</code> in your Explore Run file.</p>"
        )
        if form.id == CONFIRMED_TYPES_FORM_ID:
            preview += ("<p>The parsing figures and examples still describe the proposed "
                        "type. The feature preview follows the confirmed type.</p>")
    return ("<p>The Types form describes each column in one row: its proposed type, how much "
            "of it read as that type, its missing markers, its distinct values and up to five "
            "of its values. It holds no whole row of the data, so you can paste it into "
            f"Copilot to describe the data without pasting the data.{_sampled_sentence(links)}"
            f"</p>{preview}{report.artifact_table_html(form)}")


def _sampled_sentence(links: report.ReportLinks) -> str:
    """The Types form's sentence naming the columns of which only the first rows were
    checked, after a space; empty where every column's every row was checked."""
    columns = [str(profile["column"]) for profile in _profiles(links)
               if int(profile["rows_checked"]) < int(profile["rows"])]
    if len(columns) == 0:
        return ""
    return f" {page.escaped_text(sampled_columns_sentence(columns))}"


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


def _transforms_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """Each transform's table and each transform Proposal, with the Statistics guide's entry
    for each kind of transform proposed."""
    proposals = _result(inputs, "transform_proposals").proposals
    if not proposals:
        return ("<p>No transform was proposed: no number column was skewed, and no date or "
                "combination was offered.</p>")
    entries = [SKEW_ENTRY]
    for proposal in proposals:
        entries.append(transform_row(str(proposal.change["transform"])).guide_entry)
    guide = ", ".join(report.guide_link(entry, links) for entry in dict.fromkeys(entries))
    shown = ["<p>Each transform makes a new column and keeps the column it was made from. It "
             "reads only the columns it is made from, never a Target. "
             f'<span class="method">The Statistics guide explains each: {guide}</span>.</p>']
    for artifact_id in (POWER_TRANSFORMS_ID, DATE_COLUMNS_ID, COMBINATIONS_ID):
        if artifact_id in links.artifacts:
            shown.append(report.artifact_table_html(links.artifacts[artifact_id]))
    for proposal in proposals:
        shown.append(report.proposal_html(
            proposal, report.decision_of(proposal.id, inputs), links))
    return "\n".join(shown)


def _split_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """The Split: what its Confirmation score will mean, its Proposal (each part's rows, the
    rows its buffers and held-out Units cost, and its Decision), the warning on the duplicate
    rows the Clean dataset kept, each part's rows and Units by stratum, how alike the parts
    are, and the strata merged."""
    (proposal,) = [proposal for proposal in _result(inputs, "split_proposal").proposals
                   if proposal.id == SPLIT_PROPOSAL_ID]
    guide = ", ".join(report.guide_link(entry, links) for entry in SPLIT_ENTRIES)
    shown = ["<p>What a score on the Confirmation part will mean, once an Analysis run fits "
             "models:</p>"
             f'<p class="confirmation-sentence">'
             f"{page.escaped_text(str(proposal.change[CONFIRMATION_SENTENCE_KEY]))}</p>",
             "<p>The Split divides the Clean dataset into the Training part models are fitted "
             "on, the Validation part they are judged on, and the Confirmation part, opened "
             "once at the end of an Analysis run to check what the other two found. It is "
             "drawn once, before any Target is read, so every Analysis run reads the same "
             f"parts. Rows marked in {LEFT_OUT_COLUMN} keep their part, but no model is fitted "
             "or scored on them: a buffer row sits right beside a held-out span, so a model "
             "isn't scored on days next to the ones it learned from, and a held-out Unit's "
             "rows are kept out of the parts its Unit isn't in. "
             f'<span class="method">The Statistics guide explains it: {guide}</span>.</p>',
             report.proposal_html(_without_the_sentence(proposal),
                                  report.decision_of(proposal.id, inputs), links),
             _kept_duplicates_html(inputs, links)]
    for artifact_id in (SPLIT_COVERAGE_ID, SPLIT_CHECKS_ID, SPLIT_MERGES_ID):
        shown.append(_split_table_html(links, artifact_id))
    return "\n".join(shown)


def _kept_duplicates_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """The warning on the exact duplicate rows the data quality step found, where its
    Proposal to leave them out wasn't accepted, so the Clean dataset kept them: the Split
    keeps each with the row it repeats, in one part. Empty where none was kept."""
    duplicates = links.artifacts[DATA_QUALITY_ID].data["duplicate_rows"]
    decision = report.decision_of(DUPLICATES_ID, inputs)
    if duplicates == 0 or (decision is not None and decision.answer in GOING_AHEAD):
        return ""
    kept = count_of(duplicates, "duplicate row")
    return (f"<p><b>Warning:</b> The Clean dataset kept {kept}: the Proposal "
            f"<code>{DUPLICATES_ID}</code> to leave them out wasn't accepted. The Split keeps "
            f"each of the {kept} in one part with the row it repeats, so no model is scored on "
            "a copy of a row it was fitted on. Within that part, each copy still counts as "
            "one more row in the fits and scores. Evidence: "
            f"{report.citation_chips([DATA_QUALITY_ID], links)}</p>")


def _without_the_sentence(proposal: Proposal) -> Proposal:
    """The Split's Proposal as its section shows it: its change without the sentence on the
    Confirmation score, which the section shows whole just above it."""
    change = {key: value for key, value in proposal.change.items()
              if key != CONFIRMATION_SENTENCE_KEY}
    return replace(proposal, change=change)


def _split_table_html(links: report.ReportLinks, artifact_id: str) -> str:
    """One of the Split's tables: cited where it is empty, collapsed where it is long (never
    cut), else shown."""
    artifact = links.artifacts[artifact_id]
    table_rows = len(artifact.data)
    if table_rows == 0 and artifact_id == SPLIT_MERGES_ID:
        return ("<p>No stratum was merged into the Split's \"other\" stratum, which is apart "
                "from any \"other\" level a top_levels Proposal makes for models. Evidence: "
                f"{report.citation_chips([artifact_id], links)}</p>")
    if table_rows == 0:
        return (f"<p>{page.escaped_text(artifact.title)}: none. Evidence: "
                f"{report.citation_chips([artifact_id], links)}</p>")
    if table_rows > LONG_TABLE_ROWS:
        return page.collapsed(f"{artifact.title}: {count_of(table_rows, 'table row')}, open "
                              "to read", report.artifact_table_html(artifact))
    return report.artifact_table_html(artifact)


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
    for decision in inputs.run_file["decisions"].values():
        names.append(str(decision["reason"]))
    return [name for name in dict.fromkeys(names) if name]
