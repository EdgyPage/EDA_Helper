"""explore's Report, `eda_helper/report_explore.py` (build ticket 45), written by the runner at
the end of an explore run, as a person runs one: `go`, then `accept_all`, then `go` again,
until the Report is written.

Most tests read the Report of one explore run of the example Study (`eh.example_study`),
prepared to its Clean dataset and explored with three Targets (a number, a yes/no and an ordered
category), at a tenth of the example's orders fitting SMALL_SUITE (`example`): build ticket 41's
tests' own run (`explore_walks.walked_example`), walked with the suite's bootstraps drawn
`RESAMPLES` times, its Report written from the run's Checkpoints. A test that needs another
shape of run writes the Report again from that run's step results, changed as its test says.
`test_report_prepare.py` holds the example's Report, with each Workflow's, to the honesty and
chart-contract checks.

The tests of other walks are in files of their own, so pytest-xdist (`--dist loadscope`) runs
each walk on its own worker: the full example's Report (`test_report_explore_full.py`), that
run narrowed by suite.only (`test_report_explore_narrowed.py`), its models step run again with
more values missing and filled (`test_report_explore_fills.py`), and a run at the confidence
level 0.99 (`test_report_explore_99.py`), and the full run walked again with the search at
"default" (`test_report_explore_searched.py`).
"""

from __future__ import annotations

import copy
import dataclasses
import html
import json
import math
import re
import shutil
import warnings
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import report_checks
from test_report_overview import published_index_problems
from test_report_run import how_this_run_ran_problems
from eda_helper import (intervals, model_cards, page, report, report_claims, report_explore,
                        report_explore_cards, report_explore_confirmation,
                        report_explore_grid, report_explore_leaderboards,
                        report_explore_pruning, report_explore_segments, report_explore_shared,
                        report_pages, run_file, screens, search, segments, steps_explore,
                        steps_explore_model_rows, steps_explore_models, suite_models,
                        suite_tests, text, wording)
from eda_helper.report_overview import Finding, WrittenFinding
from eda_helper.report_results import OPENINGS_ID, RUN_RECORD, claims_of
from eda_helper.report_topics import TOPICS
from eda_helper import report_publish, workflows
from eda_helper.run_log.log import LOG_FILE
from eda_helper.artifacts import artifact_id_of, packet_path_of
from eda_helper.charts_distributions import Chart
from eda_helper.paths import PACKET_FOLDER
from eda_helper.predictions import MODELS_FOLDER
from eda_helper.records import (ArtifactData, Claim, LedgerEntry, StepInputs,
                                StepResult)
from test_report import assert_claim_ledger_row, claim_blocks_of
from test_segments import LONE_WINNER, number_candidates
from test_suite_models import many_predictor_rows
from test_understanding import rows_of as model_rows_of
from explore_walks import (
    Written,
    decide_warned,
    edit_run_file,
    go_to_the_end,
    new_explore_run,
    read_content,
    written_example,
    HYPOTHESES,
    TARGETS,
    fewer_resamples,
)
from test_steps_explore_search import (PATH_TABLE, RULED_OUT, RUNGS_TABLE, SEARCH_PROFILE,
                                       PREDICTOR_RECORD, STAGES_TABLE, board_in, class_study,
                                       gate_study, mixed_study, near_copies_study, path_item,
                                       planted_screens, product_study, record_of,
                                       recorded_search, rote_list_study, searched,
                                       with_test_grid,
                                       yes_no_list_study)
from test_steps_explore import (
    LEADERBOARD_VIEWS,
    MISSINGNESS_FOUND,
    SEARCH_GAIN,
    card_id_of,
    interaction_study,
    packet_table,
    understanding_inputs,
)
from test_steps_explore_features import TOP_MODELS_SUITE, plain_ranking_of


HOSTILE = '</script><script>alert("x")</script><b onmouseover="y">&amp; \'q\' <!--'


@pytest.fixture(scope="module")
def example(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """The same run and Report of a smaller example fitting only SMALL_SUITE, as
    `test_steps_explore.explored` runs it: for the tests that read the Report's shape,
    not what the run finds."""
    return written_example(tmp_path_factory, tmp_path_factory.mktemp("example-small"),
                           small=True)


def test_explore_publishes_the_multi_target_comparison_and_cards(example: Written) -> None:
    plan = workflows.EXPLORE.report(example.inputs)
    assert isinstance(plan, report.ReportPlan)
    assert not plan.artifact_topics
    overview = example.report_file.read_text(encoding="utf-8")

    def topic(key: str) -> str:
        first = report_checks.topic_path(example.report_file.parent, key)
        assert f"{first.parent.name}/{first.name}" in overview
        return topic_text(first)

    eda = topic("eda")
    assert "Training" in shown(eda)
    captions = [report_checks.text_of(node)
                for node in report_checks.elements_of(report_checks.tree_of(eda))
                if node.tag == "figcaption"]
    assert sum("Rows by site" in caption for caption in captions) == 1
    selection = topic("model_selection")
    evaluation = topic("model_evaluation")
    for target, label in LEADERBOARD_VIEWS:
        board = artifact_id_of("table:leaderboard", target, label)
        assert board in selection
        assert str(artifact_of(example.inputs, board).data["model"].iloc[0]) in shown(selection)
    for body in (selection, evaluation):
        assert re.search(r'href="library(?:-\d+)?\.html#[^"]+"', body)
    assert "model-card/" in topic("library")
    assert "site_count" in shown(topic("feature_engineering"))
    assert "Confirmation" in shown(topic("confirmation"))
    assert "Prepare checked" in shown(topic("data_quality"))
    assert "Raw and Clean comparison" not in shown(eda)


def test_published_preparation_comparison(example: Written, tmp_path: Path) -> None:
    inputs = copy.deepcopy(example.inputs)
    inputs.run_file.setdefault("analysis", {})["compare_preparation"] = True
    dataset = artifact_of(inputs, artifact_id_of("profile:explore", "late")).data["dataset"]
    shutil.copytree(inputs.study_folder / dataset, tmp_path / dataset)
    profile = tmp_path / dataset / "profile.json"
    saved = json.loads(profile.read_text(encoding="utf-8"))
    history = saved["preparation"]
    history["decisions"]["type:site"]["reason"] = "Each site is a separate depot"
    history["quality_rules"] = [{"rule": "items > 0", "columns": "items",
                                 "if_failing": "refuse", "excluded": 0, "done": "kept"}]
    profile.write_text(json.dumps(saved), encoding="utf-8")
    inputs = dataclasses.replace(inputs, study_folder=tmp_path)
    plan = workflows.EXPLORE.report(inputs)
    key = artifact_id_of("profile:preparation", dataset)
    assert plan.artifact_topics[key] == ("data_quality", "eda")
    result = written_again(example, inputs, "with-preparation")
    impact = shown(part_of(result.text, dataset, "impact"))
    assert "Raw rows" in impact
    assert "kept after quality checks" in impact
    assert "categorical" in impact
    assert "items > 0" in impact
    assert "Each site is a separate depot" in impact


@pytest.mark.parametrize("different_dataset", [True, False])
def test_separate_distributions_for_distinct_or_unknown_populations(
        example: Written, different_dataset: bool, tmp_path: Path) -> None:
    inputs = copy.deepcopy(example.inputs)
    profile = artifact_of(inputs, artifact_id_of("profile:explore", "late")).data
    if different_dataset:
        other = "clean-other-orders-1"
        source = inputs.study_folder / profile["dataset"]
        shutil.copytree(source, tmp_path / source.name)
        shutil.copytree(source, tmp_path / other)
        older = tmp_path / other / "profile.json"
        saved = json.loads(older.read_text(encoding="utf-8"))
        saved.pop("preparation")
        older.write_text(json.dumps(saved), encoding="utf-8")
        inputs = dataclasses.replace(inputs, study_folder=tmp_path)
        profile["dataset"] = other
        inputs.run_file["inputs"]["clean_datasets"].append(other)
        levels = artifact_of(inputs, artifact_id_of("table:levels", "late")).data
        levels.loc[levels.index[levels["column"] == "site"][0], "level"] = "West depot"
    else:
        for target in ("order_value", "late"):
            artifact_of(inputs, artifact_id_of("profile:explore", target)).data.pop(
                "eligible_training")
    result = written_again(example, inputs, f"populations-{different_dataset}")
    for target in ("order_value", "late"):
        distributions = shown(part_of(result.text, target, "distributions"))
        assert "Rows by site" in distributions
        assert artifact_id_of("table:levels", target) in distributions
        if different_dataset:
            assert ("West depot" in distributions) == (target == "late")
    read = shown(part_of(result.text, "late", "read"))
    if different_dataset:
        assert "no saved Data quality" in shown(part_of(result.text, other, "quality"))
        assert other in read
        assert other not in shown(part_of(result.text, "order_value", "read"))
    else:
        assert "did not record how many" in read
        assert "did not record how many Training rows were eligible for late" in read


def written_again(example: Written, inputs: StepInputs, name: str) -> Written:
    """Publish changed evidence in its own folder."""
    return publish_example(example, inputs, example.report_file.parent / Path(name).stem)


def publish_example(example: Written, inputs: StepInputs, folder: Path) -> Written:
    folder.mkdir(exist_ok=True)
    plan = workflows.EXPLORE.report(inputs)
    content = read_content(example.report_file.parent)
    content.update({key: inputs.run_file[key] for key in content if key in inputs.run_file})
    entry = report_publish.publish(folder, inputs, plan, workflows.EXPLORE.topics,
                                   content, rebuilt=True)
    return Written(report_file=entry, text=report_checks.published_text(folder), inputs=inputs)


def sections_matching(text: str, pattern: str) -> str:
    matches = re.findall(rf'<section id="{pattern}">(.*?)</section>', text, re.DOTALL)
    assert matches, pattern
    return "\n".join(matches)


def section_of(text: str, anchor: str) -> str:
    return sections_matching(text, re.escape(anchor))


def target_sections(text: str, target: str) -> str:
    return sections_matching(text, rf'{report.target_anchor_of(target)}-[^"]+')


def part_of(text: str, target: str, key: str) -> str:
    if key == "cards":
        return sections_matching(text, rf'card:{card_id_of(target, "")}-[^"]+')
    return section_of(text, f"{report.target_anchor_of(target)}-{key}")


def overview(text: str) -> str:
    return text.split("</html>", 1)[0]


def ledger_of(text: str) -> str:
    return sections_matching(text, r"tests-\d+")


def test_a_winner_warning_is_written_once_in_its_targets_model_section(
        example: Written) -> None:
    # A run can have several Targets, so the overview's warnings each name theirs.
    sentence = ("For order_value, Winner <priority> comes first on the Validation part and "
                "runner on the Confirmation part, by the smallest median error, then the "
                "smallest 90th-percentile error, among Winner <priority> and runner. A model "
                "scored on the Confirmation part for another reason, such as a Segment's "
                "best, is not ranked here; the compared_for_first column of the Confirmation "
                "Topic's table of chosen models marks those that are. The winner stays the "
                "one chosen on the Validation part.")
    warning = ArtifactData(
        id="test:winner-check-facts-order_value", kind="test result", title="Winner checks",
        caption="", n=100, data={"winner": "Winner <priority>", "runner_up": "runner",
                                "confirmation_winner": "runner", "validation_share": 1.0,
                                "confirmation_share": 1.0, "rows": 100,
                                "target_type": "numeric",
                                "distinct_predictions": {"Winner <priority>": 100,
                                                         "runner": 100}})
    earlier = dict(example.inputs.earlier)
    confirmation = earlier["confirmation"]
    earlier["confirmation"] = dataclasses.replace(
        confirmation, artifacts=[item for item in confirmation.artifacts
                                 if item.id != warning.id] + [warning])
    inputs = dataclasses.replace(example.inputs, earlier=earlier)

    plan = workflows.EXPLORE.report(inputs)
    assert sentence in plan.qualifications
    assert html.escape(sentence) in plan.opening
    text = written_again(example, inputs, "winner-warning.html").text

    models = part_of(text, "order_value", "models")
    assert html.unescape(models).count(sentence) == 1
    assert "<priority>" not in models
    assert sentence not in html.unescape(part_of(text, "late", "models"))


def test_report_applies_edited_winner_limits_to_the_same_confirmation_facts() -> None:
    target = "order_value"
    facts = {"winner": "winner", "runner_up": "runner", "confirmation_winner": "winner",
             "validation_share": 0.6, "confirmation_share": 1.0, "rows": 100,
             "target_type": "numeric", "distinct_predictions": {"winner": 100}}
    observed = ArtifactData(id=f"test:winner-check-facts-{target}", kind="test result",
                            title="Winner checks", caption="", n=100, data=facts)
    tables = [("lead", ["group", "lead", "low", "high", "rows", "share"]),
              ("stability", ["model", "part", "share"]),
              ("predictions", ["model", "actual", "predicted", "rows", "distinct"])]
    artifacts = [observed] + [
        ArtifactData(id=f"table:winner-{name}-{target}", kind="table", title=name,
                     caption="", n=100, data=pd.DataFrame(columns=columns))
        for name, columns in tables]
    original = run_file.starting_run_file("explore")
    edited = original | {"suite": original["suite"] | {"winner_min_first_share": 0.7}}
    reads = workflows.WORKFLOWS["explore"].report_reads
    before = workflows.run_file_sections(reads, original)
    after = workflows.run_file_sections(reads, edited)
    inputs = StepInputs(run_file=before,
                        earlier={"confirmation": StepResult(artifacts=artifacts)})
    profile = {"target": target, "target_type": "numeric"}
    before_links = report.links_of(inputs, [])
    after_links = report.links_of(dataclasses.replace(inputs, run_file=after), [])

    for links in (before_links, after_links):
        report_explore_leaderboards._add_winner_graphs(profile, links)
    assert report_explore_leaderboards._winner_warnings_of(
        target, before_links, before["suite"]) == []
    warnings = report_explore_leaderboards._winner_warnings_of(target, after_links,
                                                               after["suite"])

    assert len(warnings) == 1
    assert "in only 60.0% of the Unit resamples on the Validation part" in warnings[0]
    assert "doesn't show that it is the best" in warnings[0]
    assert "suite.winner_min_first_share asks for 70.0%" in warnings[0]
    assert len(before_links.drawn) == 3
    assert {key: chart.artifact.svg for key, chart in before_links.drawn.items()} == {
        key: chart.artifact.svg for key, chart in after_links.drawn.items()}


def test_an_undecided_coverage_row_is_not_counted_as_a_warning() -> None:
    data = pd.DataFrame({"warning": ["Covered fewer than promised.", "", None, ""],
                         "rows": [40, 40, 3, 0], "lower": [0.6, 0.8, np.nan, np.nan]})
    segments = pd.Series(["site = harbour", "site = north", "site = east", "site = west"])
    warnings = report_explore_confirmation._coverage_warnings(data)
    assert report_explore_confirmation._warned_text(warnings, segments) == (
        "1 of 4 rows carries a warning (site = harbour) and 1 is undecided")
    assert report_explore_confirmation._warned_text(warnings[:2], segments[:2]) == (
        "1 of 2 rows carries a warning (site = harbour)")


def artifact_of(inputs: StepInputs, artifact_id: str) -> object:
    """The Artifact `artifact_id` some step of the run made."""
    found = [item for result in inputs.earlier.values() for item in result.artifacts
             if item.id == artifact_id]
    assert len(found) == 1, artifact_id
    return found[0]


def shown(text: str) -> str:
    """A page's HTML as its text reads, tags taken out and references read."""
    return html.unescape(re.sub(r"<[^>]+>", "", text))


def flat_text_of(part: str) -> str:
    """A part of the Report as the words a person reads, tags left out and spaces made one."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", part)).split())


COST_CURVE_TITLE = "Expected cost per row by decision threshold"
# Any words up to the sentence's end; a number's decimal point, as in "35.75 dollars", doesn't
# end it.
IN_SENTENCE = r"(?:[^.]|\.\d)*"


def test_a_yes_no_target_s_decision_from_costs_shows_its_threshold_curve_and_check(
        example: Written) -> None:
    models = flat_text_of(part_of(example.text, "late", "evaluation"))
    assert re.search(r"At a threshold of 0\.\d+, chosen on Validation from your costs, the "
                     rf"expected cost is {IN_SENTENCE}dollars", models)
    assert "when deciding by the most likely class" in models
    assert COST_CURVE_TITLE in models
    section = flat_text_of(target_sections(example.text, "late"))
    assert re.search(r"Checked on Confirmation[^.]*expected cost", section)
    assert COST_CURVE_TITLE not in flat_text_of(part_of(example.text, "order_value",
                                                        "evaluation"))
    assert "from your costs" not in flat_text_of(
        target_sections(example.text, "order_value"))


def test_a_three_class_target_s_report_sets_the_rule_s_cost_against_the_most_likely_class(
        example: Written) -> None:
    models = flat_text_of(part_of(example.text, "priority", "evaluation"))
    assert re.search(rf"the cost-weighted rule gives an expected cost of {IN_SENTENCE}dollars"
                     rf"{IN_SENTENCE} per row, against {IN_SENTENCE} when deciding by the most "
                     r"likely class", models)
    assert COST_CURVE_TITLE not in models
    section = flat_text_of(target_sections(example.text, "priority"))
    assert re.search(r"Checked on Confirmation[^.]*expected cost", section)


def test_the_importance_table_reads_the_saved_unit_resample_count(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rows = many_predictor_rows(100, 1)
    fit = suite_models.model_row("ols").fit(rows, "full")
    links = report_checks.links(rows.level)

    def caption(card: ArtifactData) -> str:
        body = report_explore_cards.card_html(card, links, "numeric")
        return shown(body.split("<table", 1)[0])

    counts = re.compile(r"\b(\d[\d,]*) (?:(?:whole[- ])?Unit )?resamples\b")
    with monkeypatch.context() as short_walk:
        short_walk.setattr(intervals, "RESAMPLES", 20)
        saved = model_cards.model_card_of(fit, rows)
    assert counts.findall(caption(saved)) == ["20"]
    usual = model_cards.model_card_of(fit, rows)
    assert counts.findall(caption(usual)) == ["500"]

    refused = model_cards.model_card_of(fit, rows, refusal="Fit failed.")
    one_unit = dataclasses.replace(rows, units=rows.part)
    for card in (refused, model_cards.model_card_of(fit, one_unit)):
        words = caption(card)
        assert "500" not in counts.findall(words)
        assert "same resampled Units" not in words


def test_a_card_whose_importance_was_left_out_says_why_and_shows_no_table() -> None:
    rows = many_predictor_rows(100, 1)
    fit = suite_models.model_row("ols").fit(rows, "full")
    links = report_checks.links(rows.level)
    why = "This fit is outside the leaderboard's slots."

    def words_of(card: ArtifactData) -> str:
        return shown(report_explore_cards.card_html(card, links, "numeric"))

    left_out = words_of(model_cards.model_card_of(fit, rows, not_measured=why))
    assert left_out.count(why) == 1
    assert "Permutation importance was not measured" in left_out
    assert "Importance (" not in left_out and "shuffled five times" not in left_out
    assert "did not save this fit" not in left_out, "only a refused fit isn't saved"
    refused = words_of(model_cards.model_card_of(fit, rows, refusal="Fit failed."))
    assert refused.count("Fit failed.") == 1
    assert "did not save this fit for prediction" in refused


def test_the_importance_table_explains_blank_intervals_after_unit_resampling() -> None:
    # Validation has one yes and one no. Drawing the same Unit twice leaves no AUC.
    rows = model_rows_of({"x": np.tile(np.arange(4.0), 16)}, pd.Categorical([False, True] * 32),
                         training=60, validation=2, target_type="boolean")
    fit = suite_models.model_row("logit").fit(rows, "full")
    card = model_cards.model_card_of(fit, rows)
    entry, = card.data["importances"]["table"]
    assert entry["importance"] is not None
    assert entry["interval_low"] is None and entry["interval_high"] is None
    links = report_checks.links(rows.level)
    body = report_explore_cards.card_html(card, links, "boolean")
    caption = shown(body.split("<table", 1)[0])
    assert "drew 500 Unit resamples" in caption
    assert "blank interval" in caption and "at least one resample" in caption
    assert "AUC needs both a yes and a no" in caption


def test_every_model_s_report_card_reads_its_validation_importance(example: Written) -> None:
    for target in TARGETS:
        body = part_of(example.text, target, "cards")
        cards = re.findall(r'<div class="model-card">(.*?)</div>', body, re.DOTALL)
        assert len(cards) == len(cards_of(example.inputs, target))
        for card in cards:
            words = shown(card).lower()
            assert "permutation importance" in words, words[:100]
            if "yardstick" in words:
                assert "no predictors" in words
            else:
                assert ("importance was not measured" in words
                        or "validation" in words and "interval" in words)
    assert "the model leans on" in shown(example.text).lower()


def test_a_measured_model_s_importance_reports_the_proposed_collinear_group(
        example: Written) -> None:
    body = part_of(example.text, "order_value", "cards")
    measured = [card for card in re.findall(r'<div class="model-card">(.*?)</div>',
                                            body, re.DOTALL) if "Importance (" in card]
    table_rows = [shown(row) for card in measured
                  for row in re.findall(r'<tr[^>]*>(.*?)</tr>', card, re.DOTALL)]
    assert any(all(name in row for name in ("distance_km", "travel_minutes", "fuel_cost"))
               for row in table_rows)


def evaluation_with_curves(inputs: StepInputs) -> tuple[str, list[Chart]]:
    """Render Model evaluation from the fitted models and collect its charts."""
    with fewer_resamples():
        models = steps_explore_models.models(inputs)
    workflow = workflows.EXPLORE
    earlier = {step.function.__name__: StepResult() for step in workflow.steps}
    earlier.update(inputs.earlier)
    earlier["models"] = models
    inputs = dataclasses.replace(inputs, earlier=earlier)
    links = report.links_of(inputs, [])
    section, = report_explore.model_evaluation(inputs, links)
    return section.finding, list(links.drawn.values())


@pytest.mark.parametrize(("width", "calendar", "count"), [(3, False, 3), (3, True, 5),
                                                         (7, False, 5)])
def test_default_model_curves_draw_up_to_five_important_predictors_of_the_best_model(
        tmp_path: Path, width: int, calendar: bool, count: int) -> None:
    inputs = understanding_inputs(tmp_path, width, calendar=calendar)
    # The plain fit's ols is the best model here: a search would drop the unused Predictor.
    inputs.run_file["suite"]["search"] = "off"
    evaluation, drawn = evaluation_with_curves(inputs)
    curves = [chart.artifact for chart in drawn
              if chart.artifact.title.startswith("Predicted value by ")]
    required = [f"Predicted value by reading_{index} for ols (full)"
                for index in range(width - 2, max(-1, width - 7), -1)]
    titles = [chart.title for chart in curves]
    assert len(titles) == count
    assert titles[:len(required)] == required
    if count == 3:
        assert titles[-1] == "Predicted value by reading_2 for ols (full)"
    if calendar:
        assert any("by order_date_" in title for title in titles)
    for chart in curves:
        assert chart.svg.count('class="individual"') == 50
        assert "less trustworthy" in chart.caption
        assert chart.title in shown(evaluation)


def test_learning_curves_show_both_defaults_and_the_named_extra_with_their_readings(
        tmp_path: Path) -> None:
    inputs = understanding_inputs(tmp_path, 3, learning=True)
    evaluation, drawn = evaluation_with_curves(inputs)
    prefix = "Validation score by Training size for "
    curves = [chart.artifact.title.removeprefix(prefix) for chart in drawn
              if chart.artifact.title.startswith(prefix)]
    assert set(curves) == {"ols (full)", "gradient_boosting (full)", "shallow_tree (full)"}
    assert len(curves) == 3
    assert {chart.artifact.title.rsplit(" for ", 1)[1] for chart in drawn
            if chart.artifact.title.startswith("Predicted value by ")} == {"ols (full)"}
    models = shown(evaluation).lower()
    assert len(re.findall(
        r"(?:no measurable gain from more rows|improved the median miss|"
        r"worsened the median miss)", models)) == 3
    assert "12,500" in models and "25,000" in models


def test_named_learning_curve_has_its_own_refits_and_reports_its_validation_n(
        tmp_path: Path) -> None:
    inputs = understanding_inputs(tmp_path, 3, learning=True, calendar=False)
    suite = inputs.run_file["suite"]
    suite["only"] = ["ols"]
    suite["add"] = ["learning_curve:linear_svr", "learning_curve:logit"]
    evaluation, drawn = evaluation_with_curves(inputs)
    charts = [chart for chart in drawn
              if chart.artifact.title.endswith("for linear_svr (full)")]
    chart, = charts
    assert "240 Validation rows" in chart.source_line
    assert "12,500 and 25,000 rows" in chart.artifact.caption
    assert "25,200 complete rows" in chart.artifact.caption
    assert "seed 41" in chart.artifact.caption
    body = shown(evaluation)
    assert "Learning curve for logit. Logit does not fit Targets of type numeric" in body
    assert not re.search(r'href="[^"]*#card:[^"]*linear_svr', evaluation)


def test_the_example_report_shows_a_blanket_for_each_target(example: Written) -> None:
    for target in TARGETS:
        body = shown(target_sections(example.text, target)).lower()
        assert "markov blanket" in body, target
        assert "validation" in body[body.index("markov blanket"):], target


def test_the_example_report_draws_one_undirected_graph_of_the_number_columns(
        example: Written) -> None:
    elements = report_checks.elements_of(report_checks.tree_of(example.text))
    graphs = [element for element in elements
              if element.tag == "svg" and "undirected-graph" in element.classes()]
    assert len(graphs) == 1, "The Targets share one Clean dataset and numeric graph."
    (graph,) = graphs
    marks = report_checks.elements_of(graph)
    nodes = set()
    for node in marks:
        if node.tag == "g" and "node" in node.classes():
            (title,) = [item for item in report_checks.elements_of(node) if item.tag == "title"]
            nodes.add(report_checks.text_of(title))
    assert {"order_value", "items", "distance_km", "travel_minutes", "fuel_cost"} <= nodes
    assert nodes.isdisjoint({"site", "channel", "priority", "late"})
    assert all("marker-start" not in mark.attributes and "marker-end" not in mark.attributes
               for mark in marks)
    assert any("edge" in mark.classes() for mark in marks)

    words = " ".join(report_checks.text_outside_methods_of(example.text).split()).lower()
    assert "related once every other number column is adjusted for" in words


def topic_text(first: Path) -> str:
    pages = [first]
    while (page := first.with_stem(f"{first.stem}-{len(pages) + 1}")).is_file():
        pages.append(page)
    return "\n".join(path.read_text(encoding="utf-8") for path in pages)


def assert_topic_order(written: Written, targets: Iterable[str]) -> None:
    """Each Topic keeps the Run file's Target order. What the search's rounds ruled out comes
    last in its Topic, one section for every Target."""
    selection = ["models"]
    last = {}
    suite = written.inputs.run_file["suite"]
    if suite["search"] != "off":
        selection.append("search")
        if suite["rounds"] != "off":
            last["model_selection"] = ["ruled-out"]
    for key, parts in (
        ("eda", ["read", "distributions", "ranked", "associations", "collinearity"]),
        ("feature_engineering", ["features"]),
        ("model_selection", selection),
        ("model_evaluation", ["evaluation"]),
        ("segments_and_leads", ["segments", "leads"]),
        ("confirmation", ["confirmation"]),
    ):
        path = report_checks.topic_path(written.report_file.parent, key)
        anchors = re.findall(r'<section id="([^"]+)">', topic_text(path))
        assert anchors == [f"{report.target_anchor_of(target)}-{part}"
                           for target in targets for part in parts] + last.get(key, []), key


def test_topics_keep_the_three_targets_in_order(example: Written) -> None:
    assert_topic_order(example, TARGETS)


def test_every_data_packet_link_names_a_file_beside_the_report(example: Written) -> None:
    # Citations, each figure's own files and its sources', and each table's file.
    folder = report_checks.publication_folder(example.report_file.parent)
    linked = set(re.findall(r'href="(packet/[^"]+)"', example.text))
    assert linked
    assert any(path.endswith(".svg") for path in linked), "the graphs the Report drew"
    missing = [path for path in sorted(linked)
               if not (folder / html.unescape(path)).is_file()]
    assert missing == []


def test_a_figure_links_its_own_files_then_the_table_it_was_drawn_from(
        example: Written) -> None:
    distributions = part_of(example.text, "order_value", "distributions")
    figure = re.search(r"<figcaption[^>]*>(?:<details[^>]*><summary>)?"
                       r"<b>graph:levels-order_value-site</b>.*?</figcaption>",
                       distributions, re.DOTALL)
    assert figure is not None
    files = re.findall(r'href="(packet/[^"]+)"', figure.group(0))
    assert files == ["packet/graph/levels-order_value-site.svg",
                     "packet/graph/levels-order_value-site.csv",
                     "packet/table/levels-order_value.csv"]


# --- What explore read, and the Run plan ------------------------------------------------------


def test_the_summary_names_the_clean_dataset_and_links_each_target(example: Written) -> None:
    summary = overview(example.text)
    assert "clean-orders-1" in summary
    for target in TARGETS:
        assert target in shown(summary)
        assert 'href="eda.html"' in summary
        assert part_of(example.text, target, "read")


def test_the_summary_counts_the_declared_hypotheses_apart_from_the_scores(
        example: Written) -> None:
    summary = shown(overview(example.text))
    scored = [claim for claim in example.inputs.earlier["confirmation"].claims
              if claim.checked_on_confirmation]
    assert scored
    assert not any(claim.primary for claim in scored)
    claims = claims_of(example.inputs)
    declared = len(HYPOTHESES)
    assert (f"Of its {wording.count_of(len(claims), 'claim')}: {declared} primary, on a "
            f"declared hypothesis; {len(scored)} checked on the Confirmation part, the chosen "
            "models' scores, exploratory since the run chose those models itself; and "
            f"{len(claims) - declared - len(scored)} exploratory.") in summary
    assert "It was opened once for each Target, the once it is meant for." in summary


def test_a_second_opening_of_the_confirmation_part_is_said_everywhere(
        example: Written) -> None:
    inputs = copy.deepcopy(example.inputs)
    run_record = inputs.earlier[RUN_RECORD]
    (openings,) = [item for item in run_record.artifacts if item.id == OPENINGS_ID]
    again = openings.data[openings.data["piece"] == "late"]
    twice = dataclasses.replace(openings,
                                data=pd.concat([openings.data, again], ignore_index=True))
    inputs.earlier[RUN_RECORD] = dataclasses.replace(
        run_record, artifacts=[twice if item is openings else item
                               for item in run_record.artifacts])
    written = written_again(example, inputs, "opened-twice.html")
    later = "a later opening's score may follow choices made after seeing the first"
    summary = shown(overview(written.text))
    assert ("was opened 1 time for order_value, 2 times for late and 1 time for priority: "
            f"{later}") in summary
    confirmation = shown(part_of(written.text, "late", "confirmation"))
    assert "The Confirmation part was opened 2 times for late, not the once" in confirmation
    late_claims = [claim for claim in re.findall(r"On the Confirmation part, [^<]*",
                                                 part_of(written.text, "late", "confirmation"))
                   if " predicts late with " in claim]
    assert late_claims
    assert all("opened 2 times for late" in html.unescape(claim) for claim in late_claims)
    assert "opened once" not in " ".join(late_claims)
    assert "The Confirmation part was opened once for order_value" in shown(
        part_of(written.text, "order_value", "confirmation"))


@pytest.mark.parametrize("target", TARGETS)
def test_each_confirmation_part_states_prediction_interval_coverage_per_segment(
        example: Written, target: str) -> None:
    coverage = artifact_of(example.inputs,
                           artifact_id_of("table:confirmation-coverage", target)).data
    part = part_of(example.text, target, "confirmation")
    read = shown(part)
    for segment in set(coverage["segment"]):
        assert segment in read, segment
    for row in coverage[coverage["segment"] == "All rows"].itertuples():
        assert text.percent_text(row.measured_coverage) in read, row.model
        if math.isfinite(row.lower):
            low = text.percent_text(row.lower).removesuffix("%")
            high = text.percent_text(row.upper).removesuffix("%")
            assert f"{low} to {high}" in read, row.model
    # These are prediction intervals, not a coefficient's confidence interval: the headers
    # say so, and the configured share is named as the coverage target.
    assert re.search(r"<(th|h4)\b[^>]*>(?:(?!</\1>).)*prediction (interval|set)", part,
                     re.IGNORECASE | re.DOTALL)
    assert re.search(r"not (a|the) [a-z' ]*confidence interval", read)
    assert "coverage target" in read
    assert "Validation" in read and "new rows" in read


@pytest.mark.parametrize("target", TARGETS)
@pytest.mark.parametrize("warned", [0, 1])
def test_a_folded_coverage_table_says_how_many_of_its_rows_warn(
        example: Written, target: str, warned: int) -> None:
    # 89's reader never opened the fold that held the one site whose coverage fell short.
    coverage = artifact_of(example.inputs,
                           artifact_id_of("table:confirmation-coverage", target))
    rows = coverage.data[coverage.data["segment"] != "All rows"]
    many = pd.concat([rows] * (30 // len(rows) + 1), ignore_index=True).assign(warning="")
    many.loc[many.index[:warned], "warning"] = "Coverage fell below the promised share."
    everywhere = coverage.data[coverage.data["segment"] == "All rows"]
    data = pd.concat([everywhere, many], ignore_index=True)
    profile = {"target": target, "unit_key": None,
               "target_type": "boolean" if target == "late" else "numeric"}
    links = report.links_of(example.inputs, [])
    read = report_explore_confirmation._coverage_html(
        dataclasses.replace(coverage, data=data), profile, links)
    [summary] = re.findall(r"<summary>(.*?)</summary>", read)
    assert f"{warned} of {len(many)} rows" in summary


def coverage_read(example: Written, *, shares_ends: bool) -> str:
    """order_value's coverage part, its models' intervals from shared quantile fits or not."""
    links = report.links_of(example.inputs, [])
    table_id = artifact_id_of("table:prediction-intervals", "order_value")
    links.artifacts[table_id] = dataclasses.replace(
        links.artifacts[table_id],
        data=links.artifacts[table_id].data.assign(quantile_ends=shares_ends))
    coverage = artifact_of(example.inputs,
                           artifact_id_of("table:confirmation-coverage", "order_value"))
    return shown(report_explore_confirmation._coverage_html(
        coverage, {"target": "order_value", "unit_key": None, "target_type": "numeric"}, links))


def test_the_coverage_says_where_every_model_shares_one_interval(example: Written) -> None:
    # 0.6's ticket 30: a reader took nine equal rows for one value copied down the table.
    said = "The shares below don't say which model is better."
    assert said in coverage_read(example, shares_ends=True)
    assert said not in coverage_read(example, shares_ends=False)


@pytest.mark.parametrize("target", TARGETS)
def test_each_coverage_table_carries_an_id_a_link_or_comment_can_name(
        example: Written, target: str) -> None:
    part = part_of(example.text, target, "confirmation")
    headed = re.compile(r"<table><thead><tr><th>Model</th><th>Segment</th>")
    tables = headed.findall(part)
    assert tables
    ids = re.findall(r'<div class="table-scroll" id="([^"]+)">' + headed.pattern, part)
    assert len(ids) == len(tables)
    assert len(set(ids)) == len(ids)


def test_each_declared_direction_shows_its_one_sided_claim_warning_or_other_way(
        example: Written) -> None:
    declared = shown(section_of(example.text, "declared"))
    assert "order_value" in declared and "late" in declared
    assert "lower bound, one-sided as declared" in declared
    assert "went the other way from the one declared" in declared
    assert "tested two-sided" in declared


def test_no_one_sided_interval_shows_an_endless_end(example: Written) -> None:
    for part in (part_of(example.text, "order_value", "ranked"),
                 part_of(example.text, "late", "ranked"),
                 ledger_of(example.text)):
        for end in ("inf", "endless"):
            assert not re.search(rf"\b{end}\b", shown(part)), end


def test_the_ledger_names_each_one_sided_test_s_direction(example: Written) -> None:
    ledger = report_checks.tree_of(ledger_of(example.text))
    rows = [report_checks.text_of(row) for row in report_checks.elements_of(ledger)
            if "ledger-row" in row.classes()]
    one_sided = [row for row in rows if "one-sided" in row]
    assert one_sided
    assert any("items" in row and "greater" in row for row in one_sided)
    assert any("distance_km_log" in row and "less" in row for row in one_sided)


def test_the_run_plan_shows_its_proposal_and_decision(example: Written) -> None:
    run_plan = section_of(example.text, "run-plan")
    assert 'id="proposal-run-plan"' in run_plan
    assert "Accepted in bulk" in run_plan
    assert "table:run-plan-groups" in run_plan


def test_a_rejected_leave_out_s_warning_shows_with_the_findings_it_was_made_from(
        example: Written) -> None:
    # The smaller example's plan offers to leave out items, which its walk rejects.
    run_plan = section_of(example.text, "run-plan")
    match = re.search(r'<div class="proposal" id="proposal-leave_5f_out.*?</div>', run_plan,
                      re.DOTALL)
    assert match is not None
    proposal = match.group(0)
    assert "<b>Warning:</b>" in proposal and "Rejected" in proposal
    assert "cite-missing" not in proposal
    assert "table:run-plan-leakage" in proposal


def test_each_target_s_predictors_link_their_lineage_with_prepare_s_transforms(
        example: Written) -> None:
    read = part_of(example.text, "order_value", "read")
    for predictor in TARGETS["order_value"]:
        assert f'#{report.lineage_anchor_of(predictor)}"' in read
    lineage = section_of(example.text, "lineage")
    log_lineage = lineage[lineage.index(f'id="{report.lineage_anchor_of("distance_km_log")}"'):]
    assert "Made from distance_km" in log_lineage[:log_lineage.index("</details>")]


def test_a_predictor_prepare_transformed_is_listed_as_transformed_with_its_reason(
        example: Written) -> None:
    # 0.2 ticket 19 Q1: distance_km_log, made by prepare's accepted transform, was listed as
    # "used as it was read" because the Report read the wrong Lineage step.
    models = part_of(example.text, "late", "models")
    link = report.predictor_link("distance_km_log").partition("#")[2]
    listed = re.search(re.escape("#" + link) + r" \(([^)]*)\): "
                       r"([^<]*)</li>", models)
    assert listed is not None
    assert listed.group(1) == "transformed"
    assert "no transform was offered" not in listed.group(2)
    assert "distance_km" in listed.group(2)


# --- Distributions ----------------------------------------------------------------------------


def test_each_category_s_levels_are_drawn_from_the_levels_table(example: Written) -> None:
    distributions = part_of(example.text, "order_value", "distributions")
    for column in ("site", "channel", "priority", "order_date_day_of_week"):
        assert f"Rows by {column}" in distributions
    assert "Drawn from table:levels-order_value" in distributions
    harbour = re.search(r"<title>harbour: ([\d,]+) rows", distributions)
    assert harbour is not None
    levels = artifact_of(example.inputs, "table:levels-order_value").data
    rows = levels.loc[(levels["column"] == "site") & (levels["level"] == "harbour"), "rows"]
    assert int(harbour.group(1).replace(",", "")) == int(rows.iloc[0])


def test_each_weekly_control_chart_is_drawn_with_its_unusual_weeks_said(
        example: Written) -> None:
    control = part_of(example.text, "order_value", "control")
    for chart_id in ("graph:control-chart-order_value",
                     "graph:control-chart-order_value-distance_km"):
        assert f"<b>{chart_id}</b>" in control
    assert html.escape("Unusual against this process's own spread: the week of") in (
        control)
    assert "not from specification limits" in control


# --- Predictors ranked, associations, collinearity --------------------------------------------


def test_a_yes_no_target_s_ranking_says_how_an_odds_ratio_s_interval_is_chosen(
        example: Written) -> None:
    sentence = ("An odds ratio's interval is exact where a group has under 10 yes or under 10 "
                "no, else Woolf's log interval, which is close to the exact one there and "
                "quick at any size; each claim says which.")
    # Each claim's own odds ratio interval is held in test_suite_tests.py: the example has no
    # Predictor of two levels for late, so its claims carry no odds ratio.
    assert sentence in shown(part_of(example.text, "late", "ranked"))
    assert '#guide-odds-ratio"' in part_of(example.text, "late", "ranked")
    assert sentence not in shown(part_of(example.text, "order_value", "ranked"))


def test_each_target_shows_its_difference_where_a_predictor_is_missing_and_the_ledger_lists_it(
        example: Written) -> None:
    ledger = shown(ledger_of(example.text))
    claims = [claim for result in example.inputs.earlier.values() for claim in result.claims]
    for target, predictor in MISSINGNESS_FOUND:
        artifact_id = artifact_id_of("test:missingness", target, predictor)
        (claim,) = [claim for claim in claims if artifact_id in claim.citations]
        written = shown(target_sections(example.text, target))
        assert f"Rows missing {predictor} " in written, (target, predictor)
        estimate = text.number_text(abs(claim.estimate))
        low, high = (text.number_text(abs(bound)) for bound in claim.interval)
        assert estimate in written, (target, predictor)
        assert low in written and high in written, (target, predictor)
        assert text.number_text(claim.estimate) in ledger, (target, predictor)
    late = shown(target_sections(example.text, "late"))
    assert re.search(r"Rows missing distance_km_log are late [\d.,]+ points (more|less) often",
                     late)


def test_a_target_s_named_units_are_written_in_its_report(example: Written) -> None:
    # 0.2 ticket 19 Q16: the Run file names order_value's units, "dollars". (A model's
    # back-transform, "back to order_value's units", names its scale, not its units.)
    for key in ("ranked", "leads"):
        written = shown(part_of(example.text, "order_value", key))
        assert "dollars" in written and "in order_value's units" not in written


def test_a_ranked_line_says_where_its_test_and_the_rank_test_disagree(
        example: Written) -> None:
    ranked = part_of(example.text, "order_value", "ranked")
    summaries = [html.unescape(summary)
                 for summary in re.findall(r"<summary>(.*?)</summary>", ranked)]
    lines = {re.sub(r":.*", "", line): line for line in summaries}
    ranking = artifact_of(example.inputs, "table:tests-ranked-order_value").data
    titles = {test.name: test.title for test in suite_tests.TESTS}
    disagreeing = ranking[ranking["tests agree"].isin([False])]
    agreeing = ranking[ranking["tests agree"].isin([True])]
    assert len(disagreeing) >= 1 and len(agreeing) >= 1
    cutoff = intervals.level_text(intervals.significance_level_of(0.95))
    for row in disagreeing.to_dict("records"):
        line = lines[f"{row['rank']}. {row['predictor']}"]
        assert line.endswith(
            f"; {titles[row['test']]} and {titles[row['rank test']]} have original p-values "
            f"on opposite sides of the {cutoff} cutoff"), line
    for row in agreeing.to_dict("records"):
        assert "opposite sides" not in lines[f"{row['rank']}. {row['predictor']}"]
    assert (f"original p-value below the {cutoff} cutoff and one at or above it"
            in shown(ranked))
    assert "<th>p-value</th>" not in ranked and "<th>rank test p-value</th>" not in ranked
    row = disagreeing.iloc[0].to_dict()
    assert "opposite sides of the 1% cutoff" in report_explore_grid._ranked_line(
        row, False, 0.99)
    assert "below the 1% cutoff" in report_explore_grid._disagreements_sentence(
        [artifact_of(example.inputs, "table:tests-ranked-order_value")], 0.99)


def test_the_associations_are_drawn_and_collinearity_shows_its_pruning_decision(
        example: Written) -> None:
    assert "graph:associations-order_value" in part_of(example.text, "order_value",
                                                       "associations")
    collinearity = part_of(example.text, "order_value", "collinearity")
    features = part_of(example.text, "order_value", "features")
    assert 'id="proposal-prune_3a_order_5f_value' in features
    assert "table:condition-indices-order_value" in collinearity


def test_the_vif_caption_names_both_flags_its_table_writes(example: Written) -> None:
    # A VIF over 5 is flagged "over 5", and one of 10 or more is flagged "10 or more" (the
    # Statistics guide's VIF entry): the caption beside the flag column says both.
    caption = artifact_of(example.inputs, "table:collinearity-order_value").caption
    assert '"over 5"' in caption and '"10 or more"' in caption
    assert "pruning starts" in caption


# --- Models -----------------------------------------------------------------------------------


def test_every_model_s_misses_are_drawn_against_the_baseline_full_and_pruned(
        example: Written) -> None:
    models = part_of(example.text, "order_value", "models")
    assert "<b>graph:model-scores-order_value</b>" in models
    assert "of order_value by model, on the Validation part" in models
    for model in ("ols (full)", "ols (pruned)", "baseline (full)"):
        assert f"<title>{model}" in models
    assert "<title>quantile_p90" not in models
    assert "The pruned models read" in models


def test_the_models_say_once_that_their_overall_scores_are_weighted(example: Written) -> None:
    for target in TARGETS:
        models = part_of(example.text, target, "models")
        said = f"<p>{html.escape(steps_explore_model_rows.WEIGHTS_SENTENCE)}</p>"
        assert models.count(said) == 1, target
    scores = artifact_of(example.inputs, "table:model-scores-order_value")
    assert steps_explore_model_rows.WEIGHTS_SENTENCE in scores.caption


def test_no_model_is_ranked_by_a_mean_alone(example: Written) -> None:
    for target, measures in (("order_value", ("Median miss", "90th-percentile miss")),
                             ("late", ("AUC", "Calibration"))):
        models = part_of(example.text, target, "models")
        for measure in measures:
            assert measure in models
    # A number Target's mean errors sit beside its medians, which lead, and the page says why.
    models = shown(part_of(example.text, "order_value", "models"))
    assert models.index("median and 90th-percentile miss") < models.index(
        "mean absolute error")
    assert "so the medians lead" in models
    assert '#guide-why-no-mean-for-skewed-data"' in part_of(example.text, "order_value",
                                                                  "models")


def test_the_model_checks_show_their_reasons_and_decided_proposals_inline(
        example: Written) -> None:
    models = part_of(example.text, "order_value", "checks")
    assert 'id="proposal-model_3a_order_5f_value_3a_gamma_5f_regression"' in models
    # The models step waits for its Decisions (0.2 ticket 19, Q8), so no model Proposal is
    # left open: the run's accept_all at that stop accepted each one.
    assert "Open: waiting for its Decision" not in models
    assert "<b>Accepted in bulk, by run.accept_all(),</b>" in models
    # Every check of order_value proposes its model, channel's missing level taking its list to
    # 20 terms (elastic net's); late's random forest isn't.
    assert "<b>random_forest</b>, not proposed" in part_of(example.text, "late", "checks")
    assert "<code>order_value</code>" in models


# --- The leaderboard -------------------------------------------------------------------------


# The planted lone winner's sentence: the family holding slots 2 to 9 named, then the winner,
# the only one of its family in the top 10.
LONE_WINNER_SENTENCE = (r"boosted trees[^.]*slots 2 to 9[^.]*knn \(full\)[^.]*the only one of "
                        r"its family in the top 10, and may be tuned to these rows")


def with_leaderboard(inputs: StepInputs, artifact_id: str, board: pd.DataFrame) -> StepInputs:
    """A copy of `inputs` whose leaderboard `artifact_id` holds `board`, whichever step made
    it."""
    planted = copy.deepcopy(inputs)
    for step, result in planted.earlier.items():
        if artifact_id in [item.id for item in result.artifacts]:
            planted.earlier[step] = dataclasses.replace(result, artifacts=[
                dataclasses.replace(item, data=board) if item.id == artifact_id else item
                for item in result.artifacts])
            return planted
    raise AssertionError(f"no step made {artifact_id}")


def sized(board: pd.DataFrame) -> pd.DataFrame:
    """The planted leaderboard `board` with the models step's columns on each model's size,
    every model reading three Predictors."""
    return board.assign(predictor_count=3, size_group="3-4", best_with_fewer="",
                        score_with_fewer=np.nan)


def planted_models_part(example: Written,
                        candidates: list[tuple[str, str, float, float, float]], name: str,
                        size: int = 10) -> tuple[Written, str]:
    """The example's Report written again with order_value's leaderboard ranked from the
    planted `candidates` and the Run file's leaderboard at `size` slots, and the text of
    order_value's models part."""
    board = sized(segments.leaderboard_of(number_candidates(candidates), size=size,
                                          yes_no=False))
    planted = with_leaderboard(example.inputs, artifact_id_of("table:leaderboard",
                                                               "order_value"), board)
    planted.run_file["suite"]["leaderboard"] = size
    written = written_again(example, planted, name)
    return written, shown(part_of(written.text, "order_value", "models"))


def line_anchor(models: str, line: str) -> str:
    """The id of the element holding `line` in the models part's HTML `models`."""
    start = page.escaped_text(line.split(":", 1)[0]) + ":"
    assert start in models, "the line is in the models part"
    at = models.index(start)
    ids = re.findall(r'id="([^"]+)"', models[:at])
    assert ids, "the line has an anchor"
    return ids[-1]


def assert_each_table_marks_the_changed_model(written: Written, target: str,
                                              line: str) -> None:
    """`target`'s scores table and each of its leaderboards mark the model whose setting
    `line` says changed, linking to the line's one anchor on the page."""
    models = part_of(written.text, target, "models")
    anchor = line_anchor(models, line)
    assert written.text.count(f'id="{anchor}"') == 1, "one anchor on the whole page"
    scores_at = models.index(artifact_id_of("table:model-scores", target))
    assert f'href="#{anchor}"' in models[scores_at:], "the scores table marks it"
    for label in [label for name, label in LEADERBOARD_VIEWS if name == target]:
        board_at = models.index(artifact_id_of("table:leaderboard", target, label))
        assert f'href="#{anchor}"' in models[board_at:], f"the {label} leaderboard marks it"


def assert_the_models_part_opens_with_each_changed_setting(written: Written, target: str,
                                                          lines: list[str]) -> None:
    """`target`'s models part opens with one line for each changed setting, `lines`, and no
    other: a setting set to its default is not a change."""
    models = part_of(written.text, target, "models")
    read = shown(models)
    for line in lines:
        assert read.count(line) == 1, line
    assert read.count("set in the Run file.") == len(lines)
    scores = artifact_id_of("table:model-scores", target)
    assert models.index("set in the Run file.") < models.index(scores), "the part opens with it"


DEPTH_LINE = (f"{suite_models.model_row('shallow_tree').title}: depth 4 (default 3), "
              "set in the Run file.")


@pytest.fixture(scope="module")
def with_depth(example: Written) -> Written:
    """The small example's Report written again with the shallow tree's depth changed in its
    Run file: the small suite's one model with a setting."""
    planted = copy.deepcopy(example.inputs)
    planted.run_file["suite"]["settings"] = {"shallow_tree": {"depth": 4}}
    return written_again(example, planted, "with-depth.html")


# The full walk's Targets are the README tutorial's two; a Target of several classes, with a
# leaderboard per class, is held on the small walk by the next two tests.
def test_a_class_target_s_models_part_opens_with_its_changed_setting(
        with_depth: Written) -> None:
    assert_the_models_part_opens_with_each_changed_setting(with_depth, "priority", [DEPTH_LINE])


def test_each_class_s_leaderboard_marks_a_model_whose_setting_changed(
        with_depth: Written) -> None:
    assert_each_table_marks_the_changed_model(with_depth, "priority", DEPTH_LINE)


@pytest.mark.parametrize("target", TARGETS)
def test_each_target_s_models_show_its_leaderboard_and_each_family_s_best(
        example: Written, target: str) -> None:
    models = part_of(example.text, target, "models")
    labels = [""]
    if target == "priority":
        labels = ["Low", "Medium", "High"]
    for label in labels:
        board_id = artifact_id_of("table:leaderboard", target, label)
        assert board_id in models, "every candidate, in its Data packet table"
        board = artifact_of(example.inputs, board_id).data
        assert str(board["model"].iloc[0]) in shown(models)
        if board.loc[board["slot"] > 1, "tied_with_winner"].astype(bool).any():
            assert "tied with the winner" in shown(models)
            assert "the Validation part can't rank them" in shown(models)
    assert "each family's best" in shown(models).lower()
    assert '#guide-leaderboard"' in models


def test_a_planted_lone_winner_shows_its_ties_family_bests_and_its_sentence(
        example: Written) -> None:
    written, models = planted_models_part(example, LONE_WINNER, "lone-winner.html")
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    assert re.search(r"in the top 6, each model's interval overlaps the winner's; the "
                     r"Validation part can't rank them", models, re.IGNORECASE)
    assert models.count("tied with the winner") >= 5, "slots 2 to 6 each marked"
    assert re.search(LONE_WINNER_SENTENCE, models, re.IGNORECASE)
    assert "boosted 9" in models
    assert "forest a" in models, "the forests' best, past slot 10"
    assert "forest b" not in models, "slot 12, neither shown nor its family's best"


def test_a_winner_whose_family_holds_another_top_slot_gets_no_lone_winner_sentence(
        example: Written) -> None:
    # The winner's family holds slot 2 too, and no interval reaches the winner's.
    shared = [(model, "neighbours" if model == "boosted 2" else family, median, median - 0.05,
               median + 0.05) for model, family, median, _, _ in LONE_WINNER]
    written, models = planted_models_part(example, shared, "shared-family.html")
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    assert "may be tuned to these rows" not in models
    assert "can't rank them" not in models


def test_the_leaderboard_shows_as_many_slots_as_the_run_file_names(
        example: Written) -> None:
    written, models = planted_models_part(example, LONE_WINNER, "five-slots.html", size=5)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    assert "boosted 5" in models
    assert "boosted 6" not in models, "slot 6, past the 5 the Run file names"
    assert re.search(r"slots 2 to 5[^.]*the only one of its family in the top 5", models)


# --- The search beside the plain fit ----------------------------------------------------------


# What the Report says where the winner's gain over the plain fit has an interval holding 0:
# that no difference was shown, never that the two do as well (the user's answer of
# 2026-12-09, Q15).
NOT_CONFIRMED = "no difference was shown"
# Words that claim the two are equal, which an interval holding 0 doesn't show.
AS_GOOD = ("about as well", "just as good")
# What the Report says where the plain fit is clearly better on Confirmation.
PLAIN_FIT_BETTER = "the plain fit did better on the Confirmation part"


def with_search_gain(inputs: StepInputs, low: float, high: float) -> StepInputs:
    """A copy of `inputs` whose Confirmation step compares order_value's leaderboard winner
    with its best plain fit at a gain from `low` to `high`."""
    planted = copy.deepcopy(inputs)
    board = artifact_of(planted, artifact_id_of("table:leaderboard", "order_value")).data
    plain = board.loc[board["plain_fit"].astype(bool), "model"].iloc[0]
    gain_id = artifact_id_of(SEARCH_GAIN, "order_value")
    gain = ArtifactData(id=gain_id, kind="table", title="The search's gain over the plain fit",
                        caption="The winner's gain over the plain fit on Confirmation.",
                        n=100, data=pd.DataFrame([{
                            "winner": board["model"].iloc[0], "plain_fit": plain,
                            "measure": "median_error", "gain": (low + high) / 2,
                            "gain_low": low, "gain_high": high}]))
    confirmation = planted.earlier["confirmation"]
    kept = [item for item in confirmation.artifacts if item.id != gain_id]
    planted.earlier["confirmation"] = dataclasses.replace(confirmation,
                                                          artifacts=[*kept, gain])
    return planted


def written_with_search_gain(example: Written, low: float, high: float, folder: Path
                            ) -> Written:
    """The Report written in `folder` from `with_search_gain(example.inputs, low, high)`,
    beside a copy of the example's Data packet holding the planted gain: the walks run with
    the search off, so their Confirmation writes no gain of its own."""
    planted = with_search_gain(example.inputs, low, high)
    return publish_example(example, planted, folder)


def test_a_search_gain_whose_interval_includes_0_is_said_not_confirmed(
        example: Written, tmp_path: Path) -> None:
    written = written_with_search_gain(example, -0.4, 0.9, tmp_path)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    confirmation = shown(part_of(written.text, "order_value", "confirmation"))
    assert NOT_CONFIRMED in confirmation
    # A size with no sign beside a signed interval read as outside it (0.6's ticket 30).
    assert "scored 0.25 lower in median error" in confirmation
    assert "interval from 0.4 higher to 0.9 lower" in confirmation
    assert "Checked on Confirmation" in confirmation


def test_a_confirmed_search_gain_says_nothing_of_the_plain_fit_doing_as_well(
        example: Written) -> None:
    written = written_again(example, with_search_gain(example.inputs, 0.2, 0.9),
                            "gain-confirmed.html")
    assert NOT_CONFIRMED not in shown(part_of(written.text, "order_value", "confirmation"))


def test_a_search_gain_holding_0_claims_no_equality(example: Written) -> None:
    written = written_again(example, with_search_gain(example.inputs, -0.4, 0.9),
                            "gain-unconfirmed.html")
    confirmation = shown(part_of(written.text, "order_value", "confirmation"))
    assert NOT_CONFIRMED in confirmation
    assert not any(words in confirmation for words in AS_GOOD), confirmation


def test_a_plain_fit_clearly_better_on_confirmation_gets_its_own_sentence(
        example: Written) -> None:
    written = written_again(example, with_search_gain(example.inputs, -0.9, -0.2),
                            "plain-fit-better.html")
    confirmation = shown(part_of(written.text, "order_value", "confirmation"))
    assert PLAIN_FIT_BETTER in confirmation, confirmation
    assert NOT_CONFIRMED not in confirmation


def test_the_leaderboard_shows_each_candidate_s_stage_choices_and_the_plain_fit(
        example: Written) -> None:
    candidates = number_candidates(LONE_WINNER)
    candidates["plain_fit"] = candidates["model"] == "ols (full)"
    for stage in search.stage_options_of("numeric"):
        candidates[stage] = "plain fit's"
    candidates["interactions"] = ["0" if plain else "10" for plain in candidates["plain_fit"]]
    board = sized(segments.leaderboard_of(candidates, size=10, yes_no=False))
    planted = with_leaderboard(example.inputs, artifact_id_of("table:leaderboard",
                                                               "order_value"), board)
    written = written_again(example, planted, "stage-choices.html")
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    models = part_of(written.text, "order_value", "models")
    after = models[models.index("The leaderboard of"):]
    top = after[after.index("<table"):after.index("</table>")]
    assert re.search(r"<th[^>]*>\s*interactions\s*</th>", top), "a stage's choice"
    assert "plain fit" in shown(top), "the plain fit's row, marked"


# --- The search's path: what was tried, and why the winner won --------------------------------


# The sentence on choosing the best of many candidates on Validation, with its count.
WINNERS_CURSE = ("Choosing the best of {count} candidates on the Validation part flatters its "
                 "score there; the Confirmation part's score, checked once, is the fair one.")
# The planted path of order_value's search: each stage's options, the scores each stand-in
# had there and its choice, the halving's rounds, and the best score by fits spent.
PLANTED_STAGES = {"rote_features": (["off", "on"], {"ols": "on", "gradient_boosting": "off"}),
                  "interactions": (["0", "10", "25"], {"ols": "10", "gradient_boosting": "0"}),
                  "predictors": (["full", "pruned"], {"ols": "pruned",
                                                      "gradient_boosting": "full"})}
PLANTED_RUNGS = [("ols", 1, 6, 2), ("ols", 2, 2, 1), ("ols", 3, 1, 0),
                 ("gradient_boosting", 1, 9, 3), ("gradient_boosting", 2, 3, 1),
                 ("gradient_boosting", 3, 1, 0)]
PLANTED_CANDIDATES = 15


def path_part(text: str, target: str) -> str:
    """The search path on the Model selection Topic."""
    return part_of(text, target, "search")


def tables_in(part: str) -> list[str]:
    """Each table's HTML in `part`."""
    return re.findall(r"<table\b.*?</table>", part, re.DOTALL)


def cells_of(row: str) -> list[str]:
    """Each cell's shown text in one table row's HTML."""
    return [shown(cell).strip() for cell in re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", row,
                                                       re.DOTALL)]


def rows_of(table: str) -> list[list[str]]:
    """Each row of `table` as its cells' shown text."""
    return [cells_of(row) for row in re.findall(r"<tr\b.*?</tr>", table, re.DOTALL)]


def path_artifacts(target: str, past_budget: str | None) -> list[ArtifactData]:
    """The planted path of `target`'s search, as the models step would make it."""
    trials = [{"stage": stage, "option": option, "stand_in": stand_in,
               "validation_score": 10.0 - place, "validation_low": 9.0 - place,
               "validation_high": 11.0 - place, "chosen": choices[stand_in] == option,
               "same_list_as": "", "predictors": "amount, site",
               "rote_features_left_out": False, "components": None,
               "predictor_count": 5 - place if stage == "predictors" else None}
              for stage, (options, choices) in PLANTED_STAGES.items()
              for stand_in in choices for place, option in enumerate(options)]
    rungs = pd.DataFrame(PLANTED_RUNGS, columns=["model", "rung", "entered", "went_on"])
    path = pd.DataFrame({"fits_spent": [1, 2, 4, 8, 15, 21],
                         "best_validation_score": [12.0, 11.0, 9.5, 9.5, 8.25, 8.0]})
    return [
        ArtifactData(id=artifact_id_of(STAGES_TABLE, target), kind="table",
                     title="The search's stages", caption="Each option each stand-in tried.",
                     n=100, data=pd.DataFrame(trials)),
        ArtifactData(id=artifact_id_of(RUNGS_TABLE, target), kind="table",
                     title="The halving's rounds", caption="Candidates in each round.",
                     n=100, data=rungs),
        ArtifactData(id=artifact_id_of(PATH_TABLE, target), kind="table",
                     title="The best score so far", caption="By fits spent.", n=100, data=path),
        ArtifactData(id=artifact_id_of(SEARCH_PROFILE, target), kind="test result",
                     title="The search", caption="Its candidates and budget.", n=100,
                     data={"candidates": PLANTED_CANDIDATES, "past_budget": past_budget,
                           "training_rows": 9_000, "emptied_lists": []})]


def written_with_path(example: Written, folder: Path, past_budget: str | None = None, *,
                      skipped: str | None = None
                      ) -> Written:
    """The Report written in `folder` from the example's inputs with order_value's search path
    planted in its models step, beside a copy of the example's Data packet holding it: the
    walks run with the search off, so they make no path of their own."""
    planted = copy.deepcopy(example.inputs)
    made = path_artifacts("order_value", past_budget)
    if skipped is not None:
        stages, _, _, profile = made
        made[0] = dataclasses.replace(stages, data=stages.data.drop(index=0))
        profile.data["skipped"] = [skipped]
    models = planted.earlier["models"]
    planted.earlier["models"] = dataclasses.replace(models,
                                                    artifacts=[*models.artifacts, *made])
    return publish_example(example, planted, folder)


def assert_stage_tables(part: str, stages: dict[str, tuple[list[str], set[str]]]) -> None:
    """Each stage of `stages` (its options, and the options chosen) has a table of its own in
    `part`, every option a row and each choice marked "(frozen)"."""
    tables = tables_in(part)
    for stage, (options, chosen) in stages.items():
        found = [table for table in tables
                 if all(any(option in cells for cells in rows_of(table)) or
                        any(f"{option} (frozen)" in cells for cells in rows_of(table))
                        for option in options)]
        assert found, stage
        assert any(all(any(f"{option} (frozen)" in cells for cells in rows_of(table))
                       for option in chosen) for table in found), stage
    assert len(tables) >= len(stages) + 1, "one table per stage, and the halving's"


def assert_rung_rows(part: str, rungs: list[tuple[str, int, int, int]]) -> None:
    """Every round of `rungs`, a model's candidates entering it and going on, is a row of one
    of `part`'s tables."""
    rows = [cells for table in tables_in(part) for cells in rows_of(table)]
    for model, rung, entered, went_on in rungs:
        assert any(any(model in cell for cell in cells) and str(rung) in cells and
                   str(entered) in cells and str(went_on) in cells for cells in rows), (
            model, rung)


def assert_path_graph(part: str) -> None:
    """`part` draws the best Validation score so far against the fits spent."""
    assert re.search(r'<svg[^>]*class="chart[^"]*"', part), "the graph, drawn"
    assert "Best Validation score so far by scores asked for" in shown(part)


def test_the_search_s_path_shows_each_stage_the_rungs_the_graph_and_the_count(
        example: Written, tmp_path: Path) -> None:
    written = written_with_path(example, tmp_path)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    part = path_part(written.text, "order_value")
    assert_stage_tables(part, {stage: (options, set(choices.values()))
                               for stage, (options, choices) in PLANTED_STAGES.items()})
    assert_rung_rows(part, PLANTED_RUNGS)
    assert_path_graph(part)
    assert WINNERS_CURSE.format(count=PLANTED_CANDIDATES) in " ".join(shown(part).split())
    assert "past its budget" not in shown(part)


def test_the_search_path_distinguishes_tried_options_from_scored_ones(
        example: Written, tmp_path: Path) -> None:
    skipped = "ols had no Validation score with option off at the rote features stage."
    written = written_with_path(example, tmp_path, skipped=skipped)
    path = " ".join(shown(path_part(written.text, "order_value")).split())
    assert skipped in path
    assert "It scored each option" not in path
    assert "Each rote features option's Validation score" not in path
    assert "15 candidates" in path


def searched_path_of(inputs: StepInputs) -> str:
    """The search's path as Model selection writes it after the models step of `inputs`."""
    inputs.earlier["models"] = searched(inputs)
    predictors = inputs.run_file["objective"]["targets"][0]["predictors"]
    _, path = report_explore.model_selection(inputs, report.links_of(inputs, predictors))
    return path.finding


def rows_by_option(table: str) -> dict[str, list[str]]:
    """The first row of each option in a stage's `table`, its choice's mark left out."""
    rows = {}
    for cells in rows_of(table):
        if len(cells) > 1:
            rows.setdefault(cells[1].removesuffix(" (frozen)"), cells)
    return rows


def sentences_of(part: str) -> list[str]:
    """Each sentence `part` shows."""
    return re.split(r"(?<=[.])\s+", flat_text_of(part))


def assert_says_best_of(part: str, lists: int) -> None:
    """`part` says once that a choice is the best of `lists` different lists, so its score
    flatters it and Confirmation is the check."""
    (said,) = [sentence for sentence in sentences_of(part) if "different lists" in sentence]
    assert re.search(rf"\b{lists}\b", said), said
    assert "Confirmation" in said, said


def test_the_predictors_table_says_what_each_list_is_holds_and_shares(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    signals = ["signal_0", "signal_1", "signal_2"]
    planted_screens(monkeypatch, {"mutual_information": signals, "relief": signals,
                                  "stability": ["signal_2"]}, unconverged_fits=1_234)
    monkeypatch.setattr(screens, "STABILITY_ROWS", 97)
    part = searched_path_of(with_test_grid(yes_no_list_study(tmp_path)))
    (table,) = [table for table in tables_in(part) if "mutual_information" in shown(table)]
    rows = rows_by_option(table)
    assert "43" in rows["full"]
    assert "3" in rows["mutual_information"] and "relief" in rows["mutual_information"]
    assert "1" in rows["stability"]
    assert "<code>stability</code>: signal_2" in part, "each list's Predictors, to open"
    assert "relief" not in rows, "one fit, one row"
    for entry in ("mutual-information", "relieff", "stability-selection"):
        assert f'href="#guide-{entry}"' in part, entry
    said = sentences_of(part)
    assert any("grid" in sentence and re.search(r"\bkept no", sentence) for sentence in said)
    # Elastic net fits a number Target alone: it didn't run here, which isn't keeping nothing.
    about_elastic_net = [sentence for sentence in said if "elastic_net" in sentence]
    assert any("number Target" in sentence for sentence in about_elastic_net)
    # What to know of how stability selection ran: its sample, and the fits that hadn't settled.
    assert any("97" in sentence and "sample" in sentence for sentence in said)
    assert any("1,234" in sentence and "converged" in sentence for sentence in said)
    assert_says_best_of(part, 3)


def list_trials(tries: list[tuple[str, str, float, bool]]) -> pd.DataFrame:
    """A predictors stage's trials: each stand-in, option, Validation score and choice."""
    return pd.DataFrame([{"stand_in": stand_in, "option": option, "validation_score": score,
                          "chosen": chosen} for stand_in, option, score, chosen in tries])


def test_a_long_list_s_predictors_are_named_up_to_a_bound_beside_the_file_with_them_all(
        ) -> None:
    stages = path_artifacts("order_value", None)[0]
    names = [f"measure_{place:02}" for place in range(21)]
    rows = stages.data.iloc[:1].assign(predictors=", ".join(names))
    listed = report_explore_leaderboards._listed_predictors_html(stages, rows)
    assert "measure_19 and more" in listed and "measure_20" not in listed
    assert packet_path_of(stages, "packet")[0] in listed


def test_the_notes_on_a_list_s_choice_say_what_each_model_s_choice_rests_on() -> None:
    notes = " ".join(report_explore_leaderboards._list_choice_notes(list_trials([
        ("ols", "full", 1.0, True), ("ols", "relief", 2.0, False),
        ("gradient_boosting", "full", 3.0, False), ("gradient_boosting", "relief", 2.0, True),
        ("gradient_boosting", "stability", 2.0, False)])))
    assert "ols kept the full list (every Predictor)" in notes
    assert "For gradient_boosting, the lists relief and stability score the same" in notes
    assert "The list gradient_boosting took was chosen from 3 different lists" in notes


def test_the_best_of_several_isn_t_said_where_every_model_kept_every_predictor() -> None:
    notes = " ".join(report_explore_leaderboards._list_choice_notes(list_trials([
        ("ols", "full", 1.0, True), ("ols", "relief", 2.0, False)])))
    assert "kept the full list" in notes and "different lists" not in notes


def test_the_path_shows_knn_s_own_lists_in_a_table_with_its_reason_under_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    planted_screens(monkeypatch, {})
    recorded = recorded_search(monkeypatch)
    part = searched_path_of(mixed_study(tmp_path))
    (stage,) = [stage for stage in recorded.stages if stage.stage == search.NEIGHBOUR_STAGE]
    (table,) = [table for table in tables_in(part) if "reduced" in shown(table)]
    rows = rows_by_option(table)
    assert set(stage.options) <= set(rows)
    for trial in stage.trials:
        assert text.number_text(trial.validation_score) in rows[trial.option], trial.option
    assert "reduced (frozen)" in shown(table)
    assert "components" in rows_of(table)[0]
    kept = rows["reduced"][rows_of(table)[0].index("components")]
    assert 2 <= int(kept) <= 4, "three planted dimensions"
    (comparison,) = stage.comparisons
    before, under = part.split(table)
    assert comparison.reason in flat_text_of(under)
    assert comparison.reason not in flat_text_of(before)
    assert_says_best_of(under, len(stage.options))


def gated_search_sections(folder: Path, **study: object) -> tuple[list[str], str]:
    """The Model selection sections of a searched `gate_study` made with `study`, as HTML, and
    the text they show."""
    inputs = gate_study(folder, **study)
    if study.get("kind") == "boolean":
        inputs.run_file["suite"]["only"] = ["logit"]
    inputs.earlier["models"] = searched(inputs)
    sections = report_explore.model_selection(inputs, report.links_of(inputs,
                                                                      ["staff", "load"]))
    findings = [section.finding for section in sections]
    return findings, flat_text_of("\n".join(findings))


@pytest.mark.parametrize(("kind", "measure"), [("numeric", "median absolute error"),
                                               ("boolean", "Brier score")])
def test_a_search_on_weak_evidence_says_so_and_that_it_ran_anyway(
        tmp_path: Path, kind: str, measure: str) -> None:
    findings, text = gated_search_sections(tmp_path, kind=kind)
    assert "search stopped" not in text
    evidence = text[re.search(r"[^.]*\bthe search ran anyway\b", text).start():]
    for told in (measure, "baseline", "linear fit", "nearest-neighbour fit", "99 shuffles",
                 f"seed {steps_explore.SEED}", "p = ", "can miss"):
        assert told in evidence, told
    assert ("dollars" in evidence) == (kind == "numeric"), "a number Target's own unit"
    assert 'href="#guide-target-gate"' in "".join(findings)
    assert "Best Validation score so far by scores asked for" in text, "beside its path"


@pytest.mark.parametrize(("study", "said"), [
    ({"signal": 2.0}, "The Target gate found evidence that something predicts value."),
    ({"unit_rows": 160, "one_value_a_unit": True}, "The Target gate could not check value.")])
def test_a_search_that_goes_ahead_says_what_the_gate_found_beside_its_path(
        tmp_path: Path, study: dict[str, object], said: str) -> None:
    findings, text = gated_search_sections(tmp_path, **study)
    assert said in text
    assert "Best Validation score so far by scores asked for" in text
    assert 'href="#guide-target-gate"' in "".join(findings)


def ruled_out_section(inputs: StepInputs) -> tuple[str, str]:
    """The section "What explore left out" of Model selection after the models step of
    `inputs`, as HTML and as the text it shows."""
    inputs.earlier["models"] = searched(inputs)
    predictors = inputs.run_file["objective"]["targets"][0]["predictors"]
    sections = report_explore.model_selection(inputs, report.links_of(inputs, predictors))
    (found,) = [section for section in sections if section.label == "What explore left out"]
    markup = "".join([found.finding, found.graph, found.how_we_know, found.detail])
    return markup, flat_text_of(markup)


def test_the_report_gives_every_predictor_s_class_evidence_and_the_lists_tried(
        tmp_path: Path) -> None:
    inputs = near_copies_study(tmp_path)
    markup, text = ruled_out_section(inputs)
    models = inputs.earlier["models"]
    record = record_of(models)
    (table,) = [table for table in tables_in(markup) if "noise_39" in shown(table)
                and "signal_0" in shown(table) and "redundant" in shown(table)]
    rows = {cells[0]: cells for cells in rows_of(table)}
    for name, row in record.iterrows():
        cells = " ".join(rows[name])
        if not row["in_pick"]:
            assert row["kind"] in cells, name
        if pd.notna(row["partner"]):
            assert row["partner"] in cells, name
    for question in ("association", "contribution", "reliance"):
        assert any(question in cell for cell in " ".join(rows_of(table)[0]).lower().split()), (
            question)
    # 46 rows are more than a long table shows: it is folded under a sentence of its counts.
    before = markup[:markup.index(table)]
    assert before.count("<details") > before.count("</details>")
    counts = record["kind"].value_counts()
    opening = flat_text_of(before)
    assert re.search(rf"\b{counts['noise']}\b[^.]*\bnoise\b", opening), opening
    assert re.search(rf"\b{counts['redundant']}\b[^.]*\bredundant\b", opening), opening
    # The gate's p, then each list with its size.
    assert "p = " in text or "p < " in text
    (cycle,) = path_item(models, RULED_OUT)["cycles"]
    listed = [cells for table in tables_in(markup) for cells in rows_of(table)]
    for name, predictors in cycle["lists"].items():
        assert any(name in cells and str(len(predictors)) in cells for cells in listed), name
    for entry in ("redundant-predictor", "interaction-information"):
        assert f'href="#guide-{entry}"' in markup, entry
    # Where each answer's evidence is: the Training associations and the pick's Model card.
    # The associations are on another Topic's page, so they are cited: a link to a Target's
    # section must be to one of this page's own, or publishing refuses the Report.
    assert 'data-artifact="table:tests-ranked-value"' in markup
    assert "#target-" not in markup
    pick = board_in(models).iloc[0]["model"]
    assert f'href="#card:{card_id_of("value", pick)}"' in markup
    assert "0.5" in text, "the change in how a result is chosen, stated where it is read"


def test_the_report_names_each_dropped_model_with_its_interval(tmp_path: Path) -> None:
    inputs = product_study(tmp_path)
    inputs.run_file["suite"]["rounds"] = "one"
    markup, said = ruled_out_section(inputs)
    (ols,) = [row for row in path_item(inputs.earlier["models"], RULED_OUT)["models"]
              if row["dropped"]]
    assert ols["model"] == "ols"
    for value in (ols["fit"], *(text.number_text(ols[name])
                                for name in ("gain", "gain_low", "gain_high"))):
        assert value in said, value
    # Each kept model's importance is evidence for the record, so its card is linked.
    for kept in path_item(inputs.earlier["models"], RULED_OUT)["models"]:
        link = f'href="#card:{card_id_of("value", kept["fit"])}"'
        assert (link in markup) is not kept["dropped"], kept["fit"]
    assert not re.search(r"\bround [34]\b", said, re.IGNORECASE), "no numbered round"
    # Each Data packet file the section links is one the step's Artifacts are saved as.
    linked = set(re.findall(rf'href="({PACKET_FOLDER}/[^"]+)"', markup))
    saved = {file for step in inputs.earlier.values() for artifact in step.artifacts
             for file in packet_path_of(artifact, PACKET_FOLDER)}
    assert f"{PACKET_FOLDER}/profile/ruled-out-value.json" in linked
    assert linked <= saved


def test_a_report_with_what_the_rounds_ruled_out_publishes(example: Written,
                                                           tmp_path: Path) -> None:
    """Publishing checks each link the section makes. The small walks run with the search off,
    so what a small search's rounds made is planted in the example's models step."""
    study = product_study(tmp_path)
    study.run_file["suite"]["rounds"] = "one"
    made = searched(study)
    planted = copy.deepcopy(example.inputs)
    models = planted.earlier["models"]
    ruled_out = copy.deepcopy(path_item(made, RULED_OUT))
    best = board_in(models, "order_value").iloc[0]["model"]
    for compared in ruled_out["models"]:
        compared["fit"] = best
    # Whether two lists are compared can turn on the last digits a computer gives, so plant one.
    ruled_out["list_comparisons"] = [
        {"cycle": 1, "model": "ols", "alternative_list": "relief", "current_list": "full",
         "gain": 0.5, "gain_low": -0.1, "gain_high": 1.1, "differing_predictor_count": 2}]
    added = [dataclasses.replace(item, id=artifact_id_of(RULED_OUT, "order_value"),
                                 data=ruled_out)
             if item.id == artifact_id_of(RULED_OUT, "value") else
             dataclasses.replace(item, id=item.id.replace("-value", "-order_value"))
             for item in made.artifacts
             if item.id in {artifact_id_of(prefix, "value")
                            for prefix in (RULED_OUT, PREDICTOR_RECORD, STAGES_TABLE)}]
    planted.earlier["models"] = dataclasses.replace(models,
                                                    artifacts=[*models.artifacts, *added])
    written = publish_example(example, planted, tmp_path / "published")
    assert "What explore left out" in written.text
    assert "packet/profile/ruled-out-order_value.json" in written.text


def test_the_section_on_what_was_left_out_gives_a_weak_target_s_p_and_every_predictor(
        tmp_path: Path) -> None:
    inputs = gate_study(tmp_path)
    inputs.run_file["suite"]["rounds"] = "one"
    _, text = ruled_out_section(inputs)
    (gate_text,) = re.findall(r"Before the search, the Target gate(?:[^.]|\.\d)*\.", text)
    assert "p = " in gate_text
    assert "ran anyway" in gate_text and "stopped" not in text
    assert "staff" in text and "load" in text


def test_the_report_has_nothing_ruled_out_where_the_rounds_are_off(tmp_path: Path) -> None:
    inputs = gate_study(tmp_path, signal=2.0)
    inputs.run_file["suite"]["rounds"] = "off"
    inputs.earlier["models"] = searched(inputs)
    sections = report_explore.model_selection(inputs, report.links_of(inputs,
                                                                      ["staff", "load"]))
    assert "What explore left out" not in [section.label for section in sections]


def test_a_refused_fit_is_explained_in_the_comparison_search_and_card(tmp_path: Path) -> None:
    inputs = class_study(tmp_path, noise=0.0)
    inputs.run_file["suite"].update(only=["multinomial_logit", "shallow_tree"], rounds="off")
    inputs.earlier["models"] = searched(inputs)
    links = report.links_of(inputs, ["staff", "site"])
    comparison, path = report_explore.model_selection(inputs, links)
    search_text = shown(path.finding)
    assert "log loss across all classes" in search_text
    assert "only for this stand-in" in search_text
    assert "plain fit can still rank" in search_text
    models = shown(comparison.finding)
    assert "Every model is fitted on the Training part and scored" not in models
    assert "multinomial_logit (full) has no rank" in models
    logit = links.artifacts[card_id_of("value", "multinomial_logit (full)")]
    card = shown(report_explore_cards.card_html(logit, links, "categorical"))
    assert "Permutation importance was not measured" in card
    assert "did not save this fit for prediction" in card


def test_a_search_past_its_budget_says_so_in_its_path(example: Written, tmp_path: Path) -> None:
    budget_warning = search.past_budget_warning(2.0, 600.0)
    written = written_with_path(example, tmp_path, past_budget=budget_warning)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    assert budget_warning in " ".join(shown(path_part(written.text, "order_value")).split())


def test_segment_gaps_are_drawn_as_dots_for_every_view(example: Written) -> None:
    for target, views in (("order_value", 1), ("late", 1), ("priority", 3)):
        segments = part_of(example.text, target, "segments")
        graphs = re.findall(r'<svg[^>]*class="chart dots segment-gaps"[^>]*>.*?</svg>',
                            segments, re.DOTALL)
        assert len(graphs) == views, target
        for graph in graphs:
            assert "<rect" not in graph
            assert 'class="dot' in graph


def with_period_segment_columns(example: Written, columns: list[str]) -> StepInputs:
    """The example Report's inputs with saved Segment roles for its number Target."""
    earlier = dict(example.inputs.earlier)
    step = earlier["segments_and_leads"]
    artifacts = [dataclasses.replace(item, data=item.data | {"period_columns": columns})
                 if item.id == "profile:segments-order_value" else item
                 for item in step.artifacts]
    earlier["segments_and_leads"] = dataclasses.replace(step, artifacts=artifacts)
    return dataclasses.replace(example.inputs, earlier=earlier)


def test_an_explore_report_without_period_segments_is_unchanged_byte_for_byte(
        example: Written) -> None:
    # The rebuild reads the run log from its own folder's packet, and the models' weights
    # from its models folder, as a run's Report does.
    run_folder = example.report_file.parent
    packet = run_folder / "no-period" / PACKET_FOLDER
    packet.mkdir(parents=True)
    shutil.copy(run_folder / PACKET_FOLDER / LOG_FILE, packet)
    shutil.copytree(run_folder / MODELS_FOLDER, run_folder / "no-period" / MODELS_FOLDER)
    rendered = written_again(example, with_period_segment_columns(example, []), "no-period")
    original = report_checks.publication_folder(example.report_file.parent)
    rebuilt = report_checks.publication_folder(rendered.report_file.parent)

    def stable_pages(folder: Path) -> dict[str, bytes]:
        pages = {path.name: path.read_bytes() for path in folder.glob("*.html")}
        pages["library.html"] = report_checks.checked_generation_metrics(
            pages["library.html"].decode(), folder).encode()
        return pages

    assert stable_pages(original) == stable_pages(rebuilt)


def test_the_segments_report_explains_the_period_set_s_outside_level(example: Written) -> None:
    inputs = with_period_segment_columns(example, ["period"])
    rendered = written_again(example, inputs, "period").text
    section = part_of(rendered, "order_value", "segments")
    assert "Each level of a selected Period column is a separate Segment." in section
    assert "<code>outside</code> holds rows the saved Period set left without an assigned" in (
        section)
    assert "Each level of a selected Period column" not in part_of(rendered, "late", "segments")


def test_segments_under_the_floors_are_named_as_using_the_overall_model(
        example: Written) -> None:
    segments = part_of(example.text, "order_value", "segments")
    best = artifact_of(example.inputs, "table:best-models-order_value").data
    overall = best.loc[best["segment"] == "overall", "best_model"].iloc[0]
    assert f"use the overall model, {html.escape(overall)}" in segments
    unranked = best.loc[~best["ranked"] & (best["segment"] != "overall"), "segment"]
    assert html.escape(str(unranked.iloc[0]), quote=True) in segments


def test_each_lead_reads_in_ticket_21_s_wording_with_the_share_its_columns_close(
        example: Written) -> None:
    leads_part = part_of(example.text, "order_value", "leads")
    leads = artifact_of(example.inputs, "table:leads-order_value").data
    assert len(leads) >= 1
    opening = wording.LEAD_OPENING.split("{segment}")[0]
    for row in leads.to_dict("records"):
        assert row["sentence"].startswith(f"Partial Lead {opening}")
        assert row["sentence"].endswith(wording.LEAD_CLOSING)
        # The Leads part says what "Partial Lead" means (report-readability build 14).
        shown = row["sentence"].replace(wording.PARTIAL_LEAD, wording.PARTIAL_LEAD_SHOWN, 1)
        assert html.escape(shown, quote=True) in leads_part
    blocks = re.findall(r'<div class="lead numbers">(.*?)</div>', leads_part, re.DOTALL)
    assert len(blocks) == len(leads)
    first = leads.iloc[0]
    share = page.number_text(first["gap_closed_by_columns"])
    assert f"Share of the gap the columns close: {share}" in blocks[0]
    for block, problems in zip(blocks, leads["data_problems"], strict=True):
        said = "The data checks found no problem here."
        if isinstance(problems, str) and problems:
            said = f"Data problems: {html.escape(problems, quote=True)}"
        assert said in block
    assert "No Lead for late" in part_of(example.text, "late", "leads")


def test_the_confirmation_part_shows_its_openings_scores_and_claims(example: Written) -> None:
    for target in TARGETS:
        confirmation = part_of(example.text, target, "confirmation")
        opened = f"The Confirmation part was opened once for {target}"
        assert opened in confirmation
        assert f"graph:confirmation-scores-{target}" in confirmation
        sentences = re.findall(r"On the Confirmation part, [^<]*", confirmation)
        claims = [sentence for sentence in sentences if " predicts " in sentence]
        assert claims
        assert all(opened in claim for claim in claims)
        assert '#guide-skill-against-baseline"' in confirmation
        scored_on = rf"of {target}[^<]* by model, on the (\w+) part"
        assert set(re.findall(scored_on, confirmation)) == {"Confirmation"}
    assert "graph:segments-confirmation-order_value" in part_of(example.text, "order_value",
                                                                "confirmation")


def test_a_target_of_classes_shows_each_model_s_confusion_matrix_on_both_parts(
        example: Written) -> None:
    for target in ("late", "priority"):
        models = part_of(example.text, target, "evaluation")
        scores = artifact_of(example.inputs, f"table:model-scores-{target}").data
        for model in scores["model"].unique():
            assert f"<b>{artifact_id_of('table:confusion', target, model)}</b>" in models
        assert "most likely class" in models
        for entry in ("confusion-matrix", "accuracy-and-balanced-accuracy",
                      "precision-recall-f1", "log-loss"):
            assert f'#guide-{entry}"' in models, (target, entry)
        comparison = part_of(example.text, target, "models")
        for measure in ("balanced_accuracy", "precision", "recall", "f1", "log_loss"):
            assert f">{measure}<" in comparison, (target, measure)
        confirmation = part_of(example.text, target, "confirmation")
        assert f"<b>table:confirmation-confusion-{target}-" in confirmation
        assert "error-percentiles" not in models + confirmation


def test_a_number_target_shows_its_mean_errors_r_squared_and_error_distributions(
        example: Written) -> None:
    models = part_of(example.text, "order_value", "evaluation")
    comparison = part_of(example.text, "order_value", "models")
    for measure in ("mean_absolute_error", "root_mean_squared_error", "r_squared"):
        assert f">{measure}<" in comparison
    for entry in ("mae-and-rmse", "r-squared", "error-distribution", "freedman-diaconis-bins"):
        assert f'#guide-{entry}"' in models, entry
    assert "<b>table:error-percentiles-order_value</b>" in models
    best = artifact_of(example.inputs, "table:best-models-order_value").data
    for model in best["best_model"].unique():
        graph = artifact_id_of("graph:error-bins", "order_value", model)
        assert f"<b>{graph}</b>" in models
    assert "Freedman–Diaconis" in shown(models)
    confirmation = part_of(example.text, "order_value", "confirmation")
    assert "<b>table:confirmation-error-percentiles-order_value</b>" in confirmation
    assert "<b>graph:confirmation-error-bins-order_value-" in confirmation
    assert "confusion" not in models + confirmation


def test_the_chosen_models_scores_are_marked_checked_on_confirmation_never_primary(
        example: Written) -> None:
    for target in TARGETS:
        confirmation = part_of(example.text, target, "confirmation")
        assert '<span class="badge checked">Checked on Confirmation</span>' in confirmation
        assert "badge primary" not in confirmation
        assert "a primary claim" not in confirmation


# --- The Test ledger, numbers and escaping ----------------------------------------------------


def _tested_predictor_claims(example: Written) -> list[tuple[Claim, LedgerEntry]]:
    """The grid's main tests, named tests, and missingness findings that give p-values."""
    result = example.inputs.earlier["predictors_against_targets"]
    by_artifact = {entry.artifact_id: entry for entry in result.ledger_entries
                   if entry.adjusted_p_value is not None or
                   ((entry.artifact_id or "").startswith("test:named-") and
                    pd.notna(entry.p_value))}
    return [(claim, by_artifact[citation]) for claim in result.claims
            for citation in claim.citations if citation in by_artifact]


def test_the_example_s_tested_predictor_claims_link_their_own_p_values(
        example: Written) -> None:
    root = report_checks.tree_of(example.text)
    tested = _tested_predictor_claims(example)
    assert {entry.family for _, entry in tested} == {"declared", "exploratory"}
    assert any(entry.artifact_id.startswith("test:missingness-") for _, entry in tested)
    assert any(entry.artifact_id.startswith("test:named-") for _, entry in tested)
    assert all(claim.ledger_id for claim, _ in tested)
    assert len({claim.ledger_id for claim, _ in tested}) == len(tested)
    for claim, entry in tested:
        blocks = claim_blocks_of(root, claim.text)
        assert blocks, claim.text
        for block in blocks:
            assert_claim_ledger_row(root, block, entry)
            if entry.adjusted_p_value is not None:
                adjustment = (r"after Holm's adjustment over [\d,]+ declared hypothes(?:is|es)"
                              if claim.primary else r"after Benjamini-Hochberg over [\d,]+ "
                              r"tests?")
                assert re.search(adjustment, report_checks.text_of(block))


def test_a_test_of_a_found_segment_has_a_claim_with_its_p_values(example: Written) -> None:
    result = example.inputs.earlier["segments_and_leads"]
    root = report_checks.tree_of(example.text)
    summary = overview(example.text)
    assert 'href="segments_and_leads.html"' in summary
    segment_tests = shown(part_of(example.text, "order_value", "segments"))
    assert "all rows on this part, including the Segment" in segment_tests
    assert "The test asks whether the Segment's share is higher." in segment_tests
    links = report.links_of(example.inputs, [])
    blocks = _segment_claim_blocks(root, links, example.inputs)
    assert blocks
    found_tests = {}
    for artifact in result.artifacts:
        if not artifact.id.startswith("table:segments-"):
            continue
        table = artifact.data
        found = table.loc[table["kind"].isin(["tree", "scan"]) & table["p_value"].notna()]
        for row in found.to_dict("records"):
            key = (row["rows"], row["p_value"], row["bh_adjusted_p_value"])
            found_tests.setdefault(key, set()).add(row["segment"])
    assert found_tests
    entries = [(entry, found_tests[(entry.n, entry.p_value, entry.adjusted_p_value)])
               for entry in result.ledger_entries
               if (entry.n, entry.p_value, entry.adjusted_p_value) in found_tests]
    assert entries
    for claim in result.claims:
        if claim.ledger_id is None:
            continue
        for entry, names in entries:
            if claim.n == entry.n and any(name in claim.text for name in names):
                anchor = links.ledger_anchors.get(claim.ledger_id)
                if anchor in blocks:
                    assert_claim_ledger_row(root, blocks[anchor], entry)
                    assert "treats the observed overall share as fixed" in claim.text
                    assert "treats the observed overall share as fixed" in entry.note
                    assert claim.text not in html.unescape(summary)
                    section = part_of(example.text, claim.target, "segments")
                    assert f'#{anchor}"' in section
                    return
    pytest.fail("No displayed claim links to a Test ledger row for a tested found Segment")


def _segment_claim_blocks(root: report_checks.Element, links: report.ReportLinks,
                           inputs: StepInputs) -> dict[str, report_checks.Element]:
    """Find every tested Segment Claim once, with a link to its own ledger row."""
    claims = inputs.earlier["segments_and_leads"].claims + inputs.earlier["confirmation"].claims
    anchors = []
    for claim in claims:
        test = links.ledger.get(claim.ledger_id)
        if test is not None and test.method == segments.SEGMENT_TEST_METHOD:
            anchors.append(links.ledger_anchors[claim.ledger_id])
    blocks = {}
    observed = Counter()
    for block in report_checks.elements_of(root):
        if block.tag != "li" or "claim" not in block.classes():
            continue
        (anchor,) = [element.attributes["href"].partition("#")[2]
                     for element in report_checks.elements_of(block) if element.tag == "a"]
        observed[anchor] += 1
        blocks[anchor] = block
    expected = Counter(anchors)
    assert observed == expected
    assert set(observed) <= report_checks.ids_of(root)
    assert all(count == 1 for count in expected.values())
    return blocks


def test_segment_claim_routing_reads_citations_once_across_views(
        monkeypatch: pytest.MonkeyPatch) -> None:
    class CountedCitations(list):
        reads = 0

        def __iter__(self):
            self.reads += 1
            return super().__iter__()

    views = [str(index) for index in range(40)]
    claims = [Claim(text=f"Segment {index}", primary=False, n=30,
                    citations=CountedCitations(
                        [f"table:segments-value-{views[index % len(views)]}-linear"]))
              for index in range(400)]
    profile = ArtifactData(id=artifact_id_of(steps_explore.SEGMENTS_PROFILE, "value"),
                           kind="test result", title="", caption="", n=len(views),
                           data={"compared_models": {label: ["linear"] for label in views}})
    tables = [ArtifactData(id=f"table:segments-value-{label}-linear", kind="table", title="",
                           caption="", n=1, data=pd.DataFrame({"segment": ["overall"]}))
              for label in views]
    inputs = StepInputs(
        earlier={"segments_and_leads": StepResult(artifacts=[profile, *tables])}, run_file={})
    links = report.links_of(inputs, [])
    shown = []

    def group_html(model: str, table_id: str, routed: list[Claim],
                   links: report.ReportLinks) -> str:
        shown.append(routed)
        return ""

    monkeypatch.setattr(report_explore_segments, "_segment_group_html", group_html)
    by_table = report_explore._claims_by_table(claims)
    for label in views:
        view = report_explore_shared._View(label=label, whose=label, yes_no=True)
        report_explore_segments._segment_evidence_html(links, "value", view, by_table)
    assert shown == [claims[index::len(views)] for index in range(len(views))]
    assert sum(claim.citations.reads for claim in claims) == len(claims)


def test_the_segments_part_cites_only_the_segment_tables_its_step_wrote() -> None:
    scores = ArtifactData(id="table:model-scores-value", kind="table", title="", caption="",
                          n=2, data=pd.DataFrame(
                              {"class": ["", ""], "row": ["ols", "tree"],
                               "model": ["linear", "tree (with interactions)"]}))
    written = artifact_id_of("table:segments", "value", "", "linear")
    table = ArtifactData(id=written, kind="table", title="", caption="", n=10,
                         data=pd.DataFrame({"segment": ["overall"], "large_miss_share": [0.1]}))
    profile = ArtifactData(id=artifact_id_of(steps_explore.SEGMENTS_PROFILE, "value"),
                           kind="test result", title="", caption="", n=10,
                           data={"target": "value", "grouping": [],
                                 "discovery_models": {"": "linear"},
                                 "compared_models": {"": ["linear"]}})
    inputs = StepInputs(earlier={"models": StepResult(artifacts=[scores]),
                                 "segments_and_leads": StepResult(artifacts=[profile, table])},
                        run_file={})
    view = report_explore_shared._View(label="", whose="value", yes_no=False)
    shown = report_explore_segments._segment_evidence_html(report.links_of(inputs, []), "value",
                                                           view, {})
    assert f'data-artifact="{written}"' in shown
    assert "cite-missing" not in shown, "a model scored without a Segment table isn't cited"


def test_a_tested_claims_figure_names_its_test_and_ledger_row_without_a_p_value(
        example: Written) -> None:
    section = part_of(example.text, "order_value", "ranked")
    (figure,) = [block for block in re.findall(r"<figure\b.*?</figure>", section, re.DOTALL)
                 if "graph:effect-sizes-order_value" in block]
    elements = report_checks.elements_of(report_checks.tree_of(figure))
    (caption,) = [element for element in elements if "source-line" in element.classes()]
    (description,) = [element for element in elements if element.tag == "desc"]
    tested = [(claim, entry) for claim, entry in _tested_predictor_claims(example)
              if claim.target == "order_value" and claim.ledger_id]
    assert tested
    titles = {row.name: row.title for row in suite_tests.TESTS}
    for source in (caption, description):
        rendered = report_checks.text_of(source)
        assert any((entry.method in rendered
                    or titles.get(entry.method, entry.method) in rendered)
                   and claim.ledger_id in rendered
                   for claim, entry in tested), rendered
        assert not re.search(r"\bp\s*(?:=|<)\s*[\d.]", rendered)


def test_confirmation_model_score_intervals_have_no_p_value_or_ledger_link(
        example: Written) -> None:
    result = example.inputs.earlier["confirmation"]
    scores = [claim for claim in result.claims
              if "skill-against-baseline" in claim.guide_entries]
    assert scores
    root = report_checks.tree_of(example.text)
    row_ids = {element.attributes["id"] for element in report_checks.elements_of(root)
               if "ledger-row" in element.classes() and "id" in element.attributes}
    assert all(claim.interval is not None and claim.ledger_id is None for claim in scores)
    blocks = [element for element in report_checks.elements_of(root)
              if "claim" in element.classes()
              and "predicts" in report_checks.text_of(element)
              and "On the Confirmation part" in report_checks.text_of(element)]
    assert blocks
    for block in blocks:
        message = report_checks.text_of(block)
        assert not re.search(r"\bp\s*(?:=|<)\s*[\d.]", message)
        assert not any(element.attributes.get("href", "").partition("#")[2] in row_ids
                       for element in report_checks.elements_of(block) if element.tag == "a")


def test_every_ledger_method_links_its_guide_entry(example: Written) -> None:
    ledger = ledger_of(example.text)
    for entry in ("two-way-anova", "one-proportion", "welch-anova", "games-howell"):
        assert f'#guide-{entry}"' in ledger
    assert '<td class="method">' in ledger
    assert not re.search(r'<td class="method">[^<]', ledger)


def test_the_report_writes_its_numbers_with_a_true_minus(example: Written) -> None:
    models = part_of(example.text, "order_value", "models")
    assert re.search(r'<td class="num">−\d', models)
    assert not re.search(r'<td class="num">-\d', example.text)


def test_a_level_built_to_break_a_page_is_escaped(example: Written) -> None:
    inputs = copy.deepcopy(example.inputs)
    levels = artifact_of(inputs, "table:levels-order_value").data
    levels.loc[levels["level"] == "harbour", "level"] = HOSTILE
    written = written_again(example, inputs, "hostile.html")
    assert HOSTILE not in written.text
    assert html.escape(HOSTILE, quote=True) in written.text
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


# --- One way per recurring choice -------------------------------------------------------------


def test_what_explore_read_writes_its_years_and_rows_as_every_number_a_person_reads(
        example: Written) -> None:
    profile = artifact_of(example.inputs, artifact_id_of(steps_explore.PROFILE, "late")).data
    read = shown(part_of(example.text, "late", "read"))
    years = text.duration_text(float(profile["years_of_history"]), "year")
    assert f"over {years} of history." in read
    training = text.number_text(profile["rows_by_part"]["training"])
    assert f"Training part ({training} rows)" in read


# --- Settings changed in the Run file ---------------------------------------------------------


def test_a_run_of_every_default_states_no_setting(example: Written) -> None:
    assert "set in the Run file" not in shown(example.text)


# --- Model cards ------------------------------------------------------------------------------


def cards_of(inputs: StepInputs, target: str) -> dict[str, dict[str, object]]:
    """The Model cards explore's models step made for `target`, by id, as their data."""
    prefix = card_id_of(target, "") + "-"
    return {item.id: item.data for item in inputs.earlier["models"].artifacts
            if item.id.startswith(prefix)}


def test_each_model_has_a_card_link_from_both_comparisons(example: Written) -> None:
    for target in TARGETS:
        for key in ("models", "evaluation"):
            part = part_of(example.text, target, key)
            for card in cards_of(example.inputs, target):
                assert re.search(rf'href="library(?:-\d+)?\.html#card:{card}"', part)


@pytest.mark.parametrize("target", TARGETS)
def test_each_model_s_card_is_shown_linking_its_json_copy(example: Written,
                                                         target: str) -> None:
    part = part_of(example.text, target, "cards")
    cards = cards_of(example.inputs, target)
    assert cards, target
    for card_id in cards:
        assert f'href="packet/model-card/{card_id.split(":", 1)[1]}.json"' in part, card_id


def card_html_of(part: str, card_id: str) -> str:
    """The shown card, in a Target's "cards" part, that links the JSON copy of `card_id`."""
    link = f'packet/model-card/{card_id.split(":", 1)[1]}.json'
    (card,) = [card for card in re.findall(r'<div class="model-card">(.*?)</div>', part,
                                             re.DOTALL) if link in card]
    return card


def test_a_card_shows_its_decision_threshold_from_the_stated_costs(example: Written) -> None:
    (row,) = [item.data for item in example.inputs.earlier["models"].artifacts
              if item.id == artifact_id_of("table:cost-decision", "late")]
    model, threshold = str(row["model"].iloc[0]), float(row["threshold"].iloc[0])
    card = shown(card_html_of(part_of(example.text, "late", "cards"),
                              card_id_of("late", model)))
    assert "threshold" in card.lower(), card[:200]
    assert text.number_text(threshold) in card, card[:200]
    for other_id in cards_of(example.inputs, "order_value"):
        other = shown(card_html_of(part_of(example.text, "order_value", "cards"), other_id))
        assert "threshold" not in other.lower(), other_id


@pytest.mark.parametrize("target", TARGETS)
def test_each_card_s_predictors_link_their_lineage(example: Written, target: str) -> None:
    part = part_of(example.text, target, "cards")
    for card in cards_of(example.inputs, target).values():
        for entry in card["predictors"]:
            assert f'#{report.lineage_anchor_of(entry["name"])}"' in part, entry["name"]


def test_rote_group_count_is_named_and_linked_from_each_model_that_used_it(
        example: Written) -> None:
    part = part_of(example.text, "order_value", "cards")
    anchor = report.lineage_anchor_of("site_count")
    assert f'id="{anchor}"' in section_of(example.text, "lineage")
    elements = report_checks.elements_of(report_checks.tree_of(part))
    cards = [item for item in elements if "model-card" in item.classes()]
    fitted = [card for card in cards
              if "It reads no Predictor." not in report_checks.text_of(card)]
    assert fitted
    for card in fitted:
        links = {item.attributes.get("href") for item in report_checks.elements_of(card)}
        assert any(link and link.endswith(f"#{anchor}") for link in links)


def test_a_closed_form_card_shows_its_formula_link_and_coefficients(example: Written) -> None:
    read = shown(part_of(example.text, "late", "cards"))
    card = cards_of(example.inputs, "late")[card_id_of("late",
                                                            "logit (full)")]
    profile = artifact_id_of(steps_explore.MODELS_PROFILE, "late")
    setup = artifact_of(example.inputs, profile).data
    generated = set()
    for feature in setup["features"]:
        generated.update(feature["names"])
    assert card["formula"] in read
    unavailable = []
    for entry in card["coefficients"]:
        term, coefficient = entry["term"], entry["coefficient"]
        assert math.isfinite(coefficient) and text.number_text(coefficient) in read, term
        low, high = entry["interval_low"], entry["interval_high"]
        if low is None and high is None:
            assert term in generated and coefficient == 0, term
            unavailable.append(term)
        else:
            assert low is not None and high is not None, term
            assert math.isfinite(low) and text.number_text(low) in read, term
            assert math.isfinite(high) and text.number_text(high) in read, term
    assert unavailable
    assert "An empty interval means it was unavailable for that coefficient." in read


def test_a_transformed_predictor_s_lambda_is_shown_on_its_card(example: Written) -> None:
    read = shown(part_of(example.text, "late", "cards"))
    assert "distance_km_log" in read
    assert "λ 0" in read


def test_the_shallow_tree_s_card_shows_each_of_its_rules(example: Written) -> None:
    read = shown(part_of(example.text, "order_value", "cards"))
    card = cards_of(example.inputs, "order_value")[
        card_id_of("order_value", "shallow_tree (full)")]
    for rule in card["rules"]:
        assert rule["rule"] in read, rule["rule"]


def test_a_card_with_no_formula_shows_its_permutation_importances_and_their_sample(
        example: Written) -> None:
    read = shown(part_of(example.text, "late", "cards"))
    card = cards_of(example.inputs, "late")[card_id_of("late",
                                                            "naive_bayes (full)")]
    assert "permutation importance" in read.lower()
    assert text.number_text(card["importances"]["sample"]["size"]) in read
    assert "Validation" in read
    for entry in card["importances"]["table"]:
        assert text.number_text(entry["importance"]) in read, entry["predictor"]


def test_the_report_names_the_one_model_given_interaction_fits(tmp_path: Path) -> None:
    # suite.interaction_models at 1: the accepted interaction is fitted for the best plain
    # model alone, and the Report says which, and that the others were not tried with it.
    folder = tmp_path / "study"
    eh.new_study(folder)
    interaction_study(folder)
    run = new_explore_run(folder, {"value": ["staff", "site"]}, grouping=["site"],
                          units={"value": "dollars"})

    def configure(content: dict[str, object]) -> None:
        content["suite"].update(only=list(TOP_MODELS_SUITE), interactions=1,
                                settings={"gradient_boosting": {"iterations": 20}},
                                interaction_models=1)

    edit_run_file(run._folder, configure)
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
    assert any(item["operation"] == "slope by level"
               for item in read_content(run._folder)["combinations"])
    board = packet_table(run._folder / PACKET_FOLDER / "table" / "leaderboard-value.csv")
    best, *others = plain_ranking_of(board)
    read = shown(report_checks.published_text(run._folder))
    sentences = re.split(r"(?<=[.:])\s+", " ".join(read.split()))
    title = suite_models.model_row(best).title.lower()
    assert any("interaction" in sentence.lower() and title in sentence.lower()
               and re.search(r"\b(1|one)\b", sentence.lower())
               for sentence in sentences), "the Report names the model given interaction fits"
    assert others
    assert "not tried with interactions" in read


# --- Principal findings, Headlines and each section's essential graph -------------------------


def findings_section_of(overview_html: str) -> str:
    """The words of the overview's Principal findings section, its spaces made one."""
    root = report_checks.tree_of(overview_html)
    found = [element for element in report_checks.elements_of(root)
             if element.tag == "section" and element.attributes.get("id") == "findings"]
    assert found, "The overview has no Principal findings section."
    return " ".join(report_checks.text_of(found[0]).split())


def topic_pages_of(written: Written) -> dict[str, list[Path]]:
    """Each Topic explore published, by its key, with every page of it."""
    folder = report_checks.publication_folder(written.report_file.parent)
    pages = {}
    for contribution in workflows.EXPLORE.topics:
        found = sorted(path for path in folder.glob("*.html")
                       if re.fullmatch(report_pages.page_pattern(contribution.key), path.name))
        if found:
            pages[contribution.key] = found
    return pages


def shown_elements_of(element: report_checks.Element) -> list[report_checks.Element]:
    """`element` and every element under it a page shows: none inside a `<template>`, such as
    a Citation chip's preview."""
    if element.tag == "template":
        return []
    found = [element]
    for child in element.children:
        if isinstance(child, report_checks.Element):
            found += shown_elements_of(child)
    return found


def draws_a_figure(element: report_checks.Element) -> bool:
    """Whether `element` shows a figure of its own, not one in a Citation chip's preview."""
    return any(shown.tag == "figure" for shown in shown_elements_of(element))


def how_we_know_texts_of(page_html: str) -> list[str]:
    """The words of each How we know fold on the page `page_html`, its spaces made one."""
    texts = []
    for element in report_checks.elements_of(report_checks.tree_of(page_html)):
        summaries = [child for child in element.children
                     if isinstance(child, report_checks.Element) and child.tag == "summary"]
        if (element.tag == "details" and summaries
                and report_checks.text_of(summaries[0]).strip() == report_checks.HOW_WE_KNOW):
            texts.append(" ".join(report_checks.text_of(element).split()))
    return texts


def headlined_sections_of(page_html: str) -> list[report_checks.Element]:
    """Each section of the page `page_html`'s article that opens with a Headline stating a
    number and its 95% interval."""
    found = []
    for article in report_checks.elements_of(report_checks.tree_of(page_html)):
        if article.tag != "article":
            continue
        for section in article.children:
            if not isinstance(section, report_checks.Element) or section.tag != "section":
                continue
            heading = next((child for child in section.children
                            if isinstance(child, report_checks.Element) and child.tag == "h2"),
                           None)
            words = "" if heading is None else " ".join(report_checks.text_of(heading).split())
            if report_checks.FINDING_INTERVAL.search(words):
                found.append(section)
    return found


def assert_the_overview_leads_with_principal_findings(written: Written) -> None:
    """The overview leads with 3 to 5 Principal findings passing the shared check, never the
    line saying there are none: explore has results with their intervals."""
    overview_html = written.report_file.read_text(encoding="utf-8")
    assert report_checks.principal_findings_problems_in(overview_html) == []
    assert report_claims.NO_FINDINGS not in findings_section_of(overview_html)


def assert_each_topic_draws_its_essential_graph(written: Written) -> None:
    """Every page of every Topic explore published passes the shared figure check, and each
    Topic's first page draws a figure of its own: none says it has nothing to draw, but
    Feature engineering's, which points at EDA's association grid where it draws no other
    graph, as that grid is drawn once (report-readability build 14), and a Topic's that
    draws no graph and says why (`Topic.no_graph`)."""
    pages = topic_pages_of(written)
    assert "feature_engineering" in pages
    for key, paths in pages.items():
        for path in paths:
            assert report_checks.topic_page_without_figure_in(
                path.read_text(encoding="utf-8")) == [], path.name
        if TOPICS[key].no_graph:
            continue
        first = report_checks.topic_path(written.report_file.parent, key)
        text = first.read_text(encoding="utf-8")
        if key == "feature_engineering" and not draws_a_figure(report_checks.tree_of(text)):
            assert "graph:associations-" in text, key
            continue
        assert draws_a_figure(report_checks.tree_of(text)), key


def lead_findings_of(written: Written) -> list[Finding | WrittenFinding]:
    """The Principal findings explore's Report states about a Lead, found on Validation rows."""
    return lead_findings_in(written.inputs)


def lead_findings_in(inputs: StepInputs) -> list[Finding | WrittenFinding]:
    """The Principal findings explore's Report of `inputs` states about a Lead."""
    plan = workflows.EXPLORE.report(inputs)
    return [finding for finding in plan.findings
            if finding.topic == "segments_and_leads" and "leads" in finding.evidence]


def rescored_id_of(lead: Finding) -> str:
    """The id of the table the Confirmation part re-scored the Segments of `lead`'s view in."""
    return lead.evidence.replace("table:leads", "table:segments-confirmation", 1)


def rescored_rows_of(inputs: StepInputs, lead: Finding) -> pd.DataFrame:
    """The rows of `lead`'s Segment the Confirmation part re-scored, none where it didn't."""
    found = [item for result in inputs.earlier.values() for item in result.artifacts
             if item.id == rescored_id_of(lead)]
    if not found:
        return pd.DataFrame(columns=["segment"])
    table = found[0].data
    return table[table["segment"] == lead.pointer.row]


def assert_each_lead_finding_says_what_confirmation_gave(written: Written) -> None:
    """Each Principal finding about a Lead whose Segment the Confirmation part re-scored says
    what it gave there, the Segment's 90th-percentile miss with its interval; one whose
    Segment it didn't says it was not checked, its reason naming the Validation rows it was
    found on (08's reader, stop 1)."""
    findings = findings_section_of(written.report_file.read_text(encoding="utf-8"))
    for finding in lead_findings_of(written):
        assert isinstance(finding, Finding), finding
        assert " ".join(finding.text.split()) in findings
        rows = rescored_rows_of(written.inputs, finding)
        if rows.empty:
            assert finding.how_sure.kind == "not checked"
            assert "Validation" in finding.how_sure.reason
            continue
        row = rows.iloc[0]
        assert finding.how_sure.kind in ("held", "did not hold", "measured")
        assert finding.how_sure.number == float(row["p90_error"])
        assert finding.how_sure.interval == (float(row["p90_error_low"]),
                                             float(row["p90_error_high"]))


# How a Lead's Segment re-scored on the Confirmation part is planted, against that part's
# overall 90th-percentile miss: its interval wholly above it, with a small p-value; wholly
# below it, with a p-value of 1; or holding it, with no test.
RESCORED = {"held": (3.0, 2.0, 4.0, 0.0001), "did not hold": (0.25, 0.125, 0.5, 1.0),
            "measured": (1.0, 0.5, 2.0, math.nan)}


def with_lead_rescored(inputs: StepInputs, lead: Finding, kind: str
                       ) -> tuple[StepInputs, tuple[float, tuple[float, float]]]:
    """`inputs` whose Confirmation part re-scored `lead`'s Segment as `RESCORED[kind]`
    plants it, scaled by that part's overall miss, with the number and interval planted."""
    table = artifact_of(inputs, rescored_id_of(lead)).data.copy()
    overall = float(table.loc[table["segment"] == "overall", "p90_error"].iloc[0])
    segment = lead.pointer.row
    if not (table["segment"] == segment).any():
        added = table[table["segment"] == "overall"].assign(segment=segment, kind="tree",
                                                            ranked=True)
        table = pd.concat([table, added], ignore_index=True)
    number, low, high, p_value = RESCORED[kind]
    number, low, high = number * overall, low * overall, high * overall
    at = table["segment"] == segment
    table.loc[at, ["p90_error", "p90_error_low", "p90_error_high", "gap", "p_value"]] = [
        number, low, high, number - overall, p_value]
    return with_leaderboard(inputs, rescored_id_of(lead), table), (number, (low, high))


def test_the_overview_leads_with_principal_findings_passing_the_shared_check(
        example: Written) -> None:
    assert_the_overview_leads_with_principal_findings(example)


def test_the_line_on_the_level_sets_prediction_intervals_apart(example: Written) -> None:
    # 0.6's beginner reader, stop 35: "Every interval here is a 95% interval", beside an
    # interval made to hold 90%.
    opening = shown(example.report_file.read_text(encoding="utf-8"))
    assert ("Hypothesis tests are judged at 5%. A prediction interval is of another kind: it "
            "was set to hold 90.0% of the actual values.") in opening


def test_every_principal_finding_is_a_number_claim(example: Written) -> None:
    # Each finding goes through the one shared type: its number, its 95% interval, how sure it
    # is and where its detail is, in report_claims' words; none is written by explore itself.
    plan = workflows.EXPLORE.report(example.inputs)
    assert plan.findings
    for finding in plan.findings:
        assert isinstance(finding, Finding), finding
        assert finding.text == report_claims.finding_text(finding)


def test_each_target_s_eligible_rows_are_said_under_how_we_know_not_as_a_finding(
        example: Written) -> None:
    findings = findings_section_of(example.report_file.read_text(encoding="utf-8"))
    eda = "".join(path.read_text(encoding="utf-8") for path in topic_pages_of(example)["eda"])
    folds = how_we_know_texts_of(eda)
    for target in TARGETS:
        profile = artifact_of(example.inputs, artifact_id_of("profile:explore", target)).data
        count = text.number_text(profile["eligible_training"])
        assert f"EDA for {target} used" not in findings
        assert not re.search(rf"{re.escape(count)} eligible", findings), target
        assert any(count in fold and "eligible" in fold for fold in folds), target


def test_each_view_s_first_model_is_said_under_how_we_know_not_as_a_finding(
        example: Written) -> None:
    findings = findings_section_of(example.report_file.read_text(encoding="utf-8"))
    assert not report_checks.RANK.search(findings)
    selection = "".join(path.read_text(encoding="utf-8")
                        for path in topic_pages_of(example)["model_selection"])
    sentences = [sentence for fold in how_we_know_texts_of(selection)
                 for sentence in re.split(r"(?<=\.)\s+", fold)]
    for target, label in LEADERBOARD_VIEWS:
        board = artifact_of(example.inputs, artifact_id_of("table:leaderboard", target, label))
        winner = str(board.data["model"].iloc[0])
        assert any(winner in sentence and "first" in sentence and "Validation" in sentence
                   for sentence in sentences), (target, label, winner)


def test_the_example_s_lead_says_what_the_confirmation_part_gave(example: Written) -> None:
    # The example's order_value has a Lead (test_each_lead_reads_in_ticket_21_s_wording_...).
    assert lead_findings_of(example)
    assert_each_lead_finding_says_what_confirmation_gave(example)


@pytest.mark.parametrize("kind", list(RESCORED))
def test_a_lead_whose_segment_confirmation_rescored_says_what_it_gave(
        example: Written, kind: str) -> None:
    [lead] = lead_findings_of(example)
    planted, (number, interval) = with_lead_rescored(example.inputs, lead, kind)
    [found] = lead_findings_in(planted)
    assert found.how_sure.kind == kind
    assert (found.how_sure.number, found.how_sure.interval) == (number, interval)
    assert "not checked" not in found.text.lower()


def test_a_lead_whose_segment_confirmation_did_not_score_is_not_checked_with_its_reason(
        example: Written) -> None:
    [lead] = lead_findings_of(example)
    table = artifact_of(example.inputs, rescored_id_of(lead)).data
    planted = with_leaderboard(example.inputs, rescored_id_of(lead),
                               table[table["segment"] != lead.pointer.row])
    [found] = lead_findings_in(planted)
    assert found.how_sure.kind == "not checked"
    assert "Validation" in found.how_sure.reason


def test_the_leads_part_says_what_a_partial_lead_is(example: Written) -> None:
    # 08's reader, stop 2: "Partial Lead" is said nowhere else, and the overview drops it.
    leads_part = shown(part_of(example.text, "order_value", "leads"))
    assert "Partial Lead" not in leads_part


def test_features_and_pruning_points_at_the_associations_graph_not_a_second_copy(
        example: Written) -> None:
    # 08's reader, stop 15: Feature engineering drew EDA's association heatmap again.
    plan = workflows.EXPLORE.report(example.inputs)
    sections = [section for item in workflows.EXPLORE.topics
                for section in item.renderer(example.inputs, plan.links)]
    overlap = "graph:predictor-overlap"
    assert not [graph for graph in plan.links.drawn if graph.startswith(overlap)]
    features = [section for section in sections if section.key.endswith("-features")]
    assert features
    for section in features:
        whole = f"{section.finding}{section.graph}{section.how_we_know}"
        assert overlap not in whole
        targets = [target for target in TARGETS
                   if section.key.startswith(report.target_anchor_of(target))]
        for target in targets:
            associations = artifact_id_of("graph:associations", target)
            if associations in plan.links.drawn:
                assert associations in whole, section.key


def test_a_count_graph_names_what_it_counts_not_a_level_of_a_part_or_a_check(
        example: Written) -> None:
    # 08's reader, stops 13 and 14: "Rows by part", "one level of part", and a check with
    # "levels".
    text = shown(example.text)
    for words in ("Rows by part", "one level of part", "one level of Prepare's check"):
        assert words not in text, words


def test_each_topic_draws_its_essential_graph(example: Written) -> None:
    assert_each_topic_draws_its_essential_graph(example)


def test_a_section_whose_headline_states_a_number_draws_the_graph_beside_it(
        example: Written) -> None:
    headlined = {}
    for key, paths in topic_pages_of(example).items():
        for path in paths:
            for section in headlined_sections_of(path.read_text(encoding="utf-8")):
                headlined.setdefault(key, []).append(section.attributes.get("id", ""))
                assert draws_a_figure(section), (path.name, section.attributes.get("id"))
    # The declared test and each Target's score on the Confirmation part each state their
    # number and interval in their Headline, as the prototypes do.
    assert "hypothesis_testing" in headlined, headlined
    assert len(headlined.get("confirmation", [])) >= len(TARGETS), headlined


def test_a_cox_hazard_ratio_too_large_to_write_reads_as_endless() -> None:
    links = report_checks.links()
    data = {"level": 0.95, "first_levels": {}, "formula": "log hazard ratio = 800 × items",
            "coefficients": [{"predictor": "items", "level": "", "coefficient": 800.0,
                              "interval_low": 1.0, "interval_high": 1600.0, "centre": 2.0}],
            "baseline": [{"horizon": 7, "share": 0.9}]}

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        shown = report_explore_cards._cox_formula_html(data, links)

    assert "endless" in shown
    assert "too large to write" in shown
    data["coefficients"][0].update(coefficient=0.5, interval_low=0.1, interval_high=0.9)
    measured = report_explore_cards._cox_formula_html(data, links)
    assert "endless" not in measured and "too large to write" not in measured


def test_the_index_lists_every_topic_filled_or_with_its_reason(example: Written) -> None:
    """D11: explore's small walk publishes an index listing every Topic, each linking its page
    or saying why this run didn't fill it and what would, naming the Workflow that fills a
    Topic explore never does."""
    assert published_index_problems(example.report_file, "explore") == []


def test_the_report_shows_how_this_run_ran(example: Written) -> None:
    """D12: explore's small walk publishes "How this run ran", its numbers the Run
    summary's."""
    assert how_this_run_ran_problems(example.report_file.parent, "explore") == []


# --- The beginner readers' stops on the search and its rounds (0.5 build ticket 66) ----------


def planted_path_links(*, compared: bool = False) -> report.ReportLinks:
    """The links of a page with order_value's planted search path, `compared` where its search
    compared two Predictor lists."""
    made = path_artifacts("order_value", None)
    if compared:
        made[-1].data["comparisons"] = ["For ols, the search kept the full list."]
    return dataclasses.replace(report_checks.links(0.95),
                               artifacts={item.id: item for item in made},
                               made_by=dict.fromkeys([item.id for item in made], "models"))


def test_the_search_s_list_rule_gives_its_level_and_its_exception_on_the_page() -> None:
    # 60's reader, stops 2 and 3.
    text = flat_text_of(report_explore_leaderboards._search_path_html(
        planted_path_links(compared=True), "order_value"))
    rule = text[text.index("Choosing between Predictor lists"):]
    assert re.search(r"\b95%", rule[:600]), rule[:600]
    assert "smallest loss" in rule[:900], rule[:900]


def test_the_page_never_calls_a_score_read_again_a_fit_spent() -> None:
    # 64's reader, stop 7: the count holds scores that needed no fit.
    text = flat_text_of(report_explore_leaderboards._search_path_html(planted_path_links(),
                                                                      "order_value"))
    assert "fits spent" not in text.lower()


def test_lists_that_score_alike_are_no_sign_that_a_predictor_has_no_use() -> None:
    # 73's reader, stop 9: the note said only that they hold different Predictors. 89's reader,
    # S4: told that those "didn't change" the score, it took them for useless.
    notes = " ".join(report_explore_leaderboards._list_choice_notes(list_trials([
        ("ols", "full", 1.0, True), ("ols", "relief", 2.0, False),
        ("ols", "stability", 2.0, False)])))
    assert re.search(r"\bdoesn't show that a Predictor\b[^.]*\bno use\b", notes), notes
    assert "didn't change" not in notes


def test_a_shorter_list_names_the_predictors_it_leaves_out() -> None:
    # 73's reader, stop 8: three long lists all stopped at the same 20 names.
    stages = path_artifacts("order_value", None)[0]
    names = [f"measure_{place:02}" for place in range(25)]
    full = stages.data.iloc[:1].assign(option="full", predictors=", ".join(names))
    pruned = full.assign(option="pruned", predictors=", ".join(names[:23]))
    listed = flat_text_of(report_explore_leaderboards._listed_predictors_html(
        stages, pd.concat([full, pruned], ignore_index=True)))
    of_pruned = listed[listed.index("pruned"):]
    assert re.search(r"leaves out[^.]*\bmeasure_23\b[^.]*\bmeasure_24\b", of_pruned), of_pruned


def test_the_leaderboard_s_smaller_model_columns_say_what_they_hold() -> None:
    # 55's reader, stop 4: "median_error with fewer" is a raw name with words added.
    board = sized(segments.leaderboard_of(number_candidates(LONE_WINNER), size=10,
                                          yes_no=False))
    headers = list(report_explore_leaderboards._board_as_shown(board, "median_error", False))
    assert "median_error with fewer" not in headers and "best with fewer" not in headers
    fewer = [header for header in headers if "fewer Predictors" in header]
    assert len(fewer) == 2, headers
    assert all("model" in header for header in fewer), fewer


def test_the_sizes_sentence_says_why_a_zero_coefficient_counts() -> None:
    # 55's comment: the fit reads the Predictor's column.
    sentence = report_explore_leaderboards.SIZES_SENTENCE
    assert re.search(r"\bcoefficient\b[^.]*\breads\b", sentence), sentence


def test_a_plain_fit_is_said_to_rank_on_its_own_score_whichever_list_the_search_kept() -> None:
    # 60's reader, stop 1: the search kept "full" and the board ranked "pruned" first.
    board = pd.DataFrame({"plain_fit": [True, False]})
    sentence = report_explore_leaderboards._search_sentence(board)
    assert "own score" in sentence and "list" in sentence, sentence


def test_a_tie_is_said_to_be_an_overlap_of_intervals() -> None:
    # 26's and 77's readers: a tied model's score can lie outside the winner's interval.
    for tied in ([False, True, True], [False, False, True]):
        board = pd.DataFrame({"slot": [1, 2, 3], "tied_with_winner": tied})
        sentence = report_explore_leaderboards._ties_sentence(board)
        assert "overlap" in sentence, sentence
        assert "within" not in sentence, sentence


def test_an_interaction_only_predictor_gets_the_caution_noise_has() -> None:
    # 53's reader: no relation was found alone, which doesn't mean there is none.
    meanings = report_explore_pruning.CLASS_MEANINGS
    described = meanings[meanings.index("interaction-only"):meanings.index("and uncertain")]
    assert re.search(r"doesn't mean|found alone|was shown alone", described), described
    assert "only together with" not in described


@pytest.fixture(scope="module")
def weak_run(tmp_path_factory: pytest.TempPathFactory) -> StepInputs:
    """`gate_study` after its models step, whose Target gate found weak evidence and whose
    search kept no model."""
    inputs = gate_study(tmp_path_factory.mktemp("weak"))
    inputs.run_file["suite"]["rounds"] = "one"
    inputs.earlier["models"] = searched(inputs)
    return inputs


@pytest.fixture(scope="module")
def dropped_run(tmp_path_factory: pytest.TempPathFactory) -> StepInputs:
    """`product_study` after its models step, whose rounds dropped OLS and kept kNN."""
    inputs = product_study(tmp_path_factory.mktemp("dropped"))
    inputs.run_file["suite"]["rounds"] = "one"
    inputs.earlier["models"] = searched(inputs)
    return inputs


def model_selection_parts(inputs: StepInputs) -> dict[str, str]:
    """Each section of Model selection after the models step of `inputs`, by its label, as the
    text it shows."""
    predictors = inputs.run_file["objective"]["targets"][0]["predictors"]
    return {section.label: flat_text_of("".join([section.finding, section.graph,
                                                 section.how_we_know, section.detail]))
            for section in report_explore.model_selection(
                inputs, report.links_of(inputs, predictors))}


def test_a_target_s_predictors_say_why_they_are_uncertain_where_no_model_was_kept(
        weak_run: StepInputs) -> None:
    # 53's reader, stop 7: the reason was two paragraphs up, not in the row.
    record = record_of(weak_run.earlier["models"])
    for name in ("staff", "load"):
        assert "no model was kept" in record.loc[name, "evidence"], record.loc[name, "evidence"]


def test_the_section_on_what_was_left_out_claims_no_more_in_its_heading(
        dropped_run: StepInputs) -> None:
    # 53's reader: "ruled out" sounds like proof of absence.
    labels = list(model_selection_parts(dropped_run))
    assert not [label for label in labels if "ruled out" in label], labels
    assert [label for label in labels if "left out" in label], labels


def test_a_dropped_model_s_gain_names_its_measure(dropped_run: StepInputs) -> None:
    # 53's reader, stop 4: "loss" wasn't tied to a measure. It is the mean absolute miss here,
    # where the leaderboard ranks by the median miss.
    (text,) = [text for text in model_selection_parts(dropped_run).values()
               if "Each model against the baseline" in text]
    caption = text[text.index("Each model against the baseline"):]
    assert re.search(r"\bmean absolute (?:miss|error)\b", caption[:700]), caption[:700]


def yes_no_pick_study(folder: Path, monkeypatch: pytest.MonkeyPatch, *, poor_chances: bool,
                      rounds: str = "one") -> StepInputs:
    """A yes/no `gate_study` after its models step at `rounds`, whose chosen model is a logit
    that ranks rows well, with `poor_chances` where asked for."""
    logit = suite_models.model_row("logit")

    def predict(fit: suite_models.FittedModel, rows: suite_models.ModelRows,
                positions: np.ndarray) -> np.ndarray:
        # The same order of the rows, so the same AUC, at chances all above 0.9.
        return 0.9 + 0.09 * logit.predict(fit, rows, positions)

    if poor_chances:
        monkeypatch.setattr(suite_models, "MODELS", tuple(
            dataclasses.replace(row, predict=predict) if row.name == "logit" else row
            for row in suite_models.MODELS))
    inputs = gate_study(folder, signal=2.0, kind="boolean")
    inputs.run_file["suite"].update(only=["logit"], rounds=rounds)
    inputs.earlier["models"] = searched(inputs)
    assert board_in(inputs.earlier["models"]).iloc[0]["model"].startswith("logit"), "by AUC"
    return inputs


@pytest.mark.parametrize("poor_chances", [True, False])
def test_the_report_says_where_a_yes_no_pick_s_chances_are_no_better_than_the_baseline_s(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, poor_chances: bool) -> None:
    inputs = yes_no_pick_study(tmp_path, monkeypatch, poor_chances=poor_chances)
    said = " ".join(model_selection_parts(inputs).values())
    warned = re.search(r"[^.]*\branks rows better than chance\b[^.]*\.[^.]*\.?", said)
    assert (warned is not None) == poor_chances, said
    if poor_chances:
        assert "own shares" in warned.group() and "probabilities" in warned.group()


@pytest.mark.parametrize("rounds", ["one", "gate", "off"])
def test_a_pick_s_poor_chances_are_said_beside_the_leaderboard_and_on_its_card_alone(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rounds: str) -> None:
    inputs = yes_no_pick_study(tmp_path, monkeypatch, poor_chances=True, rounds=rounds)
    models = inputs.earlier["models"]
    pick = board_in(models).iloc[0]["model"]
    links = report.links_of(inputs, ["staff", "load"])
    scores = links.artifacts[artifact_id_of("table:model-scores", "value")].data
    losses = scores.set_index("model")["log_loss"]
    prefix = model_cards.card_id_of("value")
    cards = {item.id: flat_text_of(report_explore_cards.card_html(item, links, "boolean"))
             for item in models.artifacts if item.id.startswith(prefix)}
    chosen = cards.pop(card_id_of("value", pick))
    parts = model_selection_parts(inputs)
    places = [parts[next(label for label in parts if "Candidate comparison" in label)], chosen]
    if rounds != "off":
        places.append(parts["What explore left out"])
    for said in places:
        warning = said[said.index(f"{pick}, the chosen model,"):][:900]
        for told in ("on Validation", "own shares", "probabilities",
                     text.number_text(losses[pick]),
                     text.number_text(losses["baseline (full)"])):
            assert told in warning, told
        # At "gate" and "off" no interval has shown that its order beats chance.
        assert ("ranks rows better than chance" in warning) == (rounds == "one")
    assert cards and not [said for said in cards.values() if "the chosen model" in said]


def test_a_baseline_pick_has_no_warning_about_its_chances(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = yes_no_pick_study(tmp_path, monkeypatch, poor_chances=True)
    links = report.links_of(inputs, ["staff", "load"])
    board = links.artifacts[artifact_id_of("table:leaderboard", "value")]
    baseline_first = board.data.sort_values(
        "model", key=lambda names: ~names.str.startswith("baseline"), kind="stable")
    links.artifacts[board.id] = dataclasses.replace(board, data=baseline_first)
    assert report_explore_leaderboards._winner_warnings_of("value", links, {}) == []


def test_each_model_s_gain_shows_the_level_of_its_interval(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    inputs = yes_no_pick_study(tmp_path, monkeypatch, poor_chances=False)
    (logit,) = path_item(inputs.earlier["models"], RULED_OUT)["models"]
    links = report.links_of(inputs, ["staff", "load"])
    fits = links.artifacts[artifact_id_of("table:model-scores", "value")].data["row"]
    compared = int((fits == "logit").sum())
    assert logit["gain_level"] == pytest.approx(1 - 0.05 / compared)
    said = model_selection_parts(inputs)["What explore left out"]
    assert "interval level" in said
    assert intervals.level_text(logit["gain_level"]) in said


def test_the_gate_level_says_that_knn_s_own_check_can_still_leave_it_out(
        tmp_path: Path) -> None:
    inputs = gate_study(tmp_path, signal=2.0)
    inputs.run_file["suite"].update(only=["ols"], rounds="gate")
    _, said = ruled_out_section(inputs)
    assert "leaves nothing out" not in said
    assert re.search(r"k-nearest neighbours[^.]*\bits own check\b", said), said


def test_the_model_cards_opening_says_that_only_some_have_an_importance_table(
        dropped_run: StepInputs) -> None:
    # 62's reader, stop 12.
    (text,) = [text for text in model_selection_parts(dropped_run).values()
               if "Each fitted model's Model card" in text]
    assert re.search(r"\b(?:[Oo]nly some|[Nn]ot every|[Ss]ome)\b[^.]*\bimportance table\b",
                     text[text.index("Each fitted model's Model card"):]), text


def test_a_comparison_many_predictors_share_is_said_once_above_the_record(
        tmp_path: Path) -> None:
    # 53's reader, stop 1, the costliest: each noise row repeated the same two comparisons, and
    # a useful Predictor's row opened by saying that it made the score worse.
    inputs = near_copies_study(tmp_path)
    inputs.earlier["models"] = searched(inputs)
    record = record_of(inputs.earlier["models"])
    shared = record.loc[record["contribution"].str.contains("not isolated"), "contribution"]
    assert len(shared) > 40, "the planted study's lists differ by many Predictors"
    for name, said in shared.items():
        # 66's reader, stop 1: a row names the comparison and doesn't repeat its numbers.
        assert not re.search(r"\d+\.\d", said), (name, said)
        assert "cycle 1, " in said, (name, said)
    predictors = inputs.run_file["objective"]["targets"][0]["predictors"]
    (section,) = [section for section in report_explore.model_selection(
        inputs, report.links_of(inputs, predictors)) if "noise_39" in section.finding
        and "contribution beyond the others" in section.finding]
    (table,) = [table for table in tables_in(section.finding)
                if "contribution beyond the others" in table]
    above = flat_text_of(section.finding[:section.finding.index(table)])
    (told,) = re.findall(r"[^.]*\bcycle 1\b(?:[^.]|\.\d)*interval(?:[^.]|\.\d)*\.", above)[:1]
    assert "full" in told and "list" in told, told


@pytest.fixture(scope="module")
def rote_run(tmp_path_factory: pytest.TempPathFactory) -> StepInputs:
    """`rote_list_study` after its models step, where mutual information kept only the rote
    feature, which the tree stand-in's lists leave out."""
    with pytest.MonkeyPatch.context() as patch:
        planted_screens(patch, {"mutual_information": ["vendor_frequency"],
                                "relief": ["signal_0", "vendor_frequency"],
                                "stability": ["signal_0"]})
        inputs = rote_list_study(tmp_path_factory.mktemp("rote"))
        inputs.earlier["models"] = searched(inputs)
    return inputs


def test_a_list_emptied_of_its_rote_features_is_no_other_name_for_full(rote_run: StepInputs
                                                                       ) -> None:
    # 73's reader, stop 1, the costliest: `mutual_information` looked as if it kept everything.
    table = path_item(rote_run.earlier["models"], STAGES_TABLE)
    trees = table[(table["stage"] == "predictors")
                  & (table["stand_in"] == search.TREE_STAND_IN)]
    full = trees.set_index("option").loc["full"]
    assert "mutual_information" not in full["same_list_as"], full["same_list_as"]
    path = " ".join(model_selection_parts(rote_run).values())
    assert re.search(r"\bmutual_information\b[^.]*\bonly\b[^.]*\brote features?\b", path), path


def test_the_path_says_which_case_of_the_budget_this_target_is_in_and_why(
        rote_run: StepInputs) -> None:
    # 64's reader, stop 1: a general rule, where the page knows this Target's Training rows.
    path = " ".join(model_selection_parts(rote_run).values())
    assert re.search(r"[Tt]his Target has [\d,]+ (?:complete )?Training rows", path), path
