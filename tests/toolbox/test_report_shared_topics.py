"""Shared Report findings retain their scope, qualifications and evidence."""

from dataclasses import replace
from functools import partial
from pathlib import Path
from statistics import median

import pytest
from scaling import allowed_growth, report_cost
from test_report import PREDICTORS, graphs_inputs
from test_report_library import _library

from eda_helper import report
from eda_helper.records import Claim, LineageEntry
from eda_helper.report_evidence import Evidence, EvidenceIndex
from eda_helper.report_pages import Section, render_topic
from eda_helper.report_shared_topics import Finding, shared_sections
from eda_helper.report_topics import TOPICS


def _sections(topic: str, *findings: Finding, population: str = "Training") -> list[Section]:
    entries = [Evidence(key=key, destination=f"packet/{name}.csv", label=name.capitalize())
               for key, name in (
        ("table:collinearity", "overlap"), ("table:capability-width", "width"),
        ("table:missing", "missing"), ("profile:drift-parts-read", "drift"),
        ("test:wait", "wait"), ("table:scores", "scores"),
    )]
    return shared_sections(TOPICS[topic], list(findings), population=population,
                           evidence=EvidenceIndex(entries))


@pytest.mark.parametrize("workflow", ["Describe", "Explore"])
def test_eda_shows_observed_overlap_once_with_its_origin(workflow: str) -> None:
    claim = Claim(text="Total and subtotal move together.", n=83, primary=False,
                  citations=["table:collinearity"])
    origin = LineageEntry(column="total", raw_columns=["subtotal", "tax<local>"],
                          step="combine", reason="Include tax")
    overlap = Finding(section="overlap", claim=claim, origins=(origin,))
    sections = _sections("eda", overlap, replace(overlap))
    page, = render_topic(TOPICS["eda"], context=workflow, sections=sections)
    assert workflow in page.html and "Training" in page.html
    assert page.html.count(claim.text) == 1
    assert 'href="packet/overlap.csv">Overlap</a>' in page.html
    assert "tax&lt;local&gt;" in page.html
    assert "prun" not in page.html.lower()


def test_absent_optional_findings_and_a_lost_citation_are_different() -> None:
    assert _sections("eda") == []
    claim = Claim(text="Two columns overlap.", n=19, primary=False, citations=["table:lost"])
    with pytest.raises(ValueError, match="table:lost"):
        _sections("eda", Finding(section="overlap", claim=claim))


@pytest.mark.parametrize(("topic", "section", "key", "text"), [
    ("data_quality", "source_checks", "table:missing", "Two dates are missing."),
    ("data_stability", "drift", "profile:drift-parts-read", "The age distribution shifted."),
])
def test_quality_and_drift_retain_their_own_evidence(
        topic: str, section: str, key: str, text: str) -> None:
    claim = Claim(text=text, n=50, primary=False, citations=[key])
    result, = _sections(topic, Finding(section=section, claim=claim))
    assert text in result.body and "Training" in result.body
    assert "control chart" not in result.body.lower()


def test_capability_without_a_chart_keeps_the_result_and_qualifies_stability() -> None:
    claim = Claim(text="Width Cpk is 1.27.", n=94, primary=False,
                  citations=["table:capability-width"])
    result, = _sections("process_performance", Finding(section="capability", claim=claim))
    assert claim.text in result.body and 'href="packet/width.csv"' in result.body
    assert "control chart" in result.body.lower()
    assert "stabil" in result.body.lower() or "stable" in result.body.lower()


def test_confirmation_keeps_diagnostics_and_status_with_the_affected_claim() -> None:
    primary = Claim(text="Wait differs by site.", n=43, primary=True,
                    citations=["test:wait"], target="wait")
    checked = Claim(text="The model predicts wait.", n=43, primary=False,
                    checked_on_confirmation=True, citations=["table:scores"], target="wait")
    warning = "Residual spread increases with the estimate."
    declared, model = _sections(
        "confirmation", Finding(section="independent_checks", claim=primary),
        Finding(section="independent_checks", claim=checked, warnings=(warning,)),
        population="Confirmation",
    )
    assert primary.text in declared.body and warning not in declared.body
    assert "declared" in declared.body.lower() or "primary" in declared.body.lower()
    assert checked.text in model.body and warning in model.body
    assert "Checked on Confirmation" in model.body
    assert "held-out rows" in model.body and "score" in model.body
    assert "primary" not in model.body.lower()


def test_saved_claim_routes_to_artifact_method_and_ledger_row(tmp_path: Path) -> None:
    inputs = graphs_inputs(tmp_path, [])
    links = report.links_of(inputs, PREDICTORS)
    key = "test:welch-minutes-site"
    claim = replace(report.claims_of(inputs)[0], citations=[key], ledger_id=key,
                    guide_entries=["mean-difference", "guide-mean-difference"])
    index, _ = _library(tmp_path, inputs)
    finding = Finding(section="independent_checks", claim=claim)
    section, = shared_sections(TOPICS["confirmation"], [finding], population="Confirmation",
                               evidence=index, ledger_anchors=links.ledger_anchors,
                               level=links.level)
    packet_href = index.href("confirmation.html", key)
    assert f'href="{packet_href}"' in section.body
    assert section.body.count('href="library.html#guide-mean-difference"') == 1
    assert 'href="library.html#ledger-1"' in section.body


def test_section_keys_follow_findings_through_reordering_and_removal() -> None:
    claim = Claim(text="Total overlaps subtotal.", n=83, primary=False,
                  citations=["table:collinearity"])
    first = Finding(section="overlap", claim=claim)
    second = Finding(section="overlap", claim=replace(claim, text="Tax overlaps subtotal."))
    a, b = _sections("eda", first, second)
    assert a.key != b.key
    assert _sections("eda", second, first) == [b, a]
    assert _sections("eda", second) == [b]


@pytest.mark.scaling
def test_shared_section_growth() -> None:
    evidence = EvidenceIndex([Evidence(key="scores", destination="scores.csv", label="Scores")])
    jobs = []
    for size in (1024, 2048):
        findings = [
            Finding(section="overlap", claim=Claim(text=f"Pair {i:04d} overlaps.", n=83,
                                                   primary=False, citations=["scores"]))
            for i in range(size)
        ]
        render = partial(shared_sections, TOPICS["eda"], findings,
                         population="Training", evidence=evidence)
        sections = render()
        assert len(sections) == size
        assert all(section.body.count('href="scores.csv"') == 1 for section in sections)
        jobs.append((size, len(sections), render))
    cost = report_cost(jobs, rows=0, repeats=5)
    small, large = cost.samples
    print(cost.observed_range, median(cost.ratios), small.peak_bytes, large.peak_bytes)
    assert median(cost.ratios) <= allowed_growth()
    assert large.peak_bytes <= allowed_growth() * small.peak_bytes
