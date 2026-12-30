"""The Report's opening findings and routes into published Topics, read in the three Report
views. Brief states each Principal finding, in the run's order, with where its detail is.
Decide groups them by how sure, the verdict in each group's heading, what came out different
first, with a line under each finding giving its number beside the number the rows set aside
gave, and where to look; each finding keeps its number from the run's order. Evidence shows
everything, the run's opening among it; Brief and Decide fold the opening."""

from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass, replace

from .page import ArticleSection, article, escaped_text, link_html
from .paths import OVERVIEW, PACKET_FOLDER
from .records import Exposure
from .report_claims import (CHECKED_ON, FEWEST_FINDINGS, HOW_SURE_WORDS, NO_FINDINGS,
                            SET_ASIDE, HowSure, NumberClaim, Pointer, estimate_text,
                            few_findings_text, how_sure_words, pointer_place, pointer_text)
from .report_evidence import EvidenceIndex
from .report_pages import PageAssets, TopicPage
from .report_topics import TOPICS, PlannedTopic, Topic, elsewhere_reason, scope_reason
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


# Decide's headings over the findings of each kind of how sure, each opening with its verdict
# in the words its findings' how-sure lines open with (`report_claims.HOW_SURE_WORDS`), in the
# order Decide lists the kinds after DECIDE_FIRST_KIND's; a finding a Workflow wrote in its own
# words (`WrittenFinding`) has no how sure and comes after them all, under no heading.
HOW_SURE_HEADINGS = {
    "held": f"{HOW_SURE_WORDS['held']} {CHECKED_ON}.",
    "measured": f"{HOW_SURE_WORDS['measured']} {CHECKED_ON}, with no test of whether it is "
                "consistent.",
    "not checked": f"{HOW_SURE_WORDS['not checked']} {SET_ASIDE}.",
    "did not hold": f"{HOW_SURE_WORDS['did not hold']} {CHECKED_ON}.",
}
# The kind of how sure whose findings Decide brings first, wherever the other views list
# them: what the rows set aside gave a different number for.
DECIDE_FIRST_KIND = "did not hold"
# Decide's order of the kinds of how sure: each kind's heading and findings are put at its
# place, DECIDE_FIRST_KIND's before them all (`page.VIEWS_CSS`'s data-first), a finding in
# its Workflow's words last; the other views keep the run's order.
DECIDE_ORDER_CSS = "".join(
    f'html[data-view=decide] .view-order>[data-how-sure="{kind}"]{{order:{place}}}'
    for place, kind in enumerate([*HOW_SURE_HEADINGS, ""], start=1)
    if kind != DECIDE_FIRST_KIND)
# The kinds of how sure a test on the rows set aside decides, which Decide's line names.
VERDICT_KINDS = ("held", "did not hold")
# The one line, as HTML, saying where the Data packet is, linking its folder, and which files
# it holds.
_PACKET_LINK = link_html(f"{PACKET_FOLDER}/", PACKET_FOLDER)
_PACKET_HOLDS = escaped_text('It holds every table and graph whose caption names a file '
                             'after "Data packet:".')
PACKET_LINE = (f"The Data packet is the folder named {_PACKET_LINK}, inside the Report's "
               "folder beside this page. "
               f"{_PACKET_HOLDS}")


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
    """How sure a saved finding is, its intervals as JSON holds them, each a list."""
    fields = {**record}
    for name in ("interval", "change_interval"):
        if fields.get(name) is not None:
            fields[name] = tuple(fields[name])
    return HowSure(**fields)


def _exposure_history(exposures: Sequence[Exposure]) -> str:
    items = []
    for record in exposures:
        details = [f"Run {escaped_text(record.run)}"]
        if record.is_own:
            details = [f"Run {escaped_text(record.run)} itself, whose Report was written "
                       "before this one"]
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


def _link_words(finding: Finding, name: str, destination: str) -> tuple[str, str]:
    """The finding's words, cut where its link starts, and its link's words, which name the
    place the link, to `destination`, opens: its pointer, unless the pointer names a Data
    packet file the link doesn't open, where they name what it opens instead: the page of its
    Topic `name`, or the other Data packet file."""
    pointer = pointer_text(finding.pointer)
    file = finding.pointer.file
    opened = destination.partition("#")[0]
    if not file or opened.endswith(file):
        return finding.text.removesuffix(pointer), pointer
    if opened.endswith(".html"):
        return f"{finding.text} ", f"See its section on the {name} page."
    return f"{finding.text} ", f"See also {opened.rpartition('/')[2]}, in the Data packet."


def _decide_line(finding: Finding) -> str:
    """The line Decide shows under `finding`, adding what its sentence doesn't: its number,
    called consistent or different there where a test on the rows set aside said which
    (`VERDICT_KINDS`);
    beside it the number those rows gave, where they gave one; and where to look. A measured
    or not checked finding's number is the estimate alone, since its group heading and its
    sentence already say so and "measured" would name the wrong number."""
    words = how_sure_words(finding.how_sure, finding.interval)
    label = "Estimate"
    if words is not None and finding.how_sure.kind in VERDICT_KINDS:
        label = f"Estimate, {words.lower()} there"
    claimed = estimate_text(finding.number, finding.interval, finding.unit, level=finding.level)
    parts = [f"<b>{escaped_text(label)}:</b> {escaped_text(claimed)}"]
    if finding.how_sure.number is not None:
        checked = estimate_text(finding.how_sure.number, finding.how_sure.interval,
                                finding.unit, level=finding.level)
        parts.append(f"<b>The rows set aside gave:</b> {escaped_text(checked)}")
    parts.append(f"<b>Where to look:</b> {escaped_text(pointer_place(finding.pointer))}")
    return f'<div class="finding-line" data-show="decide">{" · ".join(parts)}</div>'


def _stated_html(finding: Finding | WrittenFinding, destination: str, name: str) -> str:
    """The finding's words with its one route to its detail, a link whose words name what it
    opens, on its Topic `name`'s page. A `WrittenFinding`'s link is "See evidence"; a
    `Finding`'s is its pointer, where the link opens the place its pointer names
    (`_link_words`), and under it is the line Decide shows (`_decide_line`)."""
    if isinstance(finding, WrittenFinding):
        return f'<p>{escaped_text(finding.text)} {link_html(destination, "See evidence")}</p>'
    stated, linked = _link_words(finding, name, destination)
    return (f"<p>{escaped_text(stated)}{link_html(destination, linked)}</p>"
            f"{_decide_line(finding)}")


def _finding_html(entries: list[Finding | WrittenFinding], destination: str, name: str
                  ) -> str:
    parts = [_stated_html(entries[0], destination, name)]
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
    """The Principal findings' numbered list in the run's order, each of `claims` a pair: a
    finding's kind of how sure, and its list item as `_finding_html` writes it. Where any has
    a kind, each run of findings of one kind is a list of its own, numbered on from the one
    before, and the first of each kind has its kind's heading before it, which only Decide
    shows; Decide puts each kind's heading and findings together, in its order
    (`DECIDE_ORDER_CSS`), each finding keeping its number."""
    if not any(kind for kind, _ in claims):
        return f'<ol>{"".join(item for _, item in claims)}</ol>'
    runs: list[tuple[str, list[str]]] = []
    for kind, item in claims:
        if runs and runs[-1][0] == kind:
            runs[-1][1].append(item)
        else:
            runs.append((kind, [item]))
    html, start, headed = [], 1, set()
    for kind, items in runs:
        placed = f' data-how-sure="{escaped_text(kind)}"'
        if kind == DECIDE_FIRST_KIND:
            placed += ' data-first="decide"'
        if kind and kind not in headed:
            headed.add(kind)
            html.append(f'<h3 data-show="decide"{placed}>'
                        f"{escaped_text(HOW_SURE_HEADINGS[kind])}</h3>")
        html.append(f'<ol start="{start}"{placed}>{"".join(items)}</ol>')
        start += len(items)
    return f'<div class="view-order">{"".join(html)}</div>'


def _declared_tests_text(count: int) -> str:
    """The line under an overview's Principal findings saying how many of the run's declared
    tests are not among them, `count`."""
    verb = "is" if count == 1 else "are"
    return (f"Of this run's declared tests, {number_text(count)} {verb} not among these "
            "Principal findings; the Test ledger has a row for each.")


def _findings_section(claims: list[tuple[str, str]],
                      findings: Sequence[Finding | WrittenFinding],
                      declared_tests_left_out: int,
                      findings_left_out: str) -> list[ArticleSection]:
    """The overview's Principal findings, its `claims` as `_grouped_html` lists them, with
    the line saying why where there are only 1 or 2; or, where the run has no finding,
    the line saying so; or nothing, where its findings are all on pages this copy leaves
    out. Under them, the lines on the declared tests they leave out, where they leave any, and
    on the results of their kind (`findings_left_out`)."""
    declared = (f"<p>{escaped_text(_declared_tests_text(declared_tests_left_out))}</p>"
                if declared_tests_left_out else "")
    if claims:
        if findings_left_out:
            declared += f"<p>{escaped_text(findings_left_out)}</p>"
        few = (f"<p>{escaped_text(few_findings_text(len(claims)))}</p>"
               if len(claims) < FEWEST_FINDINGS else "")
        return [ArticleSection(anchor="findings", label="Principal findings",
                               finding=f"{_grouped_html(claims)}{few}{declared}")]
    if not findings:
        return [ArticleSection(anchor="findings", label="Principal findings",
                               finding=f"<p>{escaped_text(NO_FINDINGS)}</p>{declared}")]
    return []


def _unpublished(excluded: Set[str], inapplicable: Mapping[str, str] | None,
                 withheld: Set[str]) -> dict[str, tuple[str, str]]:
    """Each Topic published with no page: its status and why, by key."""
    statuses = {key: ("Excluded", scope_reason(key)) for key in sorted(excluded)}
    for key, reason in (inapplicable or {}).items():
        if key not in excluded:
            statuses[key] = ("Inapplicable", reason)
    statuses.update(dict.fromkeys(sorted(withheld), (
        "Excluded from this shared copy",
        "The Report this copy was shared from holds its page.")))
    return statuses


def _unfilled_html(name: str, question_html: str, status: str, reason: str) -> str:
    """An index row with no page. Evidence shows why it is unfilled; Brief and Decide fold
    the reason under its status."""
    return (f'<li>{escaped_text(name)} {question_html} — <details class="collapsed" '
            f'data-open="evidence" open><summary>{escaped_text(status)}</summary>'
            f"{escaped_text(reason)}</details></li>")


def _index_rows(headings: Mapping[str, tuple[str, str]],
                statuses: Mapping[str, tuple[str, str]],
                pages: Mapping[str, Sequence[TopicPage]],
                published: Mapping[str, list[tuple[Finding | WrittenFinding, str, int]]],
                elsewhere: Mapping[str, Sequence[str]]) -> list[str]:
    """One index row per Topic, in `TOPICS`' order: a published one links its page; each
    other folds why it is unfilled under its status, from `statuses` or, for a Topic this
    Workflow never fills, the Workflows `elsewhere` names."""
    rows = []
    # A reader finds a Topic by its short name: each entry opens with it, its question beside.
    for key, topic in TOPICS.items():
        name, question = headings.get(key, (topic.name, topic.question))
        question_html = f'<span class="muted">({escaped_text(question)})</span>'
        if key in statuses:
            rows.append(_unfilled_html(name, question_html, *statuses[key]))
        elif key not in headings:
            reason = elsewhere_reason(elsewhere.get(key, ()))
            rows.append(_unfilled_html(name, question_html, "Not in this Report", reason))
        elif pages.get(key):
            title = link_html(pages[key][0].filename, name)
            rows.append(f"<li>{title} {question_html} — "
                        f"Completed{_routes(published.get(key, []))}</li>")
        else:
            raise ValueError(f"Missing required page for Topic {key}")
    return rows


def render_overview(plans: Sequence[PlannedTopic | Topic], *,
                    pages: Mapping[str, Sequence[TopicPage]],
                    index: EvidenceIndex,
                    findings: Sequence[Finding | WrittenFinding],
                    opening: str = "", assets: PageAssets = PageAssets(),
                    excluded: Set[str] = frozenset(),
                    withheld: Set[str] = frozenset(),
                    inapplicable: Mapping[str, str] | None = None,
                    elsewhere: Mapping[str, Sequence[str]] | None = None,
                    exposures: Sequence[Exposure] = (),
                    comparisons: Sequence[ArticleSection] = (),
                    declared_tests_left_out: int = 0,
                    findings_left_out: str = "") -> str:
    """Build the overview alongside the Topic pages, resolving only published claims. Its
    index lists every Topic in `TOPICS`' order: a published one links its page, and
    each other says why this run didn't fill it and what would, a Topic this Workflow never
    fills naming the Workflows `elsewhere` lists for it. Where the run's Principal findings
    leave out `declared_tests_left_out` of its declared tests, a line under them says how
    many; and `findings_left_out`, where given, is a line that says how many results of their
    kind they are the first of."""
    statuses = _unpublished(excluded, inapplicable, withheld)
    headings = {plan.key: (plan.name, plan.question) for plan in plans
                if plan.key not in statuses}

    shared: dict[tuple[str, str, str], list[Finding | WrittenFinding]] = {}
    for finding in findings:
        if finding.topic in headings:
            identity = (finding.topic, finding.evidence, finding.text)
            shared.setdefault(identity, []).append(finding)

    published: dict[str, list[tuple[Finding | WrittenFinding, str, int]]] = {}
    claims = []
    for (topic, evidence, _), entries in shared.items():
        destination = index.href(OVERVIEW, evidence)
        claims.append((_kind_of(entries[0]),
                       _finding_html(entries, destination, headings[topic][0])))
        published.setdefault(topic, []).extend(
            (entry, destination, len(claims)) for entry in entries)

    topics = _index_rows(headings, statuses, pages, published,
                         {} if elsewhere is None else elsewhere)
    sections = _findings_section(claims, findings, declared_tests_left_out, findings_left_out)
    if exposures:
        sections.append(ArticleSection(anchor="exposure", label="Prior exposure",
                                       finding=_exposure_history(exposures)))
    sections.append(ArticleSection(anchor="topics", label="Topic index",
                                   finding=f'<p>{PACKET_LINE}</p>'
                                           f'<ul>{"".join(topics)}</ul>'))
    sections.extend(comparisons)
    # The opening, open in Evidence, is folded in Brief and Decide, which reach the first
    # Headline within about 60 words (D14's criterion 6). It stays before the findings, since
    # its notices qualify them, under an id a reader can cite.
    folded = (f'<details id="about" class="collapsed" data-open="evidence" open><summary>'
              f"About this run</summary>{opening}</details>" if opening else "")
    body = f"<h1>Report overview</h1>{folded}{article(sections)}"
    assets = replace(assets, css=[*assets.css, DECIDE_ORDER_CSS])
    return assets.render("Report overview", body, OVERVIEW)
