"""Render saved findings for Topics that several Workflows contribute to."""

import hashlib
import json
from dataclasses import asdict, dataclass

from . import report, wording
from .guide import ANCHOR_PREFIX, anchor_of
from .page import escaped_text
from .records import Claim, LineageEntry
from .report_evidence import EvidenceIndex
from .report_pages import Section
from .report_topics import Topic


@dataclass(frozen=True, kw_only=True)
class Finding:
    """A saved Claim and the context that must travel with it."""

    section: str
    claim: Claim
    origins: tuple[LineageEntry, ...] = ()
    warnings: tuple[str, ...] = ()


def _status(claim: Claim) -> str:
    if claim.checked_on_confirmation:
        if claim.primary:
            raise ValueError("A model checked on Confirmation cannot be primary.")
        return ("Checked on Confirmation. The run measured the score again on held-out rows "
                "that played no part in selection.")
    if claim.primary:
        return "Primary finding for a declared hypothesis"
    return "Exploratory finding"


def _links(topic: Topic, claim: Claim, evidence: EvidenceIndex,
           ledger_anchors: dict[str, str] | None) -> str:
    if not claim.citations:
        raise ValueError(f"Missing Citation for {claim.text!r}")
    # All pages of a Topic share one folder, including after pagination.
    page = f"{topic.key}.html"
    keys = list(claim.citations)
    keys.extend(anchor_of(name.removeprefix(ANCHOR_PREFIX)) for name in claim.guide_entries)
    if claim.ledger_id is not None:
        if ledger_anchors is None or claim.ledger_id not in ledger_anchors:
            raise ValueError(f"Missing Test ledger row for {claim.ledger_id!r}")
        keys.append(ledger_anchors[claim.ledger_id])
    links = []
    for key in dict.fromkeys(keys):
        href = evidence.href(page, key)
        label = evidence.label(key)
        links.append(f'<a href="{escaped_text(href)}">{escaped_text(label)}</a>')
    return f'<p>Supporting evidence and methods · {" · ".join(links)}</p>'


def _context(finding: Finding) -> str:
    parts = []
    for origin in finding.origins:
        sources = "the run"
        if origin.raw_columns:
            sources = wording.joined_as_list(origin.raw_columns)
        step = origin.step
        if origin.left_as_it_was:
            step = f"declined {step}"
        parts.append(f"<p>{escaped_text(origin.column)} came from {escaped_text(sources)} "
                     f"({escaped_text(step)}). {escaped_text(origin.reason)}</p>")
    for warning in finding.warnings:
        parts.append(f"<p><strong>Diagnostic warning</strong> · {escaped_text(warning)}</p>")
    if finding.section == "capability":
        parts.append("<p>Capability alone cannot establish process stability. "
                     "Check a control chart for this measure before using the result.</p>")
    return "".join(parts)


def _body(finding: Finding, population: str, level: float | None, links: str) -> str:
    claim = finding.claim
    if level is None:
        if claim.interval is not None:
            raise ValueError("Supply the run's confidence level for an interval.")
        level = report.DEFAULT_LEVEL
    numbers = report._claim_numbers(claim, level, "")
    reason = ""
    style = "claim numbers"
    if claim.greyed_reason is not None:
        style += " greyed muted"
        reason = (f"<p>Do not draw a conclusion from this result. "
                  f"{escaped_text(claim.greyed_reason)}</p>")
    return (f'<div class="{style}"><p>{escaped_text(population)} · {_status(claim)}</p>'
            f'<p>{escaped_text(claim.text)}</p><p>{numbers}</p>'
            f"{report._assumptions_html(claim.assumptions)}{reason}"
            f"{_context(finding)}{links}</div>")


def _section_key(topic: Topic, finding: Finding, population: str) -> str:
    """Keep notes with saved evidence across heading edits, page breaks and reordering."""
    identity = json.dumps([population, asdict(finding)], ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha256(identity.encode()).hexdigest()
    return f"{topic.key}-{finding.section}-{digest}"


def shared_sections(topic: Topic, findings: list[Finding], *, population: str,
                    evidence: EvidenceIndex, level: float | None = None,
                    ledger_anchors: dict[str, str] | None = None) -> list[Section]:
    """Keep each distinct finding once in contribution order.

    Supply the run's confidence level for intervals and ReportLinks.ledger_anchors
    for Claims that refer to a Test ledger row.
    """
    sections = []
    seen = set()
    for finding in findings:
        section = finding.section
        if section not in topic.sections:
            raise ValueError(f"Unknown section {section!r} in Topic {topic.key}")
        if not population.strip():
            raise ValueError("A finding needs a population.")
        claim = finding.claim
        body = _body(finding, population, level, _links(topic, claim, evidence, ledger_anchors))
        heading = section.replace("_", " ").capitalize()
        if section == "overlap":
            heading = "Observed overlap between Predictors"
        if claim.target:
            heading += f" for {claim.target}"
        if (heading, body) in seen:
            continue
        seen.add((heading, body))
        key = _section_key(topic, finding, population)
        sections.append(Section(key=key, heading=heading, body=body))
    return sections
