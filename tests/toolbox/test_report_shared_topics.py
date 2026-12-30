"""Shared Report findings retain their scope, qualifications and evidence, and each shared
Topic is rendered once, by the renderer every Workflow that publishes it calls."""

import ast
import inspect
import re
import types
from collections.abc import Callable
from dataclasses import fields, replace
from functools import partial
from itertools import chain
from pathlib import Path
from statistics import median

import pandas as pd
import pytest
import report_checks
from scaling import allowed_growth, report_cost
from test_report import PREDICTORS, graphs_inputs

import eda_helper
from eda_helper import report, report_claims, report_shared_topics, workflows
from eda_helper.report_results import claims_of
from eda_helper.report_statements import assumptions_html, claim_numbers
from eda_helper.records import ArtifactData, Claim, LineageEntry
from eda_helper.report_pages import Section, render_topic
from eda_helper.report_shared_topics import SavedClaim, shared_sections
from eda_helper.report_topics import TOPICS, Contribution, PlannedTopic

# The Topics several Workflows render, each through one renderer named by its key.
SHARED = ("data_quality", "eda", "data_stability", "process_performance", "confirmation",
          "effect_estimation", "temporal_structure", "model_selection", "segments_and_leads")


def _links(*keys: str, level: float = 0.95) -> report.ReportLinks:
    artifacts = {key: ArtifactData(id=key, kind="table", title=key.capitalize(), caption="",
                                   n=50, data=pd.DataFrame({"rows": [50]}))
                 for key in keys}
    return report.ReportLinks(artifacts=artifacts, predictors=[], step_titles={},
                              guide_titles={}, run="orders", datasets=["clean-orders"],
                              units={}, made_by={}, level=level)


LINKS = _links("table:collinearity", "table:capability-width", "table:missing",
               "profile:drift-parts-read", "test:wait", "table:scores")


def _sections(topic: str, *findings: SavedClaim,
              population: str = "Training") -> list[Section]:
    return shared_sections(TOPICS[topic], list(findings), population=population, links=LINKS)


@pytest.mark.parametrize("workflow", ["Describe", "Explore"])
def test_eda_shows_observed_overlap_once_with_its_origin(workflow: str) -> None:
    claim = Claim(text="Total and subtotal move together.", n=83, primary=False,
                  citations=["table:collinearity"])
    origin = LineageEntry(column="total", raw_columns=["subtotal", "tax<local>"],
                          step="combine", reason="Include tax")
    overlap = SavedClaim(section="overlap", claim=claim, origins=(origin,))
    sections = _sections("eda", overlap, replace(overlap))
    page, = render_topic(TOPICS["eda"], context=workflow, sections=sections)
    assert workflow in page.html and "Training" in page.html
    assert page.html.count(claim.text) == 1
    assert report.citation_chips(["table:collinearity"], LINKS) in page.html
    assert "tax&lt;local&gt;" in page.html
    assert "prun" not in page.html.lower()


def test_absent_optional_findings_and_a_lost_citation_are_different() -> None:
    assert _sections("eda") == []
    claim = Claim(text="Two columns overlap.", n=19, primary=False, citations=["table:lost"])
    section, = _sections("eda", SavedClaim(section="overlap", claim=claim))
    assert report.citation_chips(["table:lost"], LINKS) in section.finding
    assert "cite-missing" in section.finding


@pytest.mark.parametrize(("topic", "section", "key", "text"), [
    ("data_quality", "source_checks", "table:missing", "Two dates are missing."),
    ("data_stability", "drift", "profile:drift-parts-read", "The age distribution shifted."),
])
def test_quality_and_drift_retain_their_own_evidence(
        topic: str, section: str, key: str, text: str) -> None:
    claim = Claim(text=text, n=50, primary=False, citations=[key])
    result, = _sections(topic, SavedClaim(section=section, claim=claim))
    assert text in result.finding and "Training" in result.finding
    assert report.citation_chips([key], LINKS) in result.finding
    assert "control chart" not in result.finding.lower()


def test_capability_without_a_chart_keeps_the_result_and_qualifies_stability() -> None:
    claim = Claim(text="Width Cpk is 1.27.", n=94, primary=False,
                  citations=["table:capability-width"])
    result, = _sections("process_performance", SavedClaim(section="capability", claim=claim))
    assert claim.text in result.finding
    assert report.citation_chips(["table:capability-width"], LINKS) in result.finding
    assert "control chart" in result.finding.lower()
    assert "stabil" in result.finding.lower() or "stable" in result.finding.lower()


def test_confirmation_keeps_diagnostics_and_status_with_the_affected_claim() -> None:
    primary = Claim(text="Wait differs by site.", n=43, primary=True,
                    citations=["test:wait"], target="wait")
    checked = Claim(text="The model predicts wait.", n=43, primary=False,
                    checked_on_confirmation=True, citations=["table:scores"], target="wait")
    warning = "Residual spread increases with the estimate."
    declared, model = _sections(
        "confirmation", SavedClaim(section="independent_checks", claim=primary),
        SavedClaim(section="independent_checks", claim=checked, warnings=(warning,)),
        population="Confirmation",
    )
    assert primary.text in declared.finding and warning not in declared.finding
    assert "declared" in declared.finding.lower() or "primary" in declared.finding.lower()
    assert checked.text in model.finding and warning in model.finding
    assert "Checked on Confirmation" in model.finding
    assert "held-out rows" in model.finding and "score" in model.finding
    assert "primary" not in model.finding.lower()


def test_a_claim_s_small_loss_and_an_asked_for_small_gain_keep_their_digits() -> None:
    def said(gain: float, *, own_digits: bool = False) -> str:
        claim = Claim(text="A gain.", n=43, primary=False, estimate=gain, effect_in_units=gain,
                      interval=(-0.0005, 0.002), citations=[])
        return claim_numbers(claim, 0.95, "", own_digits=own_digits)

    assert "Effect: \u22120.0004 (95% interval \u22120.0005 to 0.002)" in said(-0.0004)
    assert "Effect: below 0.001 (" in said(0.0004)
    assert "Effect: 0.0004 (" in said(0.0004, own_digits=True)


def test_saved_claim_routes_to_artifact_method_and_ledger_row(tmp_path: Path) -> None:
    inputs = graphs_inputs(tmp_path, [])
    links = report.links_of(inputs, PREDICTORS)
    key = "test:welch-minutes-site"
    claim = replace(claims_of(inputs)[0], citations=[key], ledger_id=key,
                    guide_entries=["mean-difference", "guide-mean-difference"])
    finding = SavedClaim(section="independent_checks", claim=claim)
    section, = shared_sections(TOPICS["confirmation"], [finding], population="Confirmation",
                               links=links)
    assert report.citation_chips([key], links) in section.finding
    assert section.finding.count('href="#guide-mean-difference"') == 1
    assert f'href="#{links.ledger_anchors[key]}"' in section.finding


def test_section_keys_follow_findings_through_reordering_and_removal() -> None:
    claim = Claim(text="Total overlaps subtotal.", n=83, primary=False,
                  citations=["table:collinearity"])
    first = SavedClaim(section="overlap", claim=claim)
    second = SavedClaim(section="overlap", claim=replace(claim, text="Tax overlaps subtotal."))
    a, b = _sections("eda", first, second)
    assert a.key != b.key
    # The first finding under a label also explains it, so the bodies follow the order.
    assert [found.key for found in _sections("eda", second, first)] == [b.key, a.key]
    assert [found.key for found in _sections("eda", second)] == [b.key]


# --- One renderer per shared Topic ---------------------------------------------------------


def _workflow_module(name: str) -> bool:
    families = [report_checks.workflow_report_modules(workflow)
                for workflow in workflows.WORKFLOWS]
    return any(path.stem == name.removeprefix("eda_helper.") for path in chain(*families))


def _names(code: types.CodeType) -> set[str]:
    names = set(code.co_names)
    for const in code.co_consts:
        if isinstance(const, types.CodeType):
            names |= _names(const)
    return names


def _referenced(function: Callable[..., object]) -> list[object]:
    """What `function`'s body names from its module's globals, and through Toolbox modules it
    names."""
    names = _names(function.__code__)
    found = []
    for name in names:
        value = function.__globals__.get(name)
        if isinstance(value, types.ModuleType):
            if value.__name__.startswith("eda_helper."):
                found.extend(getattr(value, attr) for attr in names if hasattr(value, attr))
        elif value is not None:
            found.append(value)
    return found


def _unwrapped(renderer: object) -> object:
    while isinstance(renderer, partial):
        renderer = renderer.func
    return renderer


def _reach(renderer: Callable[..., object]) -> list[types.FunctionType]:
    """The renderer and each Workflow Report function it calls, directly or through others."""
    start = _unwrapped(renderer)
    reached = [start]
    queue = [start]
    while queue:
        for value in _referenced(queue.pop()):
            value = _unwrapped(value)
            if (isinstance(value, types.FunctionType) and _workflow_module(value.__module__)
                    and value not in reached):
                reached.append(value)
                queue.append(value)
    return reached


SHARED_CONTRIBUTIONS = [(workflow.name, item) for workflow in workflows.WORKFLOWS.values()
                        for item in workflow.topics if item.key in SHARED]


@pytest.mark.parametrize("key", SHARED)
def test_each_shared_topic_has_one_renderer_in_the_shared_module(key: str) -> None:
    renderer = getattr(report_shared_topics, key, None)
    assert callable(renderer), f"report_shared_topics has no renderer for {key}"
    publishers = [name for name, item in SHARED_CONTRIBUTIONS if item.key == key]
    assert len(publishers) >= 2, f"{key} is published by {publishers} alone"


@pytest.mark.parametrize(("workflow", "contribution"), SHARED_CONTRIBUTIONS,
                         ids=[f"{name}-{item.key}" for name, item in SHARED_CONTRIBUTIONS])
def test_a_workflow_renders_a_shared_topic_only_through_its_renderer(
        workflow: str, contribution: Contribution) -> None:
    shared = getattr(report_shared_topics, contribution.key, None)
    reached = _reach(contribution.renderer)
    calls = shared is not None and (
        _unwrapped(contribution.renderer) is shared
        or any(shared in _referenced(function) for function in reached))
    assert calls, f"{workflow}'s {contribution.key} does not call the shared renderer"
    own = [f"{function.__module__}.{function.__qualname__}" for function in reached
           if "Section" in _names(function.__code__)]
    assert own == [], f"{workflow} builds {contribution.key}'s sections itself in {own}"


def test_every_topic_renderer_is_given_the_inputs_and_the_links() -> None:
    assert "uses_links" not in {field.name for field in fields(Contribution)}
    assert "uses_links" not in {field.name for field in fields(PlannedTopic)}
    for workflow in workflows.WORKFLOWS.values():
        for item in workflow.topics:
            inspect.signature(item.renderer).bind(object(), object())


def test_the_report_modules_hold_one_finding() -> None:
    owners = []
    for path in sorted(Path(eda_helper.__file__).parent.glob("report*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if any(isinstance(node, ast.ClassDef) and node.name == "Finding" for node in tree.body):
            owners.append(path.stem)
    assert owners == ["report_overview"]


def test_the_shared_module_reaches_only_the_report_s_public_names() -> None:
    assert callable(claim_numbers) and callable(assumptions_html)
    tree = ast.parse(inspect.getsource(report_shared_topics))
    private = sorted({node.attr for node in ast.walk(tree)
                      if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
                      and node.value.id in ("report", "report_statements")
                      and node.attr.startswith("_")})
    assert private == []
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module in ("report", "report_statements"):
            assert all(not name.name.startswith("_") for name in node.names)


@pytest.mark.scaling
def test_shared_section_growth() -> None:
    links = _links("table:scores")
    chip = report.citation_chips(["table:scores"], links)
    jobs = []
    for size in (1024, 2048):
        findings = [
            SavedClaim(section="overlap",
                       claim=Claim(text=f"Pair {i:04d} overlaps.", n=83, primary=False,
                                   citations=["table:scores"]))
            for i in range(size)
        ]
        render = partial(shared_sections, TOPICS["eda"], findings,
                         population="Training", links=links)
        sections = render()
        assert len(sections) == size
        assert all(section.finding.count(chip) == 1 for section in sections)
        jobs.append((size, len(sections), render))
    cost = report_cost(jobs, rows=0, repeats=5)
    small, large = cost.samples
    print(cost.observed_range, median(cost.ratios), small.peak_bytes, large.peak_bytes)
    assert median(cost.ratios) <= allowed_growth()
    assert large.peak_bytes <= allowed_growth() * small.peak_bytes


def test_part_of_a_section_keeps_its_key_heading_and_body() -> None:
    section = Section(key="fit", label="The fit", finding="<p>Fit</p>", detail="<p>More</p>",
                      detail_href="packet/fit.csv")
    assert report_shared_topics.Part.of(section) == report_shared_topics.Part(
        key="fit", heading="The fit", body="<p>Fit</p>")


# A section's shape beyond its key, heading and body: what a Workflow's Part carries to the
# shared Topic's section.
LATE_SHARE = report_claims.NumberClaim(
    what="the share of orders that are late", number=19.4, interval=(18.9, 20.0), unit="%",
    level=0.95, pointer=report_claims.Pointer(table="table:levels"),
    how_sure=report_claims.not_checked("a Describe run doesn't open the rows set aside"))
SHAPE = {"headline": LATE_SHARE, "graph": '<figure class="figure">late</figure>',
         "how_we_know": "<p>Counted on the Training rows.</p>", "source_line": "table:levels"}


@pytest.mark.parametrize("key", SHARED)
def test_a_shared_topic_s_section_keeps_its_part_s_headline_graph_and_how_we_know(
        key: str) -> None:
    part = report_shared_topics.Part(key="late", heading="The late share", body="<p>Late</p>",
                                     **SHAPE)
    section, = getattr(report_shared_topics, key)([part])
    assert {name: getattr(section, name) for name in SHAPE} == SHAPE
    assert (section.key, section.label, section.finding) == ("late", "The late share",
                                                            "<p>Late</p>")


def test_part_of_a_section_keeps_its_headline_graph_and_how_we_know() -> None:
    section = Section(key="late", label="The late share", finding="<p>Late</p>", **SHAPE)
    assert report_shared_topics.Part.of(section).section() == section


@pytest.mark.parametrize("workflow", workflows.WORKFLOWS)
def test_workflows_make_a_part_of_a_section_with_part_of(workflow: str) -> None:
    for path in report_checks.workflow_report_modules(workflow):
        assert "Part(key=section.key" not in path.read_text(encoding="utf-8"), path.name


def test_each_finding_label_is_one_plain_word_pair_explained_where_it_first_appears() -> None:
    # "Exploratory" and "Declared hypothesis" label each finding; the first finding under a
    # label carries one line saying what it means, and the findings after it the label alone.
    def claim(text: str, primary: bool) -> SavedClaim:
        return SavedClaim(section="relationships", claim=Claim(
            text=text, n=40, primary=primary, citations=["table:collinearity"]))

    found = _sections("eda", claim("Wait rises with load.", False),
                      claim("Wait rises with staff.", False),
                      claim("Wait differs by site.", True),
                      claim("Wait differs by shift.", True))
    bodies = [section.finding for section in found]
    old_labels = ("Exploratory finding", "Primary finding")
    assert not any(label in body for label in old_labels for body in bodies)
    first, second, declared, again = bodies
    assert "Exploratory" in first and "Exploratory" in second
    assert "Declared hypothesis" in declared and "Declared hypothesis" in again
    for explained, alone in [(first, second), (declared, again)]:
        assert explained.count("<p>") == alone.count("<p>") + 1


def test_the_declared_hypothesis_label_says_which_test_it_refers_to() -> None:
    # Ticket 11, stop 5: in the glossary's terms, the Confirmation part's checks of a declared
    # hypothesis are what make it primary, so the label never reads as the only test.
    meaning = report_shared_topics.LABEL_MEANINGS[report_shared_topics.DECLARED]
    assert "the run's test of it" not in meaning
    assert "Confirmation" in meaning, meaning


def test_a_later_finding_s_label_still_reaches_its_meaning_offline() -> None:
    # Ticket 11, stop 9: a reader who jumps to a later finding can tell what its label means,
    # without the page reaching outside itself or repeating the whole explanation each time.
    import re

    def claim(text: str, primary: bool) -> SavedClaim:
        return SavedClaim(section="relationships", claim=Claim(
            text=text, n=40, primary=primary, citations=["table:collinearity"]))

    found = _sections("eda", claim("Wait rises with load.", False),
                      claim("Wait rises with staff.", False),
                      claim("Wait differs by site.", True),
                      claim("Wait differs by shift.", True))
    first, second, declared, again = [section.finding for section in found]
    for label, explained, later in [(report_shared_topics.EXPLORATORY, first, second),
                                    (report_shared_topics.DECLARED, declared, again)]:
        status = re.search(r"<p>[^<]*·.*?</p>", later).group(0)
        assert label in status, status
        assert "http" not in later
        reached = re.search(r'href="#([^"]+)"', status) or re.search(r'title="[^"]+"', status)
        assert reached, status
        if reached.re.pattern.startswith("href"):
            assert f'id="{reached.group(1)}"' in explained, explained


# v0.5's ticket 09: wording read from evidence two Workflows share is written once, in the
# shared module, and each Workflow passes only its evidence. Describe and Explore (and
# Prepare's own Report) compare the Raw and Clean data from one saved preparation history.
SHARED_WORDING = ("impact_html", "impact_graph")


@pytest.mark.parametrize("name", SHARED_WORDING)
def test_the_preparation_comparison_is_worded_once_in_the_shared_module(name: str) -> None:
    wording = getattr(report_shared_topics, name, None)
    assert callable(wording), f"report_shared_topics has no {name}"
    assert wording.__module__ == report_shared_topics.__name__
    homes = []
    for path in sorted(Path(eda_helper.__file__).parent.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if any(isinstance(node, ast.FunctionDef) and node.name == name for node in tree.body):
            homes.append(path.stem)
    assert homes == ["report_shared_topics"]


def test_the_preparation_comparison_without_its_history_says_why() -> None:
    assert ("There is no saved preparation history for this Clean dataset."
            in report_shared_topics.impact_html(LINKS, None))
    assert ("the Raw and the Clean data can&#x27;t be drawn side by side"
            in report_shared_topics.impact_graph(LINKS, None))


def test_the_standard_s_one_function_table_names_the_shared_renderers() -> None:
    text = (Path(eda_helper.__file__).parents[1] / "docs" / "agents" / "standards.md"
            ).read_text(encoding="utf-8")
    table = text.split("### One function per recurring task", 1)[1].split("\n### ", 1)[0]
    rows = "\n".join(line for line in table.splitlines() if line.startswith("| "))
    named = [name for name in (*SHARED, *SHARED_WORDING)
             if f"`report_shared_topics.{name}`" not in rows]
    assert named == [], f"the one-function table doesn't name {named}"


# --- 09's beginner reader (0.5 build ticket 66) ----------------------------------------------


def test_the_preparation_comparison_names_each_population_one_way() -> None:
    saved = {"sources": [{"rows": 12}], "quality": {"rows": 12}, "clean_rows": 11,
             "split_left_out": 2, "training": {
                 "raw": {"rows": 10, "columns": {}, "incomplete": {
                     "region": {"covered_rows": 7, "reason": "One source has no region."}}},
                 "clean": {"rows": 9, "columns": {"region": {"missing": 2, "present": 7}}}}}
    key = "profile:preparation"
    links = replace(LINKS, artifacts={key: replace(LINKS.artifacts["table:missing"], id=key,
                                                   data=saved)})
    text = " ".join(re.sub(r"<[^>]+>", " ", report_shared_topics.impact_html(links, key)
                           ).split())
    # Stop 1: the 11 rows kept, never called something else a sentence later.
    assert "retained" not in text
    assert "11" in text and re.search(r"\b(?:in none|in no part)\b", text), text
    # Stops 4 and 5: what the 7 of 10 rows are, and whose summary a dash speaks of.
    assert "covered" not in text and "7 of 10" in text
    assert "the profile has no summary" not in text


def test_a_missing_preparation_history_says_what_to_do() -> None:
    # Stop 3.
    assert "prepare" in report_shared_topics.impact_html(LINKS, None)
