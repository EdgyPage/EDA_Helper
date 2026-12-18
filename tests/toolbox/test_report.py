"""The Report's shell, `eda_helper/report.py`, and the honesty checks every Report's HTML
passes, `tests/toolbox/report_checks.py`.

A Report is built here from synthetic step results and their Artifacts, written into a run
folder's Data packet as the runner writes them. Every check of `report_checks.py` passes on
it, and each fails on its own planted breach: an unresolved Citation, a number with no n, a
banned word, a bar off zero, a stretched bar, a missing guide link and a Predictor with no
Lineage link. The rest holds what the shell shows (v1-18, v1-13 Q49 and Q51, v1-14 Q99, v1-29
Q117, v1-30 Q123).
"""

from __future__ import annotations

import ast
import dataclasses
import datetime
import html
import re
from collections.abc import Callable
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import offline_policy
import report_checks
import scaling
from scaling import check_peak_flat
from eda_helper import charts_distributions as charts
from eda_helper import (cache, clean_dataset, lineage, page, paths, report, report_publish,
                        run_summary, search, steps_prepare, suite_transforms, wording)
from eda_helper.artifacts import CHECK_METHOD, packet_path_of, write_artifact
from eda_helper.guide import entries_of
from eda_helper.records import (ArtifactData, Claim, CleaningScriptRecord, Decision,
                                LedgerEntry, LineageEntry, Proposal, RunSummaryRow, Sample,
                                StepInputs, StepResult)
from eda_helper.refusals import Refused
from eda_helper.report_claims import NumberClaim, Pointer, not_checked
from eda_helper.notes import NOTES_FILE
from eda_helper.report_pages import Section, render_topic
from eda_helper.report_gallery import graph_gallery
from eda_helper.report_topics import Contribution, TOPICS
from eda_helper.run_file import starting_run_file
from eda_helper.text import p_value_text
from test_graph_menu import calibration_table

HOSTILE = '</script><script>alert("x")</script><b onmouseover="y">&amp; \'q\' <!--'
# A column whose name holds a banned word: the user's data, never the Report's own wording.
AVERAGE_WAIT = "Average wait"
PREDICTORS = ["distance_km", "log_distance_km", AVERAGE_WAIT, "site"]
# What each graph here is drawn for, which its Source line names.
DRAWN_FOR = charts.DrawnFor(run="run-prepare-orders-1", datasets=["orders"],
                            made_by="profile", units={}, level=0.95)
METHOD_ENTRIES = {"Welch's t-test": "mean-difference", "Spearman's rho": "spearman-rho"}


# --- The example Report -------------------------------------------------------------------


def _charts() -> list[charts.Chart]:
    """A histogram (bars upward) and a category's level counts (bars sideways)."""
    rng = np.random.default_rng(3)
    minutes = charts.histogram_chart(rng.gamma(2.0, 3.0, 1_200), "minutes", "graph:minutes",
                                     drawn_for=DRAWN_FOR)
    codes = rng.integers(0, 3, 1_200)
    sites = charts.level_counts_chart(codes, ["north", "south", "east"], "site", "graph:site",
                                      drawn_for=DRAWN_FOR)
    return [minutes, sites]


def _artifacts() -> list[ArtifactData]:
    """A table and a test result, beside the graphs."""
    table = ArtifactData(id="table:minutes-by-site", kind="table",
                         title="Minutes by site", caption="The median minutes at each site.",
                         n=1_200, data=pd.DataFrame({"site": ["north", "south", "east"],
                                                     "median minutes": [5.2, 6.9, 5.0],
                                                     "rows": [400, 420, 380]}))
    test = ArtifactData(id="test:welch-minutes-site", kind="test result",
                        title="Welch's t-test of minutes, south against north",
                        caption="The difference in mean minutes, south less north.", n=820,
                        data={"difference": 1.8, "low": 0.9, "high": 2.7, "p_value": 0.0004})
    return [table, test]


def _claims() -> list[Claim]:
    """A primary claim, an exploratory one about a column named with a banned word, and one
    shown greyed."""
    return [
        Claim(text="Deliveries at the south site take longer than at the north site.",
              n=820, primary=True, citations=["test:welch-minutes-site", "graph:minutes"],
              target="minutes", estimate=1.8, interval=(0.9, 2.7), effect_in_units=1.8,
              units="minutes", effect_standardized=0.24, standardized_measure="Hedges' g",
              guide_entries=["guide-mean-difference", "guide-hedges-g"],
              assumptions={"each group has 30 rows or more": True,
                           "the two groups vary alike": False}),
        Claim(text=f"{AVERAGE_WAIT} rises with distance_km.", n=1_200, primary=False,
              citations=["table:minutes-by-site"], target="minutes", estimate=0.31,
              interval=(0.26, 0.36), standardized_measure="Spearman's rho",
              effect_standardized=0.31, guide_entries=["guide-spearman-rho"]),
        Claim(text="Minutes differ by site in their spread.", n=1_200, primary=False,
              citations=["graph:site"], target="minutes",
              guide_entries=["guide-rank-biserial"],
              assumptions={"the groups overlap": False},
              greyed_reason="the groups don't overlap enough for the rank test to be read"),
    ]


def _proposals() -> list[Proposal]:
    """An accepted transform, a rejected one, one accepted in bulk and one still open."""
    return [
        Proposal(id="transform:distance_km", step="transform_proposals",
                 columns=["distance_km"], change={"transform": "log"},
                 evidence="distance_km is skewed (skew 2.1); its log has skew 0.1.",
                 artifact_ids=["graph:minutes"]),
        Proposal(id="transform:Average_wait", step="transform_proposals",
                 columns=[AVERAGE_WAIT], change={"transform": "log"},
                 evidence=f"{AVERAGE_WAIT} is a little skewed (skew 0.6).",
                 artifact_ids=["table:minutes-by-site"]),
        Proposal(id="type:site", step="type_proposals", columns=["site"],
                 change={"type": "category"}, evidence="site holds 3 levels.",
                 artifact_ids=["table:minutes-by-site"]),
        Proposal(id="drop:site_code", step="column_proposals", columns=["site_code"],
                 change={"drop": True}, evidence="site_code repeats site.",
                 artifact_ids=["table:minutes-by-site"], warn=["site_code repeats site."]),
    ]


def _decisions() -> dict[str, dict[str, object]]:
    """The Run file's Decisions, keyed by Proposal id, as the Run file writes them."""
    return {
        "transform:distance_km": {"answer": "accept", "reason": "", "date": "2026-12-01",
                                  "new_value": None, "made_in_bulk": False, "stale": False},
        "transform:Average_wait": {"answer": "reject",
                                   "reason": "the team reads the raw minutes",
                                   "date": "2026-12-01", "new_value": None,
                                   "made_in_bulk": False, "stale": False},
        "type:site": {"answer": "accept", "reason": "", "date": "2026-12-02",
                      "new_value": None, "made_in_bulk": True, "stale": False},
    }


def _lineage() -> list[LineageEntry]:
    """distance_km cast, then log-transformed into log_distance_km, its entry made at the export
    as prepare's runner writes it; Average wait left as it was; site never changed."""
    return [
        LineageEntry(column="distance_km", step="type_proposals",
                     reason="cast from text to a number", raw_columns=["distance_km"],
                     artifact_id="table:minutes-by-site", decision_id="type:distance_km"),
        LineageEntry(column="log_distance_km", step="clean_dataset_export",
                     reason="distance_km is skewed; its log is close to symmetric",
                     raw_columns=["distance_km"], artifact_id="graph:minutes",
                     decision_id="transform:distance_km"),
        LineageEntry(column=AVERAGE_WAIT, step="transform_proposals",
                     reason="the team reads the raw minutes",
                     raw_columns=[AVERAGE_WAIT], artifact_id="table:minutes-by-site",
                     decision_id="transform:Average_wait", left_as_it_was=True),
    ]


def _ledger() -> list[LedgerEntry]:
    """A declared test, an exploratory one not shown, and a Run plan check with its Warn."""
    return [
        LedgerEntry(method="Welch's t-test", family="declared", shown=True, target="minutes",
                    columns=["site"], n=820, estimate=1.8, interval=(0.9, 2.7),
                    p_value=0.0004, adjusted_p_value=0.0008,
                    artifact_id="test:welch-minutes-site"),
        LedgerEntry(method="Spearman's rho", family="exploratory", shown=False,
                    target="minutes", columns=[AVERAGE_WAIT], n=1_200, estimate=0.31,
                    interval=(0.26, 0.36), p_value=0.002, adjusted_p_value=0.004),
        LedgerEntry(method=CHECK_METHOD, family="exploratory", shown=False,
                    columns=["site"], note="site has 3 levels with under 100 rows. Decision: "
                                           "accept, because the levels are real sites"),
    ]


def _run_summary_lines() -> list[RunSummaryRow]:
    """Two pieces' Run summary lines: one counted, in sitting 1, and one that read no Clean
    dataset, whose stated cost reads a size the runner couldn't read, run in sitting 2 after
    the run stopped."""
    return [
        RunSummaryRow(step="distributions", piece="minutes", sitting=1,
                      start="2026-12-05T14:03:22Z", end="2026-12-05T14:03:23Z", seconds=1.25,
                      memory_peak_mib=40.5, rows=196_400, columns=12,
                      big_o="O(n·c), n = 196,400, c = 12", operations=2.4e9),
        RunSummaryRow(step="models", piece="minutes", sitting=2,
                      start="2026-12-06T09:00:00Z", end="2026-12-06T09:00:12Z", seconds=12.5,
                      memory_peak_mib=310.0, rows=0, columns=0,
                      big_o="O(2·n_tr·q²), not known: n_tr, q", operations=float("nan"))]


def _run_record() -> StepResult:
    """The runner's record: the Run summary, and two openings of the Confirmation part (one
    past the one it is meant for)."""
    openings = pd.DataFrame({"step": ["confirmation", "confirmation"],
                             "piece": ["minutes", "minutes"],
                             "date": ["2026-12-01", "2026-12-02"]})
    return StepResult(artifacts=[
        run_summary.run_summary_artifact(_run_summary_lines(), {
            "distributions": "Distributions", "models": "Models"}),
        ArtifactData(id=report.OPENINGS_ID, kind="table",
                     title="Each opening of the Confirmation part", caption="By Target.",
                     n=2, data=openings)])


def _inputs(run_folder: Path, *, confidence: float = 0.95,
            record_artifacts: tuple[ArtifactData, ...] = ()) -> StepInputs:
    """The inputs a Report function is given, its Artifacts written into the run folder's Data
    packet as the runner writes them, for a run at the confidence level `confidence`, the
    runner's record holding `record_artifacts` too."""
    chart_list = _charts()
    graphs = [chart.artifact for chart in chart_list]
    record = _run_record()
    record.artifacts.extend(record_artifacts)
    packet = run_folder / paths.PACKET_FOLDER
    for chart in chart_list:
        write_artifact(chart.artifact, packet, graph_css=chart.css)
    for artifact in [*_artifacts(), *record.artifacts]:
        write_artifact(artifact, packet)
    script = CleaningScriptRecord(file_name="orders-1.py", script_hash="abc",
                                  raw_source="orders", rows_in=1_250, rows_out=1_200,
                                  columns_changed=["distance_km"])
    sample = Sample(rows=np.arange(5), population=50_000, size=2_000,
                    method="simple random sample of rows, without replacement", seed=7)
    results = {
        "distributions": StepResult(artifacts=[*graphs, *_artifacts()], samples=[sample],
                                    proposals=_proposals(), cleaning_scripts=[script]),
        "models": StepResult(claims=_claims(), ledger_entries=_ledger()),
        report.RUN_RECORD: record,
    }
    run_file = {
        **starting_run_file("explore"),
        report.RUN_FOLDER_SECTION: run_folder.name,
        report.NOTES_SECTION: {},
        "objective": {"question": "Which sites take longer to deliver?",
                      "targets": [{"target": "minutes", "predictors": PREDICTORS,
                                   "notes": ""}],
                      "hypotheses": [], "confidence": confidence, "notes": ""},
        "inputs": {"clean_datasets": ["clean-orders-3"], "raw_data_sources": [],
                   "batch_folders": [], "derived_sets": [], "causal_graphs": [],
                   "notes": ""},
        "decisions": _decisions(),
    }
    return StepInputs(run_file=run_file, earlier=results, study_folder=run_folder.parent)


def _report_text(run_folder: Path, *, title: str = "explore: delivery minutes",
                 extra_body: str = "", opening: str = "", confidence: float = 0.95,
                 notes: dict[str, str] | None = None,
                 record_artifacts: tuple[ArtifactData, ...] = ()) -> str:
    """The example Report's HTML, built in the shell as a Workflow's Report function builds
    it, for a run at the confidence level `confidence`, handed the Analyst notes `notes`, by
    id, where given, the runner's record holding `record_artifacts` too."""
    inputs = _inputs(run_folder, confidence=confidence, record_artifacts=record_artifacts)
    if notes is not None:
        inputs.run_file[report.NOTES_SECTION] = notes
    links = report.links_of(inputs, PREDICTORS)
    claims = report.claims_of(inputs)
    target_body = (
        "".join(report.claim_html(claim, links) for claim in claims)
        + _fixed_figures()
        + report.artifact_table_html(links.artifacts["table:minutes-by-site"])
        + report.model_predictors_html(["log_distance_km", AVERAGE_WAIT, "site"], _lineage(),
                                       links)
        + "".join(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
                                       links) for proposal in _proposals())
        + report.how_computed("<p>Welch's t-test on the Training part.</p>")
        + "<p>" + page.escaped_text(report.calendar_effect_sentence(
            "the weeks of 23 and 30 December 2024",
            "minutes ran 40% above the rest of the year")) + "</p>"
        + extra_body)
    return _publish(inputs, links, body=target_body, title=title, opening=opening,
                    data_names=["north", "south", "east"],
                    rows_dropped=[("Split buffers", 1_200, 1_100,
                                   "days beside a held-out week")])


def _fixed_figures() -> str:
    return "".join(report.figure_preview(
        chart, chart.method, packet_path_of(chart.artifact, paths.PACKET_FOLDER))
        for chart in _charts())


def _publish(inputs: StepInputs, links: report.ReportLinks, *, body: str = "",
             title: str = "Orders", opening: str = "", css: list[str] = charts.CSS,
             method_entries: dict[str, str] = METHOD_ENTRIES,
             data_names: list[str] | None = None,
             rows_dropped: list[tuple[str, int, int, str]] | None = None) -> str:
    folder = inputs.study_folder / inputs.run_file[report.RUN_FOLDER_SECTION]
    notes = inputs.run_file[report.NOTES_SECTION]
    (folder / NOTES_FILE).write_text(
        "".join(f"## {key}\n{value}\n" for key, value in notes.items()), encoding="utf-8")
    pairs, notices, seconds = report.requested_graphs(inputs, links)
    plan = report.ReportPlan(
        context=page.escaped_text(title), opening=opening + report.topic_notices(inputs, links)
        + notices, links=links, graphs=pairs, graph_seconds=seconds, lineage=_lineage(),
        method_entries=method_entries, css=css, data_names=data_names or [],
        rows_dropped=rows_dropped or [])
    sections = [
        Section(key="distributions", label="Minutes", finding=body),
        Section(key="relationships", label="Claims",
                finding=report.claims_html(report.claims_of(inputs), links))]
    contributions = [Contribution(key="eda", required=(),
                                  renderer=lambda inputs, links: sections)]
    if any(request.kind == "calibration" for request, _ in pairs):
        calibration = Section(key="calibration", label="Calibration", finding="<p>Orders</p>")
        contributions.append(Contribution(key="model_evaluation", required=(),
                                          renderer=lambda inputs, links: [calibration]))
    content = starting_run_file("explore")
    content["report"] = inputs.run_file["report"]
    report_publish.publish(folder, inputs, plan, tuple(contributions), content, rebuilt=False)
    return report_checks.published_text(folder)


@pytest.fixture
def run_folder(tmp_path: Path) -> Path:
    folder = tmp_path / "study" / "explore-1"
    folder.mkdir(parents=True)
    return folder


@pytest.fixture
def report_text(run_folder: Path) -> str:
    return _report_text(run_folder)


def test_report_inventory_keeps_the_evidence_across_rebuilds(run_folder: Path) -> None:
    inputs = _inputs(run_folder)
    inputs.run_file[report.NOTES_SECTION] = {"minutes": "Check the night shift."}
    before = report_checks.report_inventory(inputs)
    assert set(before.claims) == {claim.text for claim in _claims()}
    assert "site_code repeats site." in before.warnings
    assert "table:minutes-by-site" in before.artifacts
    assert set(before.graphs) == {"graph:site", "graph:minutes"}
    assert "guide-hedges-g" in before.methods
    assert before.notes["minutes"] == "Check the night shift."
    assert before.model_count == 0
    assert not before.dangling_citations
    assert report_checks.report_inventory(inputs) == before

    missing = inputs.earlier["models"].claims.pop()
    after = report_checks.report_inventory(inputs)
    assert set(before.claims) - set(after.claims) == {missing.text}
    assert not after.dangling_citations
    inputs.earlier["models"].claims[0].citations.append("test:absent")
    assert "test:absent" in report_checks.report_inventory(inputs).dangling_citations


def test_inventory_detects_losses_in_the_page_alone(run_folder: Path, report_text: str) -> None:
    links = report.links_of(_inputs(run_folder), PREDICTORS)
    first = _claims()[0]
    before = report_checks.rendered_inventory(report_text)
    assert set(before.claims) == {claim.text for claim in _claims()}
    assert "site_code repeats site." in before.warnings
    without_claim = report_checks.rendered_inventory(report_text.replace(first.text, ""))
    assert set(before.claims) - set(without_claim.claims) == {first.text}

    chip = report.citation_chips(first.citations[:1], links)
    without_chip = report_checks.rendered_inventory(report_text.replace(chip, "", 1))
    assert without_chip.claims == before.claims
    assert without_chip.citations.count(first.citations[0]) == before.citations.count(
        first.citations[0]) - 1


def _section_of(text: str, anchor: str) -> str:
    """The HTML of the article's section at `anchor`."""
    found = re.search(rf'<section id="{re.escape(anchor)}">.*?</section>\n', text, re.DOTALL)
    assert found is not None, anchor
    return found.group()


# --- Every check passes on a Report the shell builds -------------------------------------


def test_every_check_passes_on_a_report_the_shell_builds(tmp_path: Path,
                                                         report_text: str) -> None:
    report_file = report_checks.report_path(tmp_path / "study" / "explore-1")
    assert report_checks.problems_in_report(report_file, is_effects=False) == []


def test_a_report_page_is_frozen_once_made() -> None:
    made, = render_topic(TOPICS["eda"], context="Orders", sections=[
        Section(key="distributions", label="Minutes", finding="<p>Times</p>")])
    with pytest.raises(dataclasses.FrozenInstanceError):
        made.html = "another"


def test_the_page_keeps_the_page_rules_and_loads_nothing(report_text: str) -> None:
    for document in report_text.split("<!DOCTYPE html>"):
        if document.strip():
            assert offline_policy.external_references(document) == []


# --- Each check fails on its planted breach --------------------------------------------------


def test_an_unresolved_citation_is_found(tmp_path: Path, report_text: str) -> None:
    report_file = report_checks.report_path(tmp_path / "study" / "explore-1")
    folder = report_checks.publication_folder(report_file.parent)
    (folder / "packet" / "table" / "minutes-by-site.csv").unlink()
    found = report_checks.unresolved_citations_in(report_text, folder)
    assert found and all("minutes-by-site" in problem for problem in found)


def test_every_graph_the_page_drew_is_written_beside_it(tmp_path: Path,
                                                        report_text: str) -> None:
    report_file = report_checks.report_path(tmp_path / "study" / "explore-1")
    graphs = report_checks.publication_folder(report_file.parent) / "packet" / "graph"
    for name in ("minutes", "site"):
        assert (graphs / f"{name}.svg").is_file()
        assert f'href="packet/graph/{name}.svg"' in report_text


def test_a_figure_file_missing_from_the_data_packet_is_found(tmp_path: Path,
                                                             report_text: str) -> None:
    report_file = report_checks.report_path(tmp_path / "study" / "explore-1")
    folder = report_checks.publication_folder(report_file.parent)
    (folder / "packet" / "graph" / "minutes.svg").unlink()
    found = report_checks.unresolved_citations_in(report_text, folder)
    assert "A link names no file in the Data packet: packet/graph/minutes.svg" in found
    assert all(problem.endswith("packet/graph/minutes.svg") for problem in found)


def test_two_different_graphs_under_one_id_are_refused(run_folder: Path) -> None:
    links = report.links_of(_inputs(run_folder), PREDICTORS)
    minutes, sites = _charts()
    report.add_figure(minutes, links)
    report.add_figure(minutes, links)
    clash = dataclasses.replace(sites, artifact=dataclasses.replace(sites.artifact,
                                                                    id="graph:minutes"))
    with pytest.raises(ValueError, match="graph:minutes"):
        report.add_figure(clash, links)


def test_a_citation_with_no_artifact_in_the_results_is_found(run_folder: Path) -> None:
    links = report.links_of(_inputs(run_folder), PREDICTORS)
    chips = report.citation_chips(["table:not-made"], links)
    assert "table:not-made" in chips
    assert report_checks.unresolved_citations_in(chips, run_folder) != []


def test_a_number_with_no_n_is_found(report_text: str) -> None:
    planted = report_text.replace('<span class="n">n = 820</span>', "", 1)
    assert planted != report_text
    assert report_checks.numbers_without_n_in(report_text) == []
    assert report_checks.numbers_without_n_in(planted) != []


def test_a_banned_word_is_found_but_a_data_name_holding_one_is_not(report_text: str) -> None:
    assert AVERAGE_WAIT in report_text
    assert report_checks.banned_wording_in(report_text, is_effects=False) == []
    planted = report_text.replace("Deliveries at the south site take longer",
                                  "Deliveries at the south site take significantly longer")
    # Found twice: the claim opens the page and is repeated in its Target's section.
    assert report_checks.banned_wording_in(planted, is_effects=False) == ["significantly"] * 2


def test_causal_words_are_found_outside_the_conditional_only_in_effects() -> None:
    sentence = "Staffing drives delivery time."
    text = page.page("t", f"<p>{sentence}</p><p>If the drawn graph is right and complete, "
                          "staffing drives delivery time.</p>", [], [])
    assert report_checks.banned_wording_in(text, is_effects=True) == ["drives"]


def test_a_bar_off_zero_is_found(report_text: str) -> None:
    bar = re.search(r'<rect class="bar" x="([\d.]+)" y="([\d.]+)"', report_text)
    planted = report_text.replace(bar.group(), bar.group().replace(
        f'y="{bar.group(2)}"', f'y="{float(bar.group(2)) - 10:g}"'), 1)
    assert report_checks.bars_off_zero_in(report_text) == []
    assert report_checks.bars_off_zero_in(planted) != []


def test_a_stretched_bar_is_found(report_text: str) -> None:
    """The bar keeps its foot on the zero line but is drawn 10% taller than its count."""
    bar = re.search(r'<rect class="bar" x="[\d.]+" y="([\d.]+)" width="[\d.]+" '
                    r'height="([\d.]+)"', report_text)
    y, height = float(bar.group(1)), float(bar.group(2))
    stretched = bar.group().replace(f'y="{bar.group(1)}"', f'y="{y - height * 0.1:g}"').replace(
        f'height="{bar.group(2)}"', f'height="{height * 1.1:g}"')
    planted = report_text.replace(bar.group(), stretched, 1)
    assert report_checks.stretched_bars_in(report_text) == []
    assert report_checks.bars_off_zero_in(planted) == []
    assert report_checks.stretched_bars_in(planted) != []


def test_a_sideways_bar_off_zero_is_found(report_text: str) -> None:
    bar = re.search(r'<rect class="bar" x="([\d.]+)" y="[\d.]+" width="[\d.]+" '
                    r'height="14"', report_text)
    planted = report_text.replace(bar.group(), bar.group().replace(
        f'x="{bar.group(1)}"', f'x="{float(bar.group(1)) + 5:g}"'), 1)
    assert report_checks.bars_off_zero_in(planted) != []


def test_an_area_off_zero_is_found() -> None:
    svg = ('<svg class="chart"><line class="baseline" x1="0" y1="100" x2="200" y2="100"/>'
           '<path class="area" d="M0 100 L100 40 L200 100 Z"/></svg>')
    lifted = svg.replace('d="M0 100 L100 40 L200 100 Z"', 'd="M0 90 L100 40 L200 90 Z"')
    assert report_checks.bars_off_zero_in(svg) == []
    assert report_checks.bars_off_zero_in(lifted) != []


def test_a_missing_guide_link_is_found(report_text: str) -> None:
    assert report_checks.methods_without_guide_links_in(report_text) == []
    unlinked = report_text.replace(
        '<td class="method"><a href="library.html#guide-spearman-rho">',
        '<td class="method"><a href="#guide-no-such-entry">', 1)
    assert unlinked != report_text
    assert report_checks.methods_without_guide_links_in(unlinked) != []


def test_a_method_the_guide_lacks_shows_unlinked_and_is_found(run_folder: Path) -> None:
    claim = Claim(text="A claim.", n=10, primary=False, citations=[], guide_entries=[])
    shown = report.claim_html(claim, report.links_of(_inputs(run_folder), PREDICTORS))
    assert report_checks.methods_without_guide_links_in(shown) != []


def test_a_predictor_with_no_lineage_link_is_found(report_text: str) -> None:
    assert report_checks.predictors_without_lineage_links_in(report_text) == []
    anchor = report.lineage_anchor_of("site")
    planted = report_text.replace(f'id="{anchor}"', 'id="somewhere-else"')
    assert planted != report_text
    assert report_checks.predictors_without_lineage_links_in(planted) != []


def test_problems_in_report_runs_every_check(run_folder: Path, report_text: str) -> None:
    report_file = report_checks.report_path(run_folder)
    topic = report_checks.topic_path(run_folder, "eda")
    planted = topic.read_text(encoding="utf-8").replace(
        "Deliveries at the south site take longer",
        "Deliveries at the south site take significantly longer")
    topic.write_text(planted, encoding="utf-8")
    assert report_checks.problems_in_report(report_file, is_effects=False) != []


def test_problems_in_report_switches_through_every_view(run_folder: Path,
                                                        report_text: str) -> None:
    """D18's cross-check and D14's criterion 6 join the shared check: a chip only Evidence
    shows, and a long opening only Brief shows, are each found."""
    report_file = report_checks.report_path(run_folder)
    topic = report_checks.topic_path(run_folder, "eda")
    written = topic.read_text(encoding="utf-8")
    key = re.findall(r'<a class="cite"[^>]*data-artifact="([^"]+)"', written)[0]
    hidden = re.sub(rf'<a (class="cite"[^>]*data-artifact="{re.escape(key)}")',
                    r'<a data-show="evidence" \1', written)
    topic.write_text(hidden, encoding="utf-8")
    problems = report_checks.problems_in_report(report_file, is_effects=False)
    assert any("brief" in problem.lower() and key in problem for problem in problems)
    long_opening = written.replace(
        "</h1>", "</h1><p data-show=\"brief\">" + " ".join(["word"] * 120) + "</p>", 1)
    topic.write_text(long_opening, encoding="utf-8")
    problems = report_checks.problems_in_report(report_file, is_effects=False)
    assert any("brief" in problem.lower() and "words" in problem for problem in problems)


# --- What the shell shows ---------------------------------------------------------------


def test_the_claims_open_the_page_each_with_its_badge_n_chips_and_guide_links(
        report_text: str) -> None:
    summary = _section_of(report_text, "relationships")
    assert summary.count('class="claim ') == 3
    assert "Primary" in summary and "Exploratory" in summary
    assert '<span class="n">n = 820</span>' in summary
    assert 'class="cite"' in summary and 'href="library.html#guide-hedges-g"' in summary
    assert "Which sites take longer to deliver?" in report_text


def test_a_claim_gives_its_effect_in_units_first_then_standardized(run_folder: Path) -> None:
    links = report.links_of(_inputs(run_folder), PREDICTORS)
    shown = report.claim_html(_claims()[0], links)
    plain = html.unescape(re.sub(r"<[^>]+>", "", shown))
    assert plain.index("1.8 minutes") < plain.index("Hedges' g 0.24")
    assert "95% interval 0.9 to 2.7" in plain
    assert "the two groups vary alike (did not hold)" in plain
    assert "each group has 30 rows or more (held)" in plain


def test_a_claim_whose_assumptions_failed_is_shown_greyed_with_its_reason(
        report_text: str) -> None:
    summary = _section_of(report_text, "relationships")
    greyed = re.search(r'<div class="claim greyed[^"]*".*?</div>', summary, re.DOTALL)
    assert greyed is not None
    assert "don&#x27;t overlap enough for the rank test to be read" in greyed.group()


def test_each_claim_is_repeated_in_its_targets_section(report_text: str) -> None:
    target = _section_of(report_text, "distributions")
    assert target.count('class="claim ') == 3


def test_the_targets_have_an_index(run_folder: Path) -> None:
    sections = report.target_sections([("minutes", "<p>a</p>"), ("cost", "<p>b</p>")])
    assert all(isinstance(section, Section) for section in sections)
    assert [section.key for section in sections] == [
        "targets", report.target_anchor_of("minutes"), report.target_anchor_of("cost")]
    assert [section.label for section in sections[1:]] == ["Target: minutes", "Target: cost"]
    assert f'href="#{report.target_anchor_of("cost")}"' in sections[0].finding
    assert sections[2].finding == "<p>b</p>"


def test_one_plan_opens_every_workflow_s_report_with_its_scope(run_folder: Path) -> None:
    inputs = _inputs(run_folder)
    links = report.links_of(inputs, PREDICTORS)
    scope = "Explore reads the Training rows alone."
    notices = "<p>Two graphs were not drawn.</p>"
    plan = report.plan_of(inputs, links, scope, notices, method_entries=METHOD_ENTRIES,
                          data_names=["north"])
    assert isinstance(plan, report.ReportPlan)
    assert plan.context == f"<p>{scope}</p>"
    assert plan.qualifications == (scope,)
    assert plan.opening == f"<p>{scope}</p>{report.topic_notices(inputs, links)}{notices}"
    assert plan.links is links
    assert plan.method_entries == METHOD_ENTRIES
    assert plan.data_names == ["north"]


def test_a_report_plan_holds_no_failed_topics_no_workflow_sets() -> None:
    assert "failed" not in {field.name for field in dataclasses.fields(report.ReportPlan)}


def test_the_evidence_library_s_html_is_written_beside_the_library_not_in_report() -> None:
    for name in ("_ledger_html", "_lineage_html", "_methods_html", "_run_summary_html",
                 "_what_it_read_html"):
        assert not hasattr(report, name), name


WORKFLOW_REPORTS = ("report_describe", "report_effects", "report_experiment", "report_explore",
                    "report_forecast", "report_periods", "report_prepare")


# The helpers a Workflow's Report module wrote for itself before report-consolidation 02
# folded each into one in `report`: the section, and the run's Lineage in its forms.
FOLDED_INTO_REPORT = {
    "report_describe": ("_section", "_lineage_of"), "report_effects": ("_section",),
    "report_explore": ("_section", "_lineage_of"), "report_forecast": ("_lineage_of",),
    "report_periods": ("_run_lineage_of",), "report_prepare": ("_run_lineage_of",)}


def _workflow_source(name: str) -> str:
    return (Path(report.__file__).parent / f"{name}.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", WORKFLOW_REPORTS)
def test_a_workflow_s_report_takes_its_shared_jobs_from_report(name: str) -> None:
    """A section, the run's Lineage, the earlier results without the runner's record and the
    names the Decisions' reasons give are each written once, in `report`."""
    source = _workflow_source(name)
    defined = set(re.findall(r"^def (\w+)\(", source, flags=re.MULTILINE))
    assert defined.isdisjoint(FOLDED_INTO_REPORT.get(name, ())), name
    assert "RUN_RECORD" not in source, name
    assert 'decision["reason"]' not in source, name


def test_how_this_was_computed_and_each_lineage_are_collapsed(report_text: str) -> None:
    assert '<details class="collapsed"><summary>How this was computed</summary>' in report_text
    lineage = _section_of(report_text, "lineage")
    for predictor in PREDICTORS:
        anchor = report.lineage_anchor_of(predictor)
        assert re.search(rf'<details class="collapsed"><summary>[^<]*</summary>'
                         rf'<div id="{re.escape(anchor)}">', lineage)
    assert "No step is recorded as changing it" in lineage


def test_a_model_on_a_mix_says_which_predictors_are_transformed_and_why(
        report_text: str) -> None:
    mix = re.search(r'<div class="model-predictors">.*?</div>', report_text, re.DOTALL).group()
    assert "transformed" in mix and "left as it was" in mix
    assert "its log is close to symmetric" in mix
    assert "the team reads the raw minutes" in mix
    assert mix.count('class="predictor"') == 3


def test_a_column_prepare_transformed_is_listed_as_transformed(run_folder: Path) -> None:
    # 0.2 ticket 19 Q1: the transformed column's Lineage entry, as prepare's runner writes it,
    # comes from the export step, which made the column from the transform's Proposal.
    proposal = Proposal(id="transform:distance_km", step="transform_proposals",
                        columns=["distance_km"], change={"transform": "box_cox", "lambda": 0.0},
                        evidence="distance_km is skewed.",
                        artifact_ids=["table:power-transforms"])
    columns = {"distance_km": pd.Series([1.0, 2.0, 8.0])}
    made = suite_transforms.transform_row("box_cox").function(
        columns, proposal, proposal.change, "table:power-transforms")
    decision = Decision(proposal_id=proposal.id, answer="accept", reason="", date="2026-12-05")
    entry = lineage.lineage_entry_of(made.change_record,
                                     steps_prepare.clean_dataset_export.__name__, decision)
    links = report.links_of(_inputs(run_folder), [entry.column])
    listed = report.model_predictors_html([entry.column], [entry], links)
    assert f"{report.predictor_link(entry.column)} (transformed)" in listed
    assert "no transform was offered" not in listed


def test_a_transform_proposal_is_named_as_the_report_reads_it() -> None:
    skewed = pd.Series(np.random.default_rng(3).lognormal(0, 1, 500))
    table = suite_transforms.power_transform_table({"distance_km": skewed}, ["distance_km"], 3,
                                                   level=0.95)
    proposals = suite_transforms.power_transform_proposals(table, "table:power-transforms",
                                                         level=0.95)
    assert proposals[0].id.startswith(report.TRANSFORM_PROPOSAL_PREFIX)


def test_each_proposal_shows_inline_with_its_id_evidence_and_decision(report_text: str
                                                                     ) -> None:
    accepted = re.search(_proposal_pattern("transform:distance_km"), report_text,
                         re.DOTALL).group()
    assert "distance_km is skewed" in accepted and "Accepted" in accepted
    assert 'class="cite"' in accepted
    rejected = re.search(_proposal_pattern("transform:Average_wait"), report_text,
                         re.DOTALL).group()
    assert "Rejected" in rejected and "the team reads the raw minutes" in rejected
    bulk = re.search(_proposal_pattern("type:site"), report_text, re.DOTALL).group()
    assert "in bulk, by run.accept_all()" in bulk


def _proposal_pattern(proposal_id: str, kind: str = "proposal") -> str:
    """The pattern of the Proposal `proposal_id`'s block, of class `kind`."""
    anchor = re.escape(report.proposal_anchor_of(proposal_id))
    return rf'<div class="{kind}" id="{anchor}">.*?</div>'


def test_an_open_proposal_is_flagged_and_read_only(report_text: str) -> None:
    open_one = re.search(_proposal_pattern("drop:site_code", "proposal open"), report_text,
                         re.DOTALL).group()
    assert "Open" in open_one
    assert page.escaped_text('run.decide("drop:site_code"') in open_one
    assert "<input" not in report_text and "<button" not in report_text
    assert "site_code repeats site." in open_one


def test_the_summary_counts_the_open_proposals(report_text: str) -> None:
    summary = report_text.split("</html>")[0]
    assert wording.count_of(1, "Proposal") + " still open" in summary
    assert 'href="library.html#inputs"' in summary


def test_the_summary_flags_a_confirmation_part_opened_more_than_once(report_text: str
                                                                     ) -> None:
    summary = report_text.split("</html>")[0]
    assert "opened more than once" in summary and 'href="library.html#inputs"' in summary


def test_the_opening_shows_atop_the_summary_before_its_claims(run_folder: Path) -> None:
    text = _report_text(run_folder, opening='<p id="a-timeline">The timeline.</p>')
    summary = text
    assert summary.index('id="a-timeline"') < summary.index('class="claim ')


def test_always_shown_rows_dropped_decisions_samples_openings_and_versions(
        report_text: str) -> None:
    shown = _section_of(report_text, "inputs")
    assert "clean-orders-3" in shown
    assert "orders-1.py" in shown and "1,250" in shown and "1,200" in shown
    assert "Split buffers" in shown and "days beside a held-out week" in shown
    for proposal_id in _decisions():
        assert proposal_id in shown
    assert "1 Decision was accepted in bulk" in shown
    assert wording.sample_size_text(_inputs_sample()) in shown
    assert "opened 2 times" in shown and 'class="notice"' in shown
    versions = _section_of(report_text, "run-summary")
    for library in ("Python", "numpy", "pandas", "scipy", "statsmodels", "scikit-learn"):
        assert library in versions
    assert paths.toolbox_version() in versions
    assert '<td class="num">12</td>' in versions and '<td class="num">310</td>' in versions


def test_the_run_summary_shows_every_line_collapsed_never_trimmed(report_text: str) -> None:
    summary = _section_of(report_text, "run-summary")
    assert "<h2>Run summary</h2>" in summary
    opened = re.search(r'<details class="collapsed"><summary>Open the 2 lines of the Run '
                       r"summary</summary>(.*?)</details>", summary, re.DOTALL)
    assert opened is not None
    table = opened.group(1)
    assert table.count("<tr>") == 3
    # Each line: its step, piece and sitting, its times in UTC, its seconds and memory peak,
    # its rows by columns, its stated cost and its count of work in words.
    for shown in ("Distributions", "minutes", "sitting 1", "sitting 2",
                  "2026-12-05T14:03:22Z", "2026-12-06T09:00:12Z", "1.2", "40.5",
                  "196,400 × 12", "O(n·c), n = 196,400, c = 12", "2.4 billion",
                  "no Clean dataset read", "not known: n_tr, q", "not counted"):
        assert html.escape(shown, quote=False) in table, shown
    assert "table:run-summary" in summary and "run-summary.csv" in summary
    assert "in 2 sittings" in summary
    # Each size a stated cost names is said in words, once, after the table.
    after = summary.split("</details>", 1)[1]
    for name in ("n", "c", "n_tr", "q"):
        assert f"<li><code>{name}</code>: " in after, name
    assert after.count("<li><code>n</code>: ") == 1
    assert "rows of the dataset read" in after


def _search_cost(budget_minutes: float) -> ArtifactData:
    """The search's cost beside what it bought, for one Target's search of three stages and
    three rungs that took 241 seconds, at `budget_minutes`."""
    lines = run_summary.search_rows_of(
        target="minutes", sitting=1,
        start=datetime.datetime(2026, 12, 5, 14, tzinfo=datetime.UTC),
        stage_seconds={"missing_values": 4.0, "interactions": 30.0, "predictors": 12.0},
        rung_seconds=[60.0, 45.0, 90.0], memory_peak_mib=64.0, sizes={})
    return run_summary.search_cost_artifact(lines, budget_minutes=budget_minutes, fits=48,
                                            plain_score=0.42, best_score=0.31)


def test_the_run_summary_shows_what_the_search_cost_beside_what_it_bought(
        run_folder: Path) -> None:
    cost = _search_cost(10)
    text = _report_text(run_folder, record_artifacts=(cost,))
    summary = _section_of(text, "run-summary")
    assert page.escaped_text(cost.caption) in summary
    for piece in cost.data["piece"]:
        assert page.escaped_text(piece) in summary, piece
    assert 'class="notice' not in summary


def test_a_search_past_its_budget_warns_in_the_run_summary(run_folder: Path) -> None:
    cost = _search_cost(2)
    text = _report_text(run_folder, record_artifacts=(cost,))
    summary = _section_of(text, "run-summary")
    warning = search.past_budget_warning(2, 241.0)
    assert warning is not None
    notice = re.search(r'<p class="notice[^"]*">(.*?)</p>', summary, re.DOTALL)
    assert notice is not None and page.escaped_text(warning) in notice.group(1)
    assert warning in report_checks.rendered_inventory(text).warnings


def test_a_run_with_no_search_shows_no_search_cost(report_text: str) -> None:
    summary = _section_of(report_text, "run-summary")
    assert run_summary.SEARCH_COST_ID not in summary


def _inputs_sample() -> Sample:
    return Sample(rows=np.arange(5), population=50_000, size=2_000,
                  method="simple random sample of rows, without replacement", seed=7)


def test_the_test_ledger_lists_every_test_shown_or_not_with_warn_reasons(
        report_text: str) -> None:
    ledger = _section_of(report_text, "tests-1")
    assert ledger.count('class="ledger-row') == 3
    assert "the levels are real sites" in ledger
    for entry in ("holm", "benjamini-hochberg"):
        assert f'href="library.html#guide-{entry}"' in ledger
    assert "Not shown" in ledger and "not left out for its p-value" in ledger


def claim_blocks_of(root: report_checks.Element, text: str) -> list[report_checks.Element]:
    """Find each rendered copy of a claim by its text, ignoring its badge."""
    return [
        block for block in report_checks.elements_of(root) if "claim" in block.classes()
        and any("claim-text" in element.classes() and text in report_checks.text_of(element)
                for element in report_checks.elements_of(block))
    ]


def assert_claim_ledger_row(root: report_checks.Element, block: report_checks.Element,
                            entry: LedgerEntry) -> None:
    """A claim's link opens its own Test ledger row, and both show that row's p-values."""
    links = {element.attributes["href"].partition("#")[2]
             for element in report_checks.elements_of(block)
             if element.tag == "a" and "#" in element.attributes.get("href", "")}
    (row,) = [element for element in report_checks.elements_of(root)
              if "ledger-row" in element.classes() and element.attributes.get("id") in links]
    cells = [report_checks.text_of(cell) for cell in report_checks.elements_of(row)
             if cell.tag == "td"]
    assert entry.method in cells[1]
    assert entry.p_value is not None
    assert cells[5] == p_value_text(entry.p_value, label=False)
    shown = report_checks.text_of(block)
    assert p_value_text(entry.p_value) in shown
    if entry.adjusted_p_value is not None:
        adjusted = p_value_text(entry.adjusted_p_value, label=False)
        assert cells[6] == adjusted
        assert f"{p_value_text(entry.p_value)}, {adjusted} after " in shown


def test_a_quoted_mention_in_a_guide_entry_passes_the_banned_check(tmp_path: Path,
                                                                    run_folder: Path) -> None:
    """The entry that says why "no significant difference" isn't written quotes it; the
    quote is a mention, not the Report's own wording."""
    entries = {**METHOD_ENTRIES, "Welch's t-test": "why-no-significant"}
    inputs = _inputs(run_folder)
    links = report.links_of(inputs, PREDICTORS)
    text = _publish(inputs, links, method_entries=entries)
    assert entries_of(["why-no-significant"])[0] in text
    assert report_checks.banned_wording_in(text, is_effects=False) == []


def test_a_raw_beside_transformed_figure_passes_every_check(run_folder: Path) -> None:
    rng = np.random.default_rng(5)
    raw = rng.gamma(2.0, 3.0, 600)
    chart = charts.raw_and_transformed_chart(raw, np.log(raw), "minutes", "log_minutes",
                                             "the log", "graph:minutes-raw-and-log",
                                             drawn_for=DRAWN_FOR)
    shown = report.add_figure(chart, report.links_of(_inputs(run_folder), PREDICTORS))
    assert shown.count('class="baseline"') == 2
    assert report_checks.bars_off_zero_in(shown) == []
    assert report_checks.stretched_bars_in(shown) == []
    assert report_checks.numbers_without_n_in(shown) == []


def test_a_graph_s_source_line_names_the_run_folder_the_runner_hands_the_report() -> None:
    named = StepInputs(run_file={report.RUN_FOLDER_SECTION: "run-explore-orders-2"})
    assert report.run_name_of(named) == "run-explore-orders-2"
    # Until the runner hands its folder's name over, a Source line says "this run".
    assert report.run_name_of(StepInputs()) == "this run"


def test_a_graph_drawn_from_an_artifact_names_the_step_that_made_it(run_folder: Path) -> None:
    inputs = _inputs(run_folder)
    links = report.links_of(inputs, PREDICTORS)
    step, result = next((name, result) for name, result in inputs.earlier.items()
                        if result.artifacts)
    drawn = report.drawn_from(links, result.artifacts[0].id)
    assert drawn.made_by == step and drawn.run == links.run
    with pytest.raises(ValueError, match="No step made"):
        report.drawn_from(links, "table:made-by-no-step")


def test_a_numpy_number_in_a_table_is_written_as_a_number() -> None:
    table = page.data_table(pd.DataFrame({"rows": np.array([1_204], dtype=np.int64),
                                          "share": np.array([0.25], dtype=np.float32)}))
    assert '<td class="num">1,204</td>' in table and '<td class="num">0.25</td>' in table


def test_the_methods_appendix_is_collapsed_and_holds_each_entry_used(report_text: str
                                                                   ) -> None:
    methods = report_text.split('<section id="methods">', 1)[1].split("</article>", 1)[0]
    assert '<details class="collapsed">' in methods
    used = set(re.findall(r'href="(?:library.html)?#guide-([a-z0-9-]+)"', report_text))
    held = set(re.findall(r'<section id="guide-([a-z0-9-]+)">', methods))
    assert used == held
    assert entries_of(["holm"])[0] in methods


def test_a_calendar_effect_is_named_plainly() -> None:
    sentence = report.calendar_effect_sentence("the weeks of 23 and 30 December 2024",
                                               "minutes ran 40% above the rest of the year")
    assert sentence.startswith("Not explained by the data: the weeks of 23 and 30 December")
    assert "is yours to judge" in sentence
    assert wording.banned_phrases_in(sentence, is_effects=False,
                                     inside_conditional=False) == []


def test_overview_links_to_the_run_inputs(report_text: str) -> None:
    assert 'href="library.html#inputs"' in report_text.split("</html>")[0]
    assert "clean-orders-3" in _section_of(report_text, "inputs")


def test_each_css_piece_is_written_once(run_folder: Path) -> None:
    inputs = _inputs(run_folder)
    _publish(inputs, report.links_of(inputs, PREDICTORS),
             css=[*charts.CSS, *charts.CSS, page.CAUSAL_GRAPH_CSS])
    text = report_checks.topic_path(run_folder, "eda").read_text(encoding="utf-8")
    for piece in [*charts.CSS, page.CAUSAL_GRAPH_CSS]:
        assert text.count(piece) == 1


def test_a_topic_over_the_warning_size_keeps_its_evidence(run_folder: Path) -> None:
    inputs = _inputs(run_folder)
    inputs.run_file["report"].update(preferred_page_mib=1, warning_page_mib=2)
    body = "<p>" + "Orders " * 310_000 + "Final order</p>"
    _publish(inputs, report.links_of(inputs, PREDICTORS), body=body)
    topic = report_checks.topic_path(run_folder, "eda").read_text(encoding="utf-8")
    assert "Final order" in topic and "exceeds 2 MiB and may open slowly" in topic
    assert "may open slowly" not in (run_folder / "overview.html").read_text(encoding="utf-8")


def test_hostile_text_is_escaped_everywhere(run_folder: Path) -> None:
    text = _report_text(run_folder, title=HOSTILE,
                        extra_body=page.escaped_text(HOSTILE))
    assert HOSTILE not in text
    assert page.escaped_text(HOSTILE) in text
    text = report_checks.topic_path(run_folder, "eda").read_text(encoding="utf-8")
    assert len(re.findall(r"<script\b", text)) == 2
    assert page.problems_in_page(text) == []


def test_a_name_with_any_characters_gets_an_anchor_of_its_own() -> None:
    anchors = {report.lineage_anchor_of(name) for name in
               ["a b", "a_b", "a-b", "a.b", "a/b", 'a"b', "A b"]}
    assert len(anchors) == 7
    assert all(re.fullmatch(r"lineage-[A-Za-z0-9_-]+", anchor) for anchor in anchors)


# --- Build 44's wording fixes ---------------------------------------------------------------


def test_a_run_with_no_claim_says_so_once_without_the_badges_paragraph(
        run_folder: Path) -> None:
    inputs = _inputs(run_folder)
    inputs.earlier["models"] = dataclasses.replace(inputs.earlier["models"], claims=[])
    links = report.links_of(inputs, PREDICTORS)
    text = _publish(inputs, links)
    summary = _section_of(text, "relationships")
    assert summary.count("makes no claim") == 1
    assert "badge primary" not in summary


def test_a_claim_checked_on_confirmation_has_its_own_badge_never_primary(
        run_folder: Path) -> None:
    inputs = _inputs(run_folder)
    links = report.links_of(inputs, PREDICTORS)
    checked = Claim(text="On the Confirmation part, ols predicts minutes.", n=40,
                    primary=False, checked_on_confirmation=True,
                    citations=["table:minutes-by-site"])
    shown = report.claim_html(checked, links)
    assert '<span class="badge checked">Checked on Confirmation</span>' in shown
    assert "badge primary" not in shown and "badge exploratory" not in shown
    summary = _section_of(_report_text(run_folder), "relationships")
    assert "Checked on Confirmation" not in summary
    inputs.earlier["models"].claims.append(checked)
    text = _publish(inputs, links)
    summary = _section_of(text, "relationships")
    assert 'class="badge checked"' in summary and checked.text in summary


def test_a_proposal_no_longer_made_shows_its_evidence_and_says_why_beside_its_decision(
        run_folder: Path) -> None:
    inputs = _inputs(run_folder)
    links = report.links_of(inputs, PREDICTORS)
    (rejected,) = [proposal for proposal in _proposals()
                   if proposal.id == "transform:Average_wait"]
    kept = dataclasses.replace(rejected, no_longer_made=True)
    shown = report.proposal_html(kept, report.decision_of(kept.id, inputs), links)
    assert page.escaped_text(rejected.evidence) in shown
    assert report.NO_LONGER_MADE in shown
    assert ("Its Decision stands until you change it, such as with <code>run.decide("
            "&quot;transform:Average_wait&quot;, &quot;reject&quot;") in shown
    assert report.NO_LONGER_MADE not in report.proposal_html(
        rejected, report.decision_of(rejected.id, inputs), links)


def test_a_reason_ending_in_a_period_ends_in_one(run_folder: Path) -> None:
    inputs = _inputs(run_folder)
    inputs.run_file["decisions"]["transform:Average_wait"]["reason"] = "Raw minutes are read."
    links = report.links_of(inputs, PREDICTORS)
    (rejected,) = [proposal for proposal in _proposals()
                   if proposal.id == "transform:Average_wait"]
    shown = report.proposal_html(rejected, report.decision_of(rejected.id, inputs), links)
    assert "The reason given: Raw minutes are read.</p>" in shown
    greyed = Claim(text="Minutes differ by site.", n=10, primary=False, citations=[],
                   greyed_reason="the groups don't overlap.")
    assert "overlap.." not in report.claim_html(greyed, links)


def test_the_lineage_section_is_headed_by_what_it_lists(run_folder: Path) -> None:
    inputs = _inputs(run_folder)
    links = report.links_of(inputs, PREDICTORS)
    text = _publish(inputs, links)
    lineage = _section_of(text, "lineage")
    assert "Where each column came from" in lineage
    assert "log_distance_km" in lineage


@pytest.mark.parametrize(("confidence", "sentence"), [
    (0.95, "Every interval here is a 95% interval. Hypothesis tests are judged at 5%."),
    (0.99, "Every interval here is a 99% interval. Hypothesis tests are judged at 1%."),
])
def test_the_summary_states_the_run_s_level_once(run_folder: Path, confidence: float,
                                                 sentence: str) -> None:
    text = _report_text(run_folder, confidence=confidence)
    plain = html.unescape(re.sub(r"<[^>]+>", "", text))
    assert plain.count(sentence) == 1
    summary = html.unescape(re.sub(r"<[^>]+>", "", text.split("</html>")[0]))
    assert sentence in summary


def test_a_report_at_99_writes_no_95_anywhere(run_folder: Path) -> None:
    # Its Methods appendix copies Statistics guide entries, whose worked examples keep their
    # own "95%"; every sentence of the Report's own is read.
    text = _report_text(run_folder, confidence=0.99)
    plain = " ".join(report_checks.text_outside_methods_of(text).split())
    assert "95%" not in plain
    assert "99% interval 0.9 to 2.7" in plain
    assert "Estimate (99% interval)" in plain


# --- A one-sided result, as a declared direction gives it -------------------------------------


@pytest.mark.parametrize(("interval", "bound"), [((0.9, float("inf")), "lower bound"),
                                                 ((float("-inf"), 2.7), "upper bound")])
def test_a_one_sided_claim_s_numbers_give_its_bound_never_an_endless_end(
        run_folder: Path, interval: tuple[float, float], bound: str) -> None:
    claim = dataclasses.replace(_claims()[0], interval=interval)
    shown = report.claim_html(claim, report.links_of(_inputs(run_folder), PREDICTORS))
    numbers = re.search(r'<p class="claim-numbers">(.*?)</p>', shown).group(1)
    assert f"95% {bound}" in numbers
    for end in ("inf", "endless"):
        assert not re.search(rf"\b{end}\b", numbers), (end, numbers)


@pytest.mark.parametrize(("interval", "direction"),
                         [((0.9, float("inf")), "greater"), ((float("-inf"), 2.7), "less")])
def test_the_test_ledger_names_a_one_sided_test_s_direction(
        run_folder: Path, interval: tuple[float, float], direction: str) -> None:
    inputs = _inputs(run_folder)
    one_sided = LedgerEntry(method="Welch's t-test", family="declared", shown=True,
                            target="minutes", columns=["site"], n=820, estimate=1.8,
                            interval=interval, p_value=0.0002, adjusted_p_value=0.0004)
    inputs.earlier["models"] = StepResult(claims=_claims(), ledger_entries=[one_sided])
    text = _publish(inputs, report.links_of(inputs, PREDICTORS))
    row = re.search(r'<tr id="ledger-1" class="ledger-row numbers">(.*?)</tr>',
                    _section_of(text, "tests-1"), re.DOTALL).group(1)
    assert "one-sided" in row and direction in row, row
    for end in ("inf", "endless"):
        assert not re.search(rf"\b{end}\b", row), (end, row)


# --- Compared with an earlier run ------------------------------------------------------------


def _page_comparing_with(run_folder: Path, compare_with: str | None) -> str:
    """The shell's page, with no section of its own, for a run whose Run file's `compare_with`
    is `compare_with`."""
    inputs = _inputs(run_folder)
    inputs.run_file["compare_with"] = compare_with
    inputs.run_file[report.RUN_FOLDER_SECTION] = run_folder.name
    links = report.links_of(inputs, PREDICTORS)
    return _publish(inputs, links)


def test_a_run_file_comparing_with_none_adds_no_compared_with_section(run_folder: Path
                                                                      ) -> None:
    text = _page_comparing_with(run_folder, None)
    assert 'id="compared-with"' not in text
    assert "Compared with" not in text


def test_a_run_file_comparing_with_a_run_the_study_lacks_is_refused(run_folder: Path) -> None:
    with pytest.raises(Refused, match="run-explore-orders-1"):
        _page_comparing_with(run_folder, "run-explore-orders-1")


# --- Graphs you asked for --------------------------------------------------------------------

# The Clean dataset the example run read, written into its Study for the requests to read.
CLEAN = "clean-orders-3"
# Each row's part of the Split, in a repeating pattern: half Training, a quarter each of
# Validation and Confirmation.
PART_PATTERN = ["training", "training", "validation", "confirmation"]


def write_orders_clean_dataset(study: Path, rows: int, *, measures: int = 0,
                               name: str = CLEAN) -> Path:
    """`rows` synthetic orders as a Clean dataset `name` in `study`: `row_id`, kept from a
    column cache; the measures `minutes` and `distance_km`, none missing; the categories `site`
    (3 levels) and `channel` (2); `measures` more measures `m00`, `m01`, ...; and the Split's
    part, in the repeating PART_PATTERN."""
    study.mkdir(parents=True, exist_ok=True)
    cache.write_column_cache([pd.DataFrame({"row_id": np.arange(rows).astype(str)})],
                             {"row_id": {"type": "numeric"}}, study / "cache-orders")
    generator = np.random.default_rng(11)
    columns = {
        "minutes": pd.Series(generator.lognormal(3.0, 0.4, size=rows)),
        "distance_km": pd.Series(generator.gamma(4.0, 2.0, size=rows)),
        "site": pd.Series(pd.Categorical.from_codes(generator.integers(0, 3, size=rows),
                                                    ["north", "south", "east"])),
        "channel": pd.Series(pd.Categorical.from_codes(generator.integers(0, 2, size=rows),
                                                       ["web", "phone"])),
    }
    for number in range(measures):
        columns[f"m{number:02d}"] = pd.Series(generator.normal(50.0, 8.0, size=rows))
    part = pd.Series([PART_PATTERN[row % len(PART_PATTERN)] for row in range(rows)])
    run_file = study / "prepare-run.json"
    run_file.write_text('{"objective": "synthetic orders"}', encoding="utf-8")
    clean_dataset.write_clean_dataset(study / name, cache_folder=study / "cache-orders",
                                      cached_columns=["row_id"], new_columns=columns,
                                      part=part, lineage={}, profile={"rows": rows},
                                      run_file=run_file)
    return study / name


def graph_request(kind: str, y: str | None, x: str | None = None, *,
                  parts: list[str] | None = None, group: str | None = None,
                  table: str | None = None) -> dict[str, object]:
    """A Run file's `graphs` item."""
    return {"kind": kind, "y": y, "x": x, "group": group,
            "parts": parts or ["training", "validation"], "table": table}


def histograms(count: int) -> list[dict[str, object]]:
    """A histogram request of each of the measures m00 to m<count - 1>."""
    return [graph_request("histogram", f"m{number:02d}") for number in range(count)]


def histogram_ids(count: int) -> list[str]:
    """The Artifact ids of `histograms(count)`."""
    return [f"graph:histogram-m{number:02d}" for number in range(count)]


def graphs_inputs(run_folder: Path, graphs: list[dict[str, object]], *,
                  derived_sets: list[str] | None = None,
                  earlier: dict[str, StepResult] | None = None) -> StepInputs:
    """The example run's inputs, as a Report that reads `graphs` is handed them: its Run file
    with the Graph requests `graphs`, its folder's name and any `derived_sets` it read, and
    `earlier` results beside the example's."""
    inputs = _inputs(run_folder)
    inputs.run_file["graphs"] = graphs
    inputs.run_file[report.RUN_FOLDER_SECTION] = run_folder.name
    inputs.run_file["inputs"]["derived_sets"] = list(derived_sets or [])
    inputs.earlier.update(earlier or {})
    return inputs


@dataclasses.dataclass(frozen=True)
class PublishedGraphs:
    text: str
    charts: list[charts.Chart]


def graphs_page_of(inputs: StepInputs) -> PublishedGraphs:
    links = report.links_of(inputs, [])
    fixed = _fixed_figures()
    text = _publish(inputs, links, body=fixed)
    return PublishedGraphs(text=text, charts=list(links.drawn.values()))


def graphs_page(run_folder: Path, graphs: list[dict[str, object]], *, rows: int = 800,
                measures: int = 0, **given: object) -> PublishedGraphs:
    """The shell's page for a run whose Run file asks for `graphs`, over a synthetic Clean
    dataset of `rows` orders in its Study."""
    if not (run_folder.parent / CLEAN).is_dir():
        write_orders_clean_dataset(run_folder.parent, rows, measures=measures)
    return graphs_page_of(graphs_inputs(run_folder, graphs, **given))


def measure_report_costs(workloads: list[StepInputs], *, rows: int,
                         repeats: int) -> dict[str, scaling.ReportCost]:
    """Count requested figures, pages assembled and packet links checked, respectively."""
    graphs = []
    rendering = []
    verification = []
    for position, inputs in enumerate(workloads, start=1):
        run = inputs.study_folder / f"explore-cost-{position}"
        run.mkdir()
        inputs = dataclasses.replace(inputs, run_file={
            **inputs.run_file, report.RUN_FOLDER_SECTION: run.name})
        requests = len(inputs.run_file["graphs"])
        links = report.links_of(inputs, [])
        draw = partial(report.requested_graphs, inputs, links)
        pairs, _, _ = draw()
        graphs.append((requests, len(pairs), draw))
        gallery = graph_gallery(list(pairs), packet_folder=paths.PACKET_FOLDER,
                                notes={}, extra_topics={})
        render = partial(render_topic, TOPICS["eda"], context="Orders",
                         sections=gallery.sections["eda"])
        pages = render()
        rendering.append((requests, len(pages), render))
        written = graphs_page_of(inputs)
        folder = report_checks.publication_folder(run)
        verify = partial(report_checks.unresolved_citations_in, written.text, folder)
        elements = report_checks.elements_of(report_checks.tree_of(written.text))
        links_checked = sum(element.attributes.get("href", "").startswith(
            f"{paths.PACKET_FOLDER}/") for element in elements if element.tag == "a")
        verification.append((requests, links_checked, verify))
    for _, _, check in verification:
        assert not check()
    assembly = scaling.report_cost(rendering, rows, repeats)
    costs = {"graphs": scaling.report_cost(graphs, rows, repeats),
             "rendering": assembly,
             "verification": scaling.report_cost(verification, rows, repeats)}
    for component, cost in costs.items():
        print(component, cost, cost.observed_range)
    return costs


def test_report_costs_isolate_graphs_rendering_and_verification(run_folder: Path) -> None:
    write_orders_clean_dataset(run_folder.parent, rows=800, measures=4)
    workloads = [graphs_inputs(run_folder, histograms(n)) for n in (2, 4)]
    costs = measure_report_costs(workloads, rows=800, repeats=3)
    assert set(costs) == {"graphs", "rendering", "verification"}
    for component in costs.values():
        assert [(sample.rows, sample.requests) for sample in component.samples] == [
            (800, 2), (800, 4)]
        assert all(sample.operations > 0 and sample.peak_bytes > 0
                   for sample in component.samples)
        assert len(component.ratios) == 3
        assert component.observed_range == (min(component.ratios), max(component.ratios))
    assert [sample.operations for sample in costs["graphs"].samples] == [2, 4]


def charts_by_id(written: PublishedGraphs) -> dict[str, charts.Chart]:
    return {chart.artifact.id: chart for chart in written.charts}


def test_each_request_is_drawn_in_its_own_section_with_its_source_line(
        run_folder: Path) -> None:
    written = graphs_page(run_folder, [graph_request("box", "minutes", "site"),
                                       graph_request("histogram", "distance_km")])
    section = written.text
    assert 'href="gallery.html"' in section
    drawn = charts_by_id(written)
    for artifact_id in ("graph:box-minutes-by-site", "graph:histogram-distance_km"):
        chart = drawn[artifact_id]
        assert chart.artifact.svg in section
        assert page.escaped_text(chart.source_line) in section
        assert "drawn for your Graph request" in chart.source_line
        assert artifact_id in chart.source_line


def test_the_requests_are_drawn_in_the_order_written(run_folder: Path) -> None:
    ids = ["graph:histogram-distance_km", "graph:box-minutes-by-site"]
    section = graphs_page(run_folder, [
        graph_request("histogram", "distance_km"),
        graph_request("box", "minutes", "site")]).text
    assert section.index(f'id="eda-{ids[0]}"') < section.index(f'id="eda-{ids[1]}"')


@pytest.mark.parametrize(("parts", "artifact_id", "rows_drawn"), [
    (["training", "validation"], "graph:histogram-minutes", 600),
    (["training"], "graph:histogram-minutes-training", 400),
    (["validation"], "graph:histogram-minutes-validation", 200),
])
def test_a_request_draws_only_the_parts_it_names_never_the_confirmation_part(
        run_folder: Path, parts: list[str], artifact_id: str, rows_drawn: int) -> None:
    written = graphs_page(run_folder, [graph_request("histogram", "minutes", parts=parts)],
                          rows=800)
    assert f"drawn from {rows_drawn} rows" in charts_by_id(written)[artifact_id].source_line


def test_a_request_reads_only_the_columns_it_names(run_folder: Path,
                                                   monkeypatch: pytest.MonkeyPatch) -> None:
    write_orders_clean_dataset(run_folder.parent, 800, measures=3)
    opened: list[str] = []
    real_cached_column = clean_dataset.cached_column

    def counting(folder: Path, column: str) -> np.ndarray:
        opened.append(column)
        return real_cached_column(folder, column)

    monkeypatch.setattr(clean_dataset, "cached_column", counting)
    graphs_page(run_folder, [graph_request("box", "minutes", "site"),
                             graph_request("histogram", "m01", parts=["training"])])
    assert set(opened) <= {"minutes", "site", "m01", clean_dataset.PART_COLUMN}
    assert {"minutes", "site", "m01"} <= set(opened)


def test_a_request_draws_a_derived_set_s_column_beside_the_clean_dataset_s(
        run_folder: Path) -> None:
    clean_folder = write_orders_clean_dataset(run_folder.parent, 800)
    period = pd.Series(pd.Categorical.from_codes(np.arange(800) % 2, ["quiet", "busy"]))
    clean_dataset.write_derived_set(run_folder.parent / "periods-weekly-1", clean_folder,
                                    {"period": period}, lineage={"period": []})
    written = graphs_page(run_folder, [graph_request("box", "minutes", "period")],
                          derived_sets=["periods-weekly-1"])
    chart = charts_by_id(written)["graph:box-minutes-by-period"]
    assert chart.artifact.svg in written.text


def test_a_request_draws_from_a_data_packet_table_the_run_wrote(run_folder: Path) -> None:
    table = ArtifactData(id="table:calibration-late-ols", kind="table",
                         title="Calibration of ols for late", caption="Binned chances.",
                         n=3_000, data=calibration_table())
    written = graphs_page(run_folder, [graph_request(
        "calibration", "actual_share", "predicted_share", table="table:calibration-late-ols")],
        earlier={"models_scored": StepResult(artifacts=[table])})
    artifact_id = "graph:calibration-calibration-late-ols-actual_share-by-predicted_share"
    assert charts_by_id(written)[artifact_id].artifact.svg in written.text


def test_a_request_that_can_t_be_drawn_is_skipped_with_its_reason_and_the_rest_are_drawn(
        run_folder: Path) -> None:
    written = graphs_page(run_folder, [graph_request("histogram", "minutes", "site"),
                                       graph_request("box", "minutes", "site")])
    section = written.text
    assert charts_by_id(written)["graph:box-minutes-by-site"].artifact.svg in section
    assert "graph:histogram-minutes-by-site" not in charts_by_id(written)
    skipped = section.split(report.NOT_DRAWN_HEADING, 1)[1]
    assert "graph:histogram-minutes-by-site" in skipped
    assert "box" in skipped


def test_a_request_from_a_run_table_no_step_wrote_is_skipped_naming_the_run_s_tables(
        run_folder: Path) -> None:
    written = graphs_page(run_folder, [graph_request(
        "calibration", "actual_share", "predicted_share", table="table:calibration-late-ols")])
    skipped = written.text.split(report.NOT_DRAWN_HEADING, 1)[1]
    assert "table:calibration-late-ols" in skipped
    assert written.charts == [] or all(not chart.artifact.id.startswith("graph:calibration")
                                       for chart in written.charts)


def test_a_report_with_every_request_drawn_lists_none_as_not_drawn(run_folder: Path) -> None:
    written = graphs_page(run_folder, [graph_request("box", "minutes", "site")])
    assert report.NOT_DRAWN_HEADING not in written.text


def test_a_duplicate_request_is_drawn_once(run_folder: Path) -> None:
    written = graphs_page(run_folder, [
        graph_request("box", "minutes", "site"),
        graph_request("box", "minutes", "site", parts=["validation", "training"])])
    section = written.text
    assert [chart.artifact.id for chart in written.charts].count(
        "graph:box-minutes-by-site") == 1
    assert section.count('id="eda-graph:box-minutes-by-site"') == 1


def test_past_50_requests_the_first_50_are_drawn_and_the_rest_listed(run_folder: Path
                                                                      ) -> None:
    written = graphs_page(run_folder, histograms(52), rows=200, measures=52)
    section = written.text
    drawn = charts_by_id(written)
    for number in range(50):
        assert drawn[f"graph:histogram-m{number:02d}"].artifact.svg in section
    for number in (50, 51):
        artifact_id = f"graph:histogram-m{number:02d}"
        assert artifact_id not in drawn
        assert artifact_id in section


def test_graph_gallery_links_to_requests_across_page_breaks(run_folder: Path) -> None:
    write_orders_clean_dataset(run_folder.parent, 800, measures=20)
    inputs = graphs_inputs(run_folder, histograms(20))
    inputs.run_file["report"]["preferred_page_mib"] = 1
    _publish(inputs, report.links_of(inputs, []), body="<p>" + "Orders " * 149_000 + "</p>")
    gallery = report_checks.topic_path(run_folder, "gallery").read_text(encoding="utf-8")
    assert "eda-2.html#" in gallery
    for key in histogram_ids(20):
        assert f"#eda-{key}" in gallery
    assert report_checks.problems_in_report(report_checks.report_path(run_folder),
                                            is_effects=False) == []


def test_a_report_that_reads_no_requests_has_no_section_for_them(report_text: str) -> None:
    assert 'href="gallery.html"' not in report_text


def test_every_check_passes_on_a_report_with_requested_graphs(tmp_path: Path,
                                                             run_folder: Path) -> None:
    written = graphs_page(run_folder, [graph_request("box", "minutes", "site"),
                                       graph_request("histogram", "distance_km")])
    assert "graph:box-minutes-by-site" in written.text
    assert report_checks.problems_in_report(report_checks.report_path(run_folder),
                                            is_effects=False) == []


@pytest.mark.scaling
def test_drawing_twice_the_requests_holds_one_graph_s_columns_at_a_time(tmp_path: Path
                                                                        ) -> None:
    run_folder = tmp_path / "study" / "explore-1"
    run_folder.mkdir(parents=True)
    write_orders_clean_dataset(run_folder.parent, 200_000, measures=12)

    def job_at(count: int) -> Callable[[], object]:
        inputs = graphs_inputs(run_folder, histograms(count))

        def job() -> None:
            written = graphs_page_of(inputs)
            assert set(histogram_ids(count)) <= set(charts_by_id(written))

        return job

    check_peak_flat(job_at, (6, 12))


# --- Analyst notes ---------------------------------------------------------------------------

# A note as a person writes one, with a number in it: their own words, never the Report's.
NOTE = "The van at the south site was off the road for 14 days in March."
CSS_RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")


def elements_of_class(text: str, css_class: str) -> list[report_checks.Element]:
    """Each element of the page `text` whose class list holds `css_class`, in order."""
    return [element for element in report_checks.elements_of(report_checks.tree_of(text))
            if css_class in element.attributes.get("class", "").split()]


def css_rules_of(text: str) -> list[tuple[str, str]]:
    """Each rule of the page's <style>, as (its selector, its declarations), spaces left out."""
    style = re.search(r"<style>(.*?)</style>", text, re.DOTALL)
    assert style is not None
    return [(re.sub(r"\s+", "", selector), re.sub(r"\s+", "", body))
            for selector, body in CSS_RULE.findall(style.group(1))]


def test_a_note_shows_under_its_section_styled_and_labelled_as_the_person_s(
        run_folder: Path) -> None:
    text = _report_text(run_folder, notes={"eda.distributions": NOTE})
    section = _section_of(text, "distributions")
    shown = elements_of_class(section, "analyst-note")
    assert len(shown) == 1
    assert NOTE in report_checks.text_of(shown[0])
    labels = [element for element in report_checks.elements_of(shown[0])
              if "note-label" in element.attributes.get("class", "").split()]
    assert len(labels) == 1 and report_checks.text_of(labels[0]).strip() != ""
    # Under its own section only.
    assert len(elements_of_class(text, "analyst-note")) == 1
    assert NOTE not in _section_of(text, "relationships")


def test_a_note_is_escaped_and_never_cited_as_evidence(run_folder: Path) -> None:
    text = _report_text(run_folder, notes={"eda.relationships": HOSTILE})
    assert HOSTILE not in text
    shown = elements_of_class(_section_of(text, "relationships"), "analyst-note")
    assert len(shown) == 1
    assert HOSTILE in report_checks.text_of(shown[0])
    for element in report_checks.elements_of(shown[0]):
        classes = element.attributes.get("class", "").split()
        assert "cite" not in classes and "claim" not in classes
        assert "data-artifact" not in element.attributes


def test_a_note_is_never_a_claim_or_in_the_summary_s_claims(run_folder: Path) -> None:
    text = _report_text(run_folder, notes={"eda.distributions": NOTE})
    for claim in elements_of_class(text, "claim"):
        assert NOTE not in report_checks.text_of(claim)


def test_every_check_passes_on_a_report_with_notes(tmp_path: Path, run_folder: Path) -> None:
    text = _report_text(run_folder, notes={"eda.relationships": NOTE,
                                           "eda.distributions": NOTE})
    assert NOTE in text
    assert report_checks.problems_in_report(report_checks.report_path(run_folder),
                                            is_effects=False) == []


def test_a_note_under_no_section_or_request_of_the_page_doesn_t_show(run_folder: Path) -> None:
    text = _report_text(run_folder, notes={"target-revenue": NOTE,
                                           "graph:histogram-revenue": NOTE})
    assert NOTE not in text
    assert elements_of_class(text, "analyst-note") == []


def note_placeholders_in(text: str) -> list[report_checks.Element]:
    """Each Analyst note placeholder of the page or section `text`, in order."""
    return elements_of_class(text, "note-slot")


def test_a_page_s_sections_with_no_note_share_one_control_naming_their_ids_and_notes_md(
        run_folder: Path) -> None:
    """An empty Analyst note shows once a page, as one control, not a box a section (D05)."""
    text = _report_text(run_folder, notes={})
    (control,) = note_placeholders_in(text)
    said = report_checks.text_of(control)
    assert "Analyst note" in said, said
    assert NOTES_FILE in said, said
    for note_id in ("eda.distributions", "eda.relationships"):
        assert note_id in said, said
        assert note_placeholders_in(_section_of(text, note_id.removeprefix("eda."))) == []
    # A placeholder is never taken for a note or a finding.
    assert "analyst-note" not in control.attributes.get("class", "").split()
    assert elements_of_class(text, "analyst-note") == []


def test_a_section_with_a_note_shows_it_and_the_page_s_control_leaves_it_out(
        run_folder: Path) -> None:
    text = _report_text(run_folder, notes={"eda.relationships": NOTE})
    assert len(elements_of_class(_section_of(text, "relationships"), "analyst-note")) == 1
    (control,) = note_placeholders_in(text)
    said = report_checks.text_of(control)
    assert "eda.distributions" in said, said
    assert "eda.relationships" not in said, said


def print_and_screen_css_of(text: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """The rules of the page's <style> a printed page applies only, inside `@media print`, and
    the rest, each as (its selector, its declarations), spaces left out."""
    style = re.search(r"<style>(.*?)</style>", text, re.DOTALL)
    assert style is not None
    media = re.compile(r"@media([^{]*)\{((?:[^{}]*\{[^{}]*\})*)\s*\}")
    printed = "".join(block.group(2) for block in media.finditer(style.group(1))
                      if "print" in block.group(1))
    screen = "".join(block.group(2) if "print" not in block.group(1) else ""
                     for block in media.finditer(style.group(1)))
    screen += media.sub("", style.group(1))

    def rules(css: str) -> list[tuple[str, str]]:
        return [(re.sub(r"\s+", "", selector), re.sub(r"\s+", "", body))
                for selector, body in CSS_RULE.findall(css)]
    return rules(printed), rules(screen)


def test_placeholders_show_on_screen_and_printing_leaves_them_out_not_the_notes(
        report_text: str) -> None:
    printed, screen = print_and_screen_css_of(report_text)
    # On screen, nothing hides the page's one note control.
    assert not [selector for selector, body in screen
                if ".note-slot" in selector and "display:none" in body]
    # Printed, the placeholders are left out and the written notes kept.
    assert [selector for selector, body in printed
            if ".note-slot" in selector.split(",") and "display:none" in body], \
        "printing leaves the placeholders out"
    assert not [selector for selector, body in printed
                if ".analyst-note" in selector and "display:none" in body]


def test_placeholders_need_no_target_rule_or_script(report_text: str) -> None:
    style = re.search(r"<style>(.*?)</style>", report_text, re.DOTALL)
    assert style is not None
    assert ":target" not in style.group(1), "one way to show the placeholders, not two"
    # No script shows them: the page's one script is the Citation chips' preview.
    assert "note-slot" not in "".join(re.findall(r"<script>.*?</script>", report_text,
                                                 re.DOTALL))


def notes_graphs_page(run_folder: Path, graphs: list[dict[str, object]],
                      notes: dict[str, str]) -> str:
    """The shell's page for a run asking for `graphs`, handed the Analyst notes `notes`."""
    write_orders_clean_dataset(run_folder.parent, 800)
    inputs = graphs_inputs(run_folder, graphs)
    inputs.run_file[report.NOTES_SECTION] = notes
    return graphs_page_of(inputs).text


def test_a_note_under_a_graph_request_s_id_shows_under_that_graph(run_folder: Path) -> None:
    box = "graph:box-minutes-by-site"
    histogram = "graph:histogram-distance_km"
    text = notes_graphs_page(run_folder, [graph_request("box", "minutes", "site"),
                                          graph_request("histogram", "distance_km")],
                             {box: NOTE})
    section = text
    assert len(elements_of_class(section, "analyst-note")) == 1
    note_at = section.index(page.escaped_text(NOTE))
    assert section.index(f'id="eda-{box}"') < note_at < section.index(f'id="eda-{histogram}"')


def test_a_requested_graph_with_no_note_is_named_in_the_page_s_one_note_control(
        run_folder: Path) -> None:
    box = "graph:box-minutes-by-site"
    histogram = "graph:histogram-distance_km"
    text = notes_graphs_page(run_folder, [graph_request("box", "minutes", "site"),
                                          graph_request("histogram", "distance_km")],
                             {box: NOTE})
    (control,) = note_placeholders_in(text)
    said = report_checks.text_of(control)
    assert histogram in said, said
    assert NOTES_FILE in said, said
    assert box not in said, said


def test_a_note_under_an_id_no_longer_requested_doesn_t_show(run_folder: Path) -> None:
    text = notes_graphs_page(run_folder, [graph_request("histogram", "distance_km")],
                             {"graph:box-minutes-by-site": NOTE})
    assert NOTE not in text
    assert elements_of_class(text, "analyst-note") == []


def test_the_clean_dataset_s_folder_is_found_by_one_function() -> None:
    # One clean_folder_of, which every Report that reads a Clean dataset's Lineage calls.
    from repo.test_one_way import toolbox_trees

    defined = [name for name, tree in toolbox_trees() for node in ast.walk(tree)
               if isinstance(node, ast.FunctionDef) and node.name == "clean_folder_of"]
    assert len(defined) == 1, defined


def test_the_report_s_css_names_no_note_placeholders() -> None:
    # Report readability build 13 (02's beginner reader, stop 3): an empty note shows once a
    # page, in one control, not as a placeholder in each section.
    source = Path(report.__file__).read_text(encoding="utf-8")
    assert "with their placeholders" not in source


def test_a_section_is_made_with_its_headline_and_its_graph() -> None:
    # Report readability build 14: a Workflow gives a section its Headline and its essential
    # graph as it makes it, never by replacing them on the Section afterwards.
    headline = NumberClaim(what="orders late", number=19.4, interval=(18.9, 20.0), unit="%",
                           level=0.95, pointer=Pointer(table="Late orders"),
                           how_sure=not_checked("a Describe run reads only the Training part"))
    graph = '<figure class="figure"><svg></svg></figure>'
    made = report.section("late", "Late orders", "<p>Body</p>", headline=headline, graph=graph,
                          of="late")
    assert (made.headline, made.graph) == (headline, graph)
    assert made.key == f"{report.target_anchor_of('late')}-late"
    plain = report.section("late", "Late orders", "<p>Body</p>")
    assert (plain.headline, plain.graph) == (None, "")
