"""The Topics several Workflows publish, each rendered by one renderer named by its key.

Each Workflow calls a shared Topic's renderer with its own evidence, as `Part`s, and the
renderer turns the Parts into the Topic's Sections, one each, in order. The Workflows read
different steps, so what a section says is theirs. `shared_sections` renders saved Claims
for any Topic.

Where Workflows read the same evidence, its wording is written here once and each passes
only the evidence: `impact_html` and `impact_graph` compare the Raw and the Clean data from
the preparation history saved with a Clean dataset, for Prepare, Describe and Explore.
"""

import hashlib
import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass

import pandas as pd

from . import page, report, wording
from .report_figures import add_figure, drawn_from
from .report_statements import assumptions_html, claim_numbers
from .charts_quality import missing_shares_chart
from .column_types import MOST_LEVELS_HELD
from .guide import ANCHOR_PREFIX
from .page import escaped_text
from .paths import RAW_FOLDER
from .records import Claim, LineageEntry
from .report_claims import NumberClaim
from .report_pages import Section, nothing_to_draw_note
from .report_topics import Topic
from .text import number_text, percent_text


@dataclass(frozen=True, kw_only=True)
class Part:
    """A Workflow's evidence for one section of a shared Topic: the section's key, unique in
    the Topic, its heading and its HTML, and, where the Workflow has them, its Headline, its
    essential graph, its How we know and its Source line, as `Section` holds them."""

    key: str
    heading: str
    body: str
    headline: NumberClaim | None = None
    graph: str = ""
    how_we_know: str = ""
    source_line: str = ""

    @classmethod
    def of(cls, section: Section) -> "Part":
        """`section`'s evidence as a Workflow's part of a shared Topic."""
        return cls(key=section.key, heading=section.label, body=section.finding,
                   headline=section.headline, graph=section.graph,
                   how_we_know=section.how_we_know, source_line=section.source_line)

    def section(self) -> Section:
        """This evidence as a Report section."""
        return Section(key=self.key, label=self.heading, finding=self.body,
                       headline=self.headline, graph=self.graph, how_we_know=self.how_we_know,
                       source_line=self.source_line)


def _sections(parts: Iterable[Part]) -> list[Section]:
    return [part.section() for part in parts]


def data_quality(parts: Iterable[Part]) -> list[Section]:
    """The `data_quality` Topic's Sections: Prepare's source checks, or a later Workflow's
    reading of them for the rows it used."""
    return _sections(parts)


def eda(parts: Iterable[Part]) -> list[Section]:
    """The `eda` Topic's Sections: Describe's or Explore's distributions, relationships and
    overlap."""
    return _sections(parts)


def data_stability(parts: Iterable[Part]) -> list[Section]:
    """The `data_stability` Topic's Sections: Describe's or Explore's unusual rows and
    drift."""
    return _sections(parts)


def process_performance(parts: Iterable[Part]) -> list[Section]:
    """The `process_performance` Topic's Sections: Describe's or Explore's control charts
    and capability."""
    return _sections(parts)


def confirmation(parts: Iterable[Part]) -> list[Section]:
    """The `confirmation` Topic's Sections: each Workflow's check on its Confirmation part,
    the part of the Split kept back for independent checks."""
    return _sections(parts)


def effect_estimation(parts: Iterable[Part]) -> list[Section]:
    """The `effect_estimation` Topic's Sections: Effects' estimates under each graph, or
    Experiment's effects read from its design."""
    return _sections(parts)


def temporal_structure(parts: Iterable[Part]) -> list[Section]:
    """The `temporal_structure` Topic's Sections: Periods' weeks and day groups, or the
    weeks Forecast read."""
    return _sections(parts)


def model_selection(parts: Iterable[Part]) -> list[Section]:
    """The `model_selection` Topic's Sections: Explore's candidates, or Forecast's methods
    on Validation weeks."""
    return _sections(parts)


def segments_and_leads(parts: Iterable[Part]) -> list[Section]:
    """The `segments_and_leads` Topic's Sections: Explore's Segments and Leads, or Periods'
    groups week by week."""
    return _sections(parts)


@dataclass(frozen=True, kw_only=True)
class SavedClaim:
    """A saved Claim and the context that must travel with it."""

    section: str
    claim: Claim
    origins: tuple[LineageEntry, ...] = ()
    warnings: tuple[str, ...] = ()


# Each finding's label, and the one line that explains it where it first appears.
EXPLORATORY = "Exploratory"
DECLARED = "Declared hypothesis"
LABEL_MEANINGS = {
    EXPLORATORY: "Exploratory: the run found this by looking through the data, so treat it "
                 "as a lead to check, not a settled answer.",
    DECLARED: "Declared hypothesis: a claim about a Target written in the Objective before "
              "the run saw its results. Because the run set out to test it rather than finding "
              "it by looking, it can be a primary finding. When the run set rows aside as a "
              "Confirmation part, its check of the claim on them is in the Confirmation Topic.",
}


def _status(claim: Claim) -> str:
    if claim.checked_on_confirmation:
        if claim.primary:
            raise ValueError("A model checked on Confirmation cannot be primary.")
        return ("Checked on Confirmation. The run measured the score again on held-out rows "
                "that played no part in selection.")
    if claim.primary:
        return DECLARED
    return EXPLORATORY


def _evidence(claim: Claim, links: report.ReportLinks) -> str:
    """The claim's Citation chips, its methods' guide links and its Test ledger row."""
    parts = [report.citation_chips(list(claim.citations), links)]
    entries = dict.fromkeys(name.removeprefix(ANCHOR_PREFIX) for name in claim.guide_entries)
    parts.extend(report.guide_link(name, links) for name in entries)
    if claim.ledger_id is not None:
        if claim.ledger_id not in links.ledger_anchors:
            raise ValueError(f"Missing Test ledger row for {claim.ledger_id!r}")
        parts.append(report.ledger_link(claim.ledger_id, links))
    return f'<p>Supporting evidence and methods · {" · ".join(parts)}</p>'


def _context(saved: SavedClaim) -> str:
    parts = []
    for origin in saved.origins:
        sources = "the run"
        if origin.raw_columns:
            sources = wording.joined_as_list(origin.raw_columns)
        step = origin.step
        if origin.left_as_it_was:
            step = f"declined {step}"
        parts.append(f"<p>{escaped_text(origin.column)} came from {escaped_text(sources)} "
                     f"({escaped_text(step)}). {escaped_text(origin.reason)}</p>")
    for warning in saved.warnings:
        parts.append(f"<p><strong>Diagnostic warning</strong> · {escaped_text(warning)}</p>")
    if saved.section == "capability":
        parts.append("<p>Capability alone cannot establish process stability. "
                     "Check a control chart for this measure before using the result.</p>")
    return "".join(parts)


def _body(saved: SavedClaim, population: str, links: report.ReportLinks,
          explain: bool = False) -> str:
    """The finding's block. Its label explains itself under it where `explain` is set, and
    otherwise in the label's hover text, for a reader who jumps to a later finding."""
    claim = saved.claim
    label = _status(claim)
    meaning = LABEL_MEANINGS.get(label, "")
    label_html, meaning_html = label, ""
    if meaning and explain:
        meaning_html = f"<p>{escaped_text(meaning)}</p>"
    elif meaning:
        label_html = f'<span title="{escaped_text(meaning)}">{label}</span>'
    numbers = claim_numbers(claim, links.level, "")
    reason = ""
    style = "claim numbers"
    if claim.greyed_reason is not None:
        style += " greyed muted"
        reason = (f"<p>Do not draw a conclusion from this result. "
                  f"{escaped_text(claim.greyed_reason)}</p>")
    return (f'<div class="{style}"><p>{escaped_text(population)} · {label_html}</p>'
            f"{meaning_html}<p>{escaped_text(claim.text)}</p><p>{numbers}</p>"
            f"{assumptions_html(claim.assumptions)}{reason}"
            f"{_context(saved)}{_evidence(claim, links)}</div>")


def _section_key(topic: Topic, saved: SavedClaim, population: str) -> str:
    """Keep notes with saved evidence across heading edits, page breaks and reordering."""
    identity = json.dumps([population, asdict(saved)], ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha256(identity.encode()).hexdigest()
    return f"{topic.key}-{saved.section}-{digest}"


def shared_sections(topic: Topic, claims: list[SavedClaim], *, population: str,
                    links: report.ReportLinks) -> list[Section]:
    """Keep each distinct saved Claim once in contribution order, with its Citations and its
    numbers at the run's confidence level (`links.level`). The first finding under each
    label explains it in one line."""
    sections = []
    seen = set()
    explained = set()
    for saved in claims:
        section = saved.section
        if section not in topic.sections:
            raise ValueError(f"Unknown section {section!r} in Topic {topic.key}")
        if not population.strip():
            raise ValueError("A saved Claim needs a population.")
        claim = saved.claim
        body = _body(saved, population, links)
        heading = section.replace("_", " ").capitalize()
        if section == "overlap":
            heading = "Observed overlap between Predictors"
        if claim.target:
            heading += f" for {claim.target}"
        if (heading, body) in seen:
            continue
        seen.add((heading, body))
        label = _status(claim)
        if label in LABEL_MEANINGS and label not in explained:
            explained.add(label)
            body = _body(saved, population, links, explain=True)
        key = _section_key(topic, saved, population)
        sections.append(Section(key=key, label=heading, finding=body))
    return sections


# --- The Raw and Clean comparison, from the Clean dataset's saved preparation history -------

# The id of the comparison's essential graph.
IMPACT_GRAPH_ID = "graph:raw-and-clean-missing"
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
                                 drawn_for=drawn_from(links, artifact_id))
    caption = (f"{chart.artifact.caption} The Raw Training panel counts the Training rows "
               "before preparation and the Clean Training panel after it, each from the "
               "summary saved with the Clean dataset.")
    return add_figure(chart, links, sources=[history], caption=caption)


def impact_html(links: report.ReportLinks, artifact_id: str | None) -> str:
    """Cite the packet snapshot behind population counts and Training distributions."""
    if artifact_id is None:
        return ("<p>Training comparisons are unavailable. There is no saved preparation "
                "history for this Clean dataset. To save one, run prepare again and use the "
                "Clean dataset it makes.</p>")
    saved = links.artifacts[artifact_id].data
    raw_rows = sum(source["rows"] for source in saved["sources"])
    quality = saved["quality"]
    training = saved.get("training") or {}
    citation = report.citation_chips([artifact_id], links)
    shown = [f"<p>The Clean dataset profile records {number_text(raw_rows)} Raw rows, "
             f"{number_text(quality['rows'])} checked after cleaning and "
             f"{number_text(saved['clean_rows'])} kept after quality checks. Of the "
             f"{number_text(saved['clean_rows'])} kept, the Split put "
             f"{number_text(saved['split_left_out'])} in no part, so no model is fitted or "
             f"scored on them. {citation}</p>",
             _history_html(saved, citation), "<h3>Training distributions</h3>"]
    rows = []
    for key, label in ((RAW_FOLDER, "Raw"), ("clean", "Clean")):
        population = training.get(key)
        if population is None:
            reason = training.get("reason") if key == RAW_FOLDER else None
            if not reason:
                reason = "No summary was saved."
            shown.append(f"<p>{label} Training comparison unavailable. "
                         f"{escaped_text(reason)}</p>")
            continue
        for column, detail in population.get("incomplete", {}).items():
            shown.append(f"<p>{label} Training comparison unavailable for "
                         f"{escaped_text(column)}. Its values were found for only "
                         f"{number_text(detail['covered_rows'])} of "
                         f"{number_text(population['rows'])} {label} Training rows. "
                         f"{escaped_text(detail['reason'])}</p>")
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
                     "values. A dash means the column has no such value: means and ranges are "
                     "for numbers with at least one value, and level shares for categories "
                     f"with at most {number_text(MOST_LEVELS_HELD)} levels.</p>")
        shown.append(f'<div class="table-scroll">{page.data_table(pd.DataFrame(rows))}</div>')
    return "\n".join(shown)
