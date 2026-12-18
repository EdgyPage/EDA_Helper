"""The Topics several Workflows publish, each rendered by one renderer named by its key.

Each Workflow calls a shared Topic's renderer with its own evidence, as `Part`s, and the
renderer turns the Parts into the Topic's Sections, one each, in order. The Workflows read
different steps, so what a section says is theirs. `shared_sections` renders saved Claims
for any Topic.
"""

import hashlib
import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass

from . import report, wording
from .guide import ANCHOR_PREFIX
from .page import escaped_text
from .records import Claim, LineageEntry
from .report_claims import NumberClaim
from .report_pages import Section
from .report_topics import Topic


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


def nothing_to_draw_note(why: str) -> str:
    """A section's line in its graph's place, saying `why` it has nothing to draw."""
    return f'<p class="nothing-to-draw">{escaped_text(why)}</p>'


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
    numbers = report.claim_numbers(claim, links.level, "")
    reason = ""
    style = "claim numbers"
    if claim.greyed_reason is not None:
        style += " greyed muted"
        reason = (f"<p>Do not draw a conclusion from this result. "
                  f"{escaped_text(claim.greyed_reason)}</p>")
    return (f'<div class="{style}"><p>{escaped_text(population)} · {label_html}</p>'
            f"{meaning_html}<p>{escaped_text(claim.text)}</p><p>{numbers}</p>"
            f"{report.assumptions_html(claim.assumptions)}{reason}"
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
