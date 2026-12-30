"""The checks a test holds on any Report's HTML (v1-13 Q52), for the Report shell's tests and
each Workflow's Report (tickets 44 to 47) and the end-to-end runs (54).

`problems_in_report(report_file, is_effects=...)` runs every check on a written Report, whose
Data packet sits beside it, and lists each problem as a sentence; an empty list is a Report
that passes. Each check is also a function of its own, so a test can plant one breach and see
it found:

- `unresolved_citations_in`: every Citation chip, and every other link into the Data packet
  (a figure's files, an Artifact table's file), opens a file there;
- `numbers_without_n_in`: every claim, figure, Artifact table and Test ledger row that shows a
  number carries "n = ...";
- `banned_wording_in`: no banned wording (`wording.banned_phrases_in`), the user's data names
  left out, as the Report lists them;
- `bars_off_zero_in`: every bar and area starts on its zero line;
- `stretched_bars_in`: bars on one zero line keep their counts' proportions, a lie factor
  within 0.95 to 1.05 for every pair;
- `methods_without_guide_links_in`: every method links its Statistics guide entry, and every
  guide link opens an entry in the Report's Methods appendix;
- `predictors_without_lineage_links_in`: every Predictor the Report uses links its Lineage;
- `sections_without_headline_in` (D14's criterion 2): every section opens with its Headline
  or its plain label;
- `unfolded_how_we_know_in` (criterion 4): How we know is folded;
- `extra_note_controls_in` (criterion 5): a page shows at most one empty Analyst note control;
- `page_without_views_in`: the page declares the three Report views and its view bar links each;
- `hidden_by_a_view_in` (D18's cross-check): no view leaves out a Principal finding, a warning
  or a Citation chip; a view may fold one, never remove it;
- `words_before_headline_in` (criterion 6): in Brief and Decide, at most about 60 words come
  before the page's first Headline;
- `headlines_with_pointers_in`: a Headline is its claim alone, its pointer a link under it;
- `views_alike_in`: on a page holding a finding, Decide shows more than Brief wherever
  Evidence does, as the view bar promises each view goes deeper (on every page but the
  overview, whose Decide adds its groups' headings and lines only where its findings say how
  sure they are);
- `interval_names_in`: a page names an interval one way, "95% interval", never "95% CI"
  beside it.

`problems_in_report` runs `words_before_headline_in` on every page but the overview, which
meets it only once the overview is laid out in views.

`in_view` reads a page as one Report view shows it (D29), as its script and the sweep's
`render` apply the view's attributes.

`topic_page_without_figure_in` (criterion 3) reads a Topic page: it draws a figure, unless it
says it has nothing to draw. It is not yet part of `problems_in_report`, since each Workflow's
Topics meet it only once that Workflow chooses its sections' essential graphs.

`principal_findings_problems_in` reads an overview's Principal findings: 1 to 5, each with a
number and its interval, or the one line saying there are none, with no row counts, test
statistics or bare ranks. It is not yet part of `problems_in_report`, since each Workflow's
Report meets it only once that Workflow states its findings through `report_claims`.

`text_outside_methods_of` reads a page's own sentences, the Methods appendix left out.

What a Report's HTML must hold for the checks to read it, as the Report modules write it:

- a Citation chip is `<a class="cite" href="packet/...">`; one with no Artifact is
  `<span class="cite-missing">`;
- a block that shows numbers has the class `numbers` (a claim, an Artifact table, a ledger
  row) or is a figure (`<figure class="figure">`), and holds an element of class `n` or
  `figure-n` reading "n = 1,234";
- a bar is `<rect class="bar">` whose `<title>` ends with its value after a colon ("north:
  412 rows"), and an area `<path class="area">` drawn with M and L commands; each starts on a
  `<line class="baseline">` in its graph;
- a method is an element of class `method` holding `<a href="#guide-...">`;
- a Predictor is `<a class="predictor" href="#lineage-...">`;
- the overview's Principal findings are the `<li>` items of `<section id="findings">`, or that
  section holds `report_claims.NO_FINDINGS`;
- the user's data names and the Predictors are listed in the JSON of
  `<script type="application/json" id="report-names">`;
- a section is a `<section>` directly in the `<article>`, opening with its `<h2>`; How we know
  is a `<details>` whose `<summary>` reads "How we know"; the empty Analyst note control has
  the class `note-slot`; a Topic page with nothing to draw holds an element of class
  `nothing-to-draw`;
- a page's Report views are listed in its `<html>`'s `data-views`, and its view bar is
  `<nav class="view-bar">` holding `<a data-view="...">` for each; a part's `data-show`,
  `data-open` and `data-first` each list views; a warning has the class `notice` or `warning`.

The reviewer judges what no check can: plainness, overclaiming and honest captions
(`docs/agents/standards.md`, "Reports are honest").
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, replace
from html.parser import HTMLParser
from pathlib import Path

import offline_policy
from eda_helper import page, report, report_history, run
from eda_helper.report_results import claims_of, ledger_entries_of, proposals_of
from eda_helper.model_cards import CARD_PREFIX
from eda_helper.paths import OVERVIEW
from eda_helper.report_claims import (FEWEST_FINDINGS, MOST_FINDINGS, NO_FINDINGS,
                                      few_findings_text)
from eda_helper.records import StepInputs
from eda_helper.run_log import read_log
from eda_helper.run_log.log import numbered_name_of
from eda_helper.text import number_text
from eda_helper.wording import banned_phrases_in
from review_output import WORD_LIMITED_VIEWS, WORDS_BEFORE_HEADLINE

STUB_REPORT = "<p>Stub Report</p>"


def stub_report(inputs: StepInputs, *, links: report.ReportLinks | None = None
                ) -> report.ReportPlan:
    """A minimal Report for testing Workflow steps, optionally with Explore charts."""
    return report.ReportPlan(context="", opening=STUB_REPORT, links=links)


# The id of the JSON block listing the Report's data names and Predictors.
NAMES_ID = "report-names"
# The Data packet's folder beside a Report, as its links name it (`paths.PACKET_FOLDER`).
PACKET_FOLDER = "packet"
# The id of the Methods appendix's section, whose guide entries may name a banned word in
# double quotes as the word itself, such as "significant" in the entry on why a Report never
# says it.
METHODS_ID = "methods"
# Elements that hold no content and have no end tag.
VOID_TAGS = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
                       "meta", "source", "track", "wbr"})
# Elements whose text is a block of its own, scanned apart from the text around it, so two
# table cells never read as one sentence.
BLOCK_TAGS = frozenset({
    "html", "body", "header", "main", "nav", "article", "section", "div", "p", "ul", "ol",
    "li", "table", "thead", "tbody", "tr", "td", "th", "caption", "h1", "h2", "h3", "h4",
    "h5", "h6", "figure", "figcaption", "details", "summary", "template", "dl", "dt", "dd",
    "svg", "g", "text", "title", "pre", "blockquote",
})
# Elements whose content is never text a reader sees.
NOT_SHOWN_TAGS = frozenset({"script", "style"})
N_TEXT = re.compile(r"\bn = \d[\d,]*")
# A bar's value, the last number after a colon in its tooltip: "north: 412 rows".
TOOLTIP_VALUE = re.compile(r":\s*([−-]?\d[\d,]*(?:\.\d+)?(?:e[−-]?\d+)?)")
NUMBER = re.compile(r"-?\d*\.?\d+(?:e-?\d+)?")
# A quoted mention, in the Methods appendix: a phrase of at most four words in double quotes.
QUOTED_MENTION = re.compile(r"[\"“](?:[^\"”\s]+\s?){1,4}[\"”]")
# A Principal finding's number, its interval as `report_claims` writes it, and what it must not
# lead with: a row count, a test statistic (or "n ="), or a rank.
FINDING_NUMBER = r"[−-]?\d[\d,]*(?:\.\d+)?"
FINDING_INTERVAL = re.compile(
    rf"\d+(?:\.\d+)?% interval {FINDING_NUMBER}%? to {FINDING_NUMBER}%?")
ROW_COUNT = re.compile(r"\d[\d,]*\s+(?:[A-Za-z]+\s+){0,3}rows?\b", re.IGNORECASE)
TEST_STATISTIC = re.compile(r"(?<![\w.])(?:[nNtzFpUHW]|χ²|chi-square)\s*[=<>≤≥]")
RANK = re.compile(r"\brank(?:s|ed|ing)?\b", re.IGNORECASE)
# How far, in px, a bar's end may sit from its zero line, for coordinates rounded in writing.
ON_THE_LINE = 0.05
# The lie factor's limits: drawn proportions against the data's (v1-08, v1-13 Q52).
LIE_FACTOR_LOW = 0.95
LIE_FACTOR_HIGH = 1.05


def links(level: float = 0.95) -> report.ReportLinks:
    """What a Report's parts link, for a run that made no Artifact, at confidence `level`: for
    a test that renders one figure or Model card on its own."""
    return report.ReportLinks(artifacts={}, predictors=[], step_titles={}, guide_titles={},
                              run="run-explore-orders-2", datasets=["clean-orders-3"],
                              units={}, made_by={}, level=level)


def report_modules() -> list[Path]:
    """Every Report module of the Toolbox, `report.py` and each `report_*.py`: what a test of
    how the Report is written reads, so a module split off or added is read too."""
    return sorted(Path(report.__file__).parent.glob("report*.py"))


def workflow_report_modules(workflow: str) -> list[Path]:
    """The modules that write one Workflow's Report: `report_<workflow>.py`, and each part
    split off it, `report_<workflow>_*.py`."""
    family = f"report_{workflow}"
    return [path for path in report_modules()
            if path.stem == family or path.stem.startswith(f"{family}_")]


def report_path(run_folder: Path) -> Path:
    """The overview for this run."""
    return run_folder / OVERVIEW


def checked_html_total(text: str, folder: Path) -> str:
    """Check the published HTML size before comparing Reports with different histories."""
    overview = folder.parent / OVERVIEW
    total = number_text(sum(page.stat().st_size for page in _pages(overview, folder)) / 2**20)
    measured = f'<p class="notice">HTML pages total {total} MiB.'
    assert measured in overview.read_text(encoding="utf-8")
    # The publisher pads the notice to keep the overview byte count stable.
    before, marker, rest = text.partition(measured)
    notice, end, after = rest.partition("</p>")
    assert marker and end
    return before + marker.replace(total, "size") + notice + end + after.lstrip(" ")


def checked_generation_metrics(html: str, folder: Path) -> str:
    """Verify variable durations and sizes before comparing stable page content."""
    metrics = report_history.report_metrics(folder.parent)
    before, marker, rest = html.partition('<p class="generation-metrics">')
    summary, end, after = rest.partition("</p>")
    assert marker and end
    # A rebuild has a different overview history and may have different notes.
    pages = [folder.parent / OVERVIEW, *folder.glob("*.html")]
    packet = folder / PACKET_FOLDER
    sizes = {"HTML": sum(page.stat().st_size for page in pages),
             "Packet": sum(p.stat().st_size for p in packet.rglob("*") if p.is_file())}
    for label, size in sizes.items():
        assert metrics[f"{label.lower()}_bytes"] == size
        measured = f"{label} bytes {number_text(size)}."
        assert measured in summary
        summary = summary.replace(measured, f"{label} bytes.")
    for stage in ("Graph", "Assembly", "Verification"):
        seconds = metrics[f"{stage.lower()}_seconds"]
        if seconds is None:
            assert stage == "Graph" and "Graph seconds unmeasured." in summary
            continue
        assert seconds >= 0 if stage == "Graph" else seconds > 0
        measured = f"{stage} seconds {number_text(seconds)}."
        assert measured in summary
        summary = summary.replace(measured, f"{stage} seconds.")
    # The publisher pads the paragraph to keep the page byte count stable.
    return before + marker + summary + end + after.lstrip(" ")


def publication_folder(run_folder: Path) -> Path:
    """The directory containing the packet linked by the current Report."""
    return report_history.published_generation(run_folder)


def topic_path(run_folder: Path, key: str) -> Path:
    """The first published page of the named Topic."""
    folder = publication_folder(run_folder)
    return folder / f"{key}.html"


def _pages(entry: Path, folder: Path) -> list[Path]:
    return [entry, *sorted(folder.glob("*.html"))]


def published_text(run_folder: Path) -> str:
    """All pages in stable order with overview links relative to the published packet."""
    entry = report_path(run_folder)
    folder = publication_folder(run_folder)
    text = entry.read_text(encoding="utf-8")
    overview = text.replace(f'href="{folder.name}/', 'href="')
    return "\n".join([overview, *(path.read_text(encoding="utf-8")
                                 for path in _pages(entry, folder)[1:])])


def _broken_links(paths: list[Path], folder: Path) -> list[str]:
    """Check each fragment on its actual page, even if another page has the same id."""
    ids = {}
    links = {}
    problems = []
    for path in paths:
        root = tree_of(path.read_text(encoding="utf-8"))
        ids[path] = ids_of(root)
        links[path] = {element.attributes[attr] for element in elements_of(root)
                       for attr in ("href", "src") if attr in element.attributes}
    for path, destinations in links.items():
        for link in sorted(destinations):
            name, _, anchor = link.partition("#")
            name = name.partition("?")[0]
            target = path.parent / name if name else path
            if target in ids:
                if anchor and anchor not in ids[target]:
                    problems.append(f"{path.name} links to a missing anchor: {link}")
            elif target == folder / PACKET_FOLDER and target.is_dir():
                continue  # The overview's packet line links the Data packet's folder.
            elif (".." in target.parts or not target.is_relative_to(folder / PACKET_FOLDER)
                  or not target.is_file()):
                problems.append(f"{path.name} links outside the published files: {link}")
    return problems


def problems_in_report(report_file: Path, *, is_effects: bool) -> list[str]:
    """Every problem in the Report at `report_file`, its Data packet beside it: each check
    here, those on a page in every Report view among them, criterion 6 on every page;
    then the page rules (`page.problems_in_page`) and the offline rule
    (`offline_policy.external_references`). `is_effects` says it is an effects run's Report,
    where causal words are allowed inside "If the drawn graph is right"."""
    assert report_file.name == OVERVIEW
    folder = publication_folder(report_file.parent)
    paths = _pages(report_file, folder)
    problems = _broken_links(paths, folder)
    text = published_text(report_file.parent)
    if NAMES_ID not in ids_of(tree_of(report_file.read_text(encoding="utf-8"))):
        problems.append("The overview omits its data names and Predictors.")
    for path in paths:
        html = path.read_text(encoding="utf-8")
        problems.extend(page.problems_in_page(html))
        problems.extend(f"{path.name}: {problem}" for problem in (
            *sections_without_headline_in(html), *unfolded_how_we_know_in(html),
            *extra_note_controls_in(html), *page_without_views_in(html),
            *hidden_by_a_view_in(html),
            *words_before_headline_in(html), *headlines_with_pointers_in(html),
            *interval_names_in(html),
            *(views_alike_in(html) if path.name != OVERVIEW else ())))
        problems.extend(f"Loads from outside its file: {found}"
                        for found in offline_policy.external_references(html))
    return [*problems, *unresolved_citations_in(text, folder),
            *numbers_without_n_in(text),
            *banned_wording_in(text, is_effects=is_effects),
            *bars_off_zero_in(text),
            *stretched_bars_in(text),
            *methods_without_guide_links_in(text),
            *predictors_without_lineage_links_in(text)]


# --- The page as a tree -----------------------------------------------------------------------


@dataclass
class Element:
    """One element of a page: its tag, its attributes, and its children, text or elements."""

    tag: str
    attributes: dict[str, str]
    children: list[Element | str] = field(default_factory=list)

    def classes(self) -> list[str]:
        """The element's classes."""
        return self.attributes.get("class", "").split()


class _TreeBuilder(HTMLParser):
    """Builds a page's tree of elements from its HTML, character references read as text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Element("document", {})
        self.open_elements = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        element = Element(tag, {name: value or "" for name, value in attrs})
        self.open_elements[-1].children.append(element)
        if tag not in VOID_TAGS:
            self.open_elements.append(element)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        element = Element(tag, {name: value or "" for name, value in attrs})
        self.open_elements[-1].children.append(element)

    def handle_endtag(self, tag: str) -> None:
        open_tags = [element.tag for element in self.open_elements]
        if tag not in open_tags[1:]:
            return
        while self.open_elements[-1].tag != tag:
            self.open_elements.pop()
        self.open_elements.pop()

    def handle_data(self, data: str) -> None:
        self.open_elements[-1].children.append(data)


def file_names_in(packet: Path) -> dict[str, str]:
    """The name of the files of each model in the run log of `packet`, its scripts' and its
    weights', by the model's identifier: its number's."""
    return {row.model: numbered_name_of(row.parameters["fit"]) for row in read_log(packet)
            if row.action == "model_fitted"}


def tree_of(text: str) -> Element:
    """The page `text` as a tree of elements."""
    builder = _TreeBuilder()
    builder.feed(text)
    builder.close()
    return builder.root


def elements_of(root: Element) -> list[Element]:
    """Every element under `root`, `root` first, in the page's order."""
    found = [root]
    for child in root.children:
        if isinstance(child, Element):
            found += elements_of(child)
    return found


def text_of(element: Element) -> str:
    """All the text under `element` a reader sees, scripts and styles left out."""
    if element.tag in NOT_SHOWN_TAGS:
        return ""
    return "".join(child if isinstance(child, str) else text_of(child)
                   for child in element.children)


def ids_of(root: Element) -> set[str]:
    """Every id under `root`."""
    return {element.attributes["id"] for element in elements_of(root)
            if "id" in element.attributes}


# --- Citations ------------------------------------------------------------------------------


@dataclass(frozen=True)
class RenderedInventory:
    claims: tuple[str, ...]
    citations: tuple[str, ...]
    warnings: tuple[str, ...]


def rendered_inventory(text: str) -> RenderedInventory:
    """Keep repeated findings, chips and notices independent of their page order."""
    claims = []
    citations = []
    warnings = []
    for element in elements_of(tree_of(text)):
        classes = element.classes()
        if "claim-text" in classes:
            claims.append("".join(child if isinstance(child, str) else text_of(child)
                                  for child in element.children
                                  if isinstance(child, str) or "badge" not in child.classes()))
        if "cite" in classes:
            citations.append(element.attributes["data-artifact"])
        if "notice" in classes:
            warnings.append(text_of(element))
        elif element.tag == "p" and text_of(element).startswith("Warning: "):
            warnings.append(text_of(element).removeprefix("Warning: "))
    return RenderedInventory(tuple(sorted(claims)), tuple(sorted(citations)),
                             tuple(sorted(warnings)))


@dataclass(frozen=True)
class ReportInventory:
    claims: tuple[str, ...]
    citations: tuple[tuple[str, ...], ...]
    warnings: tuple[str, ...]
    artifacts: frozenset[str]
    graphs: frozenset[str]
    methods: frozenset[str]
    notes: dict[str, str]
    model_count: int
    dangling_citations: tuple[str, ...]
    rendered: RenderedInventory | None = None


def report_inventory(inputs: StepInputs) -> ReportInventory:
    """Snapshot the evidence handed to a Report, preserving Claim order and multiplicity."""
    artifacts = report.links_of(inputs, []).artifacts
    claims = claims_of(inputs)
    methods = {entry.method for entry in ledger_entries_of(inputs)}
    missing = []
    for claim in claims:
        methods.update(claim.guide_entries)
        if not claim.citations:
            missing.append(claim.text)
        missing.extend(key for key in claim.citations if key not in artifacts)
    warnings = []
    for proposal in proposals_of(inputs):
        warnings.extend(proposal.warn)
        missing.extend(key for key in proposal.artifact_ids if key not in artifacts)
    return ReportInventory(
        claims=tuple(claim.text for claim in claims),
        citations=tuple(tuple(claim.citations) for claim in claims),
        warnings=tuple(warnings), artifacts=frozenset(artifacts),
        graphs=frozenset(key for key, item in artifacts.items() if item.kind == "graph"),
        methods=frozenset(methods), notes=dict(inputs.run_file.get(report.NOTES_SECTION, {})),
        model_count=sum(key.startswith(f"{CARD_PREFIX}:") for key in artifacts),
        dangling_citations=tuple(missing))


def saved_report_inventory(saved: run.Run) -> ReportInventory:
    """Include the runner's and Report's packet files, without rerunning any step."""
    folder = saved._folder
    content = run.read_run_file(folder / run.RUN_FILE)
    earlier = {}
    for name, fingerprint in run.step_fingerprints_of(folder.parent, content).items():
        result = run.saved_result(folder, name, fingerprint)
        assert result is not None, name
        earlier[name] = result
    sections = {**content, report.NOTES_SECTION: run.read_notes(folder / run.NOTES_FILE)}
    facts = report_inventory(StepInputs(run_file=sections, earlier=earlier,
                                       study_folder=folder.parent))
    published = publication_folder(folder)
    packet = published / run.PACKET_FOLDER
    artifacts = set()
    graphs = set()
    for path in packet.glob("*/*"):
        if path.suffix in {".csv", ".json", ".svg"}:
            key = f"{path.parent.name}:{path.stem}"
            artifacts.add(key)
            if path.suffix == ".svg":
                graphs.add(key)
    text = published_text(folder)
    problems = unresolved_citations_in(text, published)
    rendered = rendered_inventory(checked_html_total(text, published))
    return replace(facts, rendered=rendered, artifacts=frozenset(artifacts),
                   graphs=frozenset(graphs),
                   dangling_citations=(*facts.dangling_citations, *problems))


def unresolved_citations_in(text: str, report_folder: Path) -> list[str]:
    """Each Citation chip in the page `text` that opens no file, and each other link into the
    Data packet (a figure's files, an Artifact table's file) that names none: a chip whose
    Artifact the run's results didn't hold, or a link that names no file under
    `report_folder`, where the Report and its Data packet are written."""
    problems = []
    for element in elements_of(tree_of(text)):
        link = element.attributes.get("href", "")
        if "cite-missing" in element.classes():
            problems.append(f"A Citation names no Artifact the run made: {text_of(element)}")
        elif element.tag == "a" and "cite" in element.classes():
            if (not link.startswith(f"{PACKET_FOLDER}/") or ".." in Path(link).parts
                    or not (report_folder / link).is_file()):
                problems.append(f"A Citation opens no file in the Data packet: {link}")
        elif (element.tag == "a" and link.startswith(f"{PACKET_FOLDER}/")
              and not (report_folder / link).is_file()
              and not (link == f"{PACKET_FOLDER}/" and (report_folder / link).is_dir())):
                problems.append(f"A link names no file in the Data packet: {link}")
    return problems


# --- n ----------------------------------------------------------------------------------------


def numbers_without_n_in(text: str) -> list[str]:
    """Each block of the page `text` that shows numbers (a claim, a figure, an Artifact table
    or a Test ledger row) and doesn't say its n."""
    problems = []
    for element in elements_of(tree_of(text)):
        shows_numbers = ("numbers" in element.classes()
                         or (element.tag == "figure" and "figure" in element.classes()))
        if shows_numbers and not _says_its_n(element):
            problems.append(f"Numbers with no n: {_short(text_of(element))}")
    return problems


def _says_its_n(block: Element) -> bool:
    """Whether `block` holds an element of class `n` or `figure-n` that reads "n = ..."."""
    for element in elements_of(block):
        is_n = "n" in element.classes() or "figure-n" in element.classes()
        if is_n and N_TEXT.search(text_of(element)):
            return True
    return False


# --- Banned wording ---------------------------------------------------------------------------


def banned_wording_in(text: str, *, is_effects: bool) -> list[str]:
    """Every banned phrase (`wording.banned_phrases_in`) in the text the page `text` shows,
    block by block, in the page's order. The user's data names, as the page's `report-names`
    block lists them, are left out first, since a column may be named "Average wait"; so is
    a banned word named in double quotes in the Methods appendix, as the word itself."""
    root = tree_of(text)
    names = _names_of(root)
    found = []
    for block, in_appendix in _blocks_of(root, in_appendix=False):
        shown = _without_names(_own_text_of(block), names["data_names"])
        if in_appendix:
            shown = _without_quoted_mentions(shown, is_effects)
        found += banned_phrases_in(shown, is_effects=is_effects, inside_conditional=False)
    return found


def principal_findings_problems_in(overview_html: str) -> list[str]:
    """Each way the overview page `overview_html` breaks what its Principal findings must be:
    1 to 5 findings, with the line saying why under 1 or 2 (D44), each with a number and its
    interval and none leading with a row count, a test statistic or a rank with no score; or,
    in their place, the one line saying there are none (`report_claims.NO_FINDINGS`)."""
    sections = [element for element in elements_of(tree_of(overview_html))
                if element.tag == "section" and element.attributes.get("id") == "findings"]
    if not sections:
        return ["The overview has no Principal findings, nor the line saying there are none."]
    items = [element for element in elements_of(sections[0]) if element.tag == "li"]
    if not items:
        if NO_FINDINGS in " ".join(text_of(sections[0]).split()):
            return []
        return ["The Principal findings section holds no finding, nor the line saying there "
                "are none."]
    problems = []
    if not 0 < len(items) <= MOST_FINDINGS:
        problems.append(f"The overview leads with {len(items)} Principal findings, more than "
                        f"{MOST_FINDINGS}.")
    elif (len(items) < FEWEST_FINDINGS
          and few_findings_text(len(items)) not in " ".join(text_of(sections[0]).split())):
        problems.append(f"The overview leads with {len(items)} Principal findings and no line "
                        "saying only that many came with an interval.")
    for item in items:
        problems += _finding_problems_in(" ".join(text_of(item).split()))
    return problems


def _finding_problems_in(text: str) -> list[str]:
    """Each way the Principal finding `text` breaks its rules: no interval, no number beside
    it, a row count, a test statistic or "n =", or a rank."""
    problems = []
    if not FINDING_INTERVAL.search(text):
        problems.append(f"A Principal finding with no interval: {_short(text)}")
    elif not re.search(FINDING_NUMBER, FINDING_INTERVAL.sub("", text)):
        problems.append(f"A Principal finding with an interval and no number: {_short(text)}")
    for pattern, what in ((ROW_COUNT, "a row count"), (TEST_STATISTIC, "a test statistic"),
                          (RANK, "a rank")):
        if pattern.search(text):
            problems.append(f"A Principal finding with {what}: {_short(text)}")
    return problems


# --- A section's shape (D14's criteria 2 to 5) -----------------------------------------------


HOW_WE_KNOW = "How we know"


def sections_without_headline_in(html: str) -> list[str]:
    """Each section of the page `html`'s article that doesn't open with its Headline or plain
    label (D14's criterion 2): an `<h2>` with text, nothing before it."""
    problems = []
    for article in _elements_tagged(tree_of(html), "article"):
        for section in _child_elements(article):
            if section.tag != "section":
                continue
            opening = next((child for child in section.children
                            if isinstance(child, Element) or child.strip()), None)
            if (not isinstance(opening, Element) or opening.tag != "h2"
                    or not text_of(opening).strip()):
                problems.append(f"The section {section.attributes.get('id', '')!r} doesn't "
                                "open with a Headline or a plain label.")
    return problems


def topic_page_without_figure_in(html: str) -> list[str]:
    """The problem, if any, with the Topic page `html` drawing no figure (D14's criterion 3):
    one it shows, not one inside a Citation chip's preview, unless the page says it has
    nothing to draw."""
    shown = _shown_elements(tree_of(html))
    if any(element.tag == "figure" or "nothing-to-draw" in element.classes()
           for element in shown):
        return []
    return ["The Topic page draws no figure and doesn't say it has nothing to draw."]


def unfolded_how_we_know_in(html: str) -> list[str]:
    """Each How we know on the page `html` shown unfolded (D14's criterion 4): its label is
    anything but the summary of a closed `<details>`."""
    problems = []
    for parent, label in _how_we_know_labels(tree_of(html), None):
        folded = (label.tag == "summary" and parent is not None and parent.tag == "details"
                  and "open" not in parent.attributes)
        if not folded:
            problems.append(f"How we know shows unfolded, under a <{label.tag}>.")
    return problems


def extra_note_controls_in(html: str) -> list[str]:
    """The problem, if any, with the page `html` showing more than one empty Analyst note
    control (D14's criterion 5)."""
    controls = [element for element in elements_of(tree_of(html))
                if "note-slot" in element.classes()]
    if len(controls) <= 1:
        return []
    return [f"The page shows {len(controls)} empty Analyst note controls, not one."]


def _child_elements(element: Element) -> list[Element]:
    """The elements directly under `element`."""
    return [child for child in element.children if isinstance(child, Element)]


def _elements_tagged(root: Element, tag: str) -> list[Element]:
    return [element for element in elements_of(root) if element.tag == tag]


def _shown_elements(root: Element) -> list[Element]:
    """Every element under `root` but those in a `<template>`, which a page never shows by
    itself."""
    if root.tag == "template":
        return []
    found = [root]
    for child in _child_elements(root):
        found += _shown_elements(child)
    return found


def _how_we_know_labels(element: Element, parent: Element | None
                        ) -> list[tuple[Element | None, Element]]:
    """Each element under `element` whose text is How we know's label and none of whose
    children's is, with its parent."""
    found = []
    for child in _child_elements(element):
        found += _how_we_know_labels(child, element)
    if not found and " ".join(text_of(element).split()) == HOW_WE_KNOW:
        return [(parent, element)]
    return found


# --- The Report views (D17 to D20, D29), D18's cross-check and D14's criterion 6 -------------


def in_view(html: str, view: str) -> Element:
    """The page `html` as the Report view `view` shows it (D29), as a tree: each part whose
    `data-show` doesn't list the view left out, each `<details>` whose `data-open` lists it
    open and each other with a `data-open` folded, and each part whose `data-first` lists it
    before its siblings. A page that declares no views is read as it opens, in Evidence."""
    root = tree_of(html)
    declared = [element for element in elements_of(root)
                if element.tag == "html" and "data-views" in element.attributes]
    return _as_shown(root, view if declared else page.OPENING_VIEW)


def _lists(element: Element, attribute: str, view: str) -> bool:
    """Whether the element's `attribute` lists the view `view`."""
    return view in element.attributes.get(attribute, "").split()


def _as_shown(element: Element, view: str) -> Element:
    attributes = dict(element.attributes)
    if "data-open" in attributes:
        attributes.pop("open", None)
        if _lists(element, "data-open", view):
            attributes["open"] = ""
    children = [child if isinstance(child, str) else _as_shown(child, view)
                for child in element.children
                if isinstance(child, str) or "data-show" not in child.attributes
                or _lists(child, "data-show", view)]
    children.sort(key=lambda child: not (isinstance(child, Element)
                                         and _lists(child, "data-first", view)))
    return Element(element.tag, attributes, children)


def page_without_views_in(html: str) -> list[str]:
    """The problem, if any, with the page `html` not declaring the three Report views on its
    `<html>`, or having no view bar linking to each."""
    elements = elements_of(tree_of(html))
    declared = [element.attributes.get("data-views") for element in elements
                if element.tag == "html"]
    if declared != [" ".join(page.VIEWS)]:
        return [f"The page declares the Report views {declared}, not "
                f"{' '.join(page.VIEWS)!r}."]
    bars = [element for element in elements if "view-bar" in element.classes()]
    if not bars:
        return ["The page has no view bar."]
    linked = {element.attributes.get("data-view") for bar in bars
              for element in elements_of(bar) if element.tag == "a"}
    missing = [view for view in page.VIEWS if view not in linked]
    if missing:
        return [f"The page's view bar has no link to {', '.join(missing)}."]
    return []


def hidden_by_a_view_in(html: str) -> list[str]:
    """Each Principal finding, warning or Citation chip on the page `html` some Report view
    leaves out (D18's cross-check), naming the view and what it hides. A folded one is
    shown."""
    held = _held_items_of(tree_of(html))
    problems = []
    for view in page.VIEWS:
        shown = _held_items_of(in_view(html, view))
        for (what, text), count in held.items():
            if shown.get((what, text), 0) < count:
                problems.append(f"The {view.title()} view hides {what}: {_short(text)}")
    return problems


def _held_items_of(root: Element) -> dict[tuple[str, str], int]:
    """How many times the page `root` holds each Principal finding, by each of its paragraphs
    but its warnings, each warning and each Citation chip, by its Artifact, those in a
    Citation chip's preview left out."""
    held: dict[tuple[str, str], int] = {}
    shown = _shown_elements(root)
    findings = [element for element in shown
                if element.tag == "section" and element.attributes.get("id") == "findings"]
    items = [element for section in findings for element in elements_of(section)
             if element.tag == "li"]
    for item in items:
        paragraphs = [element for element in elements_of(item) if element.tag == "p"
                      and not _is_warning(element)] or [item]
        for paragraph in paragraphs:
            _count(held, ("a Principal finding", " ".join(text_of(paragraph).split())))
    for element in shown:
        if _is_warning(element):
            _count(held, ("a warning", " ".join(text_of(element).split())))
        elif element.tag == "a" and "cite" in element.classes():
            _count(held, ("the Citation chip", element.attributes.get("data-artifact", "")))
    return held


def _is_warning(element: Element) -> bool:
    return bool({"notice", "warning"} & set(element.classes()))


def _count(counts: dict[tuple[str, str], int], key: tuple[str, str]) -> None:
    counts[key] = counts.get(key, 0) + 1


def words_before_headline_in(html: str) -> list[str]:
    """Each Report view, of Brief and Decide, in which the page `html` shows more than about
    60 words before its first Headline, its first `<h2>` (D14's criterion 6). The page's
    title, its navigation and the inside of a folded part aren't counted."""
    problems = []
    for view in WORD_LIMITED_VIEWS:
        words = len(" ".join(_text_before_headline(in_view(html, view))[0]).split())
        if words > WORDS_BEFORE_HEADLINE:
            problems.append(f"The {view.title()} view shows {words} words before the first "
                            f"Headline, more than {WORDS_BEFORE_HEADLINE}.")
    return problems


def _text_before_headline(element: Element) -> tuple[list[str], bool]:
    """The text under `element` a reader reads before the first `<h2>`, and whether one was
    reached: the page's `<head>` and title, its navigation, scripts, styles, previews and the
    inside of a folded `<details>` left out."""
    if element.tag == "h2":
        return [], True
    if element.tag in {"head", "h1", "nav", "template", *NOT_SHOWN_TAGS}:
        return [], False
    folded = element.tag == "details" and "open" not in element.attributes
    texts: list[str] = []
    for child in element.children:
        if isinstance(child, str):
            texts.append(child)
            continue
        if folded and child.tag != "summary":
            continue
        found, reached = _text_before_headline(child)
        texts += found
        if reached:
            return texts, True
    return texts, False


# How a pointer's sentence opens (`report_claims.pointer_text`).
POINTER_OPENING = "See the "
# An interval named at its level, as "95% interval" or "95% CI".
INTERVAL_NAMED = re.compile(r"\d% interval\b")
CI_NAMED = re.compile(r"\d% CI\b")


def headlines_with_pointers_in(html: str) -> list[str]:
    """Each Headline on the page `html`, a section's `<h2>`, that holds a pointer's sentence:
    a Headline is its claim alone, and its pointer is a link under it."""
    problems = []
    for article in _elements_tagged(tree_of(html), "article"):
        for section in _child_elements(article):
            for heading in _child_elements(section):
                said = " ".join(text_of(heading).split())
                if heading.tag == "h2" and POINTER_OPENING in said:
                    problems.append(f"A Headline holds its pointer: {_short(said)}")
    return problems


# The marks a page writes for a finding: a Headline's how-sure line, and a claim's card.
FINDING_MARKS = ('<p class="how-sure"', '<div class="claim"')


def views_alike_in(html: str) -> list[str]:
    """The problem, if any, with the page `html` holding a finding (FINDING_MARKS) and
    showing the same in Decide as in Brief while Evidence shows more: the view bar promises
    each view goes deeper (`page.VIEW_SHOWS`). Decide adds how sure each finding is, so a
    page with no finding, such as one of Proposals only, has nothing for it to add and isn't
    read. The inside of a folded part isn't shown."""
    if not any(mark in html for mark in FINDING_MARKS):
        return []
    brief = seen_text_of(in_view(html, "brief"))
    decide = seen_text_of(in_view(html, "decide"))
    evidence = seen_text_of(in_view(html, "evidence"))
    if brief == decide != evidence:
        return ["Brief and Decide show the same page, though Evidence shows more."]
    return []


def seen_text_of(element: Element) -> str:
    """The text a reader sees under `element`, its spaces made single: the page's `<head>`,
    scripts, styles, previews and the inside of a folded `<details>` but its summary left
    out."""
    if element.tag in {"head", "template", *NOT_SHOWN_TAGS}:
        return ""
    folded = element.tag == "details" and "open" not in element.attributes
    parts = [child if isinstance(child, str) else seen_text_of(child)
             for child in element.children
             if isinstance(child, str) or not folded or child.tag == "summary"]
    return " ".join(" ".join(parts).split())


def interval_names_in(html: str) -> list[str]:
    """The problem, if any, with the page `html` naming an interval two ways: "95% interval"
    (`report_claims.interval_words`) and "95% CI" beside it."""
    text = " ".join(text_of(tree_of(html)).split())
    found = CI_NAMED.search(text)
    if found and INTERVAL_NAMED.search(text):
        return [f"The page names an interval as a CI beside an interval: "
                f"{_short(text[max(0, found.start() - 40):found.end() + 40])}"]
    return []


def text_outside_methods_of(text: str) -> str:
    """The text the page `text` shows outside its Methods appendix, block by block, joined by
    spaces: the Report's own sentences, without the Statistics guide entries it copies, whose
    worked examples are written at their own level, such as "95% interval"."""
    root = tree_of(text)
    return " ".join(_own_text_of(block) for block, in_appendix
                    in _blocks_of(root, in_appendix=False) if not in_appendix)


def _names_of(root: Element) -> dict[str, list[str]]:
    """The page's `report-names` block: its data names and its Predictors; empty lists for a
    page without one."""
    for element in elements_of(root):
        if element.tag == "script" and element.attributes.get("id") == NAMES_ID:
            return json.loads(text_of_script(element))
    return {"data_names": [], "predictors": []}


def text_of_script(element: Element) -> str:
    """The content of a `<script>` element, which `text_of` leaves out."""
    return "".join(child for child in element.children if isinstance(child, str))


def _blocks_of(element: Element, in_appendix: bool) -> list[tuple[Element, bool]]:
    """Each block element under `element`, `element` first, each with whether it sits in the
    Methods appendix."""
    in_appendix = in_appendix or element.attributes.get("id") == METHODS_ID
    found = []
    if element.tag in BLOCK_TAGS:
        found.append((element, in_appendix))
    for child in element.children:
        if isinstance(child, Element) and child.tag not in NOT_SHOWN_TAGS:
            found += _blocks_of(child, in_appendix)
    return found


def _own_text_of(block: Element) -> str:
    """The text of `block` outside any block inside it, which is read on its own."""
    parts = []
    for child in block.children:
        if isinstance(child, str):
            parts.append(child)
        elif child.tag not in BLOCK_TAGS and child.tag not in NOT_SHOWN_TAGS:
            parts.append(_own_text_of(child))
    return "".join(parts)


def _without_names(text: str, names: list[str]) -> str:
    """`text` with each of `names` taken out where it stands as a whole name, the longest
    first."""
    for name in sorted(names, key=len, reverse=True):
        # Only a name the text holds is searched for: a prepare Report lists hundreds of
        # names over thousands of blocks.
        if name in text:
            text = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", " ", text)
    return text


def _without_quoted_mentions(text: str, is_effects: bool) -> str:
    """`text` with each short phrase in double quotes that holds banned wording taken out: a
    guide entry naming the word as a word."""
    kept = text
    for match in QUOTED_MENTION.finditer(text):
        if banned_phrases_in(match.group(), is_effects=is_effects, inside_conditional=False):
            kept = kept.replace(match.group(), " ")
    return kept


# --- Bars and areas -------------------------------------------------------------------------


@dataclass
class _Line:
    """A graph's zero line, from (x1, y1) to (x2, y2)."""

    x1: float
    y1: float
    x2: float
    y2: float

    def is_across(self) -> bool:
        """Whether the line runs across, so its bars stand up from it or hang down."""
        return abs(self.y1 - self.y2) < ON_THE_LINE


@dataclass
class _Bar:
    """A bar as drawn, and the value its tooltip gives."""

    x: float
    y: float
    width: float
    height: float
    value: float | None
    tooltip: str


def bars_off_zero_in(text: str) -> list[str]:
    """Each bar or area of the page `text` that doesn't start on a zero line of its graph: a
    bar standing on, or hanging from, a line across, by the sign of its value; a bar lying
    along a line down; an area whose lowest point sits on a line across. A bar or area in a
    graph with no zero line is one too."""
    problems = []
    for graph in _graphs_of(text):
        lines = _baselines_of(graph)
        for bar in _bars_of(graph):
            line = _line_of(bar, lines)
            if line is None:
                problems.append(f"A bar with no zero line under it: {bar.tooltip}")
            elif not _starts_on(bar, line):
                problems.append(f"A bar off its zero line: {bar.tooltip}")
        for area in _areas_of(graph):
            if not _area_starts_on_a_line(area, lines):
                problems.append(f"An area off its zero line: {area}")
    return problems


def stretched_bars_in(text: str) -> list[str]:
    """Each zero line of the page `text` whose bars don't keep their values' proportions: for
    any two bars, length over value differs by more than the lie factor allows (0.95 to
    1.05), or a bar of value zero is drawn longer than the rounding allows. A bar whose
    tooltip gives no value is one too."""
    problems = []
    for graph in _graphs_of(text):
        lines = _baselines_of(graph)
        for index, line in enumerate(lines):
            bars = [bar for bar in _bars_of(graph) if _line_of(bar, lines) is lines[index]]
            problems += _stretched_on(bars, line)
    return problems


def _stretched_on(bars: list[_Bar], line: _Line) -> list[str]:
    """The problems of `bars` on one zero line, `line`: a value missing, a zero drawn, or
    lengths out of proportion."""
    problems = []
    ratios = []
    for bar in bars:
        length = _length_of(bar, line)
        if bar.value is None:
            problems.append(f"A bar whose tooltip gives no value: {bar.tooltip}")
        elif bar.value == 0:
            if length > ON_THE_LINE:
                problems.append(f"A bar of value 0 drawn {length:g} px long: {bar.tooltip}")
        else:
            ratios.append((length / abs(bar.value), bar.tooltip))
    if ratios:
        longest = max(ratios)
        shortest = min(ratios)
        # Every pair's lie factor within LIE_FACTOR_LOW to LIE_FACTOR_HIGH: the longest
        # length per unit of value over the shortest, the widest pair, keeps to the tighter.
        widest_allowed = min(LIE_FACTOR_HIGH, 1 / LIE_FACTOR_LOW)
        if shortest[0] == 0 or longest[0] / shortest[0] > widest_allowed:
            problems.append(f"Bars out of proportion (lie factor outside {LIE_FACTOR_LOW} to "
                            f"{LIE_FACTOR_HIGH}): {shortest[1]} against {longest[1]}")
    return problems


def _graphs_of(text: str) -> list[Element]:
    """Every graph, `<svg>`, of the page `text`, previews in templates left out: each is a
    copy of a graph the page shows."""
    return _graphs_under(tree_of(text))


def _graphs_under(element: Element) -> list[Element]:
    """Every graph under `element`, outside any template."""
    if element.tag == "svg":
        return [element]
    found = []
    for child in element.children:
        if isinstance(child, Element) and child.tag != "template":
            found += _graphs_under(child)
    return found


def _baselines_of(graph: Element) -> list[_Line]:
    """Each zero line of `graph`."""
    return [_Line(*(float(element.attributes.get(name, "0"))
                    for name in ("x1", "y1", "x2", "y2")))
            for element in elements_of(graph)
            if element.tag == "line" and "baseline" in element.classes()]


def _bars_of(graph: Element) -> list[_Bar]:
    """Each bar of `graph`, with its value read from its tooltip."""
    bars = []
    for element in elements_of(graph):
        if element.tag == "rect" and "bar" in element.classes():
            tooltip = "".join(text_of(child) for child in element.children
                              if isinstance(child, Element) and child.tag == "title")
            values = TOOLTIP_VALUE.findall(tooltip)
            value = None
            if values:
                value = float(values[-1].replace(",", "").replace("−", "-"))
            bars.append(_Bar(*(float(element.attributes.get(name, "0"))
                               for name in ("x", "y", "width", "height")),
                             value=value, tooltip=tooltip))
    return bars


def _areas_of(graph: Element) -> list[str]:
    """The path of each area of `graph`."""
    return [element.attributes.get("d", "") for element in elements_of(graph)
            if element.tag == "path" and "area" in element.classes()]


def _line_of(bar: _Bar, lines: list[_Line]) -> _Line | None:
    """The zero line `bar` belongs to: a line across whose span covers the bar's width, or a
    line down whose span covers its height; None where none does."""
    for line in lines:
        if line.is_across():
            low, high = sorted((line.x1, line.x2))
            if low - 1 <= bar.x and bar.x + bar.width <= high + 1:
                return line
        else:
            low, high = sorted((line.y1, line.y2))
            if low - 1 <= bar.y and bar.y + bar.height <= high + 1:
                return line
    return None


def _starts_on(bar: _Bar, line: _Line) -> bool:
    """Whether `bar` starts on `line`: standing on it, or hanging from it for a value below
    zero; or, on a line down, starting at it and running right, or left for a value below
    zero."""
    is_below_zero = bar.value is not None and bar.value < 0
    if line.is_across():
        if is_below_zero:
            return abs(bar.y - line.y1) <= ON_THE_LINE
        return abs(bar.y + bar.height - line.y1) <= ON_THE_LINE
    if is_below_zero:
        return abs(bar.x + bar.width - line.x1) <= ON_THE_LINE
    return abs(bar.x - line.x1) <= ON_THE_LINE


def _length_of(bar: _Bar, line: _Line) -> float:
    """How long `bar` is drawn, away from its zero line."""
    if line.is_across():
        return bar.height
    return bar.width


def _area_starts_on_a_line(path: str, lines: list[_Line]) -> bool:
    """Whether the area drawn by `path`, in M and L commands, has its lowest point on a zero
    line across that spans it."""
    numbers = [float(number) for number in NUMBER.findall(path)]
    xs = numbers[0::2]
    ys = numbers[1::2]
    if not ys:
        return False
    lowest = max(ys)
    for line in lines:
        low, high = sorted((line.x1, line.x2))
        spans = low - 1 <= min(xs) and max(xs) <= high + 1
        if line.is_across() and spans and abs(lowest - line.y1) <= ON_THE_LINE:
            return True
    return False


# --- Guide links and Lineage links ----------------------------------------------------------


def methods_without_guide_links_in(text: str) -> list[str]:
    """Each method of the page `text` that links no Statistics guide entry, and each guide link
    that opens no entry in the page (its Methods appendix)."""
    root = tree_of(text)
    ids = ids_of(root)
    problems = []
    for element in elements_of(root):
        if "method" in element.classes():
            links = [link for link in elements_of(element) if _is_guide_link(link)]
            if not links:
                problems.append(f"A method with no guide link: {_short(text_of(element))}")
        if _is_guide_link(element) and element.attributes["href"].partition("#")[2] not in ids:
            problems.append(f"A guide link the page holds no entry for: "
                            f"{element.attributes['href']}")
    return problems


def _is_guide_link(element: Element) -> bool:
    """Whether `element` is a link to a Statistics guide entry."""
    return (element.tag == "a"
            and element.attributes.get("href", "").partition("#")[2].startswith("guide-"))


def predictors_without_lineage_links_in(text: str) -> list[str]:
    """Each Predictor the page `text` uses, as its `report-names` block lists them, that no
    Predictor link names, and each Predictor link that opens no Lineage in the page."""
    root = tree_of(text)
    ids = ids_of(root)
    linked = set()
    problems = []
    for element in elements_of(root):
        if element.tag == "a" and "predictor" in element.classes():
            target = element.attributes.get("href", "").partition("#")[2]
            if not target.startswith("lineage-") or target not in ids:
                problems.append(f"A Predictor link opens no Lineage: {text_of(element)}")
            else:
                linked.add(text_of(element))
    for predictor in _names_of(root)["predictors"]:
        if predictor not in linked:
            problems.append(f"The Predictor {predictor} links no Lineage.")
    return problems


def _short(text: str) -> str:
    """`text`, its spaces run together, cut to 80 characters."""
    return " ".join(text.split())[:80]
