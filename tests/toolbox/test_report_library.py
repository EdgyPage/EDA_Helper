"""Shared destinations built from saved Report inputs, without fitting a model."""

from dataclasses import replace
from functools import partial
from pathlib import Path
from statistics import median

import pytest

from eda_helper import paths, report
from eda_helper.report_figures import requested_graphs
from eda_helper.artifacts import packet_path_of, write_artifact
from eda_helper.model_cards import card_id_of
from eda_helper.records import ArtifactData, StepInputs
from eda_helper.report_evidence import EvidenceIndex, artifact_evidence
from eda_helper.report_library import library_pages
from eda_helper.report_pages import TopicPage
from scaling import allowed_growth, report_cost
from test_report import (
    METHOD_ENTRIES,
    PREDICTORS,
    graphs_inputs,
    histogram_ids,
    histograms,
    write_orders_clean_dataset,
)

# The software a run ran on, as its Data packet holds it.
VERSIONS = {"Python": "3.13.1", "numpy": "2.1.3",
            "Matrix library": "openblas 0.3.27, openblas 0.3.28", "Processor code": "Haswell",
            "Threads": "8", "System": "Linux 6.1 x86_64"}


def _library(folder: Path, inputs: StepInputs) -> tuple[EvidenceIndex, dict[str, str]]:
    links = report.links_of(inputs, PREDICTORS)
    pages, entries = library_pages(inputs, links, method_entries=METHOD_ENTRIES,
                                   preferred_page_mib=1, versions=VERSIONS)
    for page in pages:
        (folder / page.filename).write_text(page.html, encoding="utf-8")
    packet = [artifact_evidence(item, paths.PACKET_FOLDER) for item in links.artifacts.values()]
    index = EvidenceIndex([*packet, *entries])
    index.verify(folder, [entry.key for entry in entries])
    return index, {page.filename: page.html for page in pages}


def test_shared_sections_carry_the_run_evidence(tmp_path: Path) -> None:
    inputs = graphs_inputs(tmp_path, [])
    index, pages = _library(tmp_path, inputs)
    for key, expected in (("lineage", "distance_km"), ("inputs", "clean-orders-3"),
                          ("run-summary", "2026-12-06"),
                          ("methods", 'id="guide-mean-difference"'),
                          ("methods", 'id="guide-spearman-rho"')):
        path = index.href("eda.html", key).split("#")[0]
        assert expected in pages[path]
    html = "".join(pages.values())
    assert html.count('class="ledger-row') == 3
    assert "Not shown" in html and "0.004" in html
    assert "because the levels are real sites" in html


def test_the_software_list_shows_the_versions_given_and_explains_their_words(
        tmp_path: Path) -> None:
    _, pages = _library(tmp_path, graphs_inputs(tmp_path, []))
    html = "".join(pages.values())
    for name, version in VERSIONS.items():
        assert f"<li>{name}: {version}</li>" in html
    software = html.split("<h3>Software</h3>", 1)[1]
    for sentence in ("The matrix library does ", "The processor code is ", "The threads are "):
        assert software.count(sentence) == 1, sentence
    assert "threadpoolctl" not in software, "every value is known"


def test_each_undisplayed_result_resolves_after_pagination(tmp_path: Path) -> None:
    inputs = graphs_inputs(tmp_path, [])
    rows = inputs.earlier["models"].ledger_entries
    rows[:] = [replace(rows[1], note=f"result-{i:04d} " + "a" * 12000) for i in range(100)]
    index, pages = _library(tmp_path, inputs)
    destinations = [index.href("eda.html", f"ledger-{i + 1}") for i in range(len(rows))]
    assert len(set(destinations)) == len(rows)
    assert len({href.split("#")[0] for href in destinations}) > 1
    for row, href in zip(rows, destinations, strict=True):
        path, anchor = href.split("#")
        assert row.note in pages[path].split(f'id="{anchor}"', 1)[1].split("</tr>", 1)[0]


def test_topic_only_method_resolves_on_the_final_page(tmp_path: Path) -> None:
    inputs = graphs_inputs(tmp_path, [])
    rows = inputs.earlier["models"].ledger_entries
    rows[:] = [replace(rows[1], note="x" * 2**20)]
    links = report.links_of(inputs, PREDICTORS)
    pages, entries = library_pages(inputs, links, method_entries=METHOD_ENTRIES,
                                   versions=VERSIONS, preferred_page_mib=1,
                                   guide_keys=("guide-hedges-g",))
    index = EvidenceIndex(entries)
    assert len(pages) > 1
    assert index.href("eda.html", "guide-hedges-g") == f"{pages[-1].filename}#guide-hedges-g"
    assert pages[-1].html.count('id="guide-hedges-g"') == 1


def test_linked_page_limits_count_final_utf8_bytes(tmp_path: Path) -> None:
    inputs = graphs_inputs(tmp_path, [])
    rows = inputs.earlier["models"].ledger_entries
    rows[:] = [replace(rows[1], note="é")]
    links = report.links_of(inputs, PREDICTORS)
    pages, _ = library_pages(inputs, links, method_entries=METHOD_ENTRIES,
                             preferred_page_mib=1, versions=VERSIONS)
    padding = 2**20 - len(pages[0].html.encode())
    rows[0] = replace(rows[0], note="é" + "x" * (padding + 1))
    pages, _ = library_pages(inputs, links, method_entries=METHOD_ENTRIES,
                             preferred_page_mib=1, versions=VERSIONS)
    assert len(pages) > 1
    assert all(len(page.html.encode()) <= 2**20 for page in pages)
    rows[0] = replace(rows[0], note="é" + "x" * 2**20)
    pages, _ = library_pages(inputs, links, method_entries=METHOD_ENTRIES,
                             versions=VERSIONS, preferred_page_mib=1, warning_page_mib=1)
    assert [page.oversized_sections for page in pages if page.warning] == [("tests-1",)]


@pytest.mark.scaling
def test_ledger_growth(tmp_path: Path) -> None:
    jobs = []
    for count in (1024, 2048):
        inputs = graphs_inputs(tmp_path, [])
        rows = inputs.earlier["models"].ledger_entries
        rows[:] = [replace(rows[1], note=f"result-{i:04d}") for i in range(count)]
        links = report.links_of(inputs, PREDICTORS)

        render = partial(library_pages, inputs, links, method_entries=METHOD_ENTRIES,
                         preferred_page_mib=1, versions=VERSIONS)
        pages, entries = render()
        assert sum(page.html.count('class="ledger-row') for page in pages) == count
        anchors = [entry.key for entry in entries if entry.key.startswith("ledger-")]
        assert anchors == [f"ledger-{i + 1}" for i in range(count)]
        jobs.append((count, len(anchors), render))
    cost = report_cost(jobs, rows=0, repeats=5)
    small, large = cost.samples
    print(cost.observed_range, small.peak_bytes, large.peak_bytes)
    assert median(cost.ratios) <= allowed_growth()
    assert large.peak_bytes <= 3 * small.peak_bytes


@pytest.mark.scaling
@pytest.mark.parametrize("graphs, tests", [(8, 512), (4, 1024), (8, 1024)])
def test_graphs_and_ledger_growth(tmp_path: Path, graphs: int, tests: int) -> None:
    """Building the index, drawing histograms and listing tests should cost their sum."""
    folder = tmp_path / "explore-1"
    folder.mkdir()
    write_orders_clean_dataset(tmp_path, 800, measures=8)

    def render(inputs: StepInputs) -> tuple[list[str], list[TopicPage]]:
        links = report.links_of(inputs, PREDICTORS)
        pairs, _, _ = requested_graphs(inputs, links)
        pages, _ = library_pages(inputs, links, method_entries=METHOD_ENTRIES,
                                 preferred_page_mib=1, versions=VERSIONS)
        return [chart.artifact.id for _, chart in pairs], pages

    jobs = []
    for graph_count, ledger_rows in ((4, 512), (graphs, tests)):
        inputs = graphs_inputs(folder, histograms(graph_count))
        rows = inputs.earlier["models"].ledger_entries
        rows[:] = [replace(rows[1], note=f"result-{i:04d}") for i in range(ledger_rows)]
        draw = partial(render, inputs)
        ids, pages = draw()
        rendered = sum(page.html.count('class="ledger-row') for page in pages)
        assert ids == histogram_ids(graph_count)
        assert rendered == ledger_rows
        jobs.append((graph_count, len(ids) + rendered, draw))
    cost = report_cost(jobs, rows=800, repeats=5)
    small, large = cost.samples
    print(graphs, tests, cost)
    assert median(cost.ratios) <= allowed_growth()
    assert large.peak_bytes <= allowed_growth() * small.peak_bytes


def _card(target: str, model: str = "baseline") -> ArtifactData:
    return ArtifactData(
        id=card_id_of(target, f"{model} (full)"), kind="test result", n=100,
        title=f"The Model card of {model} (full), for {target}", caption="Training fit.",
        data={"target": target, "model": model, "predictor_set": "full",
              "design": {"target_type": "numeric"}, "settings": [], "predictors": [],
              "chosen_by_only": False, "sample": None, "level": 0.95, "seed": 17,
              "importances": {"table": [], "sample": None, "measure": "median_error",
                              "sentences": []}})


@pytest.mark.scaling
@pytest.mark.parametrize("targets, models", [(64, 2), (32, 4), (64, 4)])
def test_targets_and_models_growth(tmp_path: Path, targets: int, models: int) -> None:
    """Doubling both dimensions quadruples the number of distinct Model cards."""
    names = ("baseline", "ols", "elastic_net", "random_forest")
    jobs = []
    for target_count, model_count in ((32, 2), (targets, models)):
        inputs = graphs_inputs(tmp_path, [])
        cards = [_card(f"duration_{i:02d}", name)
                 for i in range(target_count) for name in names[:model_count]]
        inputs.earlier["models"].artifacts.extend(cards)
        links = report.links_of(inputs, PREDICTORS)
        render = partial(library_pages, inputs, links, method_entries=METHOD_ENTRIES,
                         preferred_page_mib=1, versions=VERSIONS)
        _, entries = render()
        keys = [entry.key for entry in entries if entry.key.startswith("card:")]
        assert len(keys) == target_count * model_count
        assert set(keys) == {f"card:{card.id}" for card in cards}
        jobs.append((target_count, len(keys), render))
    cost = report_cost(jobs, rows=0, repeats=5)
    small, large = cost.samples
    print(targets, models, cost)
    limit = allowed_growth() * large.operations / (2 * small.operations)
    assert median(cost.ratios) <= limit
    assert large.peak_bytes <= limit * small.peak_bytes


def test_two_topics_share_one_card_per_target_and_require_its_json(tmp_path: Path) -> None:
    inputs = graphs_inputs(tmp_path, [])
    cards = [_card("minutes"), _card("cost")]
    for card in cards:
        write_artifact(card, tmp_path / paths.PACKET_FOLDER)
    inputs.earlier["models"].artifacts.extend(cards)
    index, pages = _library(tmp_path, inputs)
    destinations = set()
    for card in cards:
        key = f"card:{card.id}"
        href = index.href("model_selection.html", key)
        assert index.href("model_evaluation.html", key) == href
        destinations.add(href)
        path, anchor = href.split("#")
        body = pages[path].split(f'id="{anchor}"', 1)[1].split("</section>", 1)[0]
        packet = packet_path_of(card, paths.PACKET_FOLDER)[0]
        assert card.data["target"] in body and "median" in body
        assert f'href="{packet}"' in body
        assert packet in index.files([key])
    assert len(destinations) == 2
    (tmp_path / packet).unlink()
    with pytest.raises(ValueError):
        index.verify(tmp_path, [key])


def test_empty_ledger_and_no_models_create_no_phantom_destinations(tmp_path: Path) -> None:
    inputs = graphs_inputs(tmp_path, [])
    inputs.earlier["models"].ledger_entries.clear()
    index, pages = _library(tmp_path, inputs)
    assert 'class="ledger-row' not in "".join(pages.values())
    for key in ("ledger-1", f"card:{_card('minutes').id}"):
        with pytest.raises(ValueError):
            index.href("eda.html", key)
