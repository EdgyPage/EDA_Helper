"""effects' Report, `eda_helper/report_effects.py` (build ticket 47), written by the runner at
the end of a real effects run (ticket 43's steps) over ticket 43's synthetic three-Node Study:
`staffing` (no Unit key), `orders` and `deliveries` (the last Node, holding `delivery_days`
and `late`).

The run reads three graphs: the true one, `causal-graph-1`; `causal-graph-2`, which leaves
out staffing's edge into deliveries, so the check contradicts it; and `causal-graph-3`, this
file's, which also draws an edge from staffing to orders that the data don't support, and a
Node that can't be measured, `weather`, into orders and deliveries, so the effect of items
can't be estimated under it. Every check of `report_checks.py` passes on the Report, causal
words stand only inside "If the drawn graph is right and complete", the Causal graphs open
the page, and each Node's effect under each graph sits side by side.

The Statistics guide's page is built afresh from `docs/guide/` for the run, as the export
builds it before it ships: the committed `guide.html` waits on ticket 54's rebuild for the
total-effect model, E-value and robustness value entries (ticket 30's Comments).
"""

from __future__ import annotations

import dataclasses
import html
import importlib
import math
import re
import shutil
import warnings
from collections.abc import Iterator
from pathlib import Path

import pandas as pd
import pytest

import build_guide
import eda_helper as eh
import report_checks
from test_report_overview import published_index_problems, row_of
from test_report_run import how_this_run_ran_problems
from test_chart_contract import report_contract_problems_in
from test_refusals import worded_in_rules
from test_report import assert_claim_ledger_row, claim_blocks_of, graph_request
import test_steps_effects as effects_study
import test_steps_effects_dependence as dependence_study
import test_steps_effects_questions as questions_study
import test_steps_effects_segments as segments_study
from test_report_describe import (headlines_not_drawn_in, sections_of, stated_numbers,
                                  topic_pages_without_a_figure)
from test_report_explore import findings_section_of
from eda_helper import (report, report_claims, report_effects, report_effects_dependences,
                        report_effects_findings, report_effects_read, report_overview,
                        run_file, steps_effects, units, wording, workflows)
from eda_helper.report_figures import effect_ledger_id_of, requested_graphs
from eda_helper.report_overview import Finding, WrittenFinding
from eda_helper.records import ArtifactData
from eda_helper.report_results import proposals_of
from eda_helper.report_pages import CITED
from eda_helper.report_gallery import graph_gallery
from eda_helper.report_publish import publish
from eda_helper.page import number_text
from eda_helper.effects_models import EVERY_UNIT, YES_NO_UNITS, NodeEffect
from eda_helper.graph import CausalGraph, Node, write_causal_graph
from eda_helper.intervals import benjamini_hochberg_adjusted
from eda_helper.records import StepInputs, StepResult
from eda_helper.refusals import Refused
from eda_helper.text import percent_text

EXTRA_GRAPH = "causal-graph-3"
GRAPHS = [effects_study.TRUE_GRAPH, effects_study.WRONG_GRAPH, EXTRA_GRAPH]
# The entries ticket 30 asks every effects Report to link.
EFFECT_ENTRIES = ["total-effect-model", "e-value", "robustness-value", "adjustment-sets",
                  "if-the-drawn-graph-is-right", "percentile-contrast", "benjamini-hochberg"]
# The guide's module: `eda_helper.guide` names the public function `guide` too.
GUIDE_MODULE = importlib.import_module("eda_helper.guide")
# The units the Run file names for delivery_days (0.2 ticket 19, Q16).
DELIVERY_UNITS = "days"


@dataclasses.dataclass
class Finished:
    """The effects run, run to its end: its run folder, the Report's text, and the inputs the
    runner gave the Report function."""

    run_folder: Path
    text: str
    inputs: StepInputs


def name_the_run(content: dict[str, object]) -> None:
    """Ticket 43's Objective, inputs and options, with this file's third graph."""
    effects_study.name_the_run(content)
    _with_this_file_s_graphs_and_units(content)


def name_the_sites_run(content: dict[str, object]) -> None:
    """The run with the site an exposure and lower delivery days better, with this file's
    third graph."""
    effects_study.name_the_sites_run(content)
    _with_this_file_s_graphs_and_units(content)


def name_the_rework_run(content: dict[str, object]) -> None:
    """Ticket 86's run, its Grouping columns ones temperature leads to in both graphs."""
    segments_study.name_the_run(
        content, [segments_study.AFTER, segments_study.TEMPERATURE_ONLY], ["reworked", "grade"])


def _with_this_file_s_graphs_and_units(content: dict[str, object]) -> None:
    """This file's three graphs, and the units delivery_days names."""
    content["inputs"]["causal_graphs"] = list(GRAPHS)
    # delivery_days names its units; late, a yes/no Target, is in percentage points.
    for target in content["objective"]["targets"]:
        if target["target"] == "delivery_days":
            target["units"] = DELIVERY_UNITS


@pytest.fixture(scope="module")
def finished(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Finished]:
    """One effects run over the Study with its three graphs, its Report and the inputs the
    Report was built from."""
    yield from finished_run(tmp_path_factory.mktemp("effects-report"), 0.95)


@pytest.fixture(scope="module")
def finished_at_99(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Finished]:
    """The effects run at the confidence level 0.99 without requested scenarios."""
    yield from finished_run(tmp_path_factory.mktemp("effects-report-99"), 0.99, scenarios=False)


@pytest.fixture(scope="module")
def finished_with_sites(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Finished]:
    """The effects run over the Study whose sites carry planted shifts, the site an exposure
    and lower delivery days better."""
    yield from finished_run(tmp_path_factory.mktemp("effects-report-sites"), 0.95, sites=True)


@pytest.fixture(scope="module")
def finished_with_events(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Finished]:
    """The effects run over the Study whose one graph names what Nodes' events make."""
    yield from finished_run(tmp_path_factory.mktemp("effects-report-events"), 0.95,
                            scenarios=False, events=True)


@pytest.fixture(scope="module")
def finished_with_rework(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Finished]:
    """The effects run over the Study whose oven and humidity cause rework."""
    yield from finished_run(tmp_path_factory.mktemp("effects-report-rework"), 0.95,
                            scenarios=False, rework=True)


@pytest.fixture(scope="module")
def finished_with_dependence(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Finished]:
    """The effects run over the Study whose oven changes scrap for one supplier grade only."""
    yield from finished_run(tmp_path_factory.mktemp("effects-report-dependence"), 0.95,
                            scenarios=False, dependence=True)


@pytest.fixture(scope="module")
def finished_with_questions(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Finished]:
    """The effects run over the Study with one graph that fits and six that the data disagree
    with."""
    yield from finished_run(tmp_path_factory.mktemp("effects-report-questions"), 0.95,
                            scenarios=False, questions=True)


def finished_run(base: Path, confidence: float, sites: bool = False, scenarios: bool = True,
                 searched: bool = False, events: bool = False,
                 rework: bool = False, dependence: bool = False,
                 questions: bool = False) -> Iterator[Finished]:
    """One effects run in `base` over the Study with its three graphs, at the confidence level
    `confidence`: its Report and the inputs the Report was built from. With `sites`, the
    Study's sites carry planted shifts and the run reads the site as an exposure. With
    `events`, the run is over the Study of Nodes' events instead, with its one graph. With
    `rework`, it is over ticket 86's Study, with a graph that allows some Segments and one that
    allows none. With `dependence`, it is over 0.6's ticket 28's Study, with its one graph.
    With `questions`, it is over 0.6's ticket 29's Study, with its seven graphs."""
    if events:
        folder = effects_study.make_events_study(base / "study")
        named = effects_study.name_the_events_run
    elif rework:
        folder = segments_study.make_study(base / "study")
        named = name_the_rework_run
    elif dependence:
        folder = dependence_study.make_study(base / "study")
        named = dependence_study.name_the_run
    elif questions:
        folder = questions_study.make_study(base / "study")
        named = questions_study.name_the_run
    elif sites:
        folder = effects_study.make_sites_study(base / "study")
        named = name_the_sites_run
    else:
        folder = effects_study.make_study(base / "study")
        named = name_the_run
    nodes = effects_study.nodes_of()
    nodes.insert(1, Node(name="weather", can_be_measured=False))
    edges = [("staffing", "orders"), ("staffing", "deliveries"), ("weather", "orders"),
             ("weather", "deliveries"), ("orders", "deliveries")]
    notes = steps_effects.SEARCHED_GRAPH_NOTES if searched else ""
    if not events and not rework and not dependence and not questions:
        write_causal_graph(CausalGraph(version=EXTRA_GRAPH, nodes=nodes, edges=edges,
                                       notes=notes), folder)
    guide_page = base / "guide.html"
    guide_page.write_text(build_guide.guide_page(build_guide.ROOT), encoding="utf-8")
    given = []

    def report_keeping_its_inputs(inputs: StepInputs) -> report.ReportPlan:
        given.append(inputs)
        return report_effects.effects_report(inputs)

    with pytest.MonkeyPatch.context() as patch, effects_study.better_allowed():
        patch.setattr(GUIDE_MODULE, "PAGE", guide_page)
        patch.setattr(report, "PAGE", guide_page)
        patch.setitem(workflows.WORKFLOWS, "effects",
                      dataclasses.replace(workflows.EFFECTS, report=report_keeping_its_inputs))
        effects_run = eh.open_study(folder).new_run("effects", "delivery")
        run_folder = folder / "run-effects-delivery-1"
        effects_study.edit_run_file(run_folder, named)

        def set_the_level(content: dict[str, object]) -> None:
            content["objective"]["confidence"] = confidence
            if not scenarios:
                content["effects"]["what_if"] = []

        effects_study.edit_run_file(run_folder, set_the_level)
        effects_study.printed_by(effects_run.go)
        effects_run.decide("run-plan", "accept", reason=effects_study.PLAN_REASON)
        effects_study.printed_by(effects_run.go)
        text = report_checks.published_text(run_folder)
        yield Finished(run_folder=run_folder, text=text, inputs=given[-1])


def section_of(text: str, anchor: str) -> str:
    """The HTML of the article's section at `anchor`."""
    found = re.search(rf'<section id="{re.escape(anchor)}">.*?</section>\n', text, re.DOTALL)
    assert found is not None, anchor
    return found.group()


def shown_text(fragment: str) -> str:
    """The text a reader sees in an HTML fragment, its tags taken out and its spaces run
    together."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def results_with(finished: Finished, step: str, result: StepResult) -> StepInputs:
    """The Report's inputs with one step's result put in place of the run's."""
    return dataclasses.replace(finished.inputs, earlier={**finished.inputs.earlier,
                                                         step: result})


# --- The honesty checks ----------------------------------------------------------------------


def topic(finished: Finished, key: str) -> str:
    return report_checks.topic_path(finished.run_folder, key).read_text(encoding="utf-8")


def target_section(finished: Finished, key: str, target: str) -> str:
    return section_of(topic(finished, key), report.target_anchor_of(target))


def test_live_effects_run_publishes_the_six_questions(finished: Finished) -> None:
    assert isinstance(report_effects.effects_report(finished.inputs), report.ReportPlan)
    assert report_checks.report_path(finished.run_folder).name == "overview.html"
    structure = topic(finished, "causal_structure")
    for version in GRAPHS:
        assert f'id="caption-graph:{version}"' in structure
    checks = shown_text(topic(finished, "graph_evaluation"))
    assert wording.not_contradicted_sentence(effects_study.TRUE_GRAPH, 1) in checks
    assert f"The data contradict {effects_study.WRONG_GRAPH}" in checks
    estimates = topic(finished, "effect_estimation")
    assert "adjustment set" in shown_text(estimates)
    assert "table:node-effects-delivery_days" in estimates
    assert "table:robustness" in topic(finished, "robustness_and_sensitivity")
    assert "table:confirmation-delivery_days" in topic(finished, "confirmation")
    scenarios = shown_text(topic(finished, "what_if_analysis"))
    assert "drawn graph and fitted regressions fixed" in scenarios
    assert f"The data contradict {effects_study.WRONG_GRAPH}" in scenarios


def test_no_requested_scenario_is_explained(finished_at_99: Finished) -> None:
    overview = report_checks.report_path(finished_at_99.run_folder).read_text(encoding="utf-8")
    assert re.search(r"no (?:what-if )?(?:settings|scenarios|questions) (?:were )?requested",
                     shown_text(overview), re.IGNORECASE)
    # 10's beginner reader, stop 7: the other unfilled rows name the setting that fills them.
    assert "effects.what_if" in report_checks.text_of(row_of(overview, "what_if_analysis"))


def test_only_drawn_graphs_have_scenarios_in_a_mixed_run(tmp_path: Path) -> None:
    for mixed in finished_run(tmp_path, 0.95, searched=True):
        assert f'id="caption-graph:{EXTRA_GRAPH}"' in topic(mixed, "causal_structure")
        scenarios = shown_text(target_section(mixed, "what_if_analysis", "delivery_days"))
        assert f"Under {effects_study.TRUE_GRAPH}" in scenarios
        assert f"Under {effects_study.WRONG_GRAPH}" in scenarios
        assert f"Under {EXTRA_GRAPH}" not in scenarios


def test_requested_scenarios_need_saved_evidence(finished: Finished, tmp_path: Path) -> None:
    result = finished.inputs.earlier["node_effects"]
    kept = [artifact for artifact in result.artifacts
            if not artifact.id.startswith(steps_effects.WHAT_IF_ID)]
    inputs = results_with(finished, "node_effects", dataclasses.replace(result, artifacts=kept))
    content = run_file.read_run_file(finished.run_folder / "run.json")
    with pytest.raises(Refused, match="what_if_analysis") as refused:
        publish(tmp_path, inputs, report_effects.effects_report(inputs),
                workflows.workflow_of(content).topics, content, rebuilt=False)
    assert worded_in_rules(str(refused.value))


def test_every_check_passes_on_the_effects_report(finished: Finished) -> None:
    report_file = report_checks.report_path(finished.run_folder)
    assert report_checks.problems_in_report(report_file, is_effects=True) == []


def test_every_graph_of_the_effects_report_keeps_the_chart_contract(finished: Finished) -> None:
    assert finished.text.count('<figure class="figure">') > 0
    assert report_contract_problems_in(finished.text) == []


def test_causal_words_stand_only_inside_the_conditional(finished: Finished) -> None:
    root = report_checks.tree_of(finished.text)
    outside = []
    for block, in_appendix in report_checks._blocks_of(root, in_appendix=False):
        if in_appendix:
            continue
        for sentence in wording.SENTENCE_END.split(report_checks._own_text_of(block)):
            causal = wording.banned_phrases_in(sentence, is_effects=False,
                                               inside_conditional=False)
            opens = wording.OPENS_WITH_THE_CONDITIONAL.match(sentence) is not None
            if causal and not opens:
                outside.append(sentence)
    assert outside == []


# --- The Causal graphs open the page ---------------------------------------------------------


def test_each_drawn_graph_opens_the_page_before_any_claim(finished: Finished) -> None:
    summary = topic(finished, "causal_structure")
    figures = [summary.index(f'id="caption-graph:{version}"') for version in GRAPHS]
    assert figures == sorted(figures)
    before_claims = summary.split('class="claim', 1)[0]
    assert max(figures) < len(before_claims)
    assert "<figure" in before_claims


def test_the_graphs_sit_beside_the_conditional_and_each_check(finished: Finished) -> None:
    opening = shown_text(topic(finished, "causal_structure").split('class="claim')[0])
    assert "If the drawn graph is right and complete, each number in a Node's box" in opening
    assert wording.not_contradicted_sentence(effects_study.TRUE_GRAPH, 1) in opening
    assert f"The data contradict {effects_study.WRONG_GRAPH}" in opening
    for version in GRAPHS:
        check = finished.inputs.earlier["graph_checks"].artifacts
        sentence = [artifact.data["sentence"] for artifact in check
                    if artifact.id == f"check:{version}"]
        assert sentence[0] in opening


def test_each_node_s_box_carries_its_estimate_under_that_graph(finished: Finished) -> None:
    summary = topic(finished, "causal_structure")
    table = node_effects(finished)
    staff = table[(table["graph"] == effects_study.TRUE_GRAPH) & (table["exposure"] == "staff")
                  & (table["segment"] == EVERY_UNIT) & (table["target"] == "delivery_days")]
    shown = number_text(float(staff["estimate"].iloc[0]))
    graph_svg = summary.split(f'id="caption-graph:{effects_study.TRUE_GRAPH}"')[0]
    assert f"delivery_days: {shown}" in html.unescape(graph_svg)


def node_effects(finished: Finished) -> pd.DataFrame:
    """Every node_effects table of the run, one under another."""
    tables = [artifact.data for artifact in finished.inputs.earlier["node_effects"].artifacts
              if artifact.id.startswith(steps_effects.NODE_EFFECTS_ID)]
    return pd.concat(tables, ignore_index=True)


# --- Each Target's effects -------------------------------------------------------------------


def test_each_graph_s_effects_sit_side_by_side_for_every_unit(finished: Finished) -> None:
    section = target_section(finished, "effect_estimation", "delivery_days")
    figure = section.split('id="caption-graph:effects-delivery_days"')[0]
    svg = figure[figure.rindex("<svg"):]
    for version in GRAPHS:
        assert f"under {version}" in svg
    data = section.split('id="caption-graph:effects-delivery_days"')[1].split("</details>")[0]
    assert "site = east" not in data and EVERY_UNIT in data
    assert "staff at staffing" in svg and "items at orders" in svg


def test_each_target_and_reached_the_end_has_its_section(finished: Finished) -> None:
    for target in ["delivery_days", "late", "reached the end"]:
        section = target_section(finished, "effect_estimation", target)
        assert "If the drawn graph is right and complete" in section
    late = target_section(finished, "effect_estimation", "late")
    assert YES_NO_UNITS in late


def test_each_estimate_shows_under_its_graph_with_the_sentences_after_it(
        finished: Finished) -> None:
    section = shown_text(target_section(finished, "effect_estimation", "delivery_days"))
    for version in GRAPHS:
        assert f"Under {version}" in section
    assert "Benjamini-Hochberg" in section
    assert "robustness value" in section
    assert "hadn't reached the end, so they aren't in this estimate" in section


def test_what_if_is_conditional_and_greys_the_unsupported_setting(finished: Finished) -> None:
    section = target_section(finished, "what_if_analysis", "delivery_days")
    heading = f"<h3>Under {effects_study.TRUE_GRAPH}</h3>"
    under_graph = section.split(heading, 1)[1].split("<h3", 1)[0]
    wording = shown_text(under_graph)
    assert re.search(r"If the drawn graph is right[^.]*staffing[^.]*\b12\b[^.]*would",
                     wording, re.IGNORECASE)
    (table,) = [a.data for a in finished.inputs.earlier["node_effects"].artifacts
                if a.id.startswith("table:what-if") and effects_study.TRUE_GRAPH in a.id
                and "delivery_days" in a.id]
    (answer,) = table[table["value"] == 12].itertuples()
    assert (f"{number_text(answer.mean)} days (95% interval "
            f"{number_text(answer.low)} to {number_text(answer.high)})") in wording

    paragraphs = re.findall(r'<p\b[^>]*>.*?</p>', under_graph, re.DOTALL)
    greyed = [fragment for fragment in paragraphs
              if "muted" in fragment or "unavailable" in fragment.split(">", 1)[0]]
    assert any(re.search(r"\b60\b", shown_text(fragment)) and "Training" in fragment
               for fragment in greyed)
    cited = CITED.findall(under_graph)
    assert any(key.startswith("table:what-if") for key in cited)
    assert any(key.startswith("table:bayesian-network") for key in cited)
    assert any(key.startswith("model-card:bayesian-network") for key in cited)


def test_each_target_s_blanket_is_compared_under_each_drawn_graph(finished: Finished) -> None:
    shared_by_graph = {"delivery_days": [2, 1, 2], "late": [1, 0, 1]}
    for target, shared_counts in shared_by_graph.items():
        section = target_section(finished, "graph_evaluation", target)
        for version, shared in zip(GRAPHS, shared_counts, strict=True):
            heading = f"<h3>Under {version}</h3>"
            under_graph = section.split(heading, 1)[1].split("<h3", 1)[0]
            text = shown_text(under_graph).lower()
            assert "markov blanket" in text, (target, version)
            agreement = f"the data and the drawn graph agree on {shared} of"
            assert agreement in text, (target, version)
            for label in ("in both", "only in the graph", "only in the data"):
                assert label in text, (target, version, label)


def test_the_missing_staff_link_is_listed_with_its_interval(finished: Finished) -> None:
    section = target_section(finished, "graph_evaluation", "delivery_days")
    heading = f"<h3>Under {effects_study.WRONG_GRAPH}</h3>"
    under_wrong = shown_text(section.split(heading, 1)[1].split("<h3", 1)[0]).lower()
    assert re.search(r"in both\W+items\b", under_wrong)
    assert re.search(r"only in the graph\b[^.]*\bsite\b", under_wrong)
    assert re.search(r"only in the data\W+staff\b", under_wrong)
    missing_link = re.search(
        r"the data finds a link the graph lacks between staff and the target "
        r"\(([\d.]+), ([\d.]+) to ([\d.]+)\)", under_wrong)
    assert missing_link is not None
    assert "training" in under_wrong and "validation" in under_wrong
    assert re.search(r'href="library[^"]*#guide-markov-blanket"', section)
    # The blanket table gives the Validation measurement of a shared member as well.
    measured_items = []
    for table_row in re.findall(r"<tr\b[^>]*>.*?</tr>", section, re.DOTALL):
        row = shown_text(table_row)
        if re.search(r"\bitems\b", row):
            measured_items += [float(number) for number in re.findall(r"\b0\.\d+", row)]
    for expected in (0.4358, 0.3070, 0.5490):
        assert any(expected == pytest.approx(value, abs=0.005) for value in measured_items)


def test_every_graph_links_to_one_validation_table_per_target(finished: Finished) -> None:
    for target in effects_study.TARGETS:
        target_anchor = report.target_anchor_of(target)
        section = section_of(topic(finished, "graph_evaluation"), target_anchor)
        measurement_anchor = f"{target_anchor}-blanket-validation"
        link = f'href="#{measurement_anchor}">Validation measurements</a>'
        assert section.count(f'id="{measurement_anchor}"') == 1
        assert section.count("<caption>Validation strengths") == 1
        for version in GRAPHS:
            under_graph = section.split(f"<h3>Under {version}</h3>", 1)[1].split("<h3", 1)[0]
            assert link in under_graph


def test_a_contradicted_graph_s_estimates_say_so_under_its_heading(finished: Finished) -> None:
    section = shown_text(target_section(finished, "effect_estimation", "delivery_days"))
    under_wrong = section.split(f"Under {effects_study.WRONG_GRAPH}")[1]
    assert under_wrong.startswith(f" The data contradict {effects_study.WRONG_GRAPH}")
    under_true = section.split(f"Under {effects_study.TRUE_GRAPH}")[1]
    assert not under_true.startswith(" The data contradict")


def test_each_named_segment_has_its_estimate_adjusted_with_the_rest(finished: Finished) -> None:
    section = target_section(finished, "effect_estimation", "delivery_days")
    segments = section.split("Within each named Segment")[1]
    for site in effects_study.SITES:
        assert f"among Units in the Segment site = {site}" in segments
    for version in GRAPHS:
        assert f"<h4>Under {version}</h4>" in segments
    entries = finished.inputs.earlier["node_effects"].ledger_entries
    # The pairs tried for a dependence are a family of their own.
    family = sum(entry.artifact_id == f"{steps_effects.NODE_EFFECTS_ID}-delivery_days"
                 and entry.adjusted_p_value is not None
                 for entry in entries)
    assert f"after Benjamini-Hochberg over {number_text(family)} tests" in shown_text(segments)


def test_a_refused_segment_is_said_once_under_its_graph_with_no_empty_table(
        finished_with_rework: Finished) -> None:
    section = target_section(finished_with_rework, "effect_estimation", "scrap")
    segments = section.split("Within each named Segment")[1]
    some, none = segments.split(f"<h4>Under {segments_study.TEMPERATURE_ONLY}</h4>")
    # The section's graph and its table follow the collapsed part.
    none = none.split("</details>")[0]

    def said(under: str, exposure: str, column: str) -> int:
        paragraphs = [shown_text(found)
                      for found in re.findall(r"<p\b.*?</p>", under, re.DOTALL)]
        return len([text for text in paragraphs if segments_study.COMES_BEFORE in text
                    and re.search(rf"\b{exposure}\b", text)
                    and re.search(rf"\b{column}\b", text)])

    # Each column has two levels, and its reason is said once for both.
    assert said(some, "temperature", "reworked") == 1
    assert said(some, "wrap", "grade") == 1
    assert "among Units in the Segment reworked = yes" in some
    assert said(none, "temperature", "reworked") == 1
    assert "among Units in the Segment" not in none
    assert "<table" not in none
    assert "names no Grouping or Period column" not in segments


def test_the_report_with_refused_segments_passes_the_report_s_checks(
        finished_with_rework: Finished) -> None:
    report_file = report_checks.report_path(finished_with_rework.run_folder)
    assert report_checks.problems_in_report(report_file, is_effects=True) == []
    assert report_contract_problems_in(finished_with_rework.text) == []


def test_the_report_gives_each_find_with_the_pairs_tried_and_the_confirmation_figure_first(
        finished_with_dependence: Finished) -> None:
    section = shown_text(target_section(finished_with_dependence, "effect_estimation", "scrap"))
    confirmed = effects_study.artifact_of(
        finished_with_dependence.inputs.earlier["confirmation"],
        f"{steps_effects.DEPENDENCE_CONFIRMATION_ID}-scrap")
    (claim,) = confirmed["claim"]
    assert claim in section
    assert claim.index("Confirmation part") < claim.index("Training and Validation")
    assert "doesn't say that changing" in section
    tried = len(dependence_study.PAIRS_TESTED)
    assert re.search(rf"\b{tried} pairs tried\b", section)
    assert "could have been missed" in section


def test_a_target_with_no_find_says_how_many_were_tried_and_what_could_be_missed(
        finished_with_dependence: Finished) -> None:
    section = shown_text(
        target_section(finished_with_dependence, "effect_estimation", "weight"))
    tried = len(dependence_study.PAIRS_TESTED)
    assert f"No dependence was found among the {tried} pairs tried" in section
    assert re.search(r"smaller than [\d.]+ could have been missed", section)


def test_the_report_says_why_a_column_the_exposure_may_change_was_not_tried(
        finished_with_dependence: Finished) -> None:
    section = target_section(finished_with_dependence, "effect_estimation", "scrap")
    said = [text for text in map(shown_text, re.findall(r"<(?:p|li)\b.*?</(?:p|li)>", section,
                                                        re.DOTALL))
            if "wasn't split by wrap" in text]
    assert len(said) == 1
    assert "temperature" in said[0]


def test_a_long_list_of_pairs_not_tried_is_cut_and_says_where_the_rest_is(
        finished_with_dependence: Finished) -> None:
    inputs = finished_with_dependence.inputs
    links = report.links_of(inputs, [])
    read = report_effects_read._read_of(inputs, links)
    table_id = f"{steps_effects.DEPENDENCE_ID}-scrap"
    pairs = read.artifacts[table_id].data
    # The Study's one refused pair, as often as a wide Study would have them.
    many = pd.concat([pairs[pairs["note"] != ""]] * 30, ignore_index=True)
    artifacts = {**read.artifacts,
                 table_id: dataclasses.replace(read.artifacts[table_id], data=many)}
    shown = report_effects_dependences._dependences_html(
        dataclasses.replace(read, artifacts=artifacts), "scrap", links)
    section = shown_text("".join(shown))
    assert section.count("wasn't split by") == report_effects_dependences.ITEMS_SHOWN
    assert f"the first {report_effects_dependences.ITEMS_SHOWN} of 30 pairs." in section


def test_a_target_with_no_pair_to_try_says_so_under_its_heading(
        finished_with_dependence: Finished) -> None:
    links = report.links_of(finished_with_dependence.inputs, [])
    read = report_effects_read._read_of(finished_with_dependence.inputs, links)
    table_id = f"{steps_effects.DEPENDENCE_ID}-scrap"
    none = dataclasses.replace(read.artifacts[table_id],
                               data=read.artifacts[table_id].data.iloc[:0])
    shown = report_effects_dependences._dependences_html(
        dataclasses.replace(read, artifacts={**read.artifacts, table_id: none}), "scrap", links)
    section = shown_text("".join(shown))
    assert "The run tried no pair on scrap." in section
    assert "can't say whether an effect is larger for some Units" in section


def test_the_report_with_a_dependence_links_its_entry_and_passes_the_report_s_checks(
        finished_with_dependence: Finished) -> None:
    assert f"#{steps_effects.DEPENDENCE_ENTRY}" in finished_with_dependence.text
    report_file = report_checks.report_path(finished_with_dependence.run_folder)
    assert report_checks.problems_in_report(report_file, is_effects=True) == []
    assert report_contract_problems_in(finished_with_dependence.text) == []


def test_a_site_exposure_shows_each_site_against_the_best_under_the_conditional(
        finished_with_sites: Finished) -> None:
    section = shown_text(target_section(
        finished_with_sites, "effect_estimation", "delivery_days"))

    assert "site east, the best site" in section
    for site in ("north", "south"):
        assert f"site {site}" in section
    assert "No estimate for site" not in section


def test_the_site_exposure_s_words_pass_the_report_s_checks(
        finished_with_sites: Finished) -> None:
    report_file = report_checks.report_path(finished_with_sites.run_folder)
    assert report_checks.problems_in_report(report_file, is_effects=True) == []


def test_the_report_names_a_node_s_events_in_plain_words(
        finished_with_events: Finished) -> None:
    section = shown_text(target_section(
        finished_with_events, "effect_estimation", "delivery_days"))
    for words in ("each further visit to Inspection", "having been to Rework",
                  "each further hour from first start to last end at Picking"):
        assert words in section
    findings = findings_of(finished_with_events)
    assert findings
    for finding in findings:
        # Its pointer, from "See the", names the table's row by the column's own name.
        stated = finding.text.split("See the")[0]
        for made in effects_study.EVENT_EXPOSURES.values():
            assert made not in stated


def test_the_report_warns_where_nearly_every_unit_had_been_to_a_node(
        finished_with_events: Finished) -> None:
    section = shown_text(target_section(
        finished_with_events, "effect_estimation", "delivery_days"))
    # All but 1 order in 200 was audited.
    assert "nearly every Unit" in section


def test_the_few_units_warning_shows_wherever_the_claim_does(
        finished_with_events: Finished) -> None:
    # 74's beginner reader, stop 5: the overview and Confirmation gave the claim without it.
    finding, = [finding for finding in findings_of(finished_with_events)
                if "having been to Audit" in finding.text]
    assert "nearly every Unit" in " ".join(finding.warnings)
    assert "nearly every Unit" in shown_text(findings_section_of(
        overview_of(finished_with_events)))
    assert "nearly every Unit" in shown_text(target_section(
        finished_with_events, "confirmation", "delivery_days"))


def test_the_report_on_a_node_s_events_passes_the_report_s_checks(
        finished_with_events: Finished) -> None:
    report_file = report_checks.report_path(finished_with_events.run_folder)
    assert report_checks.problems_in_report(report_file, is_effects=True) == []


def test_effects_that_could_not_be_estimated_say_why(finished: Finished) -> None:
    section = shown_text(target_section(finished, "effect_estimation", "delivery_days"))
    assert ("No estimate for items at orders (every Unit): How items (Node \"orders\") "
            "affects the Target can't be estimated from causal-graph-3") in section


def test_the_confirmation_part_s_estimates_sit_beside_the_earlier_ones(
        finished: Finished) -> None:
    section = shown_text(target_section(finished, "confirmation", "delivery_days"))
    assert "Estimated again on the Confirmation part" in section
    assert "table:confirmation-delivery_days" in section


# --- The checks, the search and the Units ----------------------------------------------------


def test_each_graph_s_check_is_shown_with_each_pair(finished: Finished) -> None:
    section = shown_text(section_of(finished.text, report_effects.CHECKS[0]))
    assert wording.not_contradicted_sentence(effects_study.TRUE_GRAPH, 1) in section
    assert "staffing and deliveries stay related given orders" in section
    assert "even with an interval above 0, is too weak to tell from chance" in section
    assert "table:graph-checks" in section


def checks_section(finished: Finished) -> str:
    """The text a reader sees in the Report's section on each graph's checks."""
    return shown_text(section_of(topic(finished, "graph_evaluation"), report_effects.CHECKS[0]))


def test_each_question_is_shown_with_the_graph_s_estimate_first(
        finished_with_questions: Finished) -> None:
    section = checks_section(finished_with_questions)
    questions = effects_study.artifact_of(
        finished_with_questions.inputs.earlier["node_effects"],
        f"{steps_effects.GRAPH_QUESTIONS_ID}-{questions_study.TARGET}")
    for version, column, question in questions_study.ASKED:
        row = effects_study.one_row(questions, graph=version, column=column,
                                    exposure=questions_study.EXPOSURE)
        assert question in row["sentence"]
        assert section.count(row["sentence"]) == 1
        # Each figure is written as its claim writes it, to the decimals its interval allows.
        graph_s = row["sentence"].index(f"is {row['estimate']:.2f} (95% interval")
        if not math.isnan(row["estimate_with_column"]):
            with_column = f"is {row['estimate_with_column']:.2f} (95% interval"
            assert graph_s < row["sentence"].index(with_column, graph_s + 1)


def test_each_estimate_says_beside_it_which_to_use_while_a_question_is_open(
        finished_with_questions: Finished) -> None:
    questions = effects_study.artifact_of(
        finished_with_questions.inputs.earlier["node_effects"],
        f"{steps_effects.GRAPH_QUESTIONS_ID}-{questions_study.TARGET}")
    page_text = shown_text(topic(finished_with_questions, "effect_estimation"))
    for row in questions.to_dict("records"):
        assert row["beside_estimate"] in page_text
        assert f'under "Questions about {row["graph"]}" on the Graph checks page' in page_text
    assert f"about {questions_study.FITS}" not in page_text
    assert "read it as a check of the graph" not in shown_text(finished_with_questions.text)
    # The overview's finding, under the first graph, is asked nothing.
    assert "act on neither" not in shown_text(finished_with_questions.text)


def test_a_link_with_no_question_says_why(finished_with_questions: Finished) -> None:
    section = checks_section(finished_with_questions)
    # Only the graphs that leave out the oven's arrow to the packing leave this pair related.
    assert section.count('The link between "supplier" and "packing" has no question') == 2
    assert section.count("has no question") == 2


def test_a_graph_not_contradicted_but_asked_about_says_the_checks_are_two(
        finished_with_questions: Finished) -> None:
    section = checks_section(finished_with_questions)
    assert "a graph this one doesn't contradict can still be asked about" in section
    assert "and the number found to depend is 1" in section


def test_the_report_says_that_a_relation_alone_is_no_reason_to_hold_a_column(
        finished_with_questions: Finished) -> None:
    section = checks_section(finished_with_questions)
    assert "only because the data" in section
    assert "can create bias" in section


def test_the_report_with_questions_passes_the_report_s_checks(
        finished_with_questions: Finished) -> None:
    assert questions_study.ARROW_MISSING in shown_text(finished_with_questions.text)
    report_file = report_checks.report_path(finished_with_questions.run_folder)
    assert report_checks.problems_in_report(report_file, is_effects=True) == []
    assert report_contract_problems_in(finished_with_questions.text) == []


def test_a_graph_that_fits_asks_nothing_and_says_what_was_looked_for(
        finished_with_dependence: Finished) -> None:
    section = checks_section(finished_with_dependence)
    assert "Not contradicted by the data" in section
    assert "straight-line links" in section
    assert "pairs tried" in section
    assert "?" not in section
    assert "can create bias" not in section


def test_pairs_are_said_to_be_looked_for_only_where_some_were_tried(
        finished_with_dependence: Finished) -> None:
    result = finished_with_dependence.inputs.earlier["node_effects"]
    # Every pair refused, as where each exposure is a category.
    artifacts = [dataclasses.replace(artifact, data=artifact.data[artifact.data["note"] != ""])
                 if artifact.id.startswith(steps_effects.DEPENDENCE_ID) else artifact
                 for artifact in result.artifacts]
    inputs = results_with(finished_with_dependence, "node_effects",
                          dataclasses.replace(result, artifacts=artifacts))
    links = report.links_of(inputs, [])
    (checks, *_) = report_effects.graph_evaluation(inputs, links)
    section = shown_text(f"{checks.finding}{checks.how_we_know}{checks.detail}")
    assert "straight-line links" in section
    assert "pairs tried" not in section


def test_a_check_with_no_pair_to_measure_places_no_empty_table(
        finished: Finished, tmp_path: Path) -> None:
    # Every graph joins every pair of its Nodes: nothing to check, so no table of 0 rows.
    result = finished.inputs.earlier["graph_checks"]
    artifacts = [dataclasses.replace(artifact, data=artifact.data.iloc[:0], n=0)
                 if artifact.id == steps_effects.GRAPH_CHECKS_ID else artifact
                 for artifact in result.artifacts]
    inputs = results_with(finished, "graph_checks",
                          dataclasses.replace(result, artifacts=artifacts))
    content = run_file.read_run_file(finished.run_folder / "run.json")
    publish(tmp_path, inputs, report_effects.effects_report(inputs),
            workflows.workflow_of(content).topics, content, rebuilt=False)
    checks = report_checks.topic_path(tmp_path, "graph_evaluation").read_text(encoding="utf-8")
    section = section_of(checks, report_effects.CHECKS[0])
    assert f"<b>{steps_effects.GRAPH_CHECKS_ID}</b>" not in section
    assert "<table" not in section


def test_the_search_s_graph_is_proposed_with_its_found_edges_and_depth(
        finished: Finished) -> None:
    section = section_of(finished.text, report_effects.SEARCH[0])
    shown = shown_text(section)
    assert "Found in the data: staffing may affect deliveries, or something unmeasured " \
           "affects both" in shown
    assert "sets of up to 2 other columns held fixed" in shown
    assert "delivery_days and late, both of deliveries, are linked with no direction" in shown
    assert 'id="caption-graph:proposed-causal-graph-4"' in section
    assert report.proposal_anchor_of("graph_search:found-graph") in section


def test_each_drawn_edge_the_data_do_not_support_is_said(finished: Finished) -> None:
    section = shown_text(section_of(finished.text, report_effects.SEARCH[0]))
    assert (f"Under {EXTRA_GRAPH}: Not supported by the data: the drawn edge from staffing to "
            "orders.") in section


def test_the_units_section_gives_the_drop_out_share_and_edges_against_time(
        finished: Finished) -> None:
    section = shown_text(section_of(finished.text, report_effects.UNITS[0]))
    assert re.search(r"\d\.\d+% of the 6,000 Units hadn't reached deliveries", section)
    assert "No Unit's times run against an edge beyond the leeway" in section
    assert "table:units-edge-order" in section
    assert "weren't matched" not in section


def units_read_from(finished: Finished, tables: dict[str, pd.DataFrame], base: Path,
                    follow_up_days: int | None = None) -> tuple[dict[str, object], str]:
    """The record `graphs_and_units` keeps of the Study's `tables`, read in `base` with the
    finished run's Run file, and the text of the Report published from it, whose later steps'
    results are the finished run's."""
    folder = base / "study"
    effects_study.write_study(folder, tables)
    shutil.copy(finished.inputs.study_folder / f"{EXTRA_GRAPH}.json", folder)
    content = run_file.read_run_file(finished.run_folder / "run.json")
    content["effects"]["follow_up_days"] = follow_up_days
    result = steps_effects.graphs_and_units(effects_study.piece_inputs(
        content, ("objective", "inputs", "links", "effects"), finished.inputs.earlier, folder))
    inputs = results_with(finished, "graphs_and_units", result)
    run_folder = base / "run"
    run_folder.mkdir()
    publish(run_folder, inputs, report_effects.effects_report(inputs),
            workflows.workflow_of(content).topics, content, rebuilt=False)
    record = next(artifact.data for artifact in result.artifacts
                  if artifact.id == steps_effects.GRAPHS_READ_ID)
    return record, report_checks.published_text(run_folder)


def units_paragraphs(text: str, words: str) -> list[str]:
    """The Units section's paragraphs that hold `words`, as shown; its list of warnings isn't
    among them."""
    section = section_of(text, report_effects.UNITS[0])
    return [paragraph for paragraph in map(shown_text, re.findall(r"<p>.*?</p>", section,
                                                                  re.DOTALL))
            if words in paragraph]


def test_the_units_section_accounts_for_every_unit_of_the_run(
        finished: Finished, tmp_path: Path) -> None:
    tables = effects_study.raw_tables()
    # The first deliveries, early enough to follow, have no time.
    tables["deliveries"].loc[:6, "dispatched_at"] = None
    record, text = units_read_from(finished, tables, tmp_path, follow_up_days=3)

    left_out, without_time = record["units_left_out"], record["units_without_outcome_time"]
    assert without_time == 7
    assert left_out > 0
    assert record["units"] + left_out + without_time == len(tables["orders"])
    assert units_paragraphs(text, f"The run followed {number_text(record['units'])} Units")
    [too_late] = units_paragraphs(text, "started too late")
    assert f"{number_text(left_out)} Units" in too_late
    [untimed] = units_paragraphs(text, "no time in dispatched_at")
    assert "7 Units" in untimed
    assert "left out" in untimed


def test_units_with_no_outcome_time_are_described_once_and_in_the_rows_dropped(
        finished: Finished, tmp_path: Path) -> None:
    tables = effects_study.raw_tables()
    tables["deliveries"].loc[:6, "dispatched_at"] = None
    record, text = units_read_from(finished, tables, tmp_path)

    section = shown_text(section_of(text, report_effects.UNITS[0]))
    assert section.count("with no time in dispatched_at") == 1
    assert "take its row out of that dataset" in section
    dropped = re.search(r"<h3>Rows dropped</h3>.*?</table>", text, re.DOTALL)
    assert dropped is not None
    shown = shown_text(dropped.group())
    assert "7 Units whose outcome has no time" in shown
    assert number_text(record["units"] + 7) in shown


def test_a_run_whose_outcomes_all_have_times_has_no_sentence_on_them(
        finished: Finished) -> None:
    assert units_paragraphs(finished.text, "no time in") == []


def test_units_whose_keys_are_written_two_ways_are_said_to_be_unmatched(
        finished: Finished, tmp_path: Path) -> None:
    # Every second delivery names its order O00012 as o-12.
    tables = effects_study.raw_tables()
    ids = tables["deliveries"]["order_id"]
    respelled = ids.index % 2 == 1
    tables["deliveries"]["order_id"] = ids.mask(
        respelled, "o-" + ids.str.slice(1).astype(int).astype(str))
    record, text = units_read_from(finished, tables, tmp_path)

    section = shown_text(section_of(text, report_effects.UNITS[0]))
    assert "weren't matched" in section
    # The opening paragraph gives their count, and what they do to the total.
    [opening] = units_paragraphs(text, "The run followed")
    assert number_text(int(respelled.sum())) in opening
    assert "twice" in opening
    assert "cleaning script" in section.lower()
    assert number_text(int(respelled.sum())) in section
    # The unmatched Units aren't in a share of Units that hadn't reached the last Node.
    share = re.escape(percent_text(record["dropped_out_share"]))
    assert not re.search(rf"{share} of the [\d,]+ Units hadn't reached", section)
    # Nor does the table of rows dropped give that as the only reason.
    dropped = re.search(r"<h3>Rows dropped</h3>.*?</table>", text, re.DOTALL)
    assert dropped is not None
    assert "weren't matched" in shown_text(dropped.group())


def test_a_key_warning_that_spares_the_last_node_is_not_said_to_be_about_times(
        finished: Finished, tmp_path: Path) -> None:
    # Two earlier Nodes write keys two ways, and none of their Units is unmatched at the last.
    result = finished.inputs.earlier["graphs_and_units"]
    artifacts = []
    for artifact in result.artifacts:
        if artifact.id == units.NODES_ARTIFACT_ID:
            artifact = dataclasses.replace(
                artifact, data=artifact.data.assign(**{units.UNITS_WRITTEN_ANOTHER_WAY: 0}))
        elif artifact.id == steps_effects.GRAPHS_READ_ID:
            artifact = dataclasses.replace(
                artifact, data={**artifact.data, "warnings": ["Keys are written two ways."]})
        artifacts.append(artifact)
    inputs = results_with(finished, "graphs_and_units",
                          dataclasses.replace(result, artifacts=artifacts))
    content = run_file.read_run_file(finished.run_folder / "run.json")
    publish(tmp_path, inputs, report_effects.effects_report(inputs),
            workflows.workflow_of(content).topics, content, rebuilt=False)
    section = shown_text(section_of(report_checks.published_text(tmp_path),
                                    report_effects.UNITS[0]))
    assert "Warnings about the data's Unit keys and times:" in section
    assert "hadn't reached deliveries" in section
    assert "weren't matched" not in section


def test_e_values_and_robustness_values_are_shown_with_their_entries(
        finished: Finished) -> None:
    section = section_of(finished.text, report_effects.ROBUSTNESS[0])
    assert "table:robustness" in section
    for entry in ["e-value", "robustness-value"]:
        assert re.search(rf'href="library[^"]*#guide-{entry}"', section)


def test_the_terms_of_the_models_are_glossed(finished: Finished) -> None:
    section = shown_text(section_of(finished.text, report_effects.ESTIMATES[0]))
    for term in ["OLS", "Logit", "HC3", "HC0", "clustered by day"]:
        assert term in section
    # A Node linked by its own keys is clustered too, and by its rows where it has no times.
    assert "such as site and day" in section
    assert "for a dataset with no times, by the row itself" in section


def test_the_estimates_link_their_entries_in_the_text(finished: Finished) -> None:
    section = section_of(finished.text, report_effects.ESTIMATES[0])
    for entry in ["total-effect-model", "adjustment-sets", "percentile-contrast"]:
        assert re.search(rf'href="library[^"]*#guide-{entry}"', section), entry


def test_every_effects_entry_is_linked_and_in_the_methods_appendix(finished: Finished) -> None:
    methods = finished.text.split(f'<section id="{report_checks.METHODS_ID}">', 1)[1]
    methods = methods.split("</article>", 1)[0]
    for entry in [*EFFECT_ENTRIES, "graph-check", "pc-stable-search", "ols-hc3", "logit"]:
        assert f'<section id="guide-{entry}">' in methods, entry


def test_every_proposal_shows_where_its_evidence_is(finished: Finished) -> None:
    for proposal in proposals_of(finished.inputs):
        assert f'id="{report.proposal_anchor_of(proposal.id)}"' in finished.text, proposal.id


# --- What a step wrote that a Report can't show as it is --------------------------------------


def test_a_reason_with_causal_words_outside_the_conditional_points_to_its_table(
        finished: Finished, tmp_path: Path) -> None:
    result = finished.inputs.earlier["node_effects"]
    planted = "A cause that can't be measured stands between them."
    artifacts = []
    for artifact in result.artifacts:
        if not artifact.id.startswith(steps_effects.NODE_EFFECTS_ID):
            artifacts.append(artifact)
            continue
        data = artifact.data.copy()
        data.loc[data["note"] != "", "note"] = planted
        artifacts.append(dataclasses.replace(artifact, data=data))
    planted_result = dataclasses.replace(result, artifacts=artifacts)
    inputs = results_with(finished, "node_effects", planted_result)
    content = run_file.read_run_file(finished.run_folder / "run.json")
    publish(tmp_path, inputs, report_effects.effects_report(inputs),
            workflows.workflow_of(content).topics, content, rebuilt=False)
    text = report_checks.published_text(tmp_path)
    assert planted not in text
    assert report_checks.banned_wording_in(text, is_effects=True) == []
    path = report_checks.topic_path(tmp_path, "effect_estimation")
    estimates = path.read_text(encoding="utf-8")
    section = shown_text(section_of(estimates, report.target_anchor_of("delivery_days")))
    assert "its reason is in table:node-effects-delivery_days" in section


# --- Added by fix wave 3 (0.2 ticket 19's Q11 and Q12) ----------------------------------------


def test_a_node_with_no_drawn_path_is_marked_as_a_check_in_its_box(finished: Finished) -> None:
    # causal-graph-2 draws no edge from staffing to deliveries, so staff's estimate under it
    # is a check of the graph, not an effect.
    summary = topic(finished, "causal_structure")
    opening = shown_text(summary.split('class="claim')[0])
    assert "a number marked (a check) is under a graph that draws no path" in opening
    wrong_svg = html.unescape(
        summary.split(f'id="caption-graph:{effects_study.WRONG_GRAPH}"')[0].split(
            f'id="caption-graph:{effects_study.TRUE_GRAPH}"')[1])
    table = node_effects(finished)
    staff = table[(table["graph"] == effects_study.WRONG_GRAPH) & (table["exposure"] == "staff")
                  & (table["segment"] == EVERY_UNIT) & (table["target"] == "delivery_days")]
    assert f"delivery_days: {number_text(float(staff['estimate'].iloc[0]))} (a check)" in (
        wrong_svg)
    before_true = summary.split(f'id="caption-graph:{effects_study.TRUE_GRAPH}"')[0]
    assert "(a check)" not in html.unescape(before_true[before_true.rindex("<svg"):])


def test_a_check_s_dot_in_the_effects_graph_says_it_is_a_check(finished: Finished) -> None:
    section = target_section(finished, "effect_estimation", "delivery_days")
    figure = html.unescape(section.split('id="caption-graph:effects-delivery_days"')[0])
    svg = figure[figure.rindex("<svg"):]
    assert (f"A check of {effects_study.WRONG_GRAPH}, which draws no path from staffing to "
            f"the Target: if {effects_study.WRONG_GRAPH} is right, this estimate should stay "
            "near 0.") in svg


def test_a_check_s_claim_gives_no_effect(finished: Finished) -> None:
    section = target_section(finished, "effect_estimation", "delivery_days")
    claims = re.findall(r'<div class="claim[^"]*">.*?</div>', section, re.DOTALL)
    checks = [claim for claim in claims if "draws no path" in claim]
    assert checks
    assert all("Effect:" not in shown_text(claim) for claim in checks)
    assert any("Effect:" in shown_text(claim) for claim in claims if claim not in checks)


def test_graph_checks_have_no_p_value_but_tested_effects_link_their_ledger_row(
        finished: Finished) -> None:
    result = finished.inputs.earlier["node_effects"]
    # The shared ledger assertion reads a single document. The Report checks
    # above verify each destination on its actual library page.
    joined = re.sub(r'href="library[^"]*#', 'href="#', finished.text)
    root = report_checks.tree_of(joined)
    checks = [claim for claim in result.claims if "draws no path" in claim.text]
    assert checks
    for claim in checks:
        assert claim.ledger_id is None
        blocks = claim_blocks_of(root, claim.text)
        assert blocks
        for block in blocks:
            assert not re.search(r"\bp\s*(?:=|<)\s*[\d.]", report_checks.text_of(block))

    tested = []
    for claim in result.claims:
        if claim in checks:
            continue
        matches = [entry for entry in result.ledger_entries if entry.p_value is not None
                   and entry.artifact_id in claim.citations and entry.estimate == claim.estimate
                   and entry.interval == claim.interval]
        if len(matches) == 1:
            tested.append((claim, matches[0]))
    assert tested
    for claim, entry in tested:
        assert claim.ledger_id is not None
        blocks = claim_blocks_of(root, claim.text)
        assert blocks
        for block in blocks:
            assert_claim_ledger_row(root, block, entry)


def test_effect_ledger_identity_keeps_commas_and_quotes_in_their_own_fields() -> None:
    effect = NodeEffect(graph="causal-graph-1", node='North, "West"', exposure="shift",
                        target="value", segment=EVERY_UNIT, estimate=1.0, n=100,
                        interval=(0.3, 1.7), p_value=0.01, adjusted_p_value=0.02)
    other = dataclasses.replace(effect, node="North", exposure='"West", shift',
                                p_value=0.02, adjusted_p_value=0.03)
    table_id = "table:node-effects-value"
    result = StepResult(claims=[steps_effects._claim_of(row, table_id, "")
                                for row in (effect, other)],
                        ledger_entries=[steps_effects._effect_ledger_entry(row, table_id, "")
                                        for row in (effect, other)])
    inputs = StepInputs(earlier={"node_effects": result}, run_file={})
    links = report.links_of(inputs, [])
    ids = [claim.ledger_id for claim in result.claims]
    assert len(set(ids)) == 2
    assert [links.ledger[row].p_value for row in ids] == [0.01, 0.02]
    assert [effect_ledger_id_of(dataclasses.asdict(row), table_id, links)
            for row in (effect, other)] == ids
    assert "North" in links.ledger[ids[0]].note and "West" in links.ledger[ids[1]].note


def test_opening_and_requested_effects_name_the_tests_they_draw(finished: Finished) -> None:
    result = finished.inputs.earlier["node_effects"]
    rows_by_id = {claim.ledger_id for claim in result.claims if claim.ledger_id}
    opening = [row for row in rows_by_id
               if f"/{effects_study.TRUE_GRAPH}, " in row and row.endswith(f", {EVERY_UNIT}")]
    assert opening
    elements = report_checks.elements_of(report_checks.tree_of(finished.text))
    artifact = f"Artifact graph:{effects_study.TRUE_GRAPH}."
    (source,) = [one for one in elements if "source-line" in one.classes()
                 and artifact in report_checks.text_of(one)]
    written = report_checks.text_of(source)
    assert all(f"Test ledger row {row}" in written for row in opening)
    assert "total-effect model" in written
    assert not re.search(r"\bp\s*(?:=|<)\s*[\d.]", written)

    table_id = "table:node-effects-delivery_days"
    request = graph_request("effects", "estimate", "node", table=table_id)
    inputs = dataclasses.replace(finished.inputs,
                                 run_file={**finished.inputs.run_file, "graphs": [request]})
    pairs, notices, _ = requested_graphs(inputs, report.links_of(inputs, []))
    assert not notices
    gallery = graph_gallery(list(pairs), packet_folder="packet", notes={})
    section, = gallery.sections["effect_estimation"]
    elements = report_checks.elements_of(report_checks.tree_of(section.finding))
    (source,) = [one for one in elements if "source-line" in one.classes()]
    (description,) = [one for one in elements if one.tag == "desc"]
    written = report_checks.text_of(source)
    assert report_checks.text_of(description) == written
    assert "drawn for your Graph request" in written and "total-effect model" in written
    table = next(artifact.data for artifact in result.artifacts if artifact.id == table_id)
    drawn = table.drop_duplicates(["graph", "node", "exposure"], keep="last")
    expected = {f"{table_id}/{row.graph}, {row.node}, {row.exposure}, {row.segment}"
                for row in drawn.itertuples()} & rows_by_id
    assert expected and all(f"Test ledger row {row}" in written for row in expected)
    assert all(f"Test ledger row {row}" not in written for row in rows_by_id - expected)
    assert not re.search(r"\bp\s*(?:=|<)\s*[\d.]", written)


def test_the_confirmation_part_says_how_many_estimates_are_consistent_with_the_earlier_one(
        finished: Finished) -> None:
    section = shown_text(target_section(finished, "confirmation", "delivery_days"))
    confirmation = section.split("On the Confirmation part")[1]
    tables = [artifact.data for artifact in finished.inputs.earlier["confirmation"].artifacts]
    rows = pd.concat(tables, ignore_index=True)
    rows = rows[(rows["target"] == "delivery_days") & rows["reaches_target"].astype(bool)
                & (rows["verdict"] != "")]
    consistent = int((rows["verdict"] == "consistent with the earlier estimate").sum())
    assert (f"Of the {len(rows)} estimates on delivery_days made again on Confirmation "
            "with an earlier estimate from Training and Validation to compare, "
            f"{consistent} are consistent with it") in confirmation
    # What "consistent" means, as the total-effect model's guide entry defines it.
    assert ("An estimate is consistent with the earlier estimate where the 95% interval of "
            "the difference (the Confirmation estimate less the earlier one) holds 0") in (
        confirmation)
    assert "It is consistent with the earlier estimate on the Confirmation part" in confirmation
    assert "held up" not in confirmation
    checks = pd.concat(tables, ignore_index=True)
    checks = checks[(checks["target"] == "delivery_days")
                    & ~checks["reaches_target"].astype(bool) & (checks["verdict"] != "")]
    assert len(checks) > 0
    assert ("show no measurable change from their estimates on the Training and Validation "
            "parts") in confirmation
    assert "same result" not in confirmation


def test_an_estimate_in_the_target_s_units_names_the_units_the_run_file_gives(
        finished: Finished) -> None:
    section = shown_text(target_section(finished, "effect_estimation", "delivery_days"))
    effects = node_effects(finished)
    items = effects[(effects["graph"] == effects_study.TRUE_GRAPH)
                    & (effects["exposure"] == "items") & (effects["segment"] == EVERY_UNIT)
                    & (effects["target"] == "delivery_days")]
    (claim,) = items["claim"]
    assert re.search(r"changes delivery_days by -?[\d.,−]+ days \(95% interval", claim), claim
    assert claim in section
    assert "units of delivery_days" not in section
    figure = target_section(finished, "effect_estimation", "delivery_days").split(
        'id="caption-graph:effects-delivery_days"')[0]
    assert "the units of delivery_days" not in html.unescape(figure[figure.rindex("<svg"):])
    late = shown_text(target_section(finished, "effect_estimation", "late"))
    assert "percentage points" in late and " days (95% interval" not in late


def test_the_opening_says_what_a_graph_s_checks_leave_open(finished: Finished) -> None:
    # 0.6's beginner reader, stop 12: "Passing the checks" where no check was possible.
    read, _ = _read_with(finished, {})
    assert ("A graph that passes its checks can still be wrong or incomplete."
            in shown_text(overview_of(finished)))
    unchecked = [report_effects_read._graph_version_id_of(steps_effects.GRAPH_CHECK_ID,
                                                          graph.version)
                 for graph in read.graphs]
    artifacts = {key: dataclasses.replace(artifact, data=artifact.data | {"tested": 0})
                 if key in unchecked else artifact for key, artifact in read.artifacts.items()}
    said = report_effects._graph_scope_text(dataclasses.replace(read, artifacts=artifacts))
    assert said.startswith("The data had nothing to check causal-graph-1")
    assert "passes" not in said


# --- The run's confidence level ---------------------------------------------------------------


def test_a_run_at_99_writes_its_level_and_never_95(finished_at_99: Finished) -> None:
    shown = shown_text(finished_at_99.text)
    assert ("Every interval here is a 99% interval. Hypothesis tests are judged at 1%."
            in shown)
    # The Methods appendix's guide entries keep their worked examples' own "95%".
    assert "95%" not in report_checks.text_outside_methods_of(finished_at_99.text)
    assert "99% CI" in shown or "99% interval" in shown


# --- Principal findings, Headlines and each section's essential graph (D04, D06, D41, D43) ----

# How sure a claim is where the rows set aside were read: what they gave is stated with it.
CHECKED_KINDS = ("held", "did not hold", "measured")
CONSISTENT = "consistent with the earlier estimate"


def findings_of(finished: Finished) -> list[Finding | WrittenFinding]:
    """The Principal findings effects' Report leads its overview with."""
    return list(report_effects.effects_report(finished.inputs).findings)


def overview_of(finished: Finished) -> str:
    return report_checks.report_path(finished.run_folder).read_text(encoding="utf-8")


def same(first: float, second: float) -> bool:
    return math.isclose(first, second, rel_tol=1e-9, abs_tol=1e-12)


def confirmation_rows(finished: Finished) -> pd.DataFrame:
    """Each estimate made again on the Confirmation part beside its earlier estimate, from
    the Training and Validation parts, for every Target."""
    rows = pd.concat([artifact.data for artifact in
                      finished.inputs.earlier["confirmation"].artifacts], ignore_index=True)
    return rows[rows["earlier_estimate"].notna() & rows["estimate"].notna()]


def rows_made_again(finding: report_overview.Finding, rows: pd.DataFrame) -> pd.DataFrame:
    """The rows of `rows` whose earlier estimate and interval are `finding`'s number and
    interval: the estimate it states, made again on the Confirmation part."""
    low, high = finding.interval
    return rows[[same(row["earlier_estimate"], finding.number)
                 and same(row["earlier_low"], low) and same(row["earlier_high"], high)
                 for row in rows.to_dict("records")]]


def test_the_overview_leads_with_principal_findings_passing_the_shared_check(
        finished: Finished) -> None:
    # Effects opened on Prior exposure with no finding; its estimates come with intervals.
    overview = overview_of(finished)
    assert report_checks.principal_findings_problems_in(overview) == []
    assert report_claims.NO_FINDINGS not in findings_section_of(overview)


def test_every_principal_finding_is_a_number_claim_in_report_claims_words(
        finished: Finished) -> None:
    findings = findings_of(finished)
    assert findings
    shown = findings_section_of(overview_of(finished))
    for finding in findings:
        assert isinstance(finding, report_overview.Finding), finding
        assert finding.text == report_claims.finding_text(finding)
        assert " ".join(finding.text.split()) in shown


def test_an_estimate_made_again_on_the_rows_set_aside_states_both_figures(
        finished: Finished) -> None:
    # 12's round 2 rule: "Robustness 17.9%" beside a re-estimate of 48.2 read as the
    # re-estimate's. A finding on an estimate made again on the Confirmation part states its
    # figure on Training and Validation and its figure on the rows set aside.
    rows = confirmation_rows(finished)
    findings = [finding for finding in findings_of(finished)
                if isinstance(finding, report_overview.Finding)]
    assert any(finding.how_sure.kind in CHECKED_KINDS for finding in findings), findings
    shown = findings_section_of(overview_of(finished))
    for finding in findings:
        again = rows_made_again(finding, rows)
        if finding.how_sure.kind not in CHECKED_KINDS:
            assert again.empty, (finding.text, "made again on Confirmation but not said")
            continue
        set_aside = finding.how_sure
        matching = [row for row in again.to_dict("records")
                    if same(row["estimate"], set_aside.number)
                    and same(row["low"], set_aside.interval[0])
                    and same(row["high"], set_aside.interval[1])]
        assert matching, (finding.text, "its figure on the rows set aside is not theirs")
        if set_aside.kind == "held":
            assert all(row["verdict"] == CONSISTENT for row in matching), finding.text
        if set_aside.kind == "did not hold":
            assert all(row["verdict"] != CONSISTENT for row in matching), finding.text
        for figure in (report_claims.estimate_text(finding.number, finding.interval,
                                                   finding.unit, level=finding.level),
                       report_claims.estimate_text(set_aside.number, set_aside.interval,
                                                   finding.unit, level=finding.level)):
            assert figure in shown, (finding.text, figure)


def test_a_pointer_names_where_the_result_is_never_the_training_figure(
        finished: Finished) -> None:
    # 12's `c` pointed to the rows set aside with "+55.2", the Training estimate, where those
    # rows gave 48.2: a pointer names a place, and no figure.
    findings = findings_of(finished)
    assert findings
    for finding in findings:
        assert isinstance(finding, report_overview.Finding), finding
        pointer = report_claims.pointer_text(finding.pointer)
        for stated in stated_numbers(finding):
            assert not re.search(rf"(?<![\w.−-]){re.escape(stated)}(?![\d.])", pointer), (
                pointer, stated)


def test_no_figure_says_it_was_drawn_from_no_rows(finished: Finished) -> None:
    # The Causal graphs' Source lines read "drawn from 0 rows; none left out" (the Toolbox
    # faults fix, 2026-12-17): a figure states the rows it was drawn from.
    assert not re.search(r"drawn from 0 \w+; none left out", shown_text(finished.text))


def test_each_section_with_a_headline_draws_its_number_and_interval(
        finished: Finished) -> None:
    plan = report_effects.effects_report(finished.inputs)
    sections = sections_of(workflows.EFFECTS, finished.inputs, plan.links)
    assert any(section.headline is not None for section in sections)
    assert headlines_not_drawn_in(sections) == []


def test_each_topic_page_draws_its_essential_graph(finished: Finished) -> None:
    assert topic_pages_without_a_figure(report_checks.report_path(finished.run_folder),
                                        workflows.EFFECTS) == []


# --- 09's second reader pass (report-readability build 15) ------------------------------------


def test_each_finding_is_stated_as_a_change(finished: Finished) -> None:
    # 09's reader, stop 2: an estimate whose interval holds zero read "held up" with no "no
    # direction is clear"; each effects estimate is a change, said as one.
    findings = findings_of(finished)
    assert findings
    for finding in findings:
        assert isinstance(finding, report_overview.Finding), finding
        assert finding.difference, finding.what


def test_a_finding_s_pointer_names_the_figure_it_sits_beside(finished: Finished) -> None:
    # 09's reader, stop 3: the Training and Validation figure, -1.486, pointed at the
    # Confirmation row, whose estimate is -1.522.
    rows = confirmation_rows(finished)
    for finding in findings_of(finished):
        assert isinstance(finding, report_overview.Finding), finding
        if "confirmation" not in finding.pointer.file:
            continue
        again = rows_made_again(finding, rows)
        assert any(same(float(row["estimate"]), finding.number)
                   for row in again.to_dict("records")), (finding.what, finding.pointer)


def test_the_index_lists_every_topic_filled_or_with_its_reason(finished: Finished) -> None:
    """D11: effects's small walk publishes an index listing every Topic, each linking its page
    or saying why this run didn't fill it and what would, naming the Workflow that fills a
    Topic effects never does."""
    entry = report_checks.report_path(finished.run_folder)
    assert published_index_problems(entry, "effects") == []


def test_the_report_shows_how_this_run_ran(finished: Finished) -> None:
    """D12: effects's small walk publishes "How this run ran", its numbers the Run
    summary's."""
    assert how_this_run_ran_problems(finished.run_folder, "effects") == []


# --- What the beginner reader stopped on in the dependences (0.6's ticket 28) -----------------


def _tests_counted(finished: Finished, key: str, words: str) -> int:
    """How many tests the claim holding `words` says it is adjusted over, on `key`'s page."""
    root = report_checks.tree_of(topic(finished, key))
    said = {int(count) for block in claim_blocks_of(root, words) for count in
            re.findall(r"after Benjamini-Hochberg over ([\d,]+) tests?",
                       report_checks.text_of(block))}
    (count,) = said
    return count


@pytest.mark.parametrize(("step", "key", "table_id"), [
    ("node_effects", "effect_estimation", f"{steps_effects.NODE_EFFECTS_ID}-scrap"),
    ("confirmation", "confirmation", f"{steps_effects.CONFIRMATION_ID}-scrap"),
    ("confirmation", "effect_estimation", f"{steps_effects.DEPENDENCE_CONFIRMATION_ID}-scrap")])
def test_a_claim_counts_only_the_tests_its_p_value_was_adjusted_over(
        finished_with_dependence: Finished, step: str, key: str, table_id: str) -> None:
    result = finished_with_dependence.inputs.earlier[step]
    family = [entry for entry in result.ledger_entries if entry.artifact_id == table_id]
    adjusted = benjamini_hochberg_adjusted([entry.p_value for entry in family])
    assert [entry.adjusted_p_value for entry in family] == pytest.approx(adjusted)
    (claim,) = [claim for claim in result.claims if table_id in claim.citations]
    assert _tests_counted(finished_with_dependence, key, claim.text) == len(family)


def test_the_pairs_tried_are_counted_as_a_family_of_their_own(
        finished_with_dependence: Finished) -> None:
    entries = [entry for entry in
               finished_with_dependence.inputs.earlier["node_effects"].ledger_entries
               if entry.target == "scrap"]
    groups = {entry.artifact_id: report._adjustment_group(entry) for entry in entries}
    assert len(set(groups.values())) == len(groups) == 2


def dependence_findings_of(finished: Finished) -> list[Finding]:
    """The Principal findings that say an effect differs between two groups."""
    return [finding for finding in findings_of(finished)
            if finding.evidence.startswith(steps_effects.DEPENDENCE_ID)]


def test_the_overview_carries_a_find_with_both_figures(
        finished_with_dependence: Finished) -> None:
    (finding,) = dependence_findings_of(finished_with_dependence)
    again = effects_study.artifact_of(finished_with_dependence.inputs.earlier["confirmation"],
                                      f"{steps_effects.DEPENDENCE_CONFIRMATION_ID}-scrap"
                                      ).iloc[0]
    assert finding.number == again["earlier_difference"]
    assert finding.how_sure == report_claims.compared_again(
        again["difference"], (again["low"], again["high"]),
        change=again["change_from_earlier"],
        change_interval=(again["change_low"], again["change_high"]))
    assert finding.how_sure.kind == "held"
    shown = findings_section_of(overview_of(finished_with_dependence))
    assert finding.text in shown
    for words in ("grade = B", "grade = A", "temperature", "scrap"):
        assert words in finding.what
    assert "Only 2 of this run's results" not in shown


def test_the_overview_s_average_points_to_what_it_depends_on(
        finished_with_dependence: Finished) -> None:
    averages = {finding.targets[0]: finding for finding in findings_of(finished_with_dependence)
                if finding.evidence.startswith(steps_effects.NODE_EFFECTS_ID)}
    assert any("grade" in warning for warning in averages["scrap"].warnings)
    assert not any("grade" in warning for warning in averages["weight"].warnings)


def test_a_find_is_in_the_overview_however_many_averages_there_are(
        finished_with_dependence: Finished) -> None:
    findings = findings_of(finished_with_dependence)
    assert findings[0].targets == findings[1].targets == ("scrap",)
    assert findings[1] == dependence_findings_of(finished_with_dependence)[0]


@pytest.mark.parametrize("key", ["effect_estimation", "confirmation"])
def test_an_average_on_its_page_points_to_what_it_depends_on(
        finished_with_dependence: Finished, key: str) -> None:
    pointed = "one figure for every Unit"
    scrap = shown_text(target_section(finished_with_dependence, key, "scrap"))
    assert pointed in scrap
    assert "Where an effect depends on another column" in scrap
    assert pointed not in shown_text(target_section(finished_with_dependence, key, "weight"))


def _read_with(finished: Finished, changes: dict[str, dict[str, object]]
               ) -> tuple[report_effects_read._Read, report.ReportLinks]:
    """What the Report reads, with the columns `changes` names set in the first row of each
    of its tables, by the table's id."""
    links = report.links_of(finished.inputs, [])
    read = report_effects_read._read_of(finished.inputs, links)
    artifacts = dict(read.artifacts)
    for table_id, values in changes.items():
        data = artifacts[table_id].data.copy()
        for name, value in values.items():
            data[name] = data[name].astype(object)
            data.loc[data.index[0], name] = value
        artifacts[table_id] = dataclasses.replace(artifacts[table_id], data=data)
    return dataclasses.replace(read, artifacts=artifacts), links


@pytest.mark.parametrize(("changes", "kind"), [
    ({"verdict": "not consistent with the earlier estimate", "change_from_earlier": -0.3,
      "change_low": -0.5, "change_high": -0.1}, "did not hold"),
    ({"verdict": "", "difference": math.nan, "low": math.nan, "high": math.nan,
      "note": "temperature's effect wasn't split by grade: too few Units."}, "not checked")])
def test_the_overview_says_whether_a_find_is_consistent(
        finished_with_dependence: Finished, changes: dict[str, object], kind: str) -> None:
    table_id = f"{steps_effects.DEPENDENCE_CONFIRMATION_ID}-scrap"
    read, links = _read_with(finished_with_dependence, {table_id: changes})
    findings = report_effects_findings._principal_findings(read, links)
    (finding,) = [finding for finding in findings
                  if finding.evidence.startswith(steps_effects.DEPENDENCE_ID)]
    assert finding.how_sure.kind == kind


def test_the_report_names_the_pairs_with_no_find(finished_with_dependence: Finished) -> None:
    scrap = shown_text(target_section(finished_with_dependence, "effect_estimation", "scrap"))
    listed = re.search(r"No dependence was found for ([^.]*)\.", scrap)
    assert listed is not None
    for exposure, modifier in dependence_study.PAIRS_TESTED:
        assert (f"{exposure} by {modifier}" in listed[1]) == (modifier != "grade")


def test_the_missed_difference_names_its_pair_and_the_80_percent(
        finished_with_dependence: Finished) -> None:
    tables = finished_with_dependence.inputs.earlier["node_effects"]
    for target in dependence_study.TARGETS:
        pairs = effects_study.artifact_of(tables, f"{steps_effects.DEPENDENCE_ID}-{target}")
        least = pairs.loc[pairs["detectable"].idxmax()]
        section = shown_text(target_section(finished_with_dependence, "effect_estimation",
                                            target))
        (said,) = re.findall(r"The pair that needs the largest difference.*?"
                             r"doesn't mean there is none\.", section)
        assert f"{least['exposure']} by {least['modifier']}" in said
        assert "80% of the time" in said
        assert f"{target}'s own units" in said


def test_the_report_names_what_a_find_held_fixed(finished_with_dependence: Finished) -> None:
    section = shown_text(target_section(finished_with_dependence, "effect_estimation", "scrap"))
    assert "Held fixed for temperature by grade: grade and moisture." in section


def test_a_pair_tried_the_other_way_round_says_so(finished_with_dependence: Finished) -> None:
    section = shown_text(target_section(finished_with_dependence, "effect_estimation", "scrap"))
    assert "The other way round, wrap by temperature, was tried." in section


def test_the_report_says_beside_a_find_that_it_may_be_a_look_alike(
        finished_with_dependence: Finished) -> None:
    words = "the other can be found too"
    assert words in shown_text(
        target_section(finished_with_dependence, "effect_estimation", "scrap"))
    assert words not in shown_text(
        target_section(finished_with_dependence, "effect_estimation", "weight"))


def test_the_count_of_finds_rests_on_the_drawn_graph(
        finished_with_dependence: Finished) -> None:
    section = shown_text(target_section(finished_with_dependence, "effect_estimation", "scrap"))
    assert "If the drawn graph is right and complete, 1 of the 4 pairs tried" in section


def test_the_targets_tables_are_joined_where_one_has_no_value_in_a_column() -> None:
    """A category exposure has no ratio, and pandas warned on joining its Target's table with
    another's. The warning is an error in the tests."""
    tables = {f"effects-{name}": ArtifactData(
        id=f"effects-{name}", kind="table", title="", caption="", n=1,
        data=pd.DataFrame({"estimate": [1.0], "risk_ratio": ratio, "note": [""]}))
        for name, ratio in (("days", [None]), ("late", [1.25]))}
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        joined = report_effects_read._tables_of(tables, "effects-")
    assert list(joined.columns) == ["estimate", "risk_ratio", "note", "artifact_id"]
    assert joined["risk_ratio"].isna().tolist() == [True, False]
    assert joined["risk_ratio"].dtype == float
