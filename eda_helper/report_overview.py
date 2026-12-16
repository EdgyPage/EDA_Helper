"""The Report's opening findings and routes into published Topics."""

from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass

from .page import article, escaped_text
from .paths import OVERVIEW
from .records import Exposure
from .report_evidence import EvidenceIndex
from .report_pages import PageAssets, TopicPage
from .report_topics import TOPICS, PlannedTopic, Topic
from .text import number_text


@dataclass(frozen=True, kw_only=True)
class Finding:
    """A principal result with the qualifications that travel with it across selections."""

    topic: str
    text: str
    evidence: str
    warnings: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    targets: tuple[str, ...] = ()
    measure: str = ""
    group: str = ""


def _exposure_history(exposures: Sequence[Exposure]) -> str:
    items = []
    for record in exposures:
        details = [f"Run {escaped_text(record.run)}"]
        if record.dataset is not None:
            details.append(f"dataset {escaped_text(record.dataset)}")
        if record.target is not None:
            details.append(f"Target {escaped_text(record.target)}")
        items.append(f'<li>{", ".join(details)} — {escaped_text(record.status)}</li>')
    return (
        "<p>Earlier Reports may have shown results for held-out rows. The records cannot "
        "tell us who read them. Possible exposure means the rows overlap. Unknown means "
        "the records cannot rule out overlap. Disjoint means the rows do not overlap.</p>"
        "<p>If earlier results guided your choices, treat results on those same rows as "
        "exploratory. Check your choices on fresh data.</p>"
        f'<ul>{"".join(items)}</ul>')


def _link(destination: str, label: str) -> str:
    return f'<a href="{escaped_text(destination)}">{escaped_text(label)}</a>'


def _finding_html(entries: list[Finding], destination: str) -> str:
    parts = [f'<p>{escaped_text(entries[0].text)} {_link(destination, "See evidence")}</p>']
    warnings = {}
    limitations = {}
    for entry in entries:
        warnings.update(dict.fromkeys(entry.warnings))
        limitations.update(dict.fromkeys(entry.limitations))
    for warning in warnings:
        parts.append(f"<p><strong>Warning</strong> — {escaped_text(warning)}</p>")
    for limitation in limitations:
        parts.append(f"<p><strong>Limitation</strong> — {escaped_text(limitation)}</p>")
    return f'<li>{"".join(parts)}</li>'


def _routes(results: list[tuple[Finding, str, int]]) -> str:
    targets: dict[str, dict[str, int]] = {}
    measures: dict[str, dict[str, int]] = {}
    groups: dict[str, dict[str, int]] = {}
    for finding, destination, number in results:
        for target in finding.targets:
            targets.setdefault(target, {}).setdefault(destination, number)
        if finding.measure:
            label = " · ".join(filter(None, (finding.measure, finding.group)))
            measures.setdefault(label, {}).setdefault(destination, number)
        if finding.group:
            label = " · ".join(filter(None, (finding.group, finding.measure)))
            groups.setdefault(label, {}).setdefault(destination, number)
    rows = []
    routes = (("By Target", targets), ("By measure", measures), ("By group", groups))
    for heading, entries in routes:
        if entries:
            links = []
            for label, destinations in sorted(entries.items()):
                for path, number in destinations.items():
                    title = label
                    if len(destinations) > 1:
                        title = f"{label} — finding {number_text(number)}"
                    links.append(_link(path, title))
            rows.append(f'<p>{heading} — {" / ".join(links)}</p>')
    return "".join(rows)


def _unpublished(excluded: Set[str], inapplicable: Mapping[str, str] | None,
                 failed: Mapping[str, str] | None) -> dict[str, str]:
    statuses = dict.fromkeys(sorted(excluded), "Excluded")
    for status, reasons in (("Inapplicable", inapplicable), ("Failed", failed)):
        if reasons is not None:
            for key, reason in reasons.items():
                if key not in excluded:
                    statuses[key] = f"{status} — {reason}"
    return statuses


def render_overview(plans: Sequence[PlannedTopic | Topic], *,
                    pages: Mapping[str, Sequence[TopicPage]],
                    index: EvidenceIndex, findings: Sequence[Finding],
                    opening: str = "", assets: PageAssets = PageAssets(),
                    excluded: Set[str] = frozenset(),
                    withheld: Set[str] = frozenset(),
                    inapplicable: Mapping[str, str] | None = None,
                    failed: Mapping[str, str] | None = None,
                    exposures: Sequence[Exposure] = (),
                    comparisons: Sequence[tuple[str, str, str]] = ()) -> str:
    """Build the overview alongside the Topic pages, resolving only published claims."""
    questions = {plan.key: plan.question for plan in plans}
    statuses = _unpublished(excluded, inapplicable, failed)
    statuses.update(dict.fromkeys(sorted(withheld), "Excluded from this shared copy"))
    for key in statuses:
        questions.setdefault(key, TOPICS[key].question)

    shared: dict[tuple[str, str, str], list[Finding]] = {}
    for finding in findings:
        if finding.topic in questions and finding.topic not in statuses:
            identity = (finding.topic, finding.evidence, finding.text)
            shared.setdefault(identity, []).append(finding)

    published: dict[str, list[tuple[Finding, str, int]]] = {}
    claims = []
    for (topic, evidence, _), entries in shared.items():
        destination = index.href(OVERVIEW, evidence)
        claims.append(_finding_html(entries, destination))
        published.setdefault(topic, []).extend(
            (entry, destination, len(claims)) for entry in entries)

    topics = []
    for key, question in questions.items():
        if key in statuses:
            topics.append(f"<li>{escaped_text(question)} — {escaped_text(statuses[key])}</li>")
            continue
        if not pages.get(key):
            raise ValueError(f"Missing required page for Topic {key}")
        link = _link(pages[key][0].filename, question)
        routes = _routes(published.get(key, []))
        topics.append(f"<li>{link} — Completed{routes}</li>")

    sections = []
    if claims:
        summary = f'<ol>{"".join(claims)}</ol>'
        sections.append(("findings", "Principal findings", summary))
    if exposures:
        sections.append(("exposure", "Prior exposure", _exposure_history(exposures)))
    sections.append(("topics", "Topic index", f'<ul>{"".join(topics)}</ul>'))
    sections.extend(comparisons)
    body = f"<h1>Report overview</h1>{opening}{article(sections)}"
    return assets.render("Report overview", body)
