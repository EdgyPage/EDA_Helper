"""The Report's opening findings and routes into published Topics, read in the three Report
views. Brief states each Principal finding with where its detail is. Decide groups them by how
sure, the verdict in each group's heading, with a line under each finding giving its number,
interval and where to look. Evidence shows everything, the run's opening among it; Brief and
Decide fold the opening."""

from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass

from .page import ArticleSection, article, escaped_text, link_html
from .paths import OVERVIEW, PACKET_FOLDER
from .records import Exposure
from .report_claims import (FEWEST_FINDINGS, NO_FINDINGS, HowSure, NumberClaim, Pointer,
                            estimate_text, few_findings_text, pointer_text)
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


# Decide's headings over the findings of each kind of how sure, each opening with its verdict,
# in the order the overview lists the kinds; a finding a Workflow wrote in its own words
# (`WrittenFinding`) has no how sure and comes after them all, under no heading.
HOW_SURE_HEADINGS = {
    "held": "Held up on the rows set aside for checking.",
    "measured": "Measured on the rows set aside for checking, with no test of whether it held.",
    "not checked": "Not checked on the rows set aside for checking.",
    "did not hold": "Did not hold up on the rows set aside for checking.",
}
# The kind of how sure whose findings Decide brings first, wherever the other views list
# them: what didn't hold up.
DECIDE_FIRST_KIND = "did not hold"
# The one line saying where the Data packet is and that it holds every table (D37).
PACKET_LINE = (f"The Data packet holds every table in this Report, each as a file: it is the "
               f"folder named {PACKET_FOLDER}, beside this page.")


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


def _kind_of(finding: Finding | WrittenFinding) -> str:
    """How sure `finding` is, its kind, or "" for one in its Workflow's words."""
    return finding.how_sure.kind if isinstance(finding, Finding) else ""


def _how_sure_rank(finding: Finding | WrittenFinding) -> int:
    """Where `finding`'s kind of how sure comes in the overview: in HOW_SURE_HEADINGS's
    order, and one in its Workflow's words after them all."""
    kind = _kind_of(finding)
    return list(HOW_SURE_HEADINGS).index(kind) if kind else len(HOW_SURE_HEADINGS)


def _stated_html(finding: Finding | WrittenFinding, destination: str) -> str:
    """The finding's words with its one route to its detail as a link. A `WrittenFinding`'s
    link is "See evidence"; a `Finding`'s is the pointer sentence its words end with
    (`report_claims.finding_text`), and under them is the line Decide shows: its number and
    interval, and where to look."""
    if isinstance(finding, WrittenFinding):
        return f'<p>{escaped_text(finding.text)} {link_html(destination, "See evidence")}</p>'
    pointer = pointer_text(finding.pointer)
    stated = finding.text.removesuffix(pointer)
    estimate = estimate_text(finding.number, finding.interval, finding.unit,
                             level=finding.level)
    return (f"<p>{escaped_text(stated)}{link_html(destination, pointer)}</p>"
            f'<div class="finding-line" data-show="decide"><b>Estimate:</b> '
            f"{escaped_text(estimate)} · <b>Where to look:</b> {escaped_text(pointer)}</div>")


def _finding_html(entries: list[Finding | WrittenFinding], destination: str) -> str:
    parts = [_stated_html(entries[0], destination)]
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


def _grouped_html(claims: list[tuple[str, str]]) -> str:
    """The Principal findings' numbered list, in the order of their kinds. Each of `claims`
    is a pair: a finding's kind of how sure, and its list item as `_finding_html` writes it.
    Where any has a kind, the findings of each kind are a part of their own under its heading,
    which only Decide shows, numbered on from the part before, and Decide brings
    DECIDE_FIRST_KIND's part first."""
    if not any(kind for kind, _ in claims):
        return f'<ol>{"".join(item for _, item in claims)}</ol>'
    items_by_kind: dict[str, list[str]] = {}
    for kind, item in claims:
        items_by_kind.setdefault(kind, []).append(item)
    html, start = [], 1
    for kind, items in items_by_kind.items():
        first = ' data-first="decide"' if kind == DECIDE_FIRST_KIND else ""
        heading = (f'<h3 data-show="decide">{escaped_text(HOW_SURE_HEADINGS[kind])}</h3>'
                   if kind else "")
        html.append(f'<div class="how-sure"{first}>{heading}'
                    f'<ol start="{start}">{"".join(items)}</ol></div>')
        start += len(items)
    return f'<div class="view-order">{"".join(html)}</div>'


def _findings_section(claims: list[tuple[str, str]],
                      findings: Sequence[Finding | WrittenFinding]) -> list[ArticleSection]:
    """The overview's Principal findings, its `claims` as `_grouped_html` lists them, with
    the line saying why where there are only 1 or 2 (D44); or, where the run has no finding,
    the line saying so; or nothing, where its findings are all on pages this copy leaves
    out."""
    if claims:
        few = (f"<p>{escaped_text(few_findings_text(len(claims)))}</p>"
               if len(claims) < FEWEST_FINDINGS else "")
        return [ArticleSection(anchor="findings", label="Principal findings",
                               finding=f"{_grouped_html(claims)}{few}")]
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
    # The findings of each kind of how sure in the run's order, the kinds in
    # HOW_SURE_HEADINGS's.
    for (topic, evidence, _), entries in sorted(shared.items(),
                                                key=lambda item: _how_sure_rank(item[1][0])):
        destination = index.href(OVERVIEW, evidence)
        claims.append((_kind_of(entries[0]), _finding_html(entries, destination)))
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
                                   finding=f'<p>{escaped_text(PACKET_LINE)}</p>'
                                           f'<ul>{"".join(topics)}</ul>'))
    sections.extend(comparisons)
    # The opening, open in Evidence, is folded in Brief and Decide, which reach the first
    # Headline within about 60 words (D14's criterion 6).
    folded = (f'<details class="collapsed" data-open="evidence" open><summary>About this run'
              f"</summary>{opening}</details>" if opening else "")
    body = f"<h1>Report overview</h1>{folded}{article(sections)}"
    return assets.render("Report overview", body)
