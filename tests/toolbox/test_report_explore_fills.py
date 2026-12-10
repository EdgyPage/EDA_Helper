"""explore's Report of the example's full run, written again after its models step ran again
with more of the example's values missing and the Run file's columns.fills filling them
(`with_fills`).
"""

from __future__ import annotations

import copy
import dataclasses
import re
import shutil

import pytest

import report_checks
from eda_helper import (report, report_explore, report_explore_models, text, wording)
from eda_helper.artifacts import artifact_id_of, write_artifact
from eda_helper.paths import PACKET_FOLDER
from explore_walks import (models_with_planted_missing, read_content, Written, written_example)
from test_report_explore import (artifact_of, part_of, section_of, shown)


# --- Fills ------------------------------------------------------------------------------------


FILL_SENTENCE = (r"filled with the Training median [\d.,]+ where missing \([\d,]+ rows\); "
                 r"distance_km_was_missing marks them")


@pytest.fixture(scope="module")
def example_full(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The example's explore run and its Report, at its full size and suite, as
    `test_report_explore_full.example_full` reads it."""
    return written_example(tmp_path_factory, tmp_path_factory.mktemp("example"))


@pytest.fixture(scope="module")
def with_fills(example_full: Written) -> Written:
    """The example's Report written again after its models step ran again with more of the
    example's values missing (`test_steps_explore.PLANTED_MISSING`) and the Run file's
    columns.fills filling distance_km with its median: order_value's models fill it, and
    late's, reading distance_km_log, would drop more than 10% of the Training part and
    propose a fill. Its own Data packet keeps the other steps' Artifacts and holds the rerun's
    model Artifacts and the graphs this Report drew."""
    content = read_content(example_full.report_file.parent)
    content["columns"]["fills"] = {"distance_km": "median"}
    planted = copy.deepcopy(example_full.inputs)
    planted.earlier["models"] = models_with_planted_missing(
        dataclasses.replace(planted, run_file=content))
    report_file = example_full.report_file.parent / "fills" / "with-fills.html"
    packet = report_file.parent / PACKET_FOLDER
    shutil.copytree(example_full.report_file.parent / PACKET_FOLDER, packet)
    for item in planted.earlier["models"].artifacts:
        write_artifact(item, packet)
    written = report_explore.explore_report(planted)
    for chart in written.charts:
        write_artifact(chart.artifact, packet, graph_css=chart.css)
    report_file.write_text(written.text, encoding="utf-8")
    return Written(report_file=report_file, text=written.text, inputs=planted)


def test_a_report_with_fills_passes_every_honesty_check(with_fills: Written) -> None:
    assert report_checks.problems_in_report(with_fills.report_file, is_effects=False) == []


def test_a_model_score_s_n_says_how_many_of_its_rows_hold_a_filled_value(
        with_fills: Written) -> None:
    models = shown(part_of(with_fills.text, "order_value", "models"))
    scores = artifact_of(with_fills.inputs, artifact_id_of("table:model-scores", "order_value"))
    stated = rf"n = {re.escape(text.number_text(scores.n))} rows \([\d,]+ with a filled value\)"
    assert re.search(stated, models), "the scores' n counts the rows holding a filled value"


def test_a_filled_predictor_s_lineage_says_its_fill_and_its_indicator(
        with_fills: Written) -> None:
    assert re.search(FILL_SENTENCE, shown(section_of(with_fills.text, "lineage")))


def test_a_fill_proposal_shows_in_its_target_s_models_part(with_fills: Written) -> None:
    models = part_of(with_fills.text, "late", "models")
    assert "<code>fill:late</code>" in models
    read = shown(models)
    assert "distance_km_log" in read
    assert "median" in read


def test_the_fills_link_their_guide_entry_once_the_guide_page_holds_it(
        with_fills: Written) -> None:
    links = report.links_of(with_fills.inputs, [])
    lacking = dataclasses.replace(links, guide_titles={
        name: title for name, title in links.guide_titles.items()
        if name != report_explore_models.FILL_ENTRY})
    without = report_explore_models._fills_html(with_fills.inputs, lacking, "late")
    assert without, "late's models propose a fill"
    assert all(report_explore_models.FILL_ENTRY not in part for part in without), (
        "no link opens an entry the guide page lacks")
    titles = links.guide_titles | {report_explore_models.FILL_ENTRY: "Filling missing values"}
    held = dataclasses.replace(links, guide_titles=titles)
    linked = "\n".join(report_explore_models._fills_html(with_fills.inputs, held, "late"))
    assert f'href="#guide-{report_explore_models.FILL_ENTRY}"' in linked


def test_the_fill_wording_passes_the_banned_wording_check(with_fills: Written) -> None:
    lineage = shown(section_of(with_fills.text, "lineage"))
    sentences = re.findall(FILL_SENTENCE, lineage)
    assert sentences
    for sentence in sentences:
        assert wording.banned_phrases_in(sentence, is_effects=False,
                                         inside_conditional=False) == []
