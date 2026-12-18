"""Requested graphs keep their evidence and notes across Topic page breaks."""

from dataclasses import replace
from statistics import median

import pandas as pd
import pytest
from scaling import allowed_growth, report_cost

from eda_helper.charts_distributions import Chart, DrawnFor
from eda_helper.graph_menu import ModelCurveDrawing, graph_chart, request_of
from eda_helper.page import escaped_text
from eda_helper.records import GRAPH_REQUEST, GraphRequest, ModelCurve
from eda_helper.report_evidence import EvidenceIndex, artifact_evidence
from eda_helper.report_gallery import graph_gallery
from eda_helper.report_pages import Section, render_topic
from eda_helper.report_topics import TOPICS


DRAWN_FOR = DrawnFor(run="run-explore-orders-2", datasets=["clean-orders-3"],
                     made_by=GRAPH_REQUEST, units={}, level=0.95)


def distribution(column: str = "days", part: str = "training") -> tuple[GraphRequest, Chart]:
    request = request_of({"kind": "histogram", "y": column, "x": None, "group": None,
                          "table": None, "parts": [part]})
    return request, graph_chart(request, {column: pd.Series(range(20))},
                                drawn_for=DRAWN_FOR, seed=7)


def test_gallery_distinguishes_histograms_of_the_same_column() -> None:
    pairs = [distribution(), distribution(part="validation")]
    gallery = graph_gallery(pairs, packet_folder="packet", notes={})
    sections = gallery.sections["eda"]
    pages = render_topic(TOPICS["eda"], context="", sections=sections)
    index = gallery.index(pages)
    for section, part in zip(sections, ("Training", "Validation"), strict=True):
        assert part in section.label
        assert f'#{section.key}">{part}' in index.finding


def test_gallery_follows_a_reused_graph_to_its_actual_pages() -> None:
    request, bars = distribution()
    graph = request.artifact_id
    gallery = graph_gallery([(request, bars), (request, bars)], packet_folder="packet",
                            notes={graph: "Check <days>."},
                            extra_topics={graph: ("preparation_impact",)})
    evidence = artifact_evidence(bars.artifact, "packet")
    assert list(gallery.evidence) == [evidence]
    files = EvidenceIndex(gallery.evidence).files([graph])
    assert len(files) == 2
    opening = Section(key="relationships", label="Relationships", finding="a" * 2**20)
    first, second = render_topic(TOPICS["eda"], context="", preferred_page_mib=1,
                                 sections=[opening, *gallery.sections["eda"]])
    other, = render_topic(TOPICS["preparation_impact"], context="",
                          sections=gallery.sections["preparation_impact"])
    index = gallery.index([first, second, other])
    assert first.filename + "#" not in index.finding
    assert index.finding.count(bars.artifact.title) == 1
    for page in (second, other):
        key, = page.section_keys
        assert f'href="{page.filename}#{key}"' in index.finding
        assert f'id="{key}"' in page.html
        assert page.html.count("<svg") == 1
        for text in (bars.artifact.caption, bars.method, bars.source_line, "Check <days>."):
            assert escaped_text(text) in page.html
        for path in files:
            assert f'href="{path}"' in page.html


def test_gallery_names_each_placement_by_its_topic_s_name() -> None:
    # 03's reader: the gallery labelled each placement with its Topic's question, the one page
    # left naming Topics that way.
    request, bars = distribution()
    graph = request.artifact_id
    gallery = graph_gallery([(request, bars)], packet_folder="packet", notes={},
                            extra_topics={graph: ("preparation_impact",)})
    assert set(gallery.placements[graph]) == {"eda", "preparation_impact"}
    for topic, (_, label) in gallery.placements[graph].items():
        assert TOPICS[topic].name in label, label
        assert TOPICS[topic].question not in label, label


def test_changing_other_requests_reuses_the_saved_curve_and_its_own_note() -> None:
    curve = request_of({"kind": "model_curve", "model": "ridge", "y": "days", "x": "size",
                        "group": None, "table": None, "parts": ["training", "validation"]})
    saved = ModelCurveDrawing(
        curve=ModelCurve(model="ridge", predictor="size", values=[1., 2.],
                         average_predictions=[3., 4.], individual_predictions=[[3., 4.]]),
        rows_drawn=1, rows_left_out=0, yes_no=False,
    )
    line = graph_chart(curve, saved, drawn_for=DRAWN_FOR, seed=7)
    request, bars = distribution()
    notes = {curve.artifact_id: "Inspect slope.", request.artifact_id: "Inspect bins."}
    before = graph_gallery([(curve, line)], packet_folder="packet", notes=notes)
    after = graph_gallery([(request, bars), (curve, line)], packet_folder="packet", notes=notes,
                          extra_topics={curve.artifact_id: ("diagnostics",)})
    section, = after.sections["model_evaluation"]
    assert before.sections["model_evaluation"] == after.sections["model_evaluation"]
    for placement in (section, *after.sections["diagnostics"]):
        assert 'href="#guide-partial-dependence-and-ice"' in placement.finding
    assert "<svg" in section.finding
    assert "Rows from Validation." in section.finding
    assert "Rows from Training" not in section.finding
    for text in ("Validation", line.artifact.caption, line.method):
        assert escaped_text(text) in section.finding
    assert section.note == "Inspect slope."
    histogram, = after.sections["eda"]
    assert histogram.note == "Inspect bins."


def test_calibration_uses_the_saved_table_without_filtering_by_requested_parts() -> None:
    table = "table:calibration-late-logit"
    request = request_of({"kind": "calibration", "y": "actual_share", "x": "predicted_share",
                          "group": None, "table": table, "parts": ["training"]})
    bins = pd.DataFrame({"rows": [10], "chance_low": [.1], "chance_high": [.3],
                         "predicted_share": [.2], "actual_share": [.3]})
    chart = graph_chart(request, bins, drawn_for=DRAWN_FOR, seed=7)
    gallery = graph_gallery([(request, chart)], packet_folder="packet", notes={})
    section, = gallery.sections["model_evaluation"]
    assert "Rows from Training" not in section.finding
    assert table in section.finding


def test_gallery_shows_the_preview_and_keeps_the_full_packet_drawing() -> None:
    request, chart = distribution()
    preview = '<svg><title>Preview</title></svg>'
    shown = replace(chart, inline_svg=preview)
    gallery = graph_gallery([(request, shown)], packet_folder="packet", notes={})
    section, = gallery.sections["eda"]
    assert preview in section.finding
    assert chart.artifact.svg not in section.finding
    assert gallery.evidence == [artifact_evidence(chart.artifact, "packet")]


def test_gallery_checks_every_drawing_even_for_reused_graphs() -> None:
    request, chart = distribution()
    other = replace(chart, artifact=replace(chart.artifact, svg="<svg></svg>"))
    for invalid, reason in [(other, "two different graphs"),
                            (replace(chart, source_line=" "), "no Source line"),
                            (replace(chart, series=["a", "b"], legend=[]), "no legend")]:
        with pytest.raises(ValueError, match=reason):
            pairs = [(request, chart), (request, invalid)]
            graph_gallery(pairs, packet_folder="packet", notes={})


def test_gallery_explains_a_drawing_mismatch() -> None:
    request, _ = distribution()
    _, drawing = distribution(part="validation")
    with pytest.raises(ValueError, match="drawing belongs to a different Graph request"):
        graph_gallery([(request, drawing)], packet_folder="packet", notes={})


def test_gallery_rejects_a_missing_context_page() -> None:
    gallery = graph_gallery([distribution()], packet_folder="packet", notes={})
    reason = "No page in .* includes graph:histogram-days-training"
    with pytest.raises(ValueError, match=reason):
        gallery.index([])


@pytest.mark.scaling
def test_gallery_growth_with_drawn_requests() -> None:
    pairs = [distribution(f"days{i:03}") for i in range(256)]
    jobs = []
    for count in (128, 256):
        requests = pairs[:count]
        gallery = graph_gallery(requests, packet_folder="packet", notes={})
        pages = render_topic(TOPICS["eda"], context="", sections=gallery.sections["eda"])
        assert len(gallery.evidence) == count
        assert gallery.index(pages).finding.count('href="') == count
        jobs.append((count, 2 * count, lambda requests=requests, pages=pages:
                     graph_gallery(requests, packet_folder="packet", notes={}).index(pages)))
    cost = report_cost(jobs, rows=20, repeats=7)
    small, large = cost.samples
    print(cost.observed_range, median(cost.ratios), small.peak_bytes, large.peak_bytes)
    assert median(cost.ratios) <= allowed_growth()
    assert large.peak_bytes <= allowed_growth() * small.peak_bytes


def test_choosing_topics_gives_a_filtered_copy_and_leaves_the_gallery_as_built() -> None:
    shared, bars = distribution()
    alone, other = distribution("hours")
    gallery = graph_gallery([(shared, bars), (alone, other)], packet_folder="packet", notes={},
                            extra_topics={shared.artifact_id: ("preparation_impact",)})
    placements = {key: dict(places) for key, places in gallery.placements.items()}
    evidence = list(gallery.evidence)
    sections = {key: list(found) for key, found in gallery.sections.items()}
    # `shared` is placed in eda and preparation_impact, `alone` in eda only.
    chosen = gallery.for_topics({"preparation_impact"})
    assert chosen is not gallery
    assert gallery.placements == placements
    assert gallery.evidence == evidence
    assert gallery.sections == sections
    assert chosen.placements[shared.artifact_id] == {
        "preparation_impact": placements[shared.artifact_id]["preparation_impact"]}
    assert not chosen.placements.get(alone.artifact_id)
    assert [item.key for item in chosen.evidence] == [shared.artifact_id]
    neither = gallery.for_topics({"model_evaluation"})
    assert neither.evidence == []
    assert all(not places for places in neither.placements.values())
    assert gallery.evidence == evidence
