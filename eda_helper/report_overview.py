"""The Report's opening findings and routes into published Topics."""

from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass

from .page import ArticleSection, article, escaped_text, link_html
from .paths import OVERVIEW
from .records import Exposure
from .report_claims import (FEWEST_FINDINGS, NO_FINDINGS, HowSure, NumberClaim, Pointer,
                            few_findings_text)
from .report_evidence import EvidenceIndex
from .report_pages import PageAssets, TopicPage
from .report_topics import TOPICS, PlannedTopic, Topic
from .text import number_text


@dataclass(frozen=True, kw_only=True)
class Finding(NumberClaim):
    """A Principal finding: a claim stated with its number, interval, unit, pointer and how
    sure it is (`report_claims.NumberClaim`), its words from `report_claims.finding_text`, with
    the Topic it belongs to, the `evidence` it cites, the warnings and limitations shown with
    it, and the Targets, measure and group the overview lists it under."""

    topic: str
    evidence: str
    warnings: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    targets: tuple[str, ...] = ()
    measure: str = ""
    group: str = ""


@dataclass(frozen=True, kw_only=True)
class WrittenFinding:
    """An overview entry in words its Workflow wrote itself, with no number and interval
    required: what a Workflow lists on the overview until it states its Principal findings as
    `Finding`s."""

    topic: str
    text: str
    evidence: str
    warnings: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    targets: tuple[str, ...] = ()
    measure: str = ""
    group: str = ""


def finding_of(record: Mapping[str, object]) -> Finding | WrittenFinding:
    """The finding a publication saved as `record`, its fields as JSON holds them."""
    fields = {**record}
    for name in ("warnings", "limitations", "targets"):
        fields[name] = tuple(fields[name])
    if "text" in fields:
        return WrittenFinding(**fields)
    return Finding(**{**fields, "interval": tuple(fields["interval"]),
                      "pointer": Pointer(**fields["pointer"]),
                      "how_sure": _how_sure_of(fields["how_sure"])})


def _how_sure_of(record: Mapping[str, object]) -> HowSure:
    """How sure a saved finding is, its interval as JSON holds it, a list."""
    interval = record.get("interval")
    return HowSure(**{**record, "interval": None if interval is None else tuple(interval)})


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


def _finding_html(entries: list[Finding | WrittenFinding], destination: str) -> str:
    parts = [f'<p>{escaped_text(entries[0].text)} {link_html(destination, "See evidence")}</p>']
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


def _routes(results: list[tuple[Finding | WrittenFinding, str, int]]) -> str:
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
                    links.append(link_html(path, title))
            rows.append(f'<p>{heading} — {" / ".join(links)}</p>')
    return "".join(rows)


def _findings_section(claims: list[str], findings: Sequence[Finding | WrittenFinding]
                      ) -> list[ArticleSection]:
    """The overview's Principal findings, its `claims` as `_finding_html` writes them, with
    the line saying why where there are only 1 or 2 (D44); or, where the run has no finding,
    the line saying so; or nothing, where its findings are all on pages this copy leaves
    out."""
    if claims:
        few = (f"<p>{escaped_text(few_findings_text(len(claims)))}</p>"
               if len(claims) < FEWEST_FINDINGS else "")
        return [ArticleSection(anchor="findings", label="Principal findings",
                               finding=f'<ol>{"".join(claims)}</ol>{few}')]
    if not findings:
        return [ArticleSection(anchor="findings", label="Principal findings",
                               finding=f"<p>{escaped_text(NO_FINDINGS)}</p>")]
    return []


def _unpublished(excluded: Set[str], inapplicable: Mapping[str, str] | None
                 ) -> dict[str, str]:
    statuses = dict.fromkeys(sorted(excluded), "Excluded")
    for key, reason in (inapplicable or {}).items():
        if key not in excluded:
            statuses[key] = f"Inapplicable — {reason}"
    return statuses


def render_overview(plans: Sequence[PlannedTopic | Topic], *,
                    pages: Mapping[str, Sequence[TopicPage]],
                    index: EvidenceIndex,
                    findings: Sequence[Finding | WrittenFinding],
                    opening: str = "", assets: PageAssets = PageAssets(),
                    excluded: Set[str] = frozenset(),
                    withheld: Set[str] = frozenset(),
                    inapplicable: Mapping[str, str] | None = None,
                    exposures: Sequence[Exposure] = (),
                    comparisons: Sequence[ArticleSection] = ()) -> str:
    """Build the overview alongside the Topic pages, resolving only published claims."""
    headings = {plan.key: (plan.name, plan.question) for plan in plans}
    statuses = _unpublished(excluded, inapplicable)
    statuses.update(dict.fromkeys(sorted(withheld), "Excluded from this shared copy"))
    for key in statuses:
        headings.setdefault(key, (TOPICS[key].name, TOPICS[key].question))

    shared: dict[tuple[str, str, str], list[Finding | WrittenFinding]] = {}
    for finding in findings:
        if finding.topic in headings and finding.topic not in statuses:
            identity = (finding.topic, finding.evidence, finding.text)
            shared.setdefault(identity, []).append(finding)

    published: dict[str, list[tuple[Finding | WrittenFinding, str, int]]] = {}
    claims = []
    for (topic, evidence, _), entries in shared.items():
        destination = index.href(OVERVIEW, evidence)
        claims.append(_finding_html(entries, destination))
        published.setdefault(topic, []).extend(
            (entry, destination, len(claims)) for entry in entries)

    topics = []
    # A reader finds a Topic by its short name: each entry opens with it, its question beside.
    for key, (name, question) in headings.items():
        question_html = f'<span class="muted">({escaped_text(question)})</span>'
        if key in statuses:
            title, state = escaped_text(name), escaped_text(statuses[key])
        elif pages.get(key):
            title = link_html(pages[key][0].filename, name)
            state = f"Completed{_routes(published.get(key, []))}"
        else:
            raise ValueError(f"Missing required page for Topic {key}")
        topics.append(f"<li>{title} {question_html} — {state}</li>")

    sections = _findings_section(claims, findings)
    if exposures:
        sections.append(ArticleSection(anchor="exposure", label="Prior exposure",
                                       finding=_exposure_history(exposures)))
    sections.append(ArticleSection(anchor="topics", label="Topic index",
                                   finding=f'<ul>{"".join(topics)}</ul>'))
    sections.extend(comparisons)
    body = f"<h1>Report overview</h1>{opening}{article(sections)}"
    return assets.render("Report overview", body)
